"""SessionController against a fake client: no network, no credentials."""
import json
import time

from council.bus import EventBus
from council.config import CouncilIds
from council.controller import NO_HUMAN, SessionController
from council.outputs import download_outputs
from council.web.app import Hub

from .fakes import FakeClient, FakeStream, remote_file

GATE = {"type": "agent.custom_tool_use", "id": "sevt_gate", "name": "request_human_approval",
        "input": {"phase": "strategy", "decision_summary": "Rent a cart", "options": ["A", "B"],
                  "team_recommendation": "B", "consensus_status": "unanimous", "why_human_needed": "money"}}


def sm(eid, text=None):
    return {"type": "agent.message", "id": eid, "content": [{"type": "text", "text": text or eid}]}


def idle(eid, reason="end_turn"):
    return {"type": "session.status_idle", "id": eid, "stop_reason": {"type": reason}}


def make(tmp_path, autonomous=False, with_session=True):
    client, bus = FakeClient(), EventBus()
    ctrl = SessionController(client, bus, CouncilIds("agent_1", "env_1", "memstore_1"), runs_dir=tmp_path,
                             autonomous=autonomous, sleep=lambda s: None)
    if with_session:
        ctrl.session_id = "sesn_test"
        ctrl.run_dir = tmp_path / "run"
        ctrl.run_dir.mkdir()
    return ctrl, client, bus


def kinds(bus, kind):
    return [e for e in bus.snapshot() if e["kind"] == kind]


