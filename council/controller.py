"""Runs one council session on Claude Managed Agents and feeds the office.

Threads:
  * primary stream  - the Scrum Master's view: messages, delegation, gates, grader, cost
  * one stream per teammate thread - what each specialist is doing (tool calls, thinking)
Commands from the UI (chat, approvals, budget) arrive via ``handle_command``.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
import time
from pathlib import Path

import anthropic

from .bus import EventBus
from .config import RUNS_DIR, CouncilIds, console_url
from .normalize import Normalizer, get
from .outputs import download_outputs
from .prompts import outcome_event, stakeholder_message

MAX_RECONNECTS = 8
NO_HUMAN = ("NO_HUMAN_AVAILABLE: nobody is watching this session. Proceed with the team's recommendation, "
            "and flag this decision as not human-approved in the decision log and the dossier's Open questions.")


def slugify(text: str, n: int = 40) -> str:
    return (re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:n].strip("-")) or "topic"


class SessionController:
    def __init__(self, client, bus: EventBus, ids: CouncilIds, *, runs_dir: Path = RUNS_DIR,
                 autonomous: bool = False, sleep=time.sleep) -> None:
        self.client = client
        self.bus = bus
        self.ids = ids
        self.runs_dir = runs_dir
        self.autonomous = autonomous
        self.sleep = sleep
        self.norm = Normalizer()
        self.lock = threading.RLock()
        self.session_id: str | None = None
        self.topic: str | None = None
        self.run_dir: Path | None = None
        self.state = "new"
        self.pending: dict[str, str] = {}      # event id -> "gate" | "approval"
        self.chat_buffer: list[str] = []
        self.seen_primary: set[str] = set()
        self.thread_workers: dict[str, threading.Thread] = {}
        self.thread_stops: dict[str, threading.Event] = {}
        self.last_cost_cents: int | None = None
        self.budget_cents: int | None = None
        self._stop = threading.Event()
        self.primary_thread: threading.Thread | None = None
        self._streams: list = []
        self._downloading = threading.Lock()

    # ------------------------------------------------------------------ start
    def start(self, topic: str, *, budget_usd: float = 10.0, continue_dir: str | Path | None = None) -> str:
        if self.session_id:
            raise RuntimeError("This controller already runs a topic.")
        topic = topic.strip()
        if not topic:
            raise ValueError("Give the council a topic.")
        self.topic = topic
        self.budget_cents = int(round(budget_usd * 100))
        resources: list[dict] = []
        if self.ids.memory_store_id:
            resources.append({
                "type": "memory_store", "memory_store_id": self.ids.memory_store_id, "access": "read_write",
                "instructions": "The council's playbook of lessons, stakeholder preferences and past topics. "
                                "Everyone reads it at the start; only the Scrum Master writes to it, in the retrospective.",
            })
        continuing = False
        if continue_dir:
            dossier = self._find_dossier(Path(continue_dir))
            uploaded = self.client.files.upload(file=("dossier.md", dossier.read_bytes(), "text/markdown"))
            resources.append({"type": "file", "file_id": uploaded.id, "mount_path": "/previous/dossier.md"})
            continuing = True

        session = self.client.beta.sessions.create(
            agent=self.ids.agent_id,
            environment_id=self.ids.environment_id,
            title=f"Council: {topic[:80]}",
            budget={"type": "limit", "max_list_cost": {"amount": str(self.budget_cents), "currency": "USD"}},
            resources=resources,
            metadata={"app": "agent-council", "topic": topic[:500]},
        )
        self.session_id = session.id
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M")
        self.run_dir = self.runs_dir / f"{stamp}-{slugify(topic)}"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._write_session_file()
        self.bus.record_to(self.run_dir / "events.jsonl")
        self.state = "starting"
        self.bus.publish({
            "kind": "session", "session_id": session.id, "topic": topic, "console_url": console_url(session.id),
            "budget_usd": budget_usd, "autonomous": self.autonomous, "run_dir": self.run_dir.name,
            "continuing": continuing,
        })
        kickoff = outcome_event(topic, autonomous=self.autonomous, continuing=continuing)
        self.primary_thread = threading.Thread(target=self._primary_loop, args=(kickoff,), name="primary-stream", daemon=True)
        self.primary_thread.start()
        return session.id

    @staticmethod
    def _find_dossier(run_dir: Path) -> Path:
        for candidate in (run_dir / "outputs" / "dossier.md", run_dir / "dossier.md", run_dir):
            if candidate.is_file():
                return candidate
        raise FileNotFoundError(f"No dossier.md found in {run_dir}")

    def _write_session_file(self) -> None:
        if not self.run_dir:
            return
        info = {"session_id": self.session_id, "topic": self.topic, "autonomous": self.autonomous,
                "budget_usd": (self.budget_cents or 0) / 100,
                "list_cost_usd": (self.last_cost_cents / 100) if self.last_cost_cents is not None else None,
                "console_url": console_url(self.session_id) if self.session_id else None}
        (self.run_dir / "session.json").write_text(json.dumps(info, indent=2))

    # ---------------------------------------------------------------- streams
    def _primary_loop(self, kickoff: dict) -> None:
        sent_kickoff = False
        failures = 0
        while not self._stop.is_set():
            try:
                stream = self.client.beta.sessions.events.stream(self.session_id)
                self._streams.append(stream)
                if not sent_kickoff:
                    self._send([kickoff])      # stream first, then send: no early events lost
                    sent_kickoff = True
                else:                          # reconnect: replay the gap from history, deduped by id
                    for event in self.client.beta.sessions.events.list(self.session_id, limit=1000):
                        self._on_primary(event)
                for event in stream:
                    failures = 0
                    self._on_primary(event)
                    if self._stop.is_set() or self.state == "terminated":
                        return
                if not self._stop.is_set():
                    self.sleep(1)  # the server closed the stream cleanly: reopen it after a breath
            except Exception as exc:  # network drop, server restart, ...
                if self._stop.is_set():
                    return
                failures += 1
                if failures > MAX_RECONNECTS:
                    self.bus.publish({"kind": "error", "message": f"Lost the session stream: {exc}"})
                    return
                self.bus.publish({"kind": "notice", "text": f"Connection hiccup ({type(exc).__name__}); reconnecting…"})
                self.sleep(min(30, 2 ** failures))

    def _thread_loop(self, thread_id: str, agent: str) -> None:
        stop = self.thread_stops[thread_id]
        seen: set[str] = set()
        failures = 0

        def handle(event) -> None:
            eid = get(event, "id")
            if eid:
                if eid in seen:
                    return
                seen.add(eid)
            try:
                for ui in self.norm.thread(agent, event):
                    self.bus.publish(ui)
            except Exception as exc:  # never let one odd event kill the worker
                self.bus.publish({"kind": "notice", "text": f"Skipped an event from {agent}: {exc}"})

        while not (stop.is_set() or self._stop.is_set()):
            try:
                stream = self.client.beta.sessions.threads.events.stream(thread_id, session_id=self.session_id)
                self._streams.append(stream)
                # Catch up on anything that happened before the stream opened.
                for event in self.client.beta.sessions.threads.events.list(thread_id, session_id=self.session_id, limit=1000):
                    handle(event)
                for event in stream:
                    failures = 0
                    handle(event)
                    if stop.is_set() or self._stop.is_set():
                        return
                self.sleep(1)
            except Exception:
                if stop.is_set() or self._stop.is_set():
                    return
                failures += 1
                if failures > MAX_RECONNECTS:
                    return
                self.sleep(min(30, 2 ** failures))

    # --------------------------------------------------------------- reacting
    def _on_primary(self, event) -> None:
        eid = get(event, "id")
        if eid:
            with self.lock:
                if eid in self.seen_primary:
                    return
                self.seen_primary.add(eid)
        try:
            ui_events = self.norm.primary(event)
        except Exception as exc:
            self.bus.publish({"kind": "notice", "text": f"Skipped an event: {exc}"})
            return
        for ui in ui_events:
            self.bus.publish(ui)
            self._react(ui)

    def _react(self, ui: dict) -> None:
        kind = ui["kind"]
        if kind == "agent_joined":
            self._watch_thread(ui["thread_id"], ui["agent"])
        elif kind == "thread_status" and ui.get("status") == "terminated":
            for tid, role in self.norm.thread_roles.items():
                if role == ui["agent"] and tid in self.thread_stops:
                    self.thread_stops[tid].set()
        elif kind == "gate_request":
            with self.lock:
                self.pending[ui["id"]] = "gate"
            if self.autonomous:
                self.answer_gate(ui["id"], "auto")
        elif kind == "approval_request":
            with self.lock:
                self.pending[ui["id"]] = "approval"
            if self.autonomous:
                self.confirm_tool(ui["id"], False, reason="Unattended run: denied automatically.", by="auto")
        elif kind == "custom_tool":
            # Only request_human_approval exists; answer anything else so the session never hangs.
            self._send([{"type": "user.custom_tool_result", "custom_tool_use_id": ui["id"], "is_error": True,
                         "content": [{"type": "text", "text": f"Unknown tool {ui.get('name')}."}]}])
        elif kind == "cost":
            if ui.get("list_cost_usd") is not None:
                self.last_cost_cents = int(round(ui["list_cost_usd"] * 100))
            if ui.get("budget_usd") is not None:
                self.budget_cents = int(round(ui["budget_usd"] * 100))
        elif kind == "status":
            self.state = ui["state"]
            if self.state == "running":
                self._flush_chat()
            elif self.state == "end_turn" and not self.norm.has_open_runs():
                threading.Thread(target=self._finish_topic, name="download-outputs", daemon=True).start()
            elif self.state == "terminated":
                self._stop.set()

    def _watch_thread(self, thread_id: str, agent: str) -> None:
        if thread_id in self.thread_workers:
            return
        self.thread_stops[thread_id] = threading.Event()
        worker = threading.Thread(target=self._thread_loop, args=(thread_id, agent), name=f"thread-{agent}", daemon=True)
        self.thread_workers[thread_id] = worker
        worker.start()

    def _finish_topic(self) -> None:
        if not self._downloading.acquire(blocking=False):
            return
        try:
            files = download_outputs(self.client, self.session_id, self.run_dir / "outputs", sleep=self.sleep)
            self._write_session_file()
            base = self.run_dir / "outputs"
            self.bus.publish({"kind": "outputs", "dir": str(base),
                              "files": [{"name": str(p.relative_to(base)),
                                         "url": f"/runs/{self.run_dir.name}/outputs/{p.relative_to(base).as_posix()}"}
                                        for p in files]})
            self.bus.publish({"kind": "status", "state": "done"})
        except Exception as exc:
            self.bus.publish({"kind": "error", "message": f"Couldn't download the team's files: {exc}"})
        finally:
            self._downloading.release()

    # --------------------------------------------------------------- commands
    def handle_command(self, cmd: dict) -> dict:
        kind = cmd.get("cmd")
        if kind == "chat":
            self.send_chat(str(cmd.get("text", "")))
        elif kind == "gate_answer":
            self.answer_gate(str(cmd["id"]), str(cmd.get("decision", "feedback")), str(cmd.get("feedback", "")))
        elif kind == "tool_confirm":
            self.confirm_tool(str(cmd["id"]), bool(cmd.get("allow")), reason=cmd.get("reason"))
        elif kind == "raise_budget":
            self.raise_budget(float(cmd["dollars"]))
        elif kind == "interrupt":
            self.interrupt()
        elif kind == "finish":
            self.finish()
        else:
            return {"ok": False, "error": f"Unknown command {kind!r}"}
        return {"ok": True}

    def send_chat(self, text: str) -> None:
        text = text.strip()
        if not text or not self.session_id:
            return
        with self.lock:
            busy = bool(self.pending) or self.state == "budget_reached"
            if busy:
                self.chat_buffer.append(text)
        self.bus.publish({"kind": "human_message", "text": text, "queued": busy})
        if busy:
            return
        try:
            self._send([stakeholder_message(text)])
        except anthropic.BadRequestError:
            with self.lock:  # e.g. the session just started waiting on an approval
                self.chat_buffer.append(text)
            self.bus.publish({"kind": "notice", "text": "Message queued until the team is ready."})

    def _flush_chat(self) -> None:
        with self.lock:
            if self.pending or self.state == "budget_reached" or not self.chat_buffer:
                return
            queued, self.chat_buffer = self.chat_buffer, []
        try:
            self._send([stakeholder_message(t) for t in queued])
            self.bus.publish({"kind": "notice", "text": f"Delivered {len(queued)} queued message(s) to the team."})
        except anthropic.BadRequestError:
            with self.lock:
                self.chat_buffer = queued + self.chat_buffer

    def answer_gate(self, event_id: str, decision: str, feedback: str = "", by: str = "human") -> None:
        with self.lock:
            if self.pending.pop(event_id, None) != "gate":
                return  # already answered (e.g. from another browser tab)
        labels = {"approve": "APPROVED", "reject": "REJECTED", "feedback": "FEEDBACK"}
        if decision == "auto":
            text, by = NO_HUMAN, "auto"
        else:
            label = labels.get(decision, "FEEDBACK")
            text = f"{label}: {feedback.strip()}" if feedback.strip() else label
        try:
            self._send([{"type": "user.custom_tool_result", "custom_tool_use_id": event_id,
                         "content": [{"type": "text", "text": text}]}])
        except Exception as exc:
            with self.lock:
                self.pending[event_id] = "gate"
            self.bus.publish({"kind": "error", "message": f"Couldn't send your answer: {exc}"})
            return
        self.bus.publish({"kind": "gate_resolved", "id": event_id, "answer": text, "by": by})
        self._flush_chat()

    def confirm_tool(self, event_id: str, allow: bool, *, reason: str | None = None, by: str = "human") -> None:
        with self.lock:
            if self.pending.pop(event_id, None) != "approval":
                return
        event = {"type": "user.tool_confirmation", "tool_use_id": event_id, "result": "allow" if allow else "deny"}
        if not allow and reason:
            event["deny_message"] = reason
        try:
            self._send([event])
        except Exception as exc:
            with self.lock:
                self.pending[event_id] = "approval"
            self.bus.publish({"kind": "error", "message": f"Couldn't send your answer: {exc}"})
            return
        self.bus.publish({"kind": "approval_resolved", "id": event_id, "allow": allow, "by": by})
        self._flush_chat()

    def raise_budget(self, dollars: float) -> None:
        cents = int(round(dollars * 100))
        if self.last_cost_cents is not None and cents <= self.last_cost_cents:
            self.bus.publish({"kind": "error", "message":
                              f"The new cap must be above what's already spent (${self.last_cost_cents / 100:.2f})."})
            return
        self.client.beta.sessions.update(
            self.session_id, budget={"type": "limit", "max_list_cost": {"amount": str(cents), "currency": "USD"}})
        self.budget_cents = cents
        self.bus.publish({"kind": "cost", "budget_usd": cents / 100, "list_cost_usd": None})
        self.bus.publish({"kind": "notice", "text": f"Budget raised to ${cents / 100:.2f}."})

    def interrupt(self) -> None:
        if self.session_id:
            self._send([{"type": "user.interrupt"}])
            self.bus.publish({"kind": "notice", "text": "Asked the team to stop. Send a message to tell them what to do next."})

    def finish(self) -> None:
        """Stop watching. The session itself is left as is (nothing is archived or deleted)."""
        if self.session_id and self.state not in ("done", "terminated"):
            self._finish_topic()
        self._stop.set()
        for stream in self._streams:
            try:
                stream.close()
            except Exception:
                pass

    def _send(self, events: list[dict]) -> None:
        self.client.beta.sessions.events.send(self.session_id, events=events)
