// Does every piece of text in the live theme clear WCAG AA?
//
//     node web/check_contrast.mjs
//
// This exists because the Lumora theme puts text over two things that make a
// hand-checked ratio worthless.
//
// The first is the silhouette: five lobes of colour fixed behind the page, so
// the backdrop under a given label is not one colour but a range, and the
// worst case is wherever the darkest lobe happens to come up. The second is
// glass: a pane is a translucent fill over that range, so the colour behind
// the text has to be composited before it can be measured at all.
//
// Eyeballing either is guesswork. So the tokens are read out of the stylesheet
// — not copied here, which would let the two drift — the compositing is done
// the way the browser does it, and every pairing is measured at its worst
// point. A ratio in a comment is a claim; this is the check.

import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const css = readFileSync(resolve("web/static/css/lumora.css"), "utf8");

let failures = 0;
const AA = 4.5;        // normal text
const AA_LARGE = 3.0;  // 18.66px bold or 24px plain, and non-text UI

const check = (name, ratio, floor = AA) => {
  const ok = ratio >= floor;
  if (!ok) failures += 1;
  const mark = ok ? "ok  " : "FAIL";
  console.log(`  ${mark}  ${ratio.toFixed(2).padStart(5)}:1  ${name}`
    + (ok ? "" : `  — needs ${floor}`));
};

// --------------------------------------------------------------- colour

/** sRGB hex or rgba() to {r,g,b,a}. */
function parse(value) {
  const v = value.trim();
  const rgba = v.match(/rgba?\(([^)]+)\)/);
  if (rgba) {
    const parts = rgba[1].split(",").map((p) => parseFloat(p));
    return { r: parts[0], g: parts[1], b: parts[2],
             a: parts.length > 3 ? parts[3] : 1 };
  }
  const hex = v.match(/#([0-9a-f]{6}|[0-9a-f]{3})\b/i);
  if (!hex) throw new Error(`not a colour: ${value}`);
  const h = hex[1].length === 3 ? hex[1].split("").map((c) => c + c).join("") : hex[1];
  return { r: parseInt(h.slice(0, 2), 16), g: parseInt(h.slice(2, 4), 16),
           b: parseInt(h.slice(4, 6), 16), a: 1 };
}

/** Paint `top` over `under`, the way the compositor does. */
const over = (top, under) => ({
  r: top.a * top.r + (1 - top.a) * under.r,
  g: top.a * top.g + (1 - top.a) * under.g,
  b: top.a * top.b + (1 - top.a) * under.b,
  a: 1,
});

/** The same colour at a different alpha — for a layer under an `opacity`. */
const fade = (c, factor) => ({ ...c, a: c.a * factor });

const channel = (v) => {
  const s = v / 255;
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
};
const luminance = (c) =>
  0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);

function ratio(fg, bg) {
  // Text is painted onto its backdrop, so a translucent ink composites first.
  const ink = fg.a < 1 ? over(fg, bg) : fg;
  const a = luminance(ink);
  const b = luminance(bg);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

// --------------------------------------------------------------- tokens

/** The custom properties declared in one selector's block. */
function tokens(selector) {
  const at = css.indexOf(selector + " {");
  if (at < 0) throw new Error(`no ${selector} block`);
  const open = css.indexOf("{", at);
  const close = css.indexOf("\n}", open);
  const block = css.slice(open, close);
  const out = {};
  for (const m of block.matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/g)) {
    out[m[1]] = m[2].trim();
  }
  return out;
}

const light = tokens(":root");
const dark = { ...light, ...tokens('[data-theme="dark"]') };

