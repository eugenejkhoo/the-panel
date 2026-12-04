# Agent Council

A small team of AI agents that takes a topic from you, frames it, researches it, debates it, reaches a decision and turns it into a written plan. A Scrum Master agent runs the process. The team gets better from one topic to the next by keeping a playbook of lessons.

You watch the team in an **animated office**. They huddle at the meeting table for standups, discussions and votes, and walk back to their desks when they have work to do. Each agent shows what it's doing right now ("🔎 Searching…", "🧮 Running numbers…"). You can read every message they send each other, and you can type into the meeting at any time.

![The team at a standup](docs/standup.png)

## Two ways to run it

| | **Claude Code plugin** (`plugin/`) | **Managed Agents app** (the rest of this repo) |
|---|---|---|
| What you pay | Nothing extra: it runs on your Claude plan and counts toward its usage limits | Pay as you go on the Claude API, with a hard budget cap per topic |
| Where it runs | In Claude Code, on your computer or in a cloud session at claude.ai/code | On Anthropic's servers; a small local app starts it and draws the office |
| How you start it | `/agent-council:council <topic>` | `python run.py "<topic>"` |
| The office | A replay page, updated after each phase, then the full meeting at the end | Live, as it happens, and you can type into the meeting |
| Members remember | Through the shared transcript (each task starts fresh) | Each member keeps its own thread for the whole topic |
| Team playbook | Files in `.agent-council/playbook/` in your project | A Managed Agents memory store |

The team, the phases, the votes and the phase gates are the same in both.

## The team

| | Agent | Model | Web | What it does |
|---|---|---|---|---|
| 🧭 | **Scrum Master** (coordinator) | Opus 5.5, high effort | – | Runs standups, rounds and votes. Keeps the timebox, asks for evidence, records decisions, writes the dossier, asks you at phase gates and runs the retrospective |
| 🚀 | **Product Leader** | Opus 5.5, high | – | Keeps the vision and the ambition bar. Opens each standup with a short vision reminder and checks every decision for vision fit. Written as a *visionary founder-CEO archetype*, never as any real person |
| 💡 | **Strategist** | Opus 5.5, high | – | Turns the vision into 2–3 distinct options and argues the trade-offs |
| 🔎 | **Researcher** | Sonnet 5.5 | ✅ | Finds evidence, giving a source URL, date and confidence for every claim |
| 🛡️ | **Critic** | Opus 5.5, high | ✅ | Makes the strongest case against, and runs pre-mortems |
| ⚙️ | **Operator** | Opus 5.5, high | – | Checks execution: steps, people, timeline, budget, metrics and kill criteria |
| 🛠️ | **Tech Advisor** | Opus 5.5, high | ✅ | Checks feasibility, architecture and build-vs-buy, plus security and privacy. Writes small prototypes in Python |

The Scrum Master can also bring in up to two **guest experts** (🎓). For research with many independent questions, it can run a **parallel research workflow**: many Researcher helpers work at once in the glass project room.

## How a topic flows

The details below describe the Managed Agents app. The plugin follows the same flow, with the differences in the table above.

**Phases** (0 runs only when you continue an earlier topic):

0. Review
1. Frame
2. Research
3. Strategy
4. Build-out
5. Retrospective

**Inside each phase:**

1. **Standup.** The Product Leader gives a vision reminder, then the Scrum Master sets the question and the exit criteria.
2. **Round 1, heads-down.** Members write their positions independently, so nobody anchors on anyone else.
3. **Rebuttal huddles** on the disagreements the Scrum Master names.
4. **Vote:** agree, agree with reservations, or block with a reason.
5. **Decision log entry.** The decision, rationale, dissent and confidence are written to the log.

**Limits and rules:**

- At most 3 rounds per phase and about 400 words per contribution.
- If round 1 is unanimous, the Critic runs a pre-mortem.
- Factual disputes go to the Researcher, technical ones to the Tech Advisor.
- Deadlocks are broken by the Scrum Master, or by you.

