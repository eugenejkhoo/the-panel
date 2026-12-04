#!/usr/bin/env python3
"""Print the team playbook and its recent change history (who wrote what, when)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anthropic  # noqa: E402

from council.config import ConfigError, load_ids  # noqa: E402


def main() -> int:
    try:
        ids = load_ids()
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 2
    client = anthropic.Anthropic()
    store = ids.memory_store_id
    for m in client.beta.memory_stores.memories.list(store, path_prefix="/", view="full"):
        if getattr(m, "type", "") != "memory":
            continue
        print(f"\n===== {m.path} =====\n{m.content}")
    print("\n===== recent changes =====")
    for i, v in enumerate(client.beta.memory_stores.memory_versions.list(store)):
        if i >= 20:
            break
        print(f"{getattr(v, 'created_at', '')}  {v.operation:<9} {getattr(v, 'path', '') or ''}  ({v.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
