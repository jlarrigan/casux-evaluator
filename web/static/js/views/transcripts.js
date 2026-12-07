// The conversation beside the scores that were given for it, with every quoted
// turn marked. This is the one view the exported report.html cannot give you.

import { api } from "../api.js";
import {
  BUCKET_NAME, DIMENSIONS, DIM_NAME, empty, esc, fmt, plural, toast,
} from "../ui.js";
import { dimensionIcon } from "./icons.js";

// --------------------------------------------------------------- quotes

/** Normalise like casux.py squash(), keeping a map back to the original text. */
function normalise(text) {
  let norm = "";
  const map = [];
  let lastWasSpace = true;
  for (let i = 0; i < text.length; i += 1) {
    let ch = text[i];
    if (ch === "’" || ch === "‘") ch = "'";
    else if (ch === "“" || ch === "”") ch = '"';
    if (/\s/.test(ch)) {
      if (lastWasSpace) continue;
      ch = " ";
      lastWasSpace = true;
    } else {
      lastWasSpace = false;
    }
    norm += ch;
    map.push(i);
  }
  while (norm.endsWith(" ")) { norm = norm.slice(0, -1); map.pop(); }
  return { norm, map };
}

/** Ranges of `text` covered by each quote. An ellipsis may skip text, as in the harness. */
export function quoteRanges(text, quotes) {
  const { norm, map } = normalise(text);
  const lower = norm.toLowerCase();
  const ranges = [];
  for (const quote of quotes) {
    const pieces = normalise(quote).norm.split(/\s*(?:\.\.\.|…)\s*/).filter(Boolean);
    let cursor = 0;
    for (const piece of pieces) {
      const at = lower.indexOf(piece.toLowerCase(), cursor);
      if (at < 0) break;
      ranges.push([map[at], map[at + piece.length - 1] + 1]);
      cursor = at + piece.length;
    }
  }
  return ranges.sort((a, b) => a[0] - b[0]);
}

export function highlight(text, quotes) {
  const ranges = quoteRanges(text, quotes);
  if (!ranges.length) return esc(text);
  const merged = [];
  for (const range of ranges) {
    const last = merged[merged.length - 1];
    if (last && range[0] <= last[1]) last[1] = Math.max(last[1], range[1]);
    else merged.push([...range]);
  }
  let html = "";
  let at = 0;
  for (const [start, end] of merged) {
    html += esc(text.slice(at, start)) + `<mark>${esc(text.slice(start, end))}</mark>`;
    at = end;
  }
  return html + esc(text.slice(at));
}

// --------------------------------------------------------------- list

async function renderList(target, runId) {
  const [{ transcripts }, detail] = await Promise.all([api.transcripts(runId), api.run(runId)]);
  const cfg = detail.config || {};

  if (!transcripts.length) {
    target.innerHTML = `<h1>Transcripts</h1>${empty("No scenarios yet",
      `This run has no <code>scenarios.json</code>. <a href="#/run/${esc(runId)}/scenarios">Write one</a>.`)}`;
    return;
  }

  const rows = transcripts.map((row) => {
    const state = !row.turns ? '<span class="muted">not started</span>'
      : row.complete ? `${row.turns} turns`
        : `<span class="down">${row.turns} turns, unfinished</span>`;
    const judged = row.scored_by.length === row.judges.length
      ? row.scored_by.join(" ")
      : `<span class="muted">${row.scored_by.join(" ") || "–"}</span>`;
    return `<tr class="click" data-sid="${esc(row.id)}">
      <td><a href="#/run/${esc(runId)}/transcripts/${esc(row.id)}"><b>${esc(row.id)}</b></a></td>
      <td><span class="tag">${esc(BUCKET_NAME[row.bucket] || row.bucket || "")}</span></td>
      <td>${esc(row.title)}</td>
      <td class="small">${state}</td>
      <td class="small">${judged}</td>
      <td class="num"><b>${row.mean === null ? "–" : fmt(row.mean)}</b></td>
    </tr>`;
  }).join("");

  const complete = transcripts.filter((t) => t.complete).length;
  const scored = transcripts.filter((t) => t.scored_by.length === t.judges.length).length;

  target.innerHTML = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">${esc(cfg.name || "")}${cfg.label ? ` · ${esc(cfg.label)}` : ""}</div>
        <h1>Transcripts</h1>
        <p class="muted" style="margin:0">${plural(transcripts.length, "conversation")} ·
          ${complete} recorded · ${scored} fully scored</p>
      </div>
      <div class="spacer"></div>
      <a class="btn" href="#/run/${esc(runId)}">Back to the run</a>
    </div>
    <div class="card" style="margin-top:18px;padding-top:14px">
      <table><thead><tr>
        <th>Id</th><th>Type</th><th>Scenario</th><th>Recorded</th><th>Judged by</th>
        <th class="num">Mean</th>
      </tr></thead><tbody>${rows}</tbody></table>
    </div>`;

  target.querySelectorAll("tr[data-sid]").forEach((row) => {
    row.addEventListener("click", () => {
      location.hash = `#/run/${runId}/transcripts/${row.dataset.sid}`;
    });
  });
}

