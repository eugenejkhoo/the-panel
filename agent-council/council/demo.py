"""A scripted council session for `run.py --demo`: no API calls, no credentials.

It exercises every kind of office event, so it doubles as a test fixture for the UI.
"""
from __future__ import annotations

TOPIC = "Should I start a weekend specialty-coffee cart at my local farmers market?"

SM, PL, ST, RE, CR, OP, TA = ("scrum_master", "product_leader", "strategist", "researcher",
                              "critic", "operator", "tech_advisor")
NAMES = {SM: "Scrum Master", PL: "Product Leader", ST: "Strategist", RE: "Researcher",
         CR: "Critic", OP: "Operator", TA: "Tech Advisor"}

SAMPLE_DOSSIER = """# Weekend specialty-coffee cart: dossier (demo)

## Vision & north star
The Saturday ritual people plan their market morning around: one perfect drink, made by someone who knows their name.

## Framing
Goal: test, within 12 weeks and $4k at risk, whether a weekend cart can reach $1,200 net/month.

## Research findings
- Market stall fees ~$40–$75/day (city market sites, 2026, *medium confidence*)
- Specialty drink price $5–$7 locally (*demo data*)

## Strategy
Chosen: **rent a cart for 12 weeks** before buying (option B). Rejected: buy a $12k cart up front; pop-up at offices.

## Technical feasibility
Card reader + tap-to-pay, offline mode, simple inventory sheet. No custom software.

## Build-out plan
Weeks 1–2 permits and supplier; weeks 3–12 trade every Saturday. Kill if under 60 drinks/day by week 8.

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Permit delay | Medium | High | Apply in week 1, ask market manager |
| Rainy weekends | High | Medium | Canopy, loyalty cards |

## Decision log, Open questions, Retrospective
*(shortened for the demo)*
"""


class Timeline:
    def __init__(self) -> None:
        self.t = 0.0
        self.events: list[dict] = []
        self._ids = 0

    def wait(self, seconds: float) -> "Timeline":
        self.t += seconds
        return self

    def add(self, kind: str, after: float = 0.6, **fields) -> dict:
        self.t += after
        event = {"t": round(self.t, 2), "kind": kind, **fields}
        self.events.append(event)
        return event

    def eid(self) -> str:
        self._ids += 1
        return f"sevt_demo_{self._ids:03d}"

    # convenience -----------------------------------------------------------
    def board(self, phase, rnd, mode, headline, participants=None, after=1.0):
        self.add("activity", after=after, agent=SM, icon="📌", text="Updating the office board", tool="write",
                 path="/mnt/session/outputs/office/board.json")
        return self.add("board", after=0.3, agent=SM, phase=phase, round=rnd, mode=mode, headline=headline,
                        participants=participants or [])

    def task(self, to, text, after=0.5):
        return self.add("task_sent", after=after, id=self.eid(), **{"from": SM, "to": to, "text": text})

    def act(self, agent, icon, text, tool=None, after=0.7, **extra):
        return self.add("activity", after=after, agent=agent, icon=icon, text=text, tool=tool, **extra)

    def report(self, agent, text, after=1.2):
        return self.add("report", after=after, id=self.eid(), **{"from": agent, "to": SM, "text": text})

    def say(self, text, after=0.8):
        return self.add("sm_message", after=after, id=self.eid(), agent=SM, text=text)

    def cost(self, spent, after=0.2):
        return self.add("cost", after=after, list_cost_usd=spent, budget_usd=10.0)


