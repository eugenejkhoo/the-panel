"""Where the council's resource IDs come from: claude-lock.json (written by `ant apply`) or env vars."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK_FILE = ROOT / "claude-lock.json"
RUNS_DIR = ROOT / "runs"

AGENT_FILE = "agents/scrum-master.md"
ENVIRONMENT_FILE = "environments/council.yaml"
MEMORY_STORE_FILE = "memory_stores/team-playbook.yaml"


class ConfigError(RuntimeError):
    pass


@dataclass
class CouncilIds:
    agent_id: str
    environment_id: str
    memory_store_id: str | None


def _lock_resources(lock_path: Path) -> dict[str, dict]:
    if not lock_path.exists():
        return {}
    data = json.loads(lock_path.read_text())
    resources = data.get("resources", {}) if isinstance(data, dict) else {}
    # Keys look like "./agents/scrum-master.md"; normalise so either spelling matches.
    return {k.removeprefix("./"): v for k, v in resources.items() if isinstance(v, dict)}


def load_ids(lock_path: Path = LOCK_FILE) -> CouncilIds:
    res = _lock_resources(lock_path)

    def pick(env: str, key: str) -> str | None:
        return os.environ.get(env) or (res.get(key) or {}).get("id")

    agent_id = pick("COUNCIL_AGENT_ID", AGENT_FILE)
    env_id = pick("COUNCIL_ENVIRONMENT_ID", ENVIRONMENT_FILE)
    store_id = pick("COUNCIL_MEMORY_STORE_ID", MEMORY_STORE_FILE)
    if not agent_id or not env_id:
        raise ConfigError(
            "Couldn't find the council's agent and environment IDs. Run\n"
            "  ant apply agents/scrum-master.md environments/council.yaml memory_stores/team-playbook.yaml\n"
            f"from {ROOT} (it writes claude-lock.json), or set COUNCIL_AGENT_ID and COUNCIL_ENVIRONMENT_ID."
        )
    return CouncilIds(agent_id=agent_id, environment_id=env_id, memory_store_id=store_id)


def console_url(session_id: str) -> str:
    workspace = os.environ.get("COUNCIL_WORKSPACE", "default")
    return f"https://platform.claude.com/workspaces/{workspace}/sessions/{session_id}"