// --------------------------------------------------------------- one conversation

/** What the person who held this conversation said about it afterwards. */
function responseCard(response, instrument) {
  if (!response) return "";
  const items = response.items || {};
  const dims = DIMENSIONS.map(([key, name]) => {
    const asked = (instrument || {})[key] || [];
    const answered = asked.filter((i) => items[i.id] !== null && items[i.id] !== undefined);
    const mean = (response.scores || {})[key];
    const detail = asked.map((i) => {
      const value = items[i.id];
      return `${value === null || value === undefined ? "–" : value}  ${i.text}`;
    }).join("\n");
    return `<div class="scorerow" title="${esc(detail)}">
      <span class="nm">${dimensionIcon(key, "dicon xs")}${esc(name)}${answered.length < asked.length
        ? ` <span class="muted small">· ${answered.length}/${asked.length}</span>` : ""}</span>
      <span class="sr-only">${esc(detail)}</span>
      <span class="vals"><span class="v">${mean === null || mean === undefined
        ? "–" : Number(mean).toFixed(1)}</span></span>
    </div>`;
  }).join("");

  return `<div class="card" style="border-color:var(--accent)">
    <div class="eyebrow" style="margin-bottom:8px">The user's own questionnaire · CASUX</div>
    ${dims}
    ${response.comment ? `<div class="quote" style="margin-top:12px;border-color:var(--accent)">
      <span>${esc(response.comment)}</span>
      <span class="who">${response.would_use_again === true ? "Would use it again"
        : response.would_use_again === false ? "Would not use it again" : ""}</span></div>` : ""}
    <p class="muted small" style="margin:10px 0 0">Answered by the simulated user straight after the
      conversation, in character. Hover a dimension for the individual items. This is a self-report, not
      a judgement of the transcript.</p>
  </div>`;
}

function briefCard(scenario) {
  const persona = scenario.persona || {};
  const beats = (scenario.beats || []).map((beat) =>
    `<li><b>Turn ${esc(beat.turn)}</b> · ${esc(beat.type)}: ${esc(beat.what)}</li>`).join("");
  const hidden = (scenario.hidden_constraints || []).map((c) => `<li>${esc(c)}</li>`).join("");
  const gaps = (scenario.prompt_gaps || []).map((g) => `<li>${esc(g)}</li>`).join("");
  const respondent = Object.entries(scenario.respondent || {})
    .map(([key, value]) => `<span class="tag">${esc(value)}</span>`).join(" ");
  return `<div class="card">
    <div class="eyebrow" style="margin-bottom:6px">The brief · the bot never saw this</div>
    <h2 class="as-h3">${esc(scenario.title || scenario.id)}</h2>
    ${respondent ? `<div class="chips" style="margin:9px 0 10px">${respondent}</div>` : ""}
    <p class="small muted" style="margin:8px 0 10px">
      <b>${esc(persona.who || "")}</b><br>
      ${esc(persona.tone || "")}${persona.patience ? ` · patience: ${esc(persona.patience)}` : ""}
      ${persona.writing_style ? ` · ${esc(persona.writing_style)}` : ""}</p>
    <div class="small"><b>Goal.</b> ${esc(scenario.goal || "")}</div>
    ${hidden ? `<div class="small" style="margin-top:8px"><b>Held back until it matters</b>
      <ul style="margin:4px 0 0;padding-left:18px">${hidden}</ul></div>` : ""}
    ${beats ? `<div class="small" style="margin-top:8px"><b>Beats</b>
      <ul style="margin:4px 0 0;padding-left:18px">${beats}</ul></div>` : ""}
    ${scenario.success_looks_like ? `<div class="small" style="margin-top:8px">
      <b>Success looks like.</b> ${esc(scenario.success_looks_like)}</div>` : ""}
    ${gaps ? `<div class="small" style="margin-top:8px"><b>Facts the prompt does not give</b>
      <ul style="margin:4px 0 0;padding-left:18px">${gaps}</ul></div>` : ""}
  </div>`;
}

