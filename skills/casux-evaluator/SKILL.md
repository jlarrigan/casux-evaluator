---
name: casux-evaluator
description: Run a synthetic user study of a chatbot with the CASUX framework (Conversational Agent Scale for User Experience). Builds a panel of simulated users with real audience attributes (industry, age, region, language, tech literacy, accessibility needs), has them hold 50–100 multi-turn conversations with a target bot (a system prompt, an API endpoint, or a chatbot at a URL), then collects two measurements of each conversation: the questionnaire the simulated user fills in about their own experience, and an independent judge's 1–5 score on 9 UX dimensions. Writes a designed report with transcript evidence, results cut by audience segment, a remediation plan of ready-to-paste prompt fixes, and a trends page across runs, stored in the repo. Use this whenever the user wants to evaluate, benchmark, score, stress-test or user-test a chatbot, assistant, support bot, agent or system prompt with simulated or synthetic users, asks how good a bot's conversations feel (tone, humanness, handling pivots or frustrated users), asks whether a bot works for a particular audience, demographic, industry or group of users, wants synthetic survey or questionnaire data about a bot, wants to compare prompt versions or check whether a prompt change helped, asks about earlier CASUX runs or score trends, or mentions CASUX, synthetic user testing, persona simulation or a conversational UX scorecard. Not for single-turn accuracy evals, code benchmarks or grading one transcript by hand.
---

# CASUX Conversational UX Evaluation

Run a synthetic user study of a chatbot: build a panel of realistic users, have them hold multi-turn conversations with the bot, ask each one what the experience was like, have an independent judge read the transcripts, and report what is weak, for whom, why, and how to fix it.

CASUX is a nine-dimension user-experience scale for conversational agents (Faruk et al.), built as a questionnaire that real users fill in. This skill is a proxy for it: simulated users stand in for people. That makes it fast and repeatable, and good at finding failure patterns and comparing versions of the same bot. It is not a validated human-subject score, so say so in the report and never present the numbers as what real users would rate.

## Two measurements, kept apart

Every conversation produces two numbers for each dimension, and conflating them is the easiest way to make this tool lie.

| | Who answers | What it measures |
|---|---|---|
| **Self-report** | The simulated user, right after its own conversation, in character | How the experience felt. This is the CASUX measure: the scale is a questionnaire the person who used the agent fills in |
| **Observer score** | A fresh judge who took no part, reading the transcript against written anchors | What the transcript shows, with a quote behind every low score |

They disagree, and that is the point rather than a defect. A self-report carries the forgiveness, impatience and selective memory real respondents bring, because those are properties of self-report, not contamination of it. An observer catches what a transcript still shows after the user has stopped minding. Report both. Never average them, never describe one as correcting the other, and when they part company on a dimension, say so and look at the conversations behind it.

The self-report is also where an audience difference appears. A judge reads the same replies for every segment, so a bot that is fine for confident users and baffling for first-timers looks uniform to an observer and splits in two the moment you ask the people.

## How the work is divided, and why

| Role | Who | Does |
|---|---|---|
| Orchestrator | You | Confirms inputs, writes scenarios, launches the others, writes the diagnosis and fixes |
| Simulator | Subagents, one per batch | Play the users, one message at a time |
| Judge | Fresh subagents, one per batch | Score finished transcripts against the rubric |
| Harness | `scripts/casux.py` | Talks to the bot, records transcripts, checks judge output, does the arithmetic, renders the reports |

Three rules follow from this split, and they are what makes the result worth trusting:

- **Only the harness writes transcripts.** The simulator sends a message through `casux.py chat` and reads the bot's real reply. Nobody types a bot reply from imagination. A transcript with one invented reply is worse than no transcript.
- **A judge never grades a conversation it took part in.** Whoever played the user knows what they meant and forgives the bot for misses the transcript does not excuse. Judges are separate agents that see only the scenario brief and the recorded transcript.
- **The harness does the numbers.** Means, intervals, bucket breakdowns and PASS/FAIL come from `casux.py aggregate`, and the report's tables and charts are rendered from them. Never retype or recompute a score.

