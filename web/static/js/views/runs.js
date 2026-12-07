// Every run in the folder, grouped into series by bot name.
//
// Laid out as an uneven bento rather than a grid of identical cards: two
// columns, three rows, with the proportions changing row to row so the eye is
// told what matters. The headline score is big, the nine dimensions are a dense
// list rather than nine tiles, and the runs themselves sit beside them.

import { api } from "../api.js";
import {
  DIMENSIONS, delta, empty, esc, fmt, pill, plural, shortDate, signed, spark, toast,
} from "../ui.js";
import { dimensionIcon } from "./icons.js";

const statusOf = (mean) =>
  mean === null || mean === undefined ? "NOT OBSERVED"
    : mean >= 4 ? "PASS" : mean >= 3 ? "NEEDS WORK" : "FAIL";

/** A 1-to-5 bar, small enough to sit in a dense list. */
function bar(mean) {
  if (mean === null || mean === undefined) return '<span class="dbar"></span>';
  const width = Math.max(0, Math.min(100, ((mean - 1) / 4) * 100));
  const cls = mean >= 4 ? "good" : mean >= 3 ? "warn" : "crit";
  return `<span class="dbar"><span class="fill ${cls}" style="width:${width}%"></span>
    <span class="mark"></span></span>`;
}

// --------------------------------------------------------------- the cells

