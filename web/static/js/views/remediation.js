// The remediation plan, and the one thing on this site that writes a decision
// back: casux.py decide. The fixes stay proposals until the user says otherwise.

import { api } from "../api.js";
import {
  DIM_NAME, FIX_STATUS, empty, esc, fmt, pill, plural, toast,
} from "../ui.js";

const FIX_TYPES = {
  prompt_diff: "Prompt diff",
  prompt_addition: "Prompt addition",
  few_shot: "Few-shot example",
  guardrail: "Guardrail rule",
};

/** A unified-diff-ish block: the +/- lines the plan uses are tinted. */
function codeBlock(text, isDiff) {
  if (!text) return "";
  if (!isDiff) return `<pre class="code">${esc(text)}</pre>`;
  const lines = String(text).split("\n").map((line) => {
    if (line.startsWith("+")) return `<span class="add">${esc(line)}</span>`;
    if (line.startsWith("-")) return `<span class="del">${esc(line)}</span>`;
    return esc(line);
  }).join("\n");
  return `<pre class="code">${lines}</pre>`;
}

function fixCard(fix, summary) {
  const dims = (fix.dimensions || []).map((key) => {
    const score = summary ? (summary.dimensions[key] || {}).mean : null;
    return `<span class="tag">${esc(DIM_NAME[key] || key)}${score !== null && score !== undefined
      ? ` ${fmt(score)}` : ""}</span>`;
  }).join(" ");

  const buttons = ["applied", "declined", "deferred", "proposed"].map((status) =>
    `<button class="tiny" data-fix="${esc(fix.id)}" data-status="${status}"
      ${fix.status === status ? "disabled" : ""}>${esc(FIX_STATUS[status][2])}</button>`).join("");

  return `<div class="card" id="fix-${esc(fix.id)}">
    <div class="row" style="align-items:flex-start">
      <div style="flex:1;min-width:0">
        <div class="eyebrow" style="margin-bottom:4px">${esc(fix.id)} ·
          ${esc(FIX_TYPES[fix.fix_type] || fix.fix_type || "")}</div>
        <h2 class="as-h3">${esc(fix.title)}</h2>
        <div class="row" style="margin-top:7px">${dims}</div>
      </div>
      <div style="text-align:right">
        ${pill(fix.status || "proposed", FIX_STATUS)}
        ${fix.decided ? `<div class="muted small" style="margin-top:4px">${esc(fix.decided)}</div>` : ""}
      </div>
    </div>

    <div class="small" style="margin-top:14px"><b>Root cause.</b> ${esc(fix.root_cause || "")}</div>
    ${fix.cause_quote ? `<blockquote style="margin-top:10px"><q>${esc(fix.cause_quote)}</q>
      <span class="src">from the prompt or a transcript</span></blockquote>` : ""}

    <div class="eyebrow" style="margin:16px 0 6px">The fix</div>
    ${codeBlock(fix.fix, fix.fix_type === "prompt_diff")}

    ${fix.watch_for ? `<div class="small" style="margin-top:12px"><b>Watch for.</b> ${esc(fix.watch_for)}</div>` : ""}
    ${fix.verify_with ? `<div class="small" style="margin-top:6px"><b>Verify with.</b> ${esc(fix.verify_with)}</div>` : ""}
    ${fix.note ? `<div class="small muted" style="margin-top:10px">Note: ${esc(fix.note)}</div>` : ""}

    <div class="row" style="margin-top:16px">
      <span class="muted small" style="margin-right:4px">Mark as</span>${buttons}
      <span class="spacer"></span>
      <input type="text" class="notefield" data-fix="${esc(fix.id)}" placeholder="note (optional)"
        style="max-width:260px;font-size:12.5px;padding:5px 9px">
    </div>
  </div>`;
}

export async function render(target, { runId }) {
  const detail = await api.run(runId);
  const plan = detail.remediation;
  const summary = detail.summary;
  const cfg = detail.config || {};

  if (!plan || !(plan.fixes || []).length) {
    target.innerHTML = `<h1>Remediation</h1>
      ${empty("No plan for this run",
        "A plan is written when a dimension scores below 4.00 and remediation is on for the run.")}
      <p><a href="#/run/${esc(runId)}">Back to the run</a></p>`;
    return;
  }

  const counts = {};
  for (const fix of plan.fixes) counts[fix.status || "proposed"] = (counts[fix.status || "proposed"] || 0) + 1;

  const draw = () => {
    target.innerHTML = `
      <div class="pagehead">
        <div>
          <div class="eyebrow">${esc(cfg.name || "")}${cfg.label ? ` · ${esc(cfg.label)}` : ""}</div>
          <h1>Remediation plan</h1>
          <p class="muted" style="margin:0">${plural(plan.fixes.length, "fix")} ·
            ${Object.entries(counts).map(([k, v]) => `${v} ${k}`).join(", ")}</p>
        </div>
        <div class="spacer"></div>
        <div class="row">
          ${detail.files["proposed_system_prompt.md"]
            ? `<a class="btn" href="${api.fileUrl(runId, "proposed_system_prompt.md")}" target="_blank"
                 rel="noopener">Proposed prompt</a>` : ""}
          ${detail.files["remediation.html"]
            ? `<a class="btn" href="${api.fileUrl(runId, "remediation.html")}" target="_blank"
                 rel="noopener">Stored plan</a>` : ""}
          <a class="btn" href="#/run/${esc(runId)}">The run</a>
        </div>
      </div>

      ${plan.summary ? `<div class="card" style="margin-top:18px">
        <p style="margin:0">${esc(plan.summary)}</p></div>` : ""}

      <div style="margin-top:12px">${plan.fixes.map((fix) => fixCard(fix, summary)).join("")}</div>

      <p class="muted small" style="margin-top:26px">These are proposals. Nothing here edits your prompt:
        applying a fix is your decision, and recording it is what lets a later run say the fix moved a score.</p>`;

    target.querySelectorAll("button[data-fix]").forEach((button) => {
      button.addEventListener("click", async () => {
        const fixId = button.dataset.fix;
        const status = button.dataset.status;
        const field = target.querySelector(`.notefield[data-fix="${fixId}"]`);
        const note = field ? field.value.trim() : "";
        target.querySelectorAll(`button[data-fix="${fixId}"]`).forEach((b) => { b.disabled = true; });
        try {
          await api.decide(runId, fixId, status, note || undefined);
          const fix = plan.fixes.find((f) => f.id === fixId);
          counts[fix.status || "proposed"] -= 1;
          fix.status = status;
          if (note) fix.note = note;
          counts[status] = (counts[status] || 0) + 1;
          toast(`${fixId} marked ${status}.`, "good");
          draw();
          const card = document.getElementById(`fix-${fixId}`);
          if (card) card.scrollIntoView({ block: "center" });
        } catch (error) {
          toast(error.message, "bad");
          draw();
        }
      });
    });
  };

  draw();
}