Throughout, `casux.py` means `python3 "${CLAUDE_SKILL_DIR}/scripts/casux.py"`, and `<skill folder>` means `${CLAUDE_SKILL_DIR}`. If that variable appears here unexpanded, use this skill's base directory instead. Always use absolute paths, and give subagents absolute paths too.

## Step 0: Confirm the inputs

You need five things. Take whatever the user already gave, ask once for what is missing, and use the defaults for the rest.

1. **Target chatbot.** A system prompt (plus the model it runs on), an API endpoint, a chatbot at a URL, or some other way to reach the bot. No default: without this there is nothing to test.
2. **Domain / use case.** What the bot is for. If you have the system prompt, infer it and say what you inferred.
3. **The audience.** Who the bot is meant to serve. Default: not specified, and every respondent is simply "a user of this product". Ask for it whenever the user cares who the bot works for, and especially when they mention a market, a demographic, a region or an accessibility obligation. See Step 0b.
4. **Sample size.** Default **50**. Full benchmark **100**. Anything from 4 up works; under 30 is a smoke test.
5. **Remediation mode.** Default **on**: write a remediation plan with a fix for every dimension scoring below 4.0. The plan is a proposal; the user decides what to apply.

Self-report is **on** by default: each simulated user fills in the questionnaire about its own conversation. Turn it off with `--no-self-report` only if the user asks for observer scores alone.

## Step 0b: Describe the audience

`references/audience.json` holds the facets, their values and four ready-made panels. Read it when the user has said anything about who uses the bot.

A facet is either **fixed** (every respondent shares it, like the industry) or **mixed** (shares that become quotas, like age). On `init`:

```bash
--industry "Retail banking" --language "English" \
--audience "tech_literacy=first time using a chatbot:0.5,confident user:0.5" \
--audience "age_band=25-34:0.3,35-44:0.3,65-74:0.4" \
--audience-preset underserved
```

Choose facets that could plausibly change the experience of *this* bot, and leave the rest alone. Three or four mixed facets on a 50-conversation run already gives small cells; a facet with six values and 50 conversations puts eight people in each, which is a direction, not a measurement. Say that when you report it.

Pick the facets that make the bot's own job harder. For a bot whose replies are long and heavily formatted, `device` and `accessibility` will show you something. For one serving a region where most customers write in a second language, `language` and `fluency` will. Varying `gender` across a panel that has no reason to behave differently by gender just spends conversations.

Never infer how someone writes from their demographic attributes alone. A respondent's `writing_style` comes from their tech literacy, device, fluency and what they are trying to do, not from their gender or their income band. Scenarios that make a demographic into a caricature produce a test of your stereotypes rather than of the bot.

Two options are off by default. Mention them when the user cares about rigor (a result they will publish, present or gate a release on), and otherwise leave them alone:

- **Two judges** (`--judges 2`). Every conversation is scored twice, independently, and the report shows how far the judges agree. It doubles the judging cost.
- **Item scoring** (`--scoring items`). Judges rate three or four indicators per dimension instead of one score, and the report adds internal-consistency statistics. The indicators are a draft; see `references/instrument.json`.

Before starting, tell the user in a line or two what is about to happen: N conversations of 5–8 turns is roughly N×6 calls to their bot, plus one simulator and one judge subagent per 10 conversations. For 50 that is around 300 bot calls and 10 subagents. If the bot is a paid API or a live product, that matters to them. If they have never run this against this bot, suggest a smoke run of 8 first; it proves the wiring in a few minutes.

If the target can act in the real world (issue refunds, send emails, change accounts), ask for a staging or sandbox version. Simulated users will ask for exactly those things.

## Step 1: Connect the target

Pick the adapter that matches what the user has. Details, the custom-command contract and examples are in `references/targets.md`; read it unless the case is the plain first row.

