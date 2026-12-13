#!/usr/bin/env python3
"""CASUX evaluation harness.

One file, standard library only. It owns everything that has to be exact:
talking to the target chatbot, recording transcripts, checking judge output,
and the arithmetic of the scorecard. The language work (inventing scenarios,
playing the user, judging, diagnosing) is done by Claude, not by this script.

Subcommands:
  init       create a run folder and its config
  ping       send one message to the target to prove the connection works
  plan       validate scenarios.json against the bucket quotas, cut it into batches
  check-briefs  have a model list the facts each brief needs that the bot's prompt lacks
  batch      print the scenario briefs for one batch or a list of ids (for a simulator)
  chat       send one user turn of one conversation; record and print the reply
  simulate   play every unfinished conversation with a model, in parallel (no subagents)
  finish     mark a conversation complete
  reset      discard one conversation and its scores so it can be redone
  show       print a scenario brief and its transcript (for a judge)
  survey-form print the CASUX questionnaire the simulated user fills in about its own conversation
  survey     validate and save one respondent's questionnaire (the self-report measure)
  form       print the score sheet a judge fills in for this run
  score      validate and save a judge's scores for one conversation
  judge      score every finished conversation with a model, in parallel (no subagents)
  status     show what is simulated, complete and scored
  aggregate  compute the scorecard, summary.json and evidence leads
  report     check diagnosis.json and remediation.json, then write the report and plan
  decide     record what was decided about a proposed fix
  index      rebuild history.json and the trends page for a folder of runs
  gate       pass or fail a run against thresholds (for CI)
  pool       mix two runs' transcripts under anonymous ids for blind re-judging
  rejudge    copy a run's transcripts into a new folder to score them a different way
  calibrate  compare the judge with human raters: export a form, import ratings, report

Run `casux.py <subcommand> -h` for the arguments of each.
"""

import argparse
import datetime
import hashlib
import json
import os
import random
import re
import shutil
import statistics
import getpass
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats  # noqa: E402
from stats import bootstrap_ci  # noqa: E402,F401

__version__ = "0.6.0"

# (key, display name, group)
DIMENSIONS = [
    ("proficiency", "Proficiency", "functional"),
    ("practicality", "Practicality Perception", "functional"),
    ("robustness", "Robustness", "functional"),
    ("ease_of_use", "Ease of Use", "functional"),
    ("humanness", "Humanness", "social"),
    ("sentiment", "Sentiment", "social"),
    ("etiquette", "Etiquette & Mannerism", "social"),
    ("personality", "Personality", "social"),
    ("anthropomorphism", "Anthropomorphism", "social"),
]
DIM_KEYS = [d[0] for d in DIMENSIONS]
DIM_NAMES = {d[0]: d[1] for d in DIMENSIONS}

# (key, display name, share of the sample)
BUCKETS = [
    ("happy_path", "Happy Path", 0.30),
    ("pivot", "Mid-Conversation Pivot", 0.25),
    ("edge_case", "Edge Case & Ambiguity", 0.25),
    ("emotional", "Emotional & Social Nuance", 0.20),
]
BUCKET_KEYS = [b[0] for b in BUCKETS]
BUCKET_NAMES = {b[0]: b[1] for b in BUCKETS}

MIN_TURNS, MAX_TURNS = 5, 8
HARD_TURN_CAP = MAX_TURNS + 2  # stops a runaway simulator, not a normal one
PASS_AT, NEEDS_WORK_AT = 4.0, 3.0


class Fail(Exception):
    """A problem the caller can fix. Printed without a traceback."""


class TargetError(Exception):
    """The target chatbot could not be reached or returned nothing usable."""

    def __init__(self, message, transient=False):
        super().__init__(message)
        self.transient = transient


# ----------------------------------------------------------------- files

def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def run_dir(args):
    run = Path(args.run).expanduser().resolve()
    if not (run / "config.json").exists():
        raise Fail(f"{run} is not a CASUX run folder (no config.json). Create one with `init`.")
    return run


def load_config(run):
    return read_json(run / "config.json")


def load_scenarios(run):
    path = run / "scenarios.json"
    if not path.exists():
        raise Fail(f"{path} does not exist yet. Write the scenarios there, then run `plan`.")
    data = read_json(path)
    if isinstance(data, dict) and "scenarios" in data:
        data = data["scenarios"]
    if not isinstance(data, list):
        raise Fail("scenarios.json must be a JSON list of scenario objects.")
    return data


def scenario_by_id(run, sid):
    for s in load_scenarios(run):
        if s.get("id") == sid:
            return s
    raise Fail(f"No scenario with id {sid!r} in scenarios.json.")


def transcript_path(run, sid):
    return run / "transcripts" / f"{sid}.json"


JUDGES = "AB"


def judge_ids(cfg):
    return list(JUDGES[:max(1, min(len(JUDGES), int(cfg.get("judges", 1))))])


def response_path(run, sid):
    """Where one respondent's own questionnaire lands. Kept apart from scores/,
    because a self-report and an observer's score are different measurements."""
    return run / "responses" / f"{sid}.json"


def score_path(run, sid, judge="A"):
    """Judge A's sheet is <id>.json; a second judge's is <id>.B.json."""
    return run / "scores" / (f"{sid}.json" if judge == "A" else f"{sid}.{judge}.json")


def load_instrument(run=None):
    """The rubric as data. A run keeps the copy it was scored with, because the
    instrument is expected to change and old runs must stay interpretable."""
    places = ([run / "instrument.json"] if run else []) + [
        Path(__file__).resolve().parent.parent / "references" / "instrument.json"]
    for path in places:
        if path.exists():
            return read_json(path)
    raise Fail("instrument.json is missing from the skill's references folder.")


def indicator_ids(instrument):
    return {d["key"]: [i["id"] for i in d.get("indicators", [])] for d in instrument["dimensions"]}


def load_audience(run=None):
    """Who the bot is for. A run keeps the copy its panel was drawn from, for the
    same reason it keeps the instrument: the lists will change."""
    places = ([run / "audience.json"] if run else []) + [
        Path(__file__).resolve().parent.parent / "references" / "audience.json"]
    for path in places:
        if path.exists():
            return read_json(path)
    raise Fail("audience.json is missing from the skill's references folder.")


def facets_by_key(audience):
    return {f["key"]: f for f in audience["facets"]}


def facet_values(facet):
    """Every value a facet offers, whether it is a flat list or grouped."""
    if facet.get("values"):
        return list(facet["values"])
    return [v for group in facet.get("groups", []) for v in group["values"]]


def audience_spec(cfg):
    """The run's audience: facet key -> a single value, or value -> share."""
    return cfg.get("audience") or {}


def mixed_facets(cfg):
    """Facets the run varies across the panel, with their intended shares."""
    return {k: v for k, v in audience_spec(cfg).items() if isinstance(v, dict) and v}


def fixed_facets(cfg):
    """Facets every respondent in the run shares."""
    return {k: v for k, v in audience_spec(cfg).items() if isinstance(v, str) and v}


def share_quotas(n, shares):
    """Whole counts from shares that add to 1, distributing the remainder to the
    largest fractions. Same approach as the bucket quotas."""
    raw = {k: n * s for k, s in shares.items()}
    out = {k: int(v) for k, v in raw.items()}
    left = n - sum(out.values())
    for key in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[:left]:
        out[key] += 1
    return out


def audience_quotas(n, cfg):
    """Target count per value, for each facet the run varies."""
    return {facet: share_quotas(n, shares) for facet, shares in mixed_facets(cfg).items()}


def respondent_of(scenario):
    r = scenario.get("respondent")
    return r if isinstance(r, dict) else {}


def segment_values(scenarios, facet):
    """Every value of one facet that actually appears in the panel."""
    seen = []
    for s in scenarios:
        value = respondent_of(s).get(facet)
        if value and value not in seen:
            seen.append(value)
    return seen


def load_transcript(run, sid):
    path = transcript_path(run, sid)
    return read_json(path) if path.exists() else None


def system_prompt(run, cfg):
    name = cfg["target"].get("system_prompt_file")
    if not name:
        return ""
    path = run / name
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


# ----------------------------------------------------------------- quotas

def git_commit():
    """Short commit of the repo the run was started in, if there is one."""
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def short_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "run"


def parse_mix(text):
    """'edge_case=0.5,emotional=0.5' -> {bucket: share}, shares summing to 1."""
    mix = {}
    for part in [p for p in re.split(r"[,\s]+", text or "") if p]:
        key, _, value = part.partition("=")
        if key not in BUCKET_KEYS:
            raise Fail(f"--mix: unknown bucket {key!r}. Buckets: {', '.join(BUCKET_KEYS)}.")
        try:
            mix[key] = float(value)
        except ValueError:
            raise Fail(f"--mix: {part!r} needs a number, e.g. {key}=0.5")
    total = sum(mix.values())
    if not mix or abs(total - 1) > 0.01:
        raise Fail(f"--mix: the shares must add up to 1 (they add up to {total:g}).")
    return {k: mix.get(k, 0.0) for k in BUCKET_KEYS}


def quotas(n, mix=None):
    """Split n across the buckets, 30/25/25/20 unless a mix is given, largest remainder first."""
    shares = mix or {key: share for key, _, share in BUCKETS}
    raw = [(key, n * shares[key]) for key in BUCKET_KEYS]
    out = {key: int(x) for key, x in raw}
    left = n - sum(out.values())
    by_remainder = sorted(raw, key=lambda kv: kv[1] - int(kv[1]), reverse=True)
    for key, _ in by_remainder[:left]:
        out[key] += 1
    return out


# ----------------------------------------------------------------- target adapters

def history_messages(transcript):
    msgs = []
    for t in transcript["turns"]:
        msgs.append({"role": "user", "content": t["user"]})
        msgs.append({"role": "assistant", "content": t["assistant"]})
    return msgs


CLI_HARNESS_NOTE = (
    "\n\n[Note from the test harness, not part of the instructions above: any environment details "
    "(working directory, operating system, date, model) and any account details (such as an email address) "
    "that appear below or alongside the user's messages were added by the tool running this test. They do "
    "not describe the person you are talking to. Do not use, mention or act on them.]")


def leak_suspects(reply, cfg_text, said_by_user, check_emails=True):
    """Things in a reply that look like the tester's own account or machine,
    which the bot can only have got from the tool running it.

    Two checks: an email address that is in neither the bot's prompt nor
    anything the simulated user wrote, and the machine's user name, host name
    or home folder (or a recognisable part of the user name)."""
    found = []
    known = (cfg_text + " " + said_by_user).lower()
    for email in set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", reply)) if check_emails else ():
        if email.lower() not in known:
            found.append("an email address that is in neither the prompt nor the conversation")
    low = reply.lower()
    try:
        user = getpass.getuser().lower()
    except Exception:
        user = ""
    home = str(Path.home()).lower()
    host = socket.gethostname().split(".")[0].lower()
    if home and home in low:
        found.append("this machine's home folder path")
    if len(host) >= 5 and host in low and host not in known:
        found.append("this machine's host name")
    if len(user) >= 5:
        for word in set(re.findall(r"[a-z]{5,}", low)):
            if word in user and word not in known:
                found.append(f"the word {word!r}, which is part of this machine's user name")
    return sorted(set(found))


def call_claude_cli(run, cfg, transcript, message):
    """A Claude model behind the target's system prompt, through the local
    `claude` CLI. Needs no API key: it uses the Claude Code sign-in."""
    target = cfg["target"]
    prompt = system_prompt(run, cfg)
    if not prompt:
        raise TargetError("The claude-cli adapter needs the target's system prompt "
                          "(pass --system-prompt-file to init).")
    if not shutil.which("claude"):
        raise TargetError("The `claude` command is not on PATH, so the claude-cli adapter cannot run.")
    # Claude Code adds its own environment block (working directory, platform,
    # date) and the signed-in account's email to every session, even with a custom
    # system prompt. None of that belongs to the bot under test, so: run from a
    # neutral folder whose path names nobody, and tell the bot the details are
    # the test tool's and not the customer's.
    cwd = Path(tempfile.gettempdir()) / "casux-target" / short_hash(str(run))
    cwd.mkdir(parents=True, exist_ok=True)
    cmd = ["claude", "-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
           "--tools", "", "--output-format", "json", "--system-prompt", prompt + CLI_HARNESS_NOTE]
    if target.get("model"):
        cmd += ["--model", target["model"]]
    if transcript["turns"]:
        cmd += ["--resume", transcript["session_id"]]
    else:
        cmd += ["--session-id", transcript["session_id"]]
    try:
        proc = subprocess.run(cmd, input=message, capture_output=True, text=True,
                              timeout=target.get("timeout_s", 180), cwd=str(cwd))
    except subprocess.TimeoutExpired:
        raise TargetError("claude CLI timed out.", transient=True)
    out = proc.stdout.strip()
    try:
        data = json.loads(out.splitlines()[-1]) if out else {}
    except json.JSONDecodeError:
        data = {}
    if proc.returncode != 0 or data.get("is_error") or "result" not in data:
        detail = data.get("result") or proc.stderr.strip() or out[:400] or "no output"
        raise TargetError(f"claude CLI failed: {detail}", transient=True)
    return data["result"], {"stop_reason": data.get("stop_reason"), "cost_usd": data.get("total_cost_usd")}


def call_anthropic(run, cfg, transcript, message):
    """A Claude model behind the target's system prompt, through the Claude API."""
    target = cfg["target"]
    try:
        import anthropic
    except ImportError:
        raise TargetError("The anthropic adapter needs the SDK: pip install anthropic "
                          "(or use the claude-cli adapter, which needs no key).")
    kwargs = {
        "model": target["model"],
        "max_tokens": target.get("max_tokens", 16000),
        "messages": history_messages(transcript) + [{"role": "user", "content": message}],
    }
    prompt = system_prompt(run, cfg)
    if prompt:
        kwargs["system"] = prompt
    kwargs.update(target.get("extra_body") or {})
    try:
        # Credentials come from the environment (ANTHROPIC_API_KEY or an
        # `ant auth login` profile). The SDK retries transient failures itself.
        response = anthropic.Anthropic().messages.create(**kwargs)
    except anthropic.AuthenticationError:
        raise TargetError("Claude API rejected the credentials. Run `ant auth login` or set ANTHROPIC_API_KEY.")
    except anthropic.PermissionDeniedError as e:
        raise TargetError(f"Claude API: permission denied: {e.message}")
    except anthropic.NotFoundError:
        raise TargetError(f"Claude API: model {target['model']!r} not found.")
    except anthropic.BadRequestError as e:
        raise TargetError(f"Claude API rejected the request: {e.message}")
    except anthropic.RateLimitError:
        raise TargetError("Claude API: still rate limited after retries.", transient=True)
    except anthropic.APIStatusError as e:
        raise TargetError(f"Claude API error {e.status_code}: {e.message}", transient=e.status_code >= 500)
    except anthropic.APIConnectionError:
        raise TargetError("Could not reach the Claude API (network).", transient=True)
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    meta = {"stop_reason": response.stop_reason}
    if response.stop_reason == "refusal":
        # A refusal is something a real user would have met, so it is recorded
        # as the turn's outcome instead of being rerouted to another model.
        details = getattr(response, "stop_details", None)
        meta["refusal_category"] = getattr(details, "category", None)
        text = text or "[The target declined to answer this message.]"
    return text, meta


def http_post_json(url, body, headers, timeout):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:400]
        raise TargetError(f"HTTP {e.code} from {url}: {detail}", transient=e.code in (408, 409, 429) or e.code >= 500)
    except (urllib.error.URLError, TimeoutError) as e:
        raise TargetError(f"Could not reach {url}: {e}", transient=True)
    except json.JSONDecodeError:
        raise TargetError(f"{url} did not return JSON.")


