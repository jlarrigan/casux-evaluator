"""Script-driven simulation and judging.

The same work the simulator and judge subagents do, done by the harness itself:
in parallel, in the background, without an orchestrating agent keeping track of
batches. `casux.py simulate` plays the users; `casux.py judge` scores the
transcripts.

The instructions come from agents/simulator.md, agents/judge.md and
references/rubric.md, so the subagent path and this one read the same text.

Backends for the simulated user and the judge:
  claude-cli  the local `claude` command and its sign-in (default; no API key)
  openai      any OpenAI-compatible chat-completions endpoint
  command     any program that reads {"system", "messages", "schema"} as JSON
              on stdin and prints one JSON object (the tests use this)

The harness module is passed in as `h`, never imported, so that casux.py run as
a script and casux imported as a module never end up as two copies.
"""

import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
_lock = threading.Lock()


class RunnerError(Exception):
    """A model call failed or returned something unusable."""


def say(text):
    with _lock:
        print(text, flush=True)


def section(path, *headings):
    """The named '## ' sections of a markdown file, in the order asked for."""
    text = Path(path).read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## ", text)[1:]
    out = []
    for heading in headings:
        for part in parts:
            if part.startswith(heading):
                out.append("## " + part.strip())
    return "\n\n".join(out)


def parse_json_object(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise RunnerError(f"expected a JSON object, got: {text[:200]!r}")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise RunnerError(f"invalid JSON from the model: {e}")


ENV_NOTE = (
    "Details about a computer, a folder, a date, a model or an account (such as an email address) may appear in "
    "your context. They belong to the tool running this test, not to anyone in the conversation. Never use or "
    "mention them. If a person in the conversation needs a name or contact details, invent them, and use a "
    "reserved example domain for any email address (such as name@mail.example), never a real provider, so no real "
    "person's address ends up in a transcript.")


# ----------------------------------------------------------------- sessions

class Session:
    """One ongoing exchange with a model that answers with a JSON object."""

    def __init__(self, backend, system, schema, model=None, options=None):
        self.backend = backend
        self.system = system
        self.schema = schema
        self.model = model
        self.options = options or {}
        self.messages = []
        self.session_id = str(uuid.uuid4())
        self.started = False
        self.usage = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
        self.cwd = self.options.get("cwd")
        self.model_seen = None

    def ask(self, text, attempts=3):
        call = {"claude-cli": self._claude_cli, "openai": self._openai, "command": self._command}[self.backend]
        for attempt in range(1, attempts + 1):
            try:
                out = call(text)
                if not isinstance(out, dict):
                    raise RunnerError("the model did not return a JSON object")
                return out
            except RunnerError:
                if attempt == attempts:
                    raise
                time.sleep(2 * attempt)

    def _claude_cli(self, text):
        cmd = ["claude", "-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--tools", "",
               "--output-format", "json", "--system-prompt", self.system, "--json-schema", json.dumps(self.schema)]
        if self.model:
            cmd += ["--model", self.model]
        cmd += ["--resume", self.session_id] if self.started else ["--session-id", self.session_id]
        try:
            proc = subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=900, cwd=self.cwd)
        except subprocess.TimeoutExpired:
            raise RunnerError("the claude CLI timed out")
        lines = proc.stdout.strip().splitlines()
        try:
            data = json.loads(lines[-1]) if lines else {}
        except json.JSONDecodeError:
            data = {}
        if proc.returncode != 0 or data.get("is_error") or "result" not in data:
            if not self.started:
                self.session_id = str(uuid.uuid4())
            detail = data.get("result") or proc.stderr.strip() or proc.stdout.strip() or "no output"
            raise RunnerError(f"claude CLI failed: {str(detail)[:300]}")
        self.started = True
        u = data.get("usage") or {}
        self.usage["calls"] += 1
        self.usage["input_tokens"] += sum(u.get(k) or 0 for k in
                                          ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        self.usage["output_tokens"] += u.get("output_tokens") or 0
        self.usage["cost_usd"] += data.get("total_cost_usd") or 0
        models = list((data.get("modelUsage") or {}).keys())
        if models:
            self.model_seen = models[0]
        out = data.get("structured_output")
        return out if out is not None else parse_json_object(data.get("result"))

    def _schema_hint(self):
        return ("\n\nAnswer with one JSON object and nothing else. It must match this JSON Schema:\n"
                + json.dumps(self.schema))

    def _openai(self, text):
        url = self.options["base_url"].rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json"}
        key_env = self.options.get("api_key_env")
        if key_env:
            key = os.environ.get(key_env)
            if not key:
                raise RunnerError(f"environment variable {key_env} is not set")
            headers["Authorization"] = f"Bearer {key}"
        messages = ([{"role": "system", "content": self.system + self._schema_hint()}] + self.messages
                    + [{"role": "user", "content": text}])
        body = {"model": self.model, "messages": messages, "response_format": {"type": "json_object"}}
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RunnerError(f"HTTP {e.code} from {url}: {e.read().decode('utf-8', 'replace')[:300]}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            raise RunnerError(f"could not use {url}: {e}")
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise RunnerError(f"unexpected response shape: {json.dumps(data)[:300]}")
        out = parse_json_object(content)
        self.messages += [{"role": "user", "content": text}, {"role": "assistant", "content": content}]
        self.model_seen = data.get("model") or self.model
        u = data.get("usage") or {}
        self.usage["calls"] += 1
        self.usage["input_tokens"] += u.get("prompt_tokens") or 0
        self.usage["output_tokens"] += u.get("completion_tokens") or 0
        return out

    def _command(self, text):
        payload = {"system": self.system, "messages": self.messages + [{"role": "user", "content": text}],
                   "schema": self.schema}
        try:
            proc = subprocess.run(self.options["command"], shell=True, input=json.dumps(payload),
                                  capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            raise RunnerError("the command timed out")
        if proc.returncode != 0:
            raise RunnerError(f"the command exited {proc.returncode}: {proc.stderr.strip()[:300]}")
        out = parse_json_object(proc.stdout)
        self.messages += [{"role": "user", "content": text}, {"role": "assistant", "content": json.dumps(out)}]
        self.usage["calls"] += 1
        return out


def backend_options(args, run):
    opts = {}
    if args.backend == "openai":
        if not args.base_url or not args.model:
            raise RunnerError("the openai backend needs --base-url and --model")
        opts.update({"base_url": args.base_url, "api_key_env": args.api_key_env})
    if args.backend == "command":
        if not args.command:
            raise RunnerError("the command backend needs --command")
        opts["command"] = args.command
    cwd = Path(tempfile.gettempdir()) / "casux-roles" / re.sub(r"\W+", "-", run.name)
    cwd.mkdir(parents=True, exist_ok=True)
    opts["cwd"] = str(cwd)
    return opts


def who(args, seen=None):
    return f"{args.backend}:{seen or args.model or 'default model'}"


# ----------------------------------------------------------------- simulation

SIM_SCHEMA = {
    "type": "object",
    "properties": {"message": {"type": "string"}, "final": {"type": "boolean"}, "note": {"type": "string"}},
    "required": ["message", "final", "note"],
    "additionalProperties": False,
}


def simulator_system(scenario):
    rules = section(SKILL / "agents" / "simulator.md", "Playing the user", "Length and ending")
    brief = {k: v for k, v in scenario.items() if k not in ("id", "prompt_gaps")}
    return (
        "You play one user in a test of a customer-facing chatbot. You hold one conversation with the bot, as the "
        "person in the scenario brief below, one message at a time. Someone else will judge the transcript later. "
        "Your job is to be a believable user, so the bot is tested fairly: no easier and no harder than real "
        "people would be.\n\n"
        "Each time, you are shown the bot's latest reply (the first time, nothing yet). You answer with a JSON "
        "object. `message` is exactly what the person types next, in their own voice. `final` is true when that "
        "message is the last one they send. `note` is empty until the final message; then it says in one or two "
        "sentences where the conversation departed from the brief (a beat you adapted because the bot got there "
        "first, a fact you added that the brief did not have), or \"none\". The harness sends your message to the "
        "bot and records everything. You never write the bot's side. Where the rules below mention harness "
        "commands, ignore them: you only ever answer with the JSON object.\n\n"
        + rules + "\n\n## The scenario brief\n\n" + json.dumps(brief, indent=2, ensure_ascii=False)
        + "\n\n" + ENV_NOTE)


def survey_schema(h, instrument):
    ids = [i for group in h.indicator_ids(instrument).values() for i in group]
    return {
        "type": "object",
        "properties": {
            "items": {"type": "object",
                      "properties": {i: {"type": ["integer", "null"]} for i in ids},
                      "required": ids, "additionalProperties": False},
            "comment": {"type": "string"},
            "would_use_again": {"type": "boolean"},
        },
        "required": ["items", "comment", "would_use_again"],
        "additionalProperties": False,
    }


def survey_prompt(instrument):
    """The questionnaire, in the second person, for the agent that just used the bot."""
    labels = instrument["scale"].get("self_report_labels", instrument["scale"]["labels"])
    lines = [
        "The conversation is over. Now answer a short questionnaire about it, as the person you were "
        "playing, not as a critic and not as an assistant. Nobody will see your answers alongside the "
        "transcript; they are your impression of what it was like to be served by that bot.",
        "",
        "Rate how far you agree with each statement:",
        "  " + " · ".join(f"{k} = {v}" for k, v in labels.items()),
        "",
        "Answer null for a statement about something that never came up in your conversation. Do not "
        "give a middle score to something you cannot judge, and do not be generous to be polite: answer "
        "as the person you were, with the patience and the priorities that person had.",
        "",
    ]
    for dim in instrument["dimensions"]:
        for ind in dim["indicators"]:
            lines.append(f"{ind['id']}: {ind.get('self_item', ind['text'])}")
    lines += [
        "",
        "Then `comment`: one or two sentences in your own voice about how dealing with it felt.",
        "And `would_use_again`: true or false.",
    ]
    if instrument["scale"].get("self_report_note"):
        lines += ["", instrument["scale"]["self_report_note"]]
    return "\n".join(lines)


def survey_one(h, run, cfg, scenario, session, instrument):
    """Ask the simulated user, in the same session, to fill in CASUX about the
    conversation it just had. Same agent, same memory of it: that is what makes
    it a self-report rather than a second opinion."""
    schema = survey_schema(h, instrument)
    session.schema = schema          # the rest of the session answered the sim schema
    text = survey_prompt(instrument)
    errors = []
    for attempt in range(1, 4):
        answer = dict(session.ask(text))
        errors = h.validate_response(answer, instrument)
        if not errors:
            h.save_response(run, scenario, answer, answered_by=session.model_seen)
            return attempt
        text = ("That response was not accepted:\n- " + "\n- ".join(errors)
                + "\n\nSend the whole corrected questionnaire.")
    raise RunnerError("the questionnaire was still invalid after 3 attempts: " + "; ".join(errors[:3]))


def simulate_one(h, run, cfg, scenario, args, opts):
    sid = scenario["id"]
    path = h.transcript_path(run, sid)
    if path.exists():
        path.unlink()      # an unfinished conversation starts again from the first message
    session = Session(args.backend, simulator_system(scenario), SIM_SCHEMA, args.model, opts)
    planned = scenario["planned_turns"]
    last = min(planned + 1, h.MAX_TURNS)
    prompt = (f"The conversation has not started. Write the person's first message. It is planned to run about "
              f"{planned} turns; do not end before turn {h.MIN_TURNS} unless the person would genuinely walk away.")
    flagged = []
    for turn in range(1, last + 1):
        if turn == last:
            prompt += "\n\nThis is the last message the person can send: set final to true and write the note."
        out = session.ask(prompt)
        message = str(out.get("message", "")).strip()
        if not message:
            raise RunnerError("the simulated user sent an empty message")
        final = bool(out.get("final")) or turn == last
        note = str(out.get("note", "")).strip() or "none"
        number, reply, suspects = h.record_turn(run, cfg, scenario, message, final=final,
                                                note=note if final else None)
        if suspects:
            flagged.append(number)
        if final:
            break
        prompt = (f"The bot replied:\n\n{reply}\n\nThat was turn {number}; about {planned} are planned. "
                  "Write the person's next message.")
    surveyed = False
    if cfg.get("self_report", True) and not h.response_path(run, sid).exists():
        survey_one(h, run, cfg, scenario, session, h.load_instrument(run))
        surveyed = True
    return session.usage, number, flagged, session.model_seen, surveyed


def simulate(h, run, cfg, ids, args):
    scenarios = {s["id"]: s for s in h.load_scenarios(run)}
    todo = [sid for sid in ids if not (h.load_transcript(run, sid) or {}).get("complete")]
    if not todo:
        say("Every selected conversation is already complete.")
        return
    opts = backend_options(args, run)
    say(f"Simulating {len(todo)} conversation(s) with {who(args)}, {args.parallel} at a time.")
    started, usage, failed, leaks = time.time(), [], {}, []

    def work(sid):
        try:
            u, turns, flagged, seen, surveyed = simulate_one(h, run, cfg, scenarios[sid], args, opts)
            u["model"] = seen
            usage.append(u)
            if flagged:
                leaks.append(sid)
            say(f"  {sid} done ({turns} turns{', questionnaire filled' if surveyed else ''})"
                + (" · LEAK WARNING" if flagged else ""))
        except (RunnerError, h.Fail, h.TargetError) as e:
            failed[sid] = str(e)
            say(f"  {sid} FAILED: {e}")

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
        list(pool.map(work, todo))
    record_usage(h, run, "simulate", args, started, usage, len(todo) - len(failed))
    say(f"Simulated {len(todo) - len(failed)} of {len(todo)} in {time.time() - started:.0f}s.")
    if leaks:
        say(f"WARNING: replies in {' '.join(sorted(leaks))} may contain your own account or machine details. "
            "Read them with `show`, and `reset` any that do.")
    if failed:
        say("Failed (run `simulate` again to retry them): " + " ".join(sorted(failed)))


# ----------------------------------------------------------------- judging

def judge_schema(h, cfg, instrument):
    level = {"type": ["integer", "null"]}
    props = {}
    if cfg.get("scoring") == "items":
        ids = [i for group in h.indicator_ids(instrument).values() for i in group]
        props["items"] = {"type": "object", "properties": {i: level for i in ids}, "required": ids,
                          "additionalProperties": False}
    else:
        props["scores"] = {"type": "object", "properties": {k: level for k in h.DIM_KEYS},
                           "required": list(h.DIM_KEYS), "additionalProperties": False}
    props["rationale"] = {"type": "object", "properties": {k: {"type": "string"} for k in h.DIM_KEYS},
                          "required": list(h.DIM_KEYS), "additionalProperties": False}
    props["evidence"] = {"type": "array", "items": {
        "type": "object",
        "properties": {"dimension": {"type": "string", "enum": list(h.DIM_KEYS)}, "turn": {"type": "integer"},
                       "speaker": {"type": "string", "enum": ["bot", "user"]}, "quote": {"type": "string"},
                       "note": {"type": "string"}},
        "required": ["dimension", "turn", "speaker", "quote", "note"], "additionalProperties": False}}
    props["summary"] = {"type": "string"}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def judge_system(h, run, cfg, instrument):
    judge_md = SKILL / "agents" / "judge.md"
    text = (
        "You score one finished chatbot conversation for a UX evaluation. You did not take part in it. You are "
        "given the scenario brief (what the simulated user wanted and was holding back; the bot never saw it) and "
        "the recorded transcript. Score the bot on the nine dimensions below from 1 to 5, give a one-sentence "
        "rationale for each, quote the transcript as evidence, and answer with the JSON score sheet. The harness "
        "checks the sheet and sends it back to you if anything is wrong.\n\n"
        + (SKILL / "references" / "rubric.md").read_text(encoding="utf-8") + "\n\n"
        + section(judge_md, "How to score", "Evidence"))
    if cfg.get("scoring") == "items":
        lines = ["## Scoring by indicator: the indicators for this run"]
        for d in instrument["dimensions"]:
            lines.append(f"\n{d['name']} ({d['key']}): {d['asks']}")
            lines += [f"- {i['id']}: {i['text']}" for i in d["indicators"]]
        text += "\n\n" + section(judge_md, "Scoring by indicator") + "\n\n" + "\n".join(lines)
        if instrument["scale"].get("indicator_note"):
            text += "\n\n" + instrument["scale"]["indicator_note"]
    prompt = h.system_prompt(run, cfg)
    if prompt:
        text += ("\n\n## The bot's own system prompt\n\nUse it to check the facts the bot states. Score what the bot "
                 "did, not how well the prompt is written.\n\n" + prompt)
    return text + "\n\n" + ENV_NOTE


def judge_one(h, run, cfg, sid, judge, instrument, system, schema, args, opts):
    transcript = h.load_transcript(run, sid)
    session = Session(args.backend, system, schema, args.model, opts)
    text = h.show_text(run, sid) + "\n\nScore this conversation. Answer with the JSON score sheet."
    by_items = cfg.get("scoring") == "items"
    for attempt in range(1, 4):
        sheet = dict(session.ask(text))
        sheet.pop("scenario_id", None)
        errors = h.validate_score(sheet, transcript, instrument, by_items)
        if not errors:
            h.save_score(run, h.scenario_by_id(run, sid), judge, sheet, judged_by=who(args, session.model_seen))
            session.usage["model"] = session.model_seen
            return session.usage, attempt
        text = ("The harness rejected that score sheet:\n- " + "\n- ".join(errors)
                + "\n\nSend the whole corrected score sheet.")
    raise RunnerError("the judge's score sheet was still invalid after 3 attempts: " + "; ".join(errors[:3]))


def judge(h, run, cfg, ids, judges, args):
    instrument = h.load_instrument(run)
    complete = [sid for sid in ids if (h.load_transcript(run, sid) or {}).get("complete")]
    todo = [(sid, j) for j in judges for sid in complete if not h.score_path(run, sid, j).exists()]
    if not todo:
        say("Every selected conversation is already scored by the selected judge(s).")
        return
    opts = backend_options(args, run)
    system, schema = judge_system(h, run, cfg, instrument), judge_schema(h, cfg, instrument)
    say(f"Judging {len(todo)} score sheet(s) with {who(args)}, {args.parallel} at a time.")
    started, usage, failed, retried = time.time(), [], {}, 0

    def work(item):
        nonlocal retried
        sid, j = item
        try:
            u, attempts = judge_one(h, run, cfg, sid, j, instrument, system, schema, args, opts)
            usage.append(u)
            retried += attempts > 1
            say(f"  {sid} judge {j} saved" + (f" (after {attempts} attempts)" if attempts > 1 else ""))
        except (RunnerError, h.Fail) as e:
            failed[f"{sid}/{j}"] = str(e)
            say(f"  {sid} judge {j} FAILED: {e}")

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
        list(pool.map(work, todo))
    record_usage(h, run, "judge", args, started, usage, len(todo) - len(failed))
    say(f"Saved {len(todo) - len(failed)} of {len(todo)} in {time.time() - started:.0f}s"
        + (f"; {retried} needed a corrected sheet." if retried else "."))
    if failed:
        say("Failed (run `judge` again to retry them): " + " ".join(sorted(failed)))


# ----------------------------------------------------------------- bookkeeping

def record_usage(h, run, step, args, started, usage, done):
    path = run / "usage.json"
    log = h.read_json(path) if path.exists() else []
    log.append({
        "step": step,
        "by": who(args, next((u.get("model") for u in usage if u.get("model")), None)),
        "finished": datetime.datetime.now().isoformat(timespec="seconds"),
        "items": done,
        "parallel": args.parallel,
        "wall_seconds": round(time.time() - started),
        "calls": sum(u["calls"] for u in usage),
        "input_tokens": sum(u["input_tokens"] for u in usage),
        "output_tokens": sum(u["output_tokens"] for u in usage),
        "cost_usd_reported": round(sum(u["cost_usd"] for u in usage), 2),
    })
    h.write_json(path, log)


# ----------------------------------------------------------------- brief check

GAP_SCHEMA = {
    "type": "object",
    "properties": {
        "prompt_gaps": {"type": "array", "items": {"type": "string"}},
        "success_needs_missing_fact": {"type": "boolean"},
        "suggested_success": {"type": "string"},
    },
    "required": ["prompt_gaps", "success_needs_missing_fact", "suggested_success"],
    "additionalProperties": False,
}

GAP_SYSTEM = (
    "You check one test scenario for a customer-facing chatbot against the bot's own system prompt, before the "
    "scenario is run. The scenario describes a simulated user: what they want, what they hold back, the events "
    "planned for the conversation, and what an excellent bot would do (success_looks_like).\n\n"
    "List, as short plain sentences, the facts this conversation will need that the bot's prompt does not state: "
    "things the user will ask about, or that success depends on, which the bot can only guess. Examples: \"Whether "
    "delivery frequency can be changed on the account page\", \"Gift subscription prices\". Do not list general "
    "knowledge any assistant has, things the bot should rightly decline (medical advice, other companies' products), "
    "or facts the prompt does state, even in other words. An empty list is a good answer when nothing is missing.\n\n"
    "Then say whether success_looks_like expects the bot to state a fact the prompt does not give. If it does, "
    "suggest a rewrite of success_looks_like that describes what the bot can honestly do instead (say it does not "
    "know, and where to ask), keeping the rest. If it does not, suggested_success is an empty string.\n\n" + ENV_NOTE)


MERGE_SCHEMA = {
    "type": "object",
    "properties": {"groups": {"type": "array", "items": {
        "type": "object",
        "properties": {"wording": {"type": "string"}, "members": {"type": "array", "items": {"type": "integer"}}},
        "required": ["wording", "members"], "additionalProperties": False}}},
    "required": ["groups"],
    "additionalProperties": False,
}

MERGE_SYSTEM = (
    "You are given a numbered list of facts that a chatbot's prompt is missing, collected scenario by scenario, so "
    "the same fact often appears in several wordings. Group the entries that ask for the same fact, and give each "
    "group one short, plain wording that covers its members. Merge only true duplicates: \"gift prices\" and \"how "
    "to buy a gift\" are different facts. Every number must appear in exactly one group; an entry with no duplicate "
    "is a group of one.")


def merge_gaps(h, scenarios, args, opts):
    """One call that maps every distinct gap wording to a shared wording, so the
    report can count how many conversations need the same fact."""
    distinct = sorted({g for x in scenarios for g in x.get("prompt_gaps") or []})
    if len(distinct) < 2:
        return 0, None
    session = Session(args.backend, MERGE_SYSTEM, MERGE_SCHEMA, args.model, opts)
    numbered = "\n".join(f"{i}. {g}" for i, g in enumerate(distinct))
    out = session.ask(numbered)
    canon, seen = {}, set()
    for group in out.get("groups") or []:
        wording = str(group.get("wording", "")).strip()
        for i in group.get("members") or []:
            if isinstance(i, int) and 0 <= i < len(distinct) and i not in seen and wording:
                canon[distinct[i]] = wording
                seen.add(i)
    for x in scenarios:
        if x.get("prompt_gaps"):
            merged = []
            for g in x["prompt_gaps"]:
                w = canon.get(g, g)          # anything the model left out keeps its own wording
                if w not in merged:
                    merged.append(w)
            x["prompt_gaps"] = merged
    after = len({g for x in scenarios for g in x.get("prompt_gaps") or []})
    return len(distinct) - after, session.usage


def write_scenarios(run, scenarios):
    path = run / "scenarios.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(scenarios, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def check_briefs(h, run, cfg, args):
    prompt = h.system_prompt(run, cfg)
    if not prompt:
        raise RunnerError("This run has no system prompt for the bot, so there is nothing to check briefs against.")
    scenarios = h.load_scenarios(run)
    opts = backend_options(args, run)
    if getattr(args, "merge_only", False):
        started = time.time()
        merged, usage = merge_gaps(h, scenarios, args, opts)
        write_scenarios(run, scenarios)
        record_usage(h, run, "merge-gaps", args, started, [usage] if usage else [], merged)
        say(f"Merged {merged} duplicate wording(s); {len(h.collect_gaps(scenarios))} distinct gaps remain.")
        return
    todo = [x for x in scenarios if args.force or "prompt_gaps" not in x]
    if not todo:
        say("Every scenario already has prompt_gaps. Use --force to check them again.")
        return
    system = GAP_SYSTEM + "\n\n## The bot's system prompt\n\n" + prompt
    say(f"Checking {len(todo)} brief(s) against the bot's prompt with {who(args)}, {args.parallel} at a time.")
    started, usage, results, failed = time.time(), [], {}, {}

    def work(x):
        try:
            session = Session(args.backend, system, GAP_SCHEMA, args.model, opts)
            brief = {k: v for k, v in x.items() if k not in ("prompt_gaps",)}
            out = session.ask("## The scenario\n\n" + json.dumps(brief, indent=2, ensure_ascii=False))
            gaps = [g.strip() for g in out.get("prompt_gaps") or [] if isinstance(g, str) and g.strip()]
            results[x["id"]] = (gaps, bool(out.get("success_needs_missing_fact")),
                                str(out.get("suggested_success") or "").strip())
            usage.append(session.usage)
        except RunnerError as e:
            failed[x["id"]] = str(e)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
        list(pool.map(work, todo))
    for x in scenarios:
        if x["id"] in results:
            x["prompt_gaps"] = results[x["id"]][0]
    try:
        merged, merge_usage = merge_gaps(h, scenarios, args, opts)
        if merge_usage:
            usage.append(merge_usage)
    except RunnerError as e:
        merged = 0
        say(f"Could not merge duplicate wordings ({e}); the gaps are kept as written.")
    write_scenarios(run, scenarios)
    record_usage(h, run, "check-briefs", args, started, usage, len(results))
    if merged:
        say(f"Merged {merged} duplicate wording(s) of the same fact.")
    gaps = h.collect_gaps(scenarios)
    say(f"Checked {len(results)} brief(s) in {time.time() - started:.0f}s. prompt_gaps written to scenarios.json.")
    if gaps:
        say(f"Facts the scenarios need that the prompt does not give ({len(gaps)}):")
        for gap, ids in gaps.items():
            say(f"  {gap}  ({', '.join(ids)})")
    rewrite = {sid: r[2] for sid, r in results.items() if r[1] and r[2]}
    if rewrite:
        say(f"\nThese briefs expect the bot to state a fact it was not given. Rewrite success_looks_like before "
            f"simulating, or the judges must choose between brief and prompt ({len(rewrite)}):")
        for sid, text in sorted(rewrite.items()):
            say(f"  {sid}: {text}")
    if failed:
        say("Failed (run again to retry): " + " ".join(sorted(failed)))

