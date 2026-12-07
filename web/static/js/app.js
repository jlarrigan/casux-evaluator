// Hash router. Each view exports render(target, params) and may return a
// cleanup function, which runs before the next view is drawn (the job console
// uses it to close its EventSource).

import { api } from "./api.js";
import { errorCard, toast } from "./ui.js";
import { watchTilt } from "./tilt.js";
import * as introView from "./views/intro.js";
import * as runsView from "./views/runs.js";
import * as runView from "./views/run.js";
import * as transcriptsView from "./views/transcripts.js";
import * as remediationView from "./views/remediation.js";
import * as scenariosView from "./views/scenarios.js";
import * as jobsView from "./views/jobs.js";

const target = document.getElementById("view");
let cleanup = null;

const ROUTES = [
  // Setting a study up now lives in the card on the overview, so /new is kept
  // only so an old bookmark still lands somewhere sensible.
  [/^\/(intro|new)$/, introView, () => ({}), "intro"],
  [/^\/runs$/, runsView, () => ({}), "runs"],
  [/^\/jobs$/, jobsView, () => ({}), "jobs"],
  [/^\/run\/([^/]+)$/, runView, (m) => ({ runId: m[1] }), "runs"],
  [/^\/run\/([^/]+)\/transcripts$/, transcriptsView, (m) => ({ runId: m[1] }), "runs"],
  [/^\/run\/([^/]+)\/transcripts\/([^/]+)$/, transcriptsView,
    (m) => ({ runId: m[1], scenarioId: m[2] }), "runs"],
  [/^\/run\/([^/]+)\/remediation$/, remediationView, (m) => ({ runId: m[1] }), "runs"],
  [/^\/run\/([^/]+)\/scenarios$/, scenariosView, (m) => ({ runId: m[1] }), "runs"],
  [/^\/run\/([^/]+)\/jobs$/, jobsView, (m) => ({ runId: m[1] }), "runs"],
];

function path() {
  // Views read their own query string off location.hash; the router matches
  // only the path part, so "#/run/x/jobs?job=003" still routes to the run's jobs.
  const hash = location.hash.replace(/^#/, "").split("?")[0];
  return hash || "/intro";
}

async function route() {
  const current = path();
  for (const [pattern, view, params, navKey] of ROUTES) {
    const match = current.match(pattern);
    if (!match) continue;

    if (typeof cleanup === "function") { try { cleanup(); } catch { /* ignore */ } }
    cleanup = null;
    markNav(navKey);
    target.innerHTML = '<div class="loading">Loading…</div>';
    try {
      cleanup = await view.render(target, params(match));
    } catch (error) {
      target.innerHTML = errorCard(error.message || String(error));
    }
    window.scrollTo(0, 0);
    return;
  }
  location.hash = "#/intro";
}

function markNav(key) {
  document.querySelectorAll("#nav a").forEach((link) => {
    link.classList.toggle("on", link.dataset.match === key);
  });
}

// --------------------------------------------------------------- chrome

// The visual themes. Each is one stylesheet layered over app.css; index.html
// applies the saved one before first paint and keeps the same list of names.
const SKINS = [
  ["paper", "Paper"],
  ["paper-original", "Paper (Omar's original)"],
  ["games", "Games Program"],
];

function setupSkin() {
  const link = document.getElementById("skin");
  const select = document.getElementById("skin-select");
  const saved = new URLSearchParams(location.search).get("skin") || localStorage.getItem("casux-skin");
  const current = SKINS.some(([key]) => key === saved) ? saved : SKINS[0][0];
  select.innerHTML = SKINS.map(([key, name]) =>
    `<option value="${key}"${key === current ? " selected" : ""}>${name}</option>`).join("");
  select.addEventListener("change", () => {
    link.href = `/static/css/${select.value}.css`;
    localStorage.setItem("casux-skin", select.value);
  });
}

function setupTheme() {
  const saved = localStorage.getItem("casux-theme");
  if (saved) document.documentElement.dataset.theme = saved;
  document.getElementById("theme").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme
      ? root.dataset.theme === "dark"
      : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    localStorage.setItem("casux-theme", root.dataset.theme);
  });
}

async function pollJobs() {
  try {
    const { jobs } = await api.jobs();
    const running = jobs.filter((job) => job.status === "running").length;
    const badge = document.getElementById("jobbadge");
    badge.hidden = running === 0;
    badge.textContent = String(running);
  } catch { /* the server is down; the next tick will say so */ }
}

async function showRoot() {
  try {
    const info = await api.workspace();
    const node = document.getElementById("rootpath");
    node.textContent = info.root;
    node.title = `Runs folder: ${info.root}\nHarness: ${info.casux}`;
  } catch (error) {
    toast(`Cannot reach the server: ${error.message}`, "bad");
  }
}

window.addEventListener("hashchange", route);
setupTheme();
setupSkin();
watchTilt(target);
showRoot();
route();
pollJobs();
setInterval(pollJobs, 4000);
