// Does the paper theme sit on top of the layout without knocking it over?
//
//     node web/check_theme.mjs
//
// paper.css is loaded after app.css and redefines whatever it likes. That is
// fine for colour and shadow and wrong for layout: app.css positions the deck
// cards and the flip faces absolutely, and a stray `position:relative` in the
// theme drops the whole stack into normal flow. That happened once; this is so
// it cannot happen quietly again.

import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const read = (p) => readFileSync(resolve("web/static/css", p), "utf8");
const app = read("app.css");
const paper = read("paper.css");
const html = readFileSync(resolve("web/static/index.html"), "utf8");

let failures = 0;
const check = (name, ok, detail = "") => {
  if (ok) console.log(`  ok    ${name}`);
  else { failures += 1; console.log(`  FAIL  ${name}${detail ? ` — ${detail}` : ""}`); }
};

/** Every rule as {selectors, declarations}, ignoring at-rule wrappers. */
function rules(css) {
  const out = [];
  const body = css.replace(/\/\*[\s\S]*?\*\//g, "");
  for (const m of body.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const selector = m[1].trim();
    if (selector.startsWith("@") || !selector) continue;
    out.push({
      selectors: selector.split(",").map((s) => s.trim()).filter(Boolean),
      decls: m[2],
      inReducedMotion: /prefers-reduced-motion[\s\S]*$/.test(body.slice(0, m.index))
        && body.slice(0, m.index).lastIndexOf("prefers-reduced-motion")
           > body.slice(0, m.index).lastIndexOf("}\n}"),
    });
  }
  return out;
}

const appRules = rules(app);
const paperRules = rules(paper);

check("app.css braces balance", (app.match(/{/g) || []).length === (app.match(/}/g) || []).length);
check("paper.css braces balance",
  (paper.match(/{/g) || []).length === (paper.match(/}/g) || []).length);

// --------------------------------------------------------------- layout
// Which selectors does app.css take out of normal flow?
// `position`, the property — not background-position, which is a different
// thing entirely and lives all over the theme.
const POSITION = /(?:^|[;{\s])position\s*:\s*([a-z]+)/;

const positioned = new Map();
for (const rule of appRules) {
  const m = rule.decls.match(POSITION);
  if (!m || !["absolute", "fixed"].includes(m[1])) continue;
  for (const s of rule.selectors) positioned.set(s, m[1]);
}
check("app.css positions things absolutely", positioned.size > 0, `${positioned.size} selectors`);

const clobbered = [];
for (const rule of paperRules) {
  if (!POSITION.test(rule.decls)) continue;
  for (const s of rule.selectors) {
    if (positioned.has(s)) clobbered.push(`${s} (app.css: ${positioned.get(s)})`);
  }
}
check("paper.css re-positions nothing app.css placed", clobbered.length === 0, clobbered.join(", "));

// The two that actually broke, named outright so the check reads as the bug.
for (const sel of [".dcard", ".face"]) {
  const bad = paperRules.some((r) => r.selectors.includes(sel) && POSITION.test(r.decls));
  check(`${sel} keeps the position app.css gave it`, !bad);
}

// --------------------------------------------------------------- tokens
const defined = new Set();
for (const css of [app, paper]) {
  for (const m of css.matchAll(/(--[a-z0-9-]+)\s*:/g)) defined.add(m[1]);
}
const used = new Set();
for (const css of [app, paper]) {
  for (const m of css.matchAll(/var\((--[a-z0-9-]+)/g)) used.add(m[1]);
}
// These are written at runtime, not in a stylesheet: --n is the stagger index
// set inline on each card, --rx/--ry are the tilt angles tilt.js writes.
const RUNTIME = new Set(["--n", "--rx", "--ry"]);
const undef = [...used].filter((t) => !defined.has(t) && !RUNTIME.has(t));
check("every token used is defined, or written at runtime", undef.length === 0, undef.join(", "));

// --------------------------------------------------------------- theme
for (const [token, what] of [["--hand", "display hand"], ["--hand-body", "body hand"]]) {
  const stack = paper.match(new RegExp(`${token}:([^;]+);`, "s"));
  check(`the ${what} is defined`, !!stack);
  if (!stack) continue;
  check(`the ${what} ends in a generic family`,
    /cursive\s*$/.test(stack[1].trim()), stack[1].trim().split(",").pop().trim());
  check(`the ${what} offers a face that ships with the OS`,
    /Ink Free|Segoe Print|Segoe Script|Bradley Hand|Chalkboard|Comic Sans/.test(stack[1]));
}
check("the body is set in a hand", /body[^{]*\{[^}]*font-family:var\(--hand-body\)/.test(paper));
check("the hand is served from the app itself, not a font service",
  /@font-face\{font-family:"Shantell Sans"[^}]*url\("\/static\/fonts\//.test(paper) && !/fonts\.googleapis/.test(html));

const palettes = (paper.match(/--page\s*:/g) || []).length;
check("light, system-dark and forced-dark palettes are all defined", palettes === 3,
  `${palettes} found`);

// Machine output is the one thing a hand must not touch.
check("code and console stay monospaced",
  /(^|\n)code,kbd,pre[^{]*\{[^}]*font-family:ui-monospace/.test(paper));
check("the crumple is a lit turbulence, not flat noise",
  /--crumple:[\s\S]{0,700}?feDiffuseLighting/.test(paper));
check("the desk and the sheets are both crumpled",
  /body\{[\s\S]{0,400}?var\(--crumple\)/.test(paper)
  && /\.card,\.b,\.tile[\s\S]{0,700}?var\(--crumple\)/.test(paper));
check("motion is behind a reduced-motion guard", paper.includes("prefers-reduced-motion"));

console.log(failures ? `\n${failures} theme check(s) failed.` : "\nThe theme sits where it should.");
process.exitCode = failures ? 1 : 0;