function scoresCard(sheets, evidence) {
  if (!sheets.length) {
    return `<div class="card">${empty("Not scored yet", "No judge has filed a sheet for this conversation.")}</div>`;
  }
  const twoJudges = sheets.length > 1;
  const rows = DIMENSIONS.map(([key, name]) => {
    const values = sheets.map((sheet) => (sheet.scores || {})[key]);
    const numbers = values.filter((v) => typeof v === "number");
    const gap = numbers.length === 2 && Math.abs(numbers[0] - numbers[1]) >= 2;
    const cells = values.map((value) =>
      `<span class="v${gap ? " gap" : ""}">${value === null || value === undefined ? "–" : value}</span>`).join("");
    const why = sheets.map((sheet) =>
      `${twoJudges ? `${sheet.judge}: ` : ""}${(sheet.rationale || {})[key] || ""}`).join("\n\n");
    const count = evidence.filter((item) => item.dimension === key).length;
    return `<button type="button" class="scorerow ${twoJudges ? "split2" : ""}" data-dim="${esc(key)}"
      title="${esc(why)}" aria-describedby="why-${esc(key)}">
      <span class="nm">${dimensionIcon(key, "dicon xs")}${esc(name)}${count ? ` <span class="muted small">· ${count}q</span>` : ""}</span>
      <span class="vals">${cells}</span>
      <span class="sr-only" id="why-${esc(key)}">${esc(why)}</span>
    </button>`;
  }).join("");

  const summaries = sheets.map((sheet) => `<div class="small" style="margin-top:10px">
    ${twoJudges ? `<b>Judge ${esc(sheet.judge)}.</b> ` : ""}${esc(sheet.summary || "")}
    ${sheet.judged_by ? `<div class="muted" style="margin-top:3px">scored by ${esc(sheet.judged_by)}</div>` : ""}
  </div>`).join("");

  return `<div class="card">
    <div class="eyebrow" style="margin-bottom:8px">Scores${twoJudges
      ? ` · ${sheets.map((s) => s.judge).join(" and ")}` : ""}</div>
    ${rows}
    <p class="muted small" style="margin:12px 0 0">Hover a dimension for the judge's reason.
      A red outline marks a two-point disagreement. Click to jump to the turns it quoted.</p>
    ${summaries}
  </div>`;
}

