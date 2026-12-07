---
name: CASUX Evaluator — Games Program
description: The nine CASUX dimensions set as a coded identity program on a strict, visible grid.
colors:
  program-blue: "#1f6aa5"
  program-blue-tint: "#e3eef7"
  program-green: "#2e7a32"
  program-green-tint: "#e5f1e5"
  below-orange: "#c25e00"
  below-tint: "#fdf0e3"
  below-ink: "#a14e00"
  real-drop-red: "#b3261e"
  blue-black-ink: "#17212b"
  slate-ink: "#4f5c68"
  cool-white-ground: "#f4f6f7"
  module-white: "#ffffff"
  grid-hairline: "#dde3e7"
  module-rule: "#c3ccd2"
  axis-grey: "#9aa6af"
  quote-ground: "#eef1f3"
  removed-tint: "#fbe7e5"
  night-ground: "#0e161d"
  night-module: "#152029"
  night-ink: "#e6edf2"
  night-slate: "#a3b1bd"
  night-rule: "#2f3f4c"
  night-band: "#174f7c"
  night-blue: "#4f9bd9"
  night-green: "#5fae62"
  night-orange: "#f08a2c"
  night-below-tint: "#3a2410"
  night-red: "#f07468"
  night-link: "#6fb0e6"
typography:
  display:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "60px"
    fontWeight: 850
    lineHeight: 1
    letterSpacing: "-0.03em"
    fontFeature: "tnum"
  headline:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "30px"
    fontWeight: 800
    lineHeight: 1.15
    letterSpacing: "-0.015em"
  figure:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 750
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
  section:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 800
    letterSpacing: "0.07em"
  title:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 750
    letterSpacing: "-0.005em"
  body:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "14.5px"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "tnum"
  table:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    fontFeature: "tnum"
  label:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "11.5px"
    fontWeight: 750
    letterSpacing: "0.09em"
  small:
    fontFamily: "Hanken Grotesk, Helvetica Neue, Helvetica, Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  mono:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
rounded:
  none: "0px"
spacing:
  cell: "8px 10px"
  module-tight: "16px 18px"
  module: "18px 20px"
  module-phone: "14px 12px"
  section-gap: "34px"
  page: "30px 24px 80px"
  page-phone: "22px 14px 60px"
  band-height: "54px"
  content-width: "1120px"
components:
  band:
    backgroundColor: "{colors.program-blue}"
    textColor: "{colors.module-white}"
    height: "{spacing.band-height}"
    padding: "0 28px"
  band-link-active:
    backgroundColor: "{colors.module-white}"
    textColor: "{colors.program-blue}"
    rounded: "{rounded.none}"
    padding: "6px 12px"
  button:
    backgroundColor: "{colors.module-white}"
    textColor: "{colors.blue-black-ink}"
    rounded: "{rounded.none}"
    padding: "7px 14px"
  button-primary:
    backgroundColor: "{colors.blue-black-ink}"
    textColor: "{colors.cool-white-ground}"
    rounded: "{rounded.none}"
    padding: "7px 14px"
  button-primary-hover:
    backgroundColor: "{colors.slate-ink}"
    textColor: "{colors.cool-white-ground}"
  input:
    backgroundColor: "{colors.module-white}"
    textColor: "{colors.blue-black-ink}"
    rounded: "{rounded.none}"
    padding: "8px 10px"
  chip-selected:
    backgroundColor: "{colors.program-blue-tint}"
    textColor: "{colors.blue-black-ink}"
    rounded: "{rounded.none}"
  module:
    backgroundColor: "{colors.module-white}"
    textColor: "{colors.blue-black-ink}"
    rounded: "{rounded.none}"
    padding: "{spacing.module}"
  dimension-tile-functional:
    backgroundColor: "{colors.program-blue}"
    textColor: "{colors.module-white}"
    rounded: "{rounded.none}"
    size: "20px"
  dimension-tile-social:
    backgroundColor: "{colors.program-green}"
    textColor: "{colors.module-white}"
    rounded: "{rounded.none}"
    size: "20px"
  scorecard-row-below:
    backgroundColor: "{colors.below-tint}"
    textColor: "{colors.blue-black-ink}"
  hero-figure:
    textColor: "{colors.blue-black-ink}"
    typography: "{typography.display}"
