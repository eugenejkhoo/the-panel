"""Filesystem layout: plugin root, panel home, project and pitch folders."""

import json
import os
import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PLUGIN_ROOT / "config"


def panel_home():
    """Global home for the ledger, user config and project-less pitches."""
    env = os.environ.get("THE_PANEL_HOME")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".claude" / "the-panel"


def plugin_version():
    try:
        manifest = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())
        return manifest["version"]
    except (OSError, ValueError, KeyError):
        from . import __version__

        return __version__


def _usable_dir(value):
    if not value or "${" in value:
        return None
    p = Path(value).expanduser()
    return p.resolve() if p.is_dir() else None


def resolve_project(arg=None):
    """The project being pitched, or None when there isn't a real one.

    Order: explicit --project, $CLAUDE_PROJECT_DIR, current directory. The home
    directory and filesystem root are never treated as a project.
    """
    p = _usable_dir(arg) or _usable_dir(os.environ.get("CLAUDE_PROJECT_DIR")) or Path.cwd().resolve()
    if p == Path.home().resolve() or p == Path(p.anchor):
        return None
    return p


def pitches_root(project):
    if project is None:
        return panel_home() / "pitches"
    return Path(project) / ".panel" / "pitches"


def project_ledger(project):
    if project is None:
        return None
    return Path(project) / ".panel" / "ledger.jsonl"


def global_ledger():
    return panel_home() / "ledger.jsonl"


def slugify(text, maxlen=40):
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    slug = slug[:maxlen].strip("-")
    return slug or "pitch"


def _read_meta(d):
    try:
        return json.loads((Path(d) / "meta.json").read_text())
    except (OSError, ValueError):
        return None


def list_pitches(project):
    """All pitch folders visible from this project (project first, then global)."""
    roots = []
    for r in (pitches_root(project), panel_home() / "pitches"):
        if r not in roots:
            roots.append(r)
    found = []
    for root in roots:
        if not root.is_dir():
            continue
        for d in sorted(root.iterdir()):
            meta = _read_meta(d) if d.is_dir() else None
            if meta:
                found.append((d, meta))
    return found


def find_pitch(ref, project):
    """Resolve a pitch by folder path, id, unique id prefix, or 'latest'."""
    if ref and Path(ref).expanduser().is_dir() and (Path(ref).expanduser() / "meta.json").exists():
        return Path(ref).expanduser().resolve()
    pitches = list_pitches(project)
    if not pitches:
        raise LookupError("no pitches found (looked in %s and %s)" % (pitches_root(project), panel_home() / "pitches"))
    if not ref or ref == "latest":
        return max(pitches, key=lambda pm: pm[1].get("created_at", ""))[0]
    exact = [d for d, m in pitches if m.get("id") == ref or d.name == ref]
    if exact:
        return exact[0]
    prefix = [d for d, m in pitches if d.name.startswith(ref) or ref in d.name]
    if len(prefix) == 1:
        return prefix[0]
    if len(prefix) > 1:
        raise LookupError("'%s' matches several pitches: %s" % (ref, ", ".join(d.name for d in prefix)))
    raise LookupError("no pitch matches '%s'" % ref)
