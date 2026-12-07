// One run: where it is in the pipeline, the scorecard, and the diagnosis.
// Every number here was computed by casux.py aggregate and is only being drawn.

import { api } from "../api.js";
import {
  BUCKETS, BUCKET_NAME, DIMENSIONS, DIM_NAME, delta, empty, esc, fmt, heatCell,
  meter, metaRow, pill, plural, signed, toast, when,
} from "../ui.js";
import { runBar } from "./jobs.js";
import { dimensionIcon } from "./icons.js";

// --------------------------------------------------------------- pipeline

function steps(detail, transcripts) {
  const total = detail.scenario_count;
  const recorded = transcripts.filter((t) => t.complete).length;
  const scored = transcripts.filter((t) => t.scored_by.length === t.judges.length).length;
  const planned = total > 0;
  const state = (done, active) => (done ? "done" : active ? "now" : "wait");

  const cells = [
    ["Scenarios", planned ? `${total} written` : "none yet", state(planned, !planned)],
    ["Simulated", total ? `${recorded}/${total}` : "–",
      state(total && recorded === total, planned && recorded < total)],
    ["Judged", total ? `${scored}/${total}` : "–",
      state(total && scored === total, recorded > 0 && scored < total)],
    ["Aggregated", detail.summary ? "done" : "not yet",
      state(!!detail.summary, scored > 0 && !detail.summary)],
    ["Report", detail.files["report.html"] ? "written" : "not yet",
      state(detail.files["report.html"], !!detail.summary && !detail.files["report.html"])],
  ];
  return `<div class="steps">${cells.map(([n, s, cls]) =>
    `<div class="step ${cls}"><div class="n">${esc(n)}</div><div class="s">${esc(s)}</div></div>`).join("")}</div>`;
}

// --------------------------------------------------------------- scorecard

function scorecard(summary) {
  const dims = summary.dimensions;
  const hasBase = !!summary.baseline;
  const hasSelf = !!summary.self_report;
  const columns = 6 + (hasBase ? 1 : 0) + (hasSelf ? 1 : 0);
  let rows = "";
  let group = null;
  for (const [key, name, grp] of DIMENSIONS) {
    const d = dims[key];
    if (!d) continue;
    if (grp !== group) {
      group = grp;
      rows += `<tr class="grp"><td colspan="${columns}">${grp === "functional"
        ? "Functional" : "Social"}</td></tr>`;
    }
    const base = d.baseline;
    const self = d.self_report;
    rows += `<tr class="sc">
      <td class="name">${dimensionIcon(key, "dicon xs")}${esc(name)}</td>
      <td class="m" style="width:170px">${meter(d.mean, d.ci)}</td>
      <td class="num"><b>${fmt(d.mean)}</b></td>
      ${hasSelf ? `<td class="num" title="What the simulated users said about their own experience">${
        self ? fmt(self.mean) : "–"}</td>` : ""}
      <td class="num small muted ci">${d.ci ? `${fmt(d.ci[0])}–${fmt(d.ci[1])}` : ""}</td>
      ${hasBase ? `<td class="num">${delta(base && base.delta, base && base.verdict)}</td>` : ""}
      <td class="low small">${esc(d.lowest_label || "")}</td>
      <td>${pill(d.status)}</td>
    </tr>`;
  }
  return `<table>
    <thead><tr>
      <th>Dimension</th><th class="m"></th>
      <th class="num">${hasSelf ? "Judge" : "Mean"}</th>
      ${hasSelf ? '<th class="num">Users</th>' : ""}
      <th class="num ci">95% CI</th>
      ${hasBase ? '<th class="num">vs baseline</th>' : ""}
      <th class="low">Weakest bucket</th><th>Status</th>
    </tr></thead>
    <tbody>${rows}</tbody></table>`;
}

