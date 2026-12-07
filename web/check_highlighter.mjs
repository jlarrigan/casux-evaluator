// Does the browser's quote matcher agree with the harness's?
//
// casux.py refuses a score sheet whose quote is not in the transcript, so every
// stored quote must be findable. If the viewer cannot locate one, the viewer is
// wrong. Run against any folder of runs:
//
//     node web/check_highlighter.mjs examples/casux-runs

import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const viewer = await import(
  pathToFileURL(resolve("web/static/js/views/transcripts.js")).href);

const root = resolve(process.argv[2] || "examples/casux-runs");
const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));

let checked = 0;
let missed = 0;
const failures = [];

for (const runId of readdirSync(root)) {
  const run = join(root, runId);
  const scores = join(run, "scores");
  if (!existsSync(scores)) continue;

  for (const file of readdirSync(scores)) {
    const sheet = readJson(join(scores, file));
    const scenarioId = file.replace(/\.(B\.)?json$/, "");
    const transcriptPath = join(run, "transcripts", `${scenarioId}.json`);
    if (!existsSync(transcriptPath)) continue;
    const turns = new Map(readJson(transcriptPath).turns.map((t) => [Number(t.turn), t]));

    for (const item of sheet.evidence || []) {
      const turn = turns.get(Number(item.turn));
      if (!turn) continue;
      const text = item.speaker === "user" ? turn.user : turn.assistant;
      const ranges = viewer.quoteRanges(text, [item.quote]);
      checked += 1;
      if (!ranges.length) {
        missed += 1;
        if (failures.length < 5) {
          failures.push(`${runId}/${scenarioId} turn ${item.turn} (${item.speaker}): ${item.quote.slice(0, 90)}`);
        }
      }
    }
  }
}

console.log(`${checked} stored quotes checked, ${missed} not located by the viewer.`);
for (const line of failures) console.log("  miss:", line);
process.exitCode = missed === 0 ? 0 : 1;