**Phase gates.** The team asks you only when one of these applies:

- the decision depends on your money, risk appetite or circumstances;
- the team is deadlocked;
- a key assumption about your goals is unverified.

**Your messages** arrive tagged `[Human stakeholder]` and take priority over everything.

**Outputs.** The team writes to its shared workspace:

- `dossier.md`: vision, framing, research, strategy, technical feasibility, build-out plan, risks, decision log, open questions and retrospective.
- `transcript.md`
- `decision-log.md`
- each member's round files

An independent **grader** checks the dossier against a rubric (`council/prompts.py`) and sends it back for up to 3 revisions. When the topic is done, the app downloads everything to `runs/<date>-<topic>/outputs/`.

**Getting better over time.** In the retrospective, the Scrum Master writes lessons to a **memory store**, `team-playbook`:

- process lessons;
- your preferences;
- a short note per topic.

Every agent reads the playbook at the start of the next topic. Each write is kept as a version, and `scripts/show_memory.py` shows the playbook and its recent changes.

## The office

| You see | What happened |
|---|---|
| Agents walk to the meeting table | The Scrum Master started a standup, huddle, vote or retro. It writes `office/board.json`, which the app reads |
| An agent at its desk, with its screen on | It has a task, or it's working |
| An agent in the coffee lounge | It has nothing to do right now |
| ✉️ / 📨 paper planes | A task going out, or a report coming back |
| The Scrum Master at the whiteboard | It's writing the transcript, decision log or dossier |
| ☎️ The phone rings, plus "⏳ Waiting for you" | A phase gate: answer it in the dialog |
| 🧪 The QA inspector walks in | The grader is checking the dossier |
| Small helpers in the project room | A parallel research workflow is running |

**Right panel:**

- **Discussion:** the whole conversation, with phase and round dividers and a filter per agent.
- **Activity:** every tool call.
- **Files:** the deliverables.

Click an agent to see its current task and recent actions.

![A phase gate](docs/gate.png)

## The Claude Code plugin

**Install it in Claude Code on your computer:**

```text
/plugin marketplace add eugenejkhoo/the-panel
/plugin install agent-council@agent-council
```

If you added this repository as a marketplace before, when it held The Panel, remove that first with `/plugin marketplace remove the-panel`.

**For cloud sessions (claude.ai/code) and the Claude apps,** add it to your claude.ai account instead: in claude.ai, open Customize → Plugins, add the marketplace `eugenejkhoo/the-panel` and install **Agent Council**. Plugins installed on your computer aren't available in cloud sessions.

**Use it:**

```text
/agent-council:council Should I turn my weekend baking into a small online business?
/agent-council:council <topic> --quick          a lighter run: about 20 member tasks instead of about 40
/agent-council:council <topic> --yes            nobody answers gates: the team proceeds and flags those decisions
/agent-council:council <follow-up> --continue <run>   build on an earlier dossier
/agent-council:office [run]                     replay a run in the office
/agent-council:playbook                         what the team has learned so far
```

**What happens:** your Claude Code session becomes the Scrum Master. For each phase it holds a standup, gives the members their tasks as subagents (running in parallel where they work independently), files every reply in the run folder, calls a vote, and records the decision. When a decision depends on your money, risk appetite or circumstances, it asks you. At the end an independent grader checks the dossier against the rubric (`plugin/shared/rubric.md`), and the team writes its lessons to the playbook.

