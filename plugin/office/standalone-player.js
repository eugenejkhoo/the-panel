/* Agent Council – a server-free office player. Load before office.js.

   The office normally talks to the local app (run.py) over a WebSocket. This file replaces
   window.WebSocket with DemoSocket, a stand-in that plays a story of office events inside the
   page. It is a port of council/player.py and answers the same commands, so office.js runs
   unchanged.

   Configure it on its own script tag:
     data-story="events.json"   where to fetch the story (default demo-events.json)
     data-mode="replay"         "demo" (gates wait for an answer, chat gets a canned reply) or
                                "replay" (a recorded run: gates and chat are already in the story)
     data-catchup="1"           show everything before the latest phase instantly, then play on
   or set window.OFFICE_STORY to the story array before this script runs (works from file://). */
(function () {
  "use strict";

  const tag = document.currentScript || {};
  const cfg = (tag && tag.dataset) || {};
  const STORY_URL = cfg.story || "demo-events.json";
  const MODE = cfg.mode === "replay" ? "replay" : "demo";
  const CATCH_UP = cfg.catchup === "1";
  const TICK = 0.05;        // seconds between clock ticks
  const GATE_WAIT = 45;     // seconds a phase gate waits for an answer before auto-approving
  const DEMO_REPLY = "Noted. I'll bring that to the team in the next round. *(demo reply)*";

  let storyPromise = null;
  function loadStory() {
    if (!storyPromise) {
      const inline = Array.isArray(window.OFFICE_STORY) ? Promise.resolve(window.OFFICE_STORY) : null;
      storyPromise = (inline || fetch(STORY_URL)
        .then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }))
        .then((events) => events.slice().sort((a, b) => (a.t || 0) - (b.t || 0)))
        .catch((err) => { storyPromise = null; throw err; });
    }
    return storyPromise;
  }

  /** One story, shared by every DemoSocket the page opens. */
  class StoryPlayer {
    constructor() {
      this.events = [];
      this.speed = 1;
      this.paused = false;
      this.seq = 0;
      this.socket = null;
      this.run = 0;          // bumps on restart so a stale loop stops
      this.played = false;
      this.pendingGate = null;
      this.gateAnswered = false;
    }

    publish(event) {
      const e = { ...event, seq: ++this.seq };
      if (e.ts === undefined) e.ts = Date.now() / 1000;
      if (this.socket) this.socket._deliver({ type: "event", event: e, can_start: false });
    }

    /** Where live playback starts: everything before it is shown at once as history. */
    startIndex() {
      if (!CATCH_UP) return 0;
      for (let i = this.events.length - 1; i > 0; i--) {
        const e = this.events[i];
        if (e.kind === "board" && e.mode === "standup") return i;
      }
      return 0;
    }

    history() {
      return this.events.slice(0, this.startIndex()).map(({ t, ...e }) => ({ ...e, seq: ++this.seq, ts: Date.now() / 1000 }));
    }

    start() {
      if (this.played) return;
      this.played = true;
      this.loop(++this.run, this.startIndex());
    }

    restart() {
      this.run++;
      this.seq = 0;
      this.pendingGate = null;
      this.publish({ kind: "reset" });
      this.seq = 0;
      this.played = true;
      this.loop(++this.run, 0);  // a restart always plays from the very beginning
    }

    sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

    /** Waits `seconds` of story time; false if a restart superseded this loop. */
    async wait(seconds, run) {
      let remaining = seconds;
      while (remaining > 0) {
        if (run !== this.run) return false;
        await this.sleep(TICK * 1000);
        if (!this.paused) remaining -= TICK * this.speed;
      }
      return run === this.run;
    }

    async loop(run, from = 0) {
      let prev = from > 0 ? Number(this.events[from - 1].t || 0) : 0;
      for (const event of this.events.slice(from)) {
        const t = Number(event.t ?? prev);
        if (!(await this.wait(t - prev, run))) return;
        prev = t;
        const { t: _t, ...payload } = event;
        this.publish(payload);
        if (payload.kind === "gate_request" && MODE === "demo") {
          this.pendingGate = payload.id;
          this.gateAnswered = false;
          let waited = 0;
          while (!this.gateAnswered && waited < GATE_WAIT) {
            if (run !== this.run) return;
            await this.sleep(100);
            waited += 0.1;
          }
          if (run !== this.run) return;
          if (!this.gateAnswered) {
            this.publish({ kind: "gate_resolved", id: payload.id,
              answer: "APPROVED (demo: no answer, approved automatically)", by: "auto" });
          }
          this.pendingGate = null;
        }
      }
    }

    command(cmd) {
      const kind = cmd.cmd;
      switch (kind) {
        case "speed":
          this.speed = Math.max(0.1, Math.min(20, Number(cmd.value) || 1));
          this.publish({ kind: "notice", text: `Playback speed ×${this.speed}` });
          break;
        case "pause":
          this.paused = cmd.value === undefined ? !this.paused : !!cmd.value;
          break;
        case "restart":
          setTimeout(() => this.restart(), 0);
          break;
        case "gate_answer":
          if (MODE === "replay") {
            this.publish({ kind: "notice", text: "This is a replay – the stakeholder already answered this one." });
          } else if (cmd.id === this.pendingGate) {
            const decision = String(cmd.decision || "feedback").toUpperCase();
            const label = { APPROVE: "APPROVED", REJECT: "REJECTED" }[decision] || "FEEDBACK";
            const fb = String(cmd.feedback || "").trim();
            this.publish({ kind: "gate_resolved", id: cmd.id, answer: fb ? `${label}: ${fb}` : label, by: "human" });
            this.gateAnswered = true;
          }
          break;
        case "tool_confirm":
          this.publish({ kind: "approval_resolved", id: cmd.id, allow: !!cmd.allow, by: "human" });
          break;
        case "chat": {
          const text = String(cmd.text || "").trim();
          if (text && MODE === "replay") {
            this.publish({ kind: "notice", text: "This is a replay – messages don't reach the team. Start a new topic in Claude Code instead." });
          } else if (text) {
            this.publish({ kind: "human_message", text, queued: false });
            setTimeout(() => this.publish({ kind: "sm_message", agent: "scrum_master", text: DEMO_REPLY }),
              1200 / this.speed);
          }
          break;
        }
        case "list_runs":
          return { ok: true, runs: [] };
        case "start":
          return { ok: false, error: "This is a demo – run the app on your computer to start a real topic." };
        case "interrupt": case "finish": case "raise_budget":
          this.publish({ kind: "notice", text: `'${kind}' isn't available in ${MODE === "demo" ? "the demo" : "a replay"}.` });
          break;
        default:
          return { ok: false, error: `Unknown command '${kind}'` };
      }
      return { ok: true };
    }
  }

  const player = new StoryPlayer();

  class DemoSocket {
    constructor() {
      this.readyState = DemoSocket.CONNECTING;
      this.onopen = null;
      this.onmessage = null;
      this.onclose = null;
      this.onerror = null;
      loadStory().then((events) => {
        if (this.readyState === DemoSocket.CLOSED) return;
        player.events = events;
        player.socket = this;
        this.readyState = DemoSocket.OPEN;
        if (this.onopen) this.onopen({});
        this._deliver({ type: "hello", mode: MODE, can_start: false,
          defaults: { budget_usd: 10, autonomous: false }, history: player.played ? [] : player.history() });
        player.start();
      }).catch((err) => {
        console.warn("Could not load the demo story", err);
        this.readyState = DemoSocket.CLOSED;
        if (this.onclose) this.onclose({});
      });
    }

    _deliver(msg) {
      if (this.readyState !== DemoSocket.OPEN || !this.onmessage) return;
      this.onmessage({ data: JSON.stringify(msg) });
    }

    send(data) {
      let cmd;
      try { cmd = JSON.parse(data); } catch { return; }
      const result = player.command(cmd);
      // Answer after the current task, like a network round trip, so callers see results in order.
      setTimeout(() => this._deliver({ type: "result", cmd: cmd.cmd, result, can_start: false }), 0);
    }

    close() {
      this.readyState = DemoSocket.CLOSED;
      if (player.socket === this) player.socket = null;
    }
  }
  DemoSocket.CONNECTING = 0;
  DemoSocket.OPEN = 1;
  DemoSocket.CLOSING = 2;
  DemoSocket.CLOSED = 3;

  window.WebSocket = DemoSocket;
  window.__demoPlayer = player;
})();
