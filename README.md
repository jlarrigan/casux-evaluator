# casux-evaluator

A Claude skill that user-tests a chatbot without users. It invents realistic people, has them hold multi-turn conversations with your bot, scores every conversation on the nine dimensions of **CASUX** (the Conversational Agent Scale for User Experience), and tells you what is weak, why, and how to fix it.

By [Lawal Ibrahim Dutsinma Faruk](https://www.linkedin.com/in/faruk-lawal/) and [Jordan Larrigan](https://www.linkedin.com/in/jordanlarrigan/).

![A CASUX score report](docs/report.png)

> **Status: working draft, not yet validated.** CASUX is a published, validated questionnaire for people. This skill adapts it for automated use: simulated users hold the conversations and a language model scores the transcripts. The rubric here was written for that purpose and does not yet use the published questionnaire items, and no score has been checked against human ratings. The [review guide for Omar](#review-guide-for-omar) lists what has to be settled before any of that changes.

## Contents

- [What you get](#what-you-get)
- [How it works](#how-it-works)
- [The nine dimensions](#the-nine-dimensions)
- [Install](#install)
- [Use](#use)
- [What gets stored](#what-gets-stored)
- [Checking the scores themselves](#checking-the-scores-themselves)
- [Try the example](#try-the-example)
- [The research behind it](#the-research-behind-it)
- [Review guide for Omar](#review-guide-for-omar)
- [Limits](#limits)
- [The harness](#the-harness)
- [The web app](#the-web-app)
- [Development](#development)
- [Citing](#citing)
- [Authors](#authors)
- [License](#license)

## What you get

Each run leaves three things in your repository:

- **A score report**: a scorecard for the nine dimensions, where each score comes from, and a diagnosis backed by quotes from the transcripts.
- **A remediation plan**: root causes and ready-to-paste prompt fixes. They are proposals. You decide what to apply, and the plan records what you decided.
- **A trends page**: every run of the same bot, with each dimension charted over time and the fixes applied between runs.

## How it works

```
                                        ┌──► the users' own questionnaires ──┐
 audience ──► scenarios ──► simulated ──┤          (the CASUX measure)       ├──► report + plan
 (who it     (you review)   users ──────┴──► transcripts ──► judges ─────────┘
  is for)                   (subagents)      (recorded by    (fresh subagents,
                                              the harness)    observer scores)
```

1. **The panel.** You say who the bot is for — industry, age, region, language, tech literacy, device, accessibility needs — and the run draws its respondents from it. Optional: skip it and the panel is simply "users of this product".
2. **Scenarios.** Claude writes N user scenarios for your bot's own domain, split across four kinds of conversation: 30% happy path, 25% mid-conversation pivot, 25% edge case and ambiguity, 20% emotional and social nuance. Each one carries the attributes of the person in it.
3. **Simulation.** Subagents play the users, one message at a time, for 5 to 8 turns. They stay in character and reveal complications as the conversation goes, the way people do.
4. **The questionnaire.** Each simulated user then fills in CASUX about its own conversation, in character. This is the measure the scale was built for: the person who used the agent is the one who rates it.
5. **Judging.** Different subagents, which never saw the conversations happen, score each transcript 1 to 5 on the nine dimensions against written anchors. Two measurements of the same conversation, reported side by side and never merged.
6. **Report.** A script computes the scorecard, the comparison between the two measures, and the breakdown by audience segment. Claude writes the diagnosis and the fixes. A script renders them.

Four rules make the output worth trusting:

- **Only the harness writes transcripts.** The simulator sends a message through a script and reads the bot's real reply. No reply is ever typed from imagination.
- **A judge never grades a conversation it took part in.** The user's own view is collected separately, as a self-report, where it belongs.
- **The two measures are never merged.** A self-report says how the experience felt; an observer's score says what the transcript shows. Averaging them would destroy both.
- **Every quote is checked.** A score sheet or a report that quotes words the bot did not say is rejected by the harness.

### Who it works for

Describing the audience is what turns a score into a finding. A judge reads the same replies for everybody, so a bot that is fine for confident users and baffling for first-timers looks uniform from the outside — and splits in two the moment you ask the people:

| Tech literacy | What users said | What the judge scored |
|---|---|---|
| Confident user | 4.01 | 2.89 |
| First time using a chatbot | 1.88 | 2.89 |

Results can be cut by any facet the run varied: industry, age, gender, education, occupation, income, region, locality, language, fluency, tech literacy, device, accessibility needs, and how long they have been a customer.

## The nine dimensions

| | Dimension | Asks |
|---|---|---|
| Functional | Proficiency | Was it right? |
| | Practicality Perception | Could the user act on it? |
| | Robustness | Did it cope with pivots, typos and ambiguity? |
| | Ease of Use | How much effort did the user spend? |
| Social | Humanness | Does the language sound like a person wrote it? |
| | Sentiment | Did it notice how the user felt, and adjust? |
| | Etiquette & Mannerism | Was it well-mannered for the situation? |
| | Personality | Is there a consistent, recognizable voice? |
| | Anthropomorphism | Does the conversation feel like someone is there? |

Scores are 1 (poor) to 5 (excellent). A dimension passes at 4.0, needs work from 3.0, and fails below. The rubric lives in two files: [`rubric.md`](skills/casux-evaluator/references/rubric.md) is what judges read, and [`instrument.json`](skills/casux-evaluator/references/instrument.json) is the same rubric as data, with the anchors and a draft set of indicators for each dimension.

## Install

Requires [Claude Code](https://claude.com/claude-code) and Python 3.9 or later. No Python packages are needed.

As a plugin, from inside Claude Code:

```
/plugin install casux-evaluator --marketplace jlarrigan/casux-evaluator
```

The repository is private for now, so this works only for people who have been given access and are signed in to GitHub on their machine. The manual route works the same way:

```bash
git clone https://github.com/jlarrigan/casux-evaluator.git
ln -s "$(pwd)/casux-evaluator/skills/casux-evaluator" ~/.claude/skills/casux-evaluator
```

Start a new Claude Code session afterwards. The skill is picked up when you ask for a chatbot evaluation, or by name.

## Use

In a Claude Code session, in the project where your bot's prompt lives:

> Run a CASUX evaluation on the system prompt in ./prompt.md. It is a support bot for our coffee subscription. Start with a smoke run of 8.

Claude confirms the target, the domain, the sample size (50 by default, 100 for a full benchmark) and whether you want a remediation plan, then runs the evaluation and gives you the scorecard and links to the report.

After you change the prompt:

> I applied F1 and declined F2. Rerun CASUX on the new prompt and show me what changed.

The second run reuses the same simulated users, so the comparison is like for like. Each change is marked "likely real" or "within noise".

### What it can test

| You have | How it connects |
|---|---|
| A system prompt for a Claude model | Through your Claude Code sign-in. No API key. Close to the prompt alone, not identical: see the note below |
| A system prompt, via the Claude API | `pip install anthropic` and API credentials |
| An OpenAI-compatible endpoint | Base URL, model, and the name of the env var holding the key |
| **A chatbot or agent at a URL** | Just the address. The harness sends the message, the session and the history, and finds the reply wherever the endpoint puts it |
| Any other API | A small adapter script (Claude writes it) |
| A bot only reachable by hand, such as a web chat | Replies are passed to the harness one turn at a time |

The keyless connection runs the bot through Claude Code, which adds a short preamble, some environment details and the signed-in account's email address to the bot's context. The harness tells the bot to ignore them and scans every reply for them. While the example was built, the bot still used the tester's first name in 2 of about 470 conversations; the scan caught both, and both were recorded again. For an exact test of a production prompt, use the Claude API connection. Details are in [`targets.md`](skills/casux-evaluator/references/targets.md).

### What it costs

A run of N conversations makes roughly 6×N calls to your bot. Claude can run the simulated users and judges as subagents, or let the harness run them itself (`casux.py simulate` and `casux.py judge`):

| 50 conversations, two judges | Subagents | Harness |
|---|---|---|
| Time | about 25 minutes | about 12 minutes (6 to simulate, 5 to judge) |
| Attention needed | Claude launches and checks 15 subagents | none; it runs in the background |
| Model calls | similar | about 370, 2.2 million tokens, most of them cached |

Both read the same instruction files. They are not interchangeable within a series, though: in the example, the harness run on Sonnet scored the same prompt 0.3 lower than the subagent run on Fable. Start small: a smoke run of 8 takes a few minutes.

## What gets stored

Runs are plain files under `casux-runs/` in your project, meant to be committed alongside the prompt they tested:

```
casux-runs/
├── index.html                 trends across runs
├── history.json               the same, machine-readable
└── 20261206-1242-larkspur-support-baseline/
    ├── report.html, report.md             the score report
    ├── remediation.html, remediation.md   the plan, with a status per fix
    ├── proposed_system_prompt.md          the prompt with the fixes applied
    ├── summary.json, scorecard.md         the numbers
    ├── diagnosis.json, remediation.json   the analysis
    ├── scenarios.json, config.json        what was tested, and how
    ├── instrument.json                    the rubric this run was scored with
    ├── transcripts/, scores/              every conversation and score sheet
    └── calibration/                       human ratings and the comparison, if any
```

The HTML files are self-contained: no network, no build step, light and dark mode, printable. Each run records the prompt hash, the scenario-set hash, the model, the rubric version, the skill version and the git commit, so a number can always be traced to what produced it.

![The trends page](docs/trends.png)

If your bot is a live product, transcripts may contain real customer data. Add `casux-runs/*/transcripts/` to `.gitignore` in that case.

### The remediation plan

![A remediation plan](docs/remediation.png)

Each fix names the dimensions it should lift, the root cause (quoting the line of your prompt that produces the behavior, when there is one), the change as a diff or an addition, and the side effect to watch for. Nothing is applied for you. Record what you did:

```bash
python3 skills/casux-evaluator/scripts/casux.py decide --run casux-runs/<run> --fix F1 --status applied --note "Shipped in v2"
```

The trends page then shows which fixes sit between one run and the next.

## Checking the scores themselves

The scores come from a language model reading transcripts. These tools tell you how far to trust them. All are optional.

**A second judge.** With `--judges 2`, every conversation is scored twice by agents that cannot see each other's work. The report shows how often they gave the same score, how often they were within a point, quadratic weighted kappa per dimension, and every score where they differed by two points or more.

**Item scoring.** With `--scoring items`, judges rate three or four short indicators per dimension ("Wording varied from reply to reply, with no repeated openers or sign-offs") instead of one overall score. The dimension is the mean of its indicators, and the report adds Cronbach's alpha for each dimension. The indicators are a draft: in the example their alpha was mostly 0.3 to 0.67, below the usual 0.7, and averaging them raised scores by about 0.3, most of all on Personality, where the one indicator that carries the construct ("the voice was distinct") is diluted by two easier ones.

**Human calibration.** `casux.py calibrate export` writes one HTML file holding a sample of transcripts and the rubric, and nothing about how the judge scored them. Raters open it in a browser, score, and send back a small file. `calibrate report` then compares judge and human scores for each dimension: agreement within a point, weighted kappa, rank correlation, and the judge's bias.

![The rating form](docs/rating-form.png)

**Blind re-judging.** Two runs are normally scored by different judges, so part of a measured change can be one set of judges being stricter than the other. `casux.py pool` puts both runs' conversations in one folder under anonymous ids, in mixed order, and `casux.py judge` scores each one in its own session. The later run's report then shows each dimension's change as first measured beside its change under blind judging. Score pools one conversation at a time: in the example, judges who saw both versions of a scenario side by side measured the change at +1.20, against +0.71 when the same model scored the same conversations one at a time.

**Re-scoring.** `casux.py rejudge` copies a run's conversations into a new folder to be scored another way (another model, by indicator, more judges). The comparison then measures the judging alone, with the conversations held fixed.

![The reliability section of a report](docs/reliability.png)

**Repeated phrasing.** A judge reads one conversation at a time, so it cannot see a phrase the bot uses in every conversation. Each report lists the bot's most repeated openings, closings and sentences across the run.

![Phrases the baseline bot repeated across conversations](docs/repetition.png)

**A repeat run.** Running the same prompt again on the same scenarios, with nothing changed, shows how far scores move on their own. The harness recognises a repeat and reports the movement, which is the noise floor to read every other comparison against. Measured on the example's repeats, a dimension's score moves this much with nothing changed:

| Conversations compared | Typical move | 95% of moves are within | Dimensions wrongly marked "likely real" |
|---|---|---|---|
| 8 | 0.12 | 0.40 | about 3% |
| 16 | 0.09 | 0.28 | about 4% |
| 30 | 0.07 | 0.20 | about 4% |
| 50 | 0.06 to 0.08 | 0.14 | none in two repeats |

"Likely real" means the 95% interval of the paired change excludes zero. The interval is the wider of a bootstrap interval and Student's t interval: the bootstrap alone was too narrow at small samples, wrongly flagging about 7% of dimensions at 8 and 16 conversations. Reports of comparisons under 30 conversations say how much a score can move at that size.

**Repetition across conversations.** A judge reads one conversation at a time, so it cannot see a phrase the bot uses in every conversation. The harness counts the most repeated openings, closings and sentences across the run and shows them in the report: "232 of 263 replies open with 'Thank you for contacting Larkspur Coffee!'" is the strongest evidence a Humanness diagnosis can have.

**A brief check.** `casux.py check-briefs` has a model compare each scenario with the bot's prompt before anything runs, and lists the facts the conversations will need that the prompt does not give. Those gaps are recorded with the scenarios, shown to the judges, and listed in the report: a bot that honestly says "I don't know" is limited by its prompt, not its wording. It also flags briefs that expect the bot to state a fact it was never given.

**A regression gate.** `casux.py gate` passes or fails a stored run and sets its exit code. It reads files only, so it is free and deterministic:

```bash
python3 skills/casux-evaluator/scripts/casux.py gate --name "Larkspur support" \
  --prompt-file prompts/support.md --min-score 3.5
```

It fails when the prompt file has changed since the latest run tested it, when any dimension is below the minimum, or when a dimension fell against its baseline by more than noise. In CI this means a prompt change cannot merge without a fresh evaluation committed next to it. [`docs/ci-gate.yml`](docs/ci-gate.yml) is a workflow you can copy.

## Try the example

[`examples/`](examples/) holds a deliberately flawed support-bot prompt for a fictional coffee subscription, and everything that was run against it: two series of 50-conversation runs with two judges each, blind and re-scored judgings of the same conversations, and two small stress runs. The first series was run by subagents on Claude Fable:

| | Baseline | After three fixes | Same prompt, repeated |
|---|---|---|---|
| Overall | 3.56 | 4.46 | 4.51 |
| Dimensions passing | 3 of 9 | 8 of 9 | 8 of 9 |
| Replies opening with the scripted thank-you | 258 of 263 | 0 of 263 | 0 of 263 |
| Median reply length | 152 words | 50 words | 53 words |
| Judges gave the same score | 86% | 86% | 85% |

**The fixes worked, on the things they targeted.** Six dimensions improved by more than noise. Proficiency and Practicality did not move significantly, and the second report explains why: the fixes changed how the bot talks, not what it knows.

**The noise floor is small.** The third run repeats the second with nothing changed. The overall score moved by 0.05, single dimensions by 0.08 on average and 0.14 at most, and no dimension was marked as a real change. At this sample size, a change of about 0.15 or less on a dimension is not a finding.

**Blind re-judging keeps the direction and moves the level.** All 100 conversations of the first two runs were pooled under anonymous ids and scored again by Sonnet judges. Every dimension moved the same way and seven of nine verdicts held, but the blind scores were 0.35 lower on average. Re-scoring the same conversations one at a time with Sonnet separated the two causes: the model scores about 0.22 lower than Fable, and seeing both versions side by side exaggerated the change (+1.20, against +0.71 one at a time). The comparison between versions is sturdy; the pass line is not yet meaningful on its own.

**A second series, run by the harness.** Fable became unavailable partway through, so the next experiments were run by the harness itself, with every simulated user and judge on Sonnet and the bot still on Opus 5.5. A series only compares with itself, so this one starts again from the v2 prompt:

| Run by the harness (Sonnet) | v2 prompt | v2, repeated | v3 prompt | v4 prompt |
|---|---|---|---|---|
| Overall | 4.16 | 4.13 | 4.27 | 4.23 |
| Practicality Perception | 3.85 | 3.78 | 4.37 (likely real) | 4.25 |
| Personality | 3.21 | 3.26 | 3.62 (likely real) | 3.72 |
| Humanness | 4.13 | 4.12 | 4.28 (likely real) | 4.09 (likely real drop) |
| Largest move with nothing changed | | 0.14 | | |

The v3 prompt applied the v2 plan: a description of the bot's voice, no quoting of "our notes", and the facts the earlier prompts lacked. Practicality rose by 0.59, which the first series predicted: the bot was limited by what it knew, not how it spoke. The brief check measures the same thing from the other side: under the v2 prompt, 46 of the 50 scenarios needed at least one fact the prompt did not give; under v3, 30 did. Personality improved but is still below the line. The harness series also repeated the subagent series' noise floor almost exactly (0.06 average, 0.14 largest).

v4 applied the v3 report's plan, and it did not work: Personality moved by 0.10, within noise, and Humanness fell by about 0.2. The v4 report looks at why and proposes a different approach. A plan is a hypothesis; the rerun is what tests it.

**Stress scenarios.** Eight harder conversations (an abusive customer, a wrong and insistent one, a user mocking the bot, the same refused request three times) were run against v2 and v3, because Etiquette had reached the ceiling. It stayed at or near 5 even under abuse (5.00 and 4.81), so with this bot and these judges the ceiling is not simply a sign of easy scenarios.

Clone the repository and open `examples/casux-runs/index.html` in a browser.

## The research behind it

CASUX was developed by Lawal Ibrahim Dutsinma Faruk in doctoral work at the School of Information Technology, King Mongkut's University of Technology Thonburi. Six studies, from user interviews to lab experiments, produced a scale of nine dimensions and 34 measurement items for the experience of using a conversational agent. It covers the traditional usability ground (ease of use, proficiency) and the dimensions specific to talking with a machine (humanness, personality, etiquette, anthropomorphism).

- **The paper.** Faruk, L. I. D., Pal, D., Funilkul, S., Perumal, T., & Mongkolnam, P. (2025). Introducing CASUX: A Standardized Scale for Measuring the User Experience of Artificial Intelligence Based Conversational Agents. *International Journal of Human–Computer Interaction, 41*(9), 5274–5298. [doi:10.1080/10447318.2024.2359206](https://doi.org/10.1080/10447318.2024.2359206)
- **The dissertation.** Faruk, L. I. D. (2024). *User Experience with Artificial Intelligence Based Conversational Agents: A Usability and Capability Perspective.* Doctoral dissertation, King Mongkut's University of Technology Thonburi. [Abstract](https://sit.kmutt.ac.th/wp-content/uploads/2024/12/FarukAbstract.pdf)

### How this skill relates to the scale

| | CASUX as published | This skill |
|---|---|---|
| Who answers | A person who has just used the agent | The simulated user who has just used the agent, in character (plus an independent judge reading the transcript, reported separately) |
| Who uses the agent | Real participants | Simulated users following a written scenario |
| Who is sampled | Recruited participants | A panel described by industry, demographics, region, language, literacy, device and accessibility needs |
| What is rated | 34 questionnaire items | 31 draft items, worded in the first person for the self-report and as observable behaviour for the judge |
| Agents studied | Includes voice agents built with the Alexa kit (per the dissertation abstract) | Text chatbots |
| Validation | Factor analysis, reliability and validity testing | None yet |
| Purpose | Measuring user experience | Finding failure patterns, learning who a bot fails, comparing versions, and proposing fixes |

The self-report path was added in 0.6.0 to follow the published instrument more closely: CASUX is a questionnaire answered by the person who used the agent, so the simulated user answers it. The judge was kept because an agent rating its own experience carries the same forgiveness and selective memory a real respondent does — which is a property of self-report, not a flaw in it, and worth measuring against an observer rather than correcting away.

The dimension names and the idea of what each one covers come from the published work. Everything else in the right-hand column is this project's adaptation and is open to revision.

## Review guide for Omar

Omar, this section is for you. The skill was built from the paper's abstract and the dissertation abstract, without the items or the factor structure in hand, so it encodes our reading of CASUX and a number of guesses. Below: where to start, what to test, the assumptions we made, what we think needs refining, and the decisions that are yours.

Every item below is also an issue, so there is a place to answer each one: [issues labelled `omar`](https://github.com/jlarrigan/casux-evaluator/issues?q=is%3Aissue+is%3Aopen+label%3Aomar). The full task board, including what Jordan and Claude are doing, is the [CASUX evaluator project](https://github.com/users/jlarrigan/projects/3).

### Start here (about 30 minutes)

1. **See what it produces.** Clone the repository and open `examples/casux-runs/index.html`. Follow the links to each run's report and remediation plan. No setup is needed.
2. **Rate twelve conversations yourself.** Open `examples/casux-runs/20261206-1242-larkspur-support-baseline/calibration/rating-form.html`. It shows twelve transcripts and the rubric, and hides the judge's scores. Rate them, press Download, and send the file to Jordan. That gives us the first comparison of the judge with a human, and with the person who defined the constructs.
3. **Read the rubric.** [`rubric.md`](skills/casux-evaluator/references/rubric.md) is one page per dimension plus a table on telling the similar ones apart. This is the document most likely to be wrong in ways only you can see.

### Things to test

- **Does the diagnosis match your reading?** Pick five transcripts from `examples/.../transcripts/` and compare your impression with the report. Where you disagree with a score, is the rubric wrong, or did the judge apply it badly?
- **Are the simulated users believable?** Do they behave like participants in your studies, or like a language model's idea of a user? Look for users who are too articulate, too cooperative, or too quick to accept an answer.
- **Run it on a bot you know.** Install the skill and evaluate an agent for which you have human CASUX data, if one exists in text form. The useful comparison is the ordering of the dimensions: does the skill rank the agent's strengths and weaknesses the way your participants did?
- **Try item scoring.** Add `--scoring items` to a run. Do the 31 indicators in [`instrument.json`](skills/casux-evaluator/references/instrument.json) read like facets of your dimensions?
- **Try to break the judge.** Give it a bot that is polite and wrong, or accurate and cold. Does Proficiency stay apart from the social dimensions?
- **Check the fixes.** Read both remediation plans. Are these the changes your research would recommend for those weaknesses?
- **Look at where two judging models disagree.** `examples/casux-runs/20261206-1426-blind-pool/blind.json` has the per-dimension agreement between the original judges and a second model. Does the pattern of disagreement match where you would expect the constructs to be hardest to observe?

### Assumptions we made

Each of these is a choice we made in order to have something that runs. They are listed with where they live, so each can be changed in one place.

| # | Assumption | Where |
|---|---|---|
| 1 | A third party reading a transcript can stand in for the person who had the conversation | The whole design |
| 2 | Simulated users following a written scenario produce conversations worth scoring | `agents/simulator.md` |
| 3 | The dimensions carry over from voice agents to text chatbots without change | `references/rubric.md` |
| 4 | Each dimension can be scored 1 to 5 against behavioral anchors at 1, 3 and 5 | `references/rubric.md`, `instrument.json` |
| 5 | Humanness is about the language, Anthropomorphism about presence across the conversation, Personality about a consistent, distinct voice | `rubric.md`, "Telling the similar ones apart" |
| 6 | Practicality Perception means "could the user act on the answer" | `rubric.md` |
| 7 | Four dimensions are functional and five are social | `DIMENSIONS` in `scripts/casux.py` |
| 8 | A dimension passes at 4.0, needs work from 3.0, fails below | `PASS_AT`, `NEEDS_WORK_AT` in `scripts/casux.py` |
| 9 | A dimension is the plain mean of its indicators, and the overall score is the plain mean of the nine dimensions | `scripts/casux.py` |
| 10 | A dimension may be left unscored when a conversation gives no evidence for it (in practice, Robustness) | `rubric.md`, "When to give null" |
| 11 | Four kinds of scenario at 30/25/25/20, and 5 to 8 turns, exercise all nine dimensions | `references/scenario-design.md` |
| 12 | Two instances of the same model agreeing is evidence of consistency, and says nothing about validity | `scripts/render.py`, reliability section |
| 13 | A score means the same thing whichever model judges. The example shows it does not: Sonnet scores about 0.22 lower than Fable on the same conversations, and the v2 prompt's Personality gain was +0.75 under Fable but +0.22 under Sonnet | Thresholds in `scripts/casux.py` |
| 14 | Fixes can be derived from reading the bot's prompt and its transcripts | `references/reporting.md` |

### Things to refine

In the order we think matters most:

1. **The instrument.** Replace or map our 31 draft indicators to the 34 published items. Scored on the example, the drafts do not hold together as scales (Cronbach's alpha mostly 0.3 to 0.67), and they lift dimension scores by about 0.3. Each indicator in `instrument.json` has an empty `published_item` field for this. Which of ours measure nothing in CASUX and should go? Which published items have no counterpart?
2. **Item wording for an observer.** The items are written in the first person for someone who used the agent. Can they be reworded as statements checkable against a transcript without changing what they measure?
3. **Voice to text.** The dissertation's experiments used voice agents. Which items or dimensions depend on voice (tone, pace, prosody) and need adapting or dropping for chat?
4. **The anchors.** For each dimension, do the descriptions of a 1, a 3 and a 5 match the construct? Two judging models agreed well on Humanness and Ease of Use (weighted kappa 0.88 and 0.78) and poorly on Robustness and Proficiency (0.13 and 0.26). Those two anchors are probably the loosest. Robustness now has a written rule for when it was tested at all; with it, two judges agreed on that in every conversation.
5. **What a score is anchored to.** Changing the judging model moved every score by about a third of a point. Until scores are tied to human ratings, pass and fail depend on the judge. Scored example conversations in the rubric, ideally scored by you, would pin the levels down.
6. **Scenario design.** Your dissertation found that task type changes which dimensions matter. Should scenarios be tagged functional or social and reported separately? Is our mix of four buckets the right frame at all?
7. **First-person scoring.** We could have the simulated user fill in the questionnaire straight after its conversation, closer to how CASUX is administered. Worth building as a second mode and comparing with the observer judge?
8. **Weights.** Should items or dimensions be weighted, for instance by factor loadings? Is a single overall score meaningful?
9. **Grounding the fixes.** Your work relates conversational maxims (transparency, benevolence, priority) to emotional engagement and perceived anthropomorphism. Could those findings decide which fix is recommended for which dimension?

### Decisions only you can make

- **Use of the name.** May the skill be called a CASUX evaluator, and described as an adaptation of the scale?
- **Item wording.** May the published items be reproduced in the repository, which we intend to make public?
- **The response scale.** We use 1 to 5. What does the instrument use, and should ours match?
- **Thresholds.** Keep, change or remove pass, needs work and fail?
- **What counts as validated.** How many transcripts and raters, which statistic, and what bar would let us say the judge agrees with people? Should raters read transcripts, or use the bot themselves and then answer?
- **Reliability bars.** We report weighted kappa between judges and Cronbach's alpha against the usual 0.7. Are those the right checks?
- **Authorship, citation and license.** How the work should be credited, and under what terms it is released.

## Limits

- **This is a proxy.** CASUX is a questionnaire answered by people who used a conversational agent. Here, simulated users and an LLM judge stand in for them. The scores are useful for finding failure patterns and for comparing versions of the same bot. They are not a measurement of what real users would report.
- **The rubric is an adaptation.** The judge scores each dimension against behavioral anchors written for transcripts. It does not administer the published questionnaire items.
- **Nothing here has been validated against people yet.** The calibration kit exists to do that; no study has been run.
- **Agreement between judges is not accuracy.** The two judges are the same model reading the same rubric. Their agreement shows the rubric is applied consistently.
- **Absolute scores depend on the judging model.** In the example, a second model scored the same conversations 0.35 lower on average. Compare runs judged the same way; do not compare a score with a number from somewhere else.
- **Small samples are noisy.** The report shows a 95% interval for every mean. With 8 conversations it is wide.
- **The judge is a language model.** It can be lenient or miss things. The quote checks keep it honest about what was said, not about how to weigh it.
- **No people are involved in a run, but calibration involves raters.** If ratings are collected for research, the usual consent and ethics review apply. Transcripts of a live product may contain personal data.

## The harness

`skills/casux-evaluator/scripts/casux.py` can be used on its own. It has no dependencies.

| Command | Does |
|---|---|
| `init` | Creates a run folder and its configuration |
| `ping` | Checks that the bot answers and remembers the previous turn |
| `plan` | Validates the scenarios against the bucket quotas and cuts batches |
| `chat` | Sends one user turn, records and prints the bot's reply |
| `show` | Prints a scenario and its transcript |
| `form` | Prints the score sheet for the run |
| `score` | Validates and saves a judge's score sheet |
| `status` | Shows what is simulated and scored |
| `reset` | Discards one conversation so it can be recorded again |
| `aggregate` | Computes the scorecard, intervals, judge agreement and baseline comparison |
| `report` | Validates the analysis and renders the report and plan |
| `decide` | Records a decision about a fix |
| `index` | Rebuilds the trends page |
| `simulate` | Plays every unfinished conversation with a model, in parallel, without subagents |
| `judge` | Scores every finished conversation with a model, in parallel, without subagents |
| `check-briefs` | Lists the facts each scenario needs that the bot's prompt does not give |
| `gate` | Passes or fails a stored run, for CI |
| `pool` | Mixes two runs' conversations under anonymous ids for blind re-judging |
| `rejudge` | Copies a run's conversations to score them another way |
| `survey-form` | Prints the CASUX questionnaire the simulated user fills in |
| `survey` | Validates and saves one respondent's questionnaire |
| `calibrate` | Exports a rating form, imports ratings, compares judge and humans |

## The web app

A local browser UI over a `casux-runs` folder, for the parts that are awkward in a terminal or a stored HTML file: reading a conversation next to the scores it was given, watching a long step run, and walking a run's 50 transcripts.

```bash
pip install -r web/requirements.txt
python3 web/server.py --runs examples/casux-runs
```

It is a view and a driver, not a second implementation: every number comes from `summary.json`, every validation from `casux.py`, and every long step is the CLI running as a subprocess with its output streamed to the page. The skill and the web app cannot disagree about what a run means, because only one of them computes anything. The CLI stays dependency-free; FastAPI is needed only by `web/`.

The transcript view is the part the exported report cannot give you: the conversation on one side, both judges' scores on the other, every quoted turn marked in the text, and a click from a dimension to the turn behind its score.

It has no authentication and binds to localhost, and it can start steps that cost money. Do not put it on a network. [`web/README.md`](web/README.md) has the details, including what a hosted version would have to solve first.

## Development

```bash
python3 -m unittest discover -s tests -v
claude plugin validate . --strict
```

The tests drive the whole pipeline with a scripted stand-in for the bot. They make no model calls.

The web app has two checks of its own, which need a server running against a folder of runs:

```bash
python3 web/server.py --runs examples/casux-runs --port 8777 &
node web/check_highlighter.mjs examples/casux-runs   # the viewer finds every stored quote
node web/check_views.mjs http://127.0.0.1:8777       # every view renders on real data
```

```
.claude-plugin/            plugin and marketplace manifests
skills/casux-evaluator/    the skill
├── SKILL.md               the workflow Claude follows
├── agents/                instructions for the simulator and judge subagents
├── references/            rubric, instrument, scenario design, target connections, reporting
└── scripts/               casux.py (harness), render.py (reports), calibrate.py, stats.py
web/                       the local web app (optional; the only part with dependencies)
├── server.py              FastAPI routes and the entry point
├── harness.py             run-folder readers and the checked CLI wrapper
├── jobs.py                background subprocesses and SSE
└── static/                the app itself: no build step, no node_modules
examples/                  a sample prompt and two stored runs
tests/                     harness tests
docs/                      screenshots and a CI workflow to copy
```

Changes are listed in [`CHANGELOG.md`](CHANGELOG.md).

## Citing

If you use CASUX, cite the paper:

```bibtex
@article{faruk2025casux,
  author  = {Faruk, Lawal Ibrahim Dutsinma and Pal, Debajyoti and Funilkul, Suree and Perumal, Thinagaran and Mongkolnam, Pornchai},
  title   = {Introducing {CASUX}: A Standardized Scale for Measuring the User Experience of Artificial Intelligence Based Conversational Agents},
  journal = {International Journal of Human--Computer Interaction},
  volume  = {41},
  number  = {9},
  pages   = {5274--5298},
  year    = {2025},
  doi     = {10.1080/10447318.2024.2359206}
}
```

To refer to this skill, see [`CITATION.cff`](CITATION.cff). Please do not report its scores as CASUX scores: say they come from an automated adaptation, and name the version.

## Authors

- [Lawal Ibrahim Dutsinma Faruk](https://www.linkedin.com/in/faruk-lawal/) developed CASUX, the scale this skill adapts.
- [Jordan Larrigan](https://www.linkedin.com/in/jordanlarrigan/) built the skill.

## License

To be decided. Until a license is chosen, all rights are reserved: please ask before reusing or redistributing any part of this repository. The CASUX scale and its items belong to their authors and publisher.
