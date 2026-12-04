"""The council: role keys (as the office knows them), display names and plugin agent names."""
from __future__ import annotations

import re

SM = "scrum_master"

# Order matters: it is the seating order in the office.
MEMBERS = {
    "product_leader": {"name": "Product Leader", "slug": "product-leader", "emoji": "🚀"},
    "strategist": {"name": "Strategist", "slug": "strategist", "emoji": "💡"},
    "researcher": {"name": "Researcher", "slug": "researcher", "emoji": "🔎"},
    "critic": {"name": "Critic", "slug": "critic", "emoji": "🛡️"},
    "operator": {"name": "Operator", "slug": "operator", "emoji": "⚙️"},
    "tech_advisor": {"name": "Tech Advisor", "slug": "tech-advisor", "emoji": "🛠️"},
}
PLUGIN = "agent-council"

PHASES = ["review", "frame", "research", "strategy", "build_out", "retro", "wrap_up"]
PHASE_TITLES = {"review": "Review", "frame": "Frame", "research": "Research", "strategy": "Strategy",
                "build_out": "Build-out", "retro": "Retrospective", "wrap_up": "Wrap-up"}
MODES = ["standup", "heads_down", "huddle", "vote", "retro", "wrap_up"]
MODE_TITLES = {"standup": "standup", "heads_down": "heads-down", "huddle": "huddle", "vote": "vote",
               "retro": "retro", "wrap_up": "wrap-up"}


def member_key(value: str) -> str:
    """Accept a role key, slug, display name or plugin agent name; return the role key."""
    v = value.strip().lower()
    if v.startswith(PLUGIN + ":"):
        v = v.split(":", 1)[1]
    v = re.sub(r"[\s-]+", "_", v)
    if v in MEMBERS:
        return v
    raise ValueError("unknown member %r (use one of: %s)" % (value, ", ".join(m["slug"] for m in MEMBERS.values())))


def member_keys(csv: str | None) -> list[str]:
    if not csv:
        return []
    keys = []
    for part in csv.split(","):
        if part.strip():
            k = member_key(part)
            if k not in keys:
                keys.append(k)
    return keys


def roster() -> list[dict]:
    return [{"key": k, "name": m["name"], "agent": "%s:%s" % (PLUGIN, m["slug"]), "slug": m["slug"]}
            for k, m in MEMBERS.items()]