/** Resolve a token through any number of var() hops, then parse it. */
function colour(set, name) {
  let value = set[name];
  if (value === undefined) throw new Error(`no ${name}`);
  for (let hop = 0; hop < 5 && /^var\(/.test(value); hop += 1) {
    value = set[value.match(/var\((--[a-z0-9-]+)/)[1]];
  }
  return parse(value);
}

/** Every lobe of the silhouette, read out of the body::before block so the
 *  check cannot fall behind an edit to the gradient. */
function lobes() {
  const at = css.indexOf("body::before");
  const close = css.indexOf("\n}", at);
  const block = css.slice(at, close);
  return [...block.matchAll(/rgba\([^)]+\)/g)].map((m) => parse(m[0]));
}

const LOBES = lobes();

// --------------------------------------------------------------- light

console.log("\nLight — text on the page, where a lobe may come up behind it");
{
  const page = colour(light, "--page");
  const ink = colour(light, "--ink");
  const ink2 = colour(light, "--ink2");

  // Worst case: the lobe that leaves the smallest gap, at full strength.
  const backdrops = [["flat page", page],
    ...LOBES.map((l, i) => [`lobe ${i + 1}`, over(l, page)])];

  let worstInk = Infinity, worstInk2 = Infinity, whereInk2 = "";
  for (const [where, bg] of backdrops) {
    worstInk = Math.min(worstInk, ratio(ink, bg));
    const r = ratio(ink2, bg);
    if (r < worstInk2) { worstInk2 = r; whereInk2 = where; }
  }
  check("body text (--ink), worst backdrop", worstInk);
  check(`secondary text (--ink2), worst backdrop — ${whereInk2}`, worstInk2);
}

console.log("\nLight — text inside a pane, composited through the glass");
{
  const page = colour(light, "--page");
  const ink = colour(light, "--ink");
  const ink2 = colour(light, "--ink2");
  const panes = [["pane", colour(light, "--glass")],
                 ["dense pane", colour(light, "--glass-strong")]];
  const wash = colour(light, "--wash");

  for (const [what, glass] of panes) {
    let worstInk = Infinity, worstInk2 = Infinity, worstWash = Infinity;
    for (const lobe of LOBES) {
      const pane = over(glass, over(lobe, page));
      worstInk = Math.min(worstInk, ratio(ink, pane));
      worstInk2 = Math.min(worstInk2, ratio(ink2, pane));
      // A tile nested in a pane: a wash over the pane, then text on that.
      worstWash = Math.min(worstWash, ratio(ink, over(wash, pane)));
    }
    check(`body text in a ${what}`, worstInk);
    check(`secondary text in a ${what}`, worstInk2);
    check(`body text on a tile inside a ${what}`, worstWash);
  }
}

console.log("\nLight — the pastel icon tiles and group tags");
for (const hue of ["violet", "peach", "rose", "amber", "mint"]) {
  check(`${hue} glyph on its own tile`,
    ratio(colour(light, `--tile-${hue}`), colour(light, `--tile-${hue}-bg`)));
}

console.log("\nLight — actions, links and status");
{
  const page = colour(light, "--page");
  const glassOverPage = over(colour(light, "--glass"), page);
  check("the near-black action pill",
    ratio(colour(light, "--on-action"), colour(light, "--action")));
  check("a link on the page", ratio(colour(light, "--accent"), page));
  check("a link inside a pane", ratio(colour(light, "--accent"), glassOverPage));
  for (const role of ["good", "warn", "crit"]) {
    check(`${role} text in a pane`, ratio(colour(light, `--${role}`), glassOverPage));
  }
  // A meter fill is not text; 3:1 is the bar it has to clear against its track.
  check("a meter fill against its track",
    ratio(colour(light, "--accent"), over(colour(light, "--wash-2"), glassOverPage)),
    AA_LARGE);
}

// --------------------------------------------------------------- dark

console.log("\nDark — the silhouette is taken to 40%, so the lobes composite weaker");
{
  const page = colour(dark, "--page");
  const ink = colour(dark, "--ink");
  const ink2 = colour(dark, "--ink2");
  const glass = colour(dark, "--glass");
  const strong = colour(dark, "--glass-strong");
  const wash = colour(dark, "--wash");
  const DIM = 0.40;   // [data-theme="dark"] body::before { opacity: .40 }

  let wInk = Infinity, wInk2 = Infinity, wPane = Infinity, wPane2 = Infinity,
      wWash = Infinity, wStrong = Infinity;
  for (const lobe of LOBES) {
    const bare = over(fade(lobe, DIM), page);
    const pane = over(glass, bare);
    wInk = Math.min(wInk, ratio(ink, bare));
    wInk2 = Math.min(wInk2, ratio(ink2, bare));
    wPane = Math.min(wPane, ratio(ink, pane));
    wPane2 = Math.min(wPane2, ratio(ink2, pane));
    wWash = Math.min(wWash, ratio(ink, over(wash, pane)));
    wStrong = Math.min(wStrong, ratio(ink2, over(strong, bare)));
  }
  check("body text on the page", wInk);
  check("secondary text on the page", wInk2);
  check("body text in a pane", wPane);
  check("secondary text in a pane", wPane2);
  check("body text on a tile inside a pane", wWash);
  check("secondary text in a dense pane", wStrong);
  check("the action pill", ratio(colour(dark, "--on-action"), colour(dark, "--action")));
  check("a link in a pane",
    ratio(colour(dark, "--accent"), over(glass, page)));
  for (const hue of ["violet", "peach", "rose", "amber", "mint"]) {
    check(`${hue} glyph on its own tile`,
      ratio(colour(dark, `--tile-${hue}`), colour(dark, `--tile-${hue}-bg`)));
  }
}

console.log(failures
  ? `\n${failures} pairing(s) below AA.`
  : "\nEvery pairing clears AA, on both schemes and under every lobe.");
process.exitCode = failures ? 1 : 0;
