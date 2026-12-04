"""Turn a run's event log into a self-contained office replay (a folder you can open or publish)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .store import OFFICE_ASSETS, Run

ASSETS = ["office.css", "layout.js", "office.js", "standalone-player.js", "vendor/marked.min.js", "vendor/purify.min.js"]
SCRIPTS = ["vendor/marked.min.js", "vendor/purify.min.js", "layout.js", "standalone-player.js", "office.js"]

# Seconds of replay time before each kind of event: real runs take minutes between events, a replay
# should read like a meeting.
DELAY = {"session": 0.0, "status": 0.3, "activity": 0.7, "agent_joined": 0.9, "board": 1.1, "task_sent": 0.45,
         "sm_message": 1.1, "human_message": 1.1, "gate_request": 1.0, "gate_resolved": 3.5, "grader": 2.0,
         "outputs": 0.6, "notice": 0.5, "cost": 0.2, "workflow": 0.8, "thread_status": 0.3}


def pace(events: list[dict]) -> list[dict]:
    """Give each event a replay time `t`, and drop the bookkeeping fields the office doesn't need."""
    out, t = [], 0.0
    for i, e in enumerate(events):
        e = {k: v for k, v in e.items() if k not in ("ts", "seq")}
        kind = e.get("kind")
        if kind == "report":
            delay = 0.9 + min(1.6, len(str(e.get("text", ""))) / 450)
        elif kind == "activity" and e.get("agent") != "scrum_master":
            delay = 0.5
        else:
            delay = DELAY.get(kind, 0.6)
        if i == 0:
            delay = 0.0
        t = round(t + delay, 2)
        out.append({"t": t, **e})
    return out


def _body_markup() -> str:
    html = (OFFICE_ASSETS / "index.html").read_text(encoding="utf-8")
    start, end = html.index("<body>") + len("<body>"), html.index("</body>")
    return html[start:end].strip("\n")


def _inline_json(data) -> str:
    # Safe inside a <script> element: no "</script>" or HTML comment openers can appear.
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


def build(run: Run, *, catch_up: bool = False) -> dict:
    """Write RUN/office/ and return what the skill needs to open or publish it."""
    out = run.dir / "office"
    if out.exists():
        shutil.rmtree(out)
    (out / "vendor").mkdir(parents=True)
    for name in ASSETS:
        shutil.copy2(OFFICE_ASSETS / name, out / name)
    story = pace(run.events())
    (out / "events.json").write_text(json.dumps(story, ensure_ascii=False), encoding="utf-8")

    title = "Council: %s" % run.state.get("short_title", "Topic")
    body = _body_markup()
    player_attrs = 'data-mode="replay"%s' % (' data-catchup="1"' if catch_up else "")

    def script_tags(story_attr: str) -> str:
        tags = []
        for s in SCRIPTS:
            extra = (" %s %s" % (story_attr, player_attrs)).rstrip() if s == "standalone-player.js" else ""
            tags.append('<script src="%s"%s></script>' % (s, extra))
        return "\n".join(tags)

    # index.html carries the story inline, so it opens straight from disk (file://) with no server.
    (out / "index.html").write_text(
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n<title>%s</title>\n"
        "<link rel=\"stylesheet\" href=\"office.css\">\n</head>\n<body>\n%s\n<script>window.OFFICE_STORY = %s;</script>\n%s\n"
        "</body>\n</html>\n" % (title, body, _inline_json(story), script_tags("")),
        encoding="utf-8")
    # artifact.html is content only (the Artifact host adds the document around it) and fetches the story.
    (out / "artifact.html").write_text(
        "<title>%s</title>\n<link rel=\"stylesheet\" href=\"office.css\">\n%s\n%s\n" % (
            title, body, script_tags('data-story="events.json"')),
        encoding="utf-8")

    files = {name: name for name in ASSETS + ["events.json"]}
    run.state["office"] = {"built_events": len(story)}
    run.save()
    return {"dir": str(out), "index": str(out / "index.html"), "artifact": str(out / "artifact.html"),
            "root": str(out), "files": files, "title": title, "events": len(story),
            "artifact_url": run.state.get("artifact_url", "")}
