---
name: playbook
description: "Show what the Agent Council has learned so far: its playbook of process lessons, stakeholder preferences and past topics. Use when the user asks what the council has learned or remembers."
allowed-tools: Read Glob Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/agent-council" *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/agent-council *)
---

# The council's playbook

The user's request: $ARGUMENTS

1. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/agent-council" playbook`. It prints the playbook folder (`dir`), its `files`, and the start of `process-lessons.md`.
2. Read `stakeholder-preferences.md` and, if the user asked about a past topic, the matching file under `topics/`.
3. Summarise in a few bullets: the lessons the team applies (whole team, then by role), what it knows about the stakeholder's preferences, and the past topics. Give the folder path so the user can edit or delete anything. The playbook never holds secrets; if you spot something sensitive, point it out.
4. If the playbook is still empty, say the team writes it at the end of each `/agent-council:council` run.
