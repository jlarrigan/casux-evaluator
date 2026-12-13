// Read and edit scenarios.json. The server writes the file and then runs
// `plan`, which is the only thing that decides whether a set is valid; when it
// refuses, the previous file is put back and its complaint is shown verbatim.

import { api } from "../api.js";
import { BUCKETS, BUCKET_NAME, esc, plural, toast } from "../ui.js";

function quotaBar(scenarios) {
  const total = scenarios.length || 1;
  const cells = BUCKETS.map(([key, name]) => {
    const count = scenarios.filter((s) => s.bucket === key).length;
    const share = Math.round((count / total) * 100);
    const target = { happy_path: 30, pivot: 25, edge_case: 25, emotional: 20 }[key];
    const off = Math.abs(share - target) > 6;
    return `<div class="step ${off ? "wait" : "done"}">
      <div class="n">${esc(name)}</div>
      <div class="s">${count} <span class="muted" style="font-weight:400">· ${share}%</span></div>
      <div class="n" style="font-weight:400">target ${target}%</div>
    </div>`;
  }).join("");
  return `<div class="steps">${cells}</div>`;
}

export async function render(target, { runId }) {
  const [{ scenarios }, detail] = await Promise.all([api.scenarios(runId), api.run(runId)]);
  const cfg = detail.config || {};
  const quotas = cfg.quotas || {};

  target.innerHTML = `
    <div class="pagehead">
      <div>
        <div class="eyebrow">${esc(cfg.name || "")}${cfg.label ? ` · ${esc(cfg.label)}` : ""}</div>
        <h1>Scenarios</h1>
        <p class="muted" style="margin:0">${plural(scenarios.length, "scenario")} ·
          planned sample ${cfg.sample_size ?? "–"} · quotas
          ${Object.entries(quotas).map(([k, v]) => `${BUCKET_NAME[k] || k} ${v}`).join(", ")}</p>
      </div>
      <div class="spacer"></div>
      <div class="row">
        <button id="validate">Validate</button>
        <button id="save" class="primary">Save and plan</button>
        <a class="btn" href="#/run/${esc(runId)}">The run</a>
      </div>
    </div>

    ${scenarios.length ? quotaBar(scenarios) : ""}

    <div class="card" style="margin-top:16px">
      <label for="json">scenarios.json</label>
      <textarea id="json" rows="26" spellcheck="false">${esc(
        JSON.stringify(scenarios, null, 2))}</textarea>
      <p class="muted small" style="margin:10px 0 0">
        Exactly ${cfg.sample_size ?? "N"} scenarios, 5 to 8 planned turns each, pivots landing on turn 3 or 4,
        and the bucket quotas above. Writing these is Claude's job in a skill session; this editor is for
        fixing one by hand. The file is only replaced if <code>plan</code> accepts it.</p>
    </div>

    <div id="result" style="margin-top:14px"></div>`;

  const field = target.querySelector("#json");
  const result = target.querySelector("#result");

  const parse = () => {
    try {
      const parsed = JSON.parse(field.value);
      if (!Array.isArray(parsed)) throw new Error("The file must be a JSON array of scenarios.");
      return parsed;
    } catch (error) {
      result.innerHTML = `<div class="err">${esc(error.message)}</div>`;
      return null;
    }
  };

  target.querySelector("#validate").addEventListener("click", () => {
    const parsed = parse();
    if (!parsed) return;
    result.innerHTML = `<div class="card small">Valid JSON · ${plural(parsed.length, "scenario")}.
      Save to have <code>plan</code> check the quotas and turn counts.</div>`;
  });

  target.querySelector("#save").addEventListener("click", async (event) => {
    const parsed = parse();
    if (!parsed) return;
    event.target.disabled = true;
    event.target.textContent = "Saving…";
    try {
      const outcome = await api.saveScenarios(runId, parsed);
      const ok = outcome.code === 0;
      result.innerHTML = ok
        ? `<div class="card"><div class="eyebrow" style="margin-bottom:6px">plan accepted it</div>
            <pre class="code">${esc(outcome.stdout || "")}</pre></div>`
        : `<div class="err"><b>plan rejected it${outcome.restored
            ? ", so the previous scenarios.json was put back" : ""}:</b>\n\n${esc(
              outcome.stderr || outcome.stdout || "")}</div>`;
      toast(ok ? "Scenarios saved." : "plan rejected the set.", ok ? "good" : "bad");
    } catch (error) {
      result.innerHTML = `<div class="err">${esc(error.message)}</div>`;
      toast(error.message, "bad");
    } finally {
      event.target.disabled = false;
      event.target.textContent = "Save and plan";
    }
  });
}
