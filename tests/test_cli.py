import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, SEATS, cfg
from the_panel import ledger
from the_panel.cli import main


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.project = tempfile.mkdtemp()
        self.old = {k: os.environ.get(k) for k in ("THE_PANEL_HOME", "CLAUDE_PROJECT_DIR")}
        os.environ["THE_PANEL_HOME"] = self.home
        os.environ["CLAUDE_PROJECT_DIR"] = self.project
        self.cwd = os.getcwd()
        os.chdir(self.project)

    def tearDown(self):
        os.chdir(self.cwd)
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.home, ignore_errors=True)
        shutil.rmtree(self.project, ignore_errors=True)

    def new(self, *extra):
        code, out, err = run("new", "--project", self.project, "--slug", "PantryPal", *extra)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def stage(self, d, floor=True, skip=()):
        d = Path(d)
        shutil.copy(str(FIXTURES / "dossier.json"), str(d / "dossier.json"))
        shutil.copy(str(FIXTURES / "brief.json"), str(d / "brief.json"))
        code, out, err = run("prepare", str(d))
        self.assertEqual(code, 0, err)
        for s in SEATS:
            if s in skip:
                continue
            # wrap one in prose + fences, as an agent might
            text = (FIXTURES / ("r1_%s.json" % s)).read_text()
            if s == "hawk":
                text = "Here is my verdict:\n```json\n%s\n```" % text
            (d / "r1" / ("%s.json" % s)).write_text(text)
        if floor:
            for s in ("hawk", "moonshot", "visionary"):
                shutil.copy(str(FIXTURES / ("floor_%s.json" % s)), str(d / "floor" / ("%s.json" % s)))

    def test_full_pitch(self):
        info = self.new("--id", "t1")
        self.assertEqual([s["id"] for s in info["seats"]], SEATS)
        self.assertEqual(info["seats"][0]["agent"], "the-panel:visionary")
        d = Path(info["dir"])
        self.stage(d)
        self.assertTrue((d / "dossier.md").exists() and (d / "brief.md").exists() and (d / "insider.md").exists())
        code, out, _ = run("validate", str(d))
        self.assertEqual(code, 0, out)
        code, out, _ = run("floor-sheet", str(d))
        self.assertIn("FLOOR: READY", out)
        code, out, err = run("finalize", str(d))
        self.assertEqual(code, 0, err)
        self.assertIn("PANEL SCORE", out)
        self.assertIn("Rosa Delgado", out)
        rep = (d / "report.md").read_text()
        self.assertIn("Panel Score", rep)
        self.assertNotIn("{", rep.split("## Method")[0].replace("{ ", ""))  # no unrendered placeholders
        score = json.loads((d / "score.json").read_text())
        self.assertEqual(score["n"], 7)
        self.assertEqual(score["in_count"], 4)  # moonshot came in on the floor
        rows = ledger.read(Path(self.project) / ".panel" / "ledger.jsonl")
        self.assertEqual(len(rows), 1)
        # idempotent
        run("finalize", str(d))
        self.assertEqual(len(ledger.read(Path(self.project) / ".panel" / "ledger.jsonl")), 1)
        self.assertEqual(len(ledger.read(Path(self.home) / "ledger.jsonl")), 1)
        code, out, _ = run("leaderboard", "--project", self.project)
        self.assertIn("PantryPal", out)
        code, out, _ = run("show", "t1", "--project", self.project)
        self.assertIn("PANEL SCORE", out)

    def test_missing_seat_blocks_unless_allowed(self):
        d = Path(self.new()["dir"])
        self.stage(d, skip=("insider",))
        code, out, _ = run("validate", str(d))
        self.assertEqual(code, 1)
        self.assertIn("r1/insider: MISSING", out)
        code, _, err = run("finalize", str(d))
        self.assertEqual(code, 1)
        code, out, err = run("finalize", str(d), "--allow-missing")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads((d / "score.json").read_text())["n"], 6)

    def test_sealed_and_all_out_skip_floor(self):
        d = Path(self.new("--sealed")["dir"])
        self.stage(d, floor=False)
        _, out, _ = run("floor-sheet", str(d))
        self.assertIn("SKIP", out)
        d2 = Path(self.new()["dir"])
        self.stage(d2, floor=False)
        for s in SEATS:
            p = d2 / "r1" / ("%s.json" % s)
            v = json.loads(p.read_text().split("```json\n")[-1].split("\n```")[0])
            v.update(vote="OUT", amount_usd=0, post_money_usd=0, instrument="none", terms=[])
            p.write_text(json.dumps(v))
        _, out, _ = run("floor-sheet", str(d2))
        self.assertIn("nobody is IN", out)
        _, out, _ = run("finalize", str(d2))
        self.assertIn("EVERYONE'S OUT", out)

    def test_rebut_flow(self):
        d = Path(self.new("--id", "orig")["dir"])
        self.stage(d)
        run("finalize", str(d))
        code, out, err = run("objections", "orig", "--project", self.project)
        self.assertEqual(code, 0, err)
        self.assertIn("O1 [", out)
        code, out, err = run("new", "--project", self.project, "--parent", "orig")
        self.assertEqual(code, 0, err)
        info = json.loads(out)
        self.assertEqual(info["mode"], "rebut")
        d2 = Path(info["dir"])
        self.assertTrue((d2 / "previous.md").exists())
        self.assertIn("Harlan Graves", (d2 / "previous.md").read_text())
        dossier = json.loads((d2 / "dossier.json").read_text())
        dossier["evidence"].append({"id": "D5", "claim": "6-week beta: 41% week-4 retention (n=60)", "grade": 2})
        dossier["rebuttals"] = [{"objection": "No retention data", "answer": "Ran the beta.", "evidence": ["D5"]}]
        (d2 / "dossier.json").write_text(json.dumps(dossier))
        code, out, err = run("prepare", str(d2))
        self.assertEqual(code, 0, err)
        self.assertIn("Rebuttals", (d2 / "dossier.md").read_text())
        for s in SEATS:
            v = json.loads((FIXTURES / ("r1_%s.json" % s)).read_text())
            if s == "hawk":
                v.update(vote="IN", amount_usd=100000, post_money_usd=4000000, instrument="royalty")
            (d2 / "r1" / ("%s.json" % s)).write_text(json.dumps(v))
        code, out, err = run("finalize", str(d2))
        self.assertEqual(code, 0, err)
        self.assertIn("Since last", out)
        score = json.loads((d2 / "score.json").read_text())
        self.assertEqual(score["delta"]["parent_id"], "orig")
        code, out, _ = run("leaderboard", "--project", self.project)
        self.assertIn("2     ", out)  # two tries for the same idea

    def test_dashboard_documents(self):
        from the_panel import dashboard
        d = Path(self.new("--id", "dash1")["dir"])
        self.stage(d)
        run("finalize", str(d))
        code, out, err = run("dashboard", "doc", "dash1", "--project", self.project)
        self.assertEqual(code, 0, err)
        self.assertIn("COLLECTION: %s" % dashboard.COLLECTION, out)
        self.assertIn("DOC_ID: dash1", out)
        self.assertIn("DASHBOARD: not saved", out)
        doc = json.loads((d / "dashboard-doc.json").read_text())
        score = json.loads((d / "score.json").read_text())
        self.assertEqual(doc["score"], score["score"])
        self.assertEqual(doc["details"], "full")
        self.assertEqual(doc["project"], Path(self.project).name)  # folder name only, never the path
        self.assertNotIn(self.project, json.dumps(doc))
        self.assertEqual([s["seat"] for s in doc["seats"]], SEATS)
        self.assertTrue(doc["prove_its"] and doc["objections"])
        self.assertTrue(all(s["line"] for s in doc["seats"]))
        # sync: the folder is found, so the document is full; a ledger-only row is a summary
        code, out, err = run("dashboard", "sync", "--project", self.project, "--out", self.home + "/out")
        self.assertEqual(code, 0, err)
        synced = json.loads(out[: out.rindex("}") + 1])
        self.assertEqual(synced["count"], 1)
        self.assertEqual(synced["docs"][0]["details"], "full")
        row = ledger.read(Path(self.home) / "ledger.jsonl")[0]
        summary = dashboard.ledger_doc(row, cfg())
        self.assertEqual(summary["details"], "summary")
        self.assertEqual(summary["score"], doc["score"])
        self.assertEqual(summary["in_count"], doc["in_count"])
        # setup: page, data source and title
        code, out, err = run("dashboard", "setup", "--out", self.home + "/out")
        self.assertEqual(code, 0, err)
        docs = {(x["collection"], x["doc_id"]): json.loads(Path(x["file"]).read_text()) for x in json.loads(out)["docs"]}
        self.assertEqual(docs[("datasets", "pitches")]["source"], {"kind": "store", "path": dashboard.COLLECTION})
        self.assertTrue(docs[("files", "index.html")]["text"].startswith("<meta name=\"dash-one-writer\">"))
        self.assertEqual(docs[("dash", "meta")]["title"], dashboard.TITLE)
        # url: validated, saved, and overridden by the environment
        code, _, err = run("dashboard", "url", "--set", "https://example.com/x")
        self.assertEqual(code, 2)
        code, out, _ = run("dashboard", "url", "--set", "https://claude.ai/artifact/abc123")
        self.assertIn("DASHBOARD: https://claude.ai/artifact/abc123", out)
        os.environ["THE_PANEL_DASHBOARD"] = "https://claude.ai/artifact/fromenv"
        try:
            _, out, _ = run("dashboard", "url")
            self.assertIn("fromenv", out)
        finally:
            os.environ.pop("THE_PANEL_DASHBOARD")
        _, out, _ = run("dashboard", "url", "--clear")
        self.assertIn("not saved", out)

    def test_usage_errors(self):
        code, _, err = run("new", "--project", self.project, "--seats", "visionary,ghost")
        self.assertEqual(code, 2)
        self.assertIn("ghost", err)
        code, _, err = run("finalize", "nope")
        self.assertEqual(code, 3)


class LedgerRescore(unittest.TestCase):
    def test_rescore_and_grouping(self):
        c = cfg()
        row = {"pitch_id": "a", "idea_id": "x", "title": "X", "created_at": "2026-01-01", "finalized_at": "1",
               "score": 0, "tier": "", "components": {}, "in_count": 0, "committed_usd": 0, "seated": 2,
               "seats": {"hawk": {"vote": "IN", "amount_usd": 500000, "post_money_usd": 5000000, "W": 5,
                                  "rubric": {d["id"]: 6 for d in c["dimensions"]}},
                         "operator": {"vote": "OUT", "amount_usd": 0, "post_money_usd": 0, "W": 5,
                                      "rubric": {d["id"]: 4 for d in c["dimensions"]}}}}
        r = ledger.rescore_row(row, c)
        self.assertGreater(r["score"], 0)
        later = dict(row, pitch_id="b", created_at="2026-02-01", score=50)
        board, stats = ledger.leaderboard([row, later], c)
        self.assertEqual(len(board), 1)
        self.assertEqual(board[0]["pitch_id"], "b")
        self.assertEqual(board[0]["tries"], 2)
        self.assertEqual(stats["hawk"], {"n": 2, "in": 2})


if __name__ == "__main__":
    unittest.main()
