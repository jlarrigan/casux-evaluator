// Shared vocabulary: the nine dimensions, the four buckets, and the small
// components the views build pages out of. Names, order, thresholds and the
// colour ramp follow casux.py and render.py.

export const DIMENSIONS = [
  ["proficiency", "Proficiency", "functional"],
  ["practicality", "Practicality Perception", "functional"],
  ["robustness", "Robustness", "functional"],
  ["ease_of_use", "Ease of Use", "functional"],
  ["humanness", "Humanness", "social"],
  ["sentiment", "Sentiment", "social"],
  ["etiquette", "Etiquette & Mannerism", "social"],
  ["personality", "Personality", "social"],
  ["anthropomorphism", "Anthropomorphism", "social"],
];
export const DIM_NAME = Object.fromEntries(DIMENSIONS.map(([k, n]) => [k, n]));

export const BUCKETS = [
  ["happy_path", "Happy path"],
  ["pivot", "Pivot"],
  ["edge_case", "Edge case"],
  ["emotional", "Emotional"],
];
export const BUCKET_NAME = Object.fromEntries(BUCKETS);

const RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
  "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"];

export const STATUS = {
  PASS: ["good", "✓", "Pass"],
  "NEEDS WORK": ["warn", "▲", "Needs work"],
  FAIL: ["crit", "✕", "Fail"],
  "NOT OBSERVED": ["none", "–", "Not observed"],
};
export const FIX_STATUS = {
  proposed: ["none", "○", "Proposed"],
  applied: ["good", "✓", "Applied"],
  declined: ["crit", "✕", "Declined"],
  deferred: ["warn", "▲", "Deferred"],
};

// --------------------------------------------------------------- helpers

export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

export const fmt = (x, digits = 2) =>
  x === null || x === undefined || Number.isNaN(x) ? "–" : Number(x).toFixed(digits);

export const signed = (x) =>
  x === null || x === undefined ? "–" : (x >= 0 ? "+" : "−") + Math.abs(x).toFixed(2);

export function shortDate(iso) {
  if (!iso) return "–";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "2-digit" });
}

export function when(iso) {
  if (!iso) return "–";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function plural(n, one, many) {
  return `${n} ${n === 1 ? one : many || one + "s"}`;
}

// --------------------------------------------------------------- components

export function pill(status, table = STATUS) {
  const [cls, glyph, label] = table[status] || table.proposed || ["none", "–", status || "–"];
  return `<span class="pill ${cls}"><i>${glyph}</i>${esc(label)}</span>`;
}

/** A 1-to-5 bar with its confidence interval and the 4.0 pass threshold. */
export function meter(mean, ci) {
  if (mean === null || mean === undefined) return '<span class="muted small">not observed</span>';
  const pos = (v) => `${Math.max(0, Math.min(100, ((v - 1) / 4) * 100))}%`;
  const band = ci && ci.length === 2 && ci[0] !== null
    ? `<span class="ci" style="left:${pos(ci[0])};right:${100 - parseFloat(pos(ci[1]))}%"></span>` : "";
  return `<span class="meter"><span class="fill" style="width:${pos(mean)}"></span>${band}
    <span class="thr" title="Passes at 4.00"></span></span>`;
}

/** One cell of the dimension-by-bucket heatmap. */
export function heatCell(value, tip) {
  if (value === null || value === undefined) return '<span class="cell na">–</span>';
  const index = Math.max(0, Math.min(RAMP.length - 1, Math.round(((value - 1) / 4) * (RAMP.length - 1))));
  const ink = index >= 6 ? "#fff" : "#0b0b0b";
  const below = value < 4 ? " data-below" : "";
  return `<span class="cell" style="background:${RAMP[index]};color:${ink};--v:${((value - 1) / 4).toFixed(3)}"${below}${
    tip ? ` title="${esc(tip)}"` : ""}>${fmt(value)}</span>`;
}

export function delta(value, verdict) {
  if (value === null || value === undefined) return '<span class="flat">–</span>';
  // A change the harness calls noise is shown in neutral ink, never red or green.
  const cls = verdict === "likely real" ? (value > 0 ? "up" : "down") : "flat";
  const mark = verdict === "likely real" ? "" : ' <span class="muted small">ns</span>';
  return `<span class="${cls}">${signed(value)}</span>${mark}`;
}

/** A sparkline of one dimension across a series of runs. */
export function spark(values, { width = 132, height = 34 } = {}) {
  const points = values.filter((v) => v !== null && v !== undefined);
  if (points.length < 2) return `<svg width="${width}" height="${height}"></svg>`;
  const x = (i) => (i / (values.length - 1)) * (width - 4) + 2;
  const y = (v) => height - 3 - ((v - 1) / 4) * (height - 6);
  let path = "";
  values.forEach((v, i) => {
    if (v === null || v === undefined) return;
    path += `${path ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
  });
  const last = values[values.length - 1];
  const dot = last === null || last === undefined ? ""
    : `<circle cx="${x(values.length - 1).toFixed(1)}" cy="${y(last).toFixed(1)}" r="2.6" fill="var(--accent)"/>`;
  return `<svg width="${width}" height="${height}" aria-hidden="true">
    <line x1="2" y1="${y(4).toFixed(1)}" x2="${width - 2}" y2="${y(4).toFixed(1)}"
      stroke="var(--grid)" stroke-dasharray="2 3"/>
    <path d="${path}" fill="none" stroke="var(--accent)" stroke-width="1.6"
      stroke-linejoin="round" stroke-linecap="round"/>${dot}</svg>`;
}

export function metaRow(pairs) {
  const cells = pairs.filter(([, v]) => v !== null && v !== undefined && v !== "")
    .map(([k, v]) => `<span>${esc(k)} <b>${esc(v)}</b></span>`).join("");
  return `<div class="meta">${cells}</div>`;
}

export function empty(title, body) {
  return `<div class="empty"><h3>${esc(title)}</h3><p>${body || ""}</p></div>`;
}

export function errorCard(message) {
  return `<div class="err">${esc(message)}</div>`;
}

// --------------------------------------------------------------- toast

let toastTimer = null;
export function toast(message, kind = "") {
  const node = document.getElementById("toast");
  node.className = `toast ${kind}`;
  node.textContent = message;
  node.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { node.hidden = true; }, kind === "bad" ? 7000 : 3500);
}
