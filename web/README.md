# CASUX web

A local web app over a `casux-runs` folder: browse runs and trends, read a
conversation beside the scores it was given, start the long steps and watch them
run, and record what you decided about a fix.

It is a *view and a driver*, not a second implementation. Every number comes from
`summary.json`, every validation comes from `casux.py`, and every long step is the
CLI running as a subprocess with its output streamed to the browser. The skill and
this app cannot disagree about what a run means, because only one of them computes
anything.

## Run it

```bash
pip install -r web/requirements.txt
python web/server.py --runs casux-runs
```

Then open <http://127.0.0.1:8000>. To look around without running anything, point
it at the two stored example runs:

```bash
python web/server.py --runs examples/casux-runs --port 8777
```

| Option | Default | Means |
|---|---|---|
| `--runs` | `casux-runs` | The folder holding the run folders |
| `--port` | `8000` | |
| `--host` | `127.0.0.1` | Localhost. Leave it there; see below |

## What it does

- **Overview.** The landing page, in two columns. The left column is two rows:
  the agent introducing what the tool does, and under it the card you start a
  study from. The right column is the nine CASUX dimensions as cards you turn
  over — the front carries the dimension's own mark and the question it asks,
  the back gives the 5/3/1 anchors and how that question is put to a user. They
  are built from `references/instrument.json`, so they say exactly what the
  judges and the questionnaire use. Each mark then follows its dimension
  everywhere it is named: the scorecard, the bento, both score panels beside a
  transcript. A check fails if a dimension has no mark, or if two share one.
- **Starting a study** happens in that card, not on a page of its own. Three
  steps — **1 the bot, 2 the audience, 3 the study** — picked the same way a
  panel value is, with only the chosen one on screen so the whole setup stays
  inside half a column. A green dot marks a step that has what it needs.
  Step 1 offers the bot as seven plainly-described options rather than adapter
  names, including *a bot at a URL*. Step 3 shows live how the sample splits
  across the four conversation types. The old `#/new` page is gone, and that URL
  now lands on the overview.
- **The audience is a deck**, not a long form. One facet per card, industry
  first, each with its own icon and the question it answers. Choose, a tick
  shows, the card flies off to the right and the next one comes up — picking
  another value first just resets the timer, so a facet can hold several values
  and still advance by itself. The options are **picture tiles in a grid**, a
  few across and as many rows as they need, each with its own drawing: a figure
  per gender, a life stage per age band, rising bars for income, a skyline, a
  town and a tree for locality, a device per device. Only the really long lists
  (industry, language, region) fall back to a dropdown, with the chosen values
  kept as chips beneath it. Any card can be skipped, Back and the arrow keys
  move through the deck, and the last card is a summary of the panel. The four
  ready-made panels fill the whole deck in one tap.
  `static/js/views/icons.js` holds every drawing; a check fails if a facet shown
  as tiles has a value with no picture of its own.
- **Runs.** One bento per bot: two columns and three rows, deliberately uneven
  (8/4, then 5/7, then 7/5) so the page has a hierarchy instead of a grid of
  identical tiles. The headline score is large with its trend beside it, then
  functional against social, then the nine dimensions as a dense list, the runs
  themselves, what is below 4.00, and the links for the latest run. Runs that
  are started but not yet aggregated sit underneath. Read from the same
  `history.json` as `casux-runs/index.html`.
- **Run.** Where the run is in the pipeline, the scorecard, the two measurements
  side by side, **who it works for** (every dimension cut by audience facet), the
  dimension-by-bucket heatmap, the diagnosis with its quotes, what respondents
  said in their own words, repeated phrasing, prompt gaps, judge agreement, and
  what the run cost.
- **Transcripts.** The conversation on the left; on the right, the user's own
  questionnaire and the judge's score sheet, with every quoted turn marked in the
  text. Clicking a dimension jumps to the turn behind its score; a two-point
  disagreement between judges is outlined. Arrow keys walk the run. This is the
  view the exported report cannot give you.
- **Remediation.** The plan, with the four statuses. Pressing one runs
  `casux.py decide`, so the decision lands in `remediation.json` and shows up in
  the next run's report.
- **Scenarios.** An editor for `scenarios.json`. The file is replaced only if
  `plan` accepts it; when it refuses, the previous file is put back and its
  complaint is shown as it printed.
- **Jobs.** `ping`, `plan`, `check-briefs`, `simulate`, `judge`, `aggregate` and
  `report`, started from a run page and streamed line by line over SSE. They keep
  running if you close the tab.

