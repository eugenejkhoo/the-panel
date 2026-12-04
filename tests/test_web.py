"""The local web app: history first, then live events; localhost only; no path escapes."""
import json
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from council.bus import EventBus
from council.demo import build_demo_events
from council.player import Player, load_recording
from council.web.app import Hub, create_app


@pytest.fixture()
def setup(tmp_path):
    bus = EventBus()
    hub = Hub(bus, "live", runs_dir=tmp_path)
    return bus, hub, TestClient(create_app(hub)), tmp_path


def test_index_and_state(setup):
    bus, hub, client, _ = setup
    r = client.get("/")
    assert r.status_code == 200 and "Agent Council" in r.text and r.headers["cache-control"] == "no-store"
    for asset in ("office.js", "layout.js", "office.css", "vendor/marked.min.js", "vendor/purify.min.js"):
        assert client.get(f"/static/{asset}").status_code == 200
    assert client.get("/api/state").json()["can_start"] is True


def test_websocket_sends_history_first_then_live_events(setup):
    bus, hub, client, _ = setup
    bus.publish({"kind": "notice", "text": "one"})
    bus.publish({"kind": "notice", "text": "two"})
    with client.websocket_connect("/ws", headers={"origin": "http://127.0.0.1:8765"}) as ws:
        hello = ws.receive_json()
        assert hello["type"] == "hello" and hello["mode"] == "live"
        assert [e["text"] for e in hello["history"]] == ["one", "two"]
        bus.publish({"kind": "notice", "text": "three"})
        msg = ws.receive_json()
        assert msg["type"] == "event" and msg["event"]["text"] == "three" and msg["event"]["seq"] == 3
        ws.send_json({"cmd": "list_runs"})
        res = ws.receive_json()
        assert res == {"type": "result", "cmd": "list_runs", "result": {"ok": True, "runs": []}, "can_start": True}
        ws.send_json({"cmd": "chat", "text": "hi"})
        assert ws.receive_json()["result"] == {"ok": False, "error": "No topic is running yet."}


def test_websocket_rejects_other_origins(setup):
    _, _, client, _ = setup
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_json()


def test_run_files_are_served_without_escaping_the_runs_folder(setup):
    _, hub, client, runs = setup
    (runs / "r1" / "outputs").mkdir(parents=True)
    (runs / "r1" / "outputs" / "dossier.md").write_text("# hi")
    (runs / "r1" / "session.json").write_text(json.dumps({"topic": "Coffee"}))
    (runs.parent / "secret.txt").write_text("nope")
    assert client.get("/runs/r1/outputs/dossier.md").text == "# hi"
    assert client.get("/runs/../secret.txt").status_code == 404
    assert client.get("/runs/%2e%2e/secret.txt").status_code == 404
    assert hub.list_runs() == [{"name": "r1", "topic": "Coffee", "has_dossier": True}]


def test_start_is_refused_in_demo_mode(tmp_path):
    hub = Hub(EventBus(), "demo", runs_dir=tmp_path)
    assert hub.command({"cmd": "start", "topic": "x"})["ok"] is False


def test_demo_story_covers_every_office_event():
    events = build_demo_events()
    ts = [e["t"] for e in events]
    assert ts == sorted(ts)
    present = {e["kind"] for e in events}
    assert {"session", "agent_joined", "board", "task_sent", "report", "activity", "sm_message", "gate_request",
            "grader", "workflow", "cost", "status", "outputs"} <= present
    modes = {e["mode"] for e in events if e["kind"] == "board"}
    assert {"standup", "heads_down", "huddle", "vote", "retro", "wrap_up"} <= modes


def test_player_plays_once_and_answers_gates(tmp_path):
    bus = EventBus()
    story = [{"t": 0, "kind": "notice", "text": "a"},
             {"t": 0.1, "kind": "gate_request", "id": "g1", "options": []},
             {"t": 0.2, "kind": "notice", "text": "b"}]
    player = Player(bus, story, speed=20, gate_wait=5)
    player.start()
    deadline = time.time() + 3
    while not any(e["kind"] == "gate_request" for e in bus.snapshot()) and time.time() < deadline:
        time.sleep(0.02)
    assert player.command({"cmd": "gate_answer", "id": "g1", "decision": "approve", "feedback": "go"}) == {"ok": True}
    while len(bus.snapshot()) < 4 and time.time() < deadline:
        time.sleep(0.02)
    kinds = [e["kind"] for e in bus.snapshot()]
    assert kinds == ["notice", "gate_request", "gate_resolved", "notice"]
    assert bus.snapshot()[2]["answer"] == "APPROVED: go"
    player._thread.join(2)
    player.start()  # a second viewer must not replay the story on top of itself
    time.sleep(0.2)
    assert len(bus.snapshot()) == 4


def test_recordings_replay_with_shortened_gaps(tmp_path):
    lines = [{"kind": "notice", "text": "a", "seq": 1, "ts": 100.0},
             {"kind": "notice", "text": "b", "seq": 2, "ts": 160.0},
             {"kind": "notice", "text": "c", "seq": 3, "ts": 160.01}]
    (tmp_path / "events.jsonl").write_text("\n".join(json.dumps(x) for x in lines))
    events = load_recording(tmp_path)
    assert [e["t"] for e in events] == [0.0, 2.5, 2.65]
    assert "seq" not in events[0] and "ts" not in events[0]
