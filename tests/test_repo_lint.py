"""Repository rules that keep the plugin safe and consistent."""

import json
import re
import subprocess
import sys
import unittest

from helpers import ROOT, SEATS, cfg

PANELISTS = SEATS


def frontmatter(path):
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "%s has no frontmatter" % path
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"')
    return fm, text[m.end():]


class Lint(unittest.TestCase):
    def test_no_dollar_digit_in_skills_or_agents(self):
        # `$` + digit is eaten by argument substitution in skill bodies.
        for path in list((ROOT / "skills").rglob("*.md")) + list((ROOT / "agents").glob("*.md")):
            for i, line in enumerate(path.read_text().splitlines(), 1):
                self.assertIsNone(re.search(r"\$\d", line), "%s:%d uses $<digit>: %s" % (path.name, i, line))

    def test_every_seat_has_an_agent_and_config(self):
        c = cfg()
        for seat in PANELISTS:
            self.assertIn(seat, c["seats"])
            path = ROOT / "agents" / ("%s.md" % seat)
            self.assertTrue(path.exists(), path)
        self.assertTrue((ROOT / "agents" / "analyst.md").exists())

    def test_panelists_are_read_only_and_isolated(self):
        for seat in PANELISTS:
            fm, body = frontmatter(ROOT / "agents" / ("%s.md" % seat))
            self.assertEqual(fm.get("name"), seat)
            tools = {t.strip() for t in fm.get("tools", "").split(",")}
            self.assertEqual(tools, {"Read", "Glob", "Grep"}, seat)
            self.assertEqual(fm.get("omitClaudeMd"), "true", seat)
            self.assertNotIn("memory", fm, seat)
            self.assertTrue(fm.get("description", "").startswith("Internal to /the-panel:pitch"), seat)
            self.assertIn("BEGIN PANEL CONTRACT", body)

    def test_real_names_only_in_internal_notes(self):
        names = [n for n in cfg()["denylist"]]
        pattern = re.compile(r"(?<![\w])(" + "|".join(re.escape(n) for n in names) + r")(?![\w])", re.I)
        for path in list((ROOT / "agents").glob("*.md")) + list((ROOT / "skills").rglob("*.md")):
            for i, line in enumerate(path.read_text().splitlines(), 1):
                if pattern.search(line):
                    self.assertIn("Internal note (never voice this)", line, "%s:%d mentions a real name" % (path.name, i))

    def test_contract_in_sync(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "sync.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_manifests_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(plugin["name"], "the-panel")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])
        self.assertEqual(market["plugins"][0]["source"], "./")
        from the_panel import __version__
        self.assertEqual(plugin["version"], __version__)

    def test_skill_commands_exist(self):
        from the_panel.cli import build_parser
        cmds = set(build_parser()._subparsers._group_actions[0].choices)
        for path in (ROOT / "skills").rglob("SKILL.md"):
            text = path.read_text()
            used = re.findall(r'scripts/the-panel"? ([a-z-]+)', text)
            self.assertTrue(used, path)
            for cmd in used:
                self.assertIn(cmd, cmds, "%s references unknown command %s" % (path, cmd))
            self.assertNotIn("bin/the-panel", text)

    def test_engine_script_is_executable(self):
        import os
        self.assertTrue(os.access(str(ROOT / "scripts" / "the-panel"), os.X_OK))

    def test_claude_ai_compatible(self):
        # claude.ai / Cowork refuse plugins with a top-level bin/ directory, and
        # outside Claude Code skills may only use the Agent Skills spec fields.
        self.assertFalse((ROOT / "bin").exists(), "top-level bin/ breaks claude.ai and Cowork installs")
        allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
        for path in (ROOT / "skills").rglob("SKILL.md"):
            fm, _ = frontmatter(path)
            self.assertLessEqual(set(fm), allowed, "%s uses non-spec frontmatter %s" % (path, set(fm) - allowed))
        for junk in (".DS_Store", "Thumbs.db", "desktop.ini"):
            self.assertFalse(list(ROOT.rglob(junk)), junk)


    def test_dashboard_page_is_safe(self):
        page = (ROOT / "dashboard" / "index.html").read_text()
        self.assertTrue(page.startswith('<meta name="dash-one-writer">'))
        # Values from the store are shown with textContent only.
        for bad in ("innerHTML", ".html(", "insertAdjacentHTML", "outerHTML", "eval(", "new Function"):
            self.assertNotIn(bad, page)
        self.assertNotRegex(page, r"<script[^>]+src=")
        store = json.loads((ROOT / "dashboard" / "store.json").read_text())
        from the_panel import dashboard
        paths = [d["data"]["source"]["path"] for d in store["docs"] if d["collection"] == "datasets"]
        self.assertEqual(paths, [dashboard.COLLECTION])
        self.assertEqual(len(dashboard.COLLECTION.split("/")) % 2, 1, "a store source must name a collection")

if __name__ == "__main__":
    unittest.main()