---

# Design System: CASUX Evaluator — Games Program

> **Scope.** This file records the **Games Program** theme (`web/static/css/games.css`), the app's newest visual system, layered over the shared base `web/static/css/app.css`. The app has three switchable themes over the same markup: **Paper** (`paper.css`), **Paper (Omar's original)** (`paper-original.css`) and **Games Program**. The two paper themes stay as alternative skins and **this file does not describe them**. Where the base sets a shape (rounded corners, soft shadows, system type), Games Program overrides it, and the overrides below are what count. The exported `report.html` has its own renderer and is out of scope.

## Overview

**Creative North Star: "The Games Program"**

The system follows Otl Aicher's identity program for the 1972 Munich Olympics: a coded system on a strict grid. The code is the nine CASUX dimensions. Functional dimensions are blue and social ones are green. Each dimension has a solid square tile carrying its white pictogram, and the tile appears wherever the dimension is named: scorecard rows, diagnosis headings, intro cards. Once a reader learns the code on one screen, they can read it on every other screen.

The page is dense on purpose. A cool white ground shows a faint twelve-column grid across the 1120px content width, and the modules sit on that grid. Modules are square, white and edged with a hairline. A deep blue band across the top carries the brand and navigation. Hierarchy comes from weight and case on a tight type scale. Only one figure per page is allowed to be big, usually the Overall score, which stands on a heavy ink rule. Every number is tabular and shown with its interval and its change.

Colour carries meaning, never decoration. Blue and green name the two groups, and the main action is set in ink. Orange means "below the 4.00 line" and nothing else. Red means a drop that is likely real. A pass is plain ink and gets no colour. Depth comes from the grid and the rules between modules, not from light.

**Key Characteristics:**
- Coded square dimension tiles in two group colours, used everywhere a dimension is named.
- A faint visible column grid on the page ground; modules sit on it.
- Square corners throughout; hairline module edges; no cast shadows.
- Hierarchy by weight (650 to 850) and uppercase tracking, not by size jumps.
- Tabular figures everywhere; one hero figure per page.
- Light and dark modes keep the same code; the dimension tiles keep their full-depth colour in both modes.

## Colors

The palette is a disciplined code: two group colours, one warning colour, one failure colour, all on blue-black ink and cool greys.

### Primary
- **Program Blue** (`program-blue`): the functional group. It fills functional dimension tiles and functional meter bars, and the top band uses it as its ground. Primary actions no longer use it (they are ink). In the shipped build it still does a second job as the interactive colour: links, the focus outline, the edge of a selected chip, option or deck card, the active pipeline step, and the ring on a cited bot turn. That overlap is recorded as it is built; see the One Colour, One Meaning Rule.
- **Program Blue Tint** (`program-blue-tint`): selected chips, options and cards; the user's chat bubble; scorerow hover; text selection.

### Secondary
- **Program Green** (`program-green`): the social group. It fills social dimension tiles (humanness, sentiment, etiquette, personality, anthropomorphism), social meter bars, and the second split row's bar. It has no other role.
- **Program Green Tint** (`program-green-tint`): added lines in diffs.

### Tertiary
- **Below Orange** (`below-orange`): a dimension or cell below the 4.00 line, used as a graphic: the bar fill of a row below the line and the edge of a heat cell below the line.
- **Below Ink** (`below-ink`): the same meaning when it has to be read. It colours the "Needs work" label and fills its status mark, at 5.2:1 on Below Tint. In dark mode it is Night Orange.
- **Below Tint** (`below-tint`): the full-row wash behind a scorecard row below the line, and the fill of a heat cell below the line. Text on it stays in ink.
- **Real-Drop Red** (`real-drop-red`): a failing status and a change marked likely real (`--crit`, `--down`). Removed-line diffs use **Removed Tint** (`removed-tint`).