/** The CASUX measure beside the observer's, and where they part company. */
function measuresBlock(summary) {
  const self = summary.self_report;
  if (!self) return "";
  const comparison = summary.self_vs_judge;
  const rows = DIMENSIONS.map(([key, name]) => {
    const d = summary.dimensions[key] || {};
    const s = (d.self_report || {}).mean;
    const j = d.mean;
    const pair = comparison && comparison.by_dimension[key];
    const width = (v) => `${Math.max(0, Math.min(100, ((v - 1) / 4) * 100))}%`;
    return `<tr>
      <td class="name">${dimensionIcon(key, "dicon xs")}${esc(name)}</td>
      <td style="width:160px"><span class="twobar">
        ${s !== undefined && s !== null ? `<span class="s" style="width:${width(s)}"></span>` : ""}
        ${j !== undefined && j !== null ? `<span class="j" style="width:${width(j)}"></span>` : ""}
      </span></td>
      <td class="num">${fmt(s)}</td>
      <td class="num muted">${fmt(j)}</td>
      <td class="num">${pair && pair.delta !== undefined
        ? `<span class="${Math.abs(pair.delta) >= 0.5 ? (pair.delta > 0 ? "up" : "down") : "flat"}">${
          signed(pair.delta)}</span>` : "–"}</td>
    </tr>`;
  }).join("");

  const o = comparison && comparison.overall;
  const apart = (comparison && comparison.disagreements) || [];
  return `<h2>Two measurements</h2>
    <div class="card">
      <div class="measures">
        <div class="measure self">
          <div class="k">Self-report · the CASUX measure</div>
          <div class="v">${fmt(self.overall_mean)}</div>
          <div class="d">${plural(self.responses, "simulated user")} answered the items about
            their own conversation${self.would_use_again !== null && self.would_use_again !== undefined
              ? ` · ${Math.round(self.would_use_again * 100)}% would use it again` : ""}</div>
        </div>
        <div class="measure">
          <div class="k">Observer · judge on the transcript</div>
          <div class="v">${fmt(summary.overall_mean)}</div>
          <div class="d">${plural(summary.judges, "judge")} scoring against written anchors,
            having taken no part in the conversation</div>
        </div>
      </div>
      <p class="muted small" style="margin:14px 0 6px">
        ${o ? `Users rated it <b>${Math.abs(o.bias).toFixed(2)} ${o.bias >= 0 ? "higher" : "lower"}</b>
          than the judge on average, and the two were within one point
          ${Math.round(o.within_one * 100)}% of the time.` : ""}
        Neither is the correction of the other: a self-report says how the experience felt, an observer's
        score says what the transcript shows.</p>
      <table style="margin-top:10px">
        <thead><tr><th>Dimension</th><th><span class="small" style="color:var(--accent)">▬ users</span>
          <span class="small muted">▬ judge</span></th>
          <th class="num">Users</th><th class="num">Judge</th><th class="num">Gap</th></tr></thead>
        <tbody>${rows}</tbody></table>
      ${apart.length ? `<p class="muted small" style="margin:14px 0 0">
        ${plural(apart.length, "conversation")} where the two differed by two points or more — usually
        the interesting ones: ${apart.slice(0, 6).map((d) =>
          `<a href="#/run/${esc(summary.run_id)}/transcripts/${esc(d.scenario_id)}">${esc(d.scenario_id)}
           <span class="muted">(${esc(DIM_NAME[d.dimension] || d.dimension)} ${signed(d.delta)})</span></a>`
        ).join(", ")}.</p>` : ""}
    </div>`;
}