def build_demo_events() -> list[dict]:
    tl = Timeline()
    tl.add("session", after=0, session_id="sesn_demo", topic=TOPIC, console_url="",
           budget_usd=10.0, autonomous=False, run_dir="demo", continuing=False, demo=True)
    tl.add("status", after=0.4, state="running")
    tl.act(SM, "🧠", "Checking the team playbook", tool="read", after=0.6)
    tl.act(SM, "💭", "Thinking…", after=1.0)
    tl.say("Morning, team. New topic from our stakeholder: **a weekend specialty-coffee cart at the farmers market**. "
           "Last retro's lesson: *put numbers on the table before we debate*. Let's go.", after=1.2)

    # --- team arrives ---------------------------------------------------------
    for i, agent in enumerate([PL, ST, RE, CR, OP, TA]):
        tl.add("agent_joined", after=0.9 if i else 0.6, agent=agent, name=NAMES[agent],
               thread_id=f"sthr_demo_{agent}", guest=False)

    # --- Phase 1: Frame -------------------------------------------------------
    tl.board("frame", 1, "standup", "Frame it: what does winning look like?", [PL, ST, RE, CR, OP, TA])
    tl.task(PL, "Standup – phase Frame. Give a 2–3 sentence vision reminder for this topic. Read transcript.md first.")
    tl.act(PL, "📖", "Reading the meeting transcript", tool="read", after=0.6)
    tl.act(PL, "💭", "Thinking…", after=0.8)
    tl.report(PL, "**Vision:** we're not opening *a* coffee cart – we're creating **the Saturday ritual people plan their "
                  "market morning around**. One perfect drink, made by someone who knows your name. If we can't be "
                  "the best thing at that market, we shouldn't be there at all.", after=1.6)
    tl.say("Frame round 1: independent positions. Goal, audience, constraints and success criteria – 300 words max.")
    tl.board("frame", 1, "heads_down", "Round 1 – independent positions", [ST, CR, OP, TA], after=0.6)
    for agent in (ST, CR, OP, TA):
        tl.task(agent, f"Frame – Round 1. Read transcript.md and the playbook. Write your position to "
                       f"rounds/frame/r1-{agent.replace('_', '-')}.md. 300 words max.", after=0.35)
    tl.act(ST, "📖", "Reading the meeting transcript", tool="read", after=0.5)
    tl.act(CR, "🧠", "Checking the team playbook", tool="read", after=0.3)
    tl.act(OP, "💭", "Thinking…", after=0.3)
    tl.act(TA, "💭", "Thinking…", after=0.3)
    tl.act(ST, "✍️", "Writing r1-strategist.md", tool="write", after=1.6)
    tl.act(OP, "🧮", "Running numbers in Python", tool="bash", after=0.4)
    tl.act(CR, "✍️", "Writing r1-critic.md", tool="write", after=0.8)
    tl.report(ST, "**Position:** frame this as a *12-week, low-capital experiment*, not a business launch.\n\n"
                  "Success = **$1,200 net/month by week 12** with ≤ 8 hours of weekend work. Audience: market regulars "
                  "who already buy coffee on the way in.", after=0.8)
    tl.report(CR, "**Position:** the real question is whether the *stakeholder* wants a second job. Weekend food "
                  "businesses fail on **burnout and weather**, not on demand. Success criteria must include hours "
                  "worked and a hard cash limit.", after=0.9)
    tl.act(TA, "✍️", "Writing r1-tech-advisor.md", tool="write", after=0.5)
    tl.report(OP, "**Position:** cap money at risk at **$4,000** and the test at 12 weekends. Permits and the "
                  "market's vendor waitlist are the critical path – they decide the start date.", after=0.7)
    tl.report(TA, "**Position:** tech is not the hard part. Tap-to-pay with offline mode, a loyalty card and a "
                  "simple stock sheet. Budget ~$60/month. No custom app.", after=0.8)
    tl.cost(0.62)
    tl.act(SM, "✍️", "Writing transcript.md", tool="write", whiteboard=True, after=0.8)
    tl.board("frame", 2, "vote", "Vote: frame as a 12-week, $4k experiment", [PL, ST, CR, OP, TA])
    for agent in (PL, ST, CR, OP, TA):
        tl.task(agent, "Frame – vote. AGREE / AGREE WITH RESERVATIONS / BLOCK on: a 12-week experiment, $4k at risk, "
                       "$1,200 net/month target, ≤ 8 h per weekend.", after=0.3)
    tl.report(PL, "**AGREE.** Vision fit: *strong* – a test lets us earn the right to build the ritual.", after=1.4)
    tl.report(CR, "**AGREE WITH RESERVATIONS:** add a weather-adjusted target; 4 rainy Saturdays would sink the average.", after=0.6)
    tl.report(ST, "**AGREE.**", after=0.4)
    tl.report(OP, "**AGREE.**", after=0.3)
    tl.report(TA, "**AGREE.**", after=0.3)
    tl.act(SM, "✍️", "Writing decision-log.md", tool="write", whiteboard=True, after=0.6)
    tl.say("✅ **Decided:** frame (majority with reservations): 12-week experiment, $4k at risk, $1,200 net/month, "
           "≤ 8 h/weekend, weather-adjusted. Critic's reservation logged.", after=0.8)

    # --- Phase 2: Research ----------------------------------------------------
    tl.board("research", 1, "standup", "Research: demand, costs, permits, competition", [PL, RE, CR, TA])
    tl.task(PL, "Standup – phase Research. Vision reminder, 2 sentences.", after=0.4)
    tl.report(PL, "Remember: we're looking for proof people will **choose us on purpose**, not just buy caffeine. "
                  "Find the evidence that this market has room for something special.", after=1.4)
    tl.board("research", 1, "heads_down", "Seven research questions in parallel", [RE, CR, TA], after=0.6)
    tl.task(RE, "Research – Round 1. Seven questions (foot traffic, stall fees, permit timeline, drink prices, "
                "competing vendors, cart rental vs purchase, weather). Sources, dates and confidence for every claim.")
    tl.task(CR, "Research – Round 1. Look for evidence AGAINST weekend food carts succeeding. Cite sources.", after=0.3)
    tl.task(TA, "Research – Round 1. Card-payment options, offline mode, fees. Cite current pricing.", after=0.3)
    tl.act(RE, "💭", "Thinking…", after=0.6)
    tl.add("workflow", after=0.8, event="created", run_id="wrun_demo", name="research-fanout",
           description="One Researcher per question, then combine",
           phases=[{"id": "p1", "name": "Investigate"}, {"id": "p2", "name": "Combine"}])
    tl.add("workflow", after=0.3, event="phase", run_id="wrun_demo", phase_name="Investigate")
    for i in range(1, 8):
        tl.add("workflow", after=0.25, event="thread", run_id="wrun_demo", agent_name="Researcher",
               threads=i, active=i)
    tl.act(CR, "🔎", "Searching “food truck failure rate first year”", tool="web_search", after=0.6)
    tl.act(TA, "🔎", "Searching “tap to pay offline mode fees 2026”", tool="web_search", after=0.5)
    tl.act(RE, "🔎", "Searching “farmers market vendor fee coffee”", tool="web_search", after=0.6)
    tl.act(CR, "📄", "Reading restaurant-industry report", tool="web_fetch", after=0.9)
    tl.act(TA, "📄", "Reading payment-provider pricing page", tool="web_fetch", after=0.7)
    tl.act(RE, "📄", "Reading city market vendor guide", tool="web_fetch", after=0.7)
    tl.cost(1.84)
    for i in range(7, 0, -1):
        tl.add("workflow", after=0.3, event="thread_done", run_id="wrun_demo", threads=7, active=i - 1)
    tl.add("workflow", after=0.3, event="phase", run_id="wrun_demo", phase_name="Combine")
    tl.add("workflow", after=0.9, event="ended", run_id="wrun_demo", result="completed")
    tl.act(RE, "🧮", "Running numbers in Python", tool="bash", after=0.4)
    tl.act(RE, "✍️", "Writing r1-researcher.md", tool="write", after=0.8)
    tl.report(RE, "**Answer:** demand looks real but thin margins.\n\n"
                  "| Claim | Source | Date | Confidence |\n|---|---|---|---|\n"
                  "| Stall fee $40–$75/day | city market vendor guide | 2026 | medium |\n"
                  "| Specialty drinks sell at $5–$7 locally | 3 café menus | 2026 | high |\n"
                  "| Permit takes 3–6 weeks | county health dept page | 2025 | medium |\n"
                  "| 2 existing coffee vendors, both drip-only | market vendor list | 2026 | high |\n\n"
                  "*Inference:* a specialty-espresso gap exists. **Unknown:** Saturday foot traffic – the market "
                  "doesn't publish it.", after=0.8)
    tl.report(CR, "**Strongest objection:** first-year failure for mobile food is high, and the cause is usually "
                  "**cash burn on equipment** before demand is proven. Buying a $12k cart up front is the classic "
                  "mistake.", after=0.7)
    tl.report(TA, "Tap-to-pay readers with offline mode cost $0–$60 plus ~2.6–2.9% per tap. Fine for this scale. "
                  "Battery-powered grinder + espresso unit is the real technical constraint (power at the stall).", after=0.6)
    tl.board("research", 2, "huddle", "Is foot traffic enough? Critic vs Researcher", [RE, CR, PL, OP], after=0.8)
    tl.task(RE, "Research – Round 2. Critic says buying equipment first is the main failure cause. Do we have "
                "evidence on foot traffic? If not, how could the stakeholder measure it cheaply?", after=0.4)
    tl.task(CR, "Research – Round 2. Researcher found a specialty-espresso gap. Does that change your view?", after=0.3)
    tl.task(PL, "Research – Round 2. React to both, from the vision's point of view.", after=0.3)
    tl.report(RE, "Still no published traffic data. Cheap measurement: **count passers-by for two Saturdays** "
                  "(clicker, 9–11am) and ask the market manager for vendor sales ranges.", after=1.6)
    tl.report(CR, "I've changed my mind because the gap is real: **the idea is viable; the purchase timing is "
                  "the risk.** I'd support renting first.", after=0.7)
    tl.report(PL, "Love it – **counting customers is the most founder-like thing we can do this month.** "
                  "Rent, learn, then buy the cart that fits the ritual we discover.", after=0.7)
    tl.board("research", 2, "vote", "Vote: research complete, traffic count first", [RE, CR, PL, OP, TA], after=0.6)
    for agent in (RE, CR, PL, OP, TA):
        tl.task(agent, "Research – vote on the findings and the two-Saturday traffic count.", after=0.25)
    for agent in (RE, CR, PL, OP, TA):
        tl.report(agent, "**AGREE.**" + (" Vision fit: strong." if agent == PL else ""), after=0.45)
    tl.act(SM, "✍️", "Writing decision-log.md", tool="write", whiteboard=True, after=0.6)
    tl.say("✅ **Decided:** research is done – demand gap is real; count foot traffic for two Saturdays.", after=0.6)
    tl.cost(2.71)

    # --- Phase 3: Strategy ----------------------------------------------------
    tl.board("strategy", 1, "standup", "Strategy: buy, rent, or partner?", [PL, ST, CR, OP, TA])
    tl.task(PL, "Standup – phase Strategy. Vision reminder.", after=0.4)
    tl.report(PL, "Pick the option that lets us **obsess over the drink and the regulars**, not over equipment "
                  "loans.", after=1.3)
    tl.board("strategy", 1, "heads_down", "Round 1 – options and trade-offs", [ST, OP, TA], after=0.6)
    tl.task(ST, "Strategy – Round 1. Give 2–3 genuinely different options with economics.", after=0.3)
    tl.task(OP, "Strategy – Round 1. Feasibility and costs for each likely option.", after=0.3)
    tl.task(TA, "Strategy – Round 1. Equipment and power options for each.", after=0.3)
    tl.act(ST, "💭", "Thinking…", after=0.5)
    tl.act(OP, "🧮", "Running numbers in Python", tool="bash", after=0.6)
    tl.act(TA, "💻", "Running `python power_budget.py`", tool="bash", after=0.6)
    tl.act(ST, "✍️", "Writing r1-strategist.md", tool="write", after=1.0)
    tl.report(ST, "**Options**\n\n- **A. Buy** a $12k cart: best margins from day 1, highest risk.\n"
                  "- **B. Rent** a cart for 12 weeks (~$450/month): lowest risk, learn fast.\n"
                  "- **C. Partner** with a local roaster's pop-up: no equipment, but 30% revenue share.\n\n"
                  "Recommendation: **B**, with C as the fallback if permits stall.", after=0.8)
    tl.report(OP, "Break-even for B is **~48 drinks/day** at $6 average and 35% cost of goods. A needs 85/day to "
                  "pay back in a year.", after=0.6)
    tl.report(TA, "Rented carts usually include a generator; ask for an inverter model (quiet, market-friendly). "
                  "Power budget fits one group head + grinder.", after=0.6)
    tl.board("strategy", 2, "huddle", "Ambition vs caution: is B too timid?", [PL, CR, ST], after=0.8)
    tl.task(PL, "Strategy – Round 2. Is option B ambitious enough for the vision?", after=0.3)
    tl.task(CR, "Strategy – Round 2. Pre-mortem option B.", after=0.3)
    tl.report(PL, "B is ambitious **if** we use the 12 weeks to build a waiting list of regulars. Make week-12 "
                  "success include *100 loyalty-card holders*.", after=1.5)
    tl.report(CR, "Pre-mortem for B: it fails if the stakeholder can't commit **every** Saturday. That's a personal "
                  "question – the team can't answer it.", after=0.8)
    gate_id = "sevt_demo_gate_1"
    tl.add("activity", after=0.6, agent=SM, icon="📞", text="Calling the stakeholder", tool="request_human_approval")
    tl.add("gate_request", after=0.4, id=gate_id, agent=SM, phase="strategy",
           decision_summary="Commit to option B: rent a coffee cart for 12 weekends (~$1,350 rent + ~$1,800 setup, "
                            "about $3,150 of the $4,000 cap) and trade every Saturday from week 3.",
           options=["A – Buy a $12k cart now", "B – Rent for 12 weeks, then decide",
                    "C – Partner with a roaster pop-up (30% revenue share)"],
           team_recommendation="B – lowest risk, fastest learning; C as fallback if permits stall.",
           consensus_status="majority_with_reservations",
           why_human_needed="It commits your money and every Saturday for 12 weeks – only you can decide that.")
    tl.add("status", after=0.2, state="requires_action")
    tl.add("status", after=0.5, state="running")
    tl.say("Thanks – recording the stakeholder's decision and moving to the vote.", after=0.6)
    tl.board("strategy", 3, "vote", "Vote: option B with loyalty-card target", [PL, ST, CR, OP, TA], after=0.6)
    for agent in (PL, ST, CR, OP, TA):
        tl.task(agent, "Strategy – vote on option B with the 100-loyalty-card target.", after=0.25)
    for agent, text in ((PL, "**AGREE.** Vision fit: strong."), (ST, "**AGREE.**"),
                        (CR, "**AGREE WITH RESERVATIONS:** kill criteria must be written before week 1."),
                        (OP, "**AGREE.**"), (TA, "**AGREE.**")):
        tl.report(agent, text, after=0.5)
    tl.act(SM, "✍️", "Writing decision-log.md", tool="write", whiteboard=True, after=0.5)
    tl.say("✅ **Decided:** option B – rent for 12 weeks, 100 loyalty cards by week 12 (stakeholder approved).", after=0.6)
    tl.cost(3.95)

    # --- Phase 4: Build-out ---------------------------------------------------
    tl.board("build_out", 1, "standup", "Build-out: the 12-week plan", [PL, OP, TA, CR])
    tl.task(PL, "Standup – Build-out. Vision reminder.", after=0.4)
    tl.report(PL, "Design week 1 so the first customer gets the **best drink they've had all year**. Everything "
                  "else is logistics.", after=1.2)
    tl.board("build_out", 1, "heads_down", "Plan, budget, metrics, kill criteria", [OP, TA, CR], after=0.6)
    tl.task(OP, "Build-out – Round 1. Week-by-week plan, budget, 3–5 milestones, kill/pivot criteria.", after=0.3)
    tl.task(TA, "Build-out – Round 1. Setup checklist: payments, loyalty, stock sheet, power.", after=0.3)
    tl.task(CR, "Build-out – Round 1. Risk table with likelihood, impact, mitigation.", after=0.3)
    tl.act(OP, "🧮", "Running numbers in Python", tool="bash", after=0.6)
    tl.act(TA, "✍️", "Writing setup-checklist.md", tool="write", after=0.8)
    tl.act(CR, "✍️", "Writing r1-critic.md", tool="write", after=0.6)
    tl.report(OP, "**Plan:** wk 1–2 permit + roaster + rental; wk 3–12 trade every Saturday.\n\n"
                  "**Milestones:** 40 drinks/day by wk 4 · 60 by wk 8 · $1,200 net/month by wk 12 · 100 loyalty cards.\n\n"
                  "**Kill:** < 35 drinks/day average over weeks 6–8, or > 8 h/weekend sustained.", after=1.2)
    tl.report(TA, "Setup: tap-to-pay reader (offline mode on), digital stamp card, shared stock sheet, inverter "
                  "generator from the rental. Running cost ≈ $60/month + 2.7% per tap.", after=0.6)
    tl.report(CR, "| Risk | L | I | Mitigation |\n|---|---|---|---|\n| Permit delay | M | H | apply wk 1 |\n"
                  "| Rain | H | M | canopy, pre-order |\n| Burnout | M | H | 8 h cap, helper from wk 6 |", after=0.6)
    tl.board("build_out", 2, "vote", "Vote: the 12-week plan", [PL, ST, CR, OP, TA], after=0.6)
    for agent in (PL, ST, CR, OP, TA):
        tl.task(agent, "Build-out – vote on the plan.", after=0.25)
    for agent in (PL, ST, CR, OP, TA):
        tl.report(agent, "**AGREE.**" + (" Vision fit: strong." if agent == PL else ""), after=0.4)
    tl.say("✅ **Decided:** the 12-week plan with kill criteria (unanimous).", after=0.6)

    # --- Wrap-up and grading ------------------------------------------------------
    tl.board("wrap_up", None, "wrap_up", "Assembling the dossier")
    tl.act(SM, "✍️", "Writing dossier.md", tool="write", whiteboard=True, after=0.8)
    tl.add("grader", after=1.2, stage="start", iteration=0)
    tl.add("grader", after=2.5, stage="end", iteration=0, result="needs_revision",
           explanation="9 of 11 criteria met. Research findings miss a date on the permit claim; the decision log "
                       "doesn't record the Critic's reservation from the Strategy vote.")
    tl.act(SM, "✏️", "Editing dossier.md", tool="edit", whiteboard=True, after=0.8)
    tl.add("grader", after=1.0, stage="start", iteration=1)
    tl.add("grader", after=2.2, stage="end", iteration=1, result="satisfied",
           explanation="All 11 criteria met.")
    tl.cost(5.12)

    # --- Phase 5: Retrospective -------------------------------------------------------
    tl.board("retro", None, "retro", "Retro: what should we do better next time?", [PL, ST, RE, CR, OP, TA], after=0.8)
    for agent in (PL, ST, RE, CR, OP, TA):
        tl.task(agent, "Retrospective – at most two lessons: one for the team, one for your role.", after=0.2)
    lessons = {
        PL: "Team: the vision reminder worked best when tied to a *number*. Me: push for the customer metric earlier.",
        ST: "Team: options were clearer once Operator gave break-evens. Me: include a partner option every time.",
        RE: "Team: say early when data doesn't exist and propose how to measure it. Me: fan out sooner.",
        CR: "Team: the pre-mortem moved us more than objections did. Me: lead with the pre-mortem.",
        OP: "Team: kill criteria belong in Frame, not Build-out. Me: put break-even in round 1.",
        TA: "Team: tech wasn't the bottleneck – keep my part short on non-tech topics.",
    }
    for agent, text in lessons.items():
        tl.report(agent, text, after=0.5)
    tl.act(SM, "🧠", "Updating the team playbook", tool="write", path="/mnt/memory/team-playbook/process-lessons.md",
           after=0.8)
    tl.act(SM, "✍️", "Writing topics/coffee-cart.md", tool="write", after=0.6)
    tl.say("Done. Dossier is ready – **rent for 12 weeks, count customers, aim for 100 regulars**. "
           "Lessons saved to the playbook for next time. 👋", after=0.8)
    tl.add("status", after=0.4, state="end_turn")
    tl.add("outputs", after=0.6, dir="runs/demo/outputs", files=[
        {"name": "dossier.md", "url": "", "content": SAMPLE_DOSSIER},
        {"name": "transcript.md", "url": "", "content": "# Transcript (demo)\n\nThe full meeting record appears here in a real run."},
        {"name": "decision-log.md", "url": "", "content": "# Decision log (demo)\n\n- Frame – majority with reservations\n"
                                                         "- Research – unanimous\n- Strategy – human decision (option B)\n- Build-out – unanimous"},
    ])
    tl.add("status", after=0.3, state="done")
    return tl.events
