"""Raw Managed Agents events → office UI events."""
import json

from council.normalize import Normalizer, describe_tool, parse_board
from council.roles import role_key

SM_THREAD = None  # the coordinator's own events carry no thread id on the primary stream
ST, CR = "sthr_strategist", "sthr_critic"


def ev(etype, **fields):
    return {"type": etype, "id": fields.pop("id", f"sevt_{etype}_{len(json.dumps(fields))}"), **fields}


def board_write(**board):
    return ev("agent.tool_use", id="sevt_board", name="write",
              input={"file_path": "/mnt/session/outputs/office/board.json", "content": json.dumps(board)})


def joined(norm, tid, name):
    return norm.primary(ev("session.thread_created", id=f"sevt_join_{tid}", session_thread_id=tid, agent_name=name))


def test_describe_tool():
    assert describe_tool("web_search", {"query": "coffee cart permits"}) == ("🔎", "Searching “coffee cart permits”")
    assert describe_tool("web_fetch", {"url": "https://www.sba.gov/x"}) == ("📄", "Reading sba.gov")
    assert describe_tool("write", {"file_path": "/mnt/session/outputs/rounds/frame/r1-critic.md"}) == ("✍️", "Writing r1-critic.md")
    assert describe_tool("read", {"file_path": "/mnt/memory/team-playbook/process-lessons.md"})[1] == "Checking the team playbook"
    assert describe_tool("bash", {"command": "python - <<EOF"})[1] == "Running numbers in Python"
    assert describe_tool("bash", {"command": "ls -la"})[1] == "Running `ls -la`"
    assert describe_tool("request_human_approval", {})[0] == "📞"


def test_parse_board():
    b = parse_board(json.dumps({"phase": "research", "round": 2, "mode": "huddle", "headline": "x",
                                "participants": ["Critic", "Researcher", "Coffee Expert"]}))
    assert b["mode"] == "huddle" and b["round"] == 2
    assert b["participants"] == ["critic", "researcher", "guest:coffee-expert"]
    assert parse_board(json.dumps({"mode": "dance"}))["mode"] == "heads_down"
    assert parse_board("not json") is None and parse_board("[1]") is None


def test_roster_and_guest_names():
    assert role_key("Tech Advisor") == "tech_advisor"
    assert role_key(" product leader ") == "product_leader"
    assert role_key("Food Safety Expert") == "guest:food-safety-expert"
    assert role_key(None) == "scrum_master"


def test_threads_join_and_advisor_is_ignored():
    n = Normalizer()
    [j] = joined(n, ST, "Strategist")
    assert j == {"kind": "agent_joined", "agent": "strategist", "name": "Strategist", "thread_id": ST, "guest": False}
    [g] = joined(n, "sthr_g", "Food Safety Expert")
    assert g["agent"] == "guest:food-safety-expert" and g["guest"] and g["name"] == "Food Safety Expert"
    assert joined(n, "sthr_adv", "anthropic.advisor") == []


def test_board_write_and_whiteboard_activity():
    n = Normalizer()
    out = n.primary(board_write(phase="frame", round=1, mode="standup", headline="Frame it",
                                participants=["Strategist", "Critic"]))
    assert out[0]["kind"] == "board" and out[0]["participants"] == ["strategist", "critic"]
    assert out[1] == {"kind": "activity", "agent": "scrum_master", "icon": "📌", "text": "Updating the office board",
                      "tool": "write", "path": "/mnt/session/outputs/office/board.json"}
    [a] = n.primary(ev("agent.tool_use", name="write", input={"file_path": "/mnt/session/outputs/transcript.md", "content": "x"}))
    assert a["whiteboard"] is True and a["text"] == "Writing transcript.md"


def test_delegation_reports_and_permissions():
    n = Normalizer()
    joined(n, ST, "Strategist")
    [t] = n.primary(ev("agent.thread_message_sent", id="sevt_t", to_session_thread_id=ST,
                       content=[{"type": "text", "text": "Round 1, please"}]))
    assert t == {"kind": "task_sent", "id": "sevt_t", "from": "scrum_master", "to": "strategist", "text": "Round 1, please"}
    [r] = n.primary(ev("agent.thread_message_received", id="sevt_r", from_session_thread_id=ST,
                       content=[{"type": "text", "text": "**Position:** rent"}, {"type": "text", "text": "Vote: AGREE"}]))
    assert r["kind"] == "report" and r["from"] == "strategist" and r["text"] == "**Position:** rent\n\nVote: AGREE"
    # a specialist's tool call that needs permission is cross-posted to the primary stream
    out = n.primary(ev("agent.tool_use", id="sevt_ask", session_thread_id=ST, name="bash",
                       input={"command": "rm -rf build"}, evaluated_permission="ask"))
    assert [e["kind"] for e in out] == ["approval_request"]
    assert out[0]["agent"] == "strategist" and out[0]["summary"].startswith("💻")
    # a cross-posted tool call that needs no permission is not shown as the Scrum Master's work
    assert n.primary(ev("agent.tool_use", session_thread_id=ST, name="read", input={"file_path": "a.md"})) == []