/** What the bot is like for different kinds of people. */
function segmentBlock(summary) {
  const segments = summary.by_segment;
  if (!segments || !Object.keys(segments).length) return "";
  // Where self-reports exist they lead: the judge reads the same replies for
  // everyone, so a segment difference lives in what the people said.
  const hasSelf = Object.values(segments).some((f) => f.self_spread !== null
    && f.self_spread !== undefined);
  const pick = (row) => (hasSelf && row.self ? row.self : row);

  const blocks = Object.entries(segments).map(([key, facet]) => {
    const values = Object.entries(facet.values)
      .filter(([, row]) => pick(row).overall !== null && pick(row).overall !== undefined)
      .sort((a, b) => pick(b[1]).overall - pick(a[1]).overall);
    if (values.length < 2) return "";
    const head = DIMENSIONS.map(([, name]) =>
      `<th class="small" style="writing-mode:vertical-rl;text-orientation:mixed;height:96px;padding-bottom:4px">${esc(name)}</th>`).join("");
    const rows = values.map(([value, row]) => {
      const source = pick(row);
      return `<tr>
        <td class="name small">${esc(value)} <span class="muted">(${row.n})</span></td>
        <td class="num"><b>${fmt(source.overall)}</b></td>
        ${hasSelf ? `<td class="num muted small">${fmt(row.overall)}</td>` : ""}
        ${hasSelf && row.self && row.self.would_use_again !== null
          && row.self.would_use_again !== undefined
          ? `<td class="num small">${Math.round(row.self.would_use_again * 100)}%</td>` : hasSelf ? "<td></td>" : ""}
        ${DIMENSIONS.map(([dim]) => {
          const cell = source.dimensions[dim];
          return `<td>${heatCell(cell ? cell.mean : null,
            cell ? `${esc(value)} · ${plural(cell.n, "conversation")}` : "")}</td>`;
        }).join("")}
      </tr>`;
    }).join("");
    const spread = hasSelf && facet.self_spread !== null && facet.self_spread !== undefined
      ? facet.self_spread : facet.spread;
    return `<div style="margin-top:18px">
      <div class="row" style="justify-content:space-between;align-items:baseline">
        <b>${esc(facet.name)}</b>
        <span class="muted small">spread ${fmt(spread)}</span>
      </div>
      <table class="heat" style="margin-top:8px;table-layout:auto">
        <thead><tr><th style="width:22%"></th>
          <th class="num">${hasSelf ? "Users" : "Overall"}</th>
          ${hasSelf ? '<th class="num">Judge</th><th class="num">Again</th>' : ""}
          ${head}</tr></thead>
        <tbody>${rows}</tbody></table>
    </div>`;
  }).join("");

  const spreadOf = (f) => (hasSelf && f.self_spread !== null && f.self_spread !== undefined
    ? f.self_spread : f.spread) || 0;
  const widest = Object.values(segments).sort((a, b) => spreadOf(b) - spreadOf(a))[0];
  return `<h2>Who it works for</h2>
    <div class="card">
      <p class="muted small" style="margin-top:0">The same bot is not the same experience for everyone it
        serves. ${widest && spreadOf(widest) >= 0.5
          ? `Ratings move <b>${fmt(spreadOf(widest))}</b> across ${esc(widest.name.toLowerCase())}, wider than
             most prompt changes shift them.`
          : "No group in this panel had a markedly different experience from another."}
        ${hasSelf ? "The leading column is what each group said about its own experience; the judge, reading "
          + "the transcripts, often sees far less difference between them." : ""}</p>
      ${blocks}
    </div>`;
}

/** What respondents said in their own words. */
function commentsBlock(summary, runId) {
  const comments = (summary.self_report || {}).comments || [];
  if (!comments.length) return "";
  const shown = comments.filter((c) => (c.comment || "").trim()).slice(0, 10);
  if (!shown.length) return "";
  return `<h2>In their own words</h2>
    <div class="card">
      ${shown.map((c) => {
        const who = Object.entries(c.respondent || {})
          .filter(([k]) => k !== "industry").map(([, v]) => v).slice(0, 4).join(" · ");
        return `<div class="quote"><span>${esc(c.comment)}</span>
          <span class="who"><a href="#/run/${esc(runId)}/transcripts/${esc(c.scenario_id)}">${esc(c.scenario_id)}</a>
          ${who ? ` · ${esc(who)}` : ""}</span></div>`;
      }).join("")}
      ${comments.length > shown.length
        ? `<p class="muted small" style="margin:10px 0 0">${comments.length - shown.length} more in
           <code>summary.json</code>.</p>` : ""}
    </div>`;
}

function heatmap(summary) {
  const head = BUCKETS.map(([, name]) => `<th>${esc(name)}</th>`).join("");
  const rows = DIMENSIONS.map(([key, name]) => {
    const d = summary.dimensions[key];
    if (!d) return "";
    const cells = BUCKETS.map(([bucket]) => {
      const entry = (d.by_bucket || {})[bucket];
      return `<td>${heatCell(entry ? entry.mean : null,
        entry ? `${name} · ${BUCKET_NAME[bucket]} · ${plural(entry.n, "conversation")}` : "")}</td>`;
    }).join("");
    return `<tr><td class="name">${esc(name)}</td>${cells}</tr>`;
  }).join("");
  return `<table class="heat"><thead><tr><th>Dimension</th>${head}</tr></thead><tbody>${rows}</tbody></table>`;
}