def wait_for(cond, timeout=3.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def test_start_opens_the_stream_before_sending_the_kickoff(tmp_path):
    ctrl, client, bus = make(tmp_path, with_session=False)
    client.primary_streams = [FakeStream([sm("sevt_hello", "Morning, team.")], on_end=ctrl._stop.set)]
    assert ctrl.start("Should I start a coffee cart?", budget_usd=10) == "sesn_test"
    ctrl.primary_thread.join(3)

    assert client.created["budget"] == {"type": "limit", "max_list_cost": {"amount": "1000", "currency": "USD"}}
    assert client.created["resources"][0]["type"] == "memory_store"
    assert client.created["resources"][0]["access"] == "read_write"
    order = [c[0] for c in client.calls]
    assert order.index("stream") < order.index("send"), "stream first, then send"
    kickoff = client.sent[0]
    assert kickoff["type"] == "user.define_outcome" and kickoff["max_iterations"] == 3
    assert "coffee cart" in kickoff["description"] and kickoff["rubric"]["type"] == "text"
    assert [e["text"] for e in kinds(bus, "sm_message")] == ["Morning, team."]
    info = json.loads((ctrl.run_dir / "session.json").read_text())
    assert info["session_id"] == "sesn_test" and info["budget_usd"] == 10
    recorded = [json.loads(line)["kind"] for line in (ctrl.run_dir / "events.jsonl").read_text().splitlines()]
    assert recorded[0] == "session" and "sm_message" in recorded


def test_continuing_uploads_the_previous_dossier(tmp_path):
    prev = tmp_path / "earlier"
    (prev / "outputs").mkdir(parents=True)
    (prev / "outputs" / "dossier.md").write_text("# Old dossier")
    ctrl, client, bus = make(tmp_path, with_session=False)
    client.primary_streams = [FakeStream(on_end=ctrl._stop.set)]
    ctrl.start("Keep going", continue_dir=prev)
    ctrl.primary_thread.join(3)
    assert client.uploaded[0] == ("dossier.md", b"# Old dossier", "text/markdown")
    assert {"type": "file", "file_id": "file_uploaded", "mount_path": "/previous/dossier.md"} in client.created["resources"]
    assert "/mnt/session/uploads/previous/dossier.md" in client.sent[0]["description"]
    assert kinds(bus, "session")[0]["continuing"] is True


def test_reconnect_replays_history_without_duplicates(tmp_path):
    ctrl, client, bus = make(tmp_path)
    a, b, c = sm("sevt_a"), sm("sevt_b"), sm("sevt_c")
    client.primary_streams = [FakeStream([a], raise_after=ConnectionError("dropped")),
                              FakeStream([b, c], on_end=ctrl._stop.set)]
    client.history = [a, b]
    ctrl._primary_loop({"type": "user.define_outcome"})
    assert [e["text"] for e in kinds(bus, "sm_message")] == ["sevt_a", "sevt_b", "sevt_c"]
    assert [c for c in client.calls if c[0] == "send"] == [("send", ["user.define_outcome"])], "kickoff sent once"
    assert any("reconnecting" in e["text"] for e in kinds(bus, "notice"))


def test_autonomous_gate_is_answered_and_flagged(tmp_path):
    ctrl, client, bus = make(tmp_path, autonomous=True)
    ctrl._on_primary(GATE)
    assert client.sent[-1] == {"type": "user.custom_tool_result", "custom_tool_use_id": "sevt_gate",
                               "content": [{"type": "text", "text": NO_HUMAN}]}
    assert NO_HUMAN.startswith("NO_HUMAN_AVAILABLE")
    assert kinds(bus, "gate_resolved")[0]["by"] == "auto"


def test_gate_answered_from_the_office(tmp_path):
    ctrl, client, bus = make(tmp_path)
    hub = Hub(bus, "live", controller=ctrl, runs_dir=tmp_path)
    ctrl._on_primary(GATE)
    ctrl._on_primary(GATE)  # a duplicate delivery is ignored
    assert client.sent == [] and len(kinds(bus, "gate_request")) == 1
    res = hub.command({"cmd": "gate_answer", "id": "sevt_gate", "decision": "approve", "feedback": "keep it under $3k"})
    assert res == {"ok": True}
    assert client.sent[-1]["content"][0]["text"] == "APPROVED: keep it under $3k"
    hub.command({"cmd": "gate_answer", "id": "sevt_gate", "decision": "reject"})  # second tab, too late
    assert len(client.sent) == 1


def test_chat_waits_while_the_team_waits_for_an_answer(tmp_path):
    ctrl, client, bus = make(tmp_path)
    ctrl._on_primary(GATE)
    ctrl._on_primary(idle("sevt_idle", "requires_action"))
    ctrl.handle_command({"cmd": "chat", "text": "Also think about winter"})
    assert client.sent == []
    assert kinds(bus, "human_message")[0]["queued"] is True
    ctrl.handle_command({"cmd": "gate_answer", "id": "sevt_gate", "decision": "reject", "feedback": "too risky"})
    assert [e["type"] for e in client.sent] == ["user.custom_tool_result", "user.message"]
    assert client.sent[0]["content"][0]["text"] == "REJECTED: too risky"
    assert client.sent[1]["content"][0]["text"] == "[Human stakeholder] Also think about winter"


def test_chat_goes_straight_through_when_nothing_is_pending(tmp_path):
    ctrl, client, bus = make(tmp_path)
    ctrl._on_primary({"type": "session.status_running", "id": "sevt_run"})
    ctrl.handle_command({"cmd": "chat", "text": "Focus on weekends"})
    assert client.sent[-1]["type"] == "user.message"
    assert kinds(bus, "human_message")[0]["queued"] is False


def test_tool_permission_deny_with_reason(tmp_path):
    ctrl, client, bus = make(tmp_path)
    ctrl._on_primary({"type": "agent.tool_use", "id": "sevt_tool", "name": "bash", "input": {"command": "ls"},
                      "evaluated_permission": "ask"})
    assert kinds(bus, "approval_request")[0]["id"] == "sevt_tool"
    ctrl.handle_command({"cmd": "tool_confirm", "id": "sevt_tool", "allow": False, "reason": "not needed"})
    assert client.sent[-1] == {"type": "user.tool_confirmation", "tool_use_id": "sevt_tool", "result": "deny",
                               "deny_message": "not needed"}


def test_autonomous_permission_requests_are_denied(tmp_path):
    ctrl, client, bus = make(tmp_path, autonomous=True)
    ctrl._on_primary({"type": "agent.tool_use", "id": "sevt_tool", "name": "bash", "input": {}, "evaluated_permission": "ask"})
    assert client.sent[-1]["result"] == "deny"


def test_unknown_custom_tool_gets_an_error_result(tmp_path):
    ctrl, client, bus = make(tmp_path)
    ctrl._on_primary({"type": "agent.custom_tool_use", "id": "sevt_x", "name": "launch_rocket", "input": {}})
    assert client.sent[-1]["is_error"] is True and client.sent[-1]["custom_tool_use_id"] == "sevt_x"


def test_budget_raise_is_sent_in_cents(tmp_path):
    ctrl, client, bus = make(tmp_path)
    ctrl._on_primary({"type": "session.usage", "id": "sevt_u", "usage": {"list_cost": {"amount": "950", "currency": "USD"}},
                      "budget": {"max_list_cost": {"amount": "1000", "currency": "USD"}}})
    ctrl.handle_command({"cmd": "raise_budget", "dollars": 9})
    assert client.updated == [] and "above what's already spent" in kinds(bus, "error")[-1]["message"]
    ctrl.handle_command({"cmd": "raise_budget", "dollars": 15})
    assert client.updated == [{"budget": {"type": "limit", "max_list_cost": {"amount": "1500", "currency": "USD"}}}]
    assert kinds(bus, "cost")[-1]["budget_usd"] == 15


def test_topic_is_not_finished_while_a_workflow_run_is_open(tmp_path):
    ctrl, client, bus = make(tmp_path)
    client.file_listings = [[remote_file("file_1", "dossier.md")]]
    client.downloads = {"file_1": b"# Dossier"}
    ctrl._on_primary({"type": "workflow_run.created", "id": "sevt_w", "workflow_run_id": "wrun_1", "name": "fanout", "phases": []})
    ctrl._on_primary(idle("sevt_idle_1"))
    time.sleep(0.2)
    assert not any(c[0] == "files.list" for c in client.calls)
    ctrl._on_primary({"type": "workflow_run.status_ended", "id": "sevt_we", "workflow_run_id": "wrun_1", "result": {"type": "completed"}})
    ctrl._on_primary(idle("sevt_idle_2"))
    assert wait_for(lambda: any(e["state"] == "done" for e in kinds(bus, "status")))
    [out] = kinds(bus, "outputs")
    assert out["files"] == [{"name": "dossier.md", "url": "/runs/run/outputs/dossier.md"}]
    assert (ctrl.run_dir / "outputs" / "dossier.md").read_bytes() == b"# Dossier"


def test_download_outputs_retries_and_keeps_the_newest_copy(tmp_path):
    client = FakeClient()
    client.file_listings = [[], [], [
        remote_file("f_old", "dossier.md", "2026-12-01T00:00:00Z"),
        remote_file("f_new", "dossier.md", "2026-12-01T00:05:00Z"),
        remote_file("f_round", "/mnt/session/outputs/rounds/frame/r1-critic.md"),
        remote_file("f_evil", "../../escape.txt"),
    ]]
    client.downloads = {"f_old": b"old", "f_new": b"new", "f_round": b"critic", "f_evil": b"x"}
    sleeps = []
    dest = tmp_path / "out"
    saved = download_outputs(client, "sesn_test", dest, sleep=sleeps.append)
    assert sleeps == [2.0, 2.0]
    assert ("files.list", "sesn_test", ("managed-agents-2026-04-01",)) in client.calls
    assert (dest / "dossier.md").read_bytes() == b"new"
    assert (dest / "rounds" / "frame" / "r1-critic.md").read_bytes() == b"critic"
    assert all(dest.resolve() in p.resolve().parents for p in saved), "nothing is written outside the folder"
    assert not (tmp_path / "escape.txt").exists()