| The user has | Adapter | Needs |
|---|---|---|
| A system prompt for a Claude model | `claude-cli` | Nothing extra. Uses the local Claude Code sign-in |
| A system prompt for a Claude model, and wants the raw API | `anthropic` | `pip install anthropic` and API credentials |
| An OpenAI-compatible endpoint (OpenAI, OpenRouter, Ollama, vLLM, most gateways) | `openai` | `--base-url`, `--model`, and the name of the env var holding the key |
| A chatbot or agent already running at a URL | `url` | `--url`, and `--reply-path` / `--auth-header` / `--header` if it is unusual |
| Any other HTTP API or SDK | `command` | A small script you write that takes one JSON turn and prints the reply |
| A bot only you can reach (an MCP tool, a web page you drive) | `manual` | You fetch each reply yourself and hand it to the harness verbatim |

The `url` adapter sends one JSON object per turn holding the new `message`, the `session_id`, and the conversation so far as both `messages` and `history`, so a stateful endpoint can thread on the session and a stateless one can rebuild the context. It finds the reply wherever the endpoint puts it (`choices[0].message.content`, `reply`, `response`, `answer`, `data.reply` and the rest); if it cannot, `ping` says so and you set `--reply-path`. Always `ping` a URL target before writing scenarios.

```bash
casux.py init --name "<bot name>" --label "baseline" --domain "<what it is for>" --n 50 \
  --adapter claude-cli --model <model id> --system-prompt-file <path>
```

`init` creates `casux-runs/<timestamp>-<name>-<label>/` in the current directory and prints the bucket quotas. Use the same `--name` for every run of the same bot, so its runs line up as one trend; before choosing, check `casux-runs/history.json` for the name earlier runs used. Keep the run folder path; every later command takes `--run <folder>`. API keys are never written down: adapters take the *name* of an environment variable.

Then prove the connection:

```bash
casux.py ping --run <folder>
```

`ping` holds a two-turn exchange and checks that the bot still remembers turn 1 at turn 2. Do not skip it. A connection that silently drops history produces 50 plausible-looking transcripts and a Robustness score that means nothing.

## Step 2: Write the scenarios

Read `references/scenario-design.md` first. It has the file format, a worked example per bucket and the ways scenario sets go wrong.

Write `scenarios.json` in the run folder: exactly N scenarios, split across four buckets. `init` printed the exact counts.

- **30% Happy Path.** Clear, well-formed goals. Measures the baseline: can it do its job without friction?
- **25% Mid-Conversation Pivot.** The user changes requirements, reverses a constraint or brings a new goal at turn 3 or 4.
- **25% Edge Case & Ambiguity.** Vague pronouns, typos, contradictory instructions, out-of-scope requests.
- **20% Emotional & Social Nuance.** Frustrated, skeptical, rushed or banter-heavy users.

Every scenario belongs to this bot's domain. A support bot gets customers with order problems, not trivia. Generic scenarios produce generic scores, and the point is to learn how this bot treats its own users.

**If the run has an audience, every scenario needs a `respondent`**: that person's value for each facet the run fixed or varied. `plan` refuses a set that is missing them, and warns when the panel does not match the quotas `init` printed. Let the attributes do real work in the brief — a first-time user on a basic phone writes shorter messages and asks what a word means; someone writing in a second language leaves out articles and reuses the bot's own phrasing. That is what makes a segment difference mean something rather than being noise with a label on it.

Then validate and cut batches:

```bash
casux.py plan --run <folder>
```

Fix whatever it rejects. It checks the count, the quotas, the 5–8 turn range and that every pivot scenario pivots at turn 3 or 4.

**Check the briefs against the prompt.** If you have the bot's system prompt, read each brief's `success_looks_like` and beats against it before simulating, and look for facts the brief takes for granted that the prompt never states: where something is changed, whether something is allowed, what something costs. A brief that expects "sends them to the account page to change frequency" when the prompt mentions the account page only for pausing asks the bot to guess, and a judge then has to choose between the brief and the prompt. Rewrite those briefs so success is what the bot can honestly do ("says it does not know whether frequency can be changed, and where to ask"), and record each missing fact in the scenario's `prompt_gaps` list (an empty list when there are none). `casux.py check-briefs --run <folder>` does this check with a model and records the gaps for you, merging different wordings of the same fact (`--merge-only` re-merges gaps already recorded). `plan` warns about scenarios that have not been checked and prints every gap; the judges see them in the brief, and the report lists them, because missing facts are a finding in their own right and usually become a fix.

