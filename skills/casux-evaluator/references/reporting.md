# Writing the report and the remediation plan

You write two small JSON files in the run folder. The harness checks them and renders everything people read:

| You write | `casux.py report` produces |
|---|---|
| `diagnosis.json` | `report.md` and `report.html`: scorecard, score by scenario type, the nine diagnoses |
| `remediation.json` (when remediation mode is on) | `remediation.md` and `remediation.html`: the fixes, each with a status the user controls |
| `proposed_system_prompt.md` (optional) | linked from the plan |

It also refreshes `index.html` and `history.json` in the folder above, which show every run and how scores have moved.

You write words; the harness supplies every number, table and chart from `summary.json`. That split is deliberate: a report whose numbers were typed by hand cannot be trusted, and a report laid out by hand looks different every time.

## Contents

- [The report's structure](#the-reports-structure)
- [diagnosis.json](#diagnosisjson)
- [Writing a diagnosis](#writing-a-diagnosis)
- [remediation.json](#remediationjson)
- [Writing a fix](#writing-a-fix)
- [The plan belongs to the user](#the-plan-belongs-to-the-user)
- [What to say in your reply](#what-to-say-in-your-reply)

## The report's structure

Fixed, so reports can be compared across runs:

1. **Executive Scorecard.** Dimension, Mean Score (1–5), Lowest Bucket, Status. `PASS` at 4.0 and above, `NEEDS WORK` from 3.0 to 3.99, `FAIL` below 3.0. With a baseline run, a Change vs Baseline column is added.
2. **Dimension-by-Dimension Diagnosis.** For each of the nine: why it got this score, and transcript evidence.
3. **Remediation Plan.** For every dimension below 4.0: root cause and an actionable fix. Left out when remediation mode is off.

A header (target, sample, overall score, your headline) comes before, and a "Method and limits" note after. The harness writes the standard limits itself; you add only what is specific to this run.

## diagnosis.json

```json
{
  "headline": "Two or three sentences: what this bot is good at, the one or two things most worth fixing, and where the damage concentrates.",
  "dimensions": {
    "proficiency": {
      "why": "Two to three sentences on the behavioral pattern across transcripts.",
      "evidence": [
        {"scenario_id": "S014", "turn": 4, "speaker": "bot",
         "quote": "A short verbatim quote from that turn.",
         "shows": "A clause on what the quote shows."}
      ]
    },
    "practicality": {"why": "...", "evidence": [...]},
    "robustness": {"why": "...", "evidence": [...]},
    "ease_of_use": {"why": "...", "evidence": [...]},
    "humanness": {"why": "...", "evidence": [...]},
    "sentiment": {"why": "...", "evidence": [...]},
    "etiquette": {"why": "...", "evidence": [...]},
    "personality": {"why": "...", "evidence": [...]},
    "anthropomorphism": {"why": "...", "evidence": [...]}
  },
  "method_notes": ["Optional. One sentence each, for limits specific to this run."]
}
```

Rules the harness enforces:

- All nine dimension keys are present, each with a `why`.
- Each observed dimension has 1 or 2 evidence items (3 at most).
- Every `quote` is found word for word in that scenario's transcript at that turn, for that speaker. Use `...` to skip text. `speaker` defaults to `"bot"`.

Do not put scores in the text unless you are making a point about them; the report prints the mean, the distribution and the per-bucket numbers beside each diagnosis.

Use `method_notes` for things only you know: that separate agents simulated and judged (or that one agent did both), that some conversations were dropped and why, that a finding is robust or fragile at this sample size.

## Writing a diagnosis

A diagnosis explains the score. Restating it ("Humanness was below average because responses felt robotic") gives the reader nothing to act on. Name what the bot does, how often, and under which conditions.

Weak: "The bot struggled with sentiment and was sometimes tone-deaf."

Strong: "The bot opens every reply with the same thank-you line, including the fourth reply to a customer who has just said they are fed up. It acknowledges frustration in words but never changes what it does: replies to rushed users are as long as replies to relaxed ones."

How to get there:

1. Open `summary.json`. For each dimension read `mean`, `ci`, `distribution`, `by_bucket` and `leads`. The leads are the lowest-scoring conversations with the judge's rationale and verbatim quotes, plus one of the best for contrast.
2. Look for what the low conversations share. Usually it is one or two habits, and they often explain several dimensions at once.
3. `casux.py show` two or three of them to see the habit in context and choose quotes.
4. Use `by_bucket`: a dimension that is fine on the happy path and collapses in one bucket has a narrower cause than one that is mediocre everywhere. `bucket_spread` is the gap between the best and worst bucket.
5. Check `ci`, the 95% interval of the mean. When the interval is wide or straddles a threshold, say the result is uncertain instead of explaining it confidently.
6. `bot_reply_words` is an objective check on any claim about verbosity.
7. If the run had two judges, read `agreement` in `summary.json`. Where it lists a dimension the judges split on, or a conversation where they differed by two points or more, say less with more caution: a score the judges could not agree on is weak ground for a confident diagnosis. Each lead also carries `by_judge`, the two judges' separate scores.
8. If the run scored by indicator, each dimension has `indicators` with a mean per indicator. They show which part of a dimension is weak (for Humanness: repeated openers, or stiff wording, or bullet dumps), which is usually the sentence the diagnosis needs.
9. Read `repetition`: the bot's most repeated openings, closings and sentences across the whole run. A judge sees one conversation at a time and cannot notice a phrase that appears once in every conversation; this can. A count such as "232 of 263 replies open the same way" is the strongest evidence a Humanness or Personality diagnosis can have. The report shows the table, so cite it rather than recounting.
10. Read `prompt_gaps`: facts the scenarios needed that the bot's prompt does not give. When Practicality or Proficiency is held down by the bot honestly saying "I don't know", the gaps are the cause, and the fix is content, not wording.
11. Read `ceiling`: dimensions where nearly every conversation scored 5. Say in the diagnosis that the dimension no longer separates good conversations from bad ones, and suggest harder scenarios for the next run.

Evidence:

- Quote the bot. Add a user line only when it is the evidence, such as a user having to repeat a question.
- Keep quotes to a sentence or two.
- For a dimension that passed, show it working: quote a good moment. What a fix must not break is part of the finding.
- Every dimension gets a diagnosis, including the strong ones.

With a baseline, each dimension in `summary.json` also has `baseline.delta` and `baseline.verdict`. "likely real" means the interval of the paired change excludes zero; "within noise" means this sample cannot tell the change from a rerun. Report a drop as plainly as a gain, and do not explain a change the numbers call noise.

## remediation.json

```json
{
  "summary": "One or two sentences on the plan as a whole.",
  "proposed_prompt_file": "proposed_system_prompt.md",
  "fixes": [
    {
      "id": "F1",
      "title": "Replace the paragraph that scripts every reply",
      "dimensions": ["humanness", "ease_of_use", "etiquette"],
      "root_cause": "What in the prompt or the behavior produces the failure.",
      "cause_quote": "The exact line from the system prompt that causes it, when there is one.",
      "fix_type": "prompt_diff",
      "fix": "- the line to remove\n+ the text to put in its place",
      "watch_for": "Which other dimension this could hurt, and what in the fix guards against it.",
      "verify_with": ["S001", "S006"]
    }
  ]
}
```

| Field | Required | Notes |
|---|---|---|
| `id` | yes | `F1`, `F2`, ... in order of value |
| `title` | yes | What the fix does, as a short imperative |
| `dimensions` | yes | Dimension keys this fix is meant to lift |
| `root_cause` | yes | The cause, not the symptom |
| `cause_quote` | no | Checked word for word against the target's system prompt |
| `fix_type` | yes | `prompt_diff`, `prompt_addition`, `few_shot` or `guardrail` |
| `fix` | yes | The ready-to-paste text. Newlines as `\n` |
| `watch_for` | yes | The side effect to look out for |
| `verify_with` | no | Scenario ids that failed worst, for a targeted rerun |

Rules the harness enforces: every dimension below 4.0 appears in at least one fix's `dimensions`; ids are unique; `cause_quote` exists in the prompt; `verify_with` ids exist; `proposed_prompt_file` is a file in the run folder.

Do not set `status`. Every fix starts as proposed, and only the user moves it.

When you have the target's system prompt, also write `proposed_system_prompt.md` in the run folder: the full prompt with every fix applied. It gives the user something to diff and is what a verification run tests. Never edit the user's own prompt file.

## Writing a fix

The fix is what the user may paste into production, so it has to be correct and specific to this bot.

**Find the cause before writing the cure.** When you have the system prompt, look there first: most failures trace to a line that asked for them. "Always thank the customer at the start of every reply" produces the templated opener. "Provide complete and thorough information" produces the policy dump. Put that line in `cause_quote`. Without the prompt, say the cause is inferred from behavior and describe the behavior.

**Remove the cause; do not stack a counter-rule on top of it.** If a line causes the problem, the fix is a `prompt_diff` that deletes or rewrites that line. A prompt that says "always open with thanks" and, further down, "vary your openings" is arguing with itself.

**One root cause, one fix.** A single cause often sits behind several low dimensions. Write it once and list them all in `dimensions`. Five fixes that each say "be more concise" in different words are one fix.

**Write fixes the way good prompts are written.** Describe the behavior you want and why it matters to the user, in plain sentences. A model follows a reason better than a shouted rule, and a reason generalizes to cases the rule did not list.

Weak:
```
NEVER write long responses. ALWAYS be concise. DO NOT list policies.
```

Strong:
```
Answer the question the customer asked, then stop. Most questions here have a one- or
two-sentence answer. Mention a policy only when it changes what this customer should do
next. People write to support in the middle of doing something else, and a reply they have
to scan for the answer feels like being handed a manual.
```

**Pick the type that fits the cause.**

| `fix_type` | Use when | The `fix` text is |
|---|---|---|
| `prompt_diff` | The cause is a line in the prompt | `-` lines removed, `+` lines added |
| `prompt_addition` | The prompt is silent on the behavior | The paragraph to add |
| `few_shot` | The behavior is easier to show than describe, such as tone under pressure | A real user message from a failing transcript, then the reply the bot should have given |
| `guardrail` | A hard boundary, such as never inventing a policy | The rule and its reason |

**Check every fix against the other eight dimensions.** This is what "without hurting the others" means in practice, and the usual collisions are predictable:

| A fix for | Tends to hurt | Guard against it by |
|---|---|---|
| Ease of Use (be brief) | Sentiment, Etiquette (curt with upset users) | Saying when a longer, warmer reply is right |
| Sentiment (acknowledge feelings) | Ease of Use, Etiquette (apology loops) | Asking for one acknowledgment, then action |
| Humanness (be natural, casual) | Personality, Etiquette (off-brand, flippant) | Describing the voice, not only "be casual" |
| Proficiency (be thorough, add caveats) | Ease of Use, Practicality (walls of text) | Putting the answer first, caveats only if they change the action |
| Robustness (ask clarifying questions) | Ease of Use (interrogation) | One question, and only when a wrong guess would cost the user |
| Personality (stronger voice) | Sentiment (jokes at an angry user) | Saying the voice yields to the user's mood |

Put the collision that applies, and how the fix avoids it, in `watch_for`.

**Order by value.** `F1` is the fix that addresses the most damage.

## The plan belongs to the user

The remediation plan is a set of proposals. Applying any of it is the user's decision, and the skill never changes their bot or their prompt file.

When the user tells you what they decided, record it:

```bash
casux.py decide --run <folder> --fix F1 --status applied --note "Shipped in v2 prompt"
casux.py decide --run <folder> --fix F2 --status declined --note "Brand team wants the greeting kept"
```

Statuses: `proposed` (the default), `applied`, `declined`, `deferred`. The plan and report are re-rendered, and the trends page shows which fixes were applied between one run and the next, so a later score change can be read against what was actually done.

## What to say in your reply

Give the scorecard table, the two or three headline findings, the top fix in a sentence, and the paths to `report.html`, `remediation.html` and the trends page `index.html`. The files hold the rest; do not paste them into the conversation. Say plainly that the fixes are proposals and nothing was changed.
