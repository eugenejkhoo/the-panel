"""The Claude Code plugin (plugin/): its engine, its replay builder, and repository rules that keep it installable."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
ENGINE = PLUGIN / "scripts" / "agent-council"
sys.path.insert(0, str(PLUGIN / "lib"))

from agent_council import __version__  # noqa: E402
from agent_council.cli import build_parser  # noqa: E402
from agent_council.office import pace  # noqa: E402

MEMBERS = {"product-leader", "strategist", "researcher", "critic", "operator", "tech-advisor"}
WEB = {"researcher", "critic", "tech-advisor"}
SPEC_SKILL_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "%s has no frontmatter" % path
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"')
    return fm, text[m.end():]


@pytest.fixture()
def engine(tmp_path, monkeypatch):
    env = {"AGENT_COUNCIL_HOME": str(tmp_path / "home"), "PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}

    def call(*args, ok=True):
        r = subprocess.run([sys.executable, str(ENGINE), *args], capture_output=True, text=True, env=env, cwd=tmp_path)
        if ok:
            assert r.returncode == 0, r.stderr
        return r
    return call


def test_a_run_from_start_to_replay(engine, tmp_path):
    started = json.loads(engine("new", "--topic", "Should I start a weekend coffee cart?", "--title", "Coffee Cart").stdout)
    d = Path(started["dir"])
    assert {m["agent"] for m in started["roster"]} == {"agent-council:" + s for s in MEMBERS}
    assert Path(started["playbook"]["process_lessons"]).is_file() and (d / "rubric.md").is_file()

    engine("round", str(d), "--phase", "frame", "--round", "1", "--mode", "standup", "--headline", "Frame it")
    files = json.loads(engine("round", str(d), "--phase", "frame", "--round", "1", "--mode", "heads_down",
                              "--headline", "Round 1", "--members", "product-leader,critic", "--task", "Positions").stdout)["files"]
    Path(files["product_leader"]).parent.mkdir(parents=True, exist_ok=True)
    Path(files["product_leader"]).write_text("**Position:** go bold.\n\n**Vote:** AGREE")
    first = engine("collect", str(d)).stdout
    assert "COLLECTED: Product Leader" in first and "MISSING: Critic" in first
    Path(files["critic"]).write_text("Permits first: https://www.example.gov/permits\n\n**Vote:** BLOCK: no permit data")
    second = engine("collect", str(d)).stdout
    assert "COLLECTED: Critic" in second and "VOTES: Critic BLOCK" in second
    assert "COLLECTED: none" in engine("collect", str(d)).stdout  # nothing is filed twice

    engine("say", str(d), "--text", "✅ Decided: test it for 12 weeks")
    engine("human", str(d), "--text", "Keep it under 3,500 dollars")
    assert engine("gate", str(d), "--phase", "strategy", "--summary", "Rent a cart", "--recommendation", "B",
                  "--why", "Your money", "--option", "A", "--option", "B").stdout.strip() == "GATE: gate-1"
    assert engine("gate-answer", str(d), "--decision", "feedback", "--note", "cap it").stdout.strip() == "ANSWER: FEEDBACK: cap it"
    engine("grade", str(d), "--result", "satisfied", "--explanation", "All met.")
    (d / "dossier.md").write_text("# Dossier\n")
    built = json.loads(engine("finish", str(d)).stdout)

    events = [json.loads(line) for line in (d / "events.jsonl").read_text().splitlines()]
    kinds = [e["kind"] for e in events]
    for kind in ("session", "agent_joined", "board", "task_sent", "report", "sm_message", "human_message",
                 "gate_request", "gate_resolved", "grader", "outputs", "status"):
        assert kind in kinds, kind
    assert "budget_usd" not in events[0], "plan runs have no budget, so the office hides the cost meter"
    assert kinds.count("report") == 2 and kinds[-1] == "status" and events[-1]["state"] == "done"
    assert any(e["kind"] == "activity" and e.get("text") == "Reading example.gov" for e in events)
    transcript = (d / "transcript.md").read_text()
    assert transcript.count("## Frame – Round 1") == 1 and "go bold" in transcript and "[Human stakeholder]" in transcript

    office = Path(built["dir"])
    story = json.loads((office / "events.json").read_text())
    assert [e["t"] for e in story] == sorted(e["t"] for e in story) and "ts" not in story[0]
    index = (office / "index.html").read_text()
    assert index.startswith("<!doctype html>") and "window.OFFICE_STORY" in index and "</script>" not in index.split("window.OFFICE_STORY", 1)[1].split(";</script>", 1)[0]
    artifact = (office / "artifact.html").read_text()
    assert artifact.startswith("<title>Council: Coffee Cart</title>") and "<body" not in artifact
    assert 'data-story="events.json" data-mode="replay"' in artifact
    for name in built["files"]:
        assert (office / name).is_file(), name
    assert json.loads(engine("runs").stdout)["runs"][0]["done"] is True
    assert json.loads(engine("office", "latest", "--catch-up").stdout)["events"] == len(story)


def test_the_inline_story_cannot_close_its_script_tag(engine):
    d = Path(json.loads(engine("new", "--topic", "x").stdout)["dir"])
    engine("say", str(d), "--text", "</script><script>window.__x=1</script> <!-- hi")
    index = Path(json.loads(engine("office", str(d)).stdout)["index"]).read_text()
    inline = index.split("window.OFFICE_STORY = ", 1)[1].split(";</script>", 1)[0]
    assert "</script" not in inline and "<!--" not in inline


def test_bad_input_is_refused(engine):
    d = json.loads(engine("new", "--topic", "x").stdout)["dir"]
    assert engine("round", d, "--phase", "frame", "--mode", "heads_down", "--headline", "h", "--members", "intern",
                  "--task", "t", ok=False).returncode != 0
    assert engine("round", d, "--phase", "lunch", "--mode", "standup", "--headline", "h", ok=False).returncode != 0
    assert engine("gate-answer", d, "--decision", "approve", ok=False).returncode != 0  # no gate is waiting


def test_pacing_reads_like_a_meeting():
    story = pace([{"kind": "session", "ts": 1}, {"kind": "board", "ts": 2},
                  {"kind": "report", "text": "x" * 2000, "ts": 3}, {"kind": "gate_resolved", "ts": 4}])
    gaps = [b["t"] - a["t"] for a, b in zip(story, story[1:])]
    assert story[0]["t"] == 0 and all(1.0 <= g <= 3.6 for g in gaps)


# ------------------------------------------------------------------------------------ repository rules
def test_manifests_agree():
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert plugin["name"] == market["plugins"][0]["name"] == "agent-council"
    assert market["plugins"][0]["source"] == "./plugin"
    assert plugin["version"] == __version__


def test_members_are_read_only_and_share_the_contract():
    agents = {p.stem: p for p in (PLUGIN / "agents").glob("*.md")}
    assert set(agents) == MEMBERS | {"grader"}
    for slug, path in agents.items():
        fm, body = frontmatter(path)
        assert fm["name"] == slug
        assert fm["description"].startswith("Internal to /agent-council:council"), slug
        tools = {t.strip() for t in fm["tools"].split(",")}
        expected = {"Read", "Glob", "Grep"} | ({"WebSearch", "WebFetch"} if slug in WEB else set())
        assert tools == expected, slug
        assert fm.get("omitClaudeMd") == "true", slug
        if slug != "grader":
            assert "BEGIN COUNCIL CONTRACT" in body, slug
    r = subprocess.run([sys.executable, str(PLUGIN / "tools" / "sync.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_skills_are_portable_and_only_use_real_commands():
    commands = set(build_parser()._subparsers._group_actions[0].choices)
    skills = list((PLUGIN / "skills").rglob("SKILL.md"))
    assert {p.parent.name for p in skills} == {"council", "office", "playbook"}
    for path in skills:
        fm, body = frontmatter(path)
        assert set(fm) <= SPEC_SKILL_FIELDS, "%s uses non-spec frontmatter %s" % (path, set(fm) - SPEC_SKILL_FIELDS)
        assert fm["name"] == path.parent.name
        assert 'Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/agent-council" *)' in fm["allowed-tools"]
        used = set(re.findall(r'scripts/agent-council"? ([a-z-]+)', path.read_text())) - {"<command>"}
        assert used <= commands, "%s uses unknown commands %s" % (path, used - commands)
        council_cmds = re.findall(r"`(new|round|collect|say|human|gate|gate-answer|grade|finish|office|runs|playbook) DIR", body)
        assert set(council_cmds) <= commands


def test_no_dollar_digit_and_nothing_escapes_the_plugin():
    # `$` + digit is eaten by argument substitution in skill bodies; paths above the plugin root aren't installed.
    for path in list((PLUGIN / "skills").rglob("*.md")) + list((PLUGIN / "agents").glob("*.md")):
        text = path.read_text()
        assert not re.search(r"\$\d", text), path
        assert "../" not in text, path
    assert not (PLUGIN / "bin").exists(), "a bin/ folder stops claude.ai and Cowork from installing the plugin"
    assert ENGINE.stat().st_mode & 0o111, "the engine launcher must be executable"
    assert not list(PLUGIN.rglob(".DS_Store"))