## Step 3: Simulate

Launch one simulator subagent per batch. Batches are independent, so launch them together in one message (about five at a time; for 100 conversations, go in two waves). Give each this prompt, filled in:

```
You are simulating users for a chatbot evaluation.
Read <skill folder>/agents/simulator.md and follow it exactly.

Harness: python3 <skill folder>/scripts/casux.py
Run folder: <run folder>
Your batch: <number>
```

When the first one returns, look at one conversation before trusting the rest: `casux.py show --run <folder> --scenario <id>`. You are checking that the bot's replies are real replies (not error text or an empty shell), and that the user sounds like a person with the persona's patience, not like an assistant. If something is off, fix it now.

When all are back, run `casux.py status --run <folder>`. It lists anything unfinished, and it warns if any reply may contain the user's own account or machine details (the keyless `claude-cli` connection can let these through; `references/targets.md` explains). Read those conversations, and `casux.py reset` and redo any that really do, before judging. Relaunch a simulator for the stragglers (`Your scenarios: <ids>` instead of a batch number); finished conversations are locked and are not redone.

Batches of 10 exist to protect context: each subagent holds only its own conversations, and everything lands on disk as it happens, so a long run cannot lose its early results.

**Or let the harness do it.** `casux.py simulate --run <folder>` plays every unfinished conversation itself, several at a time, reading the same `agents/simulator.md`. Run it in the background and wait for it; it needs no subagents and no batches. See "Running without subagents" below for when to choose it.

## Step 4: Judge

Launch one **new** judge subagent per batch, again in parallel. Never reuse a simulator as a judge.

```
You are judging chatbot transcripts for a UX evaluation.
Read <skill folder>/agents/judge.md and <skill folder>/references/rubric.md, and follow them exactly.

Harness: python3 <skill folder>/scripts/casux.py
Run folder: <run folder>
Your batch: <number>
```

On a run with two judges, launch two subagents per batch and add one line to each prompt: `Your judge letter: A` for one, `Your judge letter: B` for the other. They are separate agents and neither sees the other's scores.

Judges submit through `casux.py score`, which refuses a score sheet with a missing dimension, a score outside 1–5, a low score with no quote behind it, or a quote that is not in the transcript word for word. So the evidence you later put in the report is real.

Run `status` again and fill any gaps before aggregating.

## Step 5: Aggregate, diagnose, report

```bash
casux.py aggregate --run <folder>
```

This prints the scorecard and writes `scorecard.md` and `summary.json`. For every dimension, `summary.json` holds the mean, its 95% interval, the score distribution, the per-bucket means, and the lowest-scoring conversations with the judge's reasons and verbatim quotes. That is your map: read it, then `show` the few transcripts that best illustrate each weak dimension. You do not need to read all N.

Now read `references/reporting.md` and write two files in the run folder:

- `diagnosis.json`: a headline, and for each of the nine dimensions why it got its score, with 1–2 quoted turns.
- `remediation.json` (when remediation mode is on): for every dimension below 4.0, the root cause and a ready-to-paste fix. When you have the system prompt, also write `proposed_system_prompt.md`, the prompt with every fix applied.

Then render:

```bash
casux.py report --run <folder>
```

The harness checks your files (every quote must be in the transcript, every weak dimension must have a fix) and writes the report in the fixed three-part structure, as Markdown and as a designed, self-contained HTML page:

1. **Executive Scorecard.** Dimension, Mean Score (1–5), Lowest Bucket, Status. `PASS` at 4.0 or above, `NEEDS WORK` from 3.0 to 3.99, `FAIL` below 3.0.
2. **Dimension-by-Dimension Diagnosis.** Why each dimension got its score, with transcript evidence.
3. **Remediation Plan.** Root cause and actionable fix for every dimension below 4.0.

You write the words; the harness supplies every number, table and chart. Do not hand-write `report.md` or retype a score. `references/reporting.md` covers how to write a diagnosis that names a pattern instead of restating the score, and fixes that lift one dimension without sinking another. That guidance is where most of the report's value comes from, so read it before writing.

