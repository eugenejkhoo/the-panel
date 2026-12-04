"""Local web app: serves the office page and bridges it to the session over a WebSocket."""
from __future__ import annotations

import asyncio
import json
import threading
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ..bus import EventBus
from ..config import RUNS_DIR

STATIC_DIR = Path(__file__).resolve().parents[2] / "plugin" / "office"  # shared with the Claude Code plugin
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


class Hub:
    """Routes UI commands to the live session controller or to the demo/replay player."""

    def __init__(self, bus: EventBus, mode: str, *, controller_factory: Callable | None = None,
                 controller=None, player=None, runs_dir: Path = RUNS_DIR, defaults: dict | None = None) -> None:
        self.bus = bus
        self.mode = mode  # "live" | "demo" | "replay"
        self.controller_factory = controller_factory
        self.controller = controller
        self.player = player
        self.runs_dir = runs_dir
        self.defaults = defaults or {"budget_usd": 10.0, "autonomous": False}
        self._lock = threading.Lock()

    def can_start(self) -> bool:
        return self.mode == "live" and (self.controller is None or self.controller.state in ("done", "terminated"))

    def on_client_connected(self) -> None:
        if self.player is not None:
            self.player.start()  # the story starts when the first viewer arrives

    def list_runs(self) -> list[dict]:
        runs = []
        if self.runs_dir.exists():
            for d in sorted(self.runs_dir.iterdir(), reverse=True):
                info_file = d / "session.json"
                if d.is_dir() and info_file.exists():
                    info = json.loads(info_file.read_text())
                    runs.append({"name": d.name, "topic": info.get("topic"),
                                 "has_dossier": (d / "outputs" / "dossier.md").exists()})
        return runs

    def command(self, cmd: dict) -> dict:
        try:
            if cmd.get("cmd") == "start":
                return self._start(cmd)
            if cmd.get("cmd") == "list_runs":
                return {"ok": True, "runs": self.list_runs()}
            if self.player is not None:
                return self.player.command(cmd)
            if self.controller is None:
                return {"ok": False, "error": "No topic is running yet."}
            return self.controller.handle_command(cmd)
        except Exception as exc:  # surface problems in the UI instead of a silent failure
            self.bus.publish({"kind": "error", "message": f"{type(exc).__name__}: {exc}"})
            return {"ok": False, "error": str(exc)}

    def _start(self, cmd: dict) -> dict:
        if self.mode != "live":
            return {"ok": False, "error": "This is a demo/replay – start the app without --demo to run a real topic."}
        with self._lock:
            if not self.can_start():
                return {"ok": False, "error": "A topic is already running."}
            if self.controller is not None:
                self.controller.finish()
                self.bus.reset()
                self.bus.publish({"kind": "reset"})
            continue_dir = cmd.get("continue_run")
            if continue_dir:
                continue_dir = (self.runs_dir / Path(str(continue_dir)).name).resolve()
            self.controller = self.controller_factory(autonomous=bool(cmd.get("autonomous", False)))
            session_id = self.controller.start(str(cmd.get("topic", "")),
                                               budget_usd=float(cmd.get("budget_usd") or self.defaults["budget_usd"]),
                                               continue_dir=continue_dir)
        return {"ok": True, "session_id": session_id}


def _origin_ok(origin: str | None) -> bool:
    return origin is None or urlparse(origin).hostname in LOCAL_HOSTS


def create_app(hub: Hub) -> FastAPI:
    app = FastAPI(title="Agent Council", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-store"})

    @app.get("/api/state")
    def state():
        return {"mode": hub.mode, "can_start": hub.can_start(), "defaults": hub.defaults,
                "history": hub.bus.snapshot()}

    @app.get("/runs/{path:path}")
    def run_file(path: str):
        root = hub.runs_dir.resolve()
        target = (root / path).resolve()
        if root not in target.parents or not target.is_file():
            raise HTTPException(status_code=404)
        media = "text/plain; charset=utf-8" if target.suffix in (".md", ".txt", ".json", ".jsonl", ".py", ".csv") else None
        return FileResponse(target, media_type=media)

    @app.websocket("/ws")
    async def ws(websocket: WebSocket):
        if not _origin_ok(websocket.headers.get("origin")):
            await websocket.close(code=1008)
            return
        await websocket.accept()
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()
        unsubscribe = hub.bus.subscribe(lambda e: loop.call_soon_threadsafe(queue.put_nowait, e))
        history = hub.bus.snapshot()
        last_seq = history[-1]["seq"] if history else 0
        await websocket.send_json({"type": "hello", "mode": hub.mode, "can_start": hub.can_start(),
                                   "defaults": hub.defaults, "history": history})
        hub.on_client_connected()

        async def sender():
            nonlocal last_seq
            while True:
                event = await queue.get()
                if event.get("kind") == "reset":
                    last_seq = 0
                elif event.get("seq", 0) <= last_seq:
                    continue  # already in the history snapshot
                last_seq = max(last_seq, event.get("seq", 0))
                await websocket.send_json({"type": "event", "event": event, "can_start": hub.can_start()})

        async def receiver():
            while True:
                msg = await websocket.receive_json()
                result = await run_in_threadpool(hub.command, msg)
                await websocket.send_json({"type": "result", "cmd": msg.get("cmd"), "result": result,
                                           "can_start": hub.can_start()})

        tasks = [asyncio.create_task(sender()), asyncio.create_task(receiver())]
        try:
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for t in pending:
                t.cancel()
            for t in done:
                exc = t.exception()
                if exc and not isinstance(exc, WebSocketDisconnect):
                    raise exc
        except WebSocketDisconnect:
            pass
        finally:
            unsubscribe()

    return app
