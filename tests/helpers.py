import copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

FIXTURES = ROOT / "tests" / "fixtures" / "sample"
SEATS = ["visionary", "operator", "technologist", "hawk", "moonshot", "dealmaker", "insider"]
DIMS = ["problem", "market", "product", "business_model", "gtm", "moat", "feasibility", "timing"]

from the_panel.config import load_config  # noqa: E402


def cfg():
    # Never pick up a developer's personal override in tests.
    return load_config(override_path=Path(os.devnull + ".none"))


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


def verdict(seat="hawk", vote="OUT", amount=0, post=0, scores=None, evidence=None, instrument=None, then=0):
    scores = scores or [5] * 8
    evidence = evidence or [[] for _ in DIMS]
    return {
        "seat": seat, "vote": vote, "amount_usd": amount, "post_money_usd": post,
        "instrument": instrument or ("equity" if vote == "IN" else "none"),
        "terms": [], "headline": "h", "for": ["f"], "against": ["a"], "deal_breakers": [],
        "key_question": "q", "line": "l",
        "rubric": {d: {"score": s, "evidence": list(e)} for d, s, e in zip(DIMS, scores, evidence)},
        "prove_it": {"category": "demand", "experiment": "x", "metric": "m", "pass_threshold": "p",
                     "within_days": 14, "then_amount_usd": then},
    }


def clone(x):
    return copy.deepcopy(x)
