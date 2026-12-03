import json
import unittest

from helpers import cfg, clone, fixture, verdict
from the_panel.schema import (classify_change, evidence_index, extract_json, redact, validate_brief,
                              validate_dossier, validate_floor, validate_verdict)

IDX = {"D1": 1, "D2": 1, "D3": 2, "D4": 0, "B1": 3, "B2": 3}


def floor_move(seat="hawk", move="hold", vote="OUT", amount=0, post=0, target="none"):
    return {"seat": seat, "move": move, "target_seat": target, "reason": "r", "vote": vote, "amount_usd": amount,
            "post_money_usd": post, "instrument": "equity" if vote == "IN" else "none", "terms": [],
            "syndicate_with": [], "line": "l"}


class Extract(unittest.TestCase):
    def test_plain_fenced_and_prose(self):
        obj = {"a": 1}
        self.assertEqual(extract_json(json.dumps(obj)), obj)
        self.assertEqual(extract_json("```json\n%s\n```" % json.dumps(obj)), obj)
        self.assertEqual(extract_json("Here you go:\n%s\nThanks" % json.dumps(obj)), obj)
        with self.assertRaises(ValueError):
            extract_json("no json here")

    def test_repairs_missing_closing_brace(self):
        text = json.dumps(verdict("hawk"))[:-1] + "\n"
        obj = extract_json(text, want="seat")
        self.assertEqual(obj["seat"], "hawk")

    def test_never_returns_a_nested_fragment(self):
        broken = '{"seat": "hawk", "rubric": {"problem": {"score": 6}}, "oops" "x"}'
        with self.assertRaises(ValueError):
            extract_json(broken, want="seat")


