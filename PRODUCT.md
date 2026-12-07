# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Teams building a chatbot: product managers, designers and prompt engineers who need to know whether their bot's conversations work for people, and whether a prompt change actually helped. They use the CASUX web app to set up a study, watch the long steps run, and read the results, usually while iterating on a system prompt. The CASUX author, Lawal Ibrahim Dutsinma Faruk (Omar), is a co-author of the tool and reviews its method; researchers are a secondary audience whose trust the tool has to earn.

## Product Purpose

casux-evaluator user-tests a chatbot without users. It builds a panel of simulated people, has each hold a multi-turn conversation with the bot, and measures every conversation on the nine dimensions of CASUX. It then says what is weak, for whom, and how to fix it, as a scored report and a remediation plan of prompt changes stored with every run. Success is a team changing its prompt for a reason the evidence supports, and being able to tell whether the change worked.

## Positioning

- Built on a published, validated scale (CASUX, the Conversational Agent Scale for User Experience) rather than an ad hoc rubric.
- Two measurements of every conversation: the simulated user rates their own experience on the questionnaire, and an independent judge scores the transcript. They are stored apart and reported side by side, never merged.
- Honest about noise: every change is marked as likely real or within noise, and the tool states plainly that its scores are a model-judged proxy until they are checked against human ratings.

## Operating Context

A local web app over a folder of runs (`web/`, FastAPI serving static HTML, CSS and JavaScript), alongside a Claude Code skill and a command-line harness that do all the computation. Runs are stored in the repository as JSON and rendered reports, so results can be diffed and tracked over time. Long steps (simulating and judging conversations) call language models, cost money, and run in the background for minutes.

## Capabilities and Constraints

- The app is a view and a driver: every number comes from `summary.json`, and every action runs `casux.py` as a subprocess. It never computes scores itself.
- Binds to localhost with no authentication; not for hosting.
- Applying a remediation plan is always the user's decision; the tool never edits a prompt.
- The rubric is an adaptation of CASUX for automated use and does not yet use the published questionnaire items; no score has been validated against human raters.
- Visual themes are separate stylesheets over a shared base (`web/static/css/app.css`); the exported `report.html` uses its own renderer.
- Undecided: the license, use of the CASUX name, and when the project goes public.

## Brand Commitments

- Authors are credited as Lawal Ibrahim Dutsinma Faruk, then Jordan Larrigan.
- Claims about validity stay honest and specific; no overstated accuracy.
- The CASUX dimension names and their order come from the published scale.

## Evidence on Hand

- Example runs of a fictional coffee-subscription support bot ("Larkspur") in `examples/casux-runs/`: a baseline, prompt versions v2 to v4, repeats, re-scorings, a blind comparison and stress runs, all with real transcripts, scores, reports and remediation plans. These are synthetic test data, not customers.
- Measured noise floors and judge-agreement figures in the README.
- No customers, testimonials, benchmarks against other tools, or human-validation results exist yet; none may be invented.

## Product Principles

1. Evidence before advice: every finding points to the transcript turns behind it.
2. Say how sure we are: separate real change from noise, and a proxy from a validated measure.
3. The person decides: the tool proposes changes and records decisions, it never applies them.
4. One source of truth: the app shows what the harness computed, and nothing else.

## Accessibility & Inclusion

WCAG 2.1 AA for the web app: text contrast at least 4.5:1 in every theme and mode, full keyboard access with visible focus, and motion behind `prefers-reduced-motion`.
