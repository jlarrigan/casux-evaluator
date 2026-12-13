"""CASUX local web app.

    python web/server.py --runs examples/casux-runs

Serves a browser UI over a casux-runs folder. It binds to localhost only and has
no authentication, because it runs on the machine of the person using it and can
start model calls that cost money. Do not put it on a network.

Every route either reads JSON the harness wrote or starts a casux.py subcommand.
The validators, the statistics and the report rendering stay in the skill.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

import assistant as assistant_module
import jobs as jobs_module
from harness import CASUX, HarnessError, Workspace, audience_catalogue, instrument_catalogue

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="CASUX", docs_url=None, redoc_url=None)
state: dict = {"workspace": None, "jobs": jobs_module.JobManager()}


def workspace() -> Workspace:
    space = state["workspace"]
    if space is None:
        raise HTTPException(500, "No runs folder configured.")
    return space


def manager() -> jobs_module.JobManager:
    return state["jobs"]


@app.exception_handler(HarnessError)
async def harness_error(_request, error: HarnessError):
    return JSONResponse({"error": str(error)}, status_code=400)


def guard(fn, *args, **kwargs):
    """Call into the harness layer, turning its errors into 400s."""
    try:
        return fn(*args, **kwargs)
    except HarnessError as error:
        raise HTTPException(400, str(error))


# --------------------------------------------------------------------- runs

@app.get("/api/workspace")
def get_workspace():
    space = workspace()
    return {"root": str(space.root), "casux": str(CASUX),
            "unscored": space.unscored_runs(), "jobs": manager().list()}


@app.get("/api/instrument")
def get_instrument():
    """The nine dimensions, their anchors and their indicators."""
    return guard(instrument_catalogue)


@app.get("/api/audience")
def get_audience():
    """The panel catalogue the study form is built from."""
    return guard(audience_catalogue)


# ------------------------------------------------------------------ assistant

NO_CACHE = {"Cache-Control": "no-cache"}
MAX_QUESTION = 400


@app.get("/api/ask")
def get_ask():
    """What the assistant opens with, and the questions it offers first."""
    guide = guard(assistant_module.assistant)
    return {"greeting": assistant_module.greeting(), "suggestions": guide.starters()}


@app.post("/api/ask")
def post_ask(body: dict = Body(...)):
    """One question to the built-in guide. It reads the instrument and this
    app's own documentation; it starts no job and calls no model."""
    question = body.get("question")
    if not isinstance(question, str):
        raise HTTPException(400, "A question must be text.")
    if len(question) > MAX_QUESTION:
        raise HTTPException(400, f"Questions are limited to {MAX_QUESTION} characters.")
    guide = guard(assistant_module.assistant)
    return guard(guide.ask, question)


@app.get("/api/runs")
def get_runs(refresh: bool = Query(False)):
    space = workspace()
    history = guard(space.history, refresh)
    return {"series": history.get("series", []), "generated": history.get("generated"),
            "skill_version": history.get("skill_version"), "unscored": space.unscored_runs()}


@app.post("/api/runs")
def post_run(body: dict = Body(...)):
    return guard(workspace().create_run, body)


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    return guard(workspace().run_detail, run_id)


@app.get("/api/runs/{run_id}/scenarios")
def get_scenarios(run_id: str):
    return {"scenarios": guard(workspace().scenarios, run_id)}


@app.put("/api/runs/{run_id}/scenarios")
def put_scenarios(run_id: str, body: dict = Body(...)):
    return guard(workspace().save_scenarios, run_id, body.get("scenarios"))


@app.get("/api/runs/{run_id}/transcripts")
def get_transcripts(run_id: str):
    return {"transcripts": guard(workspace().transcript_index, run_id)}


@app.get("/api/runs/{run_id}/transcripts/{scenario_id}")
def get_transcript(run_id: str, scenario_id: str):
    return guard(workspace().transcript, run_id, scenario_id)


@app.post("/api/runs/{run_id}/fixes/{fix_id}")
def post_fix(run_id: str, fix_id: str, body: dict = Body(...)):
    return guard(workspace().decide, run_id, fix_id, body.get("status"), body.get("note"))


@app.get("/api/runs/{run_id}/files/{name}")
def get_file(run_id: str, name: str):
    text = guard(workspace().text_file, run_id, name)
    if name.endswith(".html"):
        return HTMLResponse(text)
    if name.endswith(".json"):
        return PlainTextResponse(text, media_type="application/json")
    return PlainTextResponse(text, media_type="text/markdown; charset=utf-8")


