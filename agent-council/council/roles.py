"""The council roster: display names (as Managed Agents reports them) mapped to stable role keys."""
from __future__ import annotations

import re

COORDINATOR = "scrum_master"

# Order matters: it is the seating order in the office and in the UI legend.
ROLES: dict[str, dict[str, str]] = {
    "scrum_master": {"name": "Scrum Master", "emoji": "🧭", "file": "agents/scrum-master.md"},
    "product_leader": {"name": "Product Leader", "emoji": "🚀", "file": "agents/product-leader.md"},
    "strategist": {"name": "Strategist", "emoji": "💡", "file": "agents/strategist.md"},
    "researcher": {"name": "Researcher", "emoji": "🔎", "file": "agents/researcher.md"},
    "critic": {"name": "Critic", "emoji": "🛡️", "file": "agents/critic.md"},
    "operator": {"name": "Operator", "emoji": "⚙️", "file": "agents/operator.md"},
    "tech_advisor": {"name": "Tech Advisor", "emoji": "🛠️", "file": "agents/tech-advisor.md"},
}

_BY_NAME = {v["name"].lower(): k for k, v in ROLES.items()}
ADVISOR_THREAD_NAME = "anthropic.advisor"


def role_key(agent_name: str | None) -> str:
    """Map an agent name from the event stream to a role key.

    Roster agents map to their fixed key; anything else (a guest expert the Scrum Master
    defined itself) becomes ``guest:<slug>``.
    """
    if not agent_name:
        return COORDINATOR
    key = _BY_NAME.get(agent_name.strip().lower())
    if key:
        return key
    slug = re.sub(r"[^a-z0-9]+", "-", agent_name.strip().lower()).strip("-") or "guest"
    return f"guest:{slug}"


def display_name(key: str) -> str:
    if key in ROLES:
        return ROLES[key]["name"]
    if key.startswith("guest:"):
        return key.split(":", 1)[1].replace("-", " ").title()
    return key


def names_to_keys(names: list[str] | None) -> list[str]:
    return [role_key(n) for n in (names or []) if isinstance(n, str)]
