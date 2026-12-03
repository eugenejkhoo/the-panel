---
name: leaderboard
description: Show the ranked leaderboard of ideas pitched to The Panel (Panel Score, tier, panelists IN, capital raised, retries) and how often each panelist says IN. Use when the user asks how their pitched ideas compare or rank.
argument-hint: "[--scope all|project|global] [--top N] [--rescore]"
allowed-tools: Bash(the-panel *)
---

# The Panel leaderboard

Run:

```
the-panel leaderboard --project "${CLAUDE_PROJECT_DIR}" $ARGUMENTS
```

If `the-panel` isn't found, run `python3 "${CLAUDE_PLUGIN_ROOT}/bin/the-panel"` with the same arguments instead.

Show the output exactly, in a code block. Then add 2–3 sentences:
- Which idea leads and why, using only the tiers and numbers shown.
- If any panelist's actual IN rate is more than 15 points away from its target after at least 5 pitches, point out that the panel may be running soft or hard on these ideas.

How the leaderboard works:
- Ideas are grouped by `idea_id`, and the latest pitch of each idea is ranked. "Tries" counts pitches and rebuttals of that idea.
- `--scope project` shows only this project's pitches, `--scope global` only the global ledger, and the default `all` merges both.
- `--rescore` recomputes every score with the current scoring config, which is useful after editing `~/.claude/the-panel/scoring.json`.

If there are no pitches yet, suggest `/the-panel:pitch`. To reprint one pitch's scoreboard, run `the-panel show <pitch id> --project "${CLAUDE_PROJECT_DIR}"`.
