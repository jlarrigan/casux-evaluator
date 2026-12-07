"""Read-only views of a casux-runs folder, and a checked wrapper around casux.py.

The CLI is the engine. Nothing here reimplements validation, statistics or report
rendering: those live in casux.py and must keep living there, so the skill and this
server can never disagree about what a run means. This module only locates files,
parses the JSON the harness already wrote, and builds argv lists.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parent
REPO = WEB.parent
CASUX = REPO / "skills" / "casux-evaluator" / "scripts" / "casux.py"

SAFE = re.compile(r"^[A-Za-z0-9 ._:/-]{1,200}$")
# Audience values are prose: "Utilities (water, power)", "older adult, less
# confident with text". Wider than SAFE, still nothing a shell would notice.
SAFE_TEXT = re.compile(r"^[A-Za-z0-9 ,.()&/'’+-]{1,120}$")
SAFE_HEADER = re.compile(r"^[A-Za-z0-9-]{1,64}:[ \t]*[A-Za-z0-9 ._:/{}+=-]{1,200}$")
ADAPTERS = ("claude-cli", "anthropic", "openai", "url", "command", "manual")
FIX_STATUSES = ("proposed", "applied", "declined", "deferred")


class HarnessError(RuntimeError):
    """Something the caller asked for cannot be done. Becomes a 4xx."""


def read_json(path: Path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def checked_url(value):
    """A target URL. Must be http(s); anything else is not a bot we can post to."""
    if not value:
        return None
    text = str(value).strip()
    if not re.match(r"^https?://[^\s\"'<>\\]{3,500}$", text):
        raise HarnessError("The bot URL must start with http:// or https:// and contain no spaces.")
    return text


def checked_text(value, what):
    """A prose value, such as an industry or a demographic band."""
    if value is None or value == "":
        return None
    text = str(value).strip()
    if not SAFE_TEXT.match(text):
        raise HarnessError(f"{text!r} is not a value this {what} accepts.")
    return text


def checked(value, what):
    """Reject anything that is not a plain, short, printable token.

    Arguments reach the CLI as their own argv items and never through a shell,
    so this is a second line of defence rather than the only one.
    """
    if value is None or value == "":
        return None
    text = str(value)
    if not SAFE.match(text):
        raise HarnessError(f"The {what} contains characters that are not allowed.")
    return text


def instrument_catalogue():
    """The nine dimensions with their anchors and indicators, for the overview
    page. The same file the judges and the questionnaire are built from."""
    data = read_json(REPO / "skills" / "casux-evaluator" / "references" / "instrument.json")
    if not data:
        raise HarnessError("references/instrument.json is missing or unreadable.")
    return data


def audience_catalogue():
    """The facets, values and presets the new-run form offers. One source of
    truth with the CLI: both read references/audience.json."""
    data = read_json(REPO / "skills" / "casux-evaluator" / "references" / "audience.json")
    if not data:
        raise HarnessError("references/audience.json is missing or unreadable.")
    return data


class Workspace:
    """One casux-runs folder."""

    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------- paths

    def run_path(self, run_id: str) -> Path:
        """The folder for a run id, refusing anything that escapes the root."""
        if not run_id or "/" in run_id or "\\" in run_id or run_id.startswith("."):
            raise HarnessError(f"{run_id!r} is not a run id.")
        path = (self.root / run_id).resolve()
        if path.parent != self.root or not (path / "config.json").exists():
            raise HarnessError(f"No run {run_id!r} in {self.root}.")
        return path

    # ------------------------------------------------------------- the CLI

    def cli(self, args, timeout: int = 180) -> dict:
        """Run one casux.py subcommand and wait. The long ones go through jobs.py."""
        proc = subprocess.run([sys.executable, str(CASUX), *args],
                              capture_output=True, text=True, timeout=timeout, cwd=str(REPO))
        return {"argv": list(args), "code": proc.returncode,
                "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}

    def cli_ok(self, args, timeout: int = 180) -> dict:
        result = self.cli(args, timeout)
        if result["code"] != 0:
            raise HarnessError(result["stderr"] or result["stdout"] or f"casux.py {args[0]} failed.")
        return result

    # ------------------------------------------------------------- history

    def _history_is_stale(self) -> bool:
        path = self.root / "history.json"
        if not path.exists():
            return True
        built = path.stat().st_mtime
        for folder in self.root.iterdir():
            summary = folder / "summary.json"
            if folder.is_dir() and summary.exists() and summary.stat().st_mtime > built:
                return True
        return False

    def history(self, rebuild: bool = False) -> dict:
        """history.json, rebuilt through the CLI when a run has been scored since."""
        if rebuild or self._history_is_stale():
            self.cli(["index", "--out", str(self.root)])
        return read_json(self.root / "history.json",
                         {"series": [], "generated": None, "skill_version": None})

    def unscored_runs(self) -> list:
        """Runs that exist but have no summary.json, so history.json cannot see them."""
        rows = []
        for folder in sorted(self.root.iterdir()):
            if not folder.is_dir() or not (folder / "config.json").exists():
                continue
            if (folder / "summary.json").exists():
                continue
            cfg = read_json(folder / "config.json", {}) or {}
            scenarios = read_json(folder / "scenarios.json", []) or []
            transcripts = list((folder / "transcripts").glob("*.json")) if (folder / "transcripts").is_dir() else []
            complete = sum(1 for p in transcripts if (read_json(p, {}) or {}).get("complete"))
            scores = list((folder / "scores").glob("*.json")) if (folder / "scores").is_dir() else []
            rows.append({
                "run_id": folder.name,
                "name": cfg.get("name", folder.name),
                "label": cfg.get("label", ""),
                "created": cfg.get("created"),
                "kind": "pool" if cfg.get("pool") else ("rejudge" if cfg.get("rejudge_of") else "run"),
                "planned": cfg.get("sample_size") or len(scenarios),
                "scenarios": len(scenarios),
                "complete": complete,
                "scores": len(scores),
                "adapter": (cfg.get("target") or {}).get("adapter"),
                "model": (cfg.get("target") or {}).get("model"),
            })
        return rows

    # ------------------------------------------------------------- one run

    def run_detail(self, run_id: str) -> dict:
        run = self.run_path(run_id)
        scenarios = read_json(run / "scenarios.json", []) or []
        names = ("report.html", "report.md", "remediation.html", "remediation.md",
                 "scorecard.md", "proposed_system_prompt.md", "target_system_prompt.md",
                 "scenarios.json", "summary.json", "index.html")
        return {
            "run_id": run_id,
            "config": read_json(run / "config.json", {}),
            "summary": read_json(run / "summary.json"),
            "diagnosis": read_json(run / "diagnosis.json"),
            "remediation": read_json(run / "remediation.json"),
            "usage": read_json(run / "usage.json", []),
            "scenario_count": len(scenarios),
            "files": {name: (run / name).exists() for name in names},
            "blind_comparisons": sorted(p.name for p in (run / "blind-comparisons").glob("*.json"))
            if (run / "blind-comparisons").is_dir() else [],
        }

    def scenarios(self, run_id: str) -> list:
        return read_json(self.run_path(run_id) / "scenarios.json", []) or []

    def judges(self, run_id: str) -> list:
        count = (read_json(self.run_path(run_id) / "config.json", {}) or {}).get("judges", 1)
        try:
            count = max(1, min(2, int(count)))
        except (TypeError, ValueError):
            count = 1
        return ["A", "B"][:count]

    def _score_path(self, run: Path, scenario_id: str, judge: str) -> Path:
        name = f"{scenario_id}.json" if judge == "A" else f"{scenario_id}.{judge}.json"
        return run / "scores" / name

    # ------------------------------------------------------------- transcripts

    def transcript_index(self, run_id: str) -> list:
        """One row per planned conversation: is it recorded, finished, scored."""
        run = self.run_path(run_id)
        judges = self.judges(run_id)
        rows = []
        for scenario in self.scenarios(run_id):
            sid = scenario["id"]
            transcript = read_json(run / "transcripts" / f"{sid}.json")
            scored, means = [], []
            for judge in judges:
                sheet = read_json(self._score_path(run, sid, judge))
                if not sheet:
                    continue
                scored.append(judge)
                values = [v for v in (sheet.get("scores") or {}).values() if isinstance(v, (int, float))]
                if values:
                    means.append(sum(values) / len(values))
            rows.append({
                "id": sid,
                "bucket": scenario.get("bucket"),
                "title": scenario.get("title", ""),
                "planned_turns": scenario.get("planned_turns"),
                "turns": len(transcript["turns"]) if transcript else 0,
                "complete": bool(transcript and transcript.get("complete")),
                "scored_by": scored,
                "judges": judges,
                "mean": round(sum(means) / len(means), 2) if means else None,
            })
        return rows

    def transcript(self, run_id: str, scenario_id: str) -> dict:
        """A conversation with its brief and every judge's sheet, ready to display."""
        run = self.run_path(run_id)
        if not re.match(r"^[A-Za-z0-9._-]{1,40}$", scenario_id or ""):
            raise HarnessError(f"{scenario_id!r} is not a scenario id.")
        scenario = next((s for s in self.scenarios(run_id) if s["id"] == scenario_id), None)
        if scenario is None:
            raise HarnessError(f"No scenario {scenario_id} in {run_id}.")
        sheets = []
        for judge in self.judges(run_id):
            sheet = read_json(self._score_path(run, scenario_id, judge))
            if sheet:
                sheet.setdefault("judge", judge)
                sheets.append(sheet)
        # Flattened so the viewer can mark the turns a judge actually quoted.
        evidence = [dict(item, judge=sheet.get("judge"))
                    for sheet in sheets for item in (sheet.get("evidence") or [])]
        return {"run_id": run_id, "scenario": scenario,
                "transcript": read_json(run / "transcripts" / f"{scenario_id}.json"),
                "sheets": sheets, "evidence": evidence,
                "response": read_json(run / "responses" / f"{scenario_id}.json"),
                "instrument": self.instrument_items(run_id)}

    def instrument_items(self, run_id: str) -> dict:
        """dimension -> [{id, self_item}], for showing a questionnaire answer."""
        instrument = read_json(self.run_path(run_id) / "instrument.json") or {}
        return {d["key"]: [{"id": i["id"], "text": i.get("self_item") or i.get("text", "")}
                           for i in d.get("indicators", [])]
                for d in instrument.get("dimensions", [])}

    def text_file(self, run_id: str, name: str) -> str:
        """One of the run's own output files, by exact name. No globbing, no paths."""
        allowed = {"report.html", "report.md", "remediation.html", "remediation.md", "scorecard.md",
                   "proposed_system_prompt.md", "target_system_prompt.md", "scenarios.json", "summary.json"}
        if name not in allowed:
            raise HarnessError(f"{name!r} is not a file this server serves.")
        path = self.run_path(run_id) / name
        if not path.exists():
            raise HarnessError(f"{run_id} has no {name}. Run the step that writes it first.")
        return path.read_text(encoding="utf-8")

    # ------------------------------------------------------------- writes

    def save_scenarios(self, run_id: str, scenarios) -> dict:
        """Write scenarios.json, then let `plan` decide whether it is valid.

        The previous file is restored when `plan` rejects the new one, so a bad
        paste cannot destroy a working scenario set.
        """
        run = self.run_path(run_id)
        if not isinstance(scenarios, list) or not scenarios:
            raise HarnessError("Scenarios must be a non-empty JSON array.")
        path = run / "scenarios.json"
        backup = path.read_text(encoding="utf-8") if path.exists() else None
        tmp = path.with_name("scenarios.json.tmp")
        tmp.write_text(json.dumps(scenarios, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(path)
        result = self.cli(["plan", "--run", str(run)])
        if result["code"] != 0 and backup is not None:
            path.write_text(backup, encoding="utf-8")
            result["restored"] = True
        return result

    def decide(self, run_id: str, fix_id: str, status: str, note=None) -> dict:
        run = self.run_path(run_id)
        if status not in FIX_STATUSES:
            raise HarnessError(f"{status!r} is not a fix status.")
        if not re.match(r"^[A-Za-z0-9_-]{1,20}$", fix_id or ""):
            raise HarnessError(f"{fix_id!r} is not a fix id.")
        args = ["decide", "--run", str(run), "--fix", fix_id, "--status", status]
        if note:
            args += ["--note", str(note)[:500]]
        return self.cli_ok(args)

    def create_run(self, body: dict) -> dict:
        """`casux.py init`. Every value is checked and passed as its own argv item."""
        name = checked(body.get("name"), "name")
        domain = checked(body.get("domain"), "domain")
        adapter = body.get("adapter")
        if not name or not domain:
            raise HarnessError("A run needs a name and a domain.")
        if adapter not in ADAPTERS:
            raise HarnessError(f"{adapter!r} is not one of the five adapters.")
        try:
            n = int(body.get("n") or 50)
        except (TypeError, ValueError):
            raise HarnessError("Sample size must be a whole number.")
        if not 4 <= n <= 500:
            raise HarnessError("Sample size must be between 4 and 500.")
        args = ["init", "--name", name, "--domain", domain, "--adapter", adapter,
                "--out", str(self.root), "--n", str(n)]
        for flag, key, what in (("--label", "label", "label"), ("--model", "model", "model"),
                                ("--base-url", "base_url", "base URL"),
                                ("--api-key-env", "api_key_env", "key variable name"),
                                ("--mix", "mix", "mix"),
                                ("--scenarios-from", "scenarios_from", "scenarios-from value")):
            value = checked(body.get(key), what)
            if value:
                args += [flag, value]
        if body.get("judges") == 2:
            args += ["--judges", "2"]
        if body.get("scoring") == "items":
            args += ["--scoring", "items"]
        if body.get("remediation") is False:
            args += ["--no-remediation"]
        if body.get("self_report") is False:
            args += ["--no-self-report"]

        if adapter == "url":
            args += ["--url", checked_url(body.get("url"))]
            for flag, key, what in (("--reply-path", "reply_path", "reply path"),
                                    ("--message-field", "message_field", "message field"),
                                    ("--session-field", "session_field", "session field")):
                value = checked(body.get(key), what)
                if value:
                    args += [flag, value]
            if body.get("request_style") in ("simple", "openai"):
                args += ["--request-style", body["request_style"]]
            auth = body.get("auth_header")
            if auth:
                if not SAFE_HEADER.match(str(auth)):
                    raise HarnessError("The auth header must look like 'X-Api-Key: {key}'.")
                args += ["--auth-header", str(auth)]
            for header in body.get("headers") or []:
                if not SAFE_HEADER.match(str(header)):
                    raise HarnessError(f"{header!r} is not a header of the form 'Name: value'.")
                args += ["--header", str(header)]

        # The panel. A facet is a single value for everyone, or shares that
        # become quotas; casux.py checks the facet names against its catalogue.
        preset = checked(body.get("audience_preset"), "audience preset")
        if preset:
            args += ["--audience-preset", preset]
        for facet, value in (body.get("audience") or {}).items():
            if not re.match(r"^[a-z_]{1,32}$", str(facet)):
                raise HarnessError(f"{facet!r} is not an audience facet name.")
            if isinstance(value, dict):
                parts = []
                for name, share in value.items():
                    try:
                        share = float(share)
                    except (TypeError, ValueError):
                        raise HarnessError(f"{facet}: {share!r} is not a share.")
                    parts.append(f"{checked_text(name, 'facet value')}:{share:g}")
                if parts:
                    args += ["--audience", f"{facet}=" + ",".join(parts)]
            elif value:
                args += ["--audience", f"{facet}={checked_text(value, 'facet value')}"]

        scratch = None
        prompt = body.get("system_prompt")
        if prompt:
            # init copies the file into the run folder, so a scratch copy is enough.
            scratch = self.root / f".prompt-{datetime.datetime.now():%Y%m%d%H%M%S%f}.md"
            scratch.write_text(str(prompt), encoding="utf-8")
            args += ["--system-prompt-file", str(scratch)]
        try:
            result = self.cli_ok(args)
        finally:
            if scratch is not None and scratch.exists():
                scratch.unlink()
        match = re.search(r"Run folder:\s*(.+)", result["stdout"])
        result["run_id"] = Path(match.group(1).strip()).name if match else None
        return result
