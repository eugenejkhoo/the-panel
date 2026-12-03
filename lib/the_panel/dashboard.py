"""The shared leaderboard dashboard: documents for a claude.ai Data artifact's store.

Every finalized pitch becomes one document in the collection COLLECTION. Claude
writes them with its ArtifactData tool; this module only builds them, so the
engine stays offline and deterministic.
"""

import json
import os
from pathlib import Path

from . import report
from .config import dim_ids, seat_label
from .paths import PLUGIN_ROOT, panel_home

COLLECTION = "data/panel/pitches"
TITLE = "The Panel Leaderboard"
SOURCE_DIR = PLUGIN_ROOT / "dashboard"
DOC_SCHEMA = 1


def _project_name(project):
    # Only the folder name: the dashboard has no use for local paths.
    return Path(project).name if project else None


def _num(x, places=4):
    return round(float(x), places) if x is not None else None


def _base(meta, dossier, result, finalized_at, scoring_hash, plugin_version):
    c = result["components"]
    lo, hi = result["swing"]
    return {
        "doc_schema": DOC_SCHEMA,
        "pitch_id": meta["id"],
        "idea_id": dossier["idea_id"],
        "title": dossier["title"],
        "one_liner": dossier.get("one_liner"),
        "stage": dossier.get("stage"),
        "mode": meta.get("mode", "pitch"),
        "parent_id": meta.get("parent_id"),
        "project": _project_name(meta.get("project")),
        "created_at": meta.get("created_at"),
        "finalized_at": finalized_at,
        "date": (finalized_at or meta.get("created_at") or "")[:10],
        "plugin_version": plugin_version,
        "scoring_hash": scoring_hash,
        "research": bool(meta.get("flags", {}).get("research", True)),
        "floor": bool(meta.get("flags", {}).get("floor", True)),
        "score": _num(result["score"], 2),
        "tier": result["tier"],
        "capital": _num(c["C"]),
        "votes": _num(c["V"]),
        "merit": _num(c["M"]),
        "swing_low": _num(lo, 2),
        "swing_high": _num(hi, 2),
        "in_count": int(result["in_count"]),
        "seated": int(result.get("n") or len(result.get("seats", {}))),
        "committed_usd": int(result["committed_usd"]),
        "effective_usd": int(round(result.get("effective_usd", result["committed_usd"]))),
        "delta_score": None,
        "within_noise": None,
    }


def pitch_doc(pitch_dir, cfg):
    """Full document for a finalized pitch folder (needs session.json and score.json)."""
    d = Path(pitch_dir)
    session = json.loads((d / "session.json").read_text())
    result = json.loads((d / "score.json").read_text())
    meta, dossier, brief = session["meta"], session["dossier"], session.get("brief")
    r1, floor = session.get("round1", {}), session.get("floor", {})
    doc = _base(meta, dossier, result, result.get("finalized_at") or session.get("finalized_at"),
                result.get("scoring_hash") or session.get("scoring_hash"), meta.get("plugin_version"))
    delta = result.get("delta")
    if delta:
        doc["delta_score"] = _num(delta["score"], 2)
        doc["within_noise"] = bool(delta["within_noise"])
    dims = dim_ids(cfg)
    seats = []
    for seat, s in result["seats"].items():
        name, title = seat_label(cfg, seat, brief)
        v = r1.get(seat, {})
        f = s["final"]
        fl = floor.get(seat) or {}
        seats.append({
            "seat": seat, "name": name, "title": title,
            "sealed_vote": s["r1"]["vote"], "vote": f["vote"],
            "amount_usd": int(f["amount_usd"] or 0), "post_money_usd": int(f["post_money_usd"] or 0),
            "instrument": f.get("instrument") if f["vote"] == "IN" else None,
            "W": _num(s["W"], 2), "move": s.get("move"),
            "headline": v.get("headline"),
            "line": fl.get("line") or v.get("line"),
            "rubric": {k: s["rubric"][k]["score"] for k in dims if k in s["rubric"]},
        })
    doc["seats"] = seats
    doc["prove_its"] = [
        {"rank": i, "category": p.get("category"), "experiment": p["experiment"], "metric": p["metric"],
         "pass_threshold": p["pass_threshold"], "within_days": int(p["within_days"]),
         "then_amount_usd": int(p["then_amount_usd"] or 0), "names": p["name"]}
        for i, p in enumerate(report.top_prove_its(r1, cfg, brief, n=3), 1)
    ]
    obs = report.objections(r1, cfg, brief)
    obs.sort(key=lambda o: {"deal-breaker": 0, "concern": 1, "question": 2}.get(o["kind"], 3))
    doc["objections"] = [{"name": o["name"], "kind": o["kind"], "text": o["text"]} for o in obs[:6]]
    doc["details"] = "full"
    return doc


def ledger_doc(row, cfg):
    """Summary document from a ledger row, for pitches whose folder isn't here."""
    meta = {"id": row["pitch_id"], "mode": row.get("mode"), "parent_id": row.get("parent_id"),
            "project": row.get("project"), "created_at": row.get("created_at"), "flags": row.get("flags", {})}
    dossier = {"idea_id": row["idea_id"], "title": row["title"]}
    result = {"score": row["score"], "tier": row["tier"], "components": row["components"],
              "swing": row.get("swing") or [row["score"], row["score"]], "in_count": row["in_count"],
              "n": row.get("seated"), "committed_usd": row["committed_usd"], "seats": row.get("seats", {})}
    doc = _base(meta, dossier, result, row.get("finalized_at"), row.get("scoring_hash"), row.get("plugin_version"))
    seats = []
    for seat, s in row.get("seats", {}).items():
        name, title = seat_label(cfg, seat)
        seats.append({"seat": seat, "name": name, "title": title, "sealed_vote": None, "vote": s["vote"],
                      "amount_usd": int(s.get("amount_usd") or 0), "post_money_usd": int(s.get("post_money_usd") or 0),
                      "instrument": None, "W": _num(s.get("W"), 2), "move": None, "headline": None, "line": None,
                      "rubric": s.get("rubric", {})})
    doc.update(seats=seats, prove_its=[], objections=[], details="summary")
    return doc


# --------------------------------------------------------------------------- #
# Setting the dashboard up
# --------------------------------------------------------------------------- #


def setup_docs():
    """[(collection, doc_id, data)] that turn an empty Data artifact into the leaderboard."""
    store = json.loads((SOURCE_DIR / "store.json").read_text())
    docs = [(c, i, data) for c, i, data in ((x["collection"], x["doc_id"], x["data"]) for x in store["docs"])]
    docs.append(("files", "index.html", {"text": (SOURCE_DIR / "index.html").read_text()}))
    return docs


def _url_file():
    return panel_home() / "dashboard.json"


def get_url():
    """The dashboard's claude.ai URL: $THE_PANEL_DASHBOARD, else the saved one, else None."""
    env = os.environ.get("THE_PANEL_DASHBOARD", "").strip()
    if env:
        return env
    try:
        return json.loads(_url_file().read_text()).get("url") or None
    except (OSError, ValueError):
        return None


def set_url(url):
    path = _url_file()
    if url is None:
        if path.exists():
            path.unlink()
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"url": url}, indent=2) + "\n")
    return path


def valid_url(url):
    return url.startswith("https://claude.ai/artifact/") or url.startswith("https://claude.ai/code/artifact/")
