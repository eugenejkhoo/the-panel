"""Rendering: dossier/brief/insider/floor-sheet/previous markdown, report.md,
the terminal scoreboard and the leaderboard table. Pure functions of data."""

from .config import seat_label


def usd(n):
    n = float(n or 0)
    for div, suffix in ((1e9, "B"), (1e6, "M")):
        if n >= div:
            s = ("%.2f" % (n / div)).rstrip("0").rstrip(".")
            return "$%s%s" % (s, suffix)
    if n >= 1e3:
        s = ("%.1f" % (n / 1e3)).rstrip("0").rstrip(".")
        return "$%sk" % s
    return "$%d" % n


def pct(x, places=1):
    return ("%." + str(places) + "f%%") % (100.0 * x)


def equity(amount, post):
    return pct(amount / float(post)) if amount and post else "—"


def _md_cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def _table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_md_cell(c) for c in r) + " |")
    return "\n".join(out)


def _bullets(items, prefix="- "):
    return "\n".join(prefix + str(i) for i in items)


def grade_name(cfg, g):
    return cfg["grades"].get(str(g), str(g))


# --------------------------------------------------------------------------- #
# Inputs the panelists read
# --------------------------------------------------------------------------- #


def render_dossier(d, cfg):
    parts = ["# Pitch dossier: %s" % d["title"], "", "> %s" % d["one_liner"], ""]
    parts.append("**Stage:** %s · **Idea id:** `%s`" % (d["stage"], d["idea_id"]))
    sections = [
        ("The customer", "customer"), ("The problem", "problem"), ("The solution", "solution"),
        ("Revenue model", "revenue_model"), ("Go-to-market", "go_to_market"),
        ("Competition (founder's view)", "competition"), ("Team", "team"),
    ]
    for title, key in sections:
        if d.get(key):
            parts += ["", "## " + title, "", d[key]]
    ask = d.get("ask") or {}
    parts += ["", "## The ask", ""]
    if ask.get("amount_usd"):
        line = "%s" % usd(ask["amount_usd"])
        if ask.get("equity_pct"):
            line += " for %s%% equity (implied post-money %s)" % (
                ("%g" % ask["equity_pct"]), usd(ask["amount_usd"] / (ask["equity_pct"] / 100.0)))
        parts.append(line + (" — " + ask["notes"] if ask.get("notes") else ""))
    else:
        parts.append("No specific ask. Panelists set their own terms." + (" " + ask["notes"] if ask.get("notes") else ""))
    parts += ["", "## Evidence (cite these ids)", "",
              "Grades: 0 = %s · 1 = %s · 2 = %s · 3 = %s" % tuple(grade_name(cfg, g) for g in range(4)), ""]
    if d.get("evidence"):
        parts.append(_table(["ID", "Grade", "Claim", "Source"],
                            [[e["id"], e["grade"], e["claim"], e.get("source", "")] for e in d["evidence"]]))
    else:
        parts.append("_No evidence offered._")
    if d.get("assumptions"):
        parts += ["", "## Assumptions (unverified, not citable)", "", _bullets(d["assumptions"])]
    proj = d.get("project") or {}
    if proj:
        parts += ["", "## The prototype", ""]
        if proj.get("path"):
            parts.append("**Project folder:** `%s` (you may Read/Glob/Grep it)" % proj["path"])
        if proj.get("summary"):
            parts += ["", proj["summary"]]
        if proj.get("key_files"):
            parts += ["", "**Key files:**", _bullets("`%s`" % f for f in proj["key_files"])]
        if proj.get("how_to_run"):
            parts += ["", "**How to run:** " + proj["how_to_run"]]
        if proj.get("demo_notes"):
            parts += ["", "**Demo notes:** " + proj["demo_notes"]]
    if d.get("rebuttals"):
        parts += ["", "## Rebuttals (the founder's answers to the panel)", ""]
        for i, r in enumerate(d["rebuttals"], 1):
            ev = (" [evidence: %s]" % ", ".join(r["evidence"])) if r.get("evidence") else ""
            parts += ["**R%d. Objection:** %s" % (i, r["objection"]), "", "**Answer:** %s%s" % (r["answer"], ev), ""]
    return "\n".join(parts).rstrip() + "\n"


