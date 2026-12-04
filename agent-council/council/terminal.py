"""Terminal view: a compact live log, and (with --no-ui) a command line to talk to the team."""
from __future__ import annotations

import sys
import threading

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from .roles import ROLES, display_name

COLORS = {"scrum_master": "bold cyan", "product_leader": "bold magenta", "strategist": "yellow",
          "researcher": "green", "critic": "red", "operator": "blue", "tech_advisor": "bright_white"}


def who(key: str) -> str:
    emoji = ROLES.get(key, {}).get("emoji", "🎓")
    return f"[{COLORS.get(key, 'white')}]{emoji} {display_name(key)}[/]"


class TerminalPrinter:
    """Prints UI events. ``verbose`` shows full messages and activity (used with --no-ui)."""

    def __init__(self, console: Console | None = None, verbose: bool = True) -> None:
        self.console = console or Console()
        self.verbose = verbose
        self.pending_gate: str | None = None
        self.pending_approval: str | None = None

    def __call__(self, e: dict) -> None:
        k, c = e.get("kind"), self.console
        if k == "session":
            c.print(Panel(f"[bold]{e['topic']}[/]\nBudget ${e['budget_usd']:.2f} · "
                          f"{'autonomous' if e.get('autonomous') else 'live'}\n{e.get('console_url', '')}",
                          title="Agent Council"))
        elif k == "board":
            c.rule(f"[bold]{e.get('phase', '').replace('_', ' ').title()} · {e.get('mode', '').replace('_', ' ')}"
                   f"{' · round ' + str(e['round']) if e.get('round') else ''}[/] – {e.get('headline', '')}")
        elif k == "gate_request":
            self.pending_gate = e["id"]
            body = (f"[bold]{e.get('decision_summary', '')}[/]\n\nOptions:\n" +
                    "\n".join(f" • {o}" for o in e.get("options", [])) +
                    f"\n\nTeam recommends: {e.get('team_recommendation', '')}\nWhy you: {e.get('why_human_needed', '')}"
                    "\n\nAnswer with [bold]/approve[/], [bold]/reject <why>[/] or [bold]/feedback <text>[/]"
                    " (or use the office in your browser).")
            c.print(Panel(body, title="📞 The team needs your decision", border_style="yellow"))
        elif k == "approval_request":
            self.pending_approval = e["id"]
            c.print(Panel(f"{who(e['agent'])} wants to: {e.get('summary')}\nAnswer /allow or /deny",
                          title="Permission needed", border_style="yellow"))
        elif k in ("gate_resolved", "approval_resolved"):
            self.pending_gate = None if k == "gate_resolved" else self.pending_gate
            self.pending_approval = None if k == "approval_resolved" else self.pending_approval
            c.print(f"[dim]✔ answered ({e.get('by')}): {e.get('answer', 'allow' if e.get('allow') else 'deny')}[/]")
        elif k == "status" and e["state"] in ("budget_reached", "retries_exhausted", "done", "terminated"):
            msg = {"budget_reached": "💸 Budget reached – raise it with /budget <dollars>, or /quit.",
                   "retries_exhausted": "⚠️ The team hit repeated errors – send a message to nudge them.",
                   "done": "✅ Topic finished. Type a follow-up to keep building, or /quit.",
                   "terminated": "Session ended."}[e["state"]]
            c.print(f"[bold]{msg}[/]")
        elif k == "outputs":
            c.print(f"[green]Saved {len(e.get('files', []))} files to {e.get('dir')}[/]")
        elif k in ("error",):
            c.print(f"[red]Error: {e.get('message')}[/]")
        elif k == "notice":
            c.print(f"[dim]{e.get('text')}[/]")
        elif not self.verbose:
            return
        elif k == "sm_message":
            c.print(who("scrum_master"), Markdown(e.get("text", "")))
        elif k == "task_sent":
            c.print(f"{who(e['from'])} → {who(e['to'])}: [dim]{e.get('text', '')[:240]}[/]")
        elif k == "report":
            c.print(Panel(Markdown(e.get("text", "")), title=f"{who(e['from'])} → Scrum Master", title_align="left"))
        elif k == "agent_joined":
            c.print(f"[dim]{who(e['agent'])} joined the room[/]")
        elif k == "activity":
            c.print(f"[dim]   {display_name(e['agent'])}: {e.get('icon', '')} {e.get('text', '')}[/]")
        elif k == "human_message":
            c.print(f"[bold]🙋 You:[/] {e.get('text')}" + (" [dim](queued)[/]" if e.get("queued") else ""))
        elif k == "grader":
            if e.get("stage") == "end":
                c.print(f"🧪 Grader: [bold]{e.get('result')}[/] – {e.get('explanation', '')}")
        elif k == "cost" and e.get("list_cost_usd") is not None:
            pass


HELP = "Commands: /approve  /reject <why>  /feedback <text>  /allow  /deny  /budget <dollars>  /stop  /quit  (anything else is a message to the team)"


def command_loop(hub, printer: TerminalPrinter, done: threading.Event) -> None:
    """Read stdin and turn lines into commands (blocking; run in the main thread)."""
    printer.console.print(f"[dim]{HELP}[/]")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        cmd, _, arg = line.partition(" ")
        if cmd == "/quit":
            hub.command({"cmd": "finish"})
            break
        if cmd in ("/approve", "/reject", "/feedback"):
            if not printer.pending_gate:
                printer.console.print("[dim]No decision is waiting.[/]")
                continue
            hub.command({"cmd": "gate_answer", "id": printer.pending_gate, "decision": cmd[1:], "feedback": arg})
        elif cmd in ("/allow", "/deny"):
            if printer.pending_approval:
                hub.command({"cmd": "tool_confirm", "id": printer.pending_approval, "allow": cmd == "/allow"})
        elif cmd == "/budget":
            hub.command({"cmd": "raise_budget", "dollars": float(arg or 0)})
        elif cmd == "/stop":
            hub.command({"cmd": "interrupt"})
        elif cmd == "/help":
            printer.console.print(HELP)
        else:
            hub.command({"cmd": "chat", "text": line})
    done.set()