// --------------------------------------------------------------- diagnosis

function diagnosisBlock(detail) {
  const diag = detail.diagnosis;
  if (!diag) {
    return `<div class="card">${empty("No diagnosis yet",
      "Claude writes <code>diagnosis.json</code> from <code>summary.json</code>, then <code>report</code> renders it. Ask Claude in a session with the skill, or run the report step once the file exists.")}</div>`;
  }
  const dims = DIMENSIONS.map(([key, name]) => {
    const entry = (diag.dimensions || {})[key];
    if (!entry) return "";
    const score = (detail.summary && detail.summary.dimensions[key]) || {};
    const quotes = (entry.evidence || []).map((item) => `<blockquote>
      <q>${esc(item.quote)}</q>
      <span class="src">
        <a href="#/run/${esc(detail.run_id)}/transcripts/${esc(item.scenario_id)}"><b>${esc(item.scenario_id)}</b></a>
        · turn ${esc(item.turn)}${item.shows ? ` · ${esc(item.shows)}` : ""}</span>
    </blockquote>`).join("");
    return `<div class="dim">
      <header>
        ${dimensionIcon(key)}
        <h3>${esc(name)}</h3>
        <span class="score">${fmt(score.mean)}</span>
        ${pill(score.status || "NOT OBSERVED")}
        ${score.baseline ? `<span class="tag">vs baseline ${signed(score.baseline.delta)} · ${esc(score.baseline.verdict)}</span>` : ""}
      </header>
      <p class="why">${esc(entry.why)}</p>
      ${quotes}
    </div>`;
  }).join("");

  return `<div class="card">
    ${diag.headline ? `<p class="lede" style="margin-top:0;font-size:16px">${esc(diag.headline)}</p>` : ""}
    ${dims}
  </div>`;
}

// --------------------------------------------------------------- extras

function repetitionBlock(summary) {
  const rep = summary.repetition;
  if (!rep || !rep.replies) return "";
  const list = (title, items) => {
    if (!items || !items.length) return "";
    const rows = items.slice(0, 5).map((item) => `<tr>
      <td class="small">${esc(item.text)}</td>
      <td class="num small">${item.replies}</td>
      <td class="num small muted">${Math.round((item.replies / rep.replies) * 100)}%</td>
    </tr>`).join("");
    return `<div><div class="eyebrow" style="margin-top:14px">${esc(title)}</div>
      <table><tbody>${rows}</tbody></table></div>`;
  };
  return `<h2>Repeated phrasing</h2>
    <div class="card">
      <p class="muted small" style="margin-top:0">A judge reads one conversation at a time and cannot see
        a phrase the bot uses in all of them. Counted across ${plural(rep.replies, "reply", "replies")}
        in ${plural(rep.conversations, "conversation")}.</p>
      ${list("Openings", rep.openers)}
      ${list("Closings", rep.closers)}
      ${list("Sentences", rep.sentences)}
    </div>`;
}

function gapsBlock(summary, runId) {
  const gaps = summary.prompt_gaps;
  if (!gaps || !Object.keys(gaps).length) return "";
  const rows = Object.entries(gaps)
    .sort((a, b) => b[1].length - a[1].length).slice(0, 12)
    .map(([fact, ids]) => `<tr>
      <td>${esc(fact)}</td>
      <td class="num small">${ids.length}</td>
      <td class="small muted">${ids.slice(0, 6).map((id) =>
        `<a href="#/run/${esc(runId)}/transcripts/${esc(id)}">${esc(id)}</a>`).join(" ")}${ids.length > 6 ? " …" : ""}</td>
    </tr>`).join("");
  return `<h2>Facts the prompt does not give</h2>
    <div class="card">
      <p class="muted small" style="margin-top:0">Recorded by <code>check-briefs</code> before simulating.
        A bot that honestly says it does not know is limited by its prompt, not its wording.</p>
      <table><thead><tr><th>Missing fact</th><th class="num">Conversations</th><th>Where</th></tr></thead>
        <tbody>${rows}</tbody></table>
    </div>`;
}