### Neutral
- **Blue-Black Ink** (`blue-black-ink`): all body text and headings, the hero rule, the threshold mark on meters, the pass status, and the hover border of modules and buttons. A pass and an upward change are both plain ink.
- **Slate Ink** (`slate-ink`): labels, column heads, the breadcrumb path, and secondary text.
- **Cool White Ground** (`cool-white-ground`): the page. The column grid is drawn over it at 5% ink.
- **Module White** (`module-white`): modules, buttons, inputs, and the bot's chat bubble.
- **Grid Hairline** (`grid-hairline`): rules inside modules, meter and bar tracks, and the edges of heat cells.
- **Module Rule** (`module-rule`): module, button, input and tag borders, and the separators between figures.
- **Axis Grey** (`axis-grey`): chart axes.
- **Quote Ground** (`quote-ground`): quoted transcript evidence and code grounds.

**Dark mode** swaps to the `night-*` tokens: Night Ground and Night Module for the grounds, Night Ink and Night Slate for text, Night Rule for borders, Night Band for the top band, and Night Blue, Night Green, Night Orange (bars, edges and orange text) and Night Red for the code. Links use Night Link. The primary action stays ink, which in dark mode means a Night Ink fill with Night Ground text. The dimension tiles do **not** lighten: they keep `program-blue` and `program-green` in both modes.

### Named Rules
**The One Colour, One Meaning Rule.** Green means social. Orange means below the 4.00 line. Red means a failure or a drop that is likely real. None of them is ever used for emphasis or decoration, and primary actions are ink, not a hue. Blue names the functional group. In the build it is also the interactive colour (links, focus, selection, the current step). That is a known double duty: don't extend it to anything new.

**The Readable Orange Rule.** Orange set as text, or as a mark carrying a glyph, uses Below Ink (`below-ink`). Below Orange (`below-orange`) is for bars and edges only.

**The Plain Pass Rule.** Passing needs no colour. A pass and a positive change are set in ink, so that colour on the page always signals something to look at.

**The Ink Heat Rule.** Heat-map cells shade from ink on the surface, from light at 3 to dark at 5, up to 40% ink in light mode and 28% in dark mode. They never shade from blue, because a blue ramp would read as "functional". A cell below the line takes the orange tint and edge instead.

## Typography

**Display Font:** Hanken Grotesk (with Helvetica Neue, Helvetica, Arial), self-hosted as a variable font (100–900) so the app works offline. OFL.
**Body Font:** Hanken Grotesk, the same family.
**Label/Mono Font:** ui-monospace stack, for code, the console and the runs path only.

**Character:** A Swiss-cut grotesk with equal-width figures. The body sets `font-variant-numeric: tabular-nums`, so every figure lines up in its column. The weights are heavy and the sizes are close: rank comes from going from 400 to 850 and from uppercase tracking, not from big size steps.

### Hierarchy
- **Display** (850, 60px, line-height 1, -0.03em): the hero figure only: the Overall score on a run, or the headline figure on the runs page.
- **Headline** (800, 30px, 1.15, -0.015em): the page title (h1), balanced wrap.
- **Figure** (750, 28px, -0.01em): the secondary figures in the figure row and in measures (800 there).
- **Section** (800, 15px, 0.07em, uppercase): section heads (h2), "SCORECARD" and "DIAGNOSIS", with 34px above and 12px below.
- **Title** (750, 16px, -0.005em, sentence case): module titles (h3).
- **Body** (400, 14.5px, 1.5): prose. Prose in wide modules is held to a 37em measure.
- **Table** (400, 13.5px): table cells. Mean and change figures are set at 750.
- **Label** (750, 11.5px, 0.09em, uppercase, slate ink): column heads (11px, 0.08em), figure keys, group heads in tables, step numbers and module labels. A label names the data beneath it, never a title.
- **Small** (400, 12px): footnotes, row meta and captions. Nothing on the page goes below 12px. On phones the heat-map column heads switch to 11.5px in sentence case.

### Named Rules
**The Rank by Weight Rule.** Raise a level with weight and case before size. The scale steps are 12, 13.5, 14.5, 15, 16, 28 and 30, plus one display size.

**The One Big Figure Rule.** One figure per page is allowed to be big. Everything else stays at 28px or below.

**The Path, Not Kicker Rule.** The line above a page title is a breadcrumb path in sentence case: 13px, weight 600, no tracking, slate ink, with its links at 700. It is never an uppercase kicker. The same applies inside modules: a label sitting directly above a title takes the path style. Where the path says nothing (the runs and jobs pages), it is removed.