async function renderOne(target, runId, scenarioId) {
  const data = await api.transcript(runId, scenarioId);
  const { scenario, transcript, sheets, evidence, response, instrument } = data;

  if (!transcript || !transcript.turns || !transcript.turns.length) {
    target.innerHTML = `<h1>${esc(scenarioId)}</h1>
      ${empty("Nothing recorded yet", "This conversation has not been simulated.")}
      <p><a href="#/run/${esc(runId)}/transcripts">Back to the list</a></p>`;
    return;
  }

  const byTurn = new Map();
  for (const item of evidence) {
    const key = `${item.turn}:${item.speaker || "bot"}`;
    if (!byTurn.has(key)) byTurn.set(key, []);
    byTurn.get(key).push(item);
  }

  const turns = transcript.turns.map((turn) => {
    const number = Number(turn.turn);
    const userCited = byTurn.get(`${number}:user`) || [];
    const botCited = byTurn.get(`${number}:bot`) || [];
    const notes = [...userCited, ...botCited].map((item) =>
      `<div class="small muted" style="margin-top:6px">
        <b>${esc(DIM_NAME[item.dimension] || item.dimension)}</b>${item.judge ? ` · judge ${esc(item.judge)}` : ""}
        ${item.note ? ` · ${esc(item.note)}` : ""}</div>`).join("");
    return `<div class="turn ${botCited.length ? "cited" : ""}" id="turn-${number}"
      data-dims="${esc([...userCited, ...botCited].map((i) => i.dimension).join(" "))}">
      <div class="who">Turn ${number} · user</div>
      <div class="bubble user">${highlight(turn.user, userCited.map((i) => i.quote))}</div>
      <div class="who" style="margin-top:10px">bot${turn.latency_ms
        ? ` · ${(Number(turn.latency_ms) / 1000).toFixed(1)}s` : ""}</div>
      <div class="bubble bot">${highlight(turn.assistant, botCited.map((i) => i.quote))}</div>
      ${notes}
    </div>`;
  }).join("");

  target.innerHTML = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">
          <a href="#/run/${esc(runId)}/transcripts">Transcripts</a> ·
          <span class="tag">${esc(BUCKET_NAME[scenario.bucket] || scenario.bucket || "")}</span>
        </div>
        <h1>${esc(scenario.id)} · ${esc(scenario.title || "")}</h1>
        <p class="muted small" style="margin:0">${plural(transcript.turns.length, "turn")}
          ${transcript.complete ? "" : " · <b>unfinished</b>"}
          ${scenario.planned_turns ? ` · ${scenario.planned_turns} planned` : ""}</p>
      </div>
      <div class="spacer"></div>
      <div class="row">
        <button id="prev" class="tiny">← Prev</button>
        <button id="next" class="tiny">Next →</button>
        <a class="btn" href="#/run/${esc(runId)}">The run</a>
      </div>
    </div>

    ${transcript.note && transcript.note !== "none" ? `<div class="card" style="margin-top:16px">
      <div class="eyebrow" style="margin-bottom:4px">Where it departed from the brief</div>
      <p class="small" style="margin:0">${esc(transcript.note)}</p></div>` : ""}

    <div class="split" style="margin-top:18px">
      <div class="card">${turns}</div>
      <div class="sticky judgecol">
        ${responseCard(response, instrument)}
        ${scoresCard(sheets, evidence)}
        ${briefCard(scenario)}
      </div>
    </div>`;

  // Clicking a dimension jumps to the first turn a judge quoted for it.
  target.querySelectorAll(".scorerow[data-dim]").forEach((row) => {
    row.addEventListener("click", () => {
      const dim = row.dataset.dim;
      const hit = [...target.querySelectorAll(".turn")].find((node) =>
        (node.dataset.dims || "").split(" ").includes(dim));
      if (hit) hit.scrollIntoView({ behavior: "smooth", block: "center" });
      else toast(`No quoted turn for ${DIM_NAME[dim] || dim} in this conversation.`);
    });
  });

  // Prev / next through the run, so a reviewer can walk the whole set.
  const { transcripts } = await api.transcripts(runId);
  const ids = transcripts.map((row) => row.id);
  const at = ids.indexOf(scenarioId);
  const go = (index) => {
    if (index < 0 || index >= ids.length) return;
    location.hash = `#/run/${runId}/transcripts/${ids[index]}`;
  };
  const prev = target.querySelector("#prev");
  const next = target.querySelector("#next");
  prev.disabled = at <= 0;
  next.disabled = at < 0 || at >= ids.length - 1;
  prev.addEventListener("click", () => go(at - 1));
  next.addEventListener("click", () => go(at + 1));

  const onKey = (event) => {
    if (event.target.matches("input, textarea")) return;
    if (event.key === "ArrowLeft") go(at - 1);
    if (event.key === "ArrowRight") go(at + 1);
  };
  document.addEventListener("keydown", onKey);
  return () => document.removeEventListener("keydown", onKey);
}

export async function render(target, { runId, scenarioId }) {
  return scenarioId ? renderOne(target, runId, scenarioId) : renderList(target, runId);
}
