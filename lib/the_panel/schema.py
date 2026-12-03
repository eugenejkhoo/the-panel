"""Validation: a small JSON-Schema subset plus the panel's semantic rules.

Philosophy: structural problems (missing fields, wrong types, bad enums) are
errors, so the seat gets re-run. Cosmetic problems (text too long, too many
list items, a bid off the 25k grid, an unknown evidence id) are fixed in place
and reported as warnings, so a good verdict is never thrown away over a typo.
"""

import json
import re

from .config import dim_ids, load_schema, seat_ids

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "boolean": bool,
}


class Result:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def err(self, path, msg):
        self.errors.append("%s: %s" % (path or "$", msg))

    def warn(self, path, msg):
        self.warnings.append("%s: %s" % (path or "$", msg))

    @property
    def ok(self):
        return not self.errors


# --------------------------------------------------------------------------- #
# JSON extraction
# --------------------------------------------------------------------------- #

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def _close_unbalanced(text):
    """Append the closers a truncated JSON object is missing (string-aware)."""
    stack, in_str, esc = [], False, False
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack:
            stack.pop()
    if in_str or not stack:
        return None
    return text + "".join(reversed(stack))


def extract_json(text, want=None):
    """Pull the pitch object out of agent output.

    Tolerates code fences, prose around the JSON, and a missing closing brace
    or bracket at the end. When `want` names a key, only objects containing it
    count, so a nested fragment is never mistaken for the whole verdict.
    """
    text = text.strip().lstrip("\ufeff")

    def ok(obj):
        return isinstance(obj, dict) and (want is None or want in obj)

    candidates = [text] + [b.strip() for b in _FENCE.findall(text)]
    start = text.find("{")
    if start > 0:
        candidates.append(text[start:])
    for cand in candidates:
        for attempt in (cand, _close_unbalanced(cand)):
            if not attempt:
                continue
            try:
                obj = json.loads(attempt)
            except ValueError:
                continue
            if ok(obj):
                return obj
    decoder = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            obj, _ = decoder.raw_decode(text[i:])
        except ValueError:
            continue
        if ok(obj):
            return obj
    raise ValueError("no JSON object%s found in the text" % (" with %r" % want if want else ""))


# --------------------------------------------------------------------------- #
# Schema subset
# --------------------------------------------------------------------------- #


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check(schema, value, path, res, cfg=None):
    """Validate `value` against `schema`; returns the (possibly fixed) value."""
    t = schema.get("type")
    if t == "integer":
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        if not _is_int(value):
            res.err(path, "expected an integer, got %r" % (value,))
            return value
    elif t == "number":
        if not (_is_int(value) or isinstance(value, float)):
            res.err(path, "expected a number, got %r" % (value,))
            return value
    elif t in _TYPES:
        if t == "string" and isinstance(value, list) and all(isinstance(x, str) for x in value):
            res.warn(path, "joined a list into one string")
            value = "; ".join(value)
        if t == "array" and isinstance(value, str):
            res.warn(path, "wrapped a string into a one-item list")
            value = [value]
        if not isinstance(value, _TYPES[t]):
            res.err(path, "expected %s, got %s" % (t, type(value).__name__))
            return value

    if "enum" in schema:
        allowed = schema["enum"]
        if value not in allowed:
            fixed = None
            if isinstance(value, str):
                for a in allowed:
                    if a.lower() == value.strip().lower().replace(" ", "_").replace("-", "_"):
                        fixed = a
            if fixed is None:
                res.err(path, "must be one of %s, got %r" % (allowed, value))
                return value
            res.warn(path, "normalised %r to %r" % (value, fixed))
            value = fixed

    if t in ("integer", "number"):
        if "minimum" in schema and value < schema["minimum"]:
            res.err(path, "must be >= %s" % schema["minimum"])
        if "maximum" in schema and value > schema["maximum"]:
            res.err(path, "must be <= %s" % schema["maximum"])

    if t == "string":
        if "pattern" in schema and not re.search(schema["pattern"], value):
            res.err(path, "does not match %s" % schema["pattern"])
        if len(value) < schema.get("minLength", 0):
            res.err(path, "must not be empty")
        mx = schema.get("maxLength")
        if mx and len(value) > mx:
            res.warn(path, "trimmed from %d to %d characters" % (len(value), mx))
            value = value[: mx - 1].rstrip() + "…"

    if t == "array":
        mx = schema.get("maxItems")
        if mx is not None and len(value) > mx:
            res.warn(path, "kept the first %d of %d items" % (mx, len(value)))
            value = value[:mx]
        if len(value) < schema.get("minItems", 0):
            res.err(path, "needs at least %d item(s)" % schema["minItems"])
        if "items" in schema:
            value = [check(schema["items"], v, "%s[%d]" % (path, i), res, cfg) for i, v in enumerate(value)]

    if t == "object":
        if schema.get("$dimensions"):
            return _check_rubric(value, path, res, cfg)
        for k in schema.get("required", []):
            if k not in value:
                res.err("%s.%s" % (path, k) if path else k, "is required")
        props = schema.get("properties", {})
        out = {}
        for k, v in value.items():
            sub = "%s.%s" % (path, k) if path else k
            out[k] = check(props[k], v, sub, res, cfg) if k in props else v
        value = out
    return value


