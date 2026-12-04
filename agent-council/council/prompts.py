"""The kickoff sent to the Scrum Master, and the starter rubric the grader uses."""
from __future__ import annotations

import datetime as dt

# Starter rubric - tune the criteria to your taste. The grader scores each line independently.
STARTER_RUBRIC = """# Agent Council dossier rubric (starter - tune me)
- /mnt/session/outputs/dossier.md exists and has these sections in order: Vision & north star, Framing, Research findings, Strategy, Technical feasibility, Build-out plan, Risks, Decision log, Open questions, Retrospective.
- Framing states the goal, who it is for, scope, constraints and measurable success criteria.
- Every factual claim in Research findings cites a source URL and gives the date of the data and a confidence level; conflicting evidence is mentioned where it exists.
- Strategy compares at least two genuinely different options against the success criteria and explains why the chosen option won.
- Each of the Critic's major objections is listed with how it was handled (accepted, mitigated, or rejected with a reason).
- The decision log has one record per phase with the decision, consensus status (unanimous / majority with reservations / Scrum Master call / human decision) and any dissent.
- The build-out plan has sequenced steps with a timeframe, a budget or resource estimate, 3-5 measurable milestones, and explicit kill/pivot criteria.
- Risks are in a table with likelihood, impact and mitigation for each.
- Input from the human stakeholder (messages or approvals) is reflected, and any decision that needed approval but did not get it is flagged in Open questions.
- No placeholder text, TODOs or empty sections remain; for investment, legal, medical or tax topics there is a short "not professional advice" note listing the key assumptions.
- /mnt/session/outputs/transcript.md records every round of every phase.
"""


def kickoff(topic: str, *, autonomous: bool, continuing: bool, today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    mode = (
        "AUTONOMOUS: no human is watching. request_human_approval will answer NO_HUMAN_AVAILABLE; "
        "proceed with the team's recommendation and flag such decisions."
        if autonomous
        else "LIVE: the human stakeholder is watching the office and may message the team at any time. "
        "Ask for approval only when a gate criterion applies."
    )
    lines = [
        f'Topic from the human stakeholder: "{topic.strip()}"',
        "",
        "Run the full Agent Council process on this topic, following your meeting protocol: "
        "standups, rounds and votes for every phase, the office board, the transcript, the decision log, "
        "the retrospective with memory updates, and finally /mnt/session/outputs/dossier.md.",
        "",
        f"Mode: {mode}",
        f"Today's date: {today.isoformat()}. Pass it to every teammate in their first task.",
    ]
    if continuing:
        lines += [
            "",
            "This continues earlier work: the previous dossier is at /mnt/session/uploads/previous/dossier.md. "
            "Start with phase 0 (Review): what was decided, what has changed, and what this session should improve. "
            "Build on it rather than starting over.",
        ]
    return "\n".join(lines)


def outcome_event(topic: str, *, autonomous: bool, continuing: bool, max_iterations: int = 3) -> dict:
    return {
        "type": "user.define_outcome",
        "description": kickoff(topic, autonomous=autonomous, continuing=continuing),
        "rubric": {"type": "text", "content": STARTER_RUBRIC},
        "max_iterations": max_iterations,
    }


def stakeholder_message(text: str) -> dict:
    return {"type": "user.message", "content": [{"type": "text", "text": f"[Human stakeholder] {text.strip()}"}]}