## Layout

The content column is 1120px wide and centred, with 30px 24px 80px of padding (22px 14px 60px on phones). The page ground draws that width's twelve columns as 1px lines at 5% ink (3.5% in dark mode). The lines are aligned to the content column, so the modules visibly sit on them.

The rhythm is tight. Table cells are padded 8px 10px, modules 18px 20px (16px 18px for run cards, 14px 12px on phones), and sections are 34px apart. The top band is 54px tall with 28px side padding and 28px gaps.

The figure row is a single line of figures under a 3px ink rule. The figures are separated by 1px vertical rules and have no boxes. Below 980px it becomes a 2 × 2 grid with one rule between the columns, and the pipeline steps become a clean two-column grid instead of a ragged wrap. Below 640px the scorecard drops its median, interval and low columns (classes `.m`, `.ci` and `.low`) and keeps the name, mean, change and status. The heat map tightens to 12px cells and 9.5px column heads.

## Elevation & Depth

The system is flat and uses no cast shadows: `--shadow` is `none`, and every module, card, toast and tile drops its base shadow. Depth comes from the grid, from hairline module edges, and from heavy ink or blue rules marking what is current. Shadows appear only as inset or zero-blur rules, which draw lines rather than light.

### Shadow Vocabulary
- **Current-step rule** (`box-shadow: inset 0 3px var(--functional)`): a blue bar across the top of the active pipeline step.
- **Greeting rule** (`box-shadow: inset 0 3px 0 var(--ink)`): the ink top rule on the intro greeting module.
- **Heat-cell edge** (`box-shadow: inset 0 0 0 1px var(--grid)`): the hairline around every heat cell; 1.5px in `--below` for a cell below the line.
- **Cited ring** (`box-shadow: 0 0 0 1px var(--functional)`): doubles the blue border on a bot turn cited as evidence.
- **Highlight underline** (`box-shadow: inset 0 -2px 0 var(--ink)`): a 2px ink underline under a highlighted transcript passage.

### Named Rules
**The Depth Is the Grid Rule.** Never lift a module with a blurred shadow. To show state, change the edge: hairline at rest, ink on hover, blue when selected or current.

## Shapes

