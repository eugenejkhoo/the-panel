"""`the-panel` command line. Exit codes: 0 ok, 1 invalid data, 2 usage, 3 lookup/environment."""

import argparse
import datetime as _dt
import json
import shutil
import sys
from pathlib import Path

from . import dashboard, ledger, report
from .config import config_hash, load_config, seat_ids, seat_label
from .paths import (find_pitch, global_ledger, panel_home, pitches_root, plugin_version, project_ledger,
                    resolve_project, slugify)
from .schema import (evidence_index, extract_json, redact, validate_brief, validate_dossier, validate_floor,
                     validate_verdict)
from .score import score_session


class CliError(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def _now():
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)


def _load_json(path, tolerant=False):
    try:
        text = Path(path).read_text()
    except OSError:
        raise CliError("missing file: %s" % path)
    try:
        if tolerant:
            return extract_json(text, want=tolerant if isinstance(tolerant, str) else None)
        return json.loads(text)
    except ValueError as e:
        raise CliError("%s is not valid JSON: %s" % (path, e))


def _meta(d):
    return _load_json(Path(d) / "meta.json")


def _pitch_dir(ref, project_arg=None):
    try:
        return find_pitch(ref, resolve_project(project_arg))
    except LookupError as e:
        raise CliError(str(e), 3)


def _parse_seats(text, cfg):
    if not text:
        return list(cfg.get("default_seats") or seat_ids(cfg))
    seats = [s.strip().lower() for s in text.split(",") if s.strip()]
    bad = [s for s in seats if s not in cfg["seats"]]
    if bad:
        raise CliError("unknown seat(s) %s; choose from %s" % (bad, ", ".join(seat_ids(cfg))), 2)
    return list(dict.fromkeys(seats))


def _load_inputs(d, cfg, strict=True):
    """Validated dossier and brief (brief may be None)."""
    dossier, res = validate_dossier(_load_json(d / "dossier.json"), cfg)
    if res.errors and strict:
        raise CliError("dossier.json is invalid:\n  " + "\n  ".join(res.errors))
    brief = None
    if (d / "brief.json").exists():
        brief, bres = validate_brief(_load_json(d / "brief.json", tolerant=True), cfg)
        if bres.errors and strict:
            raise CliError("brief.json is invalid:\n  " + "\n  ".join(bres.errors))
    return dossier, brief


def _validate_round(d, meta, cfg, idx, round_name, r1=None):
    """seat -> (verdict|None, Result|None, status)"""
    out = {}
    for seat in meta["seats"]:
        f = d / round_name / ("%s.json" % seat)
        if not f.exists():
            out[seat] = (None, None, "MISSING")
            continue
        try:
            raw = extract_json(f.read_text(), want="seat")
        except ValueError as e:
            out[seat] = (None, None, "NOT JSON (%s)" % e)
            continue
        if round_name == "r1":
            v, res = validate_verdict(raw, seat, cfg, idx)
        else:
            if r1 is None or seat not in r1:
                out[seat] = (None, None, "NO SEALED VERDICT")
                continue
            v, res = validate_floor(raw, seat, r1[seat], cfg)
        out[seat] = (v if res.ok else None, res, "OK" if res.ok else "INVALID")
    return out


def _print_round(name, results):
    for seat, (_, res, status) in results.items():
        extra = ""
        if res is not None and res.ok and res.warnings:
            extra = " (%d fixed: %s)" % (len(res.warnings), "; ".join(res.warnings[:3]))
        print("%s/%s: %s%s" % (name, seat, status, extra))
        if res is not None and not res.ok:
            for e in res.errors:
                print("    - " + e)


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #


