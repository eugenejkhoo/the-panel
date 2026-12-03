"""Ledgers: one JSON line per finalized pitch. Upserts are idempotent by pitch_id."""

import json
import os
from pathlib import Path

from .score import panel_score, weighted_score


def read(path):
    rows = []
    if path is None or not Path(path).exists():
        return rows
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def upsert(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [r for r in read(path) if r.get("pitch_id") != row["pitch_id"]]
    rows.append(row)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    os.replace(str(tmp), str(path))


def merged(paths):
    best = {}
    for p in paths:
        for r in read(p):
            pid = r.get("pitch_id")
            if pid and (pid not in best or r.get("finalized_at", "") >= best[pid].get("finalized_at", "")):
                best[pid] = r
    return list(best.values())


def make_row(meta, dossier, result, cfg_hash, finalized_at, plugin_version):
    return {
        "pitch_id": meta["id"],
        "idea_id": dossier["idea_id"],
        "title": dossier["title"],
        "mode": meta.get("mode", "pitch"),
        "parent_id": meta.get("parent_id"),
        "project": meta.get("project"),
        "created_at": meta["created_at"],
        "finalized_at": finalized_at,
        "plugin_version": plugin_version,
        "scoring_hash": cfg_hash,
        "flags": meta.get("flags", {}),
        "seated": result["n"],
        "score": result["score"],
        "tier": result["tier"],
        "components": result["components"],
        "swing": result["swing"],
        "in_count": result["in_count"],
        "committed_usd": result["committed_usd"],
        "seats": {
            s: {
                "vote": d["final"]["vote"],
                "amount_usd": d["final"]["amount_usd"],
                "post_money_usd": d["final"]["post_money_usd"],
                "W": d["W"],
                "rubric": {k: v["score"] for k, v in d["rubric"].items()},
            }
            for s, d in result["seats"].items()
        },
    }


def rescore_row(row, cfg):
    """Recompute a row's score under the current config from its stored rubric/decisions."""
    seat_w, decisions = {}, {}
    for s, d in row["seats"].items():
        if s not in cfg["seats"]:
            continue
        caps = {k: {"score": v} for k, v in d["rubric"].items()}
        seat_w[s] = weighted_score(caps, cfg["seats"][s]["weights"])
        decisions[s] = {k: d[k] for k in ("vote", "amount_usd", "post_money_usd")}
    res = panel_score(decisions, seat_w, cfg)
    out = dict(row)
    out.update({k: res[k] for k in ("score", "tier", "components", "in_count", "committed_usd")})
    return out


def leaderboard(rows, cfg, rescore=False):
    """Latest pitch per idea, ranked by score; plus per-seat IN-rate stats."""
    if rescore:
        rows = [rescore_row(r, cfg) for r in rows]
    by_idea = {}
    for r in rows:
        by_idea.setdefault(r["idea_id"], []).append(r)
    board = []
    for idea, rs in by_idea.items():
        rs.sort(key=lambda r: r.get("created_at", ""))
        latest = dict(rs[-1])
        latest["tries"] = len(rs)
        latest["best_score"] = max(r["score"] for r in rs)
        board.append(latest)
    board.sort(key=lambda r: (-r["score"], r.get("created_at", "")))
    stats = {}
    for r in rows:
        for s, d in r.get("seats", {}).items():
            st = stats.setdefault(s, {"n": 0, "in": 0})
            st["n"] += 1
            st["in"] += 1 if d.get("vote") == "IN" else 0
    order = list(cfg["seats"].keys())
    stats = {s: stats[s] for s in sorted(stats, key=lambda s: order.index(s) if s in order else 99)}
    return board, stats