Every corner is square (0px): modules, buttons, inputs, selects, chips, tags, pills, status marks, meters, bars, heat cells, chat bubbles, quotes, code blocks, the theme picker, the progress dots, the small intro tiles and the focus outline. Edges are 1px hairlines in `module-rule`. Rules that mark something (the figure row, the active step, the greeting) are heavier: 3px. Meters are 9px tall square bars with a 2px ink threshold at the 4.00 line and an ink interval whisker. The only round forms are inside drawn marks (pictogram strokes and the mode toggle's half-disc).

## Components

### Buttons
Square, firm and quiet until they matter.
- **Shape:** square (0px), 1px `module-rule` edge, weight 650.
- **Default:** a module-white ground with ink text. On hover the edge turns ink; nothing lifts or glows.
- **Primary:** an ink fill with page-coloured text (Night Ink with Night Ground text in dark mode). On hover the fill turns to slate ink, and there is no brightness filter. It is not blue.
- **Ghost (in the band):** white text. On hover it gets a 14% white wash.

### Chips
- **Style:** square, with a hairline edge.
- **Selected:** a Program Blue Tint fill, a Program Blue edge and ink text. Selected options, picks and deck tiles use the same treatment.

### Tags
- **Style:** square, with a `module-rule` edge, slate ink and weight 650. On the dimension cards, the group tag takes its group colour as both text and edge.

### Cards / Containers (modules)
- **Corner Style:** square (0px).
- **Background:** module white on the cool white ground.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 1px `module-rule`. A clickable run card turns its edge ink on hover.
- **Internal Padding:** 18px 20px; 16px 18px for run cards.

### Inputs / Fields
- **Style:** square, with a 1px `module-rule` edge and a module-white ground.
- **Focus:** the base 2px accent outline, inset by 1px, with square corners.

### Navigation (the band)
A full-width Program Blue band, 54px tall. The brand wordmark "CASUX" is white, weight 850, with 0.2em tracking. Nav links are white at 650, padded 6px 12px. Hover gives them a 14% white wash, and the active page is a white block with blue text. The runs path, the theme picker (a transparent select with a 55%-white hairline) and the mode toggle (a drawn half-disc mark) sit on the right. Inside the band, focus outlines turn white.

### Dimension Tile (signature)
Each dimension's pictogram is drawn as a white stroke (2.3) inside a solid square tile: Program Blue for functional dimensions, Program Green for social ones. The theme picks the colour from the `data-dim` attribute. In tables the tile is 20px with 3px padding and sits 9px before the name. It appears wherever a dimension is named, and keeps its colour in both modes.

### Scorecard Row and Meter (signature)
A row is led by its tile, followed by a 9px square meter in the group colour on a grid-hairline track, with an ink threshold at 4.00 and an ink interval whisker. A row below the line turns orange as a whole: the row gets a Below Tint wash, the bar fill turns Below Orange, and the text stays ink.

### Status Marks
A square 17px mark holding a drawn 12px glyph (check, bar-and-dot, cross) with a square-cap 3px stroke. The glyphs are drawn as masks, never typed characters. Pass is an ink mark with the page colour inside and plain ink text. Needs work is a Below Ink mark with white inside in light mode and night ink inside in dark mode (`on-below`; 5.8:1 and 7.3:1), and its label is Below Ink. Fail is a Real-Drop Red mark with white inside. The pill label is weight 700.

### Figure Row (signature)
A 3px ink rule with the key figures standing on it, separated by 1px rules and without boxes. Each figure has an uppercase label key, the figure itself, and a small line of context. The hero figure is set in Display.

### Heat Map
Square cells shade from ink on the surface according to their value (see The Ink Heat Rule), with ink text and a hairline inset edge. A cell below the line gets the Below Tint fill and a 1.5px Below Orange inset edge.

### Pipeline Steps
A horizontal band of square stages on the module ground. A done stage reads in ink. The current stage has blue text and a 3px blue top rule.

### Transcript Bubbles
Square. The user's bubble has a Program Blue Tint fill and edge; the bot's has a module-white fill with a hairline edge. A cited bot turn gets a doubled blue edge. Quoted evidence sits on Quote Ground with 9px 13px padding and no border. A highlighted passage in a turn gets a 9% ink tint over the surface, with ink text and a 2px ink underline. It is never orange.

### Motion
Motion is functional only: border and colour transitions at about .15s on state change. The theme turns off the deck's flip animation and gives the card-tilt hook no transform. All base transitions sit behind `prefers-reduced-motion`.

## Do's and Don'ts

### Do:
- **Do** put the coded square tile, in its group colour, before every dimension name that appears in a list, table or heading.
- **Do** use orange only for "below the 4.00 line": Below Ink for text and marks, Below Orange for bars and edges. Use red only for a failure or a drop that is likely real.
- **Do** set every figure in tabular numerals with its interval and change beside it, and keep one Display-size figure per page.
- **Do** keep every corner square (0px), including focus outlines, and every module edge a 1px hairline. Show state by changing the edge (ink on hover, blue when selected).
- **Do** meet WCAG 2.1 AA in both modes: text at 4.5:1 or better on its actual ground, focus visibly outlined on everything reachable (white inside the band), and every transition behind `prefers-reduced-motion`.
- **Do** keep small print at 12px or above, and prose at a 37em measure in wide modules.
- **Do** use uppercase tracked labels (750, 11.5px, 0.09em) to name data: column heads, figure keys, group heads and module labels.

### Don't:
- **Don't** add blurred or offset drop shadows, glows or lift on hover. Inset 1–3px rules are the only use of `box-shadow`.
- **Don't** round a corner anywhere in this theme.
- **Don't** shade data in blue unless it means "functional". Heat and intensity ramps are drawn in ink, and highlights are drawn in an ink tint.
- **Don't** make a primary action blue, and don't give blue any job beyond the functional group, the band, links and the existing selection states.
- **Don't** give a pass or a positive change a colour; ink is enough.
- **Don't** set an uppercase kicker above a page or module title. The line above a title is a sentence-case path, or nothing.
- **Don't** type status glyphs or icons as characters. Draw them as SVG marks in the pictogram stroke.
- **Don't** introduce a mascot or illustration in this theme. The greeting stands as a plain module.
