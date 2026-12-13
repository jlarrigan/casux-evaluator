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
  the assistant, and under it the card you start a study from. The right column is the nine CASUX dimensions as cards you turn
  over — the front carries the dimension's own mark and the question it asks,
  the back gives the 5/3/1 anchors and how that question is put to a user. They
  are built from `references/instrument.json`, so they say exactly what the
  judges and the questionnaire use. Each mark then follows its dimension
  everywhere it is named: the scorecard, the bento, both score panels beside a
  transcript. A check fails if a dimension has no mark, or if two share one.
- **The assistant** is a chat panel, and it answers. Ask it what a dimension
  measures, how a study runs, how to point the harness at your own bot, what a
  run costs, or where the scale comes from. It is a **retrieval answerer over a
  written knowledge base, not a language model** — it needs no key, costs
  nothing, works offline, and cannot invent a tenth dimension or a flag that
  does not exist. The nine dimension answers are generated from
  `references/instrument.json` and the panel answers from
  `references/audience.json`, so they cannot drift from the files the harness
  reads. Ask it something it does not cover and it says so rather than
  answering with the nearest thing. The panel tells the user all of this.
  Answers come back from `/api/ask` as blocks of plain text — never HTML — and
  the browser builds them with the DOM API, so nothing the server sends is ever
  parsed as markup.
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

`app.css` carries the layout and a complete, plain light theme. Over it sits
exactly one **theme layer**, named by a single `<link>` in `index.html`. Because
app.css already works on its own, a layer only has to restate what it changes,
and swapping one for another is a one-line edit. Three are on disk:

| layer | what it is |
| --- | --- |
| `lumora.css` | **live.** Light, near-achromatic, soft shadows. |
| `m3.css` | Material 3. Needs the generated `m3-theme.css` above it. |
| `paper.css` | Crumpled kraft, ink instead of pixels, two handwriting faces. |

They are alternatives, not a stack — `lumora.css` and `m3.css` disagree at the
root about what a primary action looks like, so loading both would just let the
later one win at random.

### lumora.css

Panes of frosted glass over a coloured silhouette. Generous corner radii, Inter,
and a palette that is almost achromatic apart from the colour behind the glass.

**The silhouette** is five large soft lobes — violet, peach, rose, blue, amber —
fixed to the viewport in a `body::before`, so they stay put while the page
scrolls past them. That is what sells the panes as glass: the shapes behind a
pane must not travel with it. It is a pseudo-element rather than a background on
the body so it can take its own filter without making the body a stacking
context, which would put the sticky top bar behind it.

**A pane** is three things at once, and needs all three or it reads as a pale
rectangle: a translucent fill, a `backdrop-filter` blur of what is behind it,
and a lit edge where the light catches the bevel — a near-white hairline plus an
inset highlight along the top. The blur carries `saturate(1.8)`, because
blurring alone drains the colour out of the shapes underneath and a grey smear
looks like fog, not glass. Anything nested inside a pane is a plain tint rather
than a second pane: nesting glass in glass doubles the cost and muddies both.

**The rest of the interface stays achromatic.** Colour appears in the
silhouette, in the small pastel icon tiles, and in data — never as the fill of a
button. The primary action is near-black, which is how it reads as deliberate
without a brand colour shouting over the content. The nine dimension cards walk
a five-colour pastel cycle so they do not read as one block of lavender, and
each keeps its colour on both faces.

**Contrast is the constraint that shaped the palette.** Text through a pane is
easy — 14.5:1 for headings, 6.8:1 for secondary text over the brightest lobe.
The hard case is small grey text sitting on bare page where a lobe comes up
behind it: the backdrop darkens, the gap narrows, and an ordinary secondary grey
falls under 3:1. So `--ink2` is darker than it looks like it needs to be
(7.6:1 on flat page), and the violet lobe is held below the others, because it
is the one hue here low enough in luminance to pull that text under 4.5:1. As
set, every lobe clears 4.5:1 at its brightest point.

`prefers-reduced-transparency` turns the panes solid and removes the silhouette
entirely — same layout, same shape scale, same shadows, with the glass taken
out. That is also the cheap path on a machine that struggles with a page full of
backdrop filters.

`m3_audit.py` applies to `m3.css` only and will reject this file by design: it
is not Material 3 and is not trying to be.

### m3.css

Material 3 against the published token values, generated from seed `#006876`.
`m3-theme.css` holds the 49 colour roles for light and dark and is generated,
never hand-edited:

```bash
python3 ~/.claude/skills/material-3/scripts/m3_theme.py --seed "#006876" \
  --custom success=#2e7d32 --custom warning=#ed6c02 > m3-theme.css
```

### paper.css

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

It is written throughout in two hands: Patrick Hand for anything read at body
size, Caveat for headings, buttons and figures. Both fall back to a handwriting
face Windows and macOS already ship, so the theme survives being offline. The
one thing a hand never touches is machine output — a command, a log line, a hash
— which stays monospaced and literal.

Dropping the theme `<link>` altogether returns the app to the plain theme in
`app.css`, which is still the one `render.py` exports the stored `report.html`
with. In every layer, movement sits behind `prefers-reduced-motion`; the paper
tilt also switches itself off on touch.

## Layout

```
web/
├── server.py              FastAPI routes, and the entry point
├── harness.py             run-folder readers and the checked CLI wrapper
├── jobs.py                background subprocesses, SSE, the allowed commands
├── assistant.py           the knowledge base behind the chat panel
├── check_highlighter.mjs  the viewer's quote matcher vs. every stored quote
├── check_views.mjs        renders every view against a live server
├── check_builder.mjs      drives the three study steps and creates a real run
├── check_assistant.mjs    every question reaches the answer written for it
├── check_theme.mjs        no theme layer may fight app.css for layout
├── check_contrast.mjs     every text pairing clears AA, under every lobe
└── static/                the app: no build step, no node_modules
    ├── css/app.css        layout, components, and a plain light theme
    ├── css/lumora.css     the live theme layer
    ├── css/m3.css         Material 3, over the generated m3-theme.css
    ├── css/paper.css      the paper theme
    └── js/tilt.js         pointer-reactive lift (paper only)
```

## Checks

With a server running on 8777 against the examples:

```bash
node web/check_highlighter.mjs examples/casux-runs   # 8209 quotes, 0 missed
node web/check_views.mjs http://127.0.0.1:8777       # every view renders
node web/check_assistant.mjs http://127.0.0.1:8777   # the assistant answers
```

And, against a server pointed at a **scratch** folder, since it creates a run:

```bash
node web/check_builder.mjs http://127.0.0.1:8781     # the three study steps
```

The theme check needs no server at all:

```bash
node web/check_theme.mjs                             # every layer vs app.css
node web/check_contrast.mjs                          # every text pairing vs AA
```

`check_contrast.mjs` exists because the live theme puts text over two things
that make a hand-checked ratio worthless. The silhouette means the backdrop
under a label is not one colour but a range, so the worst case is wherever the
darkest lobe comes up; and glass means the colour behind the text has to be
composited before it can be measured at all. It reads the tokens out of the
stylesheet rather than keeping a copy, composites the way the browser does, and
measures every pairing at its worst point — both schemes, every lobe. A ratio
written in a comment is a claim; this is the check.

It exists because a theme layer is loaded last and may redefine anything, which
is right for colour and wrong for layout. It checks all three layers, not only
the live one — a layer you cannot swap back to without it breaking is not really
still there. It fails if a layer sets `position` on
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
