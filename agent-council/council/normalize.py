"""Turn raw Managed Agents events into small "UI events" the office understands.

Works on SDK models and on plain dicts (fixtures, recordings) alike.
"""
from __future__ import annotations

import json
import os
import time
from urllib.parse import urlparse

from .roles import ADVISOR_THREAD_NAME, COORDINATOR, display_name, names_to_keys, role_key

BOARD_FILE = "office/board.json"
TEAM_FILES = ("transcript.md", "decision-log.md", "dossier.md")
GATE_TOOL = "request_human_approval"
VALID_MODES = {"standup", "heads_down", "huddle", "vote", "retro", "wrap_up"}


def get(obj, key, default=None):
    """Attribute-or-key access that tolerates SDK models, dicts and missing fields."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def text_of(content) -> str:
    """Join the text blocks of an event's content list."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if get(block, "type") == "text":
            parts.append(get(block, "text", "") or "")
    return "\n\n".join(p for p in parts if p)


def _short(s: str, n: int = 60) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def describe_tool(name: str, tool_input: dict | None) -> tuple[str, str]:
    """Return (icon, human-readable status line) for a tool call."""
    tool_input = tool_input or {}
    path = str(tool_input.get("file_path") or tool_input.get("path") or "")
    base = os.path.basename(path) if path else ""
    if name == "web_search":
        return "🔎", f"Searching “{_short(str(tool_input.get('query', '')), 50)}”"
    if name == "web_fetch":
        host = urlparse(str(tool_input.get("url", ""))).netloc or "a web page"
        return "📄", f"Reading {host.removeprefix('www.')}"
    if name == "write":
        if path.endswith(BOARD_FILE):
            return "📌", "Updating the office board"
        return "✍️", f"Writing {base or 'a file'}"
    if name == "edit":
        return "✏️", f"Editing {base or 'a file'}"
    if name == "read":
        if "/mnt/memory/" in path:
            return "🧠", "Checking the team playbook"
        if path.endswith("transcript.md"):
            return "📖", "Reading the meeting transcript"
        return "📖", f"Reading {base or 'a file'}"
    if name in ("glob", "grep"):
        return "🗂️", "Looking through the team's files"
    if name == "bash":
        cmd = str(tool_input.get("command", ""))
        if "python" in cmd:
            return "🧮", "Running numbers in Python"
        return "💻", f"Running `{_short(cmd, 36)}`"
    if name == GATE_TOOL:
        return "📞", "Calling the stakeholder"
    return "🔧", f"Using {name}"


def parse_board(content: str) -> dict | None:
    try:
        data = json.loads(content)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    mode = str(data.get("mode", "heads_down"))
    return {
        "kind": "board",
        "phase": str(data.get("phase", "")),
        "round": data.get("round"),
        "mode": mode if mode in VALID_MODES else "heads_down",
        "headline": _short(str(data.get("headline", "")), 120),
        "participants": names_to_keys(data.get("participants")),
    }


