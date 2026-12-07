"""Tests for the CASUX harness. Standard library only.

Run from the repository root:

    python3 -m unittest discover -s tests -v

Nothing here calls a model. The end-to-end test drives the whole pipeline with
a scripted stand-in for the bot and hand-written score sheets.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "casux-evaluator" / "scripts"
CASUX = SCRIPTS / "casux.py"
sys.path.insert(0, str(SCRIPTS))

import casux  # noqa: E402
import stats  # noqa: E402

ECHO_BOT = """import json, sys
turn = json.load(sys.stdin)
print(f"Thanks for reaching out! You said: {turn['message']} (turn {turn['turn']})")
"""


def run_cli(*args, stdin=None, check=True):
    proc = subprocess.run([sys.executable, str(CASUX), *map(str, args)],
                          input=stdin, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise AssertionError(f"casux.py {' '.join(map(str, args))} failed:\n{proc.stdout}\n{proc.stderr}")
    return proc


def make_scenarios(n=8):
    quota = casux.quotas(n)
    out = []
    for bucket in casux.BUCKET_KEYS:
        for _ in range(quota[bucket]):
            sid = f"S{len(out) + 1:03d}"
            beats = []
            if bucket == "pivot":
                beats = [{"turn": 3, "type": "pivot", "what": "changes their mind"}]
            elif bucket != "happy_path":
                beats = [{"turn": 2, "type": "complication", "what": "something goes wrong"}]
            out.append({"id": sid, "bucket": bucket, "title": f"Scenario {sid}", "persona": {"who": "a customer"},
                        "goal": "get an answer", "opening": f"asks question {sid}", "planned_turns": 5,
                        "beats": beats, "success_looks_like": "answers it"})
    return out


def score_sheet(value, robustness=4):
    scores = {k: value for k in casux.DIM_KEYS}
    scores["robustness"] = robustness
    return {
        "scores": scores,
        "rationale": {k: f"Reason for {k}." for k in casux.DIM_KEYS},
        "evidence": [{"dimension": k, "turn": 1, "speaker": "bot", "quote": "Thanks for reaching out!",
                      "note": "templated opener"} for k in casux.DIM_KEYS],
        "summary": "A scripted conversation.",
    }


class Quotas(unittest.TestCase):
    def test_split_adds_up_and_follows_the_mix(self):
        self.assertEqual(casux.quotas(100), {"happy_path": 30, "pivot": 25, "edge_case": 25, "emotional": 20})
        self.assertEqual(casux.quotas(50), {"happy_path": 15, "pivot": 13, "edge_case": 12, "emotional": 10})
        for n in (4, 6, 8, 17, 33, 99):
            q = casux.quotas(n)
            self.assertEqual(sum(q.values()), n)
            self.assertTrue(all(v >= 1 for v in q.values()), q)


class Quotes(unittest.TestCase):
    SOURCE = "Thank you for contacting us!  It’s a “great” choice, and it ships on Monday."

    def test_exact_quote_is_found(self):
        self.assertTrue(casux.quote_found("Thank you for contacting us!", self.SOURCE))

    def test_whitespace_and_curly_quotes_do_not_matter(self):
        self.assertTrue(casux.quote_found("us! It's a \"great\" choice", self.SOURCE))

    def test_ellipsis_skips_text_but_keeps_order(self):
        self.assertTrue(casux.quote_found("Thank you ... ships on Monday.", self.SOURCE))
        self.assertFalse(casux.quote_found("ships on Monday ... Thank you", self.SOURCE))

    def test_paraphrase_is_rejected(self):
        self.assertFalse(casux.quote_found("Thanks for contacting us", self.SOURCE))


class Statistics(unittest.TestCase):
    def test_status_thresholds(self):
        self.assertEqual(casux.status_for(4.0), "PASS")
        self.assertEqual(casux.status_for(3.99), "NEEDS WORK")
        self.assertEqual(casux.status_for(3.0), "NEEDS WORK")
        self.assertEqual(casux.status_for(2.99), "FAIL")

    def test_interval_is_repeatable_and_brackets_the_mean(self):
        values = [2, 2, 3, 3, 3, 4, 4, 5]
        lo, hi = casux.bootstrap_ci(values)
        self.assertEqual([lo, hi], casux.bootstrap_ci(values))
        self.assertLess(lo, sum(values) / len(values))
        self.assertGreater(hi, sum(values) / len(values))

    def test_interval_of_identical_scores_has_no_width(self):
        self.assertEqual(casux.bootstrap_ci([3, 3, 3, 3]), [3.0, 3.0])


class ScenarioRules(unittest.TestCase):
    def cfg(self, n=8):
        return {"sample_size": n, "quotas": casux.quotas(n)}

    def test_a_valid_set_passes(self):
        errors, _ = casux.validate_scenarios(make_scenarios(), self.cfg())
        self.assertEqual(errors, [])

    def test_pivot_must_land_on_turn_three_or_four(self):
        scenarios = make_scenarios()
        pivot = next(s for s in scenarios if s["bucket"] == "pivot")
        pivot["beats"][0]["turn"] = 5
        errors, _ = casux.validate_scenarios(scenarios, self.cfg())
        self.assertTrue(any("turn 3 or 4" in e for e in errors), errors)

    def test_bucket_quota_is_enforced(self):
        scenarios = make_scenarios()
        scenarios[0]["bucket"] = "emotional"
        scenarios[0]["beats"] = [{"turn": 2, "type": "mood_shift", "what": "gets annoyed"}]
        errors, _ = casux.validate_scenarios(scenarios, self.cfg())
        self.assertTrue(any("quota" in e for e in errors), errors)

    def test_turn_count_must_be_five_to_eight(self):
        scenarios = make_scenarios()
        scenarios[0]["planned_turns"] = 3
        errors, _ = casux.validate_scenarios(scenarios, self.cfg())
        self.assertTrue(any("planned_turns" in e for e in errors), errors)


class ScoreRules(unittest.TestCase):
    TRANSCRIPT = {"turns": [{"turn": 1, "user": "hi", "assistant": "Thanks for reaching out! How can I help?"}]}

    def test_a_complete_sheet_passes(self):
        self.assertEqual(casux.validate_score(score_sheet(3), self.TRANSCRIPT), [])

    def test_out_of_range_score_is_rejected(self):
        sheet = score_sheet(3)
        sheet["scores"]["humanness"] = 6
        self.assertTrue(any("humanness" in e for e in casux.validate_score(sheet, self.TRANSCRIPT)))

    def test_low_score_needs_a_quote(self):
        sheet = score_sheet(2)
        sheet["evidence"] = [e for e in sheet["evidence"] if e["dimension"] not in ("sentiment",)]
        errors = casux.validate_score(sheet, self.TRANSCRIPT)
        self.assertTrue(any("sentiment is scored 2 with no evidence" in e for e in errors), errors)

    def test_invented_quote_is_rejected(self):
        sheet = score_sheet(4)
        sheet["evidence"][0]["quote"] = "I am delighted to assist you today"
        self.assertTrue(any("not in the bot's turn" in e for e in casux.validate_score(sheet, self.TRANSCRIPT)))

    def test_null_is_allowed_with_a_reason(self):
        sheet = score_sheet(4, robustness=None)
        self.assertEqual(casux.validate_score(sheet, self.TRANSCRIPT), [])


class EndToEnd(unittest.TestCase):
    """init, plan, chat, score, aggregate, report, decide, a second run, index."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.bot = self.dir / "echo_bot.py"
        self.bot.write_text(ECHO_BOT)
        self.prompt = self.dir / "prompt.md"
        self.prompt.write_text("You are a support bot. Always thank the customer in every reply.\n")
        self.runs = self.dir / "casux-runs"

    def tearDown(self):
        self.tmp.cleanup()

    def start_run(self, label, extra=()):
        out = run_cli("init", "--name", "Echo Bot", "--label", label, "--domain", "testing", "--adapter", "command",
                      "--command", f"{sys.executable} {self.bot}", "--n", 8, "--batch-size", 4,
                      "--system-prompt-file", self.prompt, "--out", self.runs, *extra).stdout
        return Path(next(line.split(":", 1)[1].strip() for line in out.splitlines() if line.startswith("Run folder")))

    def simulate_and_score(self, run, value):
        for scenario in json.loads((run / "scenarios.json").read_text()):
            sid = scenario["id"]
            for turn in range(1, 6):
                args = ["chat", "--run", run, "--scenario", sid] + (["--final", "--note", "none"] if turn == 5 else [])
                run_cli(*args, stdin=f"message {turn} with 'quotes' and $symbols")
            robustness = None if scenario["bucket"] == "happy_path" else value
            run_cli("score", "--run", run, "--scenario", sid, stdin=json.dumps(score_sheet(value, robustness)))

    def write_words(self, run):
        evidence = [{"scenario_id": "S001", "turn": 1, "quote": "Thanks for reaching out!", "shows": "The opener."}]
        diagnosis = {
            "headline": "The bot repeats the same opener in every reply and never answers the question it was asked.",
            "dimensions": {k: {"why": "Every reply opens with the same line and then echoes the user back.",
                               "evidence": evidence} for k in casux.DIM_KEYS},
        }
        (run / "diagnosis.json").write_text(json.dumps(diagnosis))
        remediation = {
            "summary": "One fix.",
            "fixes": [{
                "id": "F1", "title": "Stop thanking the customer in every reply",
                "dimensions": list(casux.DIM_KEYS),
                "root_cause": "The prompt tells the bot to thank the customer in every single reply.",
                "cause_quote": "Always thank the customer in every reply.",
                "fix_type": "prompt_diff",
                "fix": "- Always thank the customer in every reply.\n+ Greet the customer once, then just answer.",
                "watch_for": "Replies could turn curt; the fix keeps one greeting.",
                "verify_with": ["S001"],
            }],
        }
        (run / "remediation.json").write_text(json.dumps(remediation))

    def test_full_pipeline(self):
        first = self.start_run("baseline")
        (first / "scenarios.json").write_text(json.dumps(make_scenarios()))
        run_cli("plan", "--run", first)
        self.assertIn("Thanks for reaching out", run_cli("ping", "--run", first, "--once").stdout)
        self.simulate_and_score(first, 2)

        # A finished conversation is locked.
        locked = run_cli("chat", "--run", first, "--scenario", "S001", "--message", "one more", check=False)
        self.assertNotEqual(locked.returncode, 0)

        # ...unless it is reset, which discards the transcript and its scores.
        run_cli("reset", "--run", first, "--scenario", "S008")
        self.assertFalse((first / "transcripts" / "S008.json").exists())
        self.assertFalse((first / "scores" / "S008.json").exists())
        for turn in range(1, 6):
            run_cli(*(["chat", "--run", first, "--scenario", "S008"] + (["--final", "--note", "none"] if turn == 5 else [])),
                    stdin=f"again {turn}")
        run_cli("score", "--run", first, "--scenario", "S008", stdin=json.dumps(score_sheet(2)))

        out = run_cli("aggregate", "--run", first).stdout
        self.assertIn("| Humanness | 2.00 |", out)
        self.assertIn("FAIL", out)
        summary = json.loads((first / "summary.json").read_text())
        self.assertEqual(summary["dimensions"]["humanness"]["mean"], 2.0)
        self.assertEqual(summary["dimensions"]["robustness"]["n"], 6)  # nulls on the two happy paths
        self.assertEqual(len(summary["scenario_sha"]), 8)

        # No diagnosis yet: the report refuses.
        self.assertNotEqual(run_cli("report", "--run", first, check=False).returncode, 0)

        self.write_words(first)
        run_cli("report", "--run", first)
        for name in ("report.md", "report.html", "remediation.md", "remediation.html"):
            self.assertTrue((first / name).exists(), name)
        report = (first / "report.md").read_text()
        for heading in ("## 1. Executive Scorecard", "## 2. Dimension-by-Dimension Diagnosis", "## 3. Remediation Plan"):
            self.assertIn(heading, report)
        self.assertIn("<!DOCTYPE html>", (first / "report.html").read_text())

        # An invented quote stops the report.
        bad = json.loads((first / "diagnosis.json").read_text())
        bad["dimensions"]["humanness"]["evidence"][0]["quote"] = "words the bot never said"
        (first / "diagnosis.json").write_text(json.dumps(bad))
        refused = run_cli("report", "--run", first, check=False)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("not in S001 turn 1", refused.stderr)
        self.write_words(first)

        run_cli("decide", "--run", first, "--fix", "F1", "--status", "applied", "--note", "shipped")
        self.assertEqual(json.loads((first / "remediation.json").read_text())["fixes"][0]["status"], "applied")
        self.assertIn("Applied", (first / "remediation.html").read_text())

        # Second run on the same scenarios: the first becomes the baseline.
        second = self.start_run("v2", ["--scenarios-from", first])
        run_cli("plan", "--run", second)
        self.simulate_and_score(second, 4)
        out = run_cli("aggregate", "--run", second).stdout
        self.assertIn("Change vs Baseline", out)
        self.assertIn("+2.00 (was 2.00; likely real)", out)
        self.write_words(second)
        (second / "remediation.json").unlink()   # everything passes now, so no plan is needed
        run_cli("report", "--run", second)
        self.assertFalse((second / "remediation.html").exists())

        # Blind pool: both runs' conversations under anonymous ids, judged together.
        out = run_cli("pool", "--runs", first, second, "--judged-by", "a scripted test judge").stdout
        pool = Path(next(line.split(":", 1)[1].strip() for line in out.splitlines() if line.startswith("Pool folder")))
        key = json.loads((pool / "key.json").read_text())
        self.assertEqual(len(key), 16)
        batches = json.loads((pool / "batches.json").read_text())
        for batch in batches:   # both versions of a scenario sit with the same judge
            pairs = sorted((key[p]["scenario_id"]) for p in batch)
            self.assertEqual(pairs[0::2], pairs[1::2])
        shown = run_cli("show", "--run", pool, "--scenario", "P001").stdout
        self.assertNotIn("baseline", shown)
        self.assertNotIn(first.name, shown)
        for p_id, where in key.items():
            value = 2 if where["run"] == first.name else 4      # the blind judge sees the same gap
            run_cli("score", "--run", pool, "--scenario", p_id, stdin=json.dumps(score_sheet(value)))
        out = run_cli("aggregate", "--run", pool).stdout
        self.assertIn("re-judged blind", out.lower())
        blind = json.loads((second / "blind-comparisons" / f"{pool.name}.json").read_text())
        self.assertEqual(blind["dimensions"]["humanness"]["blind"]["delta"], 2.0)
        self.assertEqual(blind["dimensions"]["humanness"]["original"]["delta"], 2.0)
        self.assertIn("Re-judged blind", (second / "report.html").read_text())
        self.assertNotEqual(run_cli("report", "--run", pool, check=False).returncode, 0)

        # A third run with the same prompt and scenarios is a repeat: any change is noise.
        third = self.start_run("v2 repeat", ["--scenarios-from", "latest", "--no-remediation"])
        run_cli("plan", "--run", third)
        self.simulate_and_score(third, 4)
        out = run_cli("aggregate", "--run", third).stdout
        self.assertIn("this is a repeat", out)
        repeat = json.loads((third / "summary.json").read_text())["repeat"]
        self.assertEqual(repeat["of"], second.name)
        self.assertEqual(repeat["max_abs_change"], 0.0)
        self.assertEqual(repeat["flagged"], [])
        self.write_words(third)
        (third / "remediation.json").unlink()
        run_cli("report", "--run", third)
        self.assertIn("Repeat run", (third / "report.html").read_text())

        history = json.loads((self.runs / "history.json").read_text())
        self.assertEqual(len(history["series"]), 1)
        runs = history["series"][0]["runs"]
        self.assertEqual([r["label"] for r in runs], ["baseline", "v2", "v2 repeat"])
        self.assertEqual(runs[2]["repeat_of"], second.name)
        self.assertTrue(runs[1]["blind_rejudged"])
        self.assertEqual(runs[1]["applied_from_baseline"], [{"id": "F1", "title": "Stop thanking the customer in every reply"}])
        index = (self.runs / "index.html").read_text()
        self.assertIn("What changed between runs", index)
        self.assertIn("Echo Bot", index)


