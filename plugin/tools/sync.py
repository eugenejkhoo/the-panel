#!/usr/bin/env python3
"""Copy shared/member-contract.md into every council member's agent file.

Each member (every agents/*.md with BEGIN/END COUNCIL CONTRACT markers) gets the identical house
rules, so the rules live in one place but every subagent sees them in its own system prompt.

    python3 tools/sync.py          # rewrite agents in place
    python3 tools/sync.py --check  # exit 1 if any agent is out of date
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEGIN, END = "<!-- BEGIN COUNCIL CONTRACT -->", "<!-- END COUNCIL CONTRACT -->"
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)


def render(agent_text, contract):
    body = "%s\n<!-- Generated from shared/member-contract.md by tools/sync.py. Do not edit here. -->\n\n%s\n%s" % (
        BEGIN, contract.strip(), END)
    return BLOCK.sub(lambda _: body, agent_text)


def main(argv):
    check = "--check" in argv
    contract = (ROOT / "shared" / "member-contract.md").read_text(encoding="utf-8")
    stale = []
    for path in sorted((ROOT / "agents").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if BEGIN not in text:
            continue
        new = render(text, contract)
        if new != text:
            stale.append(path.name)
            if not check:
                path.write_text(new, encoding="utf-8")
    if check and stale:
        print("out of sync: %s (run python3 tools/sync.py)" % ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
