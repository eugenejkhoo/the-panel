"""Plays a scripted demo or a recorded run into the office, at an adjustable speed."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

from .bus import EventBus

MAX_REPLAY_GAP = 2.5  # seconds: long real-world pauses are shortened when replaying a recording


def load_recording(run_dir: Path) -> list[dict]:
    path = run_dir / "events.jsonl" if run_dir.is_dir() else run_dir
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    out, t, prev_ts = [], 0.0, None
    for e in events:
        ts = e.get("ts")
        if prev_ts is not None and isinstance(ts, (int, float)):
            t += max(0.15, min(MAX_REPLAY_GAP, ts - prev_ts))
        prev_ts = ts if isinstance(ts, (int, float)) else prev_ts
        e = {k: v for k, v in e.items() if k not in ("seq", "ts")}
        out.append({**e, "t": round(t, 2)})
    return out


class Player:
    def __init__(self, bus: EventBus, events: list[dict], *, speed: float = 1.0,
                 interactive_gates: bool = True, gate_wait: float = 45.0) -> None:
        self.bus = bus
        self.events = sorted(events, key=lambda e: e.get("t", 0))
        self.speed = max(0.1, speed)
        self.interactive_gates = interactive_gates
        self.gate_wait = gate_wait
        self.paused = False
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._gate_answered = threading.Event()
        self._pending_gate: str | None = None
        self._played = False  # the story auto-plays once; "restart" plays it again
        self.lock = threading.Lock()

    # ---------------------------------------------------------------- control
    def start(self) -> None:
        with self.lock:
            if self._played or (self._thread and self._thread.is_alive()):
                return
            self._played = True
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="player", daemon=True)
            self._thread.start()

    def restart(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self.bus.reset()
        self.bus.publish({"kind": "reset"})
        self._thread = None
        self._played = False
        self.start()

    def stop(self) -> None:
        self._stop.set()

    def _wait(self, seconds: float) -> bool:
        """Sleep for ``seconds`` of story time; returns False if stopped."""
        remaining = seconds
        while remaining > 0:
            if self._stop.is_set():
                return False
            step = 0.05
            time.sleep(step)
            if not self.paused:
                remaining -= step * self.speed
        return not self._stop.is_set()

    def _run(self) -> None:
        prev_t = 0.0
        for event in self.events:
            t = float(event.get("t", prev_t))
            if not self._wait(t - prev_t):
                return
            prev_t = t
            payload = {k: v for k, v in event.items() if k != "t"}
            payload["ts"] = time.time()
            self.bus.publish(payload)
            if payload.get("kind") == "gate_request" and self.interactive_gates:
                self._pending_gate = payload.get("id")
                self._gate_answered.clear()
                waited = 0.0
                while not self._gate_answered.is_set() and waited < self.gate_wait:
                    if self._stop.is_set():
                        return
                    time.sleep(0.1)
                    waited += 0.1
                if not self._gate_answered.is_set():
                    self.bus.publish({"kind": "gate_resolved", "id": payload.get("id"),
                                      "answer": "APPROVED (demo: no answer, approved automatically)", "by": "auto"})
                self._pending_gate = None

    # --------------------------------------------------------------- commands
    def command(self, cmd: dict) -> dict:
        kind = cmd.get("cmd")
        if kind == "speed":
            self.speed = max(0.1, min(20.0, float(cmd.get("value", 1))))
            self.bus.publish({"kind": "notice", "text": f"Playback speed ×{self.speed:g}"})
        elif kind == "pause":
            self.paused = bool(cmd.get("value", not self.paused))
        elif kind == "restart":
            threading.Thread(target=self.restart, daemon=True).start()
        elif kind == "gate_answer":
            if cmd.get("id") == self._pending_gate:
                decision = str(cmd.get("decision", "feedback")).upper()
                label = {"APPROVE": "APPROVED", "REJECT": "REJECTED"}.get(decision, "FEEDBACK")
                fb = str(cmd.get("feedback", "")).strip()
                self.bus.publish({"kind": "gate_resolved", "id": cmd.get("id"),
                                  "answer": f"{label}: {fb}" if fb else label, "by": "human"})
                self._gate_answered.set()
        elif kind == "tool_confirm":
            self.bus.publish({"kind": "approval_resolved", "id": cmd.get("id"), "allow": bool(cmd.get("allow")), "by": "human"})
        elif kind == "chat":
            text = str(cmd.get("text", "")).strip()
            if text:
                self.bus.publish({"kind": "human_message", "text": text, "queued": False})
                threading.Timer(1.2 / self.speed, lambda: self.bus.publish({
                    "kind": "sm_message", "agent": "scrum_master",
                    "text": "Noted. I'll bring that to the team in the next round. *(demo reply)*"})).start()
        elif kind in ("interrupt", "finish", "raise_budget"):
            self.bus.publish({"kind": "notice", "text": f"'{kind}' isn't available in a replay."})
        else:
            return {"ok": False, "error": f"Unknown command {kind!r}"}
        return {"ok": True}