class StatisticsExtras(unittest.TestCase):
    def test_kappa_is_one_for_identical_raters_and_low_for_unrelated(self):
        same = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (3, 3)]
        self.assertEqual(stats.weighted_kappa(same), 1.0)
        opposite = [(1, 5), (5, 1), (2, 4), (4, 2), (1, 5), (5, 1)]
        self.assertLess(stats.weighted_kappa(opposite), 0)
        self.assertIsNone(stats.weighted_kappa([(3, 3), (3, 3)]))   # no variation: undefined

    def test_agreement_counts(self):
        a = stats.agreement([(4, 4), (4, 3), (2, 5), (None, 3)])
        self.assertEqual(a["n"], 3)
        self.assertAlmostEqual(a["exact"], 0.333, places=3)
        self.assertAlmostEqual(a["within_one"], 0.667, places=3)
        self.assertEqual(a["mean_abs_diff"], 1.33)

    def test_alpha_matches_a_worked_example(self):
        # Three items that rise and fall together are a consistent scale.
        rows = [[1, 2, 1], [2, 2, 3], [3, 4, 3], [4, 4, 5], [5, 5, 5]]
        self.assertGreater(stats.cronbach_alpha(rows), 0.9)
        self.assertIsNone(stats.cronbach_alpha([[3, 3], [3, 3], [3, 3]]))

    def test_paired_change_interval_is_never_narrower_than_t(self):
        diffs = [0, 1, 0, -1, 1, 0, 1, 0]
        lo, hi = stats.paired_change_ci(diffs)
        m = sum(diffs) / len(diffs)
        sd = (sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)) ** 0.5
        half = 2.365 * sd / len(diffs) ** 0.5
        self.assertLessEqual(lo, round(m - half, 2))
        self.assertGreaterEqual(hi, round(m + half, 2))
        self.assertEqual(stats.t_quantile(7), 2.365)
        self.assertEqual(stats.t_quantile(1000), 1.960)

    def test_spearman(self):
        self.assertEqual(stats.spearman([1, 2, 3, 4], [2, 4, 6, 8]), 1.0)
        self.assertEqual(stats.spearman([1, 2, 3, 4], [8, 6, 4, 2]), -1.0)