def render_brief(b, cfg, title=""):
    status = ("VERIFIED: web research, %d sourced facts" % len(b.get("facts", []))) if b.get("web_used") else \
        "UNVERIFIED: no web research was done. Treat every fact as grade 0."
    parts = ["# Market brief%s" % (": " + title if title else ""), "", "> Research status: " + status, ""]
    if b.get("summary"):
        parts += ["## Summary", "", b["summary"], ""]
    ms = b.get("market_size") or {}
    if ms:
        parts += ["## Market size", ""]
        if ms.get("value_usd"):
            parts.append("**%s**%s" % (usd(ms["value_usd"]), (" — " + ms["description"]) if ms.get("description") else ""))
        if ms.get("method"):
            parts.append("Method: " + ms["method"])
        if ms.get("confidence"):
            parts.append("Confidence: " + ms["confidence"])
        parts.append("")
    if b.get("competitors"):
        parts += ["## Competitors", "", _table(["Name", "What", "Pricing", "Funding", "Threat"],
                  [[c["name"], c["what"], c.get("pricing", ""), c.get("funding", ""), c.get("threat", "")] for c in b["competitors"]]), ""]
    parts += ["## Facts (cite these ids)", ""]
    if b.get("facts"):
        parts.append(_table(["ID", "Grade", "Claim", "Source"],
                            [[f["id"], f["grade"] if b.get("web_used") else 0, f["claim"], f.get("source_url", "")] for f in b["facts"]]))
    else:
        parts.append("_No facts._")
    if b.get("risks"):
        parts += ["", "## Risks the analyst sees", "", _bullets(b["risks"])]
    return "\n".join(parts).rstrip() + "\n"


def render_insider(spec):
    parts = ["# Your persona for this pitch",
             "",
             "You are **%s**, %s. Industry: %s." % (spec["display_name"], spec["title"], spec["industry"]),
             "", "## Background", "", spec["background"]]
    for title, key in (("Expertise", "expertise"), ("Signature questions", "signature_questions"),
                       ("Deal-breakers", "deal_breakers")):
        if spec.get(key):
            parts += ["", "## " + title, "", _bullets(spec[key])]
    for title, key in (("What earns a yes", "what_earns_yes"), ("Blind spot", "blind_spot"), ("Voice", "voice")):
        if spec.get(key):
            parts += ["", "## " + title, "", spec[key]]
    return "\n".join(parts).rstrip() + "\n"


def _deal_phrase(v):
    if v["vote"] != "IN":
        return "OUT"
    return "IN %s at %s post (%s), %s" % (usd(v["amount_usd"]), usd(v["post_money_usd"]),
                                          equity(v["amount_usd"], v["post_money_usd"]), v["instrument"])


def render_floor_sheet(title, r1, cfg, brief=None):
    rows = []
    for seat, v in r1.items():
        name, t = seat_label(cfg, seat, brief)
        rows.append([seat, "%s (%s)" % (name, t), v["vote"], usd(v["amount_usd"]) if v["vote"] == "IN" else "—",
                     usd(v["post_money_usd"]) if v["vote"] == "IN" else "—",
                     equity(v["amount_usd"], v["post_money_usd"]), v["headline"]])
    parts = ["# The Floor: sealed verdicts for %s" % title, "",
             "All sealed bids are now on the table. Make exactly one move (see your house rules).", "",
             _table(["Seat id", "Panelist", "Vote", "Amount", "Post-money", "Equity", "Headline"], rows)]
    for seat, v in r1.items():
        name, t = seat_label(cfg, seat, brief)
        parts += ["", "## %s, %s (`%s`): %s" % (name, t, seat, _deal_phrase(v)), "",
                  "**Headline:** " + v["headline"], "", "**For:**", _bullets(v["for"]), "", "**Against:**", _bullets(v["against"])]
        if v.get("deal_breakers"):
            parts += ["", "**Deal-breakers:**", _bullets(v["deal_breakers"])]
        if v.get("terms"):
            parts += ["", "**Terms:**", _bullets(v["terms"])]
        parts += ["", "**Said:** \"%s\"" % v["line"]]
    return "\n".join(parts).rstrip() + "\n"


