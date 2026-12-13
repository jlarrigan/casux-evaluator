// Does the study builder actually build each step, and does what it collects
// survive a round trip to the server?
//
//     python web/server.py --runs <a scratch folder> --port 8779 &
//     node web/check_builder.mjs http://127.0.0.1:8779
//
// It creates a real run with the manual adapter, which makes no model calls.
// Point it at a scratch folder, not at anything you want to keep.

import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const base = process.argv[2] || "http://127.0.0.1:8779";
const builder = await import(pathToFileURL(resolve("web/static/js/views/builder.js")).href);
const icons = await import(pathToFileURL(resolve("web/static/js/views/icons.js")).href);

const catalogue = await (await fetch(`${base}/api/audience`)).json();

let failures = 0;
const check = (name, ok, detail = "") => {
  if (ok) console.log(`  ok    ${name}`);
  else { failures += 1; console.log(`  FAIL  ${name}${detail ? ` — ${detail}` : ""}`); }
};

// --------------------------------------------------------------- the shell
const shell = builder.builderHtml();
for (const marker of ['data-step="bot"', 'data-step="audience"', 'data-step="study"', 'id="create"']) {
  check(`shell has ${marker}`, shell.includes(marker));
}

// --------------------------------------------------------------- each step
const state = builder.newState();

const bot = builder.stepHtml("bot", state, catalogue);
const targetCount = (bot.match(/class="opt(?: on)?"/g) || []).length;
check("step 1 offers every target", targetCount === 7, `found ${targetCount}`);
check("step 1 asks what the bot is for", bot.includes('data-field="domain"'));
check("step 1 asks for a prompt by default", bot.includes('data-field="system_prompt"'));

// Choosing the URL target swaps the fields for a URL and its options.
state.target = { id: "url", adapter: "url", name: "A bot at a URL", sub: "", note: "", needs: ["url"] };
const urlBot = builder.stepHtml("bot", state, catalogue);
check("choosing a URL asks for the URL", urlBot.includes('data-field="url"'));
check("choosing a URL drops the prompt box", !urlBot.includes('data-field="system_prompt"'));
check("auth and reply path are tucked away", urlBot.includes("<details")
  && urlBot.includes('data-field="reply_path"'));