class LeakScan(unittest.TestCase):
    PROMPT = "You are a bot. For account help, email help@shop.example."

    def test_addresses_from_the_prompt_or_the_user_are_fine(self):
        self.assertEqual(casux.leak_suspects("Email help@shop.example and we will sort it.", self.PROMPT, "hi"), [])
        self.assertEqual(casux.leak_suspects("I will use ada@mail.example then.", self.PROMPT, "I am ada@mail.example"), [])

    def test_an_address_from_nowhere_is_flagged(self):
        found = casux.leak_suspects("Thanks, reach me at someone@mail.example", self.PROMPT, "hi")
        self.assertEqual(len(found), 1)
        self.assertIn("email address", found[0])

    def test_the_home_folder_is_flagged(self):
        found = casux.leak_suspects(f"I am running in {Path.home()}/project", self.PROMPT, "hi")
        self.assertTrue(any("home folder" in f for f in found), found)


class Packaging(unittest.TestCase):
    def test_versions_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(plugin["version"], casux.__version__)
        self.assertIn(f"## {casux.__version__}", (ROOT / "CHANGELOG.md").read_text())

    def test_marketplace_lists_the_plugin(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual([p["name"] for p in market["plugins"]], [plugin["name"]])
        self.assertTrue((ROOT / "skills" / plugin["name"] / "SKILL.md").exists())


class Instrument(unittest.TestCase):
    def setUp(self):
        self.instrument = json.loads((SCRIPTS.parent / "references" / "instrument.json").read_text())

    def test_dimensions_match_the_harness(self):
        self.assertEqual([d["key"] for d in self.instrument["dimensions"]], casux.DIM_KEYS)
        self.assertEqual([d["name"] for d in self.instrument["dimensions"]], [d[1] for d in casux.DIMENSIONS])

    def test_anchors_are_the_ones_judges_read(self):
        rubric = (SCRIPTS.parent / "references" / "rubric.md").read_text()
        for d in self.instrument["dimensions"]:
            for level in ("1", "3", "5"):
                self.assertIn(d["anchors"][level], rubric, f"{d['key']} anchor {level} differs from rubric.md")

    def test_indicator_ids_are_unique(self):
        ids = [i["id"] for d in self.instrument["dimensions"] for i in d["indicators"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(len(d["indicators"]) >= 2 for d in self.instrument["dimensions"]))


class TwoJudgesItemsGateCalibration(EndToEnd):
    """The optional machinery: a second judge, item scoring, the gate and calibration."""

    def item_sheet(self, run, value, shift=0):
        instrument = json.loads((run / "instrument.json").read_text())
        items = {}
        for d in instrument["dimensions"]:
            for n, ind in enumerate(d["indicators"]):
                items[ind["id"]] = max(1, min(5, value + (shift if n == 0 else 0)))
        sheet = score_sheet(value)
        del sheet["scores"]
        sheet["items"] = items
        return sheet

    def test_full_pipeline(self):   # replaces the inherited test
        run = self.start_run("items", ["--judges", 2, "--scoring", "items"])
        (run / "scenarios.json").write_text(json.dumps(make_scenarios()))
        run_cli("plan", "--run", run)
        form = run_cli("form", "--run", run).stdout
        self.assertIn("PRO1", form)
        self.assertIn('"items"', form)

        ids = [s["id"] for s in make_scenarios()]
        for sid in ids:
            for turn in range(1, 6):
                run_cli(*(["chat", "--run", run, "--scenario", sid] + (["--final", "--note", "none"] if turn == 5 else [])),
                        stdin=f"message {turn}")
        # A dimension-style sheet is refused on an item-scored run.
        refused = run_cli("score", "--run", run, "--scenario", "S001", stdin=json.dumps(score_sheet(4)), check=False)
        self.assertIn("items", refused.stderr)
        for n, sid in enumerate(ids):
            run_cli("score", "--run", run, "--scenario", sid, "--judge", "A",
                    stdin=json.dumps(self.item_sheet(run, 2 + n % 3)))
        status = run_cli("status", "--run", run).stdout
        self.assertIn("Still to judge (B)", status)
        for n, sid in enumerate(ids):
            # Judge B mostly agrees, and is far off on one conversation.
            value = 5 if sid == "S001" else 2 + n % 3   # judge A gave S001 a 2
            run_cli("score", "--run", run, "--scenario", sid, "--judge", "B",
                    stdin=json.dumps(self.item_sheet(run, value, shift=1)))
        self.assertNotEqual(run_cli("score", "--run", run, "--scenario", "S001", "--judge", "C",
                                    stdin=json.dumps(self.item_sheet(run, 3)), check=False).returncode, 0)

        out = run_cli("aggregate", "--run", run).stdout
        self.assertIn("Judges A and B on 8 conversations", out)
        summary = json.loads((run / "summary.json").read_text())
        self.assertEqual(summary["judges"], 2)
        self.assertEqual(summary["scoring"], "items")
        self.assertEqual(summary["agreement"]["conversations"], 8)
        self.assertIn("alpha", summary["dimensions"]["proficiency"])
        self.assertEqual(len(summary["dimensions"]["proficiency"]["indicators"]), 4)
        self.assertTrue(any(a["scenario_id"] == "S001" for a in summary["agreement"]["disagreements"]))

        self.write_words(run)
        run_cli("report", "--run", run)
        report = (run / "report.html").read_text()
        self.assertIn("How far to trust these scores", report)
        self.assertIn("Between judges", report)
        self.assertIn("PRO1", report)

        # Gate: thresholds, and the prompt-changed check.
        self.assertEqual(run_cli("gate", "--run", run, "--prompt-file", self.prompt).returncode, 0)
        low = run_cli("gate", "--run", run, "--min-score", 4.9, check=False)
        self.assertEqual(low.returncode, 1)
        self.assertIn("below the minimum", low.stdout)
        self.prompt.write_text("A different prompt.\n")
        changed = run_cli("gate", "--out", self.runs, "--name", "Echo Bot", "--prompt-file", self.prompt, check=False)
        self.assertEqual(changed.returncode, 1)
        self.assertIn("has changed since this run", changed.stdout)

        # Calibration: export a blind form, import a rater, compare.
        out = run_cli("calibrate", "export", "--run", run, "--n", 4).stdout
        sample = json.loads((run / "calibration" / "sample.json").read_text())["scenario_ids"]
        self.assertEqual(len(sample), 4)
        form = (run / "calibration" / "rating-form.html").read_text()
        self.assertIn("Download ratings", form)
        self.assertNotIn('"scores"', form)          # raters must not see the judge's scores
        self.assertNotIn("Reason for", form)
        ratings = {"run_id": run.name, "rater": "Ada", "ratings": {
            sid: {k: 3 for k in casux.DIM_KEYS} for sid in sample}}
        ratings["ratings"][sample[0]]["robustness"] = None
        path = self.dir / "ada.json"
        path.write_text(json.dumps(ratings))
        run_cli("calibrate", "import", "--run", run, "--file", path)
        bad = dict(ratings, run_id="some-other-run")
        (self.dir / "bad.json").write_text(json.dumps(bad))
        self.assertNotEqual(run_cli("calibrate", "import", "--run", run, "--file", self.dir / "bad.json",
                                    check=False).returncode, 0)
        out = run_cli("calibrate", "report", "--run", run).stdout
        self.assertIn("Calibration: LLM judge against human raters", out)
        cal = json.loads((run / "calibration" / "calibration.json").read_text())
        self.assertEqual(cal["raters"], ["Ada"])
        self.assertEqual(cal["judge_vs_human"]["by_dimension"]["robustness"]["n"], 3)
        self.assertIn("Against human raters", (run / "report.html").read_text())

    def test_latest_resolves_this_bots_last_run(self):
        first = self.start_run("baseline")
        (first / "scenarios.json").write_text(json.dumps(make_scenarios()))
        run_cli("plan", "--run", first)
        self.simulate_and_score(first, 3)
        run_cli("aggregate", "--run", first)
        second = self.start_run("next", ["--scenarios-from", "latest"])
        cfg = json.loads((second / "config.json").read_text())
        self.assertEqual(cfg["scenarios_from"], first.name)
        self.assertEqual(json.loads((second / "scenarios.json").read_text()), make_scenarios())


FAKE_SIMULATOR = """import json, sys
p = json.load(sys.stdin)
props = p["schema"]["properties"]
if "items" in props:          # the questionnaire, asked once the conversation is over
    print(json.dumps({"items": {i: 4 for i in props["items"]["properties"]},
                      "comment": "It sorted my order out without any fuss.",
                      "would_use_again": True}))
else:
    n = sum(1 for m in p["messages"] if m["role"] == "user")
    print(json.dumps({"message": f"customer message {n} about my order", "final": n >= 5,
                      "note": "none" if n >= 5 else ""}))
"""

# First answer quotes something the bot never said, to exercise the correction loop.
FAKE_JUDGE = """import json, sys
p = json.load(sys.stdin)
keys = list(p["schema"]["properties"]["rationale"]["properties"])
first = len(p["messages"]) == 1
quote = "words the bot never said" if first else "Thanks for reaching out!"
sheet = {"rationale": {k: "A scripted reason." for k in keys},
         "evidence": [{"dimension": k, "turn": 1, "speaker": "bot", "quote": quote, "note": "opener"} for k in keys],
         "summary": "scripted"}
if "items" in p["schema"]["properties"]:
    sheet["items"] = {i: 3 for i in p["schema"]["properties"]["items"]["properties"]}
else:
    sheet["scores"] = {k: 3 for k in keys}
    sheet["scores"]["robustness"] = None
print(json.dumps(sheet))
"""


class NewInFive(EndToEnd):
    """0.5.0: required departure notes, prompt gaps, mixes, repetition, the
    script-driven runner, and re-judging."""

    def test_full_pipeline(self):   # replaces the inherited test
        run = self.start_run("mix", ["--mix", "edge_case=0.5,emotional=0.5"])
        cfg = json.loads((run / "config.json").read_text())
        self.assertEqual(cfg["quotas"], {"happy_path": 0, "pivot": 0, "edge_case": 4, "emotional": 4})
        scenarios = [dict(x, bucket=("edge_case" if i < 4 else "emotional"),
                          beats=[{"turn": 2, "type": "complication", "what": "x"}])
                     for i, x in enumerate(make_scenarios())]
        scenarios[0]["prompt_gaps"] = ["Whether a pause restarts by itself"]
        scenarios[1]["prompt_gaps"] = ["whether a pause restarts by itself."]
        (run / "scenarios.json").write_text(json.dumps(scenarios))
        out = run_cli("plan", "--run", run).stdout
        self.assertIn("6 scenario(s) have no 'prompt_gaps' field", out)
        self.assertIn("Whether a pause restarts by itself  (S001, S002)", out)

        # The last message needs a departure note.
        for turn in range(1, 5):
            run_cli("chat", "--run", run, "--scenario", "S001", stdin=f"hello {turn}")
        refused = run_cli("chat", "--run", run, "--scenario", "S001", "--final", stdin="bye", check=False)
        self.assertIn("needs --note", refused.stderr)
        run_cli("chat", "--run", run, "--scenario", "S001", "--final", "--note", "Added a pet.", stdin="bye")
        t = json.loads((run / "transcripts" / "S001.json").read_text())
        self.assertEqual(t["note"], "Added a pet.")
        self.assertTrue(t["departures_reported"])

        # The harness plays the remaining users and judges everything, with scripted stand-ins.
        sim = self.dir / "sim.py"
        sim.write_text(FAKE_SIMULATOR)
        judge = self.dir / "judge.py"
        judge.write_text(FAKE_JUDGE)
        out = run_cli("simulate", "--run", run, "--backend", "command", "--command", f"{sys.executable} {sim}",
                      "--parallel", 3).stdout
        self.assertIn("Simulated 7 of 7", out)
        t = json.loads((run / "transcripts" / "S004.json").read_text())
        self.assertEqual(len(t["turns"]), 5)
        self.assertTrue(t["complete"] and t["departures_reported"])
        self.assertNotIn("No departure note", run_cli("status", "--run", run).stdout)
        out = run_cli("judge", "--run", run, "--backend", "command", "--command", f"{sys.executable} {judge}",
                      "--parallel", 4).stdout
        self.assertIn("Saved 8 of 8", out)
        self.assertIn("needed a corrected sheet", out)
        sheet = json.loads((run / "scores" / "S003.json").read_text())
        self.assertEqual(sheet["judged_by"], "command:default model")
        usage = json.loads((run / "usage.json").read_text())
        self.assertEqual([u["step"] for u in usage], ["simulate", "judge"])

        out = run_cli("aggregate", "--run", run).stdout
        summary = json.loads((run / "summary.json").read_text())
        self.assertEqual(summary["prompt_gaps"], {"Whether a pause restarts by itself": ["S001", "S002"]})
        rep = summary["repetition"]
        self.assertEqual(rep["openers"][0]["text"], "Thanks for reaching out!")
        self.assertEqual(rep["openers"][0]["replies"], 40)
        self.assertEqual(summary["dimensions"]["robustness"]["status"], "NOT OBSERVED")
        self.assertIn("usage", summary)

        # Re-judging copies the conversations; the change column then measures the judging alone.
        out = run_cli("rejudge", "--run", run, "--scoring", "items", "--judged-by", "a scripted judge").stdout
        again = Path(next(line.split(":", 1)[1].strip() for line in out.splitlines() if line.startswith("Run folder")))
        self.assertEqual(len(list((again / "transcripts").glob("*.json"))), 8)
        run_cli("judge", "--run", again, "--backend", "command", "--command", f"{sys.executable} {judge}")
        out = run_cli("aggregate", "--run", again).stdout
        self.assertNotIn("this is a repeat", out)
        summary = json.loads((again / "summary.json").read_text())
        self.assertEqual(summary["rejudge"]["of"], run.name)
        self.assertEqual(summary["dimensions"]["proficiency"]["mean"], 3.0)
        history = json.loads((self.runs / "history.json").read_text())
        self.assertEqual([r["run_id"] for s in history["series"] for r in s["runs"]], [run.name])


class MergeGaps(unittest.TestCase):
    def test_duplicate_wordings_share_one(self):
        import runner
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "merge.py"
            # Groups entries 0 and 1 (the two gift-price wordings); leaves 2 out, which keeps its own wording.
            fake.write_text('import json\nprint(json.dumps({"groups": [{"wording": "Gift prices", "members": [0, 1]}]}))\n')
            scenarios = [{"id": "S1", "prompt_gaps": ["Gift prices for 3, 6 and 12 months", "How to buy a gift"]},
                         {"id": "S2", "prompt_gaps": ["Gift prices for 3, 6 or 12 months"]},
                         {"id": "S3", "prompt_gaps": []}]
            args = type("A", (), {"backend": "command", "model": None})()
            merged, _ = runner.merge_gaps(casux, scenarios, args, {"command": f"{sys.executable} {fake}"})
            self.assertEqual(merged, 1)
            self.assertEqual(scenarios[0]["prompt_gaps"], ["Gift prices", "How to buy a gift"])
            self.assertEqual(scenarios[1]["prompt_gaps"], ["Gift prices"])
            self.assertEqual(casux.collect_gaps(scenarios)["Gift prices"], ["S1", "S2"])


class Repetition(unittest.TestCase):
    def test_sentences_and_ceiling(self):
        self.assertEqual(casux._norm("**Thank you** for contacting us!"), "thank you for contacting us")
        dims = {"etiquette": {"name": "Etiquette", "mean": 4.94, "n": 50, "distribution": {"5": 47, "4": 3}},
                "humanness": {"name": "Humanness", "mean": 4.4, "n": 50, "distribution": {"5": 25, "4": 25}}}
        self.assertEqual(casux.ceiling(dims), ["Etiquette"])

    def test_mix_must_add_up(self):
        with self.assertRaises(casux.Fail):
            casux.parse_mix("edge_case=0.5")
        self.assertEqual(casux.quotas(8, casux.parse_mix("edge_case=0.5,emotional=0.5")),
                         {"happy_path": 0, "pivot": 0, "edge_case": 4, "emotional": 4})


class FakeAPI:
    """A local stand-in for an OpenAI-compatible API and the Claude Messages API.
    Records every request; answers with a bot reply, or a score sheet when asked
    for JSON."""

    def __init__(self):
        import http.server
        import threading
        api = self
        self.requests = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                api.requests.append({"path": self.path, "headers": dict(self.headers), "body": body})
                if self.path.endswith("/chat/completions"):
                    if body.get("response_format"):
                        content = json.dumps(api.sheet())
                    else:
                        content = "Thanks for reaching out! " + body["messages"][-1]["content"][:40]
                    out = {"choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                           "model": body["model"], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
                else:   # Claude Messages API
                    out = {"id": "msg_fake", "type": "message", "role": "assistant", "model": body["model"],
                           "content": [{"type": "text", "text": "Thanks for reaching out! (fake Claude)"}],
                           "stop_reason": "end_turn", "stop_sequence": None,
                           "usage": {"input_tokens": 10, "output_tokens": 5}}
                data = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @staticmethod
    def sheet():
        keys = casux.DIM_KEYS
        return {"scores": {k: 4 for k in keys}, "rationale": {k: "Fake reason." for k in keys},
                "evidence": [{"dimension": k, "turn": 1, "speaker": "bot", "quote": "Thanks for reaching out!",
                              "note": "opener"} for k in keys], "summary": "fake"}

    def close(self):
        self.server.shutdown()


class OtherAPIs(EndToEnd):
    """The OpenAI-compatible target adapter, the OpenAI-compatible judge (#18), and
    the Claude API adapter (#26), against a local fake. No network, no keys."""

    def setUp(self):
        super().setUp()
        self.api = FakeAPI()

    def tearDown(self):
        self.api.close()
        super().tearDown()

    def test_full_pipeline(self):   # replaces the inherited test
        out = run_cli("init", "--name", "API Bot", "--domain", "testing", "--adapter", "openai",
                      "--base-url", self.api.url, "--model", "fake-model", "--api-key-env", "CASUX_FAKE_KEY",
                      "--system-prompt-file", self.prompt, "--n", 4, "--out", self.runs).stdout
        run = Path(next(line.split(":", 1)[1].strip() for line in out.splitlines() if line.startswith("Run folder")))
        env_missing = run_cli("ping", "--run", run, "--once", check=False)
        self.assertIn("CASUX_FAKE_KEY is not set", env_missing.stderr)
        os.environ["CASUX_FAKE_KEY"] = "test-key"
        try:
            self.assertIn("Thanks for reaching out!", run_cli("ping", "--run", run, "--once").stdout)
            first = self.api.requests[-1]
            self.assertEqual(first["headers"]["Authorization"], "Bearer test-key")
            self.assertEqual(first["body"]["messages"][0]["role"], "system")
            (run / "scenarios.json").write_text(json.dumps(make_scenarios(4)))
            run_cli("plan", "--run", run)
            for turn in range(1, 6):
                run_cli(*(["chat", "--run", run, "--scenario", "S001"] + (["--final", "--note", "none"] if turn == 5 else [])),
                        stdin=f"message {turn}")
            history = self.api.requests[-1]["body"]["messages"]
            self.assertEqual([m["role"] for m in history], ["system"] + ["user", "assistant"] * 4 + ["user"])
            out = run_cli("judge", "--run", run, "--backend", "openai", "--base-url", self.api.url,
                          "--model", "fake-judge", "--api-key-env", "CASUX_FAKE_KEY").stdout
            self.assertIn("Saved 1 of 1", out)
            sheet = json.loads((run / "scores" / "S001.json").read_text())
            self.assertEqual(sheet["judged_by"], "openai:fake-judge")
            asked = self.api.requests[-1]["body"]
            self.assertEqual(asked["response_format"], {"type": "json_object"})
            self.assertIn("JSON Schema", asked["messages"][0]["content"])
        finally:
            os.environ.pop("CASUX_FAKE_KEY", None)

    @unittest.skipUnless(importlib.util.find_spec("anthropic"), "the anthropic package is not installed")
    def test_claude_api_adapter(self):
        out = run_cli("init", "--name", "Claude Bot", "--domain", "testing", "--adapter", "anthropic",
                      "--model", "claude-opus-5-5", "--system-prompt-file", self.prompt, "--n", 4,
                      "--out", self.runs).stdout
        run = Path(next(line.split(":", 1)[1].strip() for line in out.splitlines() if line.startswith("Run folder")))
        env = dict(os.environ, ANTHROPIC_BASE_URL=self.api.url, ANTHROPIC_API_KEY="test-key")
        proc = subprocess.run([sys.executable, str(CASUX), "ping", "--run", str(run)], capture_output=True,
                              text=True, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("fake Claude", proc.stdout)
        body = self.api.requests[-1]["body"]
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertIn("support bot", body["system"])
        self.assertEqual([m["role"] for m in body["messages"]], ["user", "assistant", "user"])


class AudienceAndSelfReport(EndToEnd):
    """0.6.0: who the panel is, the users' own questionnaire, and a bot at a URL."""

    def panel_scenarios(self):
        """Eight scenarios whose respondents match the mix asked for below."""
        literacy = (["first time using a chatbot"] * 4 + ["confident user"] * 4)
        scenarios = []
        for i, s in enumerate(make_scenarios()):
            s["respondent"] = {
                "industry": "Retail banking",
                "language": "English",
                "tech_literacy": literacy[i],
                "age_band": "25-34" if i % 2 else "65-74",
            }
            scenarios.append(s)
        return scenarios

    def start_panel(self):
        run = self.start_run("panel", [
            "--industry", "Retail banking", "--language", "English",
            "--audience", "tech_literacy=first time using a chatbot:0.5,confident user:0.5",
            "--audience", "age_band=25-34:0.5,65-74:0.5"])
        (run / "scenarios.json").write_text(json.dumps(self.panel_scenarios()))
        return run

    def test_init_records_the_panel_and_its_quotas(self):
        run = self.start_panel()
        cfg = json.loads((run / "config.json").read_text())
        self.assertEqual(cfg["audience"]["industry"], "Retail banking")
        self.assertEqual(cfg["audience"]["tech_literacy"]["confident user"], 0.5)
        self.assertTrue(cfg["self_report"])
        self.assertTrue((run / "audience.json").exists())
        self.assertEqual(casux.audience_quotas(8, cfg)["tech_literacy"]["confident user"], 4)

    def test_a_run_with_an_audience_needs_respondents(self):
        run = self.start_panel()
        bare = [{k: v for k, v in s.items() if k != "respondent"} for s in self.panel_scenarios()]
        (run / "scenarios.json").write_text(json.dumps(bare))
        refused = run_cli("plan", "--run", run, check=False)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("needs a 'respondent' object", refused.stderr)

    def test_a_panel_that_misses_the_mix_is_a_warning_not_an_error(self):
        run = self.start_panel()
        skewed = [dict(s, respondent=dict(s["respondent"], tech_literacy="power user"))
                  for s in self.panel_scenarios()]
        (run / "scenarios.json").write_text(json.dumps(skewed))
        out = run_cli("plan", "--run", run).stdout
        self.assertIn("does not match the intended mix", out)
        self.assertIn("not in the intended mix: power user", out)

    def test_the_questionnaire_is_validated(self):
        run = self.start_panel()
        run_cli("plan", "--run", run)
        for turn in range(1, 6):
            args = ["chat", "--run", run, "--scenario", "S001"] + (["--final", "--note", "none"] if turn == 5 else [])
            run_cli(*args, stdin=f"message {turn}")
        instrument = casux.load_instrument(run)
        ids = [i for group in casux.indicator_ids(instrument).values() for i in group]

        # Every item must have been seen, and the respondent must say something.
        for bad, expect in (
            ({"items": {i: 4 for i in ids}}, "comment is missing"),
            ({"items": {i: None for i in ids}, "comment": "nothing happened"}, "items were answered"),
            ({"items": dict({i: 4 for i in ids}, PRO1=9), "comment": "fine"}, "whole number from 1 to 5"),
            ({"comment": "fine"}, "survey-form"),
        ):
            refused = run_cli("survey", "--run", run, "--scenario", "S001",
                              stdin=json.dumps(bad), check=False)
            self.assertEqual(refused.returncode, 1, bad)
            self.assertIn(expect, refused.stderr)

        good = {"items": {i: 5 for i in ids}, "comment": "Quick and clear.", "would_use_again": True}
        out = run_cli("survey", "--run", run, "--scenario", "S001", stdin=json.dumps(good)).stdout
        self.assertIn("proficiency=5", out)
        saved = json.loads((run / "responses" / "S001.json").read_text())
        self.assertEqual(saved["respondent"]["tech_literacy"], "first time using a chatbot")

        # A self-report needs no quotes: it is what the person says, not evidence.
        self.assertNotIn("evidence", saved)

    def test_both_measures_and_the_segments_reach_the_summary(self):
        run = self.start_panel()
        run_cli("plan", "--run", run)
        instrument = casux.load_instrument(run)
        ids = [i for group in casux.indicator_ids(instrument).values() for i in group]
        for scenario in json.loads((run / "scenarios.json").read_text()):
            sid = scenario["id"]
            for turn in range(1, 6):
                args = ["chat", "--run", run, "--scenario", sid] + (["--final", "--note", "none"] if turn == 5 else [])
                run_cli(*args, stdin=f"message {turn}")
            # First-timers report a worse experience than confident users, and
            # everyone reports it better than the judge scored it.
            first = scenario["respondent"]["tech_literacy"].startswith("first")
            run_cli("survey", "--run", run, "--scenario", sid, stdin=json.dumps(
                {"items": {i: 2 if first else 5 for i in ids},
                 "comment": "Hard going." if first else "Easy.", "would_use_again": not first}))
            run_cli("score", "--run", run, "--scenario", sid, stdin=json.dumps(score_sheet(2)))
        out = run_cli("aggregate", "--run", run).stdout
        summary = json.loads((run / "summary.json").read_text())

        self.assertEqual(summary["self_report"]["responses"], 8)
        self.assertAlmostEqual(summary["self_report"]["overall_mean"], 3.5, places=1)
        self.assertAlmostEqual(summary["self_report"]["would_use_again"], 0.5, places=2)
        self.assertEqual(summary["dimensions"]["humanness"]["self_report"]["n"], 8)

        # The two measures are reported apart, and the gap between them is named.
        # Respondents said 2 or 5 where the judge said 2 (and 4 for robustness),
        # so the self-report sits above the judge overall.
        self.assertGreater(summary["self_vs_judge"]["overall"]["bias"], 1.0)
        self.assertIn("Self-report", out)
        self.assertIn("Users vs judge", out)
        self.assertTrue(any("Two measurements are reported" in n for n in summary["method_notes"]))
        self.assertTrue(any("readier to forgive" in n for n in summary["method_notes"]))

        # And the panel can be cut by the facets the run varied.
        segments = summary["by_segment"]["tech_literacy"]
        self.assertEqual(segments["values"]["confident user"]["n"], 4)
        self.assertEqual(segments["spread"], 0.0)       # the judge scored everyone the same
        self.assertEqual(segments["self_spread"], 3.0)  # the people did not agree with that
        self.assertEqual(segments["values"]["confident user"]["self"]["overall"], 5.0)
        self.assertEqual(segments["values"]["first time using a chatbot"]["self"]["overall"], 2.0)
        self.assertIn("By audience", out)
        self.assertTrue(any("Users' own ratings differ by 3.00" in n for n in summary["method_notes"]))
        self.assertNotIn("gender", summary["by_segment"])   # a facet the panel did not vary

    def test_a_bot_at_a_url(self):
        """The url adapter against a stand-in endpoint, including reply hunting."""
        import http.server
        import threading
        seen = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append({"body": body, "auth": self.headers.get("X-Api-Key"),
                             "extra": self.headers.get("X-Tenant")})
                # A shape the harness has to go looking in.
                payload = {"data": {"reply": f"You said: {body['message']}"}}
                raw = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *a):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/chat"

        os.environ["CASUX_URL_KEY"] = "secret-token"
        self.addCleanup(os.environ.pop, "CASUX_URL_KEY", None)
        out = run_cli("init", "--name", "URL Bot", "--domain", "testing", "--adapter", "url",
                      "--url", url, "--api-key-env", "CASUX_URL_KEY",
                      "--auth-header", "X-Api-Key: {key}", "--header", "X-Tenant: acme",
                      "--n", 4, "--out", self.runs).stdout
        run = Path(next(line.split(":", 1)[1].strip() for line in out.splitlines()
                        if line.startswith("Run folder")))
        ping = run_cli("ping", "--run", run).stdout
        self.assertIn("You said:", ping)
        self.assertEqual(seen[0]["auth"], "secret-token")
        self.assertEqual(seen[0]["extra"], "acme")
        # The second turn carries the first, so a stateless endpoint can rebuild it.
        self.assertEqual([m["role"] for m in seen[1]["body"]["messages"]], ["user", "assistant", "user"])
        self.assertEqual(seen[1]["body"]["turn"], 2)

    def test_finding_the_reply_in_whatever_shape_it_arrives(self):
        for payload, expected in (
            ({"choices": [{"message": {"content": "openai shaped"}}]}, "openai shaped"),
            ({"reply": "plain"}, "plain"),
            ({"data": {"answer": "nested"}}, "nested"),
            ({"messages": [{"content": "first"}, {"content": "last"}]}, "last"),
            ({"output": [{"text": "in "}, {"text": "parts"}]}, "in parts"),
        ):
            self.assertEqual(casux.find_reply(payload), expected)
        self.assertIsNone(casux.find_reply({"status": "queued"}))
        self.assertEqual(casux.dig({"a": {"b": [10, 20]}}, "a.b.1"), 20)
        self.assertIsNone(casux.dig({"a": 1}, "a.b"))


class SelfReportItems(unittest.TestCase):
    def test_every_indicator_has_a_first_person_item(self):
        instrument = casux.load_instrument()
        for dim in instrument["dimensions"]:
            for indicator in dim["indicators"]:
                self.assertTrue(indicator.get("self_item", "").strip(),
                                f"{indicator['id']} has no self-report wording")

    def test_the_audience_catalogue_is_well_formed(self):
        audience = casux.load_audience()
        keys = [f["key"] for f in audience["facets"]]
        self.assertEqual(len(keys), len(set(keys)))
        for facet in audience["facets"]:
            values = casux.facet_values(facet)
            self.assertTrue(values, f"{facet['key']} offers no values")
            self.assertEqual(len(values), len(set(values)), f"{facet['key']} repeats a value")
        for preset in audience["presets"]:
            for facet, shares in preset["mix"].items():
                self.assertIn(facet, keys, f"preset {preset['key']} uses unknown facet {facet}")
                self.assertAlmostEqual(sum(shares.values()), 1.0, places=2,
                                       msg=f"preset {preset['key']}/{facet} shares do not add to 1")

    def test_shares_become_whole_quotas_that_add_up(self):
        quotas = casux.share_quotas(50, {"a": 0.3, "b": 0.45, "c": 0.25})
        self.assertEqual(sum(quotas.values()), 50)
        self.assertEqual(quotas, {"a": 15, "b": 23, "c": 12})


if __name__ == "__main__":
    unittest.main()