class Verdicts(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()

    def ok(self, v, seat=None):
        out, res = validate_verdict(v, seat or v["seat"], self.cfg, IDX)
        self.assertTrue(res.ok, res.errors)
        return out, res

    def bad(self, v, seat=None, contains=""):
        _, res = validate_verdict(v, seat or v.get("seat", "hawk"), self.cfg, IDX)
        self.assertFalse(res.ok)
        if contains:
            self.assertTrue(any(contains in e for e in res.errors), res.errors)
        return res

    def test_fixture_verdicts_are_valid(self):
        for s in ("visionary", "operator", "technologist", "hawk", "moonshot", "dealmaker", "insider"):
            self.ok(fixture("r1_%s.json" % s))

    def test_out_is_cleared(self):
        v = verdict("hawk", "OUT", amount=100000, post=1000000)
        out, res = self.ok(v)
        self.assertEqual((out["amount_usd"], out["post_money_usd"], out["instrument"]), (0, 0, "none"))
        self.assertTrue(res.warnings)

    def test_in_needs_amount_and_valuation(self):
        self.bad(verdict("hawk", "IN", amount=0, post=1000000), contains="amount_usd")
        self.bad(verdict("hawk", "IN", amount=100000, post=0), contains="post_money_usd")
        self.bad(verdict("hawk", "IN", amount=500000, post=400000), contains="post-money")

    def test_bid_snapped_and_clamped(self):
        out, _ = self.ok(verdict("hawk", "IN", amount=110000, post=2000000))
        self.assertEqual(out["amount_usd"], 100000)
        out, _ = self.ok(verdict("hawk", "IN", amount=10000, post=2000000))
        self.assertEqual(out["amount_usd"], 50000)
        out, _ = self.ok(verdict("hawk", "IN", amount=5000000, post=20000000))
        self.assertEqual(out["amount_usd"], 1000000)

    def test_structural_errors(self):
        v = verdict()
        del v["rubric"]["moat"]
        self.bad(v, contains="moat")
        v = verdict()
        v["rubric"]["moat"]["score"] = 11
        self.bad(v, contains="<= 10")
        v = verdict()
        v["vote"] = "MAYBE"
        self.bad(v, contains="one of")
        v = verdict()
        del v["prove_it"]
        self.bad(v, contains="prove_it")

    def test_lenient_fixes(self):
        v = verdict()
        v["vote"] = "out"
        v["headline"] = "x" * 500
        v["for"] = ["a", "b", "c", "d"]
        v["rubric"]["moat"]["evidence"] = ["d3", "Z9"]
        out, res = self.ok(v)
        self.assertEqual(out["vote"], "OUT")
        self.assertLessEqual(len(out["headline"]), 200)
        self.assertEqual(len(out["for"]), 3)
        self.assertEqual(out["rubric"]["moat"]["evidence"], ["D3"])
        self.assertGreaterEqual(len(res.warnings), 4)

    def test_seat_mismatch(self):
        self.bad(verdict("operator"), seat="hawk", contains="saved as")
        v = verdict("The Hawk")
        out, res = self.ok(v, seat="hawk")
        self.assertEqual(out["seat"], "hawk")

    def test_hoists_fields_nested_by_a_dropped_brace(self):
        v = verdict("hawk")
        head = {k: v[k] for k in ("seat", "vote", "amount_usd", "post_money_usd", "instrument", "terms", "rubric")}
        tail = {k: v[k] for k in v if k not in head}
        # drop the brace that closes "rubric", as an agent once did
        broken = json.dumps(head)[:-2] + ", " + json.dumps(tail)[1:]
        with self.assertRaises(ValueError):
            json.loads(broken)
        out, res = self.ok(extract_json(broken, want="seat"))
        self.assertEqual(out["headline"], "h")
        self.assertEqual(sorted(out["rubric"]), sorted(v["rubric"]))

    def test_missing_optional_lists_default(self):
        v = verdict("hawk")
        for k in ("terms", "deal_breakers", "key_question", "instrument"):
            del v[k]
        out, res = self.ok(v)
        self.assertEqual((out["terms"], out["deal_breakers"], out["instrument"]), ([], [], "none"))

    def test_prove_it_amount_snapped(self):
        out, _ = self.ok(verdict(then=260000))
        self.assertEqual(out["prove_it"]["then_amount_usd"], 250000)


class Floor(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()
        self.prev_out = verdict("hawk", "OUT")
        self.prev_in = verdict("hawk", "IN", 200000, 2000000)

    def test_classify(self):
        self.assertEqual(classify_change(self.prev_out, floor_move(vote="IN", amount=100000)), "come_in")
        self.assertEqual(classify_change(self.prev_in, floor_move(vote="OUT")), "back_out")
        self.assertEqual(classify_change(self.prev_in, floor_move(vote="IN", amount=300000)), "raise")
        self.assertEqual(classify_change(self.prev_in, floor_move(vote="IN", amount=100000)), "lower")
        self.assertEqual(classify_change(self.prev_in, floor_move(vote="IN", amount=200000)), "hold")

    def test_relabel_inconsistent_move(self):
        out, res = validate_floor(floor_move(move="hold", vote="IN", amount=100000, post=1000000, target="operator"),
                                  "hawk", self.prev_out, self.cfg)
        self.assertTrue(res.ok, res.errors)
        self.assertEqual(out["move"], "come_in")
        self.assertNotIn("unforced", out)

    def test_unforced_change_flagged(self):
        out, res = validate_floor(floor_move(move="back_out", vote="OUT"), "hawk", self.prev_in, self.cfg)
        self.assertTrue(res.ok)
        self.assertTrue(out.get("unforced"))

    def test_bad_target_and_syndicate_cleaned(self):
        m = floor_move(move="team_up", vote="IN", amount=200000, post=2000000, target="nobody")
        m["syndicate_with"] = ["Operator", "hawk", "ghost"]
        out, res = validate_floor(m, "hawk", self.prev_in, self.cfg)
        self.assertTrue(res.ok)
        self.assertEqual(out["target_seat"], "none")
        self.assertEqual(out["syndicate_with"], ["operator"])

    def test_floor_money_rules(self):
        _, res = validate_floor(floor_move(move="come_in", vote="IN", amount=100000, post=0), "hawk", self.prev_out, self.cfg)
        self.assertFalse(res.ok)


class Inputs(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()

    def test_fixture_dossier_and_brief(self):
        d, res = validate_dossier(fixture("dossier.json"), self.cfg)
        self.assertTrue(res.ok, res.errors)
        b, res = validate_brief(fixture("brief.json"), self.cfg)
        self.assertTrue(res.ok, res.errors)
        idx = evidence_index(d, b)
        self.assertEqual(idx["D3"], 2)
        self.assertEqual(idx["B1"], 3)

    def test_unverified_brief_counts_as_grade_zero(self):
        b = fixture("brief.json")
        b["web_used"] = False
        self.assertEqual(evidence_index({}, b)["B1"], 0)

    def test_dossier_errors(self):
        d = fixture("dossier.json")
        d["evidence"].append(clone(d["evidence"][0]))
        _, res = validate_dossier(d, self.cfg)
        self.assertTrue(any("duplicate" in e for e in res.errors))
        d = fixture("dossier.json")
        d["idea_id"] = "Has Spaces"
        _, res = validate_dossier(d, self.cfg)
        self.assertFalse(res.ok)
        d = fixture("dossier.json")
        d["evidence"][0]["grade"] = 5
        _, res = validate_dossier(d, self.cfg)
        self.assertFalse(res.ok)


class Redaction(unittest.TestCase):
    def test_redacts_real_names_only(self):
        obj = {"line": "Like Elon Musk would say, think big.", "for": ["Musky smell is fine", "A JOBS board"]}
        out, hits = redact(obj, cfg()["denylist"])
        self.assertEqual(out["line"], "Like [redacted] would say, think big.")
        self.assertEqual(out["for"], ["Musky smell is fine", "A JOBS board"])
        self.assertEqual(hits, ["Elon Musk"])


if __name__ == "__main__":
    unittest.main()
