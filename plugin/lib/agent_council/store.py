"""Where the council keeps things, and the run folder's event log and state."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SHARED = PLUGIN_ROOT / "shared"
OFFICE_ASSETS = PLUGIN_ROOT / "office"

PLAYBOOK_FILES = {
    "process-lessons.md": "# Process lessons\n\nWhat the team has learned about how it works. "
                          "The Scrum Master merges new lessons in at every retrospective.\n\n## Whole team\n\n"
                          "## By role\n",
    "stakeholder-preferences.md": "# Stakeholder preferences\n\nWhat the stakeholder has said about their goals, "
                                  "constraints, risk appetite and taste. Never secrets or sensitive personal data.\n",
}


def _usable_dir(value: str | None) -> Path | None:
    if not value or "${" in value:
        return None
    p = Path(value).expanduser()
    return p.resolve() if p.is_dir() else None


def resolve_project(arg: str | None = None) -> Path | None:
    """The project folder Claude Code is working in, or None when there isn't a real one.

    Order: explicit --project, $CLAUDE_PROJECT_DIR, current directory. The home directory and the
    filesystem root never count as a project.
    """
    p = _usable_dir(arg) or _usable_dir(os.environ.get("CLAUDE_PROJECT_DIR")) or Path.cwd().resolve()
    if p == Path.home().resolve() or p == Path(p.anchor):
        return None
    return p


def council_home(project: Path | None) -> Path:
    env = os.environ.get("AGENT_COUNCIL_HOME")
    if env:
        return Path(env).expanduser()
    if project is not None:
        return project / ".agent-council"
    return Path.home() / ".claude" / "agent-council"


def slugify(text: str, limit: int = 40) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:limit].rstrip("-") or "topic")


def ensure_playbook(home: Path) -> Path:
    pb = home / "playbook"
    (pb / "topics").mkdir(parents=True, exist_ok=True)
    for name, text in PLAYBOOK_FILES.items():
        f = pb / name
        if not f.exists():
            f.write_text(text, encoding="utf-8")
    return pb


def new_run_dir(home: Path, slug: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    base = home / "runs" / ("%s-%s" % (stamp, slug))
    d, n = base, 2
    while d.exists():
        d = base.with_name("%s-%d" % (base.name, n))
        n += 1
    (d / "rounds").mkdir(parents=True)
    return d


def find_run(home: Path, ref: str | None) -> Path:
    """A run folder by path, by name under runs/, or the newest run when ref is empty."""
    if ref:
        p = Path(ref).expanduser()
        if (p / "run.json").is_file():
            return p.resolve()
        q = home / "runs" / ref
        if (q / "run.json").is_file():
            return q.resolve()
        raise SystemExit("No run called %r (looked in %s)" % (ref, home / "runs"))
    runs = list_runs(home)
    if not runs:
        raise SystemExit("No runs yet in %s" % (home / "runs"))
    return Path(runs[0]["dir"])


def list_runs(home: Path) -> list[dict]:
    out = []
    root = home / "runs"
    if not root.is_dir():
        return out
    for d in sorted(root.iterdir(), reverse=True):
        meta = d / "run.json"
        if not meta.is_file():
            continue
        try:
            state = json.loads(meta.read_text(encoding="utf-8"))
        except ValueError:
            continue
        out.append({"name": d.name, "dir": str(d.resolve()), "topic": state.get("topic", ""),
                    "done": bool(state.get("done")), "has_dossier": (d / "dossier.md").is_file()})
    return out


class Run:
    """One council run: run.json (state), events.jsonl (the office's event log) and the team files."""

    def __init__(self, path: Path):
        self.dir = Path(path).resolve()
        self.meta_path = self.dir / "run.json"
        if not self.meta_path.is_file():
            raise SystemExit("%s is not an Agent Council run folder (no run.json)" % self.dir)
        self.state = json.loads(self.meta_path.read_text(encoding="utf-8"))

    @classmethod
    def create(cls, path: Path, state: dict) -> "Run":
        (path / "run.json").write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
        (path / "events.jsonl").touch()
        return cls(path)

    def save(self) -> None:
        tmp = self.meta_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.meta_path)

    def next_id(self, prefix: str = "ev") -> str:
        self.state["ids"] = self.state.get("ids", 0) + 1
        return "%s-%04d" % (prefix, self.state["ids"])

    def emit(self, kind: str, **fields) -> dict:
        event = {"kind": kind, **{k: v for k, v in fields.items() if v is not None}, "ts": round(time.time(), 3)}
        with (self.dir / "events.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
        return event

    def events(self) -> list[dict]:
        out = []
        with (self.dir / "events.jsonl").open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        continue
        return out

    def append(self, name: str, text: str) -> None:
        with (self.dir / name).open("a", encoding="utf-8") as f:
            f.write(text)

    def round_file(self, phase: str, rnd: int, slug: str) -> Path:
        return self.dir / "rounds" / phase / ("r%d-%s.md" % (rnd, slug))
