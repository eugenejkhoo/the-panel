#!/usr/bin/env python3
"""Copy shared/panel-contract.md into every panelist agent file.

Each panelist (every agents/*.md with BEGIN/END PANEL CONTRACT markers) gets
the identical house rules, so the rules live in one place but every subagent
sees them in its own system prompt.

    python3 tools/sync.py          # rewrite agents in place
    python3 tools/sync.py --check  # exit 1 if any agent is out of date
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEGIN, END = "<!-- BEGIN PANEL CONTRACT -->", "<!-- END PANEL CONTRACT -->"
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)


def render(agent_text, contract):
    body = "%s\n<!-- Generated from shared/panel-contract.md by tools/sync.py. Do not edit here. -->\n\n%s\n%s" % (
        BEGIN, contract.strip(), END)
    return BLOCK.sub(lambda _: body, agent_text)


def main(argv):
    check = "--check" in argv
    contract = (ROOT / "shared" / "panel-contract.md").read_text()
    stale = []
    for path in sorted((ROOT / "agents").glob("*.md")):
        text = path.read_text()
        if BEGIN not in text:
            continue
        new = render(text, contract)
        if new != text:
            stale.append(path.name)
            if not check:
                path.write_text(new)
    if check and stale:
        print("out of sync: %s (run python3 tools/sync.py)" % ", ".join(stale))
        return 1
    print("%s: %s" % ("stale" if check else "synced", ", ".join(stale) or "nothing to do"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