def render_previous(r1, floor, cfg, brief=None):
    parts = ["# Previous verdicts (before the founder's rebuttal)", "",
             "Find your own seat below. Update honestly: move only if the rebuttal earned it.", ""]
    dims = [d["id"] for d in cfg["dimensions"]]
    for seat, v in r1.items():
        final = floor.get(seat) or v
        name, t = seat_label(cfg, seat, brief)
        parts += ["## %s, %s (`%s`)" % (name, t, seat), "",
                  "**Final decision:** " + _deal_phrase(final), "",
                  "**Your scores:** " + ", ".join("%s %d" % (d, v["rubric"][d]["score"]) for d in dims), "",
                  "**Against:**", _bullets(v["against"])]
        if v.get("deal_breakers"):
            parts += ["", "**Deal-breakers:**", _bullets(v["deal_breakers"])]
        parts += ["", "**Key question:** " + v.get("key_question", ""),
                  "", "**Prove-it:** %s (metric: %s; pass: %s; within %d days; then %s)" % (
                      v["prove_it"]["experiment"], v["prove_it"]["metric"], v["prove_it"]["pass_threshold"],
                      v["prove_it"]["within_days"], usd(v["prove_it"]["then_amount_usd"])), ""]
    return "\n".join(parts).rstrip() + "\n"


def objections(r1, cfg, brief=None):
    """Numbered objections across seats (deal-breakers, against, key questions)."""
    seen, out = set(), []
    for seat, v in r1.items():
        name, _ = seat_label(cfg, seat, brief)
        items = [("deal-breaker", x) for x in v.get("deal_breakers", [])] + \
                [("concern", x) for x in v.get("against", [])] + \
                ([("question", v["key_question"])] if v.get("key_question") else [])
        for kind, text in items:
            key = text.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            out.append({"seat": seat, "name": name, "kind": kind, "text": text})
    return out


# --------------------------------------------------------------------------- #
# Results
# --------------------------------------------------------------------------- #


def _seat_rows(result, r1, cfg, brief):
    rows = []
    for seat, s in result["seats"].items():
        name, title = seat_label(cfg, seat, brief)
        f = s["final"]
        rows.append({
            "seat": seat, "name": name, "title": title, "r1": s["r1"]["vote"], "final": f["vote"],
            "amount": usd(f["amount_usd"]) if f["vote"] == "IN" else "—",
            "post": usd(f["post_money_usd"]) if f["vote"] == "IN" else "—",
            "equity": equity(f["amount_usd"], f["post_money_usd"]) if f["vote"] == "IN" else "—",
            "instrument": f["instrument"] if f["vote"] == "IN" else "—",
            "W": "%.1f" % s["W"], "move": s["move"] or "",
        })
    return rows