def _check_rubric(value, path, res, cfg):
    item_schema = load_schema("rubric-item")
    out = {}
    for d in dim_ids(cfg):
        if d not in value:
            res.err("%s.%s" % (path, d), "is required (score every dimension)")
            continue
        item = value[d]
        if _is_int(item) or (isinstance(item, float) and item.is_integer()):
            res.warn("%s.%s" % (path, d), "bare score given; no evidence cited")
            item = {"score": int(item), "evidence": []}
        out[d] = check(item_schema, item, "%s.%s" % (path, d), res, cfg)
    for k in value:
        if k not in out and k not in dim_ids(cfg):
            res.warn("%s.%s" % (path, k), "unknown dimension dropped")
    return out


# --------------------------------------------------------------------------- #
# Semantic rules
# --------------------------------------------------------------------------- #


def _money_rules(v, cfg, res, path=""):
    """Shared IN/OUT money rules for verdicts and floor moves. Mutates v."""
    step, lo, hi = cfg["bid_step_usd"], cfg["min_bid_usd"], cfg["bankroll_usd"]
    if v.get("vote") == "OUT":
        if v.get("amount_usd") or v.get("post_money_usd") or v.get("instrument") not in (None, "none") or v.get("terms"):
            res.warn(path, "OUT: cleared amount, valuation, instrument and terms")
        v["amount_usd"], v["post_money_usd"], v["instrument"], v["terms"] = 0, 0, "none", []
        return
    amt = v.get("amount_usd", 0)
    if not _is_int(amt) or amt <= 0:
        res.err(path + "amount_usd", "IN needs a positive amount")
        return
    snapped = int(round(amt / float(step))) * step
    snapped = max(lo, min(hi, snapped))
    if snapped != amt:
        res.warn(path + "amount_usd", "snapped %s to %s (USD %s steps, min %s, max %s)" % (amt, snapped, step, lo, hi))
        v["amount_usd"] = snapped
    post = v.get("post_money_usd", 0)
    if not _is_int(post) or post <= 0:
        res.err(path + "post_money_usd", "IN needs the post-money valuation you'd invest at")
    elif post < v["amount_usd"]:
        res.err(path + "post_money_usd", "post-money (%s) can't be below the amount invested (%s)" % (post, v["amount_usd"]))
    if v.get("instrument") == "none":
        res.warn(path + "instrument", "IN with instrument 'none'; set to 'equity'")
        v["instrument"] = "equity"


def _check_seat(v, expected, cfg, res):
    seat = v.get("seat")
    seats = seat_ids(cfg)
    if expected is None:
        if seat not in seats:
            res.err("seat", "unknown seat %r" % (seat,))
        return
    if seat == expected:
        return
    if isinstance(seat, str) and seat.lower() in seats and seat.lower() != expected:
        res.err("seat", "verdict is from %r but was saved as %r" % (seat, expected))
        return
    res.warn("seat", "set seat %r -> %r" % (seat, expected))
    v["seat"] = expected


def evidence_index(dossier, brief):
    """id -> grade for every citable item. Unverified briefs count as grade 0."""
    idx = {}
    for e in (dossier or {}).get("evidence", []):
        idx[e["id"]] = e["grade"]
    if brief:
        web = brief.get("web_used", False)
        for f in brief.get("facts", []):
            idx[f["id"]] = f["grade"] if web else 0
    return idx


_VERDICT_DEFAULTS = {"terms": [], "deal_breakers": [], "key_question": ""}
_FLOOR_DEFAULTS = {"terms": [], "syndicate_with": [], "target_seat": "none", "reason": ""}


def _fill_defaults(raw, defaults, res):
    if not isinstance(raw, dict):
        return raw
    raw = dict(raw)
    for k, v in defaults.items():
        if k not in raw:
            res.warn(k, "missing; defaulted to %r" % (v,))
            raw[k] = list(v) if isinstance(v, list) else v
    if "instrument" not in raw and raw.get("vote") in ("IN", "OUT", "in", "out"):
        raw["instrument"] = "none" if str(raw["vote"]).upper() == "OUT" else "equity"
        res.warn("instrument", "missing; defaulted to %r" % raw["instrument"])
    return raw


def _hoist_from_rubric(raw, res):
    """A brace dropped after the rubric nests the rest of the verdict inside it."""
    rub = raw.get("rubric") if isinstance(raw, dict) else None
    if not isinstance(rub, dict):
        return raw
    top = set(load_schema("verdict")["properties"]) - {"rubric"}
    moved = [k for k in list(rub) if k in top and k not in raw]
    if moved:
        raw = dict(raw, rubric=dict(rub))
        for k in moved:
            raw[k] = raw["rubric"].pop(k)
        res.warn("rubric", "moved misplaced fields back to the top level: %s" % ", ".join(moved))
    return raw


