// Render every view against a live server and real runs, with a DOM stub.
// It does not check how the pages look; it checks that they build at all and
// that the markers that carry the meaning are present.
//
//     python web/server.py --runs examples/casux-runs --port 8777 &
//     node web/check_views.mjs http://127.0.0.1:8777

const base = process.argv[2] || "http://127.0.0.1:8777";

// --------------------------------------------------------------- DOM stub
const noNode = {
  addEventListener() {}, removeEventListener() {}, scrollIntoView() {},
  querySelectorAll: () => [], querySelector: () => noNode,
  appendChild() {}, insertAdjacentHTML() {}, remove() {}, focus() {},
  setAttribute() {}, closest: () => null,
  classList: { toggle() {}, add() {}, remove() {} },
  dataset: {}, style: {}, set innerHTML(v) {}, get innerHTML() { return ""; },
  set textContent(v) {}, get textContent() { return ""; },
  hidden: false, disabled: false, value: "", scrollTop: 0, scrollHeight: 0, clientHeight: 0,
};
globalThis.document = {
  getElementById: () => ({ ...noNode }),
  querySelectorAll: () => [],
  createElement: () => ({ ...noNode }),
  addEventListener() {}, removeEventListener() {},
  documentElement: { dataset: {} },
};
globalThis.location = { hash: "#/runs" };
globalThis.localStorage = { getItem: () => null, setItem() {} };
globalThis.matchMedia = () => ({ matches: false });
globalThis.EventSource = class { addEventListener() {} close() {} };
globalThis.setTimeout = globalThis.setTimeout;

const realFetch = globalThis.fetch;
globalThis.fetch = (path, options) =>
  realFetch(path.startsWith("http") ? path : base + path, options);

// --------------------------------------------------------------- harness
const target = {
  html: "",
  set innerHTML(value) { this.html = value; },
  get innerHTML() { return this.html; },
  querySelectorAll: () => [],
  querySelector: () => ({ ...noNode }),
};

let failures = 0;

/** A plain assertion, for things a marker list cannot express. */
function check(name, ok, detail = "") {
  if (ok) console.log(`  ok    ${name}`);
  else { failures += 1; console.log(`  FAIL  ${name}${detail ? ` — ${detail}` : ""}`); }
}

async function checkView(name, view, params, markers) {
  target.html = "";
  try {
    // The router cleans a view up before drawing the next one, so do the same:
    // a view that leaves a timer running would otherwise fire into a dead page.
    const cleanup = await view.render(target, params);
    if (typeof cleanup === "function") cleanup();
    const missing = markers.filter((marker) => !target.html.includes(marker));
    if (missing.length) {
      failures += 1;
      console.log(`  FAIL  ${name} — missing: ${missing.join(", ")}`);
    } else {
      console.log(`  ok    ${name} (${target.html.length.toLocaleString()} chars)`);
    }
  } catch (error) {
    failures += 1;
    console.log(`  FAIL  ${name} — threw: ${error.message}`);
  }
}

// --------------------------------------------------------------- run it
const runs = await (await globalThis.fetch("/api/runs")).json();
const runId = runs.series[0].runs.at(-1).run_id;
const scored = runs.series.flatMap((s) => s.runs).find((r) => r.has_report) || { run_id: runId };
const transcripts = await (await globalThis.fetch(`/api/runs/${scored.run_id}/transcripts`)).json();
const scenarioId = transcripts.transcripts.find((t) => t.complete).id;

console.log(`Rendering against ${base}, run ${scored.run_id}, scenario ${scenarioId}\n`);

await checkView("intro + builder", await import("./static/js/views/intro.js"), {},
  ["intro-left", "dimgrid", "class=\"flip\"", "class=\"chat\"", "id=\"chatlog\"",
    "id=\"chatask\"", "id=\"chatquick\"", "steps-pick",
    "data-step=\"bot\"", "data-step=\"audience\"", "data-step=\"study\"", "id=\"create\"",
    "class=\"dicon\""]);
check("every dimension card carries its own mark",
  (target.html.match(/class="dicon"/g) || []).length === 9,
  `${(target.html.match(/class="dicon"/g) || []).length} marks on 9 cards`);

await checkView("runs", await import("./static/js/views/runs.js"), {},
  ["Runs", "bento", "b-hero", "b-dims", "b-runs", "b-weak", "b-act", "data-run",
    "class=\"dicon xs\""]);
await checkView("run", await import("./static/js/views/run.js"), { runId: scored.run_id },
  ["Scorecard", "tiles", "heat", "Diagnosis", "meter"]);
await checkView("transcripts list", await import("./static/js/views/transcripts.js"), { runId: scored.run_id },
  ["Transcripts", "data-sid"]);
await checkView("transcript", await import("./static/js/views/transcripts.js"),
  { runId: scored.run_id, scenarioId }, ["bubble user", "bubble bot", "scorerow", "The brief"]);
// A run with no plan should render the empty state, not throw.
const detail = await (await globalThis.fetch(`/api/runs/${scored.run_id}`)).json();
await checkView("remediation", await import("./static/js/views/remediation.js"), { runId: scored.run_id },
  detail.remediation ? ["Remediation", "Root cause", "data-fix"] : ["No plan for this run"]);
await checkView("scenarios", await import("./static/js/views/scenarios.js"), { runId: scored.run_id },
  ["scenarios.json", "textarea"]);
await checkView("jobs", await import("./static/js/views/jobs.js"), { runId: scored.run_id },
  ["Jobs", "console"]);

// The two measures and the panel only appear on a run that collected them.
if (detail.summary && detail.summary.self_report) {
  await check("run · both measures", await import("./static/js/views/run.js"), { runId: scored.run_id },
    ["Two measurements", "the CASUX measure", "Who it works for", "In their own words"]);
}

console.log(failures ? `\n${failures} view(s) failed.` : "\nEvery view rendered.");
process.exitCode = failures ? 1 : 0;