# --------------------------------------------------------------------- jobs

@app.get("/api/jobs")
def get_jobs(run_id: str | None = Query(None)):
    return {"jobs": manager().list(run_id)}


@app.post("/api/jobs")
async def post_job(body: dict = Body(...)):
    # async so the job can attach itself to the running loop and stream.
    space, command = workspace(), body.get("command")
    run_id = body.get("run_id")
    run = guard(space.run_path, run_id) if run_id else None
    argv = guard(jobs_module.build_argv, command, run, body.get("options") or {}, space.root)
    job = guard(manager().start, command, argv, run_id)
    return job.info()


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    return guard(manager().get, job_id).info(with_lines=True)


@app.post("/api/jobs/{job_id}/stop")
def stop_job(job_id: str):
    job = guard(manager().get, job_id)
    job.stop()
    return job.info()


@app.get("/api/jobs/{job_id}/stream")
async def stream_job(job_id: str):
    guard(manager().get, job_id)
    return StreamingResponse(
        manager().stream(job_id), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"})


# --------------------------------------------------------------------- app shell

# A content type for the handful of extensions this app serves. Guessing is
# not safe enough here: on some Windows installs the registry maps .js to
# text/plain, and a module served as text/plain is refused by the browser
# outright, which looks like the app being broken rather than mislabelled.
MEDIA = {
    ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
    ".html": "text/html; charset=utf-8", ".json": "application/json",
    ".svg": "image/svg+xml", ".ico": "image/x-icon",
}


def build_token() -> str:
    """The newest modification time anywhere under static/, in hex.

    Short, changes whenever any served file changes, and needs nothing kept
    in step by hand.
    """
    newest = 0.0
    for path in STATIC.rglob("*"):
        if path.is_file():
            newest = max(newest, path.stat().st_mtime)
    return format(int(newest), "x")


STATIC_REF = re.compile(r'(?<=["\'])/static/(?=[A-Za-z])')


@app.get("/static/v/{token}/{path:path}")
def versioned_static(token: str, path: str):
    """Static files under a version segment in the path, not a query string.

    The segment is in the path on purpose. A module graph resolves its own
    imports relative to the URL it was loaded from, so serving app.js from
    /static/v/<token>/js/app.js makes every module it reaches carry the same
    token without a single import specifier being rewritten. A `?v=` query
    would version only the files index.html names and leave everything they
    import on the old URL — which is most of the app.

    The token is not checked against anything. It does not identify a build
    to the server; it exists so that a changed file is a changed URL, which
    is the only thing a browser cache cannot argue with.
    """
    target = (STATIC / path).resolve()
    if not target.is_file() or STATIC.resolve() not in target.parents:
        raise HTTPException(404, "No such file.")
    return FileResponse(target, headers=NO_CACHE,
                        media_type=MEDIA.get(target.suffix.lower()))


@app.get("/")
def index():
    """index.html with every static reference moved under the current token,
    and the token itself put where a screenshot will show it."""
    token = build_token()
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    html = STATIC_REF.sub(f"/static/v/{token}/", html)
    return HTMLResponse(html.replace("{{BUILD}}", token), headers=NO_CACHE)


class FreshStatic(StaticFiles):
    """Static files that the browser always revalidates.

    This app is edited while it is running, and the files it serves are ES
    modules and stylesheets — exactly the two things a browser is most
    willing to keep. Without this a change to a view can sit on disk, be
    served correctly by curl, and still not reach the page, which reads as
    the change not having worked. `no-cache` does not mean "do not store":
    the browser keeps the file and asks whether it is still current, so the
    answer is a 304 and a few bytes whenever nothing has moved.
    """

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = NO_CACHE["Cache-Control"]
        return response


app.mount("/static", FreshStatic(directory=str(STATIC)), name="static")


def main():
    parser = argparse.ArgumentParser(description="CASUX local web app.")
    parser.add_argument("--runs", default="casux-runs", help="the folder holding the runs (default ./casux-runs)")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1", help="localhost only by default, and it should stay that way")
    args = parser.parse_args()

    if not CASUX.exists():
        print(f"error: cannot find the harness at {CASUX}", file=sys.stderr)
        sys.exit(1)
    state["workspace"] = Workspace(Path(args.runs))
    print(f"CASUX web · runs folder: {state['workspace'].root}")
    print(f"           harness:     {CASUX}")
    print(f"           open:        http://{args.host}:{args.port}")

    import uvicorn
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
