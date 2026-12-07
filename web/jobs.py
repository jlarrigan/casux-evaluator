"""Background casux.py runs, streamed to the browser line by line.

`simulate` and `judge` take minutes and already print one line per conversation,
so the whole job layer is: spawn the CLI unbuffered, pump its output into a ring
buffer, and fan the lines out to any subscribed browser over SSE.

Only the subcommands in COMMANDS can be started, and every option is rebuilt
here into its own argv item. Nothing the browser sends reaches a shell.
"""
from __future__ import annotations

import asyncio
import datetime
import itertools
import re
import subprocess
import sys
import threading
import uuid
from pathlib import Path

from harness import CASUX, REPO, HarnessError

MAX_LINES = 4000          # per job; older lines are dropped from the view
TOKEN = re.compile(r"^[A-Za-z0-9._:/-]{1,80}$")

# Subcommand -> which options it accepts. The run folder is always added.
COMMANDS = {
    "ping": (),
    "plan": (),
    "check-briefs": ("backend", "model", "parallel"),
    "simulate": ("backend", "model", "parallel", "scenarios"),
    "judge": ("backend", "model", "parallel", "scenarios", "judge"),
    "aggregate": ("baseline",),
    "report": (),
}
NEEDS_NO_RUN = ("index",)


def _token(value, what):
    if value is None or value == "":
        return None
    text = str(value)
    if not TOKEN.match(text):
        raise HarnessError(f"The {what} contains characters that are not allowed.")
    return text


def build_argv(command: str, run: Path | None, options: dict, root: Path) -> list:
    """Turn a request into an argv list, or refuse it."""
    options = options or {}
    if command in NEEDS_NO_RUN:
        return ["index", "--out", str(root)]
    if command not in COMMANDS:
        raise HarnessError(f"{command!r} is not a command this server can start.")
    if run is None:
        raise HarnessError(f"{command} needs a run.")
    argv = [command, "--run", str(run)]
    allowed = COMMANDS[command]

    if "parallel" in allowed and options.get("parallel"):
        try:
            parallel = int(options["parallel"])
        except (TypeError, ValueError):
            raise HarnessError("Parallel must be a whole number.")
        if not 1 <= parallel <= 16:
            raise HarnessError("Parallel must be between 1 and 16.")
        argv += ["--parallel", str(parallel)]
    if "backend" in allowed and options.get("backend"):
        backend = options["backend"]
        if backend not in ("claude-cli", "openai", "command"):
            raise HarnessError(f"{backend!r} is not a backend.")
        argv += ["--backend", backend]
    if "model" in allowed:
        model = _token(options.get("model"), "model")
        if model:
            argv += ["--model", model]
    if "scenarios" in allowed:
        ids = _token(options.get("scenarios"), "scenario list")
        if ids:
            argv += ["--scenarios", ids]
    if "judge" in allowed and options.get("judge"):
        judge = str(options["judge"])
        if judge not in ("A", "B", "all"):
            raise HarnessError(f"{judge!r} is not a judge.")
        argv += ["--judge", judge]
    if "baseline" in allowed:
        baseline = _token(options.get("baseline"), "baseline")
        if baseline:
            argv += ["--baseline", str((root / baseline).resolve())]
    return argv