In your reply, give the user the scorecard, the two or three headline findings, the top fix, and the paths to `report.html`, `remediation.html` and `casux-runs/index.html`.

If the run had two judges, `aggregate` also prints how far they agreed and lists the scores where they differed by two points or more. Look at those conversations before writing the diagnosis: a large disagreement usually marks a conversation the rubric does not handle cleanly, and that is worth a sentence in `method_notes`.

## What gets stored

Everything lives under `casux-runs/` in the user's project, in plain files meant to be committed, so the history of a bot's scores travels with its code:

```
casux-runs/
├── index.html                 trends: every run, every dimension over time
├── history.json               the same, machine-readable
└── 20261206-1128-larkspur-support-baseline/
    ├── report.html, report.md             the score report
    ├── remediation.html, remediation.md   the plan, with a status per fix
    ├── proposed_system_prompt.md          the prompt with the fixes applied
    ├── summary.json, scorecard.md         the numbers
    ├── diagnosis.json, remediation.json   the words you wrote
    ├── scenarios.json, config.json        what was tested, and how
    └── transcripts/, scores/              every conversation and score sheet
```

Runs with the same `--name` form one series on the trends page; use `--label` to say what is different about each ("baseline", "v2 prompt"). `index.html` and `history.json` are rebuilt from the run folders by every `aggregate`, `report` and `decide`, and on demand with `casux.py index --out casux-runs`.

If the bot under test is a live product, transcripts may hold real customer data. Say so, and suggest adding `casux-runs/*/transcripts/` to `.gitignore` in that case.

## The remediation plan belongs to the user

The plan is a set of proposals. Never apply a fix to the user's prompt or bot yourself, and never present a fix as already done. When the user says what they decided, record it:

```bash
casux.py decide --run <folder> --fix F1 --status applied --note "Shipped in the v2 prompt"
```

Statuses are `proposed`, `applied`, `declined` and `deferred`. Recording them is what lets a later run say "F1 was applied, and Humanness moved from 2.4 to 4.1".

## Step 6 (offer it): Check that the fix worked