def validate_verdict(raw, expected_seat, cfg, known_ids):
    res = Result()
    raw = _hoist_from_rubric(raw, res)
    raw = _fill_defaults(raw, _VERDICT_DEFAULTS, res)
    v = check(load_schema("verdict"), raw, "", res, cfg)
    if not isinstance(v, dict):
        return v, res
    _check_seat(v, expected_seat, cfg, res)
    if res.errors:
        return v, res
    _money_rules(v, cfg, res)
    # evidence ids: normalise and drop unknowns
    for d, item in v.get("rubric", {}).items():
        kept = []
        for eid in item.get("evidence", []):
            e = str(eid).strip().upper()
            if e in known_ids:
                if e not in kept:
                    kept.append(e)
            else:
                res.warn("rubric.%s.evidence" % d, "unknown evidence id %r dropped" % eid)
        item["evidence"] = kept
    p = v.get("prove_it", {})
    if "then_amount_usd" in p:
        step, hi = cfg["bid_step_usd"], cfg["bankroll_usd"]
        t = max(0, min(hi, int(round(p["then_amount_usd"] / float(step))) * step))
        if t != p["then_amount_usd"]:
            res.warn("prove_it.then_amount_usd", "snapped %s to %s" % (p["then_amount_usd"], t))
            p["then_amount_usd"] = t
    return v, res


_MOVES_FOR_CHANGE = {
    "come_in": {"come_in", "match", "team_up", "call_out"},
    "back_out": {"back_out", "call_out"},
    "raise": {"raise", "match", "team_up", "call_out"},
    "lower": {"lower", "match", "team_up", "call_out"},
    "hold": {"hold", "call_out", "team_up", "match"},
}


def classify_change(prev, new):
    if prev["vote"] == "OUT" and new["vote"] == "IN":
        return "come_in"
    if prev["vote"] == "IN" and new["vote"] == "OUT":
        return "back_out"
    if new["vote"] == "IN" and new["amount_usd"] > prev["amount_usd"]:
        return "raise"
    if new["vote"] == "IN" and new["amount_usd"] < prev["amount_usd"]:
        return "lower"
    return "hold"


def validate_floor(raw, expected_seat, prev, cfg):
    res = Result()
    raw = _fill_defaults(raw, _FLOOR_DEFAULTS, res)
    v = check(load_schema("floor"), raw, "", res, cfg)
    if not isinstance(v, dict):
        return v, res
    _check_seat(v, expected_seat, cfg, res)
    if res.errors:
        return v, res
    _money_rules(v, cfg, res)
    if res.errors:
        return v, res
    seats = seat_ids(cfg)
    tgt = str(v.get("target_seat", "none")).lower()
    if tgt not in seats and tgt != "none":
        res.warn("target_seat", "unknown seat %r set to 'none'" % v["target_seat"])
        tgt = "none"
    v["target_seat"] = tgt
    v["syndicate_with"] = [s for s in (str(x).lower() for x in v.get("syndicate_with", [])) if s in seats and s != v["seat"]]
    if prev is not None:
        change = classify_change(prev, v)
        if v["move"] not in _MOVES_FOR_CHANGE[change]:
            res.warn("move", "move %r doesn't match what changed; relabelled %r" % (v["move"], change))
            v["move"] = change
        if prev["vote"] != v["vote"] and tgt == "none":
            res.warn("target_seat", "changed decision without citing who moved them (marked unforced)")
            v["unforced"] = True
    return v, res


def validate_dossier(raw, cfg):
    res = Result()
    d = check(load_schema("dossier"), raw, "", res, cfg)
    if isinstance(d, dict):
        ids = [e.get("id") for e in d.get("evidence", [])]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            res.err("evidence", "duplicate ids %s" % dupes)
    return d, res


def validate_brief(raw, cfg):
    res = Result()
    b = check(load_schema("brief"), raw, "", res, cfg)
    if isinstance(b, dict):
        ids = [f.get("id") for f in b.get("facts", [])]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            res.err("facts", "duplicate ids %s" % dupes)
    return b, res


def redact(obj, denylist):
    """Replace denylisted names/catchphrases in every string. Returns (obj, hits)."""
    if not denylist:
        return obj, []
    pattern = re.compile(r"(?<![\w])(" + "|".join(re.escape(x) for x in sorted(denylist, key=len, reverse=True)) + r")(?![\w])", re.I)
    hits = []

    def walk(o):
        if isinstance(o, str):
            found = pattern.findall(o)
            if found:
                hits.extend(found)
                return pattern.sub("[redacted]", o)
            return o
        if isinstance(o, list):
            return [walk(x) for x in o]
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        return o

    return walk(obj), hits
