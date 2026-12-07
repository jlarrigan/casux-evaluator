// Starting the long steps and watching them run. casux.py already prints one
// line per conversation, so the console is simply its stdout, streamed.

import { api } from "../api.js";
import { empty, esc, plural, toast, when } from "../ui.js";

const STEPS = [
  ["ping", "Ping", "Two turns, to prove the bot answers and remembers turn 1."],
  ["plan", "Plan", "Validate scenarios.json against the quotas and cut batches."],
  ["check-briefs", "Check briefs", "List the facts each brief needs that the prompt lacks."],
  ["simulate", "Simulate", "Play every unfinished conversation, in parallel."],
  ["judge", "Judge", "Score every finished conversation that has no sheet."],
  ["aggregate", "Aggregate", "Compute the scorecard, intervals and comparison."],
  ["report", "Report", "Validate the analysis and render the report and plan."],
];

/** The button row shown on a run page. */
export function runBar(runId, detail) {
  const manual = ((detail.config || {}).target || {}).adapter === "manual";
  const buttons = STEPS.map(([key, label, title]) => {
    const off = manual && (key === "ping" || key === "simulate");
    return `<button data-job="${key}" data-parallel="4" title="${esc(off
      ? "Not available on a manual-adapter run: you fetch each reply yourself." : title)}"
      ${off ? "disabled" : ""}>${esc(label)}</button>`;
  }).join("");
  return `<div class="runbar">${buttons}
    <span class="spacer"></span>
    <a class="btn ghost" href="#/run/${esc(runId)}/jobs">Job output</a></div>
    <p class="muted small" style="margin:8px 0 0">Simulate and judge call models and cost money.
      They run in the background; you can leave the page.</p>`;
}

function classify(line) {
  if (/FAILED|TARGET ERROR|^error:|Traceback/.test(line)) return "bad";
  if (/WARNING|warning:/.test(line)) return "warn";
  if (/\bdone\b|\bsaved\b|PASS\b|Wrote /.test(line)) return "ok";
  if (/^\s{2}/.test(line)) return "dim2";
  return "";
}

function jobRow(job, selected, runId) {
  const mark = { running: "●", done: "✓", failed: "✕", stopped: "■" }[job.status] || "·";
  const colour = { running: "var(--accent)", done: "var(--up)", failed: "var(--down)" }[job.status] || "var(--ink2)";
  return `<tr class="click ${selected === job.id ? "on" : ""}" data-job-id="${esc(job.id)}">
    <td style="color:${colour};width:18px">${mark}</td>
    <td><a href="${runId ? `#/run/${esc(runId)}/jobs?job=${esc(job.id)}` : `#/jobs?job=${esc(job.id)}`}"><b>${esc(job.command)}</b></a>${job.run_id ? `<div class="muted small">${esc(job.run_id)}</div>` : ""}</td>
    <td class="small">${esc(job.status)}${job.code !== null && job.code !== 0 ? ` (${job.code})` : ""}</td>
    <td class="small muted">${when(job.started)}</td>
  </tr>`;
}

export async function render(target, { runId }) {
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  let selected = params.get("job");
  let source = null;

  const { jobs } = await api.jobs(runId);
  if (!selected) {
    const live = jobs.find((job) => job.status === "running") || jobs[0];
    selected = live ? live.id : null;
  }

  target.innerHTML = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">${runId ? esc(runId) : "All runs"}</div>
        <h1>Jobs</h1>
        <p class="muted" style="margin:0">${plural(jobs.length, "job")} in this server session.
          Output is the harness's own, streamed as it is printed.</p>
      </div>
      <div class="spacer"></div>
      ${runId ? `<a class="btn" href="#/run/${esc(runId)}">Back to the run</a>` : ""}
    </div>
    <div class="split" style="margin-top:20px">
      <div>
        <div class="row" style="justify-content:space-between;margin-bottom:8px">
          <h2 class="as-h3" id="title">${selected ? "Output" : "No job selected"}</h2>
          <button id="stop" class="tiny" hidden>Stop</button>
        </div>
        <div class="console" id="console">${selected ? "Connecting…" : "Start a step from a run page."}</div>
      </div>
      <div>
        <h2 class="as-h3" style="margin-bottom:8px">History</h2>
        <div class="card" style="padding:14px 16px">
          ${jobs.length ? `<table><tbody>${jobs.map((job) => jobRow(job, selected, runId)).join("")}</tbody></table>`
            : empty("Nothing has run yet", "Open a run and start a step.")}
        </div>
      </div>
    </div>`;

  const consoleNode = target.querySelector("#console");
  const stopButton = target.querySelector("#stop");

  target.querySelectorAll("tr[data-job-id]").forEach((row) => {
    row.addEventListener("click", () => {
      location.hash = runId
        ? `#/run/${runId}/jobs?job=${row.dataset.jobId}`
        : `#/jobs?job=${row.dataset.jobId}`;
    });
  });

  function append(line) {
    const atBottom = consoleNode.scrollHeight - consoleNode.scrollTop - consoleNode.clientHeight < 40;
    const span = document.createElement("span");
    span.className = classify(line);
    span.textContent = line + "\n";
    consoleNode.appendChild(span);
    if (atBottom) consoleNode.scrollTop = consoleNode.scrollHeight;
  }

  if (selected) {
    const job = await api.job(selected);
    target.querySelector("#title").textContent = `${job.command} · ${job.status}`;
    consoleNode.textContent = "";
    job.lines.forEach(append);

    if (job.status === "running") {
      stopButton.hidden = false;
      stopButton.addEventListener("click", async () => {
        stopButton.disabled = true;
        try { await api.stopJob(job.id); } catch (error) { toast(error.message, "bad"); }
      });
      source = api.streamJob(job.id, {
        onLine: append,
        onEnd: (status) => {
          stopButton.hidden = true;
          target.querySelector("#title").textContent = `${job.command} · ${status}`;
          append(`\n— ${status} —`);
          toast(`${job.command}: ${status}`, status === "done" ? "good" : "bad");
        },
      });
    }
  }

  // Cleanup: the router calls this before drawing the next view.
  return () => { if (source) source.close(); };
}