class Normalizer:
    """Stateful mapper: remembers which thread belongs to which agent."""

    def __init__(self) -> None:
        self.thread_roles: dict[str, str] = {}
        self.run_threads: dict[str, str] = {}  # thread id -> workflow run id
        self.open_runs: dict[str, dict] = {}
        self._last_activity: dict[str, str] = {}

    # ---- helpers -------------------------------------------------------
    def role_for_thread(self, thread_id: str | None, fallback_name: str | None = None) -> str:
        if thread_id and thread_id in self.thread_roles:
            return self.thread_roles[thread_id]
        if fallback_name:
            return role_key(fallback_name)
        return COORDINATOR

    def _origin(self, thread_id: str | None) -> str:
        """Who produced an event on the primary stream (cross-posted events carry a thread id)."""
        if thread_id and thread_id in self.run_threads:
            return "workflow"
        return self.role_for_thread(thread_id)

    def _activity(self, agent: str, icon: str, text: str, tool: str | None = None, **extra) -> list[dict]:
        key = f"{icon} {text}"
        if tool is None and self._last_activity.get(agent) == key:
            return []  # de-duplicate repeated "thinking" signals
        self._last_activity[agent] = key
        return [{"kind": "activity", "agent": agent, "icon": icon, "text": text, "tool": tool, **extra}]

    def _tool_use(self, agent: str, event) -> list[dict]:
        name = get(event, "name", "") or ""
        tool_input = get(event, "input", {}) or {}
        out: list[dict] = []
        path = str(tool_input.get("file_path", "") or "")
        if name == "write" and path.endswith(BOARD_FILE):
            board = parse_board(tool_input.get("content", ""))
            if board:
                board["agent"] = agent
                out.append(board)
        icon, text = describe_tool(name, tool_input)
        extra = {}
        if name in ("write", "edit") and path:
            extra["path"] = path
            if agent == COORDINATOR and os.path.basename(path) in TEAM_FILES:
                extra["whiteboard"] = True
        out += self._activity(agent, icon, text, tool=name, **extra)
        return out

    # ---- primary (session-level) stream ---------------------------------
    def primary(self, event) -> list[dict]:
        etype = get(event, "type", "")
        eid = get(event, "id")
        thread_id = get(event, "session_thread_id")

        if etype == "session.thread_created":
            tid = get(event, "session_thread_id")
            name = get(event, "agent_name", "")
            run_id = get(event, "workflow_run_id")
            if run_id:
                self.run_threads[tid] = run_id
                run = self.open_runs.setdefault(run_id, {"threads": 0, "active": 0})
                run["threads"] += 1
                run["active"] += 1
                return [{"kind": "workflow", "event": "thread", "run_id": run_id,
                         "agent_name": name, "threads": run["threads"], "active": run["active"]}]
            if name == ADVISOR_THREAD_NAME:
                return []
            key = role_key(name)
            self.thread_roles[tid] = key
            return [{"kind": "agent_joined", "agent": key, "name": display_name(key) if not key.startswith("guest:") else name,
                     "thread_id": tid, "guest": key.startswith("guest:")}]

        if etype in ("session.thread_status_running", "session.thread_status_idle",
                     "session.thread_status_terminated", "session.thread_status_rescheduled"):
            tid = get(event, "session_thread_id")
            status = etype.rsplit("_", 1)[-1]
            if tid in self.run_threads:
                run = self.open_runs.get(self.run_threads[tid])
                if run is not None and status == "terminated":
                    run["active"] = max(0, run["active"] - 1)
                    return [{"kind": "workflow", "event": "thread_done", "run_id": self.run_threads[tid],
                             "threads": run["threads"], "active": run["active"]}]
                return []
            if tid not in self.thread_roles:
                return []
            stop = get(get(event, "stop_reason"), "type")
            return [{"kind": "thread_status", "agent": self.thread_roles[tid], "status": status, "stop_reason": stop}]

        if etype == "agent.thread_message_sent":
            to = self.role_for_thread(get(event, "to_session_thread_id"), get(event, "to_agent_name"))
            return [{"kind": "task_sent", "id": eid, "from": COORDINATOR, "to": to, "text": text_of(get(event, "content"))}]

        if etype == "agent.thread_message_received":
            frm = self.role_for_thread(get(event, "from_session_thread_id"), get(event, "from_agent_name"))
            if get(event, "from_agent_name") == ADVISOR_THREAD_NAME:
                return []
            return [{"kind": "report", "id": eid, "from": frm, "to": COORDINATOR, "text": text_of(get(event, "content"))}]

        if etype == "agent.message":
            text = text_of(get(event, "content"))
            return [{"kind": "sm_message", "id": eid, "agent": COORDINATOR, "text": text}] if text.strip() else []

        if etype in ("agent.tool_use", "agent.mcp_tool_use"):
            agent = self._origin(thread_id)
            out: list[dict] = []
            if get(event, "evaluated_permission") == "ask":
                icon, text = describe_tool(get(event, "name", ""), get(event, "input", {}))
                out.append({"kind": "approval_request", "id": eid, "agent": agent,
                            "tool": get(event, "name", ""), "summary": f"{icon} {text}",
                            "input": get(event, "input", {})})
            if agent == COORDINATOR:  # subagents' own calls come from their thread streams
                out += self._tool_use(COORDINATOR, event)
            return out

        if etype == "agent.custom_tool_use":
            agent = self._origin(thread_id)
            tool_input = get(event, "input", {}) or {}
            if get(event, "name") == GATE_TOOL:
                return [{"kind": "gate_request", "id": eid, "agent": agent,
                         "phase": tool_input.get("phase", ""),
                         "decision_summary": tool_input.get("decision_summary", ""),
                         "options": tool_input.get("options", []) or [],
                         "team_recommendation": tool_input.get("team_recommendation", ""),
                         "consensus_status": tool_input.get("consensus_status", ""),
                         "why_human_needed": tool_input.get("why_human_needed", "")}]
            return [{"kind": "custom_tool", "id": eid, "agent": agent, "name": get(event, "name"), "input": tool_input}]

        if etype in ("agent.thinking", "span.model_request_start"):
            return self._activity(COORDINATOR, "💭", "Thinking…")

        if etype == "span.outcome_evaluation_start":
            return [{"kind": "grader", "stage": "start", "iteration": get(event, "iteration", 0)}]
        if etype == "span.outcome_evaluation_end":
            return [{"kind": "grader", "stage": "end", "iteration": get(event, "iteration", 0),
                     "result": get(event, "result", ""), "explanation": get(event, "explanation", "")}]

        if etype.startswith("workflow_run."):
            return self._workflow(etype, event)

        if etype == "session.usage":
            usage = get(event, "usage")
            cost = get(get(usage, "list_cost"), "amount")
            budget = get(get(get(event, "budget"), "max_list_cost"), "amount")
            return [{"kind": "cost",
                     "list_cost_usd": int(cost) / 100 if cost is not None else None,
                     "budget_usd": int(budget) / 100 if budget is not None else None}]

        if etype == "session.status_idle":
            stop = get(event, "stop_reason")
            return [{"kind": "status", "state": get(stop, "type", "idle") or "idle",
                     "event_ids": list(get(stop, "event_ids", []) or [])}]
        if etype == "session.status_running":
            return [{"kind": "status", "state": "running"}]
        if etype == "session.status_rescheduled":
            return [{"kind": "status", "state": "rescheduling"}]
        if etype == "session.status_terminated":
            return [{"kind": "status", "state": "terminated"}]
        if etype == "session.error":
            err = get(event, "error")
            return [{"kind": "error", "message": get(err, "message") or str(get(err, "type") or "session error")}]
        if etype == "agent.thread_context_compacted":
            agent = self._origin(thread_id)
            return self._activity(agent, "🗜️", "Tidying up notes (context compacted)", tool="compaction")
        return []

    def _workflow(self, etype: str, event) -> list[dict]:
        run_id = get(event, "workflow_run_id")
        if etype == "workflow_run.created":
            phases = [{"id": get(p, "id"), "name": get(p, "name")} for p in (get(event, "phases") or [])]
            run = self.open_runs.setdefault(run_id, {"threads": 0, "active": 0})
            run.update({"name": get(event, "name", ""), "phases": phases})
            return [{"kind": "workflow", "event": "created", "run_id": run_id, "name": get(event, "name", ""),
                     "description": get(event, "description"), "phases": phases}]
        if etype == "workflow_run.phase_started":
            phase_id = get(event, "workflow_run_phase_id")
            phases = self.open_runs.get(run_id, {}).get("phases", [])
            name = next((p["name"] for p in phases if p["id"] == phase_id), phase_id)
            return [{"kind": "workflow", "event": "phase", "run_id": run_id, "phase_name": name}]
        if etype == "workflow_run.status_ended":
            self.open_runs.pop(run_id, None)
            return [{"kind": "workflow", "event": "ended", "run_id": run_id,
                     "result": get(get(event, "result"), "type", "ended")}]
        if etype == "workflow_run.error":
            err = get(event, "error")
            return [{"kind": "workflow", "event": "error", "run_id": run_id, "message": get(err, "message", "")}]
        return []

    # ---- a specialist's own thread stream -------------------------------
    def thread(self, agent: str, event) -> list[dict]:
        etype = get(event, "type", "")
        if etype in ("agent.tool_use", "agent.mcp_tool_use"):
            return self._tool_use(agent, event)
        if etype in ("agent.thinking", "span.model_request_start"):
            return self._activity(agent, "💭", "Thinking…")
        if etype == "agent.message":
            text = text_of(get(event, "content"))
            return [{"kind": "agent_note", "id": get(event, "id"), "agent": agent, "text": text}] if text.strip() else []
        if etype == "agent.thread_message_sent":
            return self._activity(agent, "📨", "Reporting back to the Scrum Master")
        if etype == "agent.thread_message_received":
            return self._activity(agent, "📥", "Got a new task")
        return []

    def has_open_runs(self) -> bool:
        return bool(self.open_runs)


def now() -> float:
    return time.time()
