# The Panel

Pitch your ideas and prototypes to a panel of seven AI investor personas, right inside Claude Code.

Each panelist judges your pitch through their own lens. They vote **IN** or **OUT**, and anyone who's IN bids real (pretend) money from a fresh **$1,000,000** budget. Then they argue about it across the table. A deterministic scoring engine turns the votes, bids and rubric scores into a **Panel Score from 0 to 100**, so you can rank your ideas against each other. You also get a **prove-it roadmap**: cheap, concrete experiments that would change the panel's mind.

It's an experiment and a learning tool, not financial advice. It is built to be honest rather than nice.

## Install

**Claude desktop app or claude.ai:** open plugin settings, choose **Add marketplace**, enter `eugenejkhoo/the-panel`, then install **the-panel**.

**Claude Code CLI:**

```
/plugin marketplace add eugenejkhoo/the-panel
/plugin install the-panel@the-panel
```

**Requirement:** `python3` (3.8 or newer, standard library only), which runs the scoring engine.

## Use

From any project:

| Command | What it does |
|---|---|
| `/the-panel:pitch` | Pitch the prototype in the current project. |
| `/the-panel:pitch A subscription box for houseplants` | Pitch an idea from text. |
| `/the-panel:rebut` | Answer the panel's objections to your last pitch. The panel re-votes. |
| `/the-panel:leaderboard` | Rank every idea you've pitched. |
| `/the-panel:dashboard` | Open your leaderboard dashboard on claude.ai, creating it the first time. |

Flags for `/the-panel:pitch`:

| Flag | Effect |
|---|---|
| `--no-research` | Skip the analyst's web research. Faster, but market claims count as unverified. |
| `--sealed` | Skip round 2 (The Floor), so the panel only bids blind. |
| `--seats visionary,hawk,dealmaker` | Convene only some panelists. |
| `--yes` | Don't ask me anything. Gaps are recorded as assumptions. |
| `--demo` | Run the prototype (with your OK) before the panel sits. |
| `--id my-pitch` | Name the pitch folder. |

## The panel

The panelists are original characters. Each one draws on the public philosophy of a well-known business figure, but none of them impersonates a real person.

| Panelist | Seat | Lens | Their question |
|---|---|---|---|
| **Theo Marlowe** | The Visionary | Product, taste, focus | "Show me the moment someone falls in love with this." |
| **Diane Kessler** | The Operator | Customer obsession, unit economics, flywheels | "What does one unit of this make or lose?" |
| **Marcus Vance** | The Technologist | Technical moat, platforms, why now | "What's the hard part, and is it hard for everyone?" |
| **Harlan Graves** | The Hawk | Risk, moats, valuation discipline | "When, and how, does my money come home?" |
| **Nova Reyes** | The Moonshot | First principles, 10x, speed | "What would this look like a hundred times bigger?" |
| **Dee Castellano** | The Dealmaker | Sales, distribution, first customers | "Who are your first hundred paying customers?" |
| **The Guest Chair** | The Industry Insider | A veteran of *your* industry, written fresh for every pitch | "Here's how this industry actually buys." |

Behind them, an **analyst** researches the market on the web: competitors, market size, pricing, recent funding. It records sourced facts that the panelists must cite.

## The leaderboard dashboard

On claude.ai and in the Claude apps, every pitch can also land on one private dashboard page, from any project or session. It shows:
- your ideas ranked by their latest Panel Score, with each one's swing band;
- every pitch's score over time, with rebuttals joined to the pitch they answer;
- how often each panelist actually says IN, against the rate it's built for;
- a pitch room for any past pitch: every panelist's vote, bid and closing line, the prove-it milestones and the biggest objections.

Run `/the-panel:dashboard` once. It creates the dashboard from the Dashboard artifact type, loads the page this plugin ships in `dashboard/`, and posts the pitches you've already made. After that, `/the-panel:pitch` and `/the-panel:rebut` post each result when they finish. Because the history lives on claude.ai, it survives cloud sessions that lose their files.

| Command | What it does |
|---|---|
| `/the-panel:dashboard` | Open the dashboard, or create it if you don't have one. |
| `/the-panel:dashboard sync` | Post pitches from this project's and the global ledgers. Pitches whose folders aren't on this machine come over as scores only. |
| `/the-panel:dashboard setup` | Reload the page after a plugin update. |
| `/the-panel:dashboard <link>` | Remember which dashboard to post to. |

Claude finds the dashboard by its title, `The Panel Leaderboard`, so there's nothing to configure. To pin a specific one, pass its link as above or set `THE_PANEL_DASHBOARD`. Each pitch is one document, keyed by pitch id, in the dashboard's store at `data/panel/pitches`. It holds the scores, votes, bids and the panel's lines, plus the project's folder name but never its path. The dashboard is private unless you share it from its Share menu.

The Claude Code CLI has no artifact tools, so there the dashboard step is skipped. Run `/the-panel:dashboard sync` later from a claude.ai session that has the same project.

## How a pitch runs