def _clip(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _sentence(text):
    text = text.strip()
    return text if text[-1:] in ".!?" else text + "."


def top_prove_its(r1, cfg, brief=None, n=3):
    """Milestones ranked by capital they unlock; identical experiments merged."""
    merged = {}
    for seat, v in r1.items():
        p = v["prove_it"]
        name, _ = seat_label(cfg, seat, brief)
        key = " ".join(p["experiment"].lower().split())
        if key in merged:
            m = merged[key]
            m["then_amount_usd"] += p["then_amount_usd"]
            m["names"].append(name)
        else:
            merged[key] = dict(p, seat=seat, names=[name])
    items = list(merged.values())
    for it in items:
        it["name"] = " + ".join(it["names"])
    items.sort(key=lambda p: (-p["then_amount_usd"], p["within_days"]))
    return items[:n]


def render_scoreboard(meta, dossier, result, r1, cfg, brief=None, delta=None, report_path=None, floor=None):
    W = 78
    title = "THE PANEL :: %s" % dossier["title"]
    lines = ["=" * W, title[:W], "=" * W]
    lines.append("PANEL SCORE   %6.2f / 100   %s" % (result["score"], result["tier"].upper()))
    lo, hi = result["swing"]
    lines.append("Swing band    %.1f to %.1f   (if any one panelist flipped)" % (lo, hi))
    c = result["components"]
    lines.append("Capital       %s committed by %d of %d panelists   (C %.2f  V %.2f  M %.2f)" % (
        usd(result["committed_usd"]), result["in_count"], result["n"], c["C"], c["V"], c["M"]))
    if delta:
        lines.append("Since last    %+.2f points vs %s (%s)%s" % (
            delta["score"], delta["parent_id"], delta["parent_tier"], "  [within noise]" if delta["within_noise"] else ""))
    lines.append("-" * W)
    lines.append("%-24s %-5s %-5s %-8s %-9s %-7s %-4s %s" % ("Panelist", "Seal", "Final", "Amount", "Post", "Equity", "W", "Floor"))
    for r in _seat_rows(result, r1, cfg, brief):
        lines.append("%-24s %-5s %-5s %-8s %-9s %-7s %-4s %s" % (
            r["name"][:24], r["r1"], r["final"], r["amount"], r["post"], r["equity"], r["W"], r["move"]))
    lines.append("-" * W)
    lines.append("THE PITCH ROOM")
    for seat in result["seats"]:
        name, title_ = seat_label(cfg, seat, brief)
        said = (floor or {}).get(seat, {}).get("line") or r1[seat]["line"]
        lines.append("  %s (%s): \"%s\"" % (name, title_, said))
    lines.append("-" * W)
    lines.append("PROVE IT: top milestones")
    for p in top_prove_its(r1, cfg, brief):
        unlock = ("unlocks %s from %s" % (usd(p["then_amount_usd"]), p["name"])) if p["then_amount_usd"] else "from %s" % p["name"]
        lines.append("  * [%s] %s" % (p["category"], _clip(p["experiment"], 220)))
        lines.append("      measure: %s | pass: %s | within %d days" % (_clip(p["metric"], 80), _clip(p["pass_threshold"], 80), p["within_days"]))
        lines.append("      -> %s" % unlock)
    if report_path:
        lines.append("-" * W)
        lines.append("Full report: %s" % report_path)
    lines.append("=" * W)
    return "\n".join(lines)


def render_report(meta, dossier, brief, r1, floor, result, cfg, warnings, delta=None, cfg_hash=""):
    p = []
    p += ["# The Panel: %s" % dossier["title"], "", "> %s" % dossier["one_liner"], "",
          "*Pitch `%s` · %s · stage: %s*" % (meta["id"], meta["created_at"], dossier["stage"]), ""]
    lo, hi = result["swing"]
    c = result["components"]
    p += ["## Verdict", "",
          "### Panel Score: %.2f / 100 · %s" % (result["score"], result["tier"]), "",
          "- **Capital committed:** %s by %d of %d panelists (effective for scoring: %s)" % (
              usd(result["committed_usd"]), result["in_count"], result["n"], usd(result["effective_usd"])),
          "- **Components:** Capital C = %.3f · Votes V = %.3f · Merit M = %.3f (mean weighted rubric %.2f / 10)" % (
              c["C"], c["V"], c["M"], result["mean_w"]),
          "- **Swing band:** %.1f to %.1f (the score if any single panelist had flipped; differences smaller than this are noise)" % (lo, hi)]
    if delta:
        p.append("- **Change since `%s`:** %+.2f points (C %+.3f, V %+.3f, M %+.3f)%s" % (
            delta["parent_id"], delta["score"], delta["C"], delta["V"], delta["M"],
            " (within noise)" if delta["within_noise"] else ""))
    p.append("")

    # Scoreboard
    p += ["## Scoreboard", ""]
    rows = _seat_rows(result, r1, cfg, brief)
    p.append(_table(["Panelist", "Seat", "Sealed", "Final", "Amount", "Post-money", "Equity", "Instrument", "Weighted rubric", "Floor move"],
                    [[r["name"], r["title"], r["r1"], r["final"], r["amount"], r["post"], r["equity"], r["instrument"], r["W"], r["move"] or "n/a"] for r in rows]))
    p.append("")

    # Deal sheet
    offers = [(s, d) for s, d in result["seats"].items() if d["final"]["vote"] == "IN"]
    p += ["## The deal sheet", ""]
    ask = dossier.get("ask") or {}
    if ask.get("amount_usd"):
        ask_line = "The founder asked for **%s**" % usd(ask["amount_usd"])
        if ask.get("equity_pct"):
            ask_line += " for **%g%%**" % ask["equity_pct"]
        ratio = result["committed_usd"] / float(ask["amount_usd"])
        ask_line += ". Offers total %s (%.1fx the ask%s)." % (
            usd(result["committed_usd"]), ratio, ", oversubscribed" if ratio > 1 else "")
        p += [ask_line, ""]
    if offers:
        for s, d in offers:
            name, title = seat_label(cfg, s, brief)
            f = d["final"]
            terms = ("; ".join(f.get("terms") or [])) or "standard terms"
            p.append("- **%s** (%s): %s for %s at %s post-money via %s. Terms: %s" % (
                name, title, usd(f["amount_usd"]), equity(f["amount_usd"], f["post_money_usd"]),
                usd(f["post_money_usd"]), f["instrument"], terms))
        synd = _syndicates(floor)
        if synd:
            p += ["", "**Syndicates (both sides named each other):** " + "; ".join(
                " + ".join(seat_label(cfg, s, brief)[0] for s in pair) for pair in synd)]
    else:
        p.append("No offers. Everyone is out.")
    p.append("")

    # Rubric heatmap
    p += ["## Rubric (sealed round, after evidence caps)", "",
          "Scores are 1 to 10. `*` marks a score cut by the evidence rule (7 needs grade-1+ evidence, 8+ needs grade-2+).", ""]
    seats = list(result["seats"].keys())
    headers = ["Dimension"] + [seat_label(cfg, s, brief)[0].split()[0] for s in seats] + ["Avg"]
    hrows = []
    for d in cfg["dimensions"]:
        vals, cells = [], []
        for s in seats:
            it = result["seats"][s]["rubric"][d["id"]]
            vals.append(it["score"])
            cells.append("%d%s" % (it["score"], "*" if it["capped"] else ""))
        hrows.append([d["label"]] + cells + ["%.1f" % (sum(vals) / float(len(vals)))])
    p += [_table(headers, hrows), ""]

    # Pitch room
    p += ["## The pitch room", ""]
    for s in seats:
        v = r1[s]
        name, title = seat_label(cfg, s, brief)
        p += ["### %s, %s: %s" % (name, title, _deal_phrase(result["seats"][s]["final"])), "",
              "*%s*" % v["headline"], "", "> \"%s\"" % v["line"], "", "**For:**", _bullets(v["for"]), "",
              "**Against:**", _bullets(v["against"])]
        if v.get("deal_breakers"):
            p += ["", "**Deal-breakers:**", _bullets(v["deal_breakers"])]
        if v.get("key_question"):
            p += ["", "**Key question:** " + v["key_question"]]
        notes = [(dd["label"], v["rubric"][dd["id"]].get("note")) for dd in cfg["dimensions"] if v["rubric"][dd["id"]].get("note")]
        if notes:
            p += ["", "<details><summary>Scoring notes</summary>", "", _bullets("**%s:** %s" % n for n in notes), "", "</details>"]
        p.append("")

    # Floor
    if floor:
        p += ["## The Floor", ""]
        for s, f in floor.items():
            name, _ = seat_label(cfg, s, brief)
            target = (" → " + seat_label(cfg, f["target_seat"], brief)[0]) if f["target_seat"] != "none" else ""
            flag = " *(unforced)*" if f.get("unforced") else ""
            p.append("- **%s** %s%s%s: %s \"%s\"" % (name, f["move"].replace("_", " "), target, flag, _sentence(f["reason"]), f["line"]))
        p.append("")

    # Prove-it roadmap
    p += ["## Prove-it roadmap", "",
          "Concrete, cheap experiments the panel says would change their minds. Capital shown is what each panelist would then invest.", ""]
    by_cat = {}
    for s in seats:
        pr = r1[s]["prove_it"]
        by_cat.setdefault(pr["category"], []).append((s, pr))
    order = sorted(by_cat.items(), key=lambda kv: -sum(pr["then_amount_usd"] for _, pr in kv[1]))
    for cat, items in order:
        total = sum(pr["then_amount_usd"] for _, pr in items)
        p += ["### %s (panel would commit up to %s)" % (cat.replace("_", " ").title(), usd(total)), ""]
        for s, pr in items:
            p.append("- **%s:** %s. Metric: %s. Pass: %s. Within %d days. Then: %s." % (
                seat_label(cfg, s, brief)[0], pr["experiment"], pr["metric"], pr["pass_threshold"],
                pr["within_days"], usd(pr["then_amount_usd"]) if pr["then_amount_usd"] else "still out"))
        p.append("")

    # Evidence
    p += ["## Evidence on file", ""]
    if dossier.get("evidence"):
        p += [_table(["ID", "Grade", "Claim"], [[e["id"], "%d (%s)" % (e["grade"], grade_name(cfg, e["grade"])), e["claim"]] for e in dossier["evidence"]]), ""]
    if brief and brief.get("facts"):
        p += ["**Market research** (%s)" % ("web-verified" if brief.get("web_used") else "unverified, counted as grade 0"), "",
              _table(["ID", "Grade", "Fact", "Source"], [[f["id"], f["grade"] if brief.get("web_used") else 0, f["claim"], f.get("source_url", "")] for f in brief["facts"]]), ""]
    if brief and brief.get("competitors"):
        p += ["**Competitors:** " + "; ".join("%s (%s threat)" % (c["name"], c.get("threat", "?")) for c in brief["competitors"]), ""]

    # Method
    w = cfg["weights"]
    p += ["## Method", "",
          "Panel Score = 100 × (%.2f·C + %.2f·V + %.2f·M). C = capital committed ÷ (N × %s × %.2f), capped at 1; bids implying more than %d%% equity count at %d%%. "
          "V = IN votes ÷ N. M = (mean seat-weighted rubric − 1) ÷ 9, from the sealed round. N = %d panelists with valid verdicts." % (
              w["capital"], w["votes"], w["rubric"], usd(cfg["bankroll_usd"]), cfg["capital_saturation_fraction"],
              int(cfg["predatory_equity"]["threshold"] * 100), int(cfg["predatory_equity"]["discount"] * 100), result["n"]),
          "",
          "Flags: research=%s, floor=%s, seats=%s. Scoring config `%s`. This is a simulation for learning, not financial advice." % (
              meta["flags"].get("research"), meta["flags"].get("floor"), ",".join(meta["seats"]), cfg_hash)]
    if warnings:
        p += ["", "<details><summary>Validation notes (%d)</summary>" % len(warnings), "", _bullets(warnings), "", "</details>"]
    return "\n".join(p).rstrip() + "\n"


def _syndicates(floor):
    pairs = set()
    for s, f in (floor or {}).items():
        for o in f.get("syndicate_with", []):
            if s in (floor.get(o, {}).get("syndicate_with") or []):
                pairs.add(tuple(sorted((s, o))))
    return sorted(pairs)


def render_leaderboard(rows, seat_stats, cfg, total_pitches):
    if not rows:
        return "No pitches in the ledger yet. Run /the-panel:pitch first."
    lines = ["THE PANEL :: LEADERBOARD   (%d ideas, %d pitches)" % (len(rows), total_pitches), "",
             "%-3s %-34s %6s  %-24s %-5s %-8s %-3s %s" % ("#", "Idea", "Score", "Tier", "IN", "Capital", "Tries", "Last")]
    for i, r in enumerate(rows, 1):
        lines.append("%-3d %-34s %6.2f  %-24s %-5s %-8s %-5d %s" % (
            i, r["title"][:34], r["score"], r["tier"][:24], "%d/%d" % (r["in_count"], r["seated"]),
            usd(r["committed_usd"]), r["tries"], r["created_at"][:10]))
    if seat_stats:
        lines += ["", "Seat calibration (actual IN rate vs target):"]
        for seat, st in seat_stats.items():
            name = cfg["seats"].get(seat, {}).get("name", seat)
            tgt = cfg["seats"].get(seat, {}).get("target_in_rate")
            lines.append("  %-16s %-16s %2d/%-3d %5s   target %s" % (
                seat, name[:16], st["in"], st["n"], pct(st["in"] / float(st["n"]), 0) if st["n"] else "—",
                pct(tgt, 0) if tgt is not None else "—"))
    return "\n".join(lines)
