"""The `ant apply` resource files are valid and consistent with the app's roster."""
from pathlib import Path

import pytest
import yaml

from council.roles import ROLES

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "agents"
ALLOWED_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}
KNOWN_TOOLS = {"bash", "read", "write", "edit", "glob", "grep", "web_search", "web_fetch"}
WEB_ALLOWED = {"Researcher", "Critic", "Tech Advisor"}


def load(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path.name} must start with YAML frontmatter"
    _, front, body = text.split("---\n", 2)
    return yaml.safe_load(front), body


AGENT_FILES = sorted(AGENTS.glob("*.md"))


def test_one_file_per_role():
    assert {f"agents/{p.name}" for p in AGENT_FILES} == {r["file"] for r in ROLES.values()}


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.name)
def test_agent_file(path: Path):
    meta, body = load(path)
    assert meta["name"] and meta["description"]
    assert meta["model"]["id"] in ALLOWED_MODELS
    assert len(body.strip()) > 400, "the system prompt is the body of the file"
    toolset = next(t for t in meta["tools"] if t["type"] == "agent_toolset_20260401")
    assert toolset["default_config"]["permission_policy"]["type"] == "auto"
    configs = {c["name"]: c["enabled"] for c in toolset.get("configs", [])}
    assert set(configs) <= KNOWN_TOOLS
    web = configs.get("web_search", True) or configs.get("web_fetch", True)
    assert web == (meta["name"] in WEB_ALLOWED), f"web access for {meta['name']}"
    # written deliverables only, and no impersonation of real people
    lower = body.lower()
    assert "written" in lower
    for real in ("steve jobs", "jensen", "huang", "elon"):
        assert real not in lower


def test_names_match_the_roster():
    names = {load(p)[0]["name"] for p in AGENT_FILES}
    assert names == {r["name"] for r in ROLES.values()}


def test_only_the_scrum_master_coordinates():
    for path in AGENT_FILES:
        meta, _ = load(path)
        if path.name == "scrum-master.md":
            continue
        assert "multiagent" not in meta, f"{path.name}: only the coordinator may delegate (one level deep)"


def test_scrum_master_roster_and_workflows():
    meta, body = load(AGENTS / "scrum-master.md")
    ma = meta["multiagent"]
    assert ma["type"] == "multiagent_20261001"
    roster = ma["subagents"]["predefined_agents"]
    assert len(roster) == 6 and len(set(roster)) == 6
    for ref in roster + ma["workflows"]["predefined_agents"]:
        assert (AGENTS / ref).resolve().is_file(), ref
    assert "./scrum-master.md" not in roster
    assert ma["workflows"]["predefined_agents"] == ["./researcher.md"]
    assert "board.json" in body and "✅ Decided:" in body


def test_gate_tool_schema():
    meta, _ = load(AGENTS / "scrum-master.md")
    tool = next(t for t in meta["tools"] if t["type"] == "custom")
    assert tool["name"] == "request_human_approval"
    schema = tool["input_schema"]
    assert schema["type"] == "object"
    assert set(schema["required"]) <= set(schema["properties"])
    assert {"frame", "research", "strategy", "build_out", "retro"} <= set(schema["properties"]["phase"]["enum"])
    for word in ("APPROVED", "REJECTED", "FEEDBACK", "NO_HUMAN_AVAILABLE"):
        assert word in tool["description"]


def test_environment_and_memory_store():
    env = yaml.safe_load((ROOT / "environments" / "council.yaml").read_text())
    assert env["config"]["type"] == "cloud"
    assert env["config"]["networking"]["type"] == "unrestricted"
    store = yaml.safe_load((ROOT / "memory_stores" / "team-playbook.yaml").read_text())
    assert store["name"] == "team-playbook" and "process-lessons.md" in store["description"]
