// Every call to the server. Errors come back from FastAPI as {error: "..."},
// and are raised here so a view only ever has to catch.

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let payload = null;
  const text = await response.text();
  if (text) {
    try { payload = JSON.parse(text); } catch { payload = { error: text }; }
  }
  if (!response.ok) {
    const detail = payload && (payload.error || payload.detail);
    throw new Error(detail || `${response.status} ${response.statusText}`);
  }
  return payload;
}

const post = (path, body) => request(path, { method: "POST", body: JSON.stringify(body || {}) });
const put = (path, body) => request(path, { method: "PUT", body: JSON.stringify(body || {}) });

export const api = {
  workspace: () => request("/api/workspace"),

  instrument: () => request("/api/instrument"),
  audience: () => request("/api/audience"),

  // The built-in guide behind the chat panel. No job, no model: a lookup.
  askStart: () => request("/api/ask"),
  ask: (question) => post("/api/ask", { question }),

  runs: (refresh = false) => request(`/api/runs${refresh ? "?refresh=true" : ""}`),
  run: (id) => request(`/api/runs/${encodeURIComponent(id)}`),
  createRun: (body) => post("/api/runs", body),

  scenarios: (id) => request(`/api/runs/${encodeURIComponent(id)}/scenarios`),
  saveScenarios: (id, scenarios) => put(`/api/runs/${encodeURIComponent(id)}/scenarios`, { scenarios }),

  transcripts: (id) => request(`/api/runs/${encodeURIComponent(id)}/transcripts`),
  transcript: (id, sid) =>
    request(`/api/runs/${encodeURIComponent(id)}/transcripts/${encodeURIComponent(sid)}`),

  decide: (id, fixId, status, note) =>
    post(`/api/runs/${encodeURIComponent(id)}/fixes/${encodeURIComponent(fixId)}`, { status, note }),

  fileUrl: (id, name) => `/api/runs/${encodeURIComponent(id)}/files/${encodeURIComponent(name)}`,

  jobs: (runId) => request(`/api/jobs${runId ? `?run_id=${encodeURIComponent(runId)}` : ""}`),
  job: (jobId) => request(`/api/jobs/${encodeURIComponent(jobId)}`),
  startJob: (command, runId, options) => post("/api/jobs", { command, run_id: runId, options }),
  stopJob: (jobId) => post(`/api/jobs/${encodeURIComponent(jobId)}/stop`),

  // Server-sent events. Returns the EventSource so the caller can close it.
  streamJob(jobId, { onLine, onEnd }) {
    const source = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/stream`);
    source.addEventListener("line", (event) => onLine && onLine(event.data));
    source.addEventListener("end", (event) => {
      if (onEnd) onEnd(event.data);
      source.close();
    });
    source.onerror = () => source.close();
    return source;
  },
};