1. **Dossier.** Claude surveys your project, asks up to four questions about the gaps (customer, revenue model, traction, your ask), and grades every claim for evidence:
   - 0: founder claim
   - 1: anecdote or prototype
   - 2: first-party data
   - 3: third-party verified
2. **Research.** The analyst writes the market brief and casts the guest insider.
3. **Round 1, sealed bids.** All seven panelists decide in parallel and independently, so nobody anchors on anyone else. Each one scores eight dimensions, votes, and names a bid and a valuation.
4. **Round 2, The Floor.** Everyone sees the sealed bids and makes one move: hold, raise, lower, match, team up, back out, come in, or call someone out. If a panelist changes their vote, they have to say who changed their mind.
5. **Scoring.** The scoring engine (`scripts/the-panel`) validates everything, applies the evidence rules, scores the pitch, writes the report and updates the leaderboard.

A full pitch is about 15 subagent runs. `--sealed`, `--no-research` and `--seats` make it cheaper.

## How the score works

```
Panel Score = 100 × (0.40·C + 0.30·V + 0.30·M)
```

| Component | Meaning | How it's computed |
|---|---|---|
| **C** | Capital | Money committed ÷ half the panel's total budget, capped at 1. Offers asking for more than 40% equity count at half value: vulture deals aren't conviction. |
| **V** | Votes | Share of panelists IN, after The Floor. |
| **M** | Merit | Average of each panelist's rubric score, weighted by their own lens, rescaled to 0–1. Taken from the sealed round, so arguing on The Floor moves the money but not the judgement. |

The eight rubric dimensions are:
- Problem & Demand
- Customer & Market
- Product & Experience
- Business Model & Unit Economics
- Go-to-Market & Distribution
- Moat & Defensibility
- Feasibility & Execution
- Timing & Scale

**Evidence rule:** a dimension can only score 7 if it cites grade-1 evidence or better, and 8 or more only with grade-2 evidence or better. Higher scores without that backing are cut automatically. Enthusiasm doesn't count as evidence.

| Score | Tier |
|---|---|
| 80+ | Bidding War |
| 65–79 | Term Sheet |
| 50–64 | Fundable with Conditions |
| 35–49 | Come Back with Proof |
| < 35 | Long Shot |
| nobody IN | Everyone's Out |

Every report also shows a **swing band**: the score you'd get if any single panelist had voted the other way. LLM panels vary from run to run, so treat score differences smaller than the swing band as noise.

## Where things are saved

```
<your project>/.panel/pitches/<pitch-id>/
  dossier.md, brief.md, insider.md   what the panel read
  dashboard-doc.json                 what gets posted to the dashboard
  r1/<seat>.json, floor/<seat>.json  each panelist's raw verdict
  report.md                          the full write-up
  score.json, session.json           machine-readable results
<your project>/.panel/ledger.jsonl   this project's pitch history
~/.claude/the-panel/ledger.jsonl     every pitch, across projects
~/.claude/the-panel/dashboard.json   the saved dashboard link, if any
```

Commit `.panel/` if you want the history to travel with the project. This matters in cloud sessions, where your home directory doesn't persist. If you don't want it in git, add it to your `.gitignore`.

Set `THE_PANEL_HOME` to move the global folder.

## Tips

- **Fewer permission prompts:** the analyst uses web search. To stop being asked each time, allow `WebSearch` and `WebFetch` in your settings. The skills already pre-approve their own scoring-engine commands. Writes to the dashboard (`ArtifactData`) still ask, so nothing posts to an artifact without your say-so; allow that tool too if you'd rather not be asked.
- **Tune the scoring:** ask Claude to run the plugin's `scripts/the-panel config --init`, which creates `~/.claude/the-panel/scoring.json`. Any key you set there overrides the defaults, for example `weights`, `tiers` or the seats' rubric weights. Then run `/the-panel:leaderboard --rescore` to see your old pitches under the new rules.
- **Add a panelist:**
  1. Write `agents/<id>.md`, using an existing persona as the template, and run `python3 tools/sync.py` to copy in the house rules.
  2. Add the seat (name, title, rubric weights, target IN rate) to `config/scoring.json` and to `default_seats`.

## Development

```
python3 -m unittest discover -s tests -v     # engine, validation, ledger and repo lint tests
python3 scripts/the-panel --help             # the scoring engine CLI
python3 tools/sync.py --check                # personas carry the current house rules
claude plugin validate . --strict            # manifest and component checks
claude --plugin-dir .                        # try it locally
```

Don't add a top-level `bin/` directory: claude.ai and Cowork refuse plugins that have one. Skills also stick to the Agent Skills frontmatter fields (`name`, `description`, `allowed-tools`) so the plugin installs everywhere. The lint tests check both.

The dashboard page lives in `dashboard/index.html` and its data source in `dashboard/store.json`. Values from the store are only ever shown with `textContent`; the lint tests check that too.

The house rules all panelists share live in `shared/panel-contract.md` and are copied into each `agents/*.md` by `tools/sync.py`. Edit the contract, never the generated block in the agent files.

## License

MIT