class Job:
    _ids = itertools.count(1)

    def __init__(self, command: str, argv: list, run_id: str | None):
        self.id = f"{next(Job._ids):03d}-{uuid.uuid4().hex[:6]}"
        self.command = command
        self.argv = argv
        self.run_id = run_id
        self.status = "running"
        self.code = None
        self.started = datetime.datetime.now().isoformat(timespec="seconds")
        self.finished = None
        self.lines: list[str] = []
        self.dropped = 0
        self.process: subprocess.Popen | None = None
        self.subscribers: set[asyncio.Queue] = set()
        self._loop = None

    # -------------------------------------------------------------- state

    def info(self, with_lines: bool = False) -> dict:
        data = {"id": self.id, "command": self.command, "run_id": self.run_id,
                "status": self.status, "code": self.code, "started": self.started,
                "finished": self.finished, "line_count": len(self.lines) + self.dropped,
                "argv": self.argv}
        if with_lines:
            data["lines"] = list(self.lines)
        return data

    # -------------------------------------------------------------- output

    def _emit(self, kind: str, text: str):
        if kind == "line":
            self.lines.append(text)
            if len(self.lines) > MAX_LINES:
                self.lines.pop(0)
                self.dropped += 1
        for queue in list(self.subscribers):
            try:
                queue.put_nowait({"kind": kind, "text": text})
            except asyncio.QueueFull:
                pass

    def _emit_threadsafe(self, kind: str, text: str):
        """Called from the reader thread; hops onto the server's event loop."""
        if self._loop is None:
            self._emit(kind, text)
        else:
            self._loop.call_soon_threadsafe(self._emit, kind, text)

    # -------------------------------------------------------------- running

    def start(self, loop=None):
        # Without a loop the reader thread emits inline; subscribers only exist
        # once an async route has attached one, so nothing is lost either way.
        self._loop = loop
        # -u so the CLI's progress lines arrive while it is still working,
        # instead of all at once when the pipe is closed.
        command = [sys.executable, "-u", str(CASUX), *self.argv]
        self.process = subprocess.Popen(
            command, cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, encoding="utf-8", errors="replace")
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        assert self.process is not None
        try:
            for line in self.process.stdout:          # type: ignore[union-attr]
                self._emit_threadsafe("line", line.rstrip("\n"))
        except Exception as error:                     # the pipe died under us
            self._emit_threadsafe("line", f"[reader stopped: {error}]")
        finally:
            self.code = self.process.wait()
            if self.status != "stopped":
                self.status = "done" if self.code == 0 else "failed"
            self.finished = datetime.datetime.now().isoformat(timespec="seconds")
            self._emit_threadsafe("end", self.status)

    def stop(self):
        if self.process and self.process.poll() is None:
            self.status = "stopped"
            self.process.terminate()


class JobManager:
    def __init__(self, keep: int = 50):
        self.jobs: dict[str, Job] = {}
        self.keep = keep

    def start(self, command: str, argv: list, run_id: str | None) -> Job:
        running = [j for j in self.jobs.values() if j.status == "running" and j.run_id == run_id]
        if any(j.command == command for j in running):
            raise HarnessError(f"{command} is already running on this run.")
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:          # a sync route, running off the loop
            loop = None
        job = Job(command, argv, run_id)
        # Registered only once the process is up, so a failed spawn cannot
        # leave a job stuck on "running" and block the next one.
        job.start(loop)
        self.jobs[job.id] = job
        self._trim()
        return job

    def _trim(self):
        finished = sorted((j for j in self.jobs.values() if j.status != "running"),
                          key=lambda j: j.finished or j.started)
        for job in finished[:max(0, len(finished) - self.keep)]:
            self.jobs.pop(job.id, None)

    def get(self, job_id: str) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise HarnessError(f"No job {job_id!r}. It may have been cleared.")
        return job

    def list(self, run_id: str | None = None) -> list:
        jobs = [j for j in self.jobs.values() if run_id is None or j.run_id == run_id]
        return [j.info() for j in sorted(jobs, key=lambda j: j.started, reverse=True)]

    async def stream(self, job_id: str):
        """SSE: the lines so far, then live ones, then a terminating event."""
        job = self.get(job_id)
        queue: asyncio.Queue = asyncio.Queue(maxsize=1000)
        job.subscribers.add(queue)
        try:
            if job.dropped:
                yield _sse("line", f"[{job.dropped} earlier line(s) dropped]")
            for line in list(job.lines):
                yield _sse("line", line)
            if job.status != "running":
                yield _sse("end", job.status)
                return
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=20)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"      # keeps proxies and tabs from closing it
                    continue
                yield _sse(event["kind"], event["text"])
                if event["kind"] == "end":
                    return
        finally:
            job.subscribers.discard(queue)


def _sse(event: str, data: str) -> str:
    body = "".join(f"data: {part}\n" for part in str(data).split("\n"))
    return f"event: {event}\n{body}\n"
