# Changelog

## 0.6.0

- **The simulated users now answer CASUX themselves.** When a conversation ends, the agent that held it fills in the questionnaire about its own experience, in the same session and in character: the measure the scale was built for, where the person who used the agent is the one who rates it. `casux.py survey` and `survey-form` take and print it, and the harness collects it automatically at the end of each simulated conversation.
- The judge did not go away. Every run now carries **two measurements of the same conversation**: the self-report, and an independent observer scoring the transcript against the anchors. They are stored apart, reported side by side, and never merged. The report says how far the two agree, which dimensions they part company on, and which conversations they read differently. Neither is the correction of the other.
- **Who the bot is for is now part of the run.** An audience is described by facet — industry, age, gender, education, occupation, income, region, locality, language, fluency, tech literacy, device, accessibility needs, relationship to the product — and each facet is either fixed for the whole panel or mixed into quotas. 66 industries across 8 sectors, and four ready-made panels (`broad_consumer`, `underserved`, `professional`, `accessibility_focus`). `references/audience.json` holds the catalogue; a run keeps the copy its panel was drawn from.
- Every scenario carries the attributes of the person in it, and **the report cuts each dimension by any facet the run varied**. This is where the self-report earns its place: a judge reads the same replies for everybody, so a bot that is fine for confident users and baffling for first-timers looks uniform to an observer and splits in two the moment you ask the people. In the worked example the judge scored every segment 2.89 while the panel itself split 4.01 against 1.88.
- **A bot at a URL is now a target in its own right** (`--adapter url`). Paste the address it answers on; the harness sends the message, the session id and the conversation so far, and finds the reply wherever the endpoint puts it, with `--reply-path`, custom field names, extra headers and an `--auth-header` for anything unusual.
- **A local web app** (`web/`), optional and dependency-isolated: browse runs and trends, read a conversation beside the scores and the questionnaire it produced, see who the bot works for, start the long steps and watch them stream, and record what you decided about a fix. It drives `casux.py` as a subprocess and computes nothing of its own.

## 0.5.0

- Script-driven simulation and judging (`casux.py simulate`, `casux.py judge`): the harness plays the users and scores the transcripts itself, in parallel, through the local `claude` command, an OpenAI-compatible API, or any command. It reads the same instruction files as the subagents, sends invalid score sheets back for correction, and logs time, calls and tokens to `usage.json`.
- `casux.py rejudge` copies a run's conversations into a new folder to score them another way (another model, by indicator, more judges); the comparison then measures the judging alone.
- Repetition across conversations: the most repeated openings, closings and sentences, which a judge reading one conversation cannot see, are counted and shown in the report.
- Prompt gaps: scenarios record the facts they need that the bot's prompt does not give; `plan` lists them and the report shows them.
- Ceiling detection: a dimension nearly every conversation scores 5 on is flagged, with guidance on harder scenarios.
- `--mix` sets bucket shares for a focused run.
- A finished conversation must say how it departed from its brief (`--note`, or `--note none`).
- The rubric says exactly what counts as a test of Robustness; the report shows how often two judges agreed on whether a dimension could be scored.
- Several blind comparisons can sit on one run.
- `casux.py check-briefs`: a model compares each scenario with the bot's prompt and records the facts it needs that the prompt lacks, then merges different wordings of the same fact so the report can count how many conversations need it.
- The "likely real" check uses the wider of a bootstrap and a Student's t interval, which holds its error rate near or below 5% at small samples; reports of comparisons under 30 conversations say how far a score can move at that size.
- Blind pools are scored one conversation per session: side by side, judges exaggerated the change.
- Simulated users invent email addresses on reserved example domains, and the leak scan no longer flags invented addresses on the user's side.
- Tests cover the OpenAI-compatible and Claude API paths against a local fake server; `tests/trigger_eval.py` checks the description triggers on the right requests.

## 0.4.0

- Blind re-judging (`casux.py pool`): two runs' conversations are pooled under anonymous ids and mixed, so the same judges score both versions without knowing which is which. `aggregate` on the pool writes the comparison and adds it to the later run's report.
- Repeat runs: a run with the same prompt and scenarios as its baseline is recognised as a repeat, and its report says how far scores moved with nothing changed.
- The workflow now checks scenario briefs against the bot's prompt before simulating.

## 0.3.0

- The rubric is now also data: `references/instrument.json` holds the anchors and a draft set of indicators for each dimension, with a slot for the published questionnaire item each one maps to. Every run keeps the copy it was scored with.
- Item scoring (`--scoring items`): judges rate indicators, a dimension is the mean of its indicators, and the report adds Cronbach's alpha per dimension.
- A second judge (`--judges 2`): each conversation is scored twice independently. The report shows agreement, quadratic weighted kappa per dimension, and every score the judges differed on by two points or more.
- Human calibration (`casux.py calibrate`): exports a blind, self-contained rating form, imports raters' files, and compares judge and human scores.
- Regression gate (`casux.py gate`): passes or fails a stored run on a changed prompt, a minimum score, or a drop against the baseline. `--scenarios-from latest` keeps a bot's runs on one scenario set.
- Packaged as a Claude Code plugin with its own marketplace manifest. The skill moved to `skills/casux-evaluator/`.
- Simulators can leave a note for the judge when a conversation departs from its brief.
- The keyless `claude-cli` connection no longer lets Claude Code's own context reach the bot unannounced: the bot is told to ignore it, it runs from a neutral folder, and every reply is scanned for the tester's account or machine details. `casux.py reset` discards one conversation so it can be recorded again.
- Changes that are within noise are shown in neutral ink, not red or green.
- The example is now two 50-conversation runs with two judges each.

## 0.2.0

- Designed, self-contained HTML score report (`report.html`) with a scorecard, score by scenario type, and a diagnosis card per dimension. The Markdown report is generated from the same data.
- Remediation plan as its own stored document (`remediation.html`, `remediation.md`), with a status per fix that the user controls through `casux.py decide`.
- Run history kept in the repository: `casux-runs/index.html` charts every dimension across runs, and `history.json` holds the same data for other tools.
- 95% intervals on every mean, and a paired comparison against a baseline run that marks each change "likely real" or "within noise".
- Runs record what they tested: prompt hash, scenario-set hash, model, skill version and git commit.
- The orchestrator now writes `diagnosis.json` and `remediation.json`; the harness validates them (every quote must be in a transcript) and renders the reports.
- Test suite and CI.

## 0.1.0

- First version: scenario buckets, simulator and judge subagents, harness with five target adapters, quote-checked score sheets, scorecard.