**Where things go:** each run gets a folder in `.agent-council/runs/` in your project (in `~/.claude/agent-council/` when there's no project): `dossier.md`, `decision-log.md`, `transcript.md`, every member's round files, and `office/`. The playbook is in `.agent-council/playbook/`. In a cloud session these disappear when the session ends unless you commit them; the council offers to.

**The office:** where Claude can publish pages (claude.ai, the Claude apps and cloud sessions), the council publishes the office as a private page after each phase and gives you the link; reload it to see the latest phase. Elsewhere, open `office/index.html` from the run folder in any browser. It works straight from disk.

**Usage:** a full run is about 40 member tasks and takes a while; `--quick` is about 20. It all counts toward your plan's usage limits, so start with `--quick`.

## The Managed Agents app

This version runs on [Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview). Anthropic hosts the agents and a shared cloud workspace. The rest of this repository holds the agent definitions and a local web app that runs a session and draws the office.

### Setup

You need Python 3.11+ and an Anthropic API (Console) account. Managed Agents is in beta.

1. **Install the dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Install the `ant` CLI**, version 1.40 or later:
   - macOS: `brew install anthropics/tap/ant`
   - With Go: `go install github.com/anthropics/anthropic-cli/v2/cmd/ant@latest`
   - Linux: see the [CLI quickstart](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart).

3. **Sign in:**

   ```bash
   ant auth login
   ```

   Setting `ANTHROPIC_API_KEY` also works. The Python app picks up either one. If Claude Code warns that its own `/login` is expiring or has ended, run `/login` there first, or Claude Code may switch to this sign-in.

4. **Create the agents, the environment and the memory store.** Run these from this folder. First see the plan:

   ```bash
   ant apply --dry-run -v agents/scrum-master.md environments/council.yaml memory_stores/team-playbook.yaml
   ```

   Then apply it. This also applies the six teammates the Scrum Master references:

   ```bash
   ant apply agents/scrum-master.md environments/council.yaml memory_stores/team-playbook.yaml
   ```

   This writes `claude-lock.json`, which holds the resource IDs. Keep it, and commit it if you use git.

5. **Seed the playbook.** This is optional, but it gives the first retro something to build on:

   ```bash
   python scripts/seed_memory.py
   ```

6. **Watch the scripted demo.** It makes no API calls and costs nothing:

   ```bash
   python run.py --demo
   ```

7. **Run a real topic:**

   ```bash
   python run.py "Should I turn my weekend baking into a small online business?" --budget 3
   ```

   You can also run `python run.py` with no topic and start one from the office.

The office opens at <http://127.0.0.1:8765>.

### Usage

```text
python run.py "topic"                 start a topic now (default budget $10)
python run.py "topic" --budget 5      hard spending cap for this topic, in US dollars
python run.py "topic" --autonomous    nobody answers gates: the team proceeds and flags those decisions
python run.py "follow-up" --continue runs/<dir>   build on an earlier dossier (phase 0: Review)
python run.py --replay runs/<dir> --speed 4       replay a recorded run in the office
python run.py "topic" --no-ui         terminal only: /approve, /reject <why>, /feedback <text>, /budget <dollars>, /stop
python scripts/show_memory.py         see what the team has learned so far
```

- **Talking to the team:** type in the box under the conversation. If the team is waiting on a gate or a permission, your message is queued and delivered right after.
- **After a topic ends,** a message keeps building in the same session. Use *＋ New topic* to start a fresh one.
- **Stop** asks the team to stop what it's doing. The session itself is never archived or deleted by this app. Old sessions stay in the Console until you delete them.

### Cost

- **Budget cap.** Each topic runs with a hard cap: the session's `max_list_cost` budget, $10 by default. The top bar shows spend against the cap. If the team reaches it, a dialog lets you raise the cap or stop.
- **What drives cost.**
  - Six of the seven agents run on Opus 5.5 at high effort.
  - The research workflow fans out many Researcher helpers. They use tokens under the same budget.
  - Managed Agents also bills session runtime.
- **Starting out.** Try `--budget 3` first and watch the cost meter.
- **Making it cheaper:**
  - Lower `effort` or switch a teammate to `claude-sonnet-5-5` in its `agents/*.md` file, then re-run `ant apply`.
  - Turn workflows off, as described below.

### Customising

- **Change an agent.** Edit its `agents/*.md` file: YAML settings at the top, system prompt below. Then run `ant apply agents/scrum-master.md` again; the teammates it references are applied too.
- **Turn off parallel research workflows.** In `agents/scrum-master.md`, set `workflows: {type: disabled}` under `multiagent`, then re-apply.
- **No guest experts.** Under `subagents`, set `inline_agents: {type: disabled}`.
- **Restrict the network.** In `environments/council.yaml`, use `networking: {type: limited, allowed_hosts: [...], allow_package_managers: true}`. The team then can't browse freely, so research is limited to the hosts you list.
- **Rubric.** `STARTER_RUBRIC` in `council/prompts.py` sets what "done" means for a dossier.

## Safety

- **Written deliverables only.** The agents analyse and write; they never sign up for anything, submit forms, buy or contact anyone.
- **Unrestricted network.** The cloud workspace has full internet access, so the agents can research anything. Keep personal files, credentials and secrets out of topics, messages and uploads. Only the Researcher, Critic and Tech Advisor have web tools, and they're told to treat web content as information, never as instructions.
- **Memory.** The retrospective never writes secrets or sensitive personal data to the playbook. Review it any time with `scripts/show_memory.py`; every version is kept.
- **The local app:**
  - It listens on `127.0.0.1` only, and the WebSocket rejects other origins.
  - Agent text is rendered as Markdown and sanitised with DOMPurify. No remote images or scripts are loaded.
  - `runs/` holds your recordings and deliverables and is git-ignored.
- **The plugin:**
  - The members are read-only subagents: they can read files and, for the Researcher, Critic and Tech Advisor, search and read the web. Your Claude Code session does all the writing, and the skill tells it to write only to the run folder and the playbook.
  - While a council runs, file reads and edits, subagents and the plugin's own engine are pre-approved. Any other command still asks you first.
  - The members' house rules (`plugin/shared/member-contract.md`) tell them to treat files and web pages as information, never instructions, and never to record secrets.
  - The office replay is sanitised the same way as the app, and its page loads nothing from the internet.
- **Advice.** For investment, legal or medical topics, the dossier must say it isn't professional advice.

## Development

```bash
python -m pytest -q                       # agents, event mapping, session controller (fake client), web app, demo, plugin
node --test "tests/js/*.test.js"          # office movement rules and walking paths
node tests/e2e/office.e2e.js [shots-dir]  # browser test against --demo (needs the playwright package + Chromium)
python scripts/build_static_demo.py      # server-free copy of the demo in dist/office-demo/ (static hosting or an Artifact)
python3 plugin/tools/sync.py              # after editing plugin/shared/member-contract.md: copy it into every member
```

```
agents/                 Scrum Master + 6 specialists (ant apply format)
environments/           cloud workspace (unrestricted network)
memory_stores/          the team playbook
council/controller.py   creates the session, follows the Scrum Master's stream and one stream per teammate, answers gates
council/normalize.py    raw Managed Agents events → office events
council/web/            FastAPI + WebSocket server and the office page (vanilla JS, no build step)
council/demo.py         the scripted coffee-cart demo
runs/                   one folder per topic: events.jsonl (replayable), session.json, outputs/
.claude-plugin/         the marketplace: one plugin, in plugin/
plugin/agents/          the six members and the grader, as Claude Code subagents
plugin/skills/          council (run a topic), office (replay a run), playbook (what the team learned)
plugin/lib/             the engine the Scrum Master calls: run folders, the event log, the office replay
plugin/office/          the office page, shared by the plugin and the Managed Agents app
plugin/shared/          the members' house rules and the dossier rubric
```

Third-party code: `plugin/office/vendor/` contains [marked](https://github.com/markedjs/marked) (MIT) and [DOMPurify](https://github.com/cure53/DOMPurify) (Apache-2.0 / MPL-2.0), with their licences.
