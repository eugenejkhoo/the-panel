"""agent-council: bookkeeping for /agent-council:council.

The Scrum Master (the main Claude Code session) runs the meeting and calls these commands to keep
the run folder and the office's event log in step. Every command prints plain text or JSON.

    agent-council new --topic "..." [--title "Coffee Cart"] [--yes] [--quick] [--continue RUN]
    agent-council round DIR --phase frame --round 1 --mode heads_down --headline "..." --members a,b --task "..."
    agent-council collect DIR
    agent-council say DIR --text "..."
    agent-council human DIR --text "..."
    agent-council gate DIR --phase strategy --summary "..." --recommendation "..." --why "..." --option "A" --option "B"
    agent-council gate-answer DIR --decision approve|reject|feedback|auto [--note "..."]
    agent-council grade DIR --result satisfied|needs_revision --explanation "..."
    agent-council finish DIR
    agent-council office DIR [--catch-up] | office DIR --remember-url URL
    agent-council runs | playbook
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

from . import __version__, office
from .roster import MEMBERS, MODE_TITLES, MODES, PHASE_TITLES, PHASES, SM, member_keys, roster
from .store import SHARED, Run, council_home, ensure_playbook, find_run, list_runs, new_run_dir, resolve_project, slugify

DECIDED = re.compile(r"^\s*(✅|\**\s*decided\b)", re.I)
VOTE = re.compile(r"vote\W{0,6}(agree with reservations|agree|block)\b", re.I)
URL = re.compile(r"https?://[^\s)>\]\"'`]+")
OUTPUT_FILES = ["dossier.md", "decision-log.md", "transcript.md"]
MAX_INLINE = 200_000


def out(obj) -> None:
    if isinstance(obj, str):
        print(obj)
    else:
        print(json.dumps(obj, indent=2, ensure_ascii=False))


def run_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("dir", help="the run folder printed by `new`")


# ----------------------------------------------------------------------------------------- commands
def cmd_new(a) -> int:
    project = resolve_project(a.project)
    home = council_home(project)
    playbook = ensure_playbook(home)
    slug = slugify(a.slug or a.title or a.topic)
    short_title = (a.title or " ".join(w.capitalize() for w in slug.split("-")[:3])).strip()[:40]
    previous = None
    if a.continue_from:
        prev = find_run(home, a.continue_from)
        if not (prev / "dossier.md").is_file():
            raise SystemExit("%s has no dossier.md to build on" % prev)
        previous = prev
    d = new_run_dir(home, slug)
    state = {
        "version": __version__, "topic": a.topic.strip(), "slug": slug, "short_title": short_title,
        "created": dt.datetime.now().isoformat(timespec="seconds"), "project": str(project) if project else None,
        "home": str(home), "playbook": str(playbook), "autonomous": bool(a.yes), "quick": bool(a.quick),
        "continuing": previous is not None, "previous": str(previous) if previous else None,
        "current": {}, "collected": {}, "transcribed": [], "gates": 0, "grades": 0, "done": False, "ids": 0,
    }
    run = Run.create(d, state)
    shutil.copy2(SHARED / "rubric.md", d / "rubric.md")
    if previous:
        shutil.copy2(previous / "dossier.md", d / "previous-dossier.md")
    (d / "transcript.md").write_text("# Transcript\n\nTopic: %s\n\nStarted %s.\n" % (state["topic"], state["created"]),
                                     encoding="utf-8")
    (d / "decision-log.md").write_text("# Decision log\n\nTopic: %s\n" % state["topic"], encoding="utf-8")

    run.emit("session", session_id=d.name, topic=state["topic"], console_url="", autonomous=state["autonomous"],
             run_dir=str(d), continuing=state["continuing"], demo=False)
    run.emit("status", state="running")
    run.emit("activity", agent=SM, icon="🧠", text="Checking the team playbook", tool="read")
    if previous:
        run.emit("activity", agent=SM, icon="📖", text="Reading the previous dossier", tool="read")
    for key, m in MEMBERS.items():
        run.emit("agent_joined", agent=key, name=m["name"], thread_id=key, guest=False)
    run.save()
    out({
        "dir": str(d), "run": d.name, "today": dt.date.today().isoformat(),
        "playbook": {"dir": str(playbook), "process_lessons": str(playbook / "process-lessons.md"),
                     "stakeholder_preferences": str(playbook / "stakeholder-preferences.md"),
                     "topics": str(playbook / "topics")},
        "transcript": str(d / "transcript.md"), "decision_log": str(d / "decision-log.md"),
        "dossier": str(d / "dossier.md"), "rubric": str(d / "rubric.md"),
        "previous_dossier": str(d / "previous-dossier.md") if previous else None,
        "autonomous": state["autonomous"], "quick": state["quick"], "roster": roster(),
    })
    return 0


def cmd_round(a) -> int:
    run = Run(Path(a.dir))
    members = member_keys(a.members)
    if not members and a.mode in ("standup", "retro"):
        members = list(MEMBERS)
    run.emit("activity", agent=SM, icon="📌", text="Updating the office board", tool="write")
    run.emit("board", agent=SM, phase=a.phase, round=a.round, mode=a.mode, headline=a.headline[:80],
             participants=members)
    if a.mode == "wrap_up":
        run.emit("activity", agent=SM, icon="✍️", text="Writing dossier.md", tool="write", whiteboard=True)
    files = {}
    if a.task:
        if not members:
            raise SystemExit("--task needs --members")
        for key in members:
            run.emit("task_sent", id=run.next_id("task"), to=key, text=a.task, **{"from": SM})
        for key in members:
            run.emit("activity", agent=key, icon="💭", text="Thinking…", tool="thinking")
            files[key] = str(run.round_file(a.phase, a.round, MEMBERS[key]["slug"]))
    run.state["current"] = {"phase": a.phase, "round": a.round, "mode": a.mode, "headline": a.headline,
                            "members": members if a.task else []}
    run.save()
    if files:
        out({"phase": a.phase, "round": a.round, "mode": a.mode,
             "files": files, "note": "Write each member's reply verbatim to its file, then run collect."})
    else:
        out("BOARD: %s · round %s · %s" % (PHASE_TITLES[a.phase], a.round, MODE_TITLES[a.mode]))
    return 0


def _domains(text: str, limit: int) -> list[str]:
    seen = []
    for u in URL.findall(text):
        host = urlparse(u).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        if host and host not in seen:
            seen.append(host)
        if len(seen) >= limit:
            break
    return seen


def cmd_collect(a) -> int:
    run = Run(Path(a.dir))
    cur = run.state.get("current") or {}
    phase = a.phase or cur.get("phase")
    rnd = a.round if a.round is not None else cur.get("round")
    members = member_keys(a.members) or cur.get("members") or []
    if not phase or rnd is None or not members:
        raise SystemExit("Nothing to collect: start a round with --task first, or pass --phase, --round and --members")
    rkey = "%s/%s" % (phase, rnd)
    done = run.state.setdefault("collected", {}).setdefault(rkey, [])
    collected, missing, votes = [], [], []
    for key in members:
        path = run.round_file(phase, rnd, MEMBERS[key]["slug"])
        if key in done:
            continue
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            missing.append((key, path))
            continue
        text = path.read_text(encoding="utf-8").strip()
        if rkey not in run.state.setdefault("transcribed", []):
            mode = cur.get("mode") if cur.get("phase") == phase and cur.get("round") == rnd else None
            run.append("transcript.md", "\n## %s – Round %s%s\n" % (
                PHASE_TITLES.get(phase, phase), rnd, " (%s)" % MODE_TITLES.get(mode, mode) if mode else ""))
            run.state["transcribed"].append(rkey)
        if key == "researcher":
            hosts = _domains(text, 2)
            if hosts:
                run.emit("activity", agent=key, icon="🔎", text="Searching the web", tool="web_search")
            for h in hosts:
                run.emit("activity", agent=key, icon="📄", text="Reading %s" % h, tool="web_fetch")
        elif key in ("critic", "tech_advisor"):
            for h in _domains(text, 1):
                run.emit("activity", agent=key, icon="📄", text="Reading %s" % h, tool="web_fetch")
        run.emit("activity", agent=key, icon="✍️", text="Writing %s" % path.name, tool="write")
        run.emit("report", id=run.next_id("rep"), to=SM, text=text, **{"from": key})
        run.append("transcript.md", "\n### %s (`rounds/%s/%s`)\n\n%s\n" % (MEMBERS[key]["name"], phase, path.name, text))
        done.append(key)
        collected.append(key)
        m = VOTE.search(text)
        if m:
            votes.append("%s %s" % (MEMBERS[key]["name"], m.group(1).upper()))
    if collected:
        run.emit("activity", agent=SM, icon="✍️", text="Updating transcript.md", tool="write", whiteboard=True)
    run.save()
    lines = ["COLLECTED: %s" % (", ".join(MEMBERS[k]["name"] for k in collected) or "none")]
    if votes:
        lines.append("VOTES: %s" % " · ".join(votes))
    for key, path in missing:
        lines.append("MISSING: %s -> %s" % (MEMBERS[key]["name"], path))
    out("\n".join(lines))
    return 0


def cmd_say(a) -> int:
    run = Run(Path(a.dir))
    text = a.text.strip()
    if DECIDED.search(text):
        run.emit("activity", agent=SM, icon="✍️", text="Writing decision-log.md", tool="write", whiteboard=True)
    run.emit("sm_message", id=run.next_id("sm"), agent=SM, text=text)
    run.append("transcript.md", "\n**Scrum Master:** %s\n" % text)
    run.save()
    out("SAID")
    return 0


def cmd_human(a) -> int:
    run = Run(Path(a.dir))
    text = a.text.strip()
    run.emit("human_message", text=text, queued=False)
    run.append("transcript.md", "\n**[Human stakeholder]** %s\n" % text)
    run.save()
    out("LOGGED")
    return 0


def cmd_gate(a) -> int:
    run = Run(Path(a.dir))
    run.state["gates"] = run.state.get("gates", 0) + 1
    gid = "gate-%d" % run.state["gates"]
    run.emit("activity", agent=SM, icon="📞", text="Calling the stakeholder", tool="request_human_approval")
    run.emit("gate_request", id=gid, agent=SM, phase=a.phase, decision_summary=a.summary, options=a.option or [],
             team_recommendation=a.recommendation, consensus_status=a.consensus, why_human_needed=a.why)
    run.emit("status", state="requires_action")
    run.state["pending_gate"] = gid
    run.save()
    out("GATE: %s" % gid)
    return 0


def cmd_gate_answer(a) -> int:
    run = Run(Path(a.dir))
    gid = a.id or run.state.get("pending_gate")
    if not gid:
        raise SystemExit("No gate is waiting for an answer")
    note = (a.note or "").strip()
    if a.decision == "auto":
        answer, by = "APPROVED (nobody answered: the team proceeds with its recommendation, flagged as not human-approved)", "auto"
    else:
        label = {"approve": "APPROVED", "reject": "REJECTED", "feedback": "FEEDBACK"}[a.decision]
        answer, by = ("%s: %s" % (label, note) if note else label), "human"
    run.emit("status", state="running")
    run.emit("gate_resolved", id=gid, answer=answer, by=by)
    run.append("transcript.md", "\n**Stakeholder decision (%s):** %s\n" % (gid, answer))
    run.state["pending_gate"] = None
    run.save()
    out("ANSWER: %s" % answer)
    return 0


def cmd_grade(a) -> int:
    run = Run(Path(a.dir))
    it = a.iteration if a.iteration is not None else run.state.get("grades", 0)
    run.emit("grader", stage="start", iteration=it)
    run.emit("grader", stage="end", iteration=it, result=a.result, explanation=a.explanation or "")
    run.state["grades"] = it + 1
    run.save()
    out("GRADE %d: %s" % (it, a.result))
    return 0


def _outputs(run: Run) -> list[dict]:
    files = []
    for name in OUTPUT_FILES:
        p = run.dir / name
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            if len(text) > MAX_INLINE:
                text = text[:MAX_INLINE] + "\n\n…(cut for the office; the full file is in the run folder)"
            files.append({"name": name, "url": "", "content": text})
    return files


def cmd_finish(a) -> int:
    run = Run(Path(a.dir))
    warnings = []
    if not (run.dir / "dossier.md").is_file():
        warnings.append("WARNING: dossier.md is missing")
    if not run.state.get("done"):
        run.emit("status", state="end_turn")
        run.emit("outputs", dir=str(run.dir), files=_outputs(run))
        run.emit("status", state="done")
        run.state["done"] = True
        run.state["finished"] = dt.datetime.now().isoformat(timespec="seconds")
        run.save()
    result = office.build(run)
    result["warnings"] = warnings
    out(result)
    return 0


def cmd_office(a) -> int:
    given = Path(a.dir).expanduser() if a.dir else None
    if given is not None and (given / "run.json").is_file():
        run = Run(given)
    else:
        run = Run(find_run(council_home(resolve_project(a.project)), None if a.dir in ("", "latest") else a.dir))
    if a.remember_url:
        run.state["artifact_url"] = a.remember_url
        run.save()
        out("REMEMBERED: %s" % a.remember_url)
        return 0
    out(office.build(run, catch_up=a.catch_up))
    return 0


def cmd_runs(a) -> int:
    home = council_home(resolve_project(a.project))
    out({"home": str(home), "runs": list_runs(home)})
    return 0


def cmd_playbook(a) -> int:
    home = council_home(resolve_project(a.project))
    pb = ensure_playbook(home)
    files = sorted(str(p.relative_to(pb)) for p in pb.rglob("*.md"))
    out({"dir": str(pb), "files": files,
         "process_lessons": (pb / "process-lessons.md").read_text(encoding="utf-8")[:6000]})
    return 0


# --------------------------------------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="agent-council", description="Bookkeeping for the Agent Council skill.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="start a run")
    p.add_argument("--topic", required=True)
    p.add_argument("--title", help="a 1-3 word name for the topic, e.g. 'Coffee Cart'")
    p.add_argument("--slug")
    p.add_argument("--project")
    p.add_argument("--continue", dest="continue_from", metavar="RUN")
    p.add_argument("--yes", action="store_true", help="autonomous: nobody answers gates")
    p.add_argument("--quick", action="store_true")
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("round", help="change the board and hand out tasks")
    run_arg(p)
    p.add_argument("--phase", required=True, choices=PHASES)
    p.add_argument("--round", type=int, default=1)
    p.add_argument("--mode", required=True, choices=MODES)
    p.add_argument("--headline", required=True)
    p.add_argument("--members", help="comma-separated: product-leader,strategist,researcher,critic,operator,tech-advisor")
    p.add_argument("--task", help="one-line summary of the task the members get")
    p.set_defaults(func=cmd_round)

    p = sub.add_parser("collect", help="file the members' replies for the current round")
    run_arg(p)
    p.add_argument("--phase", choices=PHASES)
    p.add_argument("--round", type=int)
    p.add_argument("--members")
    p.set_defaults(func=cmd_collect)

    p = sub.add_parser("say", help="a Scrum Master message to the room")
    run_arg(p)
    p.add_argument("--text", required=True)
    p.set_defaults(func=cmd_say)

    p = sub.add_parser("human", help="a message from the stakeholder")
    run_arg(p)
    p.add_argument("--text", required=True)
    p.set_defaults(func=cmd_human)

    p = sub.add_parser("gate", help="ask the stakeholder to decide")
    run_arg(p)
    p.add_argument("--phase", required=True, choices=PHASES + ["other"])
    p.add_argument("--summary", required=True)
    p.add_argument("--recommendation", required=True)
    p.add_argument("--why", required=True)
    p.add_argument("--option", action="append")
    p.add_argument("--consensus", choices=["unanimous", "majority_with_reservations", "deadlocked"])
    p.set_defaults(func=cmd_gate)

    p = sub.add_parser("gate-answer", help="record the stakeholder's answer")
    run_arg(p)
    p.add_argument("--decision", required=True, choices=["approve", "reject", "feedback", "auto"])
    p.add_argument("--note")
    p.add_argument("--id")
    p.set_defaults(func=cmd_gate_answer)

    p = sub.add_parser("grade", help="record a grader verdict")
    run_arg(p)
    p.add_argument("--result", required=True, choices=["satisfied", "needs_revision"])
    p.add_argument("--explanation")
    p.add_argument("--iteration", type=int)
    p.set_defaults(func=cmd_grade)

    p = sub.add_parser("finish", help="close the run and build the office replay")
    run_arg(p)
    p.set_defaults(func=cmd_finish)

    p = sub.add_parser("office", help="build the office replay for a run (folder, name, or 'latest')")
    p.add_argument("dir", nargs="?", default="")
    p.add_argument("--catch-up", action="store_true", help="show earlier phases instantly, play the latest one")
    p.add_argument("--remember-url", metavar="URL")
    p.add_argument("--project")
    p.set_defaults(func=cmd_office)

    p = sub.add_parser("runs", help="list runs")
    p.add_argument("--project")
    p.set_defaults(func=cmd_runs)

    p = sub.add_parser("playbook", help="where the team's lessons live")
    p.add_argument("--project")
    p.set_defaults(func=cmd_playbook)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