function agreementBlock(summary) {
  const agree = summary.agreement;
  if (!agree) return "";
  const o = agree.overall;
  const rows = DIMENSIONS.map(([key, name]) => {
    const d = (agree.by_dimension || {})[key];
    if (!d) return "";
    return `<tr><td>${esc(name)}</td>
      <td class="num small">${Math.round(d.exact * 100)}%</td>
      <td class="num small">${Math.round(d.within_one * 100)}%</td>
      <td class="num small">${fmt(d.weighted_kappa)}</td></tr>`;
  }).join("");
  return `<h2>How far the two judges agreed</h2>
    <div class="card">
      <p class="muted small" style="margin-top:0">Judges ${agree.judges.join(" and ")} scored
        ${plural(agree.conversations, "conversation")} independently. Agreement shows the rubric is applied
        consistently; it is not a measure of accuracy.</p>
      ${metaRow([["Same score", `${Math.round(o.exact * 100)}%`],
        ["Within one point", `${Math.round(o.within_one * 100)}%`],
        ["Weighted kappa", fmt(o.weighted_kappa)],
        ["Judge bias", signed(o.bias)]])}
      <table style="margin-top:14px"><thead><tr><th>Dimension</th><th class="num">Same</th>
        <th class="num">Within 1</th><th class="num">Kappa</th></tr></thead><tbody>${rows}</tbody></table>
    </div>`;
}

function usageBlock(usage) {
  if (!usage || !usage.length) return "";
  const rows = usage.map((step) => `<tr>
    <td><b>${esc(step.step)}</b></td>
    <td class="small muted">${esc(step.by || "")}</td>
    <td class="num small">${step.items}</td>
    <td class="num small">${step.wall_seconds}s</td>
    <td class="num small">${step.calls}</td>
    <td class="num small">${((step.input_tokens + step.output_tokens) / 1e6).toFixed(2)}M</td>
    <td class="num small">${step.cost_usd_reported ? `$${step.cost_usd_reported.toFixed(2)}` : "–"}</td>
  </tr>`).join("");
  return `<h2>What the run cost</h2><div class="card"><table>
    <thead><tr><th>Step</th><th>By</th><th class="num">Items</th><th class="num">Wall</th>
      <th class="num">Calls</th><th class="num">Tokens</th><th class="num">Reported</th></tr></thead>
    <tbody>${rows}</tbody></table>
    <p class="muted small" style="margin:12px 0 0">Only steps the harness ran itself are logged here.
      Subagent work does not pass through <code>usage.json</code>.</p></div>`;
}

// --------------------------------------------------------------- the view