def test_gate_and_unknown_custom_tools():
    n = Normalizer()
    [g] = n.primary(ev("agent.custom_tool_use", id="sevt_gate", name="request_human_approval",
                       input={"phase": "strategy", "decision_summary": "Rent a cart", "options": ["A", "B"],
                              "team_recommendation": "B", "consensus_status": "unanimous", "why_human_needed": "money"}))
    assert g["kind"] == "gate_request" and g["id"] == "sevt_gate" and g["options"] == ["A", "B"]
    [u] = n.primary(ev("agent.custom_tool_use", id="sevt_x", name="launch_rocket", input={}))
    assert u["kind"] == "custom_tool" and u["name"] == "launch_rocket"


def test_status_cost_grader_and_errors():
    n = Normalizer()
    [c] = n.primary(ev("session.usage", usage={"list_cost": {"amount": "184", "currency": "USD"}},
                       budget={"max_list_cost": {"amount": "1000", "currency": "USD"}}))
    assert c == {"kind": "cost", "list_cost_usd": 1.84, "budget_usd": 10.0}
    [s] = n.primary(ev("session.status_idle", stop_reason={"type": "requires_action", "event_ids": ["sevt_gate"]}))
    assert s == {"kind": "status", "state": "requires_action", "event_ids": ["sevt_gate"]}
    [s] = n.primary(ev("session.status_idle", stop_reason={"type": "budget_reached"}))
    assert s["state"] == "budget_reached"
    [g] = n.primary(ev("span.outcome_evaluation_end", iteration=1, result="satisfied", explanation="ok"))
    assert g["kind"] == "grader" and g["result"] == "satisfied"
    [e] = n.primary(ev("session.error", error={"type": "x", "message": "boom"}))
    assert e == {"kind": "error", "message": "boom"}
    assert n.primary(ev("something.new")) == []


def test_workflow_runs_are_tracked_until_they_end():
    n = Normalizer()
    [c] = n.primary(ev("workflow_run.created", workflow_run_id="wrun_1", name="fanout", description="d",
                       phases=[{"id": "p1", "name": "Investigate"}]))
    assert c["event"] == "created" and n.has_open_runs()
    [p] = n.primary(ev("workflow_run.phase_started", workflow_run_id="wrun_1", workflow_run_phase_id="p1"))
    assert p["phase_name"] == "Investigate"
    [t] = n.primary(ev("session.thread_created", session_thread_id="sthr_w1", agent_name="Researcher", workflow_run_id="wrun_1"))
    assert t == {"kind": "workflow", "event": "thread", "run_id": "wrun_1", "agent_name": "Researcher", "threads": 1, "active": 1}
    # a helper's own tool calls must not look like the Scrum Master's
    assert n.primary(ev("agent.tool_use", session_thread_id="sthr_w1", name="web_search", input={"query": "q"})) == []
    [d] = n.primary(ev("session.thread_status_terminated", session_thread_id="sthr_w1"))
    assert d["event"] == "thread_done" and d["active"] == 0
    [e] = n.primary(ev("workflow_run.status_ended", workflow_run_id="wrun_1", result={"type": "completed"}))
    assert e["result"] == "completed" and not n.has_open_runs()


def test_specialist_thread_stream():
    n = Normalizer()
    [a] = n.thread("critic", ev("agent.tool_use", name="web_search", input={"query": "food truck failure"}))
    assert a["agent"] == "critic" and a["icon"] == "🔎"
    thinking = ev("agent.thinking")
    assert len(n.thread("critic", thinking)) == 1
    assert n.thread("critic", ev("span.model_request_start")) == [], "repeated thinking is de-duplicated"
    [note] = n.thread("critic", ev("agent.message", content=[{"type": "text", "text": "hmm"}]))
    assert note["kind"] == "agent_note"
    out = n.thread("critic", board_write(phase="x", mode="vote"))
    assert [e["kind"] for e in out] == ["board", "activity"]