def cmd_new(a):
    cfg = load_config()
    project = resolve_project(a.project)
    parent_dir = parent_meta = None
    if a.parent:
        parent_dir = _pitch_dir(a.parent, a.project)
        parent_meta = _meta(parent_dir)
    seats = _parse_seats(a.seats, cfg) if (a.seats or not parent_meta) else parent_meta["seats"]
    slug_src = a.slug
    if not slug_src and parent_dir and (parent_dir / "dossier.json").exists():
        slug_src = _load_json(parent_dir / "dossier.json").get("idea_id")
    slug = slugify(slug_src)
    now = _now()
    root = pitches_root(project)
    pid = a.id or "%s-%s%s" % (now.strftime("%Y%m%d-%H%M"), "rebut-" if parent_dir else "", slug)
    d = root / pid
    if d.exists():
        if a.id:
            raise CliError("pitch folder already exists: %s" % d, 2)
        n = 2
        while (root / ("%s-%d" % (pid, n))).exists():
            n += 1
        pid = "%s-%d" % (pid, n)
        d = root / pid
    (d / "r1").mkdir(parents=True)
    (d / "floor").mkdir()
    meta = {
        "schema": 1, "id": pid, "created_at": now.isoformat(), "project": str(project) if project else None,
        "mode": "rebut" if parent_dir else "pitch",
        "parent_id": parent_meta["id"] if parent_meta else None,
        "parent_dir": str(parent_dir) if parent_dir else None,
        "flags": {"research": not a.no_research, "floor": not a.sealed, "demo": bool(a.demo)},
        "seats": seats, "plugin_version": plugin_version(),
    }
    (d / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    if parent_dir:
        for name in ("dossier.json", "brief.json"):
            if (parent_dir / name).exists():
                shutil.copy(str(parent_dir / name), str(d / name))
        _render_inputs(d, cfg)
        p_r1, p_floor = _final_verdicts(parent_dir, cfg)
        brief = _load_json(d / "brief.json", tolerant=True) if (d / "brief.json").exists() else None
        (d / "previous.md").write_text(report.render_previous(p_r1, p_floor, cfg, brief))
    brief = _load_json(d / "brief.json", tolerant=True) if (d / "brief.json").exists() else None
    out = {
        "id": pid, "dir": str(d), "project": meta["project"], "mode": meta["mode"],
        "parent_id": meta["parent_id"], "flags": meta["flags"],
        "seats": [dict(zip(("name", "title"), seat_label(cfg, s, brief)), id=s, agent="the-panel:%s" % s) for s in seats],
    }
    print(json.dumps(out, indent=2))


def _final_verdicts(d, cfg):
    """Validated sealed verdicts and floor moves of an existing pitch."""
    meta = _meta(d)
    dossier, brief = _load_inputs(d, cfg, strict=False)
    idx = evidence_index(dossier, brief)
    r1 = {s: v for s, (v, _, _) in _validate_round(d, meta, cfg, idx, "r1").items() if v}
    floor = {s: v for s, (v, _, _) in _validate_round(d, meta, cfg, idx, "floor", r1).items() if v}
    return r1, floor


def _render_inputs(d, cfg):
    msgs = []
    dossier, res = validate_dossier(_load_json(d / "dossier.json"), cfg)
    if res.errors:
        raise CliError("dossier.json is invalid:\n  " + "\n  ".join(res.errors))
    (d / "dossier.md").write_text(report.render_dossier(dossier, cfg))
    grades = {}
    for e in dossier.get("evidence", []):
        grades[e["grade"]] = grades.get(e["grade"], 0) + 1
    msgs.append("DOSSIER OK: %d evidence items (%s)%s" % (
        len(dossier.get("evidence", [])),
        ", ".join("grade %d x%d" % (g, n) for g, n in sorted(grades.items())) or "none",
        ("; fixed: " + "; ".join(res.warnings)) if res.warnings else ""))
    if (d / "brief.json").exists():
        brief, bres = validate_brief(_load_json(d / "brief.json", tolerant="facts"), cfg)
        if bres.errors:
            raise CliError("brief.json is invalid:\n  " + "\n  ".join(bres.errors))
        (d / "brief.json").write_text(json.dumps(brief, indent=2) + "\n")
        (d / "brief.md").write_text(report.render_brief(brief, cfg, dossier["title"]))
        msgs.append("BRIEF OK: %s, %d facts, %d competitors" % (
            "web-verified" if brief.get("web_used") else "UNVERIFIED", len(brief.get("facts", [])), len(brief.get("competitors", []))))
        if brief.get("insider_spec"):
            (d / "insider.md").write_text(report.render_insider(brief["insider_spec"]))
            sp = brief["insider_spec"]
            msgs.append("INSIDER: %s, %s (%s)" % (sp["display_name"], sp["title"], sp["industry"]))
    else:
        (d / "brief.md").write_text("# Market brief\n\n> Research status: NONE. No market research for this pitch; judge from the dossier and your own knowledge, and treat unverified market claims as grade 0.\n")
        msgs.append("BRIEF: none (placeholder brief.md written)")
    return msgs


def cmd_prepare(a):
    d = _pitch_dir(a.pitch)
    cfg = load_config()
    if not (d / "dossier.json").exists():
        raise CliError("write %s first" % (d / "dossier.json"))
    for m in _render_inputs(d, cfg):
        print(m)
    meta = _meta(d)
    if "insider" in meta["seats"] and not (d / "insider.md").exists():
        print("WARNING: the insider seat is seated but brief.json has no insider_spec")
    print("READY: panelists read %s/dossier.md and brief.md" % d)


def cmd_validate(a):
    d = _pitch_dir(a.pitch)
    cfg = load_config()
    meta = _meta(d)
    dossier, brief = _load_inputs(d, cfg)
    idx = evidence_index(dossier, brief)
    r1_res = _validate_round(d, meta, cfg, idx, "r1")
    bad = 0
    if a.round in ("r1", "all"):
        _print_round("r1", r1_res)
        bad += sum(1 for _, (v, _, _) in r1_res.items() if v is None)
    if a.round in ("floor", "all"):
        r1 = {s: v for s, (v, _, _) in r1_res.items() if v}
        fl = _validate_round(d, meta, cfg, idx, "floor", r1)
        fl = {s: x for s, x in fl.items() if s in r1}
        _print_round("floor", fl)
        bad += sum(1 for _, (v, _, _) in fl.items() if v is None)
    print("RESULT: %s" % ("all valid" if not bad else "%d seat file(s) missing or invalid" % bad))
    return 1 if bad else 0


def cmd_floor_sheet(a):
    d = _pitch_dir(a.pitch)
    cfg = load_config()
    meta = _meta(d)
    dossier, brief = _load_inputs(d, cfg)
    if not meta["flags"].get("floor", True):
        print("FLOOR: SKIP (sealed-bid pitch, --sealed)")
        return 0
    idx = evidence_index(dossier, brief)
    r1 = {s: v for s, (v, _, _) in _validate_round(d, meta, cfg, idx, "r1").items() if v}
    if not r1:
        raise CliError("no valid sealed verdicts yet; run validate")
    ins = [s for s, v in r1.items() if v["vote"] == "IN"]
    if not ins:
        print("FLOOR: SKIP (nobody is IN after the sealed round)")
        return 0
    path = d / "floor-sheet.md"
    path.write_text(report.render_floor_sheet(dossier["title"], r1, cfg, brief))
    print("FLOOR: READY (%d panelists, %d IN: %s)" % (len(r1), len(ins), ", ".join(ins)))
    print("SEATS: %s" % ",".join(r1.keys()))
    print("SHEET: %s" % path)
    return 0


def cmd_finalize(a):
    d = _pitch_dir(a.pitch)
    cfg = load_config()
    meta = _meta(d)
    dossier, brief = _load_inputs(d, cfg)
    idx = evidence_index(dossier, brief)
    r1_res = _validate_round(d, meta, cfg, idx, "r1")
    r1 = {s: v for s, (v, _, _) in r1_res.items() if v}
    failures = {s: (st if res is None else "; ".join(res.errors)) for s, (v, res, st) in r1_res.items() if v is None}
    if failures and not a.allow_missing:
        _print_round("r1", r1_res)
        raise CliError("%d seat(s) missing or invalid; fix them or pass --allow-missing" % len(failures))
    if not r1:
        raise CliError("no valid sealed verdicts to score")
    warnings = ["r1/%s: %s" % (s, w) for s, (v, res, _) in r1_res.items() if v and res for w in res.warnings]
    floor = {}
    if meta["flags"].get("floor", True):
        fl_res = _validate_round(d, meta, cfg, idx, "floor", r1)
        for s, (v, res, st) in fl_res.items():
            if s not in r1 or st == "MISSING":
                continue
            if v:
                floor[s] = v
                warnings += ["floor/%s: %s" % (s, w) for w in res.warnings]
            else:
                warnings.append("floor/%s ignored (%s); sealed decision stands" % (s, "; ".join(res.errors) if res else st))
    r1, hits1 = redact(r1, cfg.get("denylist"))
    floor, hits2 = redact(floor, cfg.get("denylist"))
    if hits1 or hits2:
        warnings.append("redacted real-person references: %s" % ", ".join(sorted(set(hits1 + hits2))))
    for s, why in failures.items():
        warnings.append("r1/%s excluded from scoring: %s" % (s, why))

    result = score_session(r1, floor, idx, cfg)
    chash = config_hash(cfg)
    delta = None
    if meta.get("parent_dir") and (Path(meta["parent_dir"]) / "score.json").exists():
        ps = _load_json(Path(meta["parent_dir"]) / "score.json")
        diff = round(result["score"] - ps["score"], 2)
        noise = (ps["swing"][1] - ps["swing"][0]) / 2.0
        delta = {"parent_id": meta["parent_id"], "parent_score": ps["score"], "parent_tier": ps["tier"], "score": diff,
                 "C": round(result["components"]["C"] - ps["components"]["C"], 4),
                 "V": round(result["components"]["V"] - ps["components"]["V"], 4),
                 "M": round(result["components"]["M"] - ps["components"]["M"], 4),
                 "within_noise": abs(diff) < noise}
    finalized = _now().isoformat()
    session = {"schema": 1, "meta": meta, "dossier": dossier, "brief": brief, "round1": r1, "floor": floor,
               "failures": failures, "warnings": warnings, "finalized_at": finalized, "scoring_hash": chash}
    (d / "session.json").write_text(json.dumps(session, indent=2) + "\n")
    score_doc = dict(result, pitch_id=meta["id"], scoring_hash=chash, delta=delta, finalized_at=finalized)
    (d / "score.json").write_text(json.dumps(score_doc, indent=2) + "\n")
    (d / "report.md").write_text(report.render_report(meta, dossier, brief, r1, floor, result, cfg, warnings, delta, chash))
    row = ledger.make_row(meta, dossier, result, chash, finalized, plugin_version())
    project = Path(meta["project"]) if meta.get("project") else None
    for lp in (project_ledger(project), global_ledger()):
        if lp is not None:
            try:
                ledger.upsert(lp, row)
            except OSError as e:
                print("WARNING: could not write ledger %s: %s" % (lp, e), file=sys.stderr)
    print(report.render_scoreboard(meta, dossier, result, r1, cfg, brief, delta, d / "report.md", floor))
    if failures:
        print("NOTE: scored without %s" % ", ".join(failures))
    return 0


def cmd_show(a):
    d = _pitch_dir(a.pitch, a.project)
    if not (d / "session.json").exists():
        raise CliError("pitch %s has not been finalized" % d.name)
    s = _load_json(d / "session.json")
    sc = _load_json(d / "score.json")
    cfg = load_config()
    print(report.render_scoreboard(s["meta"], s["dossier"], sc, s["round1"], cfg, s.get("brief"), sc.get("delta"), d / "report.md", s.get("floor")))


def cmd_find(a):
    d = _pitch_dir(a.pitch, a.project)
    m = _meta(d)
    print(json.dumps({"id": m["id"], "dir": str(d), "mode": m.get("mode"), "created_at": m["created_at"],
                      "finalized": (d / "score.json").exists()}, indent=2))


def cmd_objections(a):
    d = _pitch_dir(a.pitch, a.project)
    cfg = load_config()
    r1, floor = _final_verdicts(d, cfg)
    if not r1:
        raise CliError("no valid verdicts in %s" % d)
    brief = _load_json(d / "brief.json", tolerant=True) if (d / "brief.json").exists() else None
    if (d / "score.json").exists():
        sc = _load_json(d / "score.json")
        print("Pitch %s scored %.2f (%s)." % (d.name, sc["score"], sc["tier"]))
    for i, o in enumerate(report.objections(r1, cfg, brief), 1):
        print("O%d [%s, %s] %s" % (i, o["name"], o["kind"], o["text"]))


def cmd_leaderboard(a):
    cfg = load_config()
    project = resolve_project(a.project)
    paths = []
    if a.scope in ("all", "project") and project_ledger(project):
        paths.append(project_ledger(project))
    if a.scope in ("all", "global"):
        paths.append(global_ledger())
    rows = ledger.merged(paths)
    board, stats = ledger.leaderboard(rows, cfg, rescore=a.rescore)
    if a.top:
        board = board[: a.top]
    print(report.render_leaderboard(board, stats, cfg, len(rows)))


def cmd_config(a):
    cfg = load_config()
    override = panel_home() / "scoring.json"
    if a.init:
        if override.exists():
            print("override already exists: %s" % override)
        else:
            override.parent.mkdir(parents=True, exist_ok=True)
            override.write_text(json.dumps({"weights": cfg["weights"], "tiers": cfg["tiers"]}, indent=2) + "\n")
            print("wrote %s (edit it; keys you add override the plugin defaults)" % override)
    print(json.dumps({"override": str(override), "override_exists": override.exists(), "hash": config_hash(cfg),
                      "seats": seat_ids(cfg), "weights": cfg["weights"]}, indent=2))


def _write_doc(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _dashboard_line():
    url = dashboard.get_url()
    return "DASHBOARD: %s" % (url or "not saved (find the artifact titled '%s')" % dashboard.TITLE)


def cmd_dashboard(a):
    cfg = load_config()
    if a.action == "url":
        if a.set and a.clear:
            raise CliError("use --set or --clear, not both", 2)
        if a.set:
            if not dashboard.valid_url(a.set):
                raise CliError("not a claude.ai artifact link: %s" % a.set, 2)
            print("saved to %s" % dashboard.set_url(a.set))
        elif a.clear:
            print("cleared %s" % dashboard.set_url(None))
        print(_dashboard_line())
        return 0
    if a.action == "doc":
        d = _pitch_dir(a.pitch or "latest", a.project)
        if not (d / "session.json").exists():
            raise CliError("pitch %s has not been finalized" % d.name)
        doc = dashboard.pitch_doc(d, cfg)
        out = d / "dashboard-doc.json"
        _write_doc(out, doc)
        print("COLLECTION: %s" % dashboard.COLLECTION)
        print("DOC_ID: %s" % doc["pitch_id"])
        print("FILE: %s" % out)
        print(_dashboard_line())
        return 0
    out_dir = Path(a.out).expanduser() if a.out else panel_home() / "dashboard-out"
    if a.action == "setup":
        files = []
        for coll, doc_id, data in dashboard.setup_docs():
            f = out_dir / "setup" / ("%s--%s.json" % (coll.replace("/", "-"), doc_id))
            _write_doc(f, data)
            files.append({"collection": coll, "doc_id": doc_id, "file": str(f)})
        print(json.dumps({"title": dashboard.TITLE, "docs": files}, indent=2))
        return 0
    # sync: one document per pitch in the ledgers
    project = resolve_project(a.project)
    paths = []
    if a.scope in ("all", "project") and project_ledger(project):
        paths.append(project_ledger(project))
    if a.scope in ("all", "global"):
        paths.append(global_ledger())
    rows = sorted(ledger.merged(paths), key=lambda r: r.get("finalized_at", ""))
    docs = []
    for row in rows:
        pid = row["pitch_id"]
        roots = [Path(row["project"]) / ".panel" / "pitches"] if row.get("project") else []
        roots.append(panel_home() / "pitches")
        folder = next((r / pid for r in roots if (r / pid / "session.json").exists()), None)
        doc = dashboard.pitch_doc(folder, cfg) if folder else dashboard.ledger_doc(row, cfg)
        f = out_dir / "pitches" / ("%s.json" % pid)
        _write_doc(f, doc)
        docs.append({"doc_id": pid, "file": str(f), "details": doc["details"], "title": doc["title"], "score": doc["score"]})
    print(json.dumps({"collection": dashboard.COLLECTION, "count": len(docs), "docs": docs}, indent=2))
    print(_dashboard_line())
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="the-panel", description="Scoring engine for The Panel plugin.")
    sub = p.add_subparsers(dest="cmd")

    n = sub.add_parser("new", help="create a pitch folder")
    n.add_argument("--project")
    n.add_argument("--id")
    n.add_argument("--slug", help="title or slug for the folder name")
    n.add_argument("--seats", help="comma-separated seat ids (default: all)")
    n.add_argument("--no-research", action="store_true")
    n.add_argument("--sealed", action="store_true")
    n.add_argument("--demo", action="store_true")
    n.add_argument("--parent", help="pitch id to rebut (copies its dossier and brief)")
    n.set_defaults(fn=cmd_new)

    for name, fn, hlp in (("prepare", cmd_prepare, "validate dossier.json/brief.json and render the markdown panelists read"),
                          ("floor-sheet", cmd_floor_sheet, "build the Round 2 sheet, or say SKIP"),):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("pitch")
        s.set_defaults(fn=fn)

    v = sub.add_parser("validate", help="check seat verdict files")
    v.add_argument("pitch")
    v.add_argument("--round", choices=["r1", "floor", "all"], default="r1")
    v.set_defaults(fn=cmd_validate)

    f = sub.add_parser("finalize", help="score, write report.md and the ledgers, print the scoreboard")
    f.add_argument("pitch")
    f.add_argument("--allow-missing", action="store_true")
    f.set_defaults(fn=cmd_finalize)

    for name, fn, hlp in (("show", cmd_show, "re-print a finalized pitch's scoreboard"),
                          ("find", cmd_find, "resolve a pitch id/prefix/'latest' to its folder"),
                          ("objections", cmd_objections, "numbered objections from a pitch, for rebuttals")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("pitch", nargs="?", default="latest")
        s.add_argument("--project")
        s.set_defaults(fn=fn)

    lb = sub.add_parser("leaderboard", help="rank every idea pitched")
    lb.add_argument("--scope", choices=["all", "project", "global"], default="all")
    lb.add_argument("--top", type=int)
    lb.add_argument("--rescore", action="store_true", help="recompute scores with the current config")
    lb.add_argument("--project")
    lb.set_defaults(fn=cmd_leaderboard)

    c = sub.add_parser("config", help="show scoring config; --init writes a user override")
    c.add_argument("--init", action="store_true")
    c.set_defaults(fn=cmd_config)

    db = sub.add_parser("dashboard", help="documents for the shared leaderboard dashboard on claude.ai")
    db.add_argument("action", choices=["doc", "sync", "setup", "url"],
                    help="doc: one pitch; sync: every ledgered pitch; setup: the page and its data source; url: show or save the link")
    db.add_argument("pitch", nargs="?", help="pitch for 'doc' (default: latest)")
    db.add_argument("--project")
    db.add_argument("--scope", choices=["all", "project", "global"], default="all", help="ledgers to read for 'sync'")
    db.add_argument("--out", help="folder for 'sync' and 'setup' files (default: the panel home)")
    db.add_argument("--set", metavar="URL", help="save the dashboard link (for 'url')")
    db.add_argument("--clear", action="store_true", help="forget the saved link (for 'url')")
    db.set_defaults(fn=cmd_dashboard)
    return p


def main(argv=None):
    parser = build_parser()
    a = parser.parse_args(argv)
    if not getattr(a, "fn", None):
        parser.print_help()
        return 2
    try:
        return a.fn(a) or 0
    except CliError as e:
        print("the-panel: %s" % e, file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