export async function render(target, { runId }) {
  const [detail, { transcripts }] = await Promise.all([api.run(runId), api.transcripts(runId)]);
  const cfg = detail.config || {};
  const summary = detail.summary;

  const header = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">${esc(cfg.name || "")}${cfg.label ? ` · ${esc(cfg.label)}` : ""}</div>
        <h1>${esc(cfg.label || cfg.name || runId)}</h1>
        <p class="muted" style="margin:0">${esc(cfg.domain || "")}</p>
        ${metaRow([
          ["Run", runId],
          ["Target", [cfg.target && cfg.target.adapter, cfg.target && cfg.target.model]
            .filter(Boolean).join(" · ")],
          ["Started", when(cfg.created)],
          ["Judges", cfg.judges],
          ["Measures", cfg.self_report === false ? "judge only" : "self-report + judge"],
          ["Industry", (cfg.audience || {}).industry],
          ["Panel", Object.keys(cfg.audience || {}).filter((k) => !k.startsWith("_")
            && k !== "industry").length || null],
          ["Scoring", cfg.scoring === "items" ? "by indicator" : "by dimension"],
          ["Prompt", summary && summary.prompt_sha],
          ["Scenarios", summary && summary.scenario_sha],
          ["Skill", cfg.skill_version],
        ])}
      </div>
      <div class="spacer"></div>
      <div class="row">
        <a class="btn" href="#/run/${esc(runId)}/transcripts">Transcripts</a>
        <a class="btn" href="#/run/${esc(runId)}/scenarios">Scenarios</a>
        ${detail.remediation ? `<a class="btn" href="#/run/${esc(runId)}/remediation">Remediation</a>` : ""}
        ${detail.files["report.html"]
          ? `<a class="btn primary" href="${api.fileUrl(runId, "report.html")}" target="_blank" rel="noopener">Open report</a>`
          : ""}
      </div>
    </div>
    ${steps(detail, transcripts)}
    ${runBar(runId, detail)}`;

  if (!summary) {
    target.innerHTML = `${header}
      <h2>Not scored yet</h2>
      <div class="card">${empty("No scorecard",
        "Finish simulating and judging, then run <b>aggregate</b>. The buttons above start each step and stream its output.")}</div>`;
    wire(target, runId);
    return;
  }

  const base = summary.baseline;
  const self = summary.self_report;
  const tiles = `<div class="tiles">
    <div class="tile hero"><div class="k">${self ? "Judge" : "Overall"}</div>
      <div class="v">${fmt(summary.overall_mean)}<small> / 5</small></div>
      <div class="d">${base ? `${signed(base.overall_delta)} vs ${esc(base.label)}` : "no baseline"}</div></div>
    ${self
      ? `<div class="tile"><div class="k">Users said</div><div class="v">${fmt(self.overall_mean)}</div>
          <div class="d">${plural(self.responses, "questionnaire")}</div></div>`
      : `<div class="tile"><div class="k">Functional</div><div class="v">${fmt(summary.functional_mean)}</div>
          <div class="d">right, useful, robust, easy</div></div>`}
    <div class="tile"><div class="k">${self ? "Functional / social" : "Social"}</div>
      <div class="v">${self ? `${fmt(summary.functional_mean)}` : fmt(summary.social_mean)}${
        self ? ` <small>/ ${fmt(summary.social_mean)}</small>` : ""}</div>
      <div class="d">${self ? "judge, by group" : "human, warm, mannered"}</div></div>
    <div class="tile"><div class="k">Coverage</div>
      <div class="v">${summary.coverage.scored}<small> / ${summary.coverage.planned}</small></div>
      <div class="d">${plural(summary.judges, "judge")} · median reply
        ${summary.bot_reply_words.median ?? "–"} words</div></div>
  </div>`;

  const below = DIMENSIONS.filter(([k]) => {
    const d = summary.dimensions[k];
    return d && d.mean !== null && d.mean !== undefined && d.mean < 4;
  }).map(([, name]) => name);

  target.innerHTML = `${header}
    ${tiles}
    <h2>Scorecard</h2>
    <div class="card">
      ${scorecard(summary)}
      <p class="muted small" style="margin:14px 0 0">Passes at 4.00, needs work from 3.00, fails below.
        ${base ? `Compared with <b>${esc(base.label)}</b> on ${plural(base.matched, "shared scenario")}; changes
        the paired interval cannot separate from zero are marked <b>ns</b> and shown in neutral ink.` : ""}
        ${below.length ? `Below 4.00: <b>${below.map(esc).join(", ")}</b>.` : "Every dimension passes."}</p>
    </div>

    ${measuresBlock(summary)}

    <h2>Score by scenario type</h2>
    <div class="card">${heatmap(summary)}</div>

    ${segmentBlock(summary)}

    <h2>Diagnosis</h2>
    ${diagnosisBlock(detail)}

    ${commentsBlock(summary, runId)}

    ${repetitionBlock(summary)}
    ${gapsBlock(summary, runId)}
    ${agreementBlock(summary)}

    ${summary.method_notes && summary.method_notes.length ? `<h2>How to read this</h2>
      <div class="card"><ul class="muted small" style="margin:0;padding-left:18px;line-height:1.7">
        ${summary.method_notes.map((note) => `<li>${esc(note)}</li>`).join("")}</ul></div>` : ""}

    ${usageBlock(summary.usage)}

    <p class="muted small" style="margin-top:28px">
      Simulated users and a language-model judge stand in for people. These scores find failure patterns and
      compare versions of one bot; they are not a measurement of what real users would report.</p>`;

  wire(target, runId);
}

function wire(target, runId) {
  target.querySelectorAll("[data-job]").forEach((button) => {
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        const job = await api.startJob(button.dataset.job, runId, {
          parallel: Number(button.dataset.parallel || 4),
        });
        location.hash = `#/run/${runId}/jobs?job=${job.id}`;
      } catch (error) {
        toast(error.message, "bad");
        button.disabled = false;
      }
    });
  });
}