## Safety

The server has no authentication and binds to localhost. It can start steps that
call models and cost money, and the `command` adapter runs a shell command that
the run's own config supplies. **Do not expose it to a network.** For a hosted,
multi-user version, the `claude-cli` adapter (which rides your local Claude Code
sign-in), the `command` adapter, and the leak scan (which compares replies against
*this* machine's user name and home folder) all need rethinking first.

Within that, the request path is still kept narrow: only the subcommands in
`jobs.COMMANDS` can be started, every option is rebuilt into its own argv item,
nothing reaches a shell, run ids must resolve to a direct child of the runs
folder, and the file route serves an explicit list of names.

## The theme

`static/css/paper.css` is a layer over `app.css`: crumpled kraft, ink instead of
pixels.

The crumple is an SVG filter, not a photograph — low-frequency `feTurbulence`
run through `feDiffuseLighting` with a distant light at 238°, which is how a
fold actually reads: a lit ridge with its shadow beside it. It tiles
(`stitchTiles`), multiplies into the kraft so the folds darken the colour rather
than greying it, and every card draws the same tile from a different offset so
no two show the same creases. A fine grain over the top is the tooth of the
stock. Nothing is downloaded: the whole texture is about 400 bytes of inlined
SVG.

Cards are sheets on that desk — a crease in one corner, a second sheet rotated
half a degree behind so each reads as the top of a small pile, a torn edge
showing past the bottom of the big ones. They lift and tilt toward the pointer
(`static/js/tilt.js`, seven degrees, cards only — never the deck or the builder,
which have their own motion and their own form fields).

It is written throughout in one hand, Shantell Sans, a marker hand drawn for
legibility, in two registers: upright for anything read, with its informality
axis turned up for headings, buttons and figures. Its strokes keep their weight
at small sizes and its digits are tabular. The font is served from
`static/fonts/` (SIL Open Font License, `static/fonts/OFL-ShantellSans.txt`), so the app needs
no network; if it fails to load, the stack falls back to a handwriting face
Windows and macOS already ship. The
one thing a hand never touches is machine output — a command, a log line, a hash
— which stays monospaced and literal.

It is a separate file on purpose. Dropping the one `<link>` in `index.html`
returns the app to the plain theme, which is still the one `render.py` exports
the stored `report.html` with. Every movement is behind
`prefers-reduced-motion`, and the tilt also switches itself off on touch.

## Layout

```
web/
├── server.py              FastAPI routes, and the entry point
├── harness.py             run-folder readers and the checked CLI wrapper
├── jobs.py                background subprocesses, SSE, the allowed commands
├── check_highlighter.mjs  the viewer's quote matcher vs. every stored quote
├── check_views.mjs        renders every view against a live server
├── check_builder.mjs      drives the three study steps and creates a real run
├── check_theme.mjs        paper.css must not fight app.css for layout
└── static/                the app: no build step, no node_modules
    ├── css/app.css        layout and components
    ├── css/paper.css      the paper theme over the top
    └── js/tilt.js         pointer-reactive lift
```

## Checks

With a server running on 8777 against the examples:

```bash
node web/check_highlighter.mjs examples/casux-runs   # 8209 quotes, 0 missed
node web/check_views.mjs http://127.0.0.1:8777       # every view renders
```

And, against a server pointed at a **scratch** folder, since it creates a run:

```bash
node web/check_builder.mjs http://127.0.0.1:8781     # the three study steps
```

The theme check needs no server at all:

```bash
node web/check_theme.mjs                             # paper.css vs app.css
```

It exists because `paper.css` is loaded last and may redefine anything, which is
right for colour and wrong for layout. It fails if the theme sets `position` on
anything `app.css` took out of normal flow — which is what broke the deck and
the flip cards once: both are `position:absolute`, a stray `position:relative`
dropped all fifteen deck cards into normal flow, and the page unrolled down the
screen. It also checks the token definitions, the handwriting fallback chain,
that numbers stay in the tabular sans, and that motion stays behind
`prefers-reduced-motion`.

The first one matters most. `casux.py` refuses a score sheet whose quote is not in
the transcript, so every stored quote must be findable; if the viewer cannot find
one, the viewer is wrong. It checks the browser's matcher against all of them.

`check_views.mjs` adapts to the run it finds: a run that collected self-reports is
also checked for the two-measures and audience sections, and a run with no
remediation plan is checked for the empty state instead of the plan.