// Step 2 is a deck: one card per facet, then a summary.
const audience = builder.stepHtml("audience", state, catalogue);
const facetCount = catalogue.facets.length;
const cards = (audience.match(/class="dcard /g) || []).length;   // not dcard-head etc.
check("step 2 deals one card per facet, plus a summary", cards === facetCount + 1,
  `${cards} cards for ${facetCount} facets`);
check("industry is the first card", audience.indexOf('data-facet="industry"')
  < audience.indexOf('data-facet="age_band"'));
check("exactly one card is face up", (audience.match(/class="dcard now"/g) || []).length === 1);
check("every facet card carries an icon", (audience.match(/class="ficon"/g) || []).length >= facetCount);
check("a long list becomes a dropdown", /data-facet="industry"[\s\S]*?<select/.test(audience)
  && audience.includes("<optgroup"));
check("a short list becomes picture tiles", /data-facet="age_band"[\s\S]*?class="tile opt-chip/.test(audience));
check("occupation's ten values stay tiles too",
  /data-facet="occupation"[\s\S]*?class="tiles"/.test(audience));
check("each tile carries its own picture",
  (audience.match(/class="vicon"/g) || []).length > 40,
  `${(audience.match(/class="vicon"/g) || []).length} value icons`);
// A value with no picture of its own must still get one, not an empty tile.
const genderCard = audience.slice(audience.indexOf('data-facet="gender"'));
check("gender values are drawn, not listed",
  (genderCard.slice(0, 2600).match(/class="vicon"/g) || []).length >= 4);
check("each card can be skipped and advanced", audience.includes("data-skip=")
  && audience.includes("data-go="));
check("there is a progress dot per facet", (audience.match(/<i class="(on|done)?"/g) || []).length >= facetCount);
check("step 2 offers the presets", catalogue.presets.every((p) => audience.includes(p.key)));

// A facet shown as tiles needs a picture for every one of its values, or one
// option in the grid silently falls back to the facet's own icon.
const noPicture = [];
for (const facet of catalogue.facets) {
  const values = facet.groups ? facet.groups.flatMap((g) => g.values) : (facet.values || []);
  if (values.length > 12) continue;                       // these are dropdowns
  for (const v of values) {
    if (!(icons.VALUE[facet.key] || {})[v]) noPicture.push(`${facet.key}/${v}`);
  }
}
check("every tile value has a picture of its own", noPicture.length === 0, noPicture.join(", "));

// Every CASUX dimension needs a mark of its own, and no two may share one:
// the icon is how you pick a dimension out of a dense list at a glance.
const instrument = await (await fetch(`${base}/api/instrument`)).json();
const dimKeys = instrument.dimensions.map((d) => d.key);
const noMark = dimKeys.filter((k) => !icons.DIMENSION[k]);
check("every dimension has an icon", noMark.length === 0, noMark.join(", "));
const marks = dimKeys.map((k) => icons.DIMENSION[k]);
check("no two dimensions share an icon", new Set(marks).size === marks.length);
check("the icon set covers the nine and no more",
  Object.keys(icons.DIMENSION).length === dimKeys.length,
  `${Object.keys(icons.DIMENSION).length} icons for ${dimKeys.length} dimensions`);

// The deck remembers where it is and what has been chosen.
const mid = builder.newState();
mid.deckIndex = 2;
mid.panel = { industry: ["Retail banking"] };
const midHtml = builder.stepHtml("audience", mid, catalogue);
check("the deck opens on the card it left off at",
  /data-facet="gender"[^>]*class="dcard now"/.test(midHtml)
  || /class="dcard now"[^>]*data-facet="gender"/.test(midHtml),
  (midHtml.match(/class="dcard now" data-facet="(\w+)"/) || [])[1] || "none");
check("cards already answered are marked done", midHtml.includes('class="dcard gone"'));
check("a chosen value shows on its card", midHtml.includes("everyone: Retail banking"));

const study = builder.stepHtml("study", state, catalogue);
check("step 3 shows the bucket split for 50", study.includes(">15<") && study.includes(">13<")
  && study.includes(">12<") && study.includes(">10<"));
state.fields.n = "8";
const small = builder.stepHtml("study", state, catalogue);
check("the split follows the sample size", small.includes(">2<") && !small.includes(">15<"));
state.fields.n = "50";

// --------------------------------------------------------------- readiness
check("step 1 is not ready while empty", !builder.stepReady("bot", state));
state.fields.domain = "Retail banking support";
state.fields.url = "https://example.invalid/chat";
check("step 1 is ready once the bot is described", builder.stepReady("bot", state));
check("an audience is always optional", builder.stepReady("audience", state));
check("step 3 needs a name", !builder.stepReady("study", state));
state.fields.name = "Builder Check Bot";
check("step 3 is ready with one", builder.stepReady("study", state));

// --------------------------------------------------------------- round trip
// The same shape the Create button sends, through the real API.
state.panel = { tech_literacy: ["first time using a chatbot", "confident user"] };
const audiencePayload = { industry: "Retail banking" };
for (const [facet, values] of Object.entries(state.panel)) {
  const share = Number((1 / values.length).toFixed(4));
  audiencePayload[facet] = Object.fromEntries(values.map((v) => [v, share]));
}
const response = await fetch(`${base}/api/runs`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    // Run folders are named to the minute, so the label keeps repeat runs apart.
    name: state.fields.name, label: `check ${Date.now().toString(36).slice(-5)}`,
    domain: state.fields.domain,
    n: 8, adapter: "manual", judges: 1, scoring: "dimensions",
    self_report: true, remediation: true, audience: audiencePayload,
  }),
});
const created = await response.json();
check("the server accepts what the builder collects", response.ok, created.error || "");
if (response.ok) {
  check("it comes back with a run id", !!created.run_id);
  check("the panel reached the run", created.stdout.includes("first time using a chatbot")
    && created.stdout.includes("Retail banking"));
  check("the quotas were split 4/4", (created.stdout.match(/ 4\s*$/gm) || []).length >= 2,
    created.stdout.split("\n").filter((l) => l.includes("chatbot") || l.includes("confident")).join(" | "));
  check("self-report is on", created.stdout.includes("self-report and judge"));
}

console.log(failures ? `\n${failures} check(s) failed.` : "\nThe builder holds together.");
process.exitCode = failures ? 1 : 0;
