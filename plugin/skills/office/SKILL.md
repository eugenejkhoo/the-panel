---
name: office
description: "Replay an earlier Agent Council run in the animated office: lists the council's runs and builds or publishes the office page for one of them. Use when the user asks to see, replay or share a council run. Argument: a run name (default: the latest run)."
allowed-tools: Read Artifact Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/agent-council" *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/agent-council *)
---

# Replay a council run in the office

The user's request: $ARGUMENTS

Every engine command starts with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/agent-council"`. Type it exactly like that, quotes included.

1. Run `runs`. It prints the council's `home` and its `runs`, newest first, each with `name`, `topic`, `done` and `has_dossier`. If there are none, say that `/agent-council:council <topic>` starts one, and stop.
2. Pick the run: the one the user named (by name or topic words), otherwise the newest. If the user asked which runs exist, list them (name, topic, finished or not) and stop.
3. Run `office '<run name>'`. It prints `index`, `artifact`, `root`, `files`, `title` and `artifact_url`.
4. Show it:
   - **If an Artifact tool is available:** publish with `file_path` = `artifact`, `root` = `root`, `files` = the `files` map exactly as printed, and `title` = `title`. On a first publish, also pass `icon: "office"` and a one-sentence `description`. If `artifact_url` is set and you can update that page, pass it as `url` to keep the same link. Then run `office '<run name>' --remember-url '<the page URL>'` and give the user the link.
   - **Otherwise:** give the user the `index` path. It opens straight from disk in any browser, with no server and no internet.
5. Add one line: the office replays the meeting at adjustable speed. Avatars walk to the table for standups and votes and to their desks to work; the side panel holds the whole conversation and the files.