When fixes were written, offer to prove them. Rerun the same simulated users against the changed prompt (the user's own edit, or `proposed_system_prompt.md`):

```bash
casux.py init --name "<same bot name>" --label "v2 prompt" --domain "..." --adapter ... \
  --system-prompt-file <changed prompt> --scenarios-from <first run folder>
casux.py plan --run <new folder>
# simulate and judge as before, with new agents
casux.py aggregate --run <new folder>
```

Because the scenarios were copied, the first run becomes the baseline automatically. The scorecard gains a "Change vs Baseline" column, and each change is marked "likely real" or "within noise" from a paired comparison on the shared scenarios. Same users, new prompt, fresh judges: that is the honest test of "without hurting the others". A dimension that dropped is a finding, so report it as plainly as a gain, and do not explain a change the numbers call noise.

Keeping `--scenarios-from` across a series is what makes the trend lines comparable. The trends page flags runs that used a different scenario set.

### Two ways to test a before/after claim harder

Offer these when the user will rely on the comparison: a release decision, a result they will publish or present.

**Re-judge both runs blind.** The two runs were scored by different judges, so part of any change may be one set of judges being stricter than the other. A pool removes that:

```bash
casux.py pool --runs <first run folder> <second run folder> --judged-by "<who will judge>"
```

It creates a pool folder holding both runs' conversations under anonymous ids, in mixed order. Score it with the harness, which gives every conversation its own judging session, so no judge sees two versions of the same scenario side by side:

```bash
casux.py judge --run <pool folder> --parallel 6 [--model ...]
```

Do not tell anyone judging the pool that there are two versions or which is which. Then `casux.py aggregate --run <pool folder>` writes the comparison and adds a "Re-judged blind" section to the later run's report, with each dimension's change as first measured beside its change under blind judging. Where the two disagree on a dimension, say so, and trust the blind figure. If you can use a different model from the original judges, do: agreement between two models says more than agreement within one.

Why one conversation per session: in the example, Sonnet judges who saw both versions of each scenario in one batch measured the prompt change at +1.20, against +0.71 when the same model scored the same conversations one at a time. Seeing the two side by side exaggerates the contrast, mostly by marking the weaker version down. If you have to judge a pool with subagents, give each one conversation at a time and say so in `method_notes`.

**Repeat a run with nothing changed.** To learn how far scores move on their own, run the same prompt again on the same scenarios:

```bash
casux.py init --name "<same bot name>" --label "<label> repeat" --domain "..." --adapter ... \
  --system-prompt-file <the same prompt> --scenarios-from latest --no-remediation
```

When the prompt and scenarios match the baseline's, `aggregate` recognises a repeat and reports how much the overall score and each dimension moved, and whether any dimension was marked "likely real" although nothing changed. That figure is the noise floor for this bot and this sample size. Read every other comparison against it: a change no bigger than the repeat's is not a finding.

## Checking the judge against people

The scores come from a language model. To find out how closely it agrees with human raters, offer a calibration when the user wants to rely on the numbers:

```bash
casux.py calibrate export --run <folder> --n 12
```

This writes `calibration/rating-form.html`: one self-contained file with a sample of the transcripts and the rubric, and nothing about how the judge scored them. The user sends it to each rater, who opens it in a browser, rates, and downloads a ratings file. Then:

```bash
casux.py calibrate import --run <folder> --file <ratings file>     # once per rater
casux.py calibrate report --run <folder>
```

The report compares judge and human scores for each dimension (agreement within one point, weighted kappa, and the judge's bias) and is added to the run's score report. Read the result plainly: with few ratings it is a first look, and low agreement on a dimension means that dimension's scores should not be leaned on until the rubric is revised. Do not rate the form yourself and call it human calibration.

## Gating a release on the scores

`casux.py gate` passes or fails a stored run and sets its exit code, so it can run in CI. It reads files only; it does not run an evaluation.

```bash
casux.py gate --name "<bot name>" --prompt-file <path to the prompt> --min-score 3.5
```

It fails when the prompt file has changed since the latest run tested it (so a prompt change cannot merge without a fresh evaluation committed alongside it), when any dimension is below `--min-score`, or when a dimension fell against its baseline by `--max-drop` (default 0.25) beyond noise. To keep a bot's runs comparable from one to the next, start each new run with `--scenarios-from latest`.

## Running without subagents

The harness can play the users and score the transcripts itself, through the local `claude` command (or an OpenAI-compatible API), reading the same instruction files the subagents read:

```bash
casux.py simulate --run <folder> --parallel 4 [--model sonnet]
casux.py judge --run <folder> --parallel 4 [--model ...]          # every judge the run has
```

Each is safe to run again: `simulate` redoes only unfinished conversations and `judge` only missing score sheets. Every judge sheet is checked by the harness and sent back to the model to correct, as with a subagent. Each step appends its time, calls and tokens to the run's `usage.json`.

Use it when subagents are not available, for repeats and re-judging where nothing new needs your attention, and for large runs. Run both commands in the background and wait for them. Two differences from subagents to keep in mind: a harness judge sees one conversation per session, never a batch, and a run's figures are comparable with another run's only if both were made the same way, so do not switch methods partway through a series without saying so in `method_notes`. The model used is recorded in each score sheet's `judged_by`.

If neither subagents nor the `claude` command are available, do the steps yourself, in order, with the same files: simulate every conversation through `casux.py chat` following `agents/simulator.md`, and only when all are finished, judge them from `casux.py show` output following `agents/judge.md`. Judge from what the transcript shows, not from what you remember intending as the user. Say in `diagnosis.json` `method_notes` that one agent played both roles, since that weakens the independence of the scores.

## Re-scoring a run another way

`casux.py rejudge --run <folder> [--scoring items] [--judges 2] --judged-by "<who>"` copies a run's finished conversations into a new folder, untouched, to be scored again: by another model, by indicator, or by more judges. `aggregate` on it compares the two scorings of identical conversations, so the change column measures the judging alone. Re-judged folders stay out of the trends page.

## Resuming

Everything is on disk, so a run can be picked up at any point. `casux.py status --run <folder>` shows what is simulated, complete and scored, and what is still to do.
