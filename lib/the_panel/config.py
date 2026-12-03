"""Scoring config (plugin default merged with the user's override) and schemas."""

import copy
import hashlib
import json

from .paths import CONFIG_DIR, panel_home


def deep_merge(base, override):
    """Dicts merge recursively; any other value (lists included) replaces."""
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(override_path=None):
    cfg = json.loads((CONFIG_DIR / "scoring.json").read_text())
    path = override_path if override_path is not None else panel_home() / "scoring.json"
    if path and path.exists():
        cfg = deep_merge(cfg, json.loads(path.read_text()))
    return cfg


def config_hash(cfg):
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:10]


def load_schema(name):
    return json.loads((CONFIG_DIR / ("%s.schema.json" % name)).read_text())


def dim_ids(cfg):
    return [d["id"] for d in cfg["dimensions"]]


def seat_ids(cfg):
    return list(cfg["seats"].keys())


def seat_label(cfg, seat, brief=None):
    """(name, title) for display. The insider's name comes from the brief."""
    info = cfg["seats"].get(seat, {})
    name, title = info.get("name", seat), info.get("title", seat.title())
    if seat == "insider" and brief and brief.get("insider_spec"):
        spec = brief["insider_spec"]
        name = spec.get("display_name") or name
        title = "Guest: %s" % (spec.get("title") or spec.get("industry") or "Industry Insider")
    return name, title
