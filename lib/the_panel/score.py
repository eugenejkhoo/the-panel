"""Deterministic scoring.

Panel Score = 100 * (w_c*C + w_v*V + w_m*M)
  C (capital)  = min(1, sum(effective bids) / (N * bankroll * saturation))
                 a bid implying > threshold equity counts at `discount`
  V (votes)    = IN votes / N
  M (merit)    = (mean seat-weighted rubric - 1) / 9, from the sealed round,
                 after evidence caps
N = seats that returned a valid sealed verdict. C and V use final decisions
(after The Floor); M uses the sealed rubric so the debate only moves money.
"""

from decimal import ROUND_HALF_UP, Decimal

from .config import dim_ids


def round_half_up(x, places=2):
    q = Decimal(1).scaleb(-places)
    return float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


def cap_for_grade(best_grade, cfg):
    """Highest score allowed when the best cited evidence has `best_grade` (-1 = none)."""
    for rule in sorted(cfg["evidence_caps"], key=lambda r: r["max_grade_below"]):
        if best_grade < rule["max_grade_below"]:
            return rule["cap"]
    return 10


def capped_rubric(verdict, evidence_idx, cfg):
    out = {}
    for d in dim_ids(cfg):
        item = verdict["rubric"][d]
        grades = [evidence_idx[e] for e in item.get("evidence", []) if e in evidence_idx]
        best = max(grades) if grades else -1
        cap = cap_for_grade(best, cfg)
        raw = item["score"]
        out[d] = {"raw": raw, "score": min(raw, cap), "capped": raw > cap, "best_grade": best}
    return out


def weighted_score(capped, weights):
    return sum(weights[d] * capped[d]["score"] for d in weights)


def effective_amount(amount, post_money, cfg):
    if amount <= 0:
        return 0.0
    pe = cfg["predatory_equity"]
    if post_money and amount / float(post_money) > pe["threshold"]:
        return amount * pe["discount"]
    return float(amount)


def tier_for(score, in_count, cfg):
    if in_count == 0:
        return cfg["zero_in_label"]
    for t in sorted(cfg["tiers"], key=lambda t: -t["min"]):
        if score >= t["min"]:
            return t["label"]
    return cfg["tiers"][-1]["label"]


def panel_score(decisions, seat_w, cfg):
    """decisions: seat -> {vote, amount_usd, post_money_usd}; seat_w: seat -> W (1..10)."""
    seats = list(seat_w.keys())
    n = len(seats)
    if n == 0:
        raise ValueError("no valid sealed verdicts to score")
    in_seats = [s for s in seats if decisions[s]["vote"] == "IN"]
    committed = sum(decisions[s]["amount_usd"] for s in in_seats)
    effective = sum(effective_amount(decisions[s]["amount_usd"], decisions[s]["post_money_usd"], cfg) for s in in_seats)
    pool = n * cfg["bankroll_usd"] * cfg["capital_saturation_fraction"]
    c = min(1.0, effective / pool)
    v = len(in_seats) / float(n)
    mean_w = sum(seat_w.values()) / float(n)
    m = max(0.0, min(1.0, (mean_w - 1.0) / 9.0))
    w = cfg["weights"]
    raw = 100.0 * (w["capital"] * c + w["votes"] * v + w["rubric"] * m)
    score = round_half_up(raw, 2)
    return {
        "score": score,
        "tier": tier_for(score, len(in_seats), cfg),
        "components": {"C": round(c, 4), "V": round(v, 4), "M": round(m, 4)},
        "mean_w": round(mean_w, 3),
        "n": n,
        "in_count": len(in_seats),
        "committed_usd": committed,
        "effective_usd": effective,
    }


def swing_band(decisions, seat_w, prove_amounts, cfg):
    """Lowest/highest score if exactly one seat flipped its final decision.

    OUT -> IN uses that seat's prove-it amount (or the minimum bid) at no
    equity discount; IN -> OUT drops its bid.
    """
    scores = [panel_score(decisions, seat_w, cfg)["score"]]
    for s in seat_w:
        flipped = dict(decisions)
        d = decisions[s]
        if d["vote"] == "IN":
            flipped[s] = {"vote": "OUT", "amount_usd": 0, "post_money_usd": 0}
        else:
            amt = prove_amounts.get(s) or cfg["min_bid_usd"]
            flipped[s] = {"vote": "IN", "amount_usd": amt, "post_money_usd": 0}
        scores.append(panel_score(flipped, seat_w, cfg)["score"])
    return [min(scores), max(scores)]


def score_session(r1, floor, evidence_idx, cfg):
    """Full scoring for validated sealed verdicts (r1) and floor moves.

    Returns a dict with per-seat detail, the panel result and the swing band.
    """
    seat_w, decisions, per_seat, prove = {}, {}, {}, {}
    for seat, v in r1.items():
        capped = capped_rubric(v, evidence_idx, cfg)
        w = weighted_score(capped, cfg["seats"][seat]["weights"])
        seat_w[seat] = w
        final = floor.get(seat) or v
        decisions[seat] = {k: final[k] for k in ("vote", "amount_usd", "post_money_usd")}
        prove[seat] = v.get("prove_it", {}).get("then_amount_usd", 0)
        per_seat[seat] = {
            "r1": {k: v[k] for k in ("vote", "amount_usd", "post_money_usd", "instrument")},
            "final": dict(decisions[seat], instrument=final["instrument"], terms=final.get("terms", [])),
            "moved": seat in floor,
            "move": floor[seat]["move"] if seat in floor else None,
            "W": round(w, 3),
            "rubric": capped,
        }
    result = panel_score(decisions, seat_w, cfg)
    result["swing"] = swing_band(decisions, seat_w, prove, cfg)
    result["seats"] = per_seat
    return result
