#!/usr/bin/env python3
"""Create the starter files in the team-playbook memory store (safe to run again)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from council.config import ConfigError, load_ids  # noqa: E402

SEED = {
    "/process-lessons.md": "# Process lessons\n\nLessons the council has learned about working well together.\n"
                           "The Scrum Master merges new lessons here after every retrospective.\n\n"
                           "## Whole team\n- (none yet)\n\n## Scrum Master\n\n## Product Leader\n\n## Strategist\n\n"
                           "## Researcher\n\n## Critic\n\n## Operator\n\n## Tech Advisor\n",
    "/stakeholder-preferences.md": "# Stakeholder preferences\n\nWhat the human stakeholder has told the team about "
                                   "their goals, constraints, risk appetite and taste.\n\n- (none yet)\n",
    "/topics/README.md": "# Past topics\n\nOne short file per topic: the decision, the plan in brief, what to revisit.\n",
}


def main() -> int:
    try:
        ids = load_ids()
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 2
    if not ids.memory_store_id:
        print("No memory store ID found – run `ant apply memory_stores/team-playbook.yaml` first.", file=sys.stderr)
        return 2
    client = anthropic.Anthropic()
    for path, content in SEED.items():
        try:
            client.beta.memory_stores.memories.create(ids.memory_store_id, path=path, content=content)
            print(f"created {path}")
        except anthropic.ConflictError:
            print(f"kept    {path} (already exists)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