function headline(series, latest, runs) {
  const overalls = runs.map((r) => r.overall);
  const previous = runs.length > 1 ? runs[runs.length - 2] : null;
  const move = previous ? latest.overall - previous.overall : null;
  return `<section class="b b-hero" data-run="${esc(latest.run_id)}">
    <div class="b-top">
      <div>
        <div class="eyebrow" style="margin:0 0 4px">${esc(series.name)}</div>
        <h2 class="b-h"><a href="#/run/${esc(latest.run_id)}">${esc(latest.label || latest.run_id)}</a></h2>
      </div>
      ${pill(statusOf(latest.overall))}
    </div>
    <div class="hero-num">
      <b>${fmt(latest.overall)}</b><span>/ 5</span>
      ${move !== null ? `<em class="${Math.abs(move) < 0.01 ? "flat"
        : move > 0 ? "up" : "down"}">${signed(move)}<span> on the run before</span></em>` : ""}
    </div>
    <div class="hero-spark">${spark(overalls, { width: 320, height: 54 })}</div>
    <div class="b-foot">${plural(runs.length, "run")} · ${esc(latest.target || "")}
      · ${shortDate(latest.created)}</div>
  </section>`;
}

function split(latest) {
  const parts = [
    ["Functional", latest.functional, "right, useful, robust, easy"],
    ["Social", latest.social, "human, warm, mannered"],
  ];
  return `<section class="b b-split">
    <div class="b-label">The two halves</div>
    ${parts.map(([name, mean, note]) => `<div class="split-row">
      <div class="split-top"><b>${esc(name)}</b><span>${fmt(mean)}</span></div>
      ${bar(mean)}
      <small>${esc(note)}</small>
    </div>`).join("")}
    <div class="b-foot">${latest.scored} of ${latest.planned} scored ·
      ${plural(latest.judges || 1, "judge")}${latest.judge_kappa !== null
        && latest.judge_kappa !== undefined ? ` · κ ${fmt(latest.judge_kappa)}` : ""}</div>
  </section>`;
}

function dimensions(latest) {
  let group = null;
  const rows = DIMENSIONS.map(([key, name, grp]) => {
    const d = latest.dims[key] || {};
    const head = grp !== group ? (group = grp,
      `<div class="dim-group">${grp === "functional" ? "Functional" : "Social"}</div>`) : "";
    return `${head}<div class="dim-row">
      <span class="dn">${dimensionIcon(key, "dicon xs")}${esc(name)}</span>
      ${bar(d.mean)}
      <span class="dv">${fmt(d.mean)}</span>
      <span class="dd">${d.delta === null || d.delta === undefined
        ? "" : delta(d.delta, d.verdict)}</span>
    </div>`;
  }).join("");
  return `<section class="b b-dims">
    <div class="b-label">The nine dimensions${latest.baseline
      ? ` · <span class="muted">change against ${esc(latest.baseline)}</span>` : ""}</div>
    ${rows}
  </section>`;
}

function runsList(runs) {
  const rows = runs.slice().reverse().map((run) => {
    const flags = [
      run.repeat_of ? "repeat" : "",
      run.blind_rejudged ? "blind re-judged" : "",
      run.scoring === "items" ? "by indicator" : "",
    ].filter(Boolean).map((f) => `<i>${esc(f)}</i>`).join("");
    return `<button type="button" class="run-row" data-run="${esc(run.run_id)}">
      <span class="rl"><b>${esc(run.label || run.run_id)}</b>${flags}
        <small>${shortDate(run.created)} · ${run.scored}/${run.planned}</small></span>
      <span class="ro">${fmt(run.overall)}</span>
      <span class="rd">${run.baseline_overall !== null && run.baseline_overall !== undefined
        ? signed(run.overall - run.baseline_overall) : ""}</span>
    </button>`;
  }).join("");
  return `<section class="b b-runs">
    <div class="b-label">${plural(runs.length, "run")}, newest first</div>
    <div class="run-list">${rows}</div>
  </section>`;
}

function weakest(latest) {
  const below = DIMENSIONS
    .map(([key, name]) => ({ name, ...(latest.dims[key] || {}) }))
    .filter((d) => d.mean !== null && d.mean !== undefined && d.mean < 4)
    .sort((a, b) => a.mean - b.mean);
  return `<section class="b b-weak">
    <div class="b-label">${below.length ? "Below the line" : "Nothing below the line"}</div>
    ${below.length
      ? below.slice(0, 4).map((d) => `<div class="weak-row">
          <span>${esc(d.name)}</span><b>${fmt(d.mean)}</b>${pill(statusOf(d.mean))}</div>`).join("")
      : `<p class="muted small" style="margin:0">Every dimension is at 4.00 or above. Harder
         scenarios would give the weaker ones room to move.</p>`}
  </section>`;
}

function actions(latest) {
  const fixes = Object.entries(latest.fixes || {});
  const applied = (latest.applied_from_baseline || []);
  return `<section class="b b-act">
    <div class="b-label">Latest run</div>
    ${fixes.length ? `<div class="fix-counts">${fixes.map(([status, n]) =>
      `<span class="tag">${n} ${esc(status)}</span>`).join("")}</div>` : ""}
    ${applied.length ? `<p class="muted small" style="margin:0 0 10px">Carried in from the baseline:
      ${applied.map((f) => esc(f.title)).join(", ")}.</p>` : ""}
    <div class="act-links">
      <a class="btn" href="#/run/${esc(latest.run_id)}">Open the run</a>
      <a class="btn" href="#/run/${esc(latest.run_id)}/transcripts">Transcripts</a>
      ${latest.has_report ? `<a class="btn" href="${api.fileUrl(latest.run_id, "report.html")}"
        target="_blank" rel="noopener">Report</a>` : ""}
      ${latest.has_remediation ? `<a class="btn" href="#/run/${esc(latest.run_id)}/remediation">Plan</a>`
        : ""}
    </div>
  </section>`;
}

function seriesBlock(series) {
  const runs = series.runs;
  const latest = runs[runs.length - 1];
  return `<div class="series">
    <div class="bento">
      ${headline(series, latest, runs)}
      ${split(latest)}
      ${dimensions(latest)}
      ${runsList(runs)}
      ${weakest(latest)}
      ${actions(latest)}
    </div>
  </div>`;
}

function unscoredBlock(rows) {
  if (!rows.length) return "";
  return `<section class="series">
    <h2>In progress</h2>
    <p class="muted small" style="margin:-6px 0 12px">Started but not yet aggregated, so they are not
      on the trends above.</p>
    <div class="prog">${rows.map((run) => `<button type="button" class="b prog-card"
        data-run="${esc(run.run_id)}">
      <div class="b-top"><b>${esc(run.name)}</b>${run.kind === "run" ? ""
        : `<span class="tag">${esc(run.kind)}</span>`}</div>
      <div class="muted small">${esc(run.label || "")} · ${shortDate(run.created)}</div>
      <div class="prog-nums">
        <span><b>${run.scenarios}</b>scenarios</span>
        <span><b>${run.complete}</b>recorded</span>
        <span><b>${run.scores}</b>scored</span>
      </div>
    </button>`).join("")}</div>
  </section>`;
}

// --------------------------------------------------------------- the view

export async function render(target, params) {
  const data = await api.runs();
  const series = data.series || [];
  const unscored = data.unscored || [];

  if (!series.length && !unscored.length) {
    target.innerHTML = `<h1>Runs</h1>
      ${empty("Nothing here yet",
        'This folder holds no CASUX runs. <a href="#/intro">Start one</a>, or point the server at a folder that has some: <code>python web/server.py --runs examples/casux-runs</code>.')}`;
    return;
  }

  target.innerHTML = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">Conversational UX</div>
        <h1>Runs</h1>
        <p class="muted" style="margin:0">${plural(series.length, "bot")} ·
          ${plural(series.reduce((n, s) => n + s.runs.length, 0), "scored run")}</p>
      </div>
      <div class="spacer"></div>
      <div class="row">
        <button id="refresh" class="ghost">Rebuild index</button>
        <a class="btn primary" href="#/intro">Start a study</a>
      </div>
    </div>
    ${series.map(seriesBlock).join("")}
    ${unscoredBlock(unscored)}`;

  target.querySelectorAll("[data-run]").forEach((node) => {
    node.addEventListener("click", (event) => {
      if (event.target.closest("a")) return;      // let the real links work
      location.hash = `#/run/${node.dataset.run}`;
    });
  });

  target.querySelector("#refresh").addEventListener("click", async (event) => {
    event.target.disabled = true;
    event.target.textContent = "Rebuilding…";
    try {
      await api.runs(true);
      toast("Index rebuilt.", "good");
      render(target, params);
    } catch (error) {
      toast(error.message, "bad");
      event.target.disabled = false;
      event.target.textContent = "Rebuild index";
    }
  });
}