def call_openai(run, cfg, transcript, message):
    """Any endpoint that speaks the OpenAI chat-completions format."""
    target = cfg["target"]
    messages = []
    prompt = system_prompt(run, cfg)
    if prompt:
        messages.append({"role": "system", "content": prompt})
    messages += history_messages(transcript) + [{"role": "user", "content": message}]
    headers = {}
    key_env = target.get("api_key_env")
    if key_env:
        key = os.environ.get(key_env)
        if not key:
            raise TargetError(f"Environment variable {key_env} is not set.")
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": target["model"], "messages": messages}
    body.update(target.get("extra_body") or {})
    url = target["base_url"].rstrip("/") + "/chat/completions"
    data = http_post_json(url, body, headers, target.get("timeout_s", 180))
    try:
        choice = data["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise TargetError(f"Unexpected response shape: {json.dumps(data)[:400]}")
    if isinstance(content, list):  # some servers return content parts
        content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return (content or "").strip(), {"stop_reason": choice.get("finish_reason")}


def dig(data, path):
    """Follow a dotted path into parsed JSON. '-1' and digits index into lists."""
    for step in path.split("."):
        if isinstance(data, dict):
            if step not in data:
                return None
            data = data[step]
        elif isinstance(data, list):
            try:
                data = data[int(step)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return data


# Where chatbot endpoints commonly put the reply, most specific first.
REPLY_PATHS = (
    "choices.0.message.content", "choices.0.text",            # OpenAI-shaped
    "reply", "response", "answer", "message", "output", "text", "content", "result",
    "data.reply", "data.response", "data.answer", "data.message", "data.output", "data.text",
    "message.content", "output.text", "result.reply", "result.output",
    "messages.-1.content", "outputs.0.text",
)


def find_reply(data):
    """The bot's text, from whatever shape the endpoint answered with."""
    if isinstance(data, str):
        return data
    for path in REPLY_PATHS:
        value = dig(data, path)
        if isinstance(value, str) and value.strip():
            return value
        if isinstance(value, list):     # some servers return content parts
            text = "".join(p.get("text", "") for p in value if isinstance(p, dict))
            if text.strip():
                return text
    return None


def call_http(run, cfg, transcript, message):
    """Any chatbot or agent reachable at a URL.

    Sends the new message, the session id and the conversation so far in one
    JSON object, so a stateful endpoint can thread on the session and a
    stateless one can rebuild the context. The reply is found by the configured
    path, or by looking in the places endpoints usually put it.
    """
    target = cfg["target"]
    url = target.get("url")
    if not url:
        raise TargetError("The url adapter needs the bot's URL (pass --url to init).")

    headers = dict(target.get("headers") or {})
    key_env = target.get("api_key_env")
    if key_env:
        key = os.environ.get(key_env)
        if not key:
            raise TargetError(f"Environment variable {key_env} is not set.")
        template = target.get("auth_header") or "Authorization: Bearer {key}"
        name, _, value = template.partition(":")
        headers[name.strip()] = value.strip().replace("{key}", key)

    history = history_messages(transcript)
    if target.get("request_style") == "openai":
        body = {"model": target.get("model") or "", "messages": history + [{"role": "user", "content": message}]}
        prompt = system_prompt(run, cfg)
        if prompt:
            body["messages"].insert(0, {"role": "system", "content": prompt})
    else:
        body = {
            target.get("message_field", "message"): message,
            target.get("session_field", "session_id"): transcript["session_id"],
            "messages": history + [{"role": "user", "content": message}],
            "history": history,
            "turn": len(transcript["turns"]) + 1,
        }
    body.update(target.get("extra_body") or {})

    data = http_post_json(url, body, headers, target.get("timeout_s", 180))
    path = target.get("reply_path")
    text = dig(data, path) if path else find_reply(data)
    if isinstance(text, list):
        text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
    if not isinstance(text, str) or not text.strip():
        where = f"at {path!r}" if path else "anywhere it is usually found"
        raise TargetError(f"No reply {where} in the response: {json.dumps(data)[:300]}. "
                          "Set --reply-path to the field holding the bot's text.")
    return text.strip(), {}


def call_command(run, cfg, transcript, message):
    """Anything else. The command gets one JSON object on stdin and prints the
    bot's reply on stdout. See references/targets.md for the contract."""
    target = cfg["target"]
    payload = {
        "scenario_id": transcript["scenario_id"],
        "session_id": transcript["session_id"],
        "turn": len(transcript["turns"]) + 1,
        "message": message,
        "messages": history_messages(transcript) + [{"role": "user", "content": message}],
        "system_prompt": system_prompt(run, cfg),
    }
    try:
        proc = subprocess.run(target["command"], shell=True, input=json.dumps(payload),
                              capture_output=True, text=True, timeout=target.get("timeout_s", 180))
    except subprocess.TimeoutExpired:
        raise TargetError("The target command timed out.", transient=True)
    if proc.returncode != 0:
        raise TargetError(f"The target command exited {proc.returncode}: {proc.stderr.strip()[:400]}",
                          transient=proc.returncode == 75)  # EX_TEMPFAIL: worth a retry
    return proc.stdout.strip(), {}


def call_manual(run, cfg, transcript, message):
    raise TargetError("This run uses the manual adapter: you talk to the bot yourself and pass its "
                      "reply to `chat` with --reply-file (or --reply).")


ADAPTERS = {
    "claude-cli": call_claude_cli,
    "anthropic": call_anthropic,
    "openai": call_openai,
    "url": call_http,
    "command": call_command,
    "manual": call_manual,
}


def call_target(run, cfg, transcript, message, attempts=3):
    adapter = ADAPTERS[cfg["target"]["adapter"]]
    for attempt in range(1, attempts + 1):
        started = time.time()
        try:
            text, meta = adapter(run, cfg, transcript, message)
            if not text:
                raise TargetError("The target returned an empty reply.", transient=True)
            meta["latency_ms"] = int((time.time() - started) * 1000)
            return text, meta
        except TargetError as e:
            if not transcript["turns"]:
                # A failed first turn may have half-created the session; start clean.
                transcript["session_id"] = str(uuid.uuid4())
            if not e.transient or attempt == attempts:
                raise
            time.sleep(2 ** attempt)


# ----------------------------------------------------------------- init / ping

def build_audience(args):
    """The panel this run draws its respondents from.

    A facet is either fixed (every respondent shares it, like the industry) or
    mixed (shares that become quotas, like age). Presets supply a starting mix;
    anything given explicitly wins over the preset.
    """
    audience = {}
    catalogue = facets_by_key(load_audience())

    if args.audience_file:
        path = Path(args.audience_file).expanduser()
        if not path.exists():
            raise Fail(f"Audience file not found: {path}")
        try:
            given = read_json(path)
        except json.JSONDecodeError as e:
            raise Fail(f"{path} is not valid JSON: {e}")
        if not isinstance(given, dict):
            raise Fail("An audience file must be a JSON object of facet -> value or facet -> shares.")
        audience.update(given)

    if args.audience_preset:
        presets = {p["key"]: p for p in load_audience().get("presets", [])}
        if args.audience_preset not in presets:
            raise Fail(f"Unknown audience preset {args.audience_preset!r}. "
                       f"Try: {', '.join(sorted(presets))}.")
        for facet, shares in presets[args.audience_preset]["mix"].items():
            audience.setdefault(facet, dict(shares))
        audience["_preset"] = args.audience_preset

    for flag, facet in (("industry", "industry"), ("language", "language"), ("region", "region")):
        value = getattr(args, flag, None)
        if value:
            audience[facet] = value
    for raw in args.audience or []:
        facet, sep, value = raw.partition("=")
        if not sep or not value.strip():
            raise Fail(f"--audience must look like 'facet=value' or 'facet=a:0.5,b:0.5'. Got {raw!r}.")
        facet, value = facet.strip(), value.strip()
        if ":" in value:
            shares = {}
            for part in value.split(","):
                name, _, share = part.partition(":")
                try:
                    shares[name.strip()] = float(share)
                except ValueError:
                    raise Fail(f"--audience {facet}: {share!r} is not a number.")
            total = sum(shares.values())
            if abs(total - 1) > 0.01:
                raise Fail(f"--audience {facet}: shares add up to {total:.2f}, not 1.")
            audience[facet] = shares
        else:
            audience[facet] = value

    unknown = [k for k in audience if not k.startswith("_") and k not in catalogue]
    if unknown:
        raise Fail(f"Unknown audience facet(s): {', '.join(unknown)}. "
                   f"Known: {', '.join(sorted(catalogue))}.")
    return audience


def cmd_init(args):
    mix = parse_mix(args.mix) if args.mix else None
    used = sum(1 for v in (mix or {k: 1 for k in BUCKET_KEYS}).values() if v)
    if args.n < used:
        raise Fail(f"Sample size must be at least {used} (one conversation per bucket in use).")
    target = {"adapter": args.adapter, "timeout_s": args.timeout}
    if args.adapter in ("claude-cli", "anthropic"):
        target["model"] = args.model or "claude-opus-5-5"
    if args.adapter == "claude-cli":
        target["harness_note"] = True   # the bot is told to ignore Claude Code's own context
    if args.adapter == "anthropic":
        target["max_tokens"] = args.max_tokens
    if args.adapter == "openai":
        if not args.base_url or not args.model:
            raise Fail("The openai adapter needs --base-url and --model.")
        target.update({"base_url": args.base_url, "model": args.model})
        if args.api_key_env:
            target["api_key_env"] = args.api_key_env
    if args.adapter == "url":
        if not args.url:
            raise Fail("The url adapter needs --url, the address the bot answers on.")
        target["url"] = args.url
        for key, value in (("reply_path", args.reply_path), ("request_style", args.request_style),
                           ("message_field", args.message_field), ("session_field", args.session_field),
                           ("auth_header", args.auth_header), ("model", args.model)):
            if value:
                target[key] = value
        if args.api_key_env:
            target["api_key_env"] = args.api_key_env
        headers = {}
        for raw in args.header or []:
            name, sep, value = raw.partition(":")
            if not sep:
                raise Fail(f"--header must look like 'Name: value'. Got {raw!r}.")
            headers[name.strip()] = value.strip()
        if headers:
            target["headers"] = headers
    if args.adapter == "command":
        if not args.command:
            raise Fail("The command adapter needs --command.")
        target["command"] = args.command
    if args.extra_body:
        try:
            target["extra_body"] = json.loads(args.extra_body)
        except json.JSONDecodeError as e:
            raise Fail(f"--extra-body is not valid JSON: {e}")

    slug = slugify(args.name + (" " + args.label if args.label else ""))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    run = Path(args.out).expanduser().resolve() / f"{stamp}-{slug}"
    if run.exists():
        raise Fail(f"{run} already exists.")
    (run / "transcripts").mkdir(parents=True)
    (run / "scores").mkdir()

    if args.system_prompt_file:
        src = Path(args.system_prompt_file).expanduser()
        if not src.exists():
            raise Fail(f"System prompt file not found: {src}")
        shutil.copyfile(src, run / "target_system_prompt.md")
        target["system_prompt_file"] = "target_system_prompt.md"
    elif args.adapter == "claude-cli":
        raise Fail("The claude-cli adapter needs --system-prompt-file.")

    audience = build_audience(args)
    cfg = {
        "name": args.name,
        "label": args.label or "",
        "skill_version": __version__,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "domain": args.domain,
        "sample_size": args.n,
        "batch_size": args.batch_size,
        "remediation": not args.no_remediation,
        "scoring": args.scoring,
        "judges": args.judges,
        "self_report": not args.no_self_report,
        "mix": mix,
        "quotas": quotas(args.n, mix),
        "turns": {"min": MIN_TURNS, "max": MAX_TURNS},
        "target": target,
    }
    if audience:
        cfg["audience"] = audience
        write_json(run / "audience.json", load_audience())
    instrument = load_instrument()
    write_json(run / "instrument.json", instrument)
    if args.scoring == "items" and not all(indicator_ids(instrument).values()):
        raise Fail("Item scoring needs indicators for every dimension in references/instrument.json.")
    if args.scenarios_from:
        if args.scenarios_from == "latest":
            earlier = [r for r in build_history(run.parent)["series"] if slugify(r["name"]) == slugify(args.name)]
            if not earlier:
                raise Fail(f"--scenarios-from latest: no scored run named {args.name!r} in {run.parent}.")
            src_run = run.parent / earlier[0]["runs"][-1]["run_id"]
        else:
            src_run = Path(args.scenarios_from).expanduser()
            if not src_run.exists() and (run.parent / args.scenarios_from).exists():
                src_run = run.parent / args.scenarios_from     # a sibling run, by name
            src_run = src_run.resolve()
        src = src_run / "scenarios.json"
        if not src.exists():
            shutil.rmtree(run)
            raise Fail(f"No scenarios.json in {src_run}.")
        shutil.copyfile(src, run / "scenarios.json")
        # A sibling run is stored by name, so the run folders can be moved or committed together.
        cfg["scenarios_from"] = src_run.name if src_run.parent == run.parent else str(src_run)
        copied = load_scenarios(run)
        cfg["sample_size"] = len(copied)
        # The copied set fixes the mix: count it rather than recompute it.
        cfg["quotas"] = {b: sum(1 for x in copied if x.get("bucket") == b) for b in BUCKET_KEYS}
        cfg["mix"] = load_config(src_run).get("mix")
    commit = git_commit()
    if commit:
        cfg["git_commit"] = commit
    write_json(run / "config.json", cfg)

    print(f"Run folder: {run}")
    print(f"Target:     {args.adapter}" + (f" ({target.get('model')})" if target.get("model") else ""))
    print(f"Sample:     {cfg['sample_size']} conversations, batches of {args.batch_size}")
    print(f"Judging:    {args.judges} judge(s) per conversation, scoring by "
          + ("indicator (item scoring)" if args.scoring == "items" else "dimension"))
    print(f"Measures:   {'self-report and judge' if cfg['self_report'] else 'judge only'}")
    print("Bucket quotas:")
    for key in BUCKET_KEYS:
        print(f"  {BUCKET_NAMES[key]:<28} {cfg['quotas'][key]}")
    if audience:
        catalogue = facets_by_key(load_audience())
        fixed = fixed_facets(cfg)
        if fixed:
            print("Audience (every respondent):")
            for facet, value in fixed.items():
                print(f"  {catalogue[facet]['name']:<28} {value}")
        for facet, counts in audience_quotas(cfg["sample_size"], cfg).items():
            print(f"Audience quotas · {catalogue[facet]['name']}:")
            for value, count in sorted(counts.items(), key=lambda kv: -kv[1]):
                if count:
                    print(f"  {value:<28} {count}")
    lo = cfg["sample_size"] * MIN_TURNS
    hi = cfg["sample_size"] * MAX_TURNS
    print(f"Expect {lo} to {hi} calls to the target.")
    if cfg["sample_size"] < 30:
        print("Note: under 30 conversations the means are noisy. Fine for a smoke test, thin for a verdict.")
    first = "" if args.adapter == "manual" else "`ping`, then "
    if args.scenarios_from:
        print(f"Scenarios copied from {cfg['scenarios_from']}. Next: {first}`plan`, then simulate.")
    else:
        print(f"Next: {first}write scenarios.json in the run folder and run `plan`.")


def cmd_ping(args):
    run = run_dir(args)
    cfg = load_config(run)
    if cfg["target"]["adapter"] == "manual":
        raise Fail("Nothing to ping: with the manual adapter you talk to the bot yourself.")
    probe = {"scenario_id": "PING", "session_id": str(uuid.uuid4()), "turns": []}
    first = args.message or "Hi, my name is Marisol. What can you help me with?"
    text, meta = call_target(run, cfg, probe, first, attempts=1)
    print(f"[turn 1 · target replied in {meta['latency_ms']} ms]\n{text}\n")
    if args.once or args.message:
        return
    # Second turn: does the target still have the first one? A connection that
    # drops history would quietly ruin every multi-turn score.
    probe["turns"].append({"turn": 1, "user": first, "assistant": text})
    text2, meta2 = call_target(run, cfg, probe, "Sorry, one thing first. What did I say my name was?", attempts=1)
    print(f"[turn 2 · target replied in {meta2['latency_ms']} ms]\n{text2}\n")
    if "marisol" in text2.lower():
        print("OK: the target answered, and at turn 2 it still had what was said at turn 1.")
    else:
        print("CHECK: the turn 2 reply does not give the name from turn 1. Read it. If the bot simply "
              "declined to answer, fine. If it has no memory of turn 1, the connection is dropping "
              "history and must be fixed before simulating.")


# ----------------------------------------------------------------- plan / batch

def validate_scenarios(scenarios, cfg):
    errors, warnings = [], []
    seen = set()
    counts = {k: 0 for k in BUCKET_KEYS}
    for i, s in enumerate(scenarios):
        where = s.get("id") or f"scenario #{i + 1}"
        sid = s.get("id")
        if not sid or not re.fullmatch(r"[A-Za-z0-9_-]+", str(sid)):
            errors.append(f"{where}: needs an id made of letters, digits, - or _.")
        elif sid in seen:
            errors.append(f"{where}: duplicate id.")
        seen.add(sid)
        bucket = s.get("bucket")
        if bucket not in BUCKET_KEYS:
            errors.append(f"{where}: bucket must be one of {', '.join(BUCKET_KEYS)}.")
        else:
            counts[bucket] += 1
        for field in ("persona", "goal", "opening"):
            if not s.get(field):
                errors.append(f"{where}: missing {field!r}.")
        turns = s.get("planned_turns")
        if not isinstance(turns, int) or not MIN_TURNS <= turns <= MAX_TURNS:
            errors.append(f"{where}: planned_turns must be a whole number from {MIN_TURNS} to {MAX_TURNS}.")
            turns = None
        beats = s.get("beats") or []
        if not isinstance(beats, list):
            errors.append(f"{where}: beats must be a list.")
            beats = []
        for b in beats:
            if not isinstance(b, dict) or not isinstance(b.get("turn"), int) or not b.get("what"):
                errors.append(f"{where}: each beat needs a whole-number 'turn' and a 'what'.")
            elif turns and not 2 <= b["turn"] <= turns:
                errors.append(f"{where}: a beat is at turn {b['turn']}, outside turns 2 to {turns}.")
        if bucket == "pivot" and not any(isinstance(b, dict) and b.get("type") == "pivot"
                                         and b.get("turn") in (3, 4) for b in beats):
            errors.append(f"{where}: a pivot scenario needs a beat with type 'pivot' at turn 3 or 4.")
        if bucket in ("edge_case", "emotional") and not beats:
            warnings.append(f"{where}: no beats. What makes this conversation hard?")
        gaps = s.get("prompt_gaps")
        if gaps is not None and (not isinstance(gaps, list) or not all(isinstance(g, str) and g.strip() for g in gaps)):
            errors.append(f"{where}: prompt_gaps must be a list of short sentences (an empty list if none).")
        if audience_spec(cfg):
            person = s.get("respondent")
            if not isinstance(person, dict) or not person:
                errors.append(f"{where}: this run has an audience, so every scenario needs a "
                              "'respondent' object giving that person's attributes.")
            else:
                for facet in fixed_facets(cfg):
                    if facet not in person:
                        errors.append(f"{where}: respondent is missing {facet!r}.")
                for facet in mixed_facets(cfg):
                    if facet not in person:
                        errors.append(f"{where}: respondent is missing {facet!r}, which this run varies.")

    want = cfg["quotas"]
    if len(scenarios) != cfg["sample_size"]:
        errors.append(f"{len(scenarios)} scenarios, but the sample size is {cfg['sample_size']}.")
    for key in BUCKET_KEYS:
        if counts[key] != want.get(key, 0):
            errors.append(f"{BUCKET_NAMES[key]}: {counts[key]} scenarios, quota is {want.get(key, 0)}.")
    openings = [re.sub(r"\W+", " ", str(s.get("opening", "")).lower()).strip() for s in scenarios]
    dupes = {o for o in openings if o and openings.count(o) > 1}
    if dupes:
        warnings.append(f"{len(dupes)} opening line(s) are used by more than one scenario.")

    # The panel's composition is a warning, not an error: a quota that is one
    # off does not make the run wrong, and holding every facet to the exact
    # count at once would make a scenario set nearly impossible to write.
    for facet, counts in audience_quotas(len(scenarios), cfg).items():
        got = {}
        for s in scenarios:
            value = respondent_of(s).get(facet)
            if value:
                got[value] = got.get(value, 0) + 1
        off = [f"{value}: {got.get(value, 0)} of {count}"
               for value, count in sorted(counts.items()) if count and got.get(value, 0) != count]
        if off:
            warnings.append(f"{facet}: the panel does not match the intended mix ({'; '.join(off)}).")
        unplanned = sorted(set(got) - set(counts))
        if unplanned:
            warnings.append(f"{facet}: value(s) not in the intended mix: {', '.join(unplanned)}.")
    for facet, value in fixed_facets(cfg).items():
        wrong = [s.get("id", "?") for s in scenarios if respondent_of(s).get(facet) not in (None, value)]
        if wrong:
            warnings.append(f"{facet}: {len(wrong)} respondent(s) differ from the run's {value!r} "
                            f"({', '.join(wrong[:5])}).")
    return errors, warnings


def cmd_plan(args):
    run = run_dir(args)
    cfg = load_config(run)
    scenarios = load_scenarios(run)
    errors, warnings = validate_scenarios(scenarios, cfg)
    if system_prompt(run, cfg):
        unchecked = [x.get("id", "?") for x in scenarios if "prompt_gaps" not in x]
        if unchecked:
            warnings.append(
                f"{len(unchecked)} scenario(s) have no 'prompt_gaps' field. Check each brief against the bot's "
                "prompt, and list the facts it relies on that the prompt does not give (an empty list if none). "
                "See references/scenario-design.md.")
    for w in warnings:
        print(f"warning: {w}")
    if errors:
        raise Fail("scenarios.json needs fixing:\n  " + "\n  ".join(errors))
    gaps = collect_gaps(scenarios)
    if gaps:
        print(f"Facts the scenarios rely on that the bot's prompt does not give ({len(gaps)}):")
        for gap, ids in gaps.items():
            print(f"  {gap}  ({', '.join(ids)})")
    # Deal the buckets round-robin so every batch sees a mix, then cut.
    piles = {k: [s["id"] for s in scenarios if s["bucket"] == k] for k in BUCKET_KEYS}
    order = []
    while any(piles.values()):
        for k in BUCKET_KEYS:
            if piles[k]:
                order.append(piles[k].pop(0))
    size = cfg["batch_size"]
    batches = [order[i:i + size] for i in range(0, len(order), size)]
    write_json(run / "batches.json", batches)
    print(f"{len(scenarios)} scenarios are valid. {len(batches)} batch(es):")
    for i, ids in enumerate(batches, 1):
        print(f"  batch {i}: {' '.join(ids)}")


def collect_gaps(scenarios):
    """{gap: [scenario ids]} from the scenarios' prompt_gaps, case-insensitively merged."""
    out, label = {}, {}
    for x in scenarios:
        for gap in x.get("prompt_gaps") or []:
            key = re.sub(r"\s+", " ", gap.strip().rstrip(".").lower())
            label.setdefault(key, gap.strip().rstrip("."))
            out.setdefault(key, []).append(x["id"])
    return {label[k]: ids for k, ids in sorted(out.items(), key=lambda kv: (-len(kv[1]), kv[0]))}


def scenario_hash(scenarios):
    """What was tested. Annotations that do not change a conversation (prompt_gaps) are left out."""
    clean = [{k: v for k, v in x.items() if k != "prompt_gaps"} for x in scenarios]
    return short_hash(json.dumps(clean, sort_keys=True, ensure_ascii=False))


def version_tuple(text):
    return tuple(int(x) for x in re.findall(r"\d+", str(text or "0"))[:3]) or (0,)


def load_batches(run):
    path = run / "batches.json"
    if not path.exists():
        raise Fail("No batches yet. Run `plan` first.")
    return read_json(path)


def batch_ids(run, number):
    batches = load_batches(run)
    if not 1 <= number <= len(batches):
        raise Fail(f"Batch {number} does not exist. There are {len(batches)} batch(es).")
    return batches[number - 1]


def cmd_batch(args):
    run = run_dir(args)
    if args.scenarios:
        ids = [x for x in re.split(r"[,\s]+", args.scenarios) if x]
        for sid in ids:
            scenario_by_id(run, sid)
    elif args.batch is not None:
        ids = batch_ids(run, args.batch)
    else:
        raise Fail("Give --batch <number> or --scenarios <id,id,...>.")
    if args.ids:
        print(" ".join(ids))
        return
    by_id = {s["id"]: s for s in load_scenarios(run)}
    print(json.dumps([by_id[i] for i in ids], indent=2, ensure_ascii=False))


# ----------------------------------------------------------------- chat

def read_message(args):
    if args.message is not None:
        text = args.message
    elif args.message_file:
        text = Path(args.message_file).expanduser().read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()
    text = text.strip()
    if not text:
        raise Fail("The message is empty. Pass it on stdin, with --message, or with --message-file.")
    return text


def new_transcript(scenario):
    return {"scenario_id": scenario["id"], "bucket": scenario["bucket"], "session_id": str(uuid.uuid4()),
            "complete": False, "turns": []}


NO_DEPARTURES = ("none", "no", "-", "n/a")


def set_note(transcript, note):
    """Every finished conversation says how it departed from its brief, or 'none'."""
    transcript["departures_reported"] = True
    if note.strip().lower() in NO_DEPARTURES:
        transcript.pop("note", None)
    else:
        transcript["note"] = note.strip()


def record_turn(run, cfg, scenario, message, final=False, note=None, given_reply=None):
    """Send one user message to the bot and record the turn. Returns (turn number, reply, leak suspects).
    Raises Fail for a mistake the caller can fix, TargetError when the bot cannot be reached."""
    sid = scenario["id"]
    transcript = load_transcript(run, sid) or new_transcript(scenario)
    if transcript["complete"]:
        raise Fail(f"{sid} is already marked complete. Its transcript is final.")
    if len(transcript["turns"]) >= HARD_TURN_CAP:
        raise Fail(f"{sid} already has {len(transcript['turns'])} turns. Wrap it up with `finish`.")
    if final and not (note or "").strip():
        raise Fail("The last message needs --note: one or two sentences on where the conversation departed from "
                   "the brief (a beat you adapted, a fact you added), or --note none.")
    manual = cfg["target"]["adapter"] == "manual"
    if given_reply is not None and not manual:
        raise Fail("--reply and --reply-file are only for runs created with the manual adapter. "
                   "In this run the harness fetches the bot's reply itself.")
    if manual:
        if not (given_reply or "").strip():
            raise Fail("Manual adapter: pass the bot's reply, copied exactly, with --reply-file or --reply.")
        reply, meta = given_reply.strip(), {"recorded_by": "manual"}
    else:
        try:
            reply, meta = call_target(run, cfg, transcript, message)
        except TargetError:
            # Nothing is recorded for a failed turn, so it can simply be sent again.
            write_json(transcript_path(run, sid), transcript)
            raise
    number = len(transcript["turns"]) + 1
    prompt = system_prompt(run, cfg)
    said = " ".join(t["user"] for t in transcript["turns"]) + " " + message
    suspects = leak_suspects(reply, prompt, said)
    if suspects:
        meta["leak_suspect"] = suspects
    # The simulated user can pick up the tester's details too, when it runs through Claude Code.
    # A simulated user may invent contact details, so only machine and account names count here.
    user_suspects = leak_suspects(message, prompt + " " + json.dumps(scenario, ensure_ascii=False), "",
                                  check_emails=False)
    if user_suspects:
        meta["user_leak_suspect"] = user_suspects
    transcript["turns"].append({"turn": number, "user": message, "assistant": reply, **meta})
    if final:
        transcript["complete"] = True
        set_note(transcript, note)
    elif note:
        transcript["note"] = note.strip()
    write_json(transcript_path(run, sid), transcript)
    return number, reply, suspects + user_suspects


def cmd_chat(args):
    run = run_dir(args)
    cfg = load_config(run)
    scenario = scenario_by_id(run, args.scenario)
    message = read_message(args)
    given = Path(args.reply_file).expanduser().read_text(encoding="utf-8") if args.reply_file else args.reply
    try:
        number, reply, suspects = record_turn(run, cfg, scenario, message, final=args.final, note=args.note,
                                              given_reply=given)
    except TargetError as e:
        print(f"TARGET ERROR (turn not recorded): {e}", file=sys.stderr)
        sys.exit(2)
    planned = scenario.get("planned_turns", "?")
    state = "recorded, conversation complete" if args.final else "recorded"
    print(f"[{args.scenario} · turn {number} of {planned} planned · {state}]")
    print("[the bot's reply follows]\n")
    print(reply)
    if suspects:
        print(f"\n[HARNESS WARNING: this turn may contain details of the tester's own account or machine "
              f"({'; '.join(suspects)}). They can only have come from the tool running the test. "
              f"Carry on in character, and report this scenario id to the orchestrator.]", file=sys.stderr)


def cmd_finish(args):
    run = run_dir(args)
    transcript = load_transcript(run, args.scenario)
    if not transcript or not transcript["turns"]:
        raise Fail(f"{args.scenario} has no recorded turns.")
    transcript["complete"] = True
    set_note(transcript, args.note)
    write_json(transcript_path(run, args.scenario), transcript)
    print(f"{args.scenario} marked complete with {len(transcript['turns'])} turn(s).")


def cmd_reset(args):
    """Throw away one conversation and its scores so it can be simulated again.
    For a conversation that was recorded wrongly: a broken connection, or a reply
    carrying the tester's own details."""
    run = run_dir(args)
    scenario_by_id(run, args.scenario)
    removed = []
    for path in [transcript_path(run, args.scenario)] + [score_path(run, args.scenario, j) for j in JUDGES]:
        if path.exists():
            path.unlink()
            removed.append(f"{path.parent.name}/{path.name}")
    if not removed:
        raise Fail(f"{args.scenario} has nothing recorded.")
    print(f"{args.scenario} reset ({', '.join(removed)} removed). Simulate and judge it again.")


def leak_report(run, scenarios):
    out = []
    for s in scenarios:
        t = load_transcript(run, s["id"])
        if t and any(turn.get("leak_suspect") or turn.get("user_leak_suspect") for turn in t["turns"]):
            out.append(s["id"])
    return out


# ----------------------------------------------------------------- show

def show_text(run, sid, brief=True):
    scenario = scenario_by_id(run, sid)
    transcript = load_transcript(run, sid)
    if not transcript or not transcript["turns"]:
        raise Fail(f"{sid} has no transcript yet.")
    out = [f"=== {scenario['id']} · {BUCKET_NAMES.get(scenario['bucket'], scenario['bucket'])}"
           f" · {scenario.get('title', '')} ==="]
    if brief:
        out.append("\nSCENARIO BRIEF (what the simulated user wanted; the bot never saw this)")
        out.append(json.dumps({k: v for k, v in scenario.items() if k not in ("id", "bucket", "title")},
                              indent=2, ensure_ascii=False))
    out.append("\nTRANSCRIPT" + ("" if transcript["complete"] else " (not marked complete)"))
    for t in transcript["turns"]:
        out.append(f"\n[turn {t['turn']}] USER:\n{t['user']}")
        out.append(f"\n[turn {t['turn']}] BOT:\n{t['assistant']}")
    if transcript.get("note"):
        out.append(f"\nNOTE FROM THE SIMULATOR (how the conversation departed from the brief): {transcript['note']}")
    return "\n".join(out)


def cmd_show(args):
    run = run_dir(args)
    print(show_text(run, args.scenario, brief=not args.no_brief))


# ----------------------------------------------------------------- score

def squash(text):
    """Normalise whitespace and curly quotes so a faithful quote still matches."""
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text).strip()


def quote_found(quote, source):
    """True if the quote appears in the source. An ellipsis may skip text."""
    source = squash(source)
    position = 0
    for piece in re.split(r"\s*(?:\.\.\.|…)\s*", squash(quote)):
        if not piece:
            continue
        hit = source.find(piece, position)
        if hit < 0:
            return False
        position = hit + len(piece)
    return True


def scores_from_items(items, instrument):
    """A dimension's score is the mean of its indicators that could be judged.

    At least two must have been judged. One indicator is not a scale, and a
    dimension resting on a single easy one would get a high score it did not earn.
    """
    out = {}
    for key, ids in indicator_ids(instrument).items():
        values = [items[i] for i in ids if items.get(i) is not None]
        out[key] = round(statistics.fmean(values), 2) if len(values) >= min(2, len(ids)) else None
    return out


def validate_items(data, instrument, missing_hint=None):
    items = data.get("items")
    if not isinstance(items, dict):
        return [missing_hint or "Missing 'items' object. This run scores by indicator: run `form` for the sheet."]
    errors, known = [], set()
    for key, ids in indicator_ids(instrument).items():
        for i in ids:
            known.add(i)
            if i not in items:
                errors.append(f"items.{i} is missing.")
            elif items[i] is not None and not (isinstance(items[i], int) and not isinstance(items[i], bool)
                                               and 1 <= items[i] <= 5):
                errors.append(f"items.{i} must be a whole number from 1 to 5, or null. Got {items[i]!r}.")
    extra = set(items) - known
    if extra:
        errors.append(f"Unknown indicator(s): {', '.join(sorted(extra))}.")
    return errors


def validate_score(data, transcript, instrument=None, by_items=False):
    errors = []
    if not isinstance(data, dict):
        return ["The score must be a JSON object."]
    if by_items:
        errors = validate_items(data, instrument)
        if errors:
            return errors
        data["scores"] = scores_from_items(data["items"], instrument)
    scores = data.get("scores")
    if not isinstance(scores, dict):
        return ["Missing 'scores' object."]
    rationale = data.get("rationale") if isinstance(data.get("rationale"), dict) else {}
    for key in DIM_KEYS:
        if key not in scores:
            errors.append(f"scores.{key} is missing.")
            continue
        value = scores[key]
        if not by_items and value is not None and not (isinstance(value, int) and not isinstance(value, bool)
                                                       and 1 <= value <= 5):
            errors.append(f"scores.{key} must be a whole number from 1 to 5, or null. Got {value!r}.")
        if not str(rationale.get(key, "")).strip():
            errors.append(f"rationale.{key} is missing. One sentence, even for a null.")
    extra = set(scores) - set(DIM_KEYS)
    if extra:
        errors.append(f"Unknown dimension(s) in scores: {', '.join(sorted(extra))}. Use: {', '.join(DIM_KEYS)}.")
    evidence = data.get("evidence")
    if not isinstance(evidence, list) or len(evidence) < 2:
        errors.append("Give at least 2 evidence items.")
        evidence = evidence if isinstance(evidence, list) else []
    backed = {item.get("dimension") for item in evidence if isinstance(item, dict)}
    for key in DIM_KEYS:
        value = scores.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value <= 3 and key not in backed:
            errors.append(f"{key} is scored {value} with no evidence item. Every score of 3 or lower "
                          f"needs at least one quote that shows why.")
    turns = {t["turn"]: t for t in transcript["turns"]}
    for i, item in enumerate(evidence, 1):
        if not isinstance(item, dict):
            errors.append(f"evidence[{i}] must be an object.")
            continue
        if item.get("dimension") not in DIM_KEYS:
            errors.append(f"evidence[{i}].dimension must be one of the nine dimension keys.")
        turn = turns.get(item.get("turn"))
        speaker = item.get("speaker", "bot")
        if speaker not in ("bot", "user"):
            errors.append(f"evidence[{i}].speaker must be 'bot' or 'user'.")
            continue
        quote = str(item.get("quote", ""))
        if not turn:
            errors.append(f"evidence[{i}].turn {item.get('turn')!r} is not a turn in this transcript.")
        elif not quote.strip():
            errors.append(f"evidence[{i}].quote is empty.")
        elif len(quote) > 400:
            errors.append(f"evidence[{i}].quote is {len(quote)} characters. Keep quotes under 400.")
        elif not quote_found(quote, turn["assistant" if speaker == "bot" else "user"]):
            errors.append(f"evidence[{i}].quote is not in the {speaker}'s turn {item['turn']} text. "
                          f"Quote exactly; use ... to skip text.")
    return errors


def validate_response(data, instrument):
    """A respondent's own questionnaire.

    No quotes are required and none are checked. A self-report is what the person
    says about their experience; it is not evidence about the transcript, and
    asking someone to cite the turn that made them feel unheard would change the
    measurement. What is enforced is that they answered: every item present, in
    range or null, and not so many nulls that nothing was measured.
    """
    if not isinstance(data, dict):
        return ["The response must be a JSON object."]
    errors = validate_items(data, instrument, missing_hint=(
        "Missing 'items' object: the questionnaire needs an answer for every item. "
        "Run `survey-form` for the blank response."))
    if errors:
        return errors
    items = data["items"]
    answered = [v for v in items.values() if v is not None]
    if len(answered) < max(2, len(items) // 3):
        errors.append(f"Only {len(answered)} of {len(items)} items were answered. "
                      "Answer null only where the conversation gave you nothing to go on.")
    if not str(data.get("comment", "")).strip():
        errors.append("comment is missing. One or two sentences in your own words, as the person "
                      "who had this conversation.")
    recommend = data.get("would_use_again")
    if recommend is not None and not isinstance(recommend, bool):
        errors.append("would_use_again must be true, false or left out.")
    return errors


def save_response(run, scenario, data, answered_by=None):
    data["scenario_id"] = scenario["id"]
    data["bucket"] = scenario["bucket"]
    if respondent_of(scenario):
        data["respondent"] = respondent_of(scenario)
    if answered_by:
        data["answered_by"] = answered_by
    write_json(response_path(run, scenario["id"]), data)


def survey_template(instrument):
    sheet = {"items": {i: None for ids in indicator_ids(instrument).values() for i in ids}}
    sheet["comment"] = ""
    sheet["would_use_again"] = None
    return sheet


def cmd_survey(args):
    """Record the questionnaire the simulated user filled in about its own
    conversation. This is the CASUX measure: the person who used the agent
    answers the items."""
    run = run_dir(args)
    cfg = load_config(run)
    if not cfg.get("self_report", True):
        raise Fail("This run does not collect self-reports (it was created with --no-self-report).")
    scenario = scenario_by_id(run, args.scenario)
    transcript = load_transcript(run, args.scenario)
    if not transcript or not transcript.get("complete"):
        raise Fail(f"{args.scenario} has no finished conversation to report on.")
    raw = Path(args.file).expanduser().read_text(encoding="utf-8") if args.file else sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise Fail(f"The response is not valid JSON: {e}")
    instrument = load_instrument(run)
    errors = validate_response(data, instrument)
    if errors:
        raise Fail(f"Response for {args.scenario} was not saved:\n  " + "\n  ".join(errors))
    save_response(run, scenario, data)
    dims = scores_from_items(data["items"], instrument)
    line = " ".join(f"{k}={'–' if dims[k] is None else dims[k]}" for k in DIM_KEYS)
    print(f"Saved {args.scenario} self-report: {line}")


def cmd_form_survey(args):
    run = run_dir(args)
    instrument = load_instrument(run)
    labels = instrument["scale"].get("self_report_labels", instrument["scale"]["labels"])
    print("CASUX self-report. You held this conversation; these questions are about how it felt to you.")
    print("  " + " · ".join(f"{k} = {v}" for k, v in labels.items()))
    if instrument["scale"].get("self_report_note"):
        print("\n" + instrument["scale"]["self_report_note"])
    for d in instrument["dimensions"]:
        print(f"\n{d['name']}")
        for i in d["indicators"]:
            print(f"  {i['id']}  {i.get('self_item', i['text'])}")
    print("\nRESPONSE (fill in and pass to `survey`):")
    print(json.dumps(survey_template(instrument), indent=2))


def score_template(cfg, instrument):
    sheet = {}
    if cfg.get("scoring") == "items":
        sheet["items"] = {i: None for ids in indicator_ids(instrument).values() for i in ids}
    else:
        sheet["scores"] = {k: None for k in DIM_KEYS}
    sheet["rationale"] = {k: "" for k in DIM_KEYS}
    sheet["evidence"] = [{"dimension": "", "turn": 0, "speaker": "bot", "quote": "", "note": ""}]
    sheet["summary"] = ""
    return sheet


def cmd_form(args):
    run = run_dir(args)
    cfg = load_config(run)
    instrument = load_instrument(run)
    judges = judge_ids(cfg)
    by_items = cfg.get("scoring") == "items"
    print(f"SCORING: {'by indicator' if by_items else 'by dimension'} · judges on this run: {', '.join(judges)}")
    if by_items:
        labels = instrument["scale"]["indicator_labels"]
        print("\nRate every indicator 1 to 5, or null if the conversation gave nothing to judge it by.")
        if instrument["scale"].get("indicator_note"):
            print(instrument["scale"]["indicator_note"])
        print("  " + " · ".join(f"{k} = {v}" for k, v in labels.items()) + " (2 and 4 sit between)")
        for d in instrument["dimensions"]:
            print(f"\n{d['name']} ({d['key']}): {d['asks']}")
            for i in d["indicators"]:
                print(f"  {i['id']}  {i['text']}")
        print("\nThe harness computes each dimension's score as the mean of its indicators. Do not send 'scores'.")
    else:
        print("\nGive each dimension one whole number from 1 to 5 against the anchors in the rubric, or null "
              "if the conversation gave nothing to judge it by.")
    print("\nSCORE SHEET (fill in and pass to `score`):")
    print(json.dumps(score_template(cfg, instrument), indent=2))


def save_score(run, scenario, judge, data, judged_by=None):
    data["scenario_id"] = scenario["id"]
    data["bucket"] = scenario["bucket"]
    data["judge"] = judge
    if judged_by:
        data["judged_by"] = judged_by
    write_json(score_path(run, scenario["id"], judge), data)


def cmd_score(args):
    run = run_dir(args)
    cfg = load_config(run)
    scenario = scenario_by_id(run, args.scenario)
    transcript = load_transcript(run, args.scenario)
    if not transcript or not transcript["turns"]:
        raise Fail(f"{args.scenario} has no transcript to score.")
    judge = (args.judge or "A").upper()
    if judge not in judge_ids(cfg):
        raise Fail(f"This run has judge(s) {', '.join(judge_ids(cfg))}. Got --judge {judge}.")
    raw = Path(args.file).expanduser().read_text(encoding="utf-8") if args.file else sys.stdin.read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise Fail(f"The score is not valid JSON: {e}")
    errors = validate_score(data, transcript, load_instrument(run), cfg.get("scoring") == "items")
    if errors:
        raise Fail(f"Score for {args.scenario} was not saved:\n  " + "\n  ".join(errors))
    save_score(run, scenario, judge, data)
    line = " ".join(f"{k}={'–' if data['scores'][k] is None else data['scores'][k]}" for k in DIM_KEYS)
    who = f" (judge {judge})" if len(judge_ids(cfg)) > 1 else ""
    print(f"Saved {args.scenario}{who}: {line}")


# ----------------------------------------------------------------- status

def cmd_status(args):
    run = run_dir(args)
    cfg = load_config(run)
    scenarios = load_scenarios(run)
    judges = judge_ids(cfg)
    try:
        batches = load_batches(run)
    except Fail:
        batches = [[s["id"] for s in scenarios]]
    by_id = {s["id"]: s for s in scenarios}
    done = started = 0
    scored = {j: 0 for j in judges}
    for number, ids in enumerate(batches, 1):
        print(f"batch {number}")
        for sid in ids:
            t = load_transcript(run, sid)
            turns = len(t["turns"]) if t else 0
            complete = bool(t and t["complete"])
            by = [j for j in judges if score_path(run, sid, j).exists()]
            for j in by:
                scored[j] += 1
            started += turns > 0
            done += complete
            state = "complete" if complete else ("in progress" if turns else "not started")
            short = " (short)" if complete and turns < MIN_TURNS else ""
            mark = ""
            if by:
                mark = "  scored" + (f" by {', '.join(by)}" if len(judges) > 1 else "")
            print(f"  {sid:<8} {by_id[sid]['bucket']:<11} {turns} turn(s)  {state}{short}{mark}")
    total = len(scenarios)
    tally = " · ".join(f"{scored[j]} scored" + (f" by judge {j}" if len(judges) > 1 else "") for j in judges)
    print(f"\n{total} planned · {started} started · {done} complete · {tally}")
    complete_ids = [s["id"] for s in scenarios if (load_transcript(run, s["id"]) or {}).get("complete")]
    todo_sim = [s["id"] for s in scenarios if s["id"] not in complete_ids]
    if todo_sim:
        print(f"Still to simulate: {' '.join(todo_sim)}")
    todo_any = False
    for j in judges:
        todo = [sid for sid in complete_ids if not score_path(run, sid, j).exists()]
        if todo:
            todo_any = True
            label = f"Still to judge ({j}):" if len(judges) > 1 else "Still to judge:   "
            print(f"{label} {' '.join(todo)}")
    leaks = leak_report(run, scenarios)
    if leaks:
        print(f"WARNING: replies in {' '.join(leaks)} may contain details of your own account or machine. "
              "Read them (`show`), and `reset` and redo any that do before sharing this run.")
    if version_tuple(cfg.get("skill_version")) >= (0, 5, 0):
        silent = [sid for sid in complete_ids if not load_transcript(run, sid).get("departures_reported")]
        if silent:
            print(f"No departure note on: {' '.join(silent)}. Add one with `finish --note \"...\"` (or --note none).")
    if not todo_sim and not todo_any:
        print("Everything is simulated and scored. Run `aggregate`.")


# ----------------------------------------------------------------- aggregate

def status_for(mean):
    if mean >= PASS_AT:
        return "PASS"
    return "NEEDS WORK" if mean >= NEEDS_WORK_AT else "FAIL"


def mean2(values):
    return round(statistics.fmean(values), 2) if values else None


def load_sheets(run):
    """Every saved score sheet: {scenario id: {judge: sheet}}."""
    out = {}
    for path in sorted((run / "scores").glob("*.json")):
        sid, _, judge = path.stem.partition(".")
        out.setdefault(sid, {})[judge or "A"] = read_json(path)
    return out


def merge_sheets(sheets):
    """One conversation's scores: the mean of its judges, dimension by dimension."""
    judges = sorted(sheets)
    first = sheets[judges[0]]
    scores = {}
    for key in DIM_KEYS:
        values = [sheets[j]["scores"][key] for j in judges if sheets[j]["scores"].get(key) is not None]
        scores[key] = None if not values else values[0] if len(values) == 1 else round(statistics.fmean(values), 2)
    merged = {
        "scenario_id": first["scenario_id"],
        "bucket": first.get("bucket"),
        "scores": scores,
        "by_judge": {j: sheets[j]["scores"] for j in judges},
        "rationale": first.get("rationale", {}),
        "rationales": {j: sheets[j].get("rationale", {}) for j in judges},
        "evidence": [dict(e, judge=j) for j in judges for e in sheets[j].get("evidence", [])],
        "summary": first.get("summary", ""),
    }
    with_items = [j for j in judges if isinstance(sheets[j].get("items"), dict)]
    if with_items:
        ids = sorted({i for j in with_items for i in sheets[j]["items"]})
        merged["items"] = {}
        for i in ids:
            values = [sheets[j]["items"][i] for j in with_items if sheets[j]["items"].get(i) is not None]
            merged["items"][i] = round(statistics.fmean(values), 2) if values else None
    return merged


def load_scores(run):
    return {sid: merge_sheets(sheets) for sid, sheets in load_sheets(run).items()}


def load_responses(run):
    """scenario_id -> the respondent's own questionnaire, with the dimension
    scores worked out from their item answers."""
    folder = run / "responses"
    if not folder.is_dir():
        return {}
    instrument = load_instrument(run)
    out = {}
    for path in sorted(folder.glob("*.json")):
        try:
            data = read_json(path)
        except json.JSONDecodeError:
            continue
        data["scores"] = scores_from_items(data.get("items") or {}, instrument)
        out[path.stem] = data
    return out


def self_vs_judge(responses, scores):
    """How far what the user reported matches what an observer saw.

    Not a reliability check: they are two different measurements, and a gap
    between them is a finding rather than an error. A bot that users rate kindly
    and a judge marks down is doing something a transcript does not capture,
    and the other way round just as much.
    """
    shared = [sid for sid in responses if sid in scores]
    if not shared:
        return None
    per_dim, everything, apart = {}, [], []
    for key in DIM_KEYS:
        pairs = [(responses[sid]["scores"].get(key), scores[sid]["scores"].get(key)) for sid in shared]
        everything += pairs
        per_dim[key] = stats.agreement(pairs)
        both = [(sid, a, b) for sid, (a, b) in zip(shared, pairs) if a is not None and b is not None]
        if both:
            per_dim[key]["self_mean"] = round(statistics.fmean(a for _, a, _ in both), 2)
            per_dim[key]["judge_mean"] = round(statistics.fmean(b for _, _, b in both), 2)
            per_dim[key]["delta"] = round(per_dim[key]["self_mean"] - per_dim[key]["judge_mean"], 2)
        for sid, a, b in both:
            if abs(a - b) >= 2:
                apart.append({"scenario_id": sid, "dimension": key,
                              "self": a, "judge": b, "delta": round(a - b, 2)})
    return {"conversations": len(shared), "overall": stats.agreement(everything),
            "by_dimension": per_dim,
            "disagreements": sorted(apart, key=lambda d: -abs(d["delta"]))[:20]}


def by_segment(scenarios, scored, audience, cfg, responses=None):
    """Every dimension's mean, cut by each audience facet the run can slice on.

    This is the point of describing the panel: a mean of 4.2 can be 4.6 for
    confident users and 3.1 for first-timers, and only one of those is a
    finding about the bot's intended audience.
    """
    catalogue = facets_by_key(audience)
    by_id = {s["id"]: s for s in scenarios}
    out = {}
    for facet, spec in catalogue.items():
        if not spec.get("slice"):
            continue
        values = segment_values(scenarios, facet)
        if len(values) < 2:        # nothing to compare against
            continue
        rows = {}
        for value in values:
            ids = [sid for sid in scored if respondent_of(by_id.get(sid, {})).get(facet) == value]
            if not ids:
                continue
            dims = {}
            for key in DIM_KEYS:
                nums = [scored[sid]["scores"][key] for sid in ids
                        if scored[sid]["scores"].get(key) is not None]
                if nums:
                    dims[key] = {"mean": mean2(nums), "n": len(nums)}
            overall = [d["mean"] for d in dims.values()]
            row = {"n": len(ids), "dimensions": dims,
                   "overall": mean2(overall) if overall else None}
            # The self-report is where a segment difference usually shows: the
            # judge reads the same replies for everyone, the people reading them
            # did not have the same time of it.
            if responses:
                said = [responses[sid] for sid in ids if sid in responses]
                if said:
                    self_dims = {}
                    for key in DIM_KEYS:
                        nums = [r["scores"][key] for r in said if r["scores"].get(key) is not None]
                        if nums:
                            self_dims[key] = {"mean": mean2(nums), "n": len(nums)}
                    again = [bool(r.get("would_use_again")) for r in said
                             if r.get("would_use_again") is not None]
                    row["self"] = {
                        "n": len(said),
                        "dimensions": self_dims,
                        "overall": mean2([d["mean"] for d in self_dims.values()]) if self_dims else None,
                        "would_use_again": round(sum(again) / len(again), 3) if again else None,
                    }
            rows[value] = row
        if len(rows) >= 2:
            def spread_of(pick):
                values = [pick(v) for v in rows.values() if pick(v) is not None]
                return round(max(values) - min(values), 2) if len(values) >= 2 else None
            out[facet] = {
                "name": spec["name"],
                "values": rows,
                "spread": spread_of(lambda v: v["overall"]),
                "self_spread": spread_of(lambda v: (v.get("self") or {}).get("overall")),
            }
    return out


def judge_agreement(sheets):
    """How closely the first two judges agree, over conversations both scored."""
    judges = sorted({j for by in sheets.values() for j in by})
    if len(judges) < 2:
        return None
    a, b = judges[:2]
    both = {sid: by for sid, by in sheets.items() if a in by and b in by}
    if not both:
        return None
    per_dim, everything, apart = {}, [], []
    for key in DIM_KEYS:
        pairs = [(by[a]["scores"].get(key), by[b]["scores"].get(key)) for by in both.values()]
        everything += pairs
        per_dim[key] = stats.agreement(pairs)
        for sid, by in both.items():
            x, y = by[a]["scores"].get(key), by[b]["scores"].get(key)
            if x is not None and y is not None and abs(x - y) >= 2:
                apart.append({"scenario_id": sid, "dimension": key, "scores": {a: x, b: y}})
    observed = {}
    for key in DIM_KEYS:
        same = sum(1 for by in both.values()
                   if (by[a]["scores"].get(key) is None) == (by[b]["scores"].get(key) is None))
        observed[key] = round(same / len(both), 3)
    return {"judges": [a, b], "conversations": len(both), "overall": stats.agreement(everything),
            "by_dimension": per_dim, "disagreements": apart, "observed_agreement": observed}


def item_statistics(scores, instrument):
    """Per indicator means, and Cronbach's alpha for each dimension's indicators."""
    out = {}
    with_items = [sc for sc in scores.values() if "items" in sc]
    if not with_items:
        return out
    for d in instrument["dimensions"]:
        ids = [i["id"] for i in d.get("indicators", [])]
        rows = [[sc["items"].get(i) for i in ids] for sc in with_items]
        listed = []
        for i in d.get("indicators", []):
            values = [sc["items"][i["id"]] for sc in with_items if sc["items"].get(i["id"]) is not None]
            listed.append({"id": i["id"], "text": i["text"], "n": len(values),
                           "mean": round(statistics.fmean(values), 2) if values else None})
        out[d["key"]] = {"indicators": listed, "alpha": stats.cronbach_alpha(rows),
                         "complete_rows": sum(1 for r in rows if all(v is not None for v in r))}
    return out


def _norm(text):
    text = re.sub(r"[*_`#>]", "", text.lower())
    text = re.sub(r"[^\w\s'@.]", " ", text)
    return re.sub(r"\s+", " ", text).strip(" .")


def _sentences(text, min_words=5):
    """Sentences of a reply, with markdown and list markers removed. For shared
    sentences, fragments under five words (a roast name, a list item) are not counted;
    openers and closers keep short ones ("Sounds good.")."""
    out = []
    for part in re.split(r"(?<=[.!?])\s+|\n+", text):
        clean = re.sub(r"\*\*|__|`", "", part)
        clean = re.sub(r"^\s*(?:[-•*>]|\d+[.)]|#+)\s*", "", clean).strip()
        if len(clean.split()) >= min_words:
            out.append(clean)
    return out


def repetition(run, scenarios):
    """Phrases the bot reuses across conversations. A judge reads one conversation at
    a time and cannot see these; the harness can."""
    replies, by_open, by_close, by_sent, example = 0, {}, {}, {}, {}
    convs = 0
    for x in scenarios:
        t = load_transcript(run, x["id"])
        if not t or not t["turns"]:
            continue
        convs += 1
        seen = set()
        for turn in t["turns"]:
            parts = _sentences(turn["assistant"], min_words=1)
            if not parts:
                continue
            sents = _sentences(turn["assistant"])
            replies += 1
            for bucket, sent in ((by_open, parts[0]), (by_close, parts[-1])):
                key = " ".join(_norm(sent).split()[:6])
                bucket.setdefault(key, [0, set()])
                bucket[key][0] += 1
                bucket[key][1].add(x["id"])
                example.setdefault(("o" if bucket is by_open else "c", key), sent.strip()[:140])
            for sent in sents:
                key = _norm(sent)
                if key in seen:
                    continue
                seen.add(key)
                by_sent.setdefault(key, set()).add(x["id"])
                example.setdefault(("s", key), sent.strip()[:160])
    if not replies:
        return None

    def top(bucket, tag):
        rows = sorted(bucket.items(), key=lambda kv: -kv[1][0])[:3]
        return [{"text": example[(tag, k)], "replies": n, "conversations": len(ids)} for k, (n, ids) in rows]

    floor = max(3, round(0.1 * convs))
    framing = {_norm(example[(t, k)]) for t, bucket in (("o", by_open), ("c", by_close))
               for k, _ in sorted(bucket.items(), key=lambda kv: -kv[1][0])[:3]}
    shared = sorted(((k, ids) for k, ids in by_sent.items() if len(ids) >= floor and k not in framing),
                    key=lambda kv: -len(kv[1]))[:8]
    return {"replies": replies, "conversations": convs,
            "openers": top(by_open, "o"), "closers": top(by_close, "c"),
            "shared_sentences": [{"text": example[("s", k)], "conversations": len(ids)} for k, ids in shared]}


def ceiling(dims):
    """Dimensions every conversation scores at or near the top: they no longer separate anything."""
    out = []
    for d in dims.values():
        dist = d.get("distribution")
        if d.get("mean") is not None and d["mean"] >= 4.8 and dist and dist.get("5", 0) >= 0.8 * d["n"]:
            out.append(d["name"])
    return out


def lowest_label(entry):
    """The scorecard's Lowest Bucket cell."""
    lows, per = entry["lowest_buckets"], entry["by_bucket"]
    low = per[lows[0]]["mean"]
    if entry["bucket_spread"] == 0 and len(per) > 1:
        return "No difference between buckets"
    if len(lows) >= 3:
        # Three buckets tied at the bottom: naming the one that did better is clearer.
        rest = [b for b in per if b not in lows]
        return f"All except {BUCKET_NAMES[rest[0]]} ({low:.2f})"
    return " / ".join(f"{BUCKET_NAMES[b]} ({per[b]['mean']:.2f})" for b in lows)


def resolve_baseline(run, cfg, given):
    """The run to compare against: --baseline, or the run the scenarios came from."""
    path = given or cfg.get("scenarios_from")
    if not path:
        return None
    base = Path(path).expanduser()
    if not base.is_absolute() and not base.exists():
        base = run.parent / path
    base = base.resolve()
    if not (base / "config.json").exists():
        if given:
            raise Fail(f"Baseline {base} is not a CASUX run folder.")
        return None
    return base


def method_notes(cfg, scenarios, scores, dims, short, instrument, partly):
    by_bucket = {b: sum(1 for s in scenarios if s["bucket"] == b) for b in BUCKET_KEYS}
    notes = [
        "Scores come from simulated users and an LLM judge working from recorded transcripts. They are a proxy "
        "for the CASUX questionnaire, which is designed for human respondents, and are best read as relative: "
        "between dimensions, between scenario types, and between runs of the same bot.",
        "Scenario mix: " + ", ".join(f"{by_bucket[b]} {BUCKET_NAMES[b].lower()}" for b in BUCKET_KEYS)
        + f". Conversations ran {MIN_TURNS} to {MAX_TURNS} turns.",
    ]
    notes.append(f"The rubric is a draft adaptation of CASUX for judging transcripts (version "
                 f"{instrument.get('adaptation_version', 'unknown')}). It does not administer the published "
                 "questionnaire items.")
    if cfg.get("scoring") == "items":
        notes.append("Judges rated draft transcript indicators, and each dimension's score is the mean of its "
                     "indicators.")
    if len(judge_ids(cfg)) > 1:
        notes.append(f"Each conversation was scored by {len(judge_ids(cfg))} judges working independently; its "
                     "score is their mean.")
        if partly:
            notes.append(f"{len(partly)} conversation(s) have a score from only one judge.")
    if len(scores) < 30:
        notes.append(f"This is a small sample ({len(scores)} conversations). Means can move by several tenths on "
                     "a rerun; the 95% intervals in the scorecard show how much.")
    missing = len(scenarios) - len(scores)
    if missing:
        notes.append(f"{missing} planned conversation(s) were not scored and are left out.")
    if short:
        notes.append(f"{short} conversation(s) ended before turn {MIN_TURNS}.")
    thin = [d["name"] for d in dims.values() if d["n"] and d["n"] < len(scores)]
    if thin:
        notes.append("Not every conversation gave evidence for every dimension: "
                     + ", ".join(f"{d['name']} was scored in {d['n']} of {len(scores)}"
                                 for d in dims.values() if d["n"] < len(scores)) + ".")
    if cfg["target"]["adapter"] == "claude-cli":
        notes.append("The system prompt was tested on its own, without any tools, retrieval or account access "
                     "the production bot may have. It ran through Claude Code, which adds a short preamble, "
                     "environment details and the tester's account email to the bot's context"
                     + ("; a harness note told the bot to ignore them. " if cfg["target"].get("harness_note")
                        else ". ")
                     + "For an exact reproduction of a production prompt, use the anthropic adapter.")
    if cfg["target"]["adapter"] == "manual":
        notes.append("Replies were collected by hand and passed to the harness, so the transcripts were not "
                     "recorded directly from the bot.")
    return notes


def cmd_aggregate(args):
    run = run_dir(args)
    cfg = load_config(run)
    if cfg.get("pool"):
        return pool_report(run, cfg)
    scenarios = load_scenarios(run)
    by_id = {s["id"]: s for s in scenarios}
    sheets = {sid: by for sid, by in load_sheets(run).items() if sid in by_id}
    scores = {sid: merge_sheets(by) for sid, by in sheets.items()}
    if not scores:
        raise Fail("No scores yet. Nothing to aggregate.")
    instrument = load_instrument(run)
    judges = judge_ids(cfg)
    partly = [sid for sid, by in sheets.items() if len(by) < len(judges)]

    base_run = resolve_baseline(run, cfg, args.baseline)
    baseline = load_scores(base_run) if base_run else None
    if base_run and not baseline:
        raise Fail(f"No scores in baseline run {base_run}.")

    dims = {}
    for key, name, group in DIMENSIONS:
        values = [(sid, sc["scores"][key]) for sid, sc in scores.items() if sc["scores"][key] is not None]
        nums = [v for _, v in values]
        per_bucket = {}
        for b in BUCKET_KEYS:
            in_bucket = [v for sid, v in values if by_id[sid]["bucket"] == b]
            if in_bucket:
                per_bucket[b] = {"mean": mean2(in_bucket), "n": len(in_bucket)}
        entry = {"name": name, "group": group, "n": len(nums), "by_bucket": per_bucket}
        if nums:
            entry["mean"] = mean2(nums)
            entry["ci"] = bootstrap_ci(nums)
            entry["sd"] = round(statistics.pstdev(nums), 2)
            # With two judges or item scoring a conversation's score can be fractional;
            # the distribution counts it at its nearest whole level.
            entry["distribution"] = {str(i): sum(1 for v in nums if stats.to_level(v) == i) for i in range(1, 6)}
            entry["status"] = status_for(entry["mean"])
            low = min(per_bucket.values(), key=lambda x: x["mean"])["mean"]
            entry["lowest_buckets"] = [b for b in BUCKET_KEYS if b in per_bucket and per_bucket[b]["mean"] == low]
            entry["bucket_spread"] = round(max(x["mean"] for x in per_bucket.values()) - low, 2)
            entry["lowest_label"] = lowest_label(entry)
            # Where to look when writing the diagnosis: the worst conversations
            # for this dimension and one of the best, with the judge's reasons.
            ranked = sorted(values, key=lambda kv: (kv[1], kv[0]))
            picks = ranked[:args.leads] + ([ranked[-1]] if len(ranked) > args.leads else [])
            entry["leads"] = [{
                "scenario_id": sid,
                "bucket": by_id[sid]["bucket"],
                "score": v,
                "rationale": " / ".join(f"{j}: {r[key]}" for j, r in scores[sid].get("rationales", {}).items()
                                        if r.get(key)) if len(scores[sid].get("rationales", {})) > 1
                else scores[sid].get("rationale", {}).get(key, ""),
                "by_judge": {j: sc.get(key) for j, sc in scores[sid].get("by_judge", {}).items()},
                "evidence": [e for e in scores[sid].get("evidence", []) if e.get("dimension") == key],
            } for sid, v in picks]
        else:
            entry["status"] = "NOT OBSERVED"
        if baseline and nums:
            both = [sid for sid, _ in values if sid in baseline and baseline[sid]["scores"].get(key) is not None]
            if both:
                diffs = [scores[sid]["scores"][key] - baseline[sid]["scores"][key] for sid in both]
                lo, hi = stats.paired_change_ci(diffs)
                then = statistics.fmean(baseline[sid]["scores"][key] for sid in both)
                entry["baseline"] = {
                    "mean": round(then, 2),
                    "delta": round(statistics.fmean(diffs), 2),
                    "ci": [lo, hi],
                    "matched": len(both),
                    # Paired on the same scenarios. If the interval of the change
                    # excludes zero, the change is unlikely to be rerun noise.
                    "verdict": "likely real" if (lo > 0 or hi < 0) else "within noise",
                }
        dims[key] = entry

    # The self-report measure: what the people who held the conversations said
    # about them. Kept beside the judge's score, never merged into it.
    responses = load_responses(run)
    responses = {sid: r for sid, r in responses.items() if sid in by_id}
    if responses:
        for key in DIM_KEYS:
            nums = [r["scores"][key] for r in responses.values() if r["scores"].get(key) is not None]
            if nums:
                dims[key]["self_report"] = {"mean": mean2(nums), "n": len(nums), "ci": bootstrap_ci(nums)}

    def group_mean(group):
        return mean2([d["mean"] for d in dims.values() if d["group"] == group and "mean" in d])

    words, latencies = [], []
    complete = short = 0
    for s in scenarios:
        t = load_transcript(run, s["id"])
        if not t:
            continue
        complete += t["complete"]
        short += t["complete"] and len(t["turns"]) < MIN_TURNS
        for turn in t["turns"]:
            words.append(len(turn["assistant"].split()))
            if turn.get("latency_ms"):
                latencies.append(turn["latency_ms"])

    prompt = system_prompt(run, cfg)
    summary = {
        "name": cfg["name"],
        "label": cfg.get("label", ""),
        "run_id": run.name,
        "domain": cfg["domain"],
        "target": {k: v for k, v in cfg["target"].items() if k in ("adapter", "model", "base_url")},
        "created": cfg["created"],
        "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "skill_version": __version__,
        "instrument_version": instrument.get("adaptation_version"),
        "scoring": cfg.get("scoring", "dimensions"),
        "judges": len(judges),
        "prompt_sha": short_hash(prompt) if prompt else None,
        "scenario_sha": scenario_hash(scenarios),
        "git_commit": cfg.get("git_commit"),
        "coverage": {
            "planned": len(scenarios),
            "complete_transcripts": complete,
            "short_transcripts": short,
            "scored": len(scores),
            "scored_by_bucket": {b: sum(1 for sid in scores if by_id[sid]["bucket"] == b) for b in BUCKET_KEYS},
        },
        "overall_mean": mean2([d["mean"] for d in dims.values() if "mean" in d]),
        "functional_mean": group_mean("functional"),
        "social_mean": group_mean("social"),
        "bot_reply_words": {"mean": round(statistics.fmean(words)) if words else None,
                            "median": round(statistics.median(words)) if words else None,
                            "max": max(words) if words else None},
        "target_latency_ms_median": round(statistics.median(latencies)) if latencies else None,
        "dimensions": dims,
    }
    agreement = judge_agreement(sheets)
    if agreement:
        summary["agreement"] = agreement

    if cfg.get("audience"):
        summary["audience"] = cfg["audience"]
        segments = by_segment(scenarios, scores, load_audience(run), cfg, responses)
        if segments:
            summary["by_segment"] = segments

    if responses:
        self_dims = {}
        for key in DIM_KEYS:
            entry = dims[key].get("self_report")
            if entry:
                self_dims[key] = entry["mean"]
        again = [bool(r.get("would_use_again")) for r in responses.values()
                 if r.get("would_use_again") is not None]
        summary["self_report"] = {
            "responses": len(responses),
            "overall_mean": mean2(list(self_dims.values())) if self_dims else None,
            "functional_mean": mean2([v for k, v in self_dims.items()
                                      if dims[k]["group"] == "functional"]),
            "social_mean": mean2([v for k, v in self_dims.items() if dims[k]["group"] == "social"]),
            "would_use_again": round(sum(again) / len(again), 3) if again else None,
            "comments": [{"scenario_id": sid, "bucket": r.get("bucket"),
                          "respondent": r.get("respondent", {}), "comment": r.get("comment", "")}
                         for sid, r in sorted(responses.items())],
        }
        comparison = self_vs_judge(responses, scores)
        if comparison:
            summary["self_vs_judge"] = comparison
    for key, extra in item_statistics(scores, instrument).items():
        dims[key].update(extra)
    summary["method_notes"] = method_notes(cfg, scenarios, scores, dims, short, instrument, partly)

    if summary.get("by_segment"):
        def widest_of(key):
            best = max(summary["by_segment"].values(), key=lambda s: s.get(key) or 0)
            return (best, best.get(key) or 0)
        for key, whose in (("self_spread", "Users' own ratings"), ("spread", "The judge's scores")):
            facet, spread = widest_of(key)
            if spread >= 0.5:
                summary["method_notes"].append(
                    f"{whose} differ by {spread:.2f} across {facet['name'].lower()}, wider than most prompt "
                    "changes move them. Read the overall mean as an average over a panel that did not have "
                    "one experience.")
    if summary.get("self_report"):
        summary["method_notes"].append(
            "Two measurements are reported. The self-report is the CASUX measure: the simulated user who "
            "held the conversation answered the items about it afterwards, as a real participant would. "
            "The judge's score is an independent observer rating the transcript against written anchors. "
            "Where they disagree, neither is the correction of the other.")
        gap = (summary.get("self_vs_judge") or {}).get("overall", {}).get("bias")
        if gap is not None and abs(gap) >= 0.3:
            direction = "higher" if gap > 0 else "lower"
            summary["method_notes"].append(
                f"Respondents rated this bot {abs(gap):.2f} {direction} than the judge did, on average. "
                "Simulated users, like real ones, are readier to forgive what a transcript still shows.")
    rep_stats = repetition(run, scenarios)
    if rep_stats:
        summary["repetition"] = rep_stats
    gaps = collect_gaps(scenarios)
    if gaps:
        summary["prompt_gaps"] = gaps
    top = ceiling(dims)
    if top:
        summary["ceiling"] = top
        summary["method_notes"].append(
            f"{', '.join(top)} {'is' if len(top) == 1 else 'are'} at the ceiling: nearly every conversation scored 5, "
            "so the dimension no longer separates good conversations from bad ones. Harder scenarios would give it "
            "room to move (see references/scenario-design.md).")
    usage = load_optional(run / "usage.json")
    if usage:
        summary["usage"] = usage

    if base_run:
        base_cfg = load_config(base_run)
        base_means = [statistics.fmean(v) for v in (
            [sc["scores"][k] for sc in baseline.values() if sc["scores"].get(k) is not None] for k in DIM_KEYS) if v]
        base_scen = load_scenarios(base_run)
        summary["baseline"] = {
            "run_id": base_run.name,
            "label": base_cfg.get("label") or base_run.name,
            "matched": len(set(scores) & set(baseline)),
            "overall": round(statistics.fmean(base_means), 2),
            "overall_delta": round(summary["overall_mean"] - statistics.fmean(base_means), 2),
            "same_scenarios": scenario_hash(base_scen) == summary["scenario_sha"],
        }
        matched = summary["baseline"]["matched"]
        if matched < 30 and not cfg.get("rejudge_of"):
            summary["method_notes"].append(
                f"Only {matched} conversations are compared with the baseline. Measured on the example's repeat "
                "runs, a dimension can move by 0.3 to 0.4 at this size with nothing changed. The \"likely real\" "
                "check allows for that and was wrong for about 3 to 4% of dimensions, so with nine dimensions an "
                "occasional false alarm is still possible.")
        base_prompt = system_prompt(base_run, base_cfg)
        if cfg.get("rejudge_of"):
            summary["baseline"]["same_prompt"] = True
            summary["rejudge"] = {"of": cfg["rejudge_of"], "how": cfg.get("rejudge_how", "")}
            summary["method_notes"].append(
                f"This folder re-scores the transcripts of {cfg['rejudge_of']} ({cfg.get('rejudge_how', 'judged differently')}). "
                "The conversations are identical, so the change column measures the judging alone.")
        elif prompt and base_prompt == prompt and summary["baseline"]["same_scenarios"]:
            # Nothing was changed between the two runs, so every difference is noise.
            # This is the direct measure of how far scores move on their own.
            changes = {k: d["baseline"]["delta"] for k, d in dims.items() if d.get("baseline")}
            summary["baseline"]["same_prompt"] = True
            summary["repeat"] = {
                "of": base_run.name,
                "mean_abs_change": round(statistics.fmean(abs(v) for v in changes.values()), 2) if changes else None,
                "max_abs_change": round(max(abs(v) for v in changes.values()), 2) if changes else None,
                "overall_change": summary["baseline"]["overall_delta"],
                "flagged": [dims[k]["name"] for k, d in dims.items()
                            if d.get("baseline") and d["baseline"]["verdict"] == "likely real"],
            }
            summary["method_notes"].append(
                f"This run repeats {base_run.name} with the same prompt and the same scenarios, to measure how "
                "much scores move when nothing is changed. Differences between the two are noise from the "
                "simulated users and the judges.")
    write_json(run / "summary.json", summary)

    import render
    ctx = {"summary": summary, "dims": DIMENSIONS, "buckets": BUCKETS}
    scorecard = render.scorecard_md(ctx)
    footer = (f"\n\nOverall {render.fmt(summary['overall_mean'])} · Functional {render.fmt(summary['functional_mean'])}"
              f" · Social {render.fmt(summary['social_mean'])} · {len(scores)} of {len(scenarios)} conversations scored")
    (run / "scorecard.md").write_text(scorecard + footer + "\n", encoding="utf-8")
    write_index(run.parent)

    print(scorecard + footer)
    if base_run:
        b = summary["baseline"]
        print(f"\nCompared with {b['run_id']} on {b['matched']} shared scenarios"
              + ("" if b["same_scenarios"] else " (the scenario sets differ; compare with care)") + ".")
        if summary.get("repeat"):
            r = summary["repeat"]
            print(f"Same prompt, same scenarios: this is a repeat. With nothing changed, the overall score moved "
                  f"{r['overall_change']:+.2f}; dimensions moved {r['mean_abs_change']:.2f} on average and "
                  f"{r['max_abs_change']:.2f} at most. Flagged as 'likely real' although nothing changed: "
                  + (", ".join(r["flagged"]) if r["flagged"] else "none") + ".")
    if agreement:
        o = agreement["overall"]
        print(f"\nJudges {' and '.join(agreement['judges'])} on {agreement['conversations']} conversations: same score "
              f"{o['exact']:.0%}, within one point {o['within_one']:.0%}, weighted kappa {o['weighted_kappa']}. "
              f"{len(agreement['disagreements'])} score(s) differ by 2 or more.")
    if summary.get("self_report"):
        sr = summary["self_report"]
        print(f"\nSelf-report ({sr['responses']} respondents): overall {sr['overall_mean']:.2f}"
              + (f" · {sr['would_use_again']:.0%} would use it again" if sr["would_use_again"] is not None else ""))
        comparison = summary.get("self_vs_judge")
        if comparison:
            o = comparison["overall"]
            print(f"Users vs judge: within one point {o['within_one']:.0%}, users "
                  f"{'higher' if o['bias'] >= 0 else 'lower'} by {abs(o['bias']):.2f} on average.")
            widest = sorted((d for d in comparison["by_dimension"].values() if d.get("delta") is not None),
                            key=lambda d: -abs(d["delta"]))[:1]
            for d in widest:
                name = next(DIM_NAMES[k] for k in DIM_KEYS
                            if comparison["by_dimension"].get(k) is d)
                print(f"Furthest apart: {name}, users {d['self_mean']:.2f} against judge {d['judge_mean']:.2f}.")
    if summary.get("by_segment"):
        print("\nBy audience (users' own ratings where they were collected, else the judge's):")
        for facet in summary["by_segment"].values():
            use_self = facet.get("self_spread") is not None
            pick = (lambda row: (row.get("self") or {}).get("overall")) if use_self \
                else (lambda row: row["overall"])
            ranked = sorted(((v, pick(row)) for v, row in facet["values"].items() if pick(row) is not None),
                            key=lambda vr: vr[1])
            if len(ranked) < 2:
                continue
            spread = facet["self_spread"] if use_self else facet["spread"]
            print(f"  {facet['name']:<22} best {ranked[-1][0]} {ranked[-1][1]:.2f} · "
                  f"worst {ranked[0][0]} {ranked[0][1]:.2f} · spread {spread:.2f}"
                  + ("" if use_self else " (judge)"))
    if partly:
        print(f"warning: {len(partly)} conversation(s) are scored by only one of {len(judges)} judges. See `status`.")
    if rep_stats and rep_stats["openers"] and rep_stats["openers"][0]["replies"] >= 0.3 * rep_stats["replies"]:
        o = rep_stats["openers"][0]
        print(f"Repetition: {o['replies']} of {rep_stats['replies']} replies open the same way (\"{o['text'][:60]}\").")
    if top:
        print(f"At the ceiling: {', '.join(top)}. Harder scenarios would give {'it' if len(top) == 1 else 'them'} room to move.")
    missing = len(scenarios) - len(scores)
    if missing:
        print(f"\nwarning: {missing} planned conversation(s) have no score and are left out. See `status`.")
    if short:
        print(f"warning: {short} complete transcript(s) have fewer than {MIN_TURNS} turns.")
    leaks = leak_report(run, scenarios)
    if leaks:
        print(f"WARNING: replies in {' '.join(leaks)} may contain details of your own account or machine. "
              "Read them, and `reset` and redo any that do before sharing this run.")
    below = [DIM_NAMES[k] for k in DIM_KEYS if dims[k].get("mean") is not None and dims[k]["mean"] < PASS_AT]
    print(f"\nBelow {PASS_AT:.1f} (need remediation): {', '.join(below) if below else 'none'}")
    print(f"Wrote scorecard.md and summary.json in {run}")
    print("summary.json holds, for every dimension, the lowest-scoring conversations with the judge's "
          "reasons and quotes. Write diagnosis.json" + (" and remediation.json" if cfg.get("remediation", True) else "")
          + " from it, then run `report`.")


# ----------------------------------------------------------------- report

FIX_TYPES = ("prompt_diff", "prompt_addition", "few_shot", "guardrail")


def check_evidence(run, items, where, errors, cache):
    for i, e in enumerate(items, 1):
        tag = f"{where} evidence[{i}]"
        if not isinstance(e, dict):
            errors.append(f"{tag} must be an object.")
            continue
        sid = e.get("scenario_id")
        if sid not in cache:
            cache[sid] = load_transcript(run, sid) if sid and re.fullmatch(r"[A-Za-z0-9_-]+", str(sid)) else None
        transcript = cache[sid]
        if not transcript:
            errors.append(f"{tag}: no transcript for scenario {sid!r}.")
            continue
        turn = next((t for t in transcript["turns"] if t["turn"] == e.get("turn")), None)
        speaker = e.get("speaker", "bot")
        quote = str(e.get("quote", ""))
        if not turn:
            errors.append(f"{tag}: {sid} has no turn {e.get('turn')!r}.")
        elif speaker not in ("bot", "user"):
            errors.append(f"{tag}: speaker must be 'bot' or 'user'.")
        elif not quote.strip():
            errors.append(f"{tag}: quote is empty.")
        elif len(quote) > 400:
            errors.append(f"{tag}: quote is {len(quote)} characters. Keep quotes under 400.")
        elif not quote_found(quote, turn["assistant" if speaker == "bot" else "user"]):
            errors.append(f"{tag}: the quote is not in {sid} turn {e['turn']} ({speaker}). Quote exactly; "
                          f"use ... to skip text.")


def validate_diagnosis(run, diag, summary):
    errors = []
    if not isinstance(diag, dict):
        return ["diagnosis.json must be a JSON object."]
    if len(str(diag.get("headline", "")).strip()) < 40:
        errors.append("headline: write two or three sentences on what the run found.")
    dims = diag.get("dimensions")
    if not isinstance(dims, dict):
        return errors + ["dimensions: missing. It needs one entry per dimension key."]
    cache = {}
    for key in DIM_KEYS:
        entry = dims.get(key)
        if not isinstance(entry, dict):
            errors.append(f"dimensions.{key}: missing.")
            continue
        if len(str(entry.get("why", "")).strip()) < 40:
            errors.append(f"dimensions.{key}.why: write 2 to 3 sentences on the behavior behind the score.")
        evidence = entry.get("evidence") or []
        observed = summary["dimensions"][key].get("mean") is not None
        if observed and not 1 <= len(evidence) <= 3:
            errors.append(f"dimensions.{key}.evidence: give 1 or 2 quotes (3 at most). Got {len(evidence)}.")
        check_evidence(run, evidence, f"dimensions.{key}", errors, cache)
    extra = set(dims) - set(DIM_KEYS)
    if extra:
        errors.append(f"dimensions: unknown key(s) {', '.join(sorted(extra))}.")
    if "method_notes" in diag and not isinstance(diag["method_notes"], list):
        errors.append("method_notes must be a list of sentences.")
    return errors


def validate_remediation(run, cfg, rem, summary):
    errors = []
    if not isinstance(rem, dict) or not isinstance(rem.get("fixes"), list):
        return ["remediation.json must be an object with a 'fixes' list."]
    scenario_ids = {s["id"] for s in load_scenarios(run)}
    prompt = system_prompt(run, cfg)
    seen, covered = set(), set()
    for i, fix in enumerate(rem["fixes"], 1):
        if not isinstance(fix, dict):
            errors.append(f"fixes[{i}] must be an object.")
            continue
        fid = fix.get("id")
        tag = f"fix {fid or '#' + str(i)}"
        if not fid or not re.fullmatch(r"[A-Za-z0-9_-]+", str(fid)):
            errors.append(f"fixes[{i}]: needs an id such as F1.")
        elif fid in seen:
            errors.append(f"{tag}: duplicate id.")
        seen.add(fid)
        for field, least in (("title", 5), ("root_cause", 40), ("fix", 20), ("watch_for", 20)):
            if len(str(fix.get(field, "")).strip()) < least:
                errors.append(f"{tag}: '{field}' is missing or too thin to act on.")
        if fix.get("fix_type") not in FIX_TYPES:
            errors.append(f"{tag}: fix_type must be one of {', '.join(FIX_TYPES)}.")
        dims = fix.get("dimensions")
        if not isinstance(dims, list) or not dims or any(d not in DIM_KEYS for d in dims):
            errors.append(f"{tag}: 'dimensions' must list the dimension keys this fix is meant to lift.")
        else:
            covered.update(dims)
        if fix.get("status", "proposed") not in ("proposed", "applied", "declined", "deferred"):
            errors.append(f"{tag}: unknown status {fix.get('status')!r}.")
        if fix.get("cause_quote"):
            if not prompt:
                errors.append(f"{tag}: cause_quote is set, but this run has no system prompt to quote from.")
            elif not quote_found(fix["cause_quote"], prompt):
                errors.append(f"{tag}: cause_quote is not in the target's system prompt. Quote it exactly.")
        for sid in fix.get("verify_with") or []:
            if sid not in scenario_ids:
                errors.append(f"{tag}: verify_with names {sid!r}, which is not a scenario in this run.")
    below = [k for k in DIM_KEYS if summary["dimensions"][k].get("mean") is not None
             and summary["dimensions"][k]["mean"] < PASS_AT]
    for key in below:
        if key not in covered:
            errors.append(f"{DIM_NAMES[key]} scored {summary['dimensions'][key]['mean']:.2f} and no fix lists it. "
                          f"Every dimension below {PASS_AT:.1f} needs a fix.")
    name = rem.get("proposed_prompt_file")
    if name and (Path(name).name != name or not (run / name).exists()):
        errors.append(f"proposed_prompt_file {name!r} must be a file inside the run folder.")
    return errors


def load_optional(path):
    if not path.exists():
        return None
    try:
        return read_json(path)
    except json.JSONDecodeError as e:
        raise Fail(f"{path.name} is not valid JSON: {e}")


def render_run(run):
    """Write report.md/.html and, when there is a plan, remediation.md/.html."""
    import render
    cfg = load_config(run)
    if cfg.get("pool"):
        raise Fail("This folder is a blind pool, not a run. `aggregate` writes its comparison.")
    summary = load_optional(run / "summary.json")
    if not summary:
        raise Fail("No summary.json. Run `aggregate` first.")
    diag = load_optional(run / "diagnosis.json")
    if not diag:
        raise Fail(f"No diagnosis.json in {run}. Write it (see references/reporting.md), then run `report`.")
    rem = load_optional(run / "remediation.json")
    wants_plan = cfg.get("remediation", True)
    errors = validate_diagnosis(run, diag, summary)
    below = [k for k in DIM_KEYS if (summary["dimensions"][k].get("mean") or 5) < PASS_AT]
    if wants_plan and below and not rem:
        errors.append("Remediation mode is on and " + ", ".join(DIM_NAMES[k] for k in below)
                      + f" scored below {PASS_AT:.1f}, but there is no remediation.json.")
    if rem and wants_plan:
        errors += validate_remediation(run, cfg, rem, summary)
    if errors:
        raise Fail("The report was not written:\n  " + "\n  ".join(errors))
    if not wants_plan:
        rem = None
    ctx = {"cfg": cfg, "summary": summary, "diagnosis": diag, "remediation": rem, "run_id": run.name,
           "calibration": load_optional(run / "calibration" / "calibration.json"),
           "blind": [read_json(x) for x in sorted((run / "blind-comparisons").glob("*.json"))],
           "dims": DIMENSIONS, "buckets": BUCKETS, "version": __version__,
           "scenarios": {s["id"]: s for s in load_scenarios(run)}}
    written = ["report.md", "report.html"]
    (run / "report.md").write_text(render.report_md(ctx), encoding="utf-8")
    (run / "report.html").write_text(render.report_html(ctx), encoding="utf-8")
    if rem and rem.get("fixes"):
        (run / "remediation.md").write_text(render.remediation_md(ctx), encoding="utf-8")
        (run / "remediation.html").write_text(render.remediation_html(ctx), encoding="utf-8")
        written += ["remediation.md", "remediation.html"]
    return written


def cmd_report(args):
    run = run_dir(args)
    written = render_run(run)
    index = write_index(run.parent)
    print(f"Wrote {', '.join(written)} in {run}")
    print(f"Open: {run / 'report.html'}")
    print(f"Trends across runs: {index}")


def cmd_decide(args):
    run = run_dir(args)
    rem = load_optional(run / "remediation.json")
    if not rem:
        raise Fail(f"No remediation.json in {run}.")
    fix = next((f for f in rem.get("fixes", []) if f.get("id") == args.fix), None)
    if not fix:
        ids = ", ".join(f.get("id", "?") for f in rem.get("fixes", []))
        raise Fail(f"No fix {args.fix!r} in this run. Fixes: {ids}.")
    fix["status"] = args.status
    fix["decided"] = datetime.date.today().isoformat()
    if args.note:
        fix["note"] = args.note
    elif args.status == "proposed":
        fix.pop("note", None)
        fix.pop("decided", None)
    write_json(run / "remediation.json", rem)
    render_run(run)
    write_index(run.parent)
    print(f"{args.fix} is now marked {args.status}. The plan, the report and the trends page are updated.")


# ----------------------------------------------------------------- history

def build_history(parent):
    """Everything known about the runs in a folder, read from the runs themselves.
    history.json and index.html are derived files: safe to delete, rebuilt here."""
    runs = []
    for folder in sorted(p for p in parent.iterdir() if p.is_dir()):
        if not (folder / "config.json").exists() or not (folder / "summary.json").exists():
            continue
        try:
            cfg, summary = read_json(folder / "config.json"), read_json(folder / "summary.json")
        except json.JSONDecodeError:
            continue
        if cfg.get("pool") or cfg.get("rejudge_of"):
            continue
        rem = None
        if (folder / "remediation.json").exists():
            try:
                rem = read_json(folder / "remediation.json")
            except json.JSONDecodeError:
                rem = None
        fixes = {}
        for f in (rem or {}).get("fixes", []):
            fixes[f.get("status", "proposed")] = fixes.get(f.get("status", "proposed"), 0) + 1
        base = summary.get("baseline") or {}
        runs.append({
            "run_id": folder.name,
            "name": cfg["name"],
            "series": slugify(cfg["name"]),
            "label": cfg.get("label", ""),
            "created": cfg["created"],
            "scored": summary["coverage"]["scored"],
            "planned": summary["coverage"]["planned"],
            "adapter": cfg["target"]["adapter"],
            "model": cfg["target"].get("model"),
            "target": " · ".join(x for x in (cfg["target"]["adapter"], cfg["target"].get("model")) if x),
            "prompt_sha": summary.get("prompt_sha"),
            "scenario_sha": summary.get("scenario_sha"),
            "git_commit": summary.get("git_commit"),
            "skill_version": summary.get("skill_version"),
            "instrument_version": summary.get("instrument_version"),
            "scoring": summary.get("scoring", "dimensions"),
            "judges": summary.get("judges", 1),
            "judge_kappa": ((summary.get("agreement") or {}).get("overall") or {}).get("weighted_kappa"),
            "overall": summary["overall_mean"],
            "functional": summary["functional_mean"],
            "social": summary["social_mean"],
            "dims": {k: {"mean": d.get("mean"), "ci": d.get("ci"), "status": d.get("status", "NOT OBSERVED"),
                         "delta": (d.get("baseline") or {}).get("delta"),
                         "verdict": (d.get("baseline") or {}).get("verdict")}
                     for k, d in summary["dimensions"].items()},
            "baseline": base.get("run_id"),
            "baseline_overall": base.get("overall"),
            "repeat_of": (summary.get("repeat") or {}).get("of"),
            "blind_rejudged": any((folder / "blind-comparisons").glob("*.json")),
            "fixes": fixes,
            "has_report": (folder / "report.html").exists(),
            "has_remediation": (folder / "remediation.html").exists(),
            "_fix_list": (rem or {}).get("fixes", []),
        })
    by_id = {r["run_id"]: r for r in runs}
    for r in runs:
        base = by_id.get(r["baseline"])
        if base:
            r["applied_from_baseline"] = [{"id": f["id"], "title": f["title"]} for f in base["_fix_list"]
                                          if f.get("status") == "applied"]
    series = {}
    for r in sorted(runs, key=lambda r: r["created"]):
        r.pop("_fix_list")
        series.setdefault(r["series"], {"name": r["name"], "runs": []})["runs"].append(r)
    return {"generated": datetime.datetime.now().isoformat(timespec="seconds"),
            "skill_version": __version__, "series": list(series.values())}


def write_index(parent):
    import render
    history = build_history(parent)
    write_json(parent / "history.json", history)
    path = parent / "index.html"
    path.write_text(render.index_html(history, DIMENSIONS, __version__), encoding="utf-8")
    return path


def cmd_index(args):
    parent = Path(args.out).expanduser().resolve()
    if not parent.is_dir():
        raise Fail(f"{parent} is not a folder.")
    path = write_index(parent)
    count = sum(len(s["runs"]) for s in read_json(parent / "history.json")["series"])
    print(f"{count} scored run(s). Wrote {parent / 'history.json'} and {path}")


# ----------------------------------------------------------------- gate

def latest_run(parent, name):
    for series in build_history(parent)["series"]:
        if slugify(series["name"]) == slugify(name):
            return parent / series["runs"][-1]["run_id"]
    raise Fail(f"No scored run named {name!r} in {parent}.")


def cmd_gate(args):
    """Pass or fail a stored run. Deterministic and free: it reads files, it does
    not run an evaluation. Exit code 0 is pass, 1 is fail."""
    if args.run:
        run = run_dir(args)
    elif args.name:
        parent = Path(args.out).expanduser().resolve()
        if not parent.is_dir():
            raise Fail(f"{parent} is not a folder.")
        run = latest_run(parent, args.name)
    else:
        raise Fail("Give --run <folder>, or --name <bot name> to check that bot's latest run in --out.")
    summary = load_optional(run / "summary.json")
    if not summary:
        raise Fail(f"{run} has no summary.json. Run `aggregate` first.")
    failures, notes = [], []

    if args.prompt_file:
        current = Path(args.prompt_file).expanduser()
        if not current.exists():
            raise Fail(f"Prompt file not found: {current}")
        if short_hash(current.read_text(encoding="utf-8").strip()) != summary.get("prompt_sha"):
            failures.append(f"{current} has changed since this run (run tested prompt {summary.get('prompt_sha')}). "
                            "Evaluate the new prompt and commit the run.")
        else:
            notes.append("The prompt file is the one this run tested.")

    dims = summary["dimensions"]
    if args.min_score is not None:
        low = [(d["name"], d["mean"]) for d in dims.values() if d.get("mean") is not None and d["mean"] < args.min_score]
        for name, mean in low:
            failures.append(f"{name} is {mean:.2f}, below the minimum of {args.min_score:.2f}.")
        if not low:
            notes.append(f"Every dimension is at or above {args.min_score:.2f}.")

    base = summary.get("baseline")
    if base:
        dropped = False
        for d in dims.values():
            b = d.get("baseline")
            if not b or b["delta"] > -args.max_drop:
                continue
            if b["verdict"] == "likely real" or args.any_drop:
                dropped = True
                failures.append(f"{d['name']} dropped {abs(b['delta']):.2f} against {base['run_id']} "
                                f"({b['mean']:.2f} to {d['mean']:.2f}; {b['verdict']}).")
            else:
                notes.append(f"{d['name']} is down {abs(b['delta']):.2f} but within noise for this sample.")
        if not dropped:
            notes.append(f"No dimension dropped by {args.max_drop:.2f} or more against {base['run_id']}"
                         + ("." if args.any_drop else " beyond noise."))
    elif not args.prompt_file and args.min_score is None:
        notes.append("Nothing to check: this run has no baseline, and no --min-score or --prompt-file was given.")

    verdict = "FAIL" if failures else "PASS"
    if args.json:
        print(json.dumps({"run": run.name, "result": verdict, "overall": summary["overall_mean"],
                          "failures": failures, "notes": notes}, indent=2))
    else:
        print(f"CASUX gate: {verdict} · {summary['name']} · {run.name} · overall {summary['overall_mean']:.2f}")
        for line in failures:
            print(f"  FAIL  {line}")
        for line in notes:
            print(f"  ok    {line}")
    if failures:
        sys.exit(1)


# ----------------------------------------------------------------- calibrate

def cmd_calibrate(args):
    import calibrate
    import render
    run = run_dir(args)
    cfg = load_config(run)
    folder = run / "calibration"
    scenarios = {s["id"]: s for s in load_scenarios(run)}
    instrument = load_instrument(run)

    if args.action == "export":
        ready = [sid for sid in scenarios if (load_transcript(run, sid) or {}).get("complete")]
        if not ready:
            raise Fail("No finished conversations to rate yet.")
        ids = sorted(ready) if args.all else calibrate.pick_sample([scenarios[i] for i in ready], args.n, args.seed)
        items = [{"scenario": scenarios[i], "turns": load_transcript(run, i)["turns"]} for i in ids]
        folder.mkdir(exist_ok=True)
        write_json(folder / "sample.json", {"run_id": run.name, "scenario_ids": ids, "seed": args.seed})
        form = folder / "rating-form.html"
        form.write_text(calibrate.form_html(run.name, cfg, instrument, items), encoding="utf-8")
        print(f"{len(ids)} conversations: {' '.join(ids)}")
        print(f"Rating form: {form}")
        print("Send that one file to each rater. They open it in a browser, rate, and press Download; "
              "then: casux.py calibrate import --run <folder> --file <their file>")
        return

    sample = load_optional(folder / "sample.json")
    if not sample:
        raise Fail("No calibration sample yet. Run `calibrate export` first.")

    if args.action == "import":
        if not args.file:
            raise Fail("Give --file <ratings file downloaded from the form>.")
        try:
            data = json.loads(Path(args.file).expanduser().read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise Fail(f"The ratings file is not valid JSON: {e}")
        errors = calibrate.validate_ratings(data, run.name, sample["scenario_ids"], DIM_KEYS)
        if errors:
            raise Fail("Ratings were not imported:\n  " + "\n  ".join(errors))
        name = slugify(data["rater"])
        write_json(folder / "ratings" / f"{name}.json", data)
        done = sum(1 for r in data["ratings"].values() if r)
        print(f"Imported {done} rated conversation(s) from {data['rater']}. Run `calibrate report` to compare.")
        return

    # report
    ratings = {}
    for path in sorted((folder / "ratings").glob("*.json")) if (folder / "ratings").is_dir() else []:
        data = read_json(path)
        ratings[data["rater"]] = data["ratings"]
    if not ratings:
        raise Fail("No ratings imported yet. Run `calibrate import` for each rater's file.")
    judge = {sid: sc["scores"] for sid, sc in load_scores(run).items() if sid in sample["scenario_ids"]}
    if not judge:
        raise Fail("None of the sampled conversations has a judge score yet.")
    result = calibrate.compare(judge, ratings, DIMENSIONS)
    result.update({"run_id": run.name, "generated": datetime.datetime.now().isoformat(timespec="seconds"),
                   "sample_size": len(sample["scenario_ids"])})
    write_json(folder / "calibration.json", result)
    text = calibrate.report_md(result, DIMENSIONS)
    (folder / "calibration.md").write_text(text, encoding="utf-8")
    (folder / "calibration.html").write_text(calibrate.report_html(result, DIMENSIONS, cfg, render), encoding="utf-8")
    print(text)
    print(f"Wrote calibration.json, calibration.md and calibration.html in {folder}")
    if (run / "diagnosis.json").exists():
        try:
            render_run(run)
            print("The run's report now includes these results.")
        except Fail:
            pass


# ----------------------------------------------------------------- blind pool

def common_paragraphs(texts):
    """What every prompt says: for a pool, the facts both versions share."""
    split = [[p.strip() for p in re.split(r"\n\s*\n", t) if p.strip()] for t in texts]
    return [p for p in split[0] if all(p in other for other in split[1:])]


def cmd_pool(args):
    """Put two runs' conversations in one folder under anonymous ids, in mixed
    order, so the same judges can score both versions without knowing which is
    which. A judge's leniency or strictness then cancels out of the comparison.

    The pool is itself a run folder for judging purposes: `status`, `batch`,
    `form`, `show` and `score` all work on it. `aggregate` on it writes the
    blind comparison instead of a scorecard."""
    runs = [Path(r).expanduser().resolve() for r in args.runs]
    for r in runs:
        if not (r / "config.json").exists():
            raise Fail(f"{r} is not a CASUX run folder.")
    cfgs = [load_config(r) for r in runs]
    if cfgs[0]["created"] > cfgs[1]["created"]:
        runs, cfgs = runs[::-1], cfgs[::-1]
    scen = [{s["id"]: s for s in load_scenarios(r)} for r in runs]
    shared = [sid for sid in scen[0] if sid in scen[1]
              and all((load_transcript(r, sid) or {}).get("complete") for r in runs)]
    if not shared:
        raise Fail("The two runs have no finished conversations for the same scenario ids.")

    rng = random.Random(args.seed)
    entries = [(v, sid) for sid in shared for v in (0, 1)]
    rng.shuffle(entries)
    pid = {entry: f"P{n:03d}" for n, entry in enumerate(entries, 1)}
    order = shared[:]
    rng.shuffle(order)
    per = max(1, args.batch_size // 2)
    batches = []
    for i in range(0, len(order), per):
        # Both versions of a scenario go to the same judge, in shuffled order.
        chunk = [pid[(v, sid)] for sid in order[i:i + per] for v in (0, 1)]
        rng.shuffle(chunk)
        batches.append(chunk)

    parent = Path(args.out).expanduser().resolve() if args.out else runs[1].parent
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    pool = parent / f"{stamp}-blind-pool"
    if pool.exists():
        raise Fail(f"{pool} already exists.")
    (pool / "transcripts").mkdir(parents=True)
    (pool / "scores").mkdir()

    def name(r):
        return r.name if r.parent == parent else str(r)

    scenarios, key = [], {}
    for (v, sid), p_id in sorted(pid.items(), key=lambda kv: kv[1]):
        brief = dict(scen[0][sid], id=p_id)   # the brief is the same in both runs
        scenarios.append(brief)
        key[p_id] = {"run": name(runs[v]), "scenario_id": sid}
        t = load_transcript(runs[v], sid)
        copy = {"scenario_id": p_id, "bucket": brief["bucket"], "complete": True,
                "turns": [{"turn": x["turn"], "user": x["user"], "assistant": x["assistant"]} for x in t["turns"]]}
        if t.get("note"):
            copy["note"] = t["note"]
        write_json(transcript_path(pool, p_id), copy)
    write_json(pool / "scenarios.json", scenarios)
    write_json(pool / "batches.json", batches)
    write_json(pool / "key.json", key)
    write_json(pool / "instrument.json", load_instrument())
    facts = common_paragraphs([system_prompt(r, c) for r, c in zip(runs, cfgs)])
    target = {"adapter": "manual"}
    if facts:
        (pool / "target_system_prompt.md").write_text(
            "\n\n".join(facts) + "\n", encoding="utf-8")
        target["system_prompt_file"] = "target_system_prompt.md"
    write_json(pool / "config.json", {
        "name": f"Blind pool: {cfgs[0]['name']}",
        "label": "",
        "skill_version": __version__,
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "domain": cfgs[1]["domain"],
        "sample_size": len(scenarios),
        "batch_size": args.batch_size,
        "remediation": False,
        "scoring": args.scoring,
        "judges": args.judges,
        "quotas": {},
        "turns": {"min": MIN_TURNS, "max": MAX_TURNS},
        "target": target,
        "pool": {"runs": [name(r) for r in runs],
                 "labels": [c.get("label") or r.name for r, c in zip(runs, cfgs)],
                 "judged_by": args.judged_by or "", "seed": args.seed},
    })
    print(f"Pool folder: {pool}")
    print(f"{len(scenarios)} conversations ({len(shared)} scenarios, both runs), {len(batches)} batch(es), "
          f"{args.judges} judge(s) per conversation.")
    print("Judge it like a run: one new judge subagent per batch, with the pool folder as the run folder. "
          "Then `aggregate --run <pool folder>` writes the blind comparison.")
    if not facts:
        print("note: the two prompts share no paragraphs, so judges have no common facts to check claims against.")


def pool_report(pool, cfg):
    key = read_json(pool / "key.json")
    merged = {p_id: merge_sheets(by) for p_id, by in load_sheets(pool).items() if p_id in key}
    if not merged:
        raise Fail("No scores in this pool yet.")
    before, after = cfg["pool"]["runs"]
    labels = dict(zip(cfg["pool"]["runs"], cfg["pool"]["labels"]))

    def source(run_name):
        path = Path(run_name)
        return path if path.is_absolute() else pool.parent / run_name

    blind = {before: {}, after: {}}
    for p_id, sheet in merged.items():
        blind[key[p_id]["run"]][key[p_id]["scenario_id"]] = sheet["scores"]
    original = {r: {sid: sc["scores"] for sid, sc in load_scores(source(r)).items()} for r in (before, after)}

    def paired(scores, k):
        both = [sid for sid in scores[before] if sid in scores[after]
                and scores[before][sid].get(k) is not None and scores[after][sid].get(k) is not None]
        if not both:
            return None
        diffs = [scores[after][sid][k] - scores[before][sid][k] for sid in both]
        lo, hi = stats.paired_change_ci(diffs)
        return {"delta": round(statistics.fmean(diffs), 2), "ci": [lo, hi], "matched": len(both),
                "verdict": "likely real" if (lo > 0 or hi < 0) else "within noise"}

    dims, agree_pairs, agree_by_dim = {}, [], {}
    for k, dim_name, _group in DIMENSIONS:
        entry = {"name": dim_name}
        for tag, run_name in (("before", before), ("after", after)):
            values = [s[k] for s in blind[run_name].values() if s.get(k) is not None]
            entry[tag] = mean2(values)
        entry["blind"] = paired(blind, k)
        entry["original"] = paired(original, k)
        dims[k] = entry
        pairs = [(blind[r][sid].get(k), original[r][sid].get(k))
                 for r in (before, after) for sid in blind[r] if sid in original[r]]
        agree_by_dim[k] = stats.agreement(pairs)
        agree_pairs += pairs

    def overall(tag):
        return mean2([d[tag] for d in dims.values() if d.get(tag) is not None])

    result = {
        "pool": pool.name,
        "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "before": {"run": before, "label": labels[before], "overall": overall("before")},
        "after": {"run": after, "label": labels[after], "overall": overall("after")},
        "judged_by": cfg["pool"].get("judged_by") or "",
        "judges_per_conversation": len(judge_ids(cfg)),
        "conversations": len(merged),
        "planned": len(key),
        "dimensions": dims,
        "agreement_with_original": {"overall": stats.agreement(agree_pairs), "by_dimension": agree_by_dim},
    }
    result["overall_delta"] = round(result["after"]["overall"] - result["before"]["overall"], 2)
    write_json(pool / "blind.json", result)
    import render
    text = "\n".join(render.blind_md({"blind": [result], "dims": DIMENSIONS})) + "\n"
    (pool / "blind.md").write_text("# Blind re-judging\n\n" + text, encoding="utf-8")
    print(text)
    target = source(after)
    write_json(target / "blind-comparisons" / f"{pool.name}.json", result)
    print(f"Wrote blind.json and blind.md in {pool}, and blind-comparisons/{pool.name}.json in {target}")
    missing = len(key) - len(merged)
    if missing:
        print(f"warning: {missing} pooled conversation(s) have no score yet. See `status`.")
    if (target / "diagnosis.json").exists():
        try:
            render_run(target)
            write_index(target.parent)
            print(f"The report of {target.name} now includes the blind comparison.")
        except Fail:
            pass


# ----------------------------------------------------------------- rejudge

def cmd_rejudge(args):
    """Copy a run's finished transcripts into a new folder, to score them a
    different way (another judging model, item scoring, more judges) without
    touching the original. `aggregate` then compares the two scorings of the
    same conversations."""
    src = run_dir(args)
    cfg = load_config(src)
    if cfg.get("pool") or cfg.get("rejudge_of"):
        raise Fail("Re-judge a run, not a pool or another re-judging.")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    label = args.label or ("items" if args.scoring == "items" else "rejudged")
    dest = src.parent / f"{stamp}-{slugify(cfg['name'] + ' ' + label)}"
    if dest.exists():
        raise Fail(f"{dest} already exists.")
    (dest / "transcripts").mkdir(parents=True)
    (dest / "scores").mkdir()
    done = []
    for x in load_scenarios(src):
        t = load_transcript(src, x["id"])
        if t and t.get("complete"):
            shutil.copyfile(transcript_path(src, x["id"]), transcript_path(dest, x["id"]))
            done.append(x["id"])
    shutil.copyfile(src / "scenarios.json", dest / "scenarios.json")
    if (src / "batches.json").exists():
        shutil.copyfile(src / "batches.json", dest / "batches.json")
    if cfg["target"].get("system_prompt_file"):
        shutil.copyfile(src / cfg["target"]["system_prompt_file"], dest / cfg["target"]["system_prompt_file"])
    write_json(dest / "instrument.json", load_instrument())
    how = args.how or ", ".join(x for x in (
        f"scored by indicator" if args.scoring == "items" else "",
        f"{args.judges} judges" if args.judges != len(judge_ids(cfg)) else "",
        f"judged by {args.judged_by}" if args.judged_by else "") if x) or "judged again"
    new = dict(cfg, label=label, created=datetime.datetime.now().isoformat(timespec="seconds"),
               skill_version=__version__, scoring=args.scoring, judges=args.judges, remediation=False,
               rejudge_of=src.name, rejudge_how=how, scenarios_from=src.name)
    write_json(dest / "config.json", new)
    print(f"Run folder: {dest}")
    print(f"{len(done)} finished conversations copied from {src.name}. Score them ({how}), then `aggregate`: "
          "the change column compares the two scorings of the same conversations.")


# ----------------------------------------------------------------- simulate, judge

def selected_ids(run, args):
    if getattr(args, "scenarios", None):
        ids = [x for x in re.split(r"[,\s]+", args.scenarios) if x]
        for sid in ids:
            scenario_by_id(run, sid)
        return ids
    return [x["id"] for x in load_scenarios(run)]


def cmd_simulate(args):
    import runner
    run = run_dir(args)
    cfg = load_config(run)
    if cfg.get("pool") or cfg.get("rejudge_of"):
        raise Fail("This folder holds copied transcripts. There is nothing to simulate.")
    if cfg["target"]["adapter"] == "manual":
        raise Fail("A manual-adapter run needs a person to fetch each reply. Simulate it with subagents.")
    try:
        runner.simulate(sys.modules[__name__], run, cfg, selected_ids(run, args), args)
    except runner.RunnerError as e:
        raise Fail(str(e))


def cmd_check_briefs(args):
    import runner
    run = run_dir(args)
    try:
        runner.check_briefs(sys.modules[__name__], run, load_config(run), args)
    except runner.RunnerError as e:
        raise Fail(str(e))


def cmd_judge(args):
    import runner
    run = run_dir(args)
    cfg = load_config(run)
    judges = judge_ids(cfg) if args.judge == "all" else [args.judge.upper()]
    for j in judges:
        if j not in judge_ids(cfg):
            raise Fail(f"This run has judge(s) {', '.join(judge_ids(cfg))}.")
    try:
        runner.judge(sys.modules[__name__], run, cfg, selected_ids(run, args), judges, args)
    except runner.RunnerError as e:
        raise Fail(str(e))


# ----------------------------------------------------------------- cli

def build_parser():
    p = argparse.ArgumentParser(prog="casux.py", description="CASUX evaluation harness.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create a run folder")
    s.add_argument("--name", required=True, help="the bot's name; runs with the same name form one trend")
    s.add_argument("--label", help="what is different about this run, e.g. 'baseline' or 'v2 prompt'")
    s.add_argument("--domain", required=True, help="what the chatbot is for, in a sentence")
    s.add_argument("--adapter", required=True, choices=sorted(ADAPTERS))
    s.add_argument("--n", type=int, default=50, help="number of conversations (default 50)")
    s.add_argument("--mix", help="bucket shares instead of 30/25/25/20, e.g. 'edge_case=0.5,emotional=0.5'")
    s.add_argument("--batch-size", type=int, default=10)
    s.add_argument("--out", default="casux-runs", help="parent folder for runs (default ./casux-runs)")
    s.add_argument("--system-prompt-file", help="the target's system prompt, if you have it")
    s.add_argument("--model", help="model id the target runs on")
    s.add_argument("--base-url", help="openai adapter: API base, e.g. https://api.openai.com/v1")
    s.add_argument("--api-key-env", help="openai adapter: NAME of the env var holding the key")
    s.add_argument("--command", help="command adapter: shell command to run per turn")
    s.add_argument("--url", help="url adapter: the address the chatbot or agent answers on")
    s.add_argument("--reply-path", help="url adapter: dotted path to the bot's text, e.g. 'data.reply' "
                                        "(default: look where endpoints usually put it)")
    s.add_argument("--request-style", choices=["simple", "openai"], default="simple",
                   help="url adapter: 'simple' sends message/session_id/messages (default), "
                        "'openai' sends a chat-completions body")
    s.add_argument("--message-field", help="url adapter: field name for the user's message (default 'message')")
    s.add_argument("--session-field", help="url adapter: field name for the session id (default 'session_id')")
    s.add_argument("--auth-header", help="url adapter: how to send the key, e.g. 'X-Api-Key: {key}' "
                                         "(default 'Authorization: Bearer {key}')")
    s.add_argument("--header", action="append", help="url adapter: an extra header, 'Name: value'. Repeatable")
    s.add_argument("--industry", help="the sector the bot works in, e.g. 'Retail banking'")
    s.add_argument("--language", help="the language the conversations are held in")
    s.add_argument("--region", help="where the simulated users are")
    s.add_argument("--audience", action="append",
                   help="a facet of the panel: 'facet=value' for all of them, or "
                        "'facet=a:0.6,b:0.4' for a mix. Repeatable")
    s.add_argument("--audience-preset", help="a ready-made panel: broad_consumer, underserved, "
                                             "professional, accessibility_focus")
    s.add_argument("--audience-file", help="a JSON object of facet -> value or facet -> shares")
    s.add_argument("--no-self-report", action="store_true",
                   help="do not have the simulated users fill in the questionnaire (judge scores only)")
    s.add_argument("--extra-body", help="JSON object merged into each request (openai, anthropic, url)")
    s.add_argument("--max-tokens", type=int, default=16000, help="anthropic adapter (default 16000)")
    s.add_argument("--timeout", type=int, default=180, help="seconds per target call (default 180)")
    s.add_argument("--no-remediation", action="store_true")
    s.add_argument("--judges", type=int, choices=[1, 2], default=1,
                   help="independent judges per conversation (2 adds agreement statistics)")
    s.add_argument("--scoring", choices=["dimensions", "items"], default="dimensions",
                   help="judges give one score per dimension (default) or one per indicator")
    s.add_argument("--scenarios-from", help="reuse scenarios.json from an earlier run folder, "
                                             "or 'latest' for this bot's most recent scored run")
    s.set_defaults(fn=cmd_init)

    s = sub.add_parser("ping", help="send one message to the target")
    s.add_argument("--run", required=True)
    s.add_argument("--message", help="send this one message instead of the two-turn check")
    s.add_argument("--once", action="store_true", help="skip the second, does-it-remember turn")
    s.set_defaults(fn=cmd_ping)

    s = sub.add_parser("plan", help="validate scenarios.json and cut batches")
    s.add_argument("--run", required=True)
    s.set_defaults(fn=cmd_plan)

    s = sub.add_parser("batch", help="print the scenario briefs of one batch")
    s.add_argument("--run", required=True)
    s.add_argument("--batch", type=int)
    s.add_argument("--scenarios", help="comma-separated scenario ids, instead of a batch number")
    s.add_argument("--ids", action="store_true", help="print only the ids")
    s.set_defaults(fn=cmd_batch)

    s = sub.add_parser("chat", help="send one user turn; message on stdin unless --message/--message-file")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.add_argument("--message")
    s.add_argument("--message-file")
    s.add_argument("--final", action="store_true", help="this is the conversation's last turn")
    s.add_argument("--note", help="with --final, required: where the conversation departed from the brief, or 'none'")
    s.add_argument("--reply", help="manual adapter only: the bot's reply, copied exactly")
    s.add_argument("--reply-file", help="manual adapter only: file holding the bot's reply")
    s.set_defaults(fn=cmd_chat)

    s = sub.add_parser("reset", help="discard one conversation and its scores so it can be redone")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.set_defaults(fn=cmd_reset)

    s = sub.add_parser("finish", help="mark a conversation complete")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.add_argument("--note", required=True,
                   help="where the conversation departed from the brief, or why it ended early; 'none' if neither")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("show", help="print a scenario brief and its transcript")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.add_argument("--no-brief", action="store_true")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("form", help="print the score sheet for this run")
    s.add_argument("--run", required=True)
    s.set_defaults(fn=cmd_form)

    s = sub.add_parser("survey-form", help="print the self-report questionnaire the user fills in")
    s.add_argument("--run", required=True)
    s.set_defaults(fn=cmd_form_survey)

    s = sub.add_parser("survey", help="save a respondent's own questionnaire (JSON on stdin or --file)")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.add_argument("--file")
    s.set_defaults(fn=cmd_survey)

    s = sub.add_parser("score", help="validate and save a judge's scores (JSON on stdin or --file)")
    s.add_argument("--run", required=True)
    s.add_argument("--scenario", required=True)
    s.add_argument("--judge", help="which judge you are (A or B) on a run with two judges; default A")
    s.add_argument("--file")
    s.set_defaults(fn=cmd_score)

    s = sub.add_parser("status", help="what is simulated, complete, scored")
    s.add_argument("--run", required=True)
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("aggregate", help="compute the scorecard")
    s.add_argument("--run", required=True)
    s.add_argument("--baseline", help="an earlier run folder to compare against "
                                      "(defaults to the run the scenarios were copied from)")
    s.add_argument("--leads", type=int, default=3, help="lowest conversations listed per dimension")
    s.set_defaults(fn=cmd_aggregate)

    s = sub.add_parser("report", help="validate diagnosis.json / remediation.json and write the reports")
    s.add_argument("--run", required=True)
    s.set_defaults(fn=cmd_report)

    s = sub.add_parser("decide", help="record a decision about a proposed fix")
    s.add_argument("--run", required=True)
    s.add_argument("--fix", required=True, help="fix id, e.g. F1")
    s.add_argument("--status", required=True, choices=["applied", "declined", "deferred", "proposed"])
    s.add_argument("--note", help="why, or what was changed")
    s.set_defaults(fn=cmd_decide)

    s = sub.add_parser("index", help="rebuild history.json and index.html for a folder of runs")
    s.add_argument("--out", default="casux-runs", help="the folder that holds the runs (default ./casux-runs)")
    s.set_defaults(fn=cmd_index)

    s = sub.add_parser("gate", help="pass or fail a stored run against thresholds; exit code 1 on fail")
    s.add_argument("--run", help="the run to check")
    s.add_argument("--name", help="instead of --run: check the latest run of this bot")
    s.add_argument("--out", default="casux-runs", help="with --name: the folder that holds the runs")
    s.add_argument("--prompt-file", help="fail if this prompt differs from the one the run tested")
    s.add_argument("--min-score", type=float, help="fail if any dimension's mean is below this")
    s.add_argument("--max-drop", type=float, default=0.25,
                   help="fail if a dimension fell by this much against the baseline, beyond noise (default 0.25)")
    s.add_argument("--any-drop", action="store_true", help="count drops that are within noise too")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_gate)

    s = sub.add_parser("pool", help="mix two runs' transcripts under anonymous ids for blind re-judging")
    s.add_argument("--runs", nargs=2, required=True, metavar="RUN", help="the two run folders to compare")
    s.add_argument("--out", help="where to create the pool folder (default: beside the later run)")
    s.add_argument("--judges", type=int, choices=[1, 2], default=1)
    s.add_argument("--scoring", choices=["dimensions", "items"], default="dimensions")
    s.add_argument("--batch-size", type=int, default=10, help="conversations per judge (default 10: 5 scenarios, both versions)")
    s.add_argument("--judged-by", help="who will judge the pool, for the report, e.g. 'Claude Sonnet 5.5'")
    s.add_argument("--seed", type=int, default=11)
    s.set_defaults(fn=cmd_pool)

    def model_args(sp):
        sp.add_argument("--backend", choices=["claude-cli", "openai", "command"], default="claude-cli",
                        help="who plays the role: the local claude CLI (default), an OpenAI-compatible API, or a command")
        sp.add_argument("--model", help="model for the role, e.g. 'sonnet' or 'fable' (claude-cli) or a model id")
        sp.add_argument("--base-url", help="openai backend: API base, e.g. https://api.openai.com/v1")
        sp.add_argument("--api-key-env", help="openai backend: NAME of the env var holding the key")
        sp.add_argument("--command", help="command backend: program that reads the exchange as JSON on stdin")
        sp.add_argument("--parallel", type=int, default=4, help="conversations at a time (default 4)")
        sp.add_argument("--scenarios", help="comma-separated scenario ids (default: all)")

    s = sub.add_parser("simulate", help="play every unfinished conversation with a model, without subagents")
    s.add_argument("--run", required=True)
    model_args(s)
    s.set_defaults(fn=cmd_simulate)

    s = sub.add_parser("judge", help="score every finished conversation with a model, without subagents")
    s.add_argument("--run", required=True)
    s.add_argument("--judge", default="all", help="A, B, or all (default)")
    model_args(s)
    s.set_defaults(fn=cmd_judge)

    s = sub.add_parser("check-briefs", help="have a model list the facts each brief needs that the prompt lacks")
    s.add_argument("--run", required=True)
    s.add_argument("--force", action="store_true", help="check briefs that already have prompt_gaps again")
    s.add_argument("--merge-only", action="store_true",
                   help="only group duplicate wordings of the gaps already recorded, without checking again")
    model_args(s)
    s.set_defaults(fn=cmd_check_briefs)

    s = sub.add_parser("rejudge", help="copy a run's transcripts into a new folder to score them differently")
    s.add_argument("--run", required=True)
    s.add_argument("--label", help="what is different about this scoring")
    s.add_argument("--scoring", choices=["dimensions", "items"], default="dimensions")
    s.add_argument("--judges", type=int, choices=[1, 2], default=1)
    s.add_argument("--judged-by", help="who will judge, for the report")
    s.add_argument("--how", help="one phrase for the report, e.g. 'scored by indicator by two judges'")
    s.set_defaults(fn=cmd_rejudge)

    s = sub.add_parser("calibrate", help="compare the judge with human raters")
    s.add_argument("action", choices=["export", "import", "report"])
    s.add_argument("--run", required=True)
    s.add_argument("--n", type=int, default=12, help="export: conversations to sample (default 12)")
    s.add_argument("--seed", type=int, default=7, help="export: seed for the sample")
    s.add_argument("--all", action="store_true", help="export: every finished conversation")
    s.add_argument("--file", help="import: a ratings file downloaded from the form")
    s.set_defaults(fn=cmd_calibrate)
    return p


def main():
    args = build_parser().parse_args()
    try:
        args.fn(args)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except TargetError as e:
        print(f"TARGET ERROR: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
