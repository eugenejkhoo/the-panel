import unittest

from helpers import DIMS, SEATS, cfg, verdict
from the_panel.score import (cap_for_grade, capped_rubric, effective_amount, panel_score, round_half_up,
                             score_session, swing_band, tier_for)


def decisions(ins):
    """ins: seat -> amount (IN at 10x post-money); everyone else OUT."""
    out = {}
    for s in SEATS:
        a = ins.get(s, 0)
        out[s] = {"vote": "IN" if a else "OUT", "amount_usd": a, "post_money_usd": a * 10}
    return out


def flat_w(w):
    return {s: w for s in SEATS}


class GoldenScores(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()

    def test_all_out(self):
        r = panel_score(decisions({}), flat_w(3.0), self.cfg)
        self.assertEqual(r["score"], 6.67)
        self.assertEqual(r["tier"], "Everyone's Out")
        self.assertEqual(r["in_count"], 0)

    def test_two_in(self):
        r = panel_score(decisions({"hawk": 100000, "operator": 200000}), flat_w(5.2), self.cfg)
        self.assertEqual(r["score"], 26.0)
        self.assertEqual(r["tier"], "Long Shot")
        self.assertAlmostEqual(r["components"]["C"], 0.0857, places=4)

    def test_boundary_does_not_round_into_term_sheet(self):
        ins = {"visionary": 400000, "operator": 400000, "technologist": 400000, "hawk": 400000, "moonshot": 400000}
        r = panel_score(decisions(ins), flat_w(7.2), self.cfg)
        self.assertEqual(r["score"], 64.95)
        self.assertEqual(r["tier"], "Fundable with Conditions")

    def test_bidding_war(self):
        ins = {s: 600000 for s in SEATS}
        r = panel_score(decisions(ins), flat_w(8.0), self.cfg)
        self.assertEqual(r["components"]["C"], 1.0)
        self.assertEqual(r["score"], 93.33)
        self.assertEqual(r["tier"], "Bidding War")

    def test_normalises_by_seated_panelists(self):
        d = decisions({"hawk": 500000})
        three = {s: d[s] for s in ("hawk", "operator", "visionary")}
        r = panel_score(three, {s: 5.0 for s in three}, self.cfg)
        self.assertEqual(r["n"], 3)
        self.assertAlmostEqual(r["components"]["V"], 1 / 3.0, places=4)
        self.assertAlmostEqual(r["components"]["C"], 500000 / 1500000.0, places=4)


class Pieces(unittest.TestCase):
    def setUp(self):
        self.cfg = cfg()

    def test_round_half_up(self):
        self.assertEqual(round_half_up(2.675), 2.68)
        self.assertEqual(round_half_up(64.9499999), 64.95)

    def test_predatory_equity_discount(self):
        self.assertEqual(effective_amount(200000, 400000, self.cfg), 100000)  # 50% equity
        self.assertEqual(effective_amount(200000, 500000, self.cfg), 200000)  # exactly 40% is fine
        self.assertEqual(effective_amount(0, 0, self.cfg), 0)

    def test_evidence_caps(self):
        self.assertEqual(cap_for_grade(-1, self.cfg), 6)
        self.assertEqual(cap_for_grade(0, self.cfg), 6)
        self.assertEqual(cap_for_grade(1, self.cfg), 7)
        self.assertEqual(cap_for_grade(2, self.cfg), 10)
        v = verdict(scores=[9, 9, 9, 7, 7, 8, 6, 10],
                    evidence=[["D3"], ["D1"], [], ["D1"], ["D4"], ["B1"], [], ["D1", "D3"]])
        idx = {"D1": 1, "D3": 2, "D4": 0, "B1": 3}
        c = capped_rubric(v, idx, self.cfg)
        got = [c[d]["score"] for d in DIMS]
        self.assertEqual(got, [9, 7, 6, 7, 6, 8, 6, 10])
        self.assertTrue(c["market"]["capped"])
        self.assertFalse(c["problem"]["capped"])

    def test_tiers(self):
        self.assertEqual(tier_for(80, 3, self.cfg), "Bidding War")
        self.assertEqual(tier_for(79.99, 3, self.cfg), "Term Sheet")
        self.assertEqual(tier_for(34.99, 1, self.cfg), "Long Shot")
        self.assertEqual(tier_for(90, 0, self.cfg), "Everyone's Out")

    def test_swing_band_brackets_score(self):
        d = decisions({"hawk": 200000, "operator": 300000})
        w = flat_w(5.5)
        base = panel_score(d, w, self.cfg)["score"]
        lo, hi = swing_band(d, w, {"visionary": 500000}, self.cfg)
        self.assertLess(lo, base)
        self.assertGreater(hi, base)

    def test_score_session_uses_floor_for_money_and_sealed_for_merit(self):
        r1 = {s: verdict(s, scores=[6] * 8) for s in ("hawk", "operator")}
        r1["operator"] = verdict("operator", "IN", 200000, 2000000, scores=[6] * 8)
        floor = {"hawk": dict(verdict("hawk", "IN", 100000, 2000000), move="come_in")}
        res = score_session(r1, floor, {}, self.cfg)
        self.assertEqual(res["in_count"], 2)
        self.assertEqual(res["committed_usd"], 300000)
        self.assertEqual(res["seats"]["hawk"]["r1"]["vote"], "OUT")
        self.assertEqual(res["seats"]["hawk"]["move"], "come_in")
        self.assertAlmostEqual(res["mean_w"], 6.0)


class ConfigSanity(unittest.TestCase):
    def test_weights(self):
        c = cfg()
        self.assertAlmostEqual(sum(c["weights"].values()), 1.0)
        dims = [d["id"] for d in c["dimensions"]]
        self.assertEqual(dims, DIMS)
        for seat, info in c["seats"].items():
            self.assertEqual(sorted(info["weights"]), sorted(dims), seat)
            self.assertAlmostEqual(sum(info["weights"].values()), 1.0, places=6, msg=seat)
        for d in dims:
            col = sum(c["seats"][s]["weights"][d] for s in c["seats"])
            self.assertGreaterEqual(col, 0.5, d)
        self.assertEqual(c["default_seats"], SEATS)


if __name__ == "__main__":
    unittest.main()
