/* Agent Council – the animated office. Consumes UI events over a WebSocket and turns them into
   avatar movement, speech bubbles and a readable conversation log. No build step, no framework. */
(() => {
  "use strict";
  const L = window.OfficeLayout;
  const $ = (sel, root = document) => root.querySelector(sel);
  const SVGNS = "http://www.w3.org/2000/svg";

  const PHASES = [
    ["review", "Review"], ["frame", "Frame"], ["research", "Research"], ["strategy", "Strategy"],
    ["build_out", "Build-out"], ["retro", "Retro"],
  ];
  const PHASE_ORDER = { review: 0, frame: 1, research: 2, strategy: 3, build_out: 4, wrap_up: 4.5, retro: 5 };
  const PHASE_LABEL = { review: "Review", frame: "Frame", research: "Research", strategy: "Strategy",
    build_out: "Build-out", wrap_up: "Wrap-up", retro: "Retrospective" };
  const MODE_LABEL = { standup: "🧍 Standup", heads_down: "💻 Heads-down", huddle: "🗣️ Huddle", vote: "🗳️ Vote",
    retro: "🔁 Retro", wrap_up: "📦 Wrap-up" };
  const LOC_LABEL = { door: "Not in the office", desk: "At their desk", seat: "At the meeting table",
    lounge: "In the coffee lounge", whiteboard: "At the whiteboard", qa: "At the whiteboard" };
  const STATUS = {
    running: ["🟢 Working", "ok"], requires_action: ["⏳ Waiting for you", "warn"], end_turn: ["📦 Collecting files", "ok"],
    done: ["✅ Done", "ok"], budget_reached: ["💸 Budget reached", "warn"], retries_exhausted: ["⚠️ Stuck – nudge them", "warn"],
    rescheduling: ["🔄 Retrying", "warn"], terminated: ["⛔ Ended", "warn"], idle: ["💤 Idle", ""],
    disconnected: ["🔌 Reconnecting…", "warn"],
  };
  const WALK_SPEED = 260; // logical px per second
  const BUBBLE_MS = 6000;

  // ------------------------------------------------------------------ state
  const state = {
    mode: "live", canStart: false, defaults: { budget_usd: 10, autonomous: false }, live: false,
    session: null, board: null, gate: null, approval: null, status: "idle",
    spent: 0, cap: 10, speed: 1, paused: false, filter: "all", decision: "",
    agents: new Map(), guestCount: 0, outputs: [], wf: null, qaSeq: 0, cardFor: null, compact: false,
    lastPhase: null, lastRoundKey: null,
  };

  // ------------------------------------------------------------------ helpers
  function el(tag, attrs = {}, text) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") e.className = v;
      else if (k === "style") e.style.cssText = v;
      else if (v !== undefined && v !== null) e.setAttribute(k, v);
    }
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function svg(tag, attrs = {}, text) {
    const e = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function fmtTime(ts) {
    const d = ts ? new Date(ts * 1000) : new Date();
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }
  const money = (v) => "$" + Number(v || 0).toFixed(2);
  function plain(text, max = 120) {
    let t = String(text || "")
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/\|[-:| ]+\|/g, " ")
      .replace(/[*_`#>|]/g, "")
      .replace(/\[(.*?)\]\((.*?)\)/g, "$1")
      .replace(/\s+/g, " ").trim();
    return t.length > max ? t.slice(0, max - 1) + "…" : t;
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  if (window.DOMPurify) {
    window.DOMPurify.addHook("afterSanitizeAttributes", (node) => {
      if (node.tagName === "A") { node.setAttribute("target", "_blank"); node.setAttribute("rel", "noopener noreferrer"); }
    });
  }
  /* Agent text can quote web pages, so it is always sanitised. No images or forms: nothing loads from elsewhere. */
  function renderMarkdown(text) {
    const src = String(text || "");
    if (window.marked && window.DOMPurify) {
      const html = window.marked.parse(src, { gfm: true, breaks: true });
      return window.DOMPurify.sanitize(html, {
        FORBID_TAGS: ["img", "style", "form", "input", "button", "iframe", "video", "audio", "svg", "math"],
        FORBID_ATTR: ["style"],
      });
    }
    return escapeHtml(src)
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.+?)\*/g, "<em>$1</em>")
      .replace(/`(.+?)`/g, "<code>$1</code>")
      .replace(/\n/g, "<br>");
  }
  function mdNode(text) {
    const d = el("div", { class: "md" });
    d.innerHTML = renderMarkdown(text);
    return d;
  }
  function toast(text, cls = "") {
    if (!state.live) return;
    const t = el("div", { class: "toast " + cls }, text);
    $("#toasts").append(t);
    setTimeout(() => t.remove(), cls === "error" ? 7000 : 3500);
  }
  const speedFactor = () => (state.mode === "live" ? 1 : Math.min(Math.max(state.speed, 0.5), 4));

  // ------------------------------------------------------------------ agents
  function rosterEntry(key) { return L.ROSTER.find((r) => r.key === key); }
  function displayName(key) {
    const a = state.agents.get(key);
    if (a) return a.name;
    if (key === "workflow") return "Research helper";
    if (key === "you") return "You";
    return String(key || "").replace(/^guest:/, "").replace(/[-_]/g, " ");
  }
  function emojiOf(key) {
    const a = state.agents.get(key);
    return a ? a.emoji : key === "you" ? "🙋" : key === "workflow" ? "🤖" : "🎓";
  }
  function colorOf(key) { const a = state.agents.get(key); return a ? a.color : "#64748b"; }

  function createAgent(info) {
    const a = {
      key: info.key, name: info.name, emoji: info.emoji, color: info.color, role: info.role,
      guest: !!info.guest, guestIndex: info.guestIndex || 0, joined: false, pendingTask: false, threadStatus: null,
      whiteboardUntil: 0, loc: null, pos: null, status: "", log: [], lastTask: "", walkTimer: null, bubbleTimer: null,
    };
    const root = el("div", { class: "avatar hidden-out", "data-agent": a.key, style: `--c:${a.color}` });
    const fig = el("div", { class: "figure" });
    const body = el("div", { class: "body", role: "button", tabindex: "0", "aria-label": `${a.name}: details` }, a.emoji);
    body.addEventListener("click", () => openCard(a.key));
    body.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") openCard(a.key); });
    a.bubbleEl = el("div", { class: "bubble" });
    a.statusEl = el("div", { class: "status" });
    fig.append(a.bubbleEl, body, el("div", { class: "tag" }, a.name), a.statusEl);
    root.append(fig);
    a.el = root;
    if (state.compact) root.classList.add("compact");
    $("#sprites").append(root);
    setPos(a, L.DOOR_OUTSIDE, 0);
    state.agents.set(a.key, a);
    return a;
  }
  function ensureAgent(key, name) {
    if (!key) key = "scrum_master";
    if (state.agents.has(key)) return state.agents.get(key);
    if (!String(key).startsWith("guest:")) return null; // e.g. workflow helpers: no avatar of their own
    const idx = state.guestCount++;
    const a = createAgent({ key, name: name || displayName(key), emoji: L.GUEST.emoji, color: L.GUEST.color,
      role: L.GUEST.role, guest: true, guestIndex: idx });
    addChip(key);
    return a;
  }
  function setStatus(a, text) {
    if (!a) return;
    a.status = text;
    a.statusEl.textContent = text;
    a.statusEl.title = text;
    if (state.cardFor === a.key) renderCard();
  }
  function logFor(a, icon, text, ts) {
    if (!a) return;
    a.log.push({ icon, text, ts });
    if (a.log.length > 40) a.log.shift();
  }

  // movement ----------------------------------------------------------------
  function setPos(a, p, ms) {
    a.el.style.transitionDuration = `${Math.round(ms)}ms`;
    a.el.style.transform = `translate(${p.x}px, ${p.y}px)`;
    a.el.style.zIndex = String(100 + Math.round(p.y));
    a.pos = { x: p.x, y: p.y };
  }
  function visualPos(a) {
    const t = getComputedStyle(a.el).transform;
    if (t && t !== "none") {
      const m = new DOMMatrixReadOnly(t);
      return { x: m.m41, y: m.m42 };
    }
    return a.pos || L.DOOR_OUTSIDE;
  }
  function walkTo(a, target, instant) {
    clearTimeout(a.walkTimer);
    a.el.dataset.tx = String(target.x);
    a.el.dataset.ty = String(target.y);
    a.el.classList.toggle("below", target.y < 160);
    a.el.classList.toggle("edge-l", target.x < 140); // keep speech bubbles inside the office
    a.el.classList.toggle("edge-r", target.x > 860);
    if (instant || !a.pos) {
      a.el.classList.remove("walking");
      setPos(a, target, 0);
      a.el.dataset.arrived = "true";
      return;
    }
    const start = visualPos(a);
    const path = L.planPath(start, target);
    a.el.dataset.arrived = "false";
    a.el.classList.add("walking");
    setPos(a, start, 0);
    let i = 1;
    const step = () => {
      if (i >= path.length) {
        a.el.classList.remove("walking");
        a.el.dataset.arrived = "true";
        if (!a.joined) a.el.classList.add("hidden-out");
        return;
      }
      const p = path[i++];
      const d = Math.hypot(p.x - a.pos.x, p.y - a.pos.y);
      const ms = Math.max(40, (d / (WALK_SPEED * speedFactor())) * 1000);
      setPos(a, p, ms);
      a.walkTimer = setTimeout(step, ms);
    };
    // let the browser register the start position before the first transition
    a.walkTimer = setTimeout(step, 20);
  }

  function relayout(instant = !state.live) {
    const now = Date.now();
    let lounge = 0;
    let nextExpiry = Infinity;
    for (const a of state.agents.values()) {
      let loc, pt;
      if (a.key === "qa") {
        loc = a.joined ? "qa" : "door";
        pt = a.joined ? L.QA_SPOT : L.DOOR_OUTSIDE;
      } else {
        loc = L.targetFor(a, state, now);
        pt = L.pointFor(a, loc, { guestIndex: a.guestIndex, loungeIndex: loc === "lounge" ? lounge++ : 0 });
        if (a.whiteboardUntil > now) nextExpiry = Math.min(nextExpiry, a.whiteboardUntil);
      }
      const moved = !a.target || a.target.x !== pt.x || a.target.y !== pt.y;
      if (a.joined) a.el.classList.remove("hidden-out");
      const working = (loc === "desk" && (a.pendingTask || a.threadStatus === "running")) ||
        (a.key === "scrum_master" && (loc === "desk" || loc === "whiteboard") && state.status === "running" && !state.gate);
      a.el.classList.toggle("working", !!working);
      const screen = document.getElementById(`screen-${a.guest ? "guest" : a.key}`);
      if (screen) screen.classList.toggle("on", loc === "desk");
      if (moved) {
        const prevLoc = a.loc;
        a.loc = loc;
        a.target = pt;
        a.el.dataset.loc = loc;
        walkTo(a, pt, instant);
        if (state.live && prevLoc !== loc && a.key !== "qa") {
          if (loc === "lounge") setStatus(a, "☕ Coffee break");
          else if (loc === "seat" && state.board) setStatus(a, `${MODE_LABEL[state.board.mode] || "🗣️ Meeting"}`);
        }
      }
      if (!a.joined && instant) a.el.classList.add("hidden-out");
    }
    clearTimeout(relayout.timer);
    if (nextExpiry !== Infinity) relayout.timer = setTimeout(() => relayout(), nextExpiry - now + 60);
    if (state.cardFor) renderCard();
  }

  function say(a, text, ms = BUBBLE_MS) {
    if (!a || !state.live || !text) return;
    a.bubbleEl.textContent = plain(text, 130);
    a.bubbleEl.classList.add("show");
    a.el.classList.add("speaking");
    clearTimeout(a.bubbleTimer);
    a.bubbleTimer = setTimeout(() => { a.bubbleEl.classList.remove("show"); a.el.classList.remove("speaking"); },
      ms / Math.min(speedFactor(), 2));
  }

  function plane(from, to, emoji) {
    if (!state.live || !from || !to) return;
    const a = visualPos(from), b = to.target || visualPos(to);
    const p = el("div", { class: "plane" }, emoji);
    p.style.transform = `translate(${a.x - 10}px, ${a.y - 44}px)`;
    $("#fx").append(p);
    const dur = Math.max(500, Math.min(1400, Math.hypot(b.x - a.x, b.y - a.y) * 2.2)) / Math.min(speedFactor(), 2);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      p.style.transitionDuration = `${dur}ms`;
      p.style.transform = `translate(${b.x - 10}px, ${b.y - 44}px)`;
    }));
    setTimeout(() => { p.style.opacity = "0"; }, dur);
    setTimeout(() => p.remove(), dur + 400);
  }

  // ------------------------------------------------------------------ the floor plan
  function buildFloor() {
    const s = $("#floor");
    s.replaceChildren();
    const R = L.ROOMS, W = R.walls;
    s.append(svg("rect", { class: "f-hall", x: 0, y: 0, width: 1000, height: 680 }));
    s.append(svg("rect", { class: "f-floor", x: W.x, y: W.y, width: W.w, height: W.h }));
    for (let y = W.y + 34; y < W.y + W.h; y += 34) s.append(svg("line", { class: "f-floorline", x1: W.x, x2: W.x + W.w, y1: y, y2: y }));

    // coffee lounge
    const lg = R.lounge;
    s.append(svg("rect", { class: "f-rug", x: lg.x, y: lg.y, width: lg.w, height: lg.h, rx: 16 }));
    s.append(svg("text", { class: "f-label", x: lg.x + 12, y: lg.y + 20 }, "☕ Coffee lounge"));
    s.append(svg("text", { class: "f-emoji", x: lg.x + lg.w - 32, y: lg.y + 28 }, "☕"));
    s.append(svg("text", { class: "f-emoji", x: lg.x + lg.w - 30, y: lg.y + 80 }, "🪴"));

    // glass rooms
    const c = R.corner, pr = R.project;
    s.append(svg("rect", { class: "f-glass", x: c.x, y: c.y, width: c.w, height: c.h, rx: 6 }));
    s.append(svg("rect", { class: "f-floor", x: c.x + c.w - 3, y: c.doorY[0], width: 8, height: c.doorY[1] - c.doorY[0] }));
    s.append(svg("text", { class: "f-label", x: c.x + 10, y: c.y + c.h - 8 }, "🚀 Corner office"));
    s.append(svg("rect", { class: "f-glass", x: pr.x, y: pr.y, width: pr.w, height: pr.h, rx: 6 }));
    s.append(svg("rect", { class: "f-floor", x: pr.x - 5, y: 104, width: 8, height: 42 }));
    s.append(svg("text", { class: "f-label", x: pr.x + 10, y: pr.y + 18 }, "⚡ Project room"));
    s.append(svg("text", { class: "f-wf-label", id: "wf-label", x: pr.x + 10, y: pr.y + pr.h - 8 }, "Parallel research runs work here"));
    s.append(svg("g", { id: "wf-helpers" }));

    // whiteboard
    const wb = R.whiteboard;
    s.append(svg("rect", { class: "f-board", x: wb.x, y: wb.y, width: wb.w, height: wb.h, rx: 4 }));
    s.append(svg("rect", { x: wb.x + 20, y: wb.y + wb.h, width: wb.w - 40, height: 4, fill: "#94a3b8" }));
    s.append(svg("text", { class: "f-board-title", id: "wb-title", x: wb.x + 10, y: wb.y + 16 }, "WAITING FOR A TOPIC"));
    s.append(svg("text", { class: "f-board-ink", id: "wb-line1", x: wb.x + 10, y: wb.y + 33 }, ""));
    s.append(svg("text", { class: "f-board-ink", id: "wb-line2", x: wb.x + 10, y: wb.y + 48 }, ""));
    s.append(svg("text", { class: "f-board-dec", id: "wb-dec", x: wb.x + 10, y: wb.y + 62 }, ""));

    // desks with chairs, monitors and name plates
    for (const [key, d] of Object.entries(L.DESKS)) {
      const g = svg("g", { "data-desk": key });
      g.append(svg("circle", { class: "f-chair", cx: d.seat.x, cy: d.seat.y, r: 16 }));
      g.append(svg("rect", { class: "f-desk", x: d.x, y: d.y, width: L.DESK_SIZE.w, height: L.DESK_SIZE.h, rx: 5 }));
      g.append(svg("rect", { class: "f-desktop", x: d.x + 3, y: d.y + 3, width: L.DESK_SIZE.w - 6, height: L.DESK_SIZE.h - 6, rx: 4 }));
      const mx = d.seat.x > d.x + 50 ? d.x + 62 : d.x + 6; // the monitor faces the seat
      g.append(svg("rect", { class: "f-monitor", x: mx, y: d.y + 5, width: 32, height: 19, rx: 2 }));
      g.append(svg("rect", { class: "f-screen", id: `screen-${key}`, x: mx + 2, y: d.y + 7, width: 28, height: 15, rx: 1 }));
      const r = rosterEntry(key);
      g.append(svg("text", { class: "f-plate", x: d.x + 50, y: d.y + 38, "text-anchor": "middle" },
        d.hot ? "Guest hot desk" : r ? r.name : key));
      if (d.phone) g.append(svg("text", { class: "f-phone", id: "phone", x: d.x + 46, y: d.y + 23 }, "☎️"));
      s.append(g);
    }

    // meeting table
    const t = R.table;
    for (const p of [...Object.values(L.SEATS), ...L.EXTRA_SEATS]) s.append(svg("circle", { class: "f-chair", cx: p.x, cy: p.y, r: 13 }));
    s.append(svg("ellipse", { class: "f-table", id: "meeting-table", cx: t.cx, cy: t.cy, rx: t.rx, ry: t.ry }));
    s.append(svg("ellipse", { class: "f-tabletop", cx: t.cx, cy: t.cy, rx: t.rx - 7, ry: t.ry - 7 }));
    s.append(svg("text", { class: "f-label", x: t.cx, y: t.cy + 4, "text-anchor": "middle" }, "Meeting table"));

    // walls with the entrance gap, windows and plants
    const dx = R.door.x, dw = R.door.w, by = W.y + W.h;
    s.append(svg("path", { class: "f-wall", d: `M${dx} ${by} H${W.x} V${W.y} H${W.x + W.w} V${by} H${dx + dw}` }));
    for (const [x1, x2] of [[240, 340], [660, 760]]) s.append(svg("line", { x1, x2, y1: W.y, y2: W.y, stroke: "#93c5fd", "stroke-width": 6 }));
    s.append(svg("text", { class: "f-label", x: dx + dw / 2, y: by + 26, "text-anchor": "middle" }, "🚪 Entrance"));
    for (const [x, y] of [[236, 44], [748, 44], [958, 630], [420, 630]]) s.append(svg("text", { class: "f-emoji", x, y }, "🪴"));
  }

  function wrapText(text, maxChars) {
    const words = String(text || "").split(/\s+/);
    const lines = [""];
    for (const w of words) {
      const cur = lines[lines.length - 1];
      if ((cur + " " + w).trim().length > maxChars && cur) lines.push(w);
      else lines[lines.length - 1] = (cur + " " + w).trim();
    }
    return lines;
  }
  function renderWhiteboard() {
    const b = state.board;
    const title = b ? `${(PHASE_LABEL[b.phase] || b.phase || "").toUpperCase()}${b.round ? " · ROUND " + b.round : ""}` +
      `${b.mode ? " · " + (MODE_LABEL[b.mode] || b.mode).replace(/^\S+\s/, "").toUpperCase() : ""}`
      : state.session ? "GETTING STARTED" : "WAITING FOR A TOPIC";
    $("#wb-title").textContent = title;
    const lines = wrapText(b ? b.headline : state.session ? plain(state.session.topic, 90) : "", 40);
    $("#wb-line1").textContent = lines[0] || "";
    $("#wb-line2").textContent = lines.length > 2 ? lines[1].slice(0, 38) + "…" : lines[1] || "";
    $("#wb-dec").textContent = state.decision ? "✔ " + plain(state.decision, 40) : "";
  }

  // workflow helpers in the project room
  function renderWorkflow() {
    const g = $("#wf-helpers");
    g.replaceChildren();
    const wf = state.wf;
    if (!wf) { $("#wf-label").textContent = "Parallel research runs work here"; return; }
    const total = Math.min(wf.threads, L.PROJECT_SPOTS.length);
    for (let i = 0; i < total; i++) {
      const p = L.PROJECT_SPOTS[i];
      g.append(svg("circle", { class: "f-helper" + (i >= wf.active ? " done" : ""), cx: p.x, cy: p.y, r: 9 }));
    }
    const status = wf.ended ? (wf.result === "completed" ? "✅ done" : `⚠️ ${wf.result}`) : wf.phase || "starting";
    $("#wf-label").textContent = plain(`${wf.name || "workflow"} · ${status} · ${wf.active}/${wf.threads}`, 34);
  }

  // the phone sign while a gate is waiting
  function renderGateSign() {
    const ringing = !!state.gate;
    const phone = $("#phone");
    if (phone) phone.classList.toggle("ringing", ringing);
    let sign = $("#gate-sign");
    if (ringing && !sign) {
      const d = L.DESKS.scrum_master;
      sign = el("div", { class: "sign", id: "gate-sign" }, "⏳ Waiting for you");
      sign.style.left = `${d.x + 50}px`;
      sign.style.top = `${d.y - 8}px`;
      $("#fx").append(sign);
    } else if (!ringing && sign) sign.remove();
    $("#answer-gate").hidden = !state.gate;
    renderStatus();
  }

  // ------------------------------------------------------------------ top bar
  function renderPhases() {
    const ol = $("#phases");
    ol.replaceChildren();
    const cur = state.board ? PHASE_ORDER[state.board.phase] : -1;
    const showReview = (state.session && state.session.continuing) || (state.board && state.board.phase === "review");
    for (const [key, label] of PHASES) {
      if (key === "review" && !showReview) continue;
      const idx = PHASE_ORDER[key];
      const li = el("li", {}, label);
      if (state.status === "done" || idx < cur) li.classList.add("done");
      else if (idx === cur) li.classList.add("active");
      ol.append(li);
    }
    const b = state.board;
    $("#mode-pill").textContent = b ? `${MODE_LABEL[b.mode] || b.mode}${b.round ? " · R" + b.round : ""}` : state.session ? "Starting" : "Waiting";
    $("#mode-pill").title = b ? b.headline || "" : "";
  }
  function renderStatus() {
    const [text, cls] = STATUS[state.status] || [state.status, ""];
    const pill = $("#status-pill");
    pill.textContent = text;
    pill.className = "pill status " + cls;
    pill.hidden = !!state.gate; // the "Answer the team" button says it instead
    const live = state.mode === "live";
    $("#stop").hidden = !(live && state.session && !["done", "terminated"].includes(state.status));
    $("#new-topic").hidden = !(live && state.canStart);
  }
  function renderCost() {
    // Runs on a Claude subscription (the Claude Code plugin) have no budget: hide the meter.
    $("#cost").hidden = !!(state.session && state.session.budget_usd == null);
    $("#cost-spent").textContent = money(state.spent);
    $("#cost-cap").textContent = money(state.cap);
    const pct = state.cap ? Math.min(100, (state.spent / state.cap) * 100) : 0;
    const bar = $("#cost-bar");
    bar.style.width = pct + "%";
    bar.classList.toggle("warn", pct >= 75 && pct < 95);
    bar.classList.toggle("over", pct >= 95);
  }
  function renderTop() {
    const s = state.session;
    $("#topic").textContent = s ? s.topic : state.mode === "live" ? "No topic yet" : "Loading…";
    $("#topic").title = s ? s.topic : "";
    document.title = s ? `Agent Council – ${plain(s.topic, 50)}` : "Agent Council";
    const link = $("#console-link");
    link.hidden = !(s && s.console_url);
    if (s && s.console_url) link.href = s.console_url;
    const badge = $("#mode-badge");
    badge.hidden = state.mode === "live";
    badge.textContent = state.mode.toUpperCase();
    $("#replay-controls").hidden = state.mode === "live";
    renderPhases(); renderStatus(); renderCost(); renderWhiteboard(); renderGateSign();
  }

  // ------------------------------------------------------------------ feeds
  const feeds = { discussion: null, activity: null };
  function visible(node) {
    const f = state.filter;
    if (f === "all") return true;
    const who = (node.dataset.agents || "").split(" ");
    return who.includes("*") || who.includes(f);
  }
  function append(feedName, node) {
    const feed = feeds[feedName];
    const near = feed.scrollHeight - feed.scrollTop - feed.clientHeight < 90;
    node.hidden = !visible(node);
    feed.append(node);
    if (feedName === "activity" && feed.childElementCount > 800) feed.firstElementChild.remove();
    if (!state.live) return;
    if (near) feed.scrollTop = feed.scrollHeight;
    else if (feedName === currentTab()) $("#jump").hidden = false;
    if (feedName === "discussion") updateCounts();
  }
  function head(parts, ts) {
    const h = el("div", { class: "head" });
    for (const p of parts) h.append(p);
    h.append(el("span", { class: "time" }, fmtTime(ts)));
    return h;
  }
  function who(key) { return el("span", { class: "who" }, `${emojiOf(key)} ${displayName(key)}`); }
  function entry({ cls, agents, from, to, label, text, ts, color, clampLong = true, extra }) {
    const node = el("div", { class: `entry ${cls}`, "data-agents": agents.join(" ") });
    const parts = [];
    if (from) parts.push(who(from));
    if (to) parts.push(el("span", {}, "→"), who(to));
    if (label) parts.push(el("span", {}, label));
    node.append(head(parts, ts));
    const card = el("div", { class: "card", style: `--c:${color || colorOf(from)}` });
    card.append(mdNode(text));
    if (extra) card.append(extra);
    node.append(card);
    if (clampLong && String(text || "").length > 420) {
      node.classList.add("clamp");
      const more = el("button", { class: "more", type: "button" }, "Show more");
      more.addEventListener("click", () => {
        node.classList.toggle("clamp");
        more.textContent = node.classList.contains("clamp") ? "Show more" : "Show less";
      });
      node.append(more);
    }
    append("discussion", node);
    return node;
  }
  function systemLine(text, ts, cls = "", agents = ["*"]) {
    const node = el("div", { class: `entry system ${cls}`, "data-agents": agents.join(" ") }, text);
    node.title = fmtTime(ts);
    append("discussion", node);
  }
  function divider(text, cls = "") {
    append("discussion", el("div", { class: `divider ${cls}`, "data-agents": "*" }, text));
  }
  function activityRow(agentKey, icon, text, ts) {
    const node = el("div", { class: "act", "data-agents": agentKey || "*" });
    node.append(el("span", { class: "time" }, fmtTime(ts)),
      el("span", {}, icon || "•"));
    const body = el("span");
    if (agentKey && agentKey !== "*") body.append(el("span", { class: "who" }, displayName(agentKey) + " "));
    body.append(document.createTextNode(text || ""));
    node.append(body);
    append("activity", node);
  }
  function updateCounts() {
    const n = feeds.discussion.querySelectorAll(".entry:not(.system)").length;
    $("#count-discussion").textContent = n ? `(${n})` : "";
    $("#count-files").textContent = state.outputs.length ? `(${state.outputs.length})` : "";
  }
  function applyFilter() {
    for (const f of Object.values(feeds)) for (const n of f.children) n.hidden = !visible(n);
    for (const c of $("#chips").children) c.setAttribute("aria-pressed", String(c.dataset.key === state.filter));
  }
  function addChip(key) {
    const chips = $("#chips");
    if (chips.querySelector(`[data-key="${CSS.escape(key)}"]`)) return;
    const label = key === "all" ? "All" : `${emojiOf(key)} ${displayName(key)}`;
    const b = el("button", { class: "chip", type: "button", "data-key": key, "aria-pressed": String(state.filter === key) }, label);
    b.addEventListener("click", () => { state.filter = key; applyFilter(); });
    const you = chips.querySelector('[data-key="you"]');
    if (you && key !== "you") chips.insertBefore(b, you); else chips.append(b);
  }
  function currentTab() {
    const t = document.querySelector('.tabs [aria-selected="true"]');
    return t ? t.dataset.tab : "discussion";
  }

  // files ------------------------------------------------------------------
  function renderFiles() {
    const box = $("#files");
    box.replaceChildren();
    if (!state.outputs.length) {
      box.append(el("p", { class: "empty" }, "The team's written deliverables appear here when the topic is done."));
      return;
    }
    const sorted = [...state.outputs].sort((a, b) => (a.name === "dossier.md" ? -1 : b.name === "dossier.md" ? 1 : a.name.localeCompare(b.name)));
    for (const f of sorted) {
      const b = el("button", { class: "file", type: "button", "data-file": f.name }, `📄 ${f.name}`);
      b.addEventListener("click", () => showFile(f));
      box.append(b);
    }
    if (state.mode === "live" && state.outputDir) box.append(el("p", { class: "empty" }, `Saved on your computer in ${state.outputDir}`));
    box.append(el("div", { class: "viewer", id: "file-viewer" }));
    showFile(sorted[0]);
    updateCounts();
  }
  async function showFile(f) {
    const v = $("#file-viewer");
    if (!v) return;
    v.replaceChildren(el("p", { class: "empty" }, "Loading…"));
    let text = f.content;
    if (text == null && f.url) {
      try {
        const r = await fetch(f.url);
        text = r.ok ? await r.text() : `Couldn't load ${f.name} (${r.status}).`;
      } catch (err) { text = `Couldn't load ${f.name}.`; }
    }
    v.replaceChildren();
    const h = el("div", { class: "head" }, f.name);
    if (f.url) { const a = el("a", { href: f.url, target: "_blank", rel: "noopener" }, " open ↗"); h.append(a); }
    v.append(h);
    if (/\.(md|markdown)$/i.test(f.name)) v.append(mdNode(text || ""));
    else v.append(el("pre", { class: "raw" }, text || ""));
  }

  // agent card -------------------------------------------------------------
  function openCard(key) {
    state.cardFor = state.cardFor === key ? null : key;
    for (const a of state.agents.values()) a.el.classList.toggle("selected", a.key === state.cardFor);
    renderCard();
  }
  function renderCard() {
    const card = $("#agent-card");
    const a = state.agents.get(state.cardFor);
    if (!a) { card.hidden = true; return; }
    card.hidden = false;
    card.replaceChildren();
    card.style.setProperty("--c", a.color);
    const hd = el("header");
    hd.append(el("div", { class: "big" }, a.emoji));
    const t = el("div");
    t.append(el("h3", {}, a.name), el("div", { class: "role" }, a.role));
    const close = el("button", { class: "close ghost", type: "button", "aria-label": "Close" }, "✕");
    close.addEventListener("click", () => openCard(a.key));
    hd.append(t, close);
    card.append(hd);
    card.append(el("div", { class: "now-doing" }, `${LOC_LABEL[a.loc] || ""}${a.status ? " · " + a.status : ""}`));
    if (a.lastTask) {
      card.append(el("strong", {}, "Current task"));
      card.append(el("p", { class: "role" }, plain(a.lastTask, 260)));
    }
    if (a.log.length) {
      card.append(el("strong", {}, "Recent actions"));
      const ol = el("ol");
      for (const item of a.log.slice(-10).reverse()) ol.append(el("li", {}, `${fmtTime(item.ts)} ${item.icon} ${plain(item.text, 90)}`));
      card.append(ol);
    }
    if (a.key !== "qa") {
      const filter = el("button", { type: "button" }, `Show only ${a.name}'s messages`);
      filter.style.marginTop = "10px";
      filter.addEventListener("click", () => { state.filter = a.key; applyFilter(); });
      card.append(filter);
    }
  }

  // ------------------------------------------------------------------ modals
  function openModal(id) {
    const d = document.getElementById(id);
    if (d && !d.open) d.showModal();
  }
  function closeModal(id) {
    const d = document.getElementById(id);
    if (d && d.open) d.close();
  }
  function fillGate() {
    const g = state.gate;
    if (!g) return;
    $("#gate-meta").textContent = `Phase: ${PHASE_LABEL[g.phase] || g.phase || "–"} · Team: ${String(g.consensus_status || "").replace(/_/g, " ") || "–"}`;
    $("#gate-summary").replaceChildren(mdNode(g.decision_summary));
    const ul = $("#gate-options");
    ul.replaceChildren();
    for (const o of g.options || []) ul.append(el("li", {}, o));
    if (!(g.options || []).length) ul.append(el("li", {}, "(no options listed)"));
    $("#gate-rec").textContent = g.team_recommendation || "–";
    $("#gate-why").textContent = g.why_human_needed || "–";
    $("#gate-feedback").value = "";
  }
  function fillApproval() {
    const ap = state.approval;
    if (!ap) return;
    $("#approval-text").textContent = `${emojiOf(ap.agent)} ${displayName(ap.agent)} wants to: ${ap.summary || ap.tool}`;
    $("#approval-input").textContent = JSON.stringify(ap.input || {}, null, 2);
    $("#approval-reason").value = "";
  }

  // ------------------------------------------------------------------ event handling
  function handle(e) {
    const ts = e.ts;
    switch (e.kind) {
      case "reset": resetAll(); break;

      case "session": {
        state.session = e;
        if (e.budget_usd != null) state.cap = e.budget_usd;
        const sm = state.agents.get("scrum_master");
        sm.joined = true;
        divider(`New topic`);
        entry({ cls: "system-topic", agents: ["*"], from: "you", label: "set the topic", text: e.topic, ts, color: "var(--accent)", clampLong: false });
        if (e.autonomous) systemLine("Autonomous run: phase gates are answered automatically and flagged in the dossier.", ts);
        if (e.continuing) systemLine("Building on an earlier run: the team will review its dossier first.", ts);
        renderTop();
        relayout();
        break;
      }

      case "status": {
        state.status = e.state;
        renderStatus(); renderPhases();
        if (e.state === "budget_reached") {
          systemLine("💸 The budget cap was reached. Raise it to let the team continue.", ts, "error");
          $("#budget-current").textContent = money(state.cap);
          $("#budget-new").value = String(Math.ceil(state.cap * 1.5));
          if (state.live && state.mode === "live") openModal("budget-modal");
        } else if (e.state === "retries_exhausted") systemLine("⚠️ The team hit repeated errors. Send a message to nudge them.", ts, "error");
        else if (e.state === "done") { systemLine("✅ Topic finished. Type a follow-up to keep building on it.", ts); toast("✅ The team finished the topic"); }
        else if (e.state === "terminated") systemLine("The session ended.", ts);
        relayout();
        break;
      }

      case "board": {
        state.board = { phase: e.phase, round: e.round, mode: e.mode, headline: e.headline || "", participants: e.participants || [] };
        if (e.phase !== state.lastPhase) { divider(PHASE_LABEL[e.phase] || e.phase); state.lastPhase = e.phase; }
        const rk = `${e.phase}|${e.round}|${e.mode}`;
        if (rk !== state.lastRoundKey) {
          divider(`${MODE_LABEL[e.mode] || e.mode}${e.round ? " · Round " + e.round : ""}${e.headline ? " — " + e.headline : ""}`, "round");
          state.lastRoundKey = rk;
        }
        activityRow("scrum_master", "📌", `Board: ${PHASE_LABEL[e.phase] || e.phase} · ${e.mode} · ${e.headline || ""}`, ts);
        renderPhases(); renderWhiteboard();
        relayout();
        break;
      }

      case "agent_joined": {
        const a = ensureAgent(e.agent, e.name);
        if (!a) break;
        a.joined = true;
        if (e.name && a.guest) a.name = e.name;
        systemLine(`${a.emoji} ${a.name} joined the room`, ts, "", [a.key]);
        activityRow(a.key, "🚪", "Joined the room", ts);
        setStatus(a, "👋 Just arrived");
        relayout();
        break;
      }

      case "task_sent": {
        const to = ensureAgent(e.to);
        const sm = state.agents.get("scrum_master");
        if (to) { to.pendingTask = true; to.lastTask = e.text; setStatus(to, "📥 New task"); logFor(to, "📥", "Task: " + plain(e.text, 80), ts); }
        entry({ cls: "task", agents: ["scrum_master", e.to], from: "scrum_master", to: e.to, text: e.text, ts });
        say(sm, `@${displayName(e.to)}: ${plain(e.text, 100)}`, 4000);
        plane(sm, to, "✉️");
        relayout();
        break;
      }

      case "report": {
        const from = ensureAgent(e.from);
        const sm = state.agents.get("scrum_master");
        if (from) { from.pendingTask = false; setStatus(from, "📨 Reported back"); logFor(from, "📨", plain(e.text, 80), ts); }
        entry({ cls: "report", agents: [e.from, "scrum_master"], from: e.from, to: "scrum_master", text: e.text, ts });
        say(from, e.text);
        plane(from, sm, "📨");
        relayout();
        break;
      }

      case "sm_message": {
        const sm = state.agents.get("scrum_master");
        sm.joined = true;
        entry({ cls: "sm", agents: ["scrum_master"], from: "scrum_master", label: "to everyone", text: e.text, ts });
        say(sm, e.text, 7000);
        if (/^\s*✅|^\s*\**decided\b|✅\s*\**decided/i.test(e.text)) { state.decision = e.text.replace(/^\s*✅\s*/, ""); renderWhiteboard(); }
        logFor(sm, "💬", plain(e.text, 80), ts);
        relayout();
        break;
      }

      case "agent_note": {
        const a = ensureAgent(e.agent);
        entry({ cls: "note", agents: [e.agent], from: e.agent, label: "(thinking out loud)", text: e.text, ts });
        if (a) say(a, e.text, 4000);
        break;
      }

      case "activity": {
        const a = ensureAgent(e.agent);
        activityRow(e.agent, e.icon, e.text, ts);
        if (!a) break;
        a.joined = a.joined || a.key === "scrum_master";
        setStatus(a, `${e.icon || ""} ${e.text || ""}`.trim());
        logFor(a, e.icon || "•", e.text || "", ts);
        if (e.whiteboard && a.key === "scrum_master") {
          a.whiteboardUntil = (ts ? ts * 1000 : Date.now()) + 4500 / speedFactor();
        }
        relayout();
        break;
      }

      case "thread_status": {
        const a = ensureAgent(e.agent);
        if (!a) break;
        a.threadStatus = e.status;
        if (e.status === "idle" || e.status === "terminated") a.pendingTask = false;
        if (e.status === "terminated") { a.joined = false; systemLine(`${a.emoji} ${a.name} left the room`, ts, "", [a.key]); }
        relayout();
        break;
      }

      case "gate_request": {
        state.gate = e;
        const sm = state.agents.get("scrum_master");
        const btn = el("button", { type: "button", class: "primary", style: "margin-top:8px" }, "Answer");
        btn.addEventListener("click", () => { if (state.gate && state.gate.id === e.id) { fillGate(); openModal("gate-modal"); } });
        btn.dataset.gate = e.id;
        entry({ cls: "gate", agents: ["scrum_master", "you"], from: "scrum_master", to: "you", label: "📞 needs your decision",
          text: `**${e.decision_summary || ""}**\n\n${(e.options || []).map((o) => "- " + o).join("\n")}\n\n*Team recommends:* ${e.team_recommendation || "–"}\n\n*Why you:* ${e.why_human_needed || "–"}`,
          ts, color: "var(--warn)", clampLong: false, extra: btn });
        say(sm, "📞 Calling the stakeholder…", 5000);
        renderGateSign();
        relayout();
        if (state.live) { fillGate(); openModal("gate-modal"); toast("📞 The team needs your decision"); }
        break;
      }

      case "gate_resolved": {
        if (state.gate && state.gate.id === e.id) { state.gate = null; closeModal("gate-modal"); }
        document.querySelectorAll(`[data-gate="${CSS.escape(e.id || "")}"]`).forEach((b) => { b.disabled = true; b.textContent = "Answered"; });
        const byWho = e.by === "auto" ? "Answered automatically" : "You answered";
        entry({ cls: "human", agents: ["you", "scrum_master"], from: e.by === "auto" ? null : "you", label: byWho, text: e.answer, ts, color: "var(--accent)" });
        state.decision = `Stakeholder: ${plain(e.answer, 40)}`;
        renderWhiteboard(); renderGateSign();
        relayout();
        break;
      }

      case "approval_request": {
        state.approval = e;
        entry({ cls: "gate", agents: [e.agent, "you"], from: e.agent, to: "you", label: "asks permission", text: e.summary || e.tool, ts, color: "var(--warn)" });
        if (state.live) { fillApproval(); openModal("approval-modal"); }
        break;
      }

      case "approval_resolved": {
        if (state.approval && state.approval.id === e.id) { state.approval = null; closeModal("approval-modal"); }
        systemLine(`${e.allow ? "✅ Allowed" : "🚫 Denied"}${e.by === "auto" ? " automatically" : " by you"}`, ts);
        break;
      }

      case "custom_tool":
        systemLine(`An unknown tool (${e.name}) was called and answered with an error.`, ts, "error");
        break;

      case "grader": {
        const qa = state.agents.get("qa");
        if (e.stage === "start") {
          state.qaSeq++;
          qa.joined = true;
          setStatus(qa, `🔍 Grading the dossier (pass ${Number(e.iteration || 0) + 1})`);
          systemLine(`🧪 The QA inspector is grading the dossier (pass ${Number(e.iteration || 0) + 1})…`, ts, "", ["qa", "scrum_master"]);
        } else {
          const ok = e.result === "satisfied";
          const label = ok ? "✅ Satisfied" : e.result === "needs_revision" ? "🔁 Needs revision" : `⚠️ ${String(e.result || "").replace(/_/g, " ")}`;
          setStatus(qa, label);
          say(qa, `${label}${e.explanation ? ": " + e.explanation : ""}`, 6000);
          entry({ cls: "grader", agents: ["qa", "scrum_master"], from: "qa", label, text: e.explanation || label, ts, color: "#84cc16" });
          logFor(qa, ok ? "✅" : "🔁", e.explanation || label, ts);
          if (!state.live) qa.joined = false;
          else {
            const seq = state.qaSeq;
            setTimeout(() => { if (state.qaSeq === seq) { qa.joined = false; relayout(); } }, 6500 / speedFactor());
          }
        }
        relayout();
        break;
      }

      case "workflow": {
        if (e.event === "created") {
          state.wf = { id: e.run_id, name: e.name, phase: "", threads: 0, active: 0, ended: false };
          systemLine(`⚡ Parallel research run started: ${e.description || e.name || ""}`, ts, "", ["researcher", "scrum_master"]);
          activityRow("researcher", "⚡", `Started a parallel run (${e.name || "workflow"})`, ts);
        } else if (state.wf && state.wf.id === e.run_id) {
          if (e.event === "phase") state.wf.phase = e.phase_name;
          if (e.event === "thread" || e.event === "thread_done") { state.wf.threads = e.threads; state.wf.active = e.active; }
          if (e.event === "ended") {
            state.wf.ended = true; state.wf.result = e.result; state.wf.active = 0;
            systemLine(`⚡ Parallel research run ${e.result || "ended"}.`, ts, "", ["researcher", "scrum_master"]);
            const id = e.run_id;
            const clear = () => { if (state.wf && state.wf.id === id) { state.wf = null; renderWorkflow(); } };
            if (state.live) setTimeout(clear, 4000 / speedFactor()); else clear();
          }
          if (e.event === "error") systemLine(`⚡ Parallel run error: ${e.message || ""}`, ts, "error");
        }
        renderWorkflow();
        break;
      }

      case "cost":
        if (e.list_cost_usd != null) state.spent = e.list_cost_usd;
        if (e.budget_usd != null) state.cap = e.budget_usd;
        renderCost();
        break;

      case "human_message": {
        entry({ cls: "human", agents: ["you"], from: "you", label: e.queued ? "(queued until the team is free)" : "", text: e.text, ts, color: "var(--accent)" });
        say(state.agents.get("scrum_master"), "📩 Message from our stakeholder", 3000);
        break;
      }

      case "outputs":
        state.outputs = e.files || [];
        state.outputDir = e.dir;
        renderFiles();
        systemLine(`📁 ${state.outputs.length} files ready – see the Files tab.`, ts);
        toast("📁 The dossier is ready");
        break;

      case "notice":
        activityRow("*", "ℹ️", e.text, ts);
        toast(e.text);
        break;

      case "error":
        systemLine(`⚠️ ${e.message}`, ts, "error");
        activityRow("*", "⚠️", e.message, ts);
        toast(e.message, "error");
        break;

      default:
        break;
    }
  }

  // ------------------------------------------------------------------ reset / init
  function resetAll() {
    for (const a of state.agents.values()) { clearTimeout(a.walkTimer); clearTimeout(a.bubbleTimer); }
    clearTimeout(relayout.timer);
    state.agents = new Map();
    $("#sprites").replaceChildren();
    $("#fx").replaceChildren();
    Object.assign(state, { session: null, board: null, gate: null, approval: null, status: "idle", spent: 0,
      cap: (state.defaults && state.defaults.budget_usd) || 10, decision: "", guestCount: 0, outputs: [], outputDir: null,
      wf: null, cardFor: null, lastPhase: null, lastRoundKey: null, filter: "all" });
    for (const r of L.ROSTER) createAgent(r);
    createAgent(L.QA);
    feeds.discussion.replaceChildren();
    feeds.activity.replaceChildren();
    $("#chips").replaceChildren();
    addChip("all");
    for (const r of L.ROSTER) addChip(r.key);
    addChip("you");
    renderFiles(); renderWorkflow(); renderTop(); renderCard(); updateCounts();
    closeModal("gate-modal"); closeModal("approval-modal"); closeModal("budget-modal");
  }

  function fit() {
    const wrap = $("#stage-wrap");
    const narrow = window.matchMedia("(max-width: 900px)").matches;
    const w = wrap.clientWidth;
    let s;
    if (narrow) {
      s = w / L.STAGE.w;
      wrap.style.height = `${Math.round(L.STAGE.h * s)}px`;
    } else {
      wrap.style.height = "";
      s = Math.min(w / L.STAGE.w, wrap.clientHeight / L.STAGE.h);
    }
    const ox = Math.max(0, (w - L.STAGE.w * s) / 2);
    const oy = narrow ? 0 : Math.min(16, Math.max(0, (wrap.clientHeight - L.STAGE.h * s) / 2));
    $("#stage").style.transform = `translate(${ox}px, ${oy}px) scale(${s})`;
    document.documentElement.style.setProperty("--inv", String(Math.min(1.5, Math.max(1, 0.6 / s))));
    state.compact = s < 0.6;
    for (const a of state.agents.values()) a.el.classList.toggle("compact", state.compact);
  }

  // ------------------------------------------------------------------ socket
  let ws = null, retry = 0;
  const waiting = [];
  function connect() {
    ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
    ws.onopen = () => { retry = 0; };
    ws.onmessage = (m) => {
      let msg;
      try { msg = JSON.parse(m.data); } catch { return; }
      if (typeof msg.can_start === "boolean") state.canStart = msg.can_start;
      if (msg.type === "hello") {
        state.mode = msg.mode || "live";
        state.defaults = msg.defaults || state.defaults;
        state.live = false;
        resetAll();
        for (const e of msg.history || []) {
          try { handle(e); } catch (err) { console.warn("Skipped a history event", e, err); }
        }
        state.live = true;
        relayout(true);
        for (const f of Object.values(feeds)) f.scrollTop = f.scrollHeight;
        renderTop();
        updateCounts();
        if (state.gate) { fillGate(); openModal("gate-modal"); }
        else if (state.approval) { fillApproval(); openModal("approval-modal"); }
        if (state.mode === "live" && state.canStart && !state.session) openStart();
      } else if (msg.type === "event") {
        handle(msg.event);
        renderStatus();
      } else if (msg.type === "result") {
        const resolve = waiting.shift();
        if (resolve) resolve(msg.result || {});
        if (msg.result && msg.result.ok === false && msg.result.error) toast(msg.result.error, "error");
        renderStatus();
      }
    };
    ws.onclose = () => {
      while (waiting.length) waiting.shift()({ ok: false, error: "disconnected" });
      state.status = state.status === "done" ? "done" : "disconnected";
      renderStatus();
      setTimeout(connect, Math.min(8000, 500 * 2 ** retry++));
    };
  }
  function send(cmd) {
    return new Promise((resolve) => {
      if (!ws || ws.readyState !== WebSocket.OPEN) { toast("Not connected to the office app.", "error"); resolve({ ok: false }); return; }
      waiting.push(resolve);
      ws.send(JSON.stringify(cmd));
    });
  }

  // ------------------------------------------------------------------ UI wiring
  async function openStart() {
    $("#start-budget").value = String((state.defaults && state.defaults.budget_usd) || 10);
    $("#start-autonomous").checked = !!(state.defaults && state.defaults.autonomous);
    openModal("start-modal");
    const res = await send({ cmd: "list_runs" });
    const sel = $("#start-continue");
    sel.replaceChildren(el("option", { value: "" }, "— New topic —"));
    for (const r of (res && res.runs) || []) {
      if (!r.has_dossier) continue;
      sel.append(el("option", { value: r.name }, `${r.name} – ${plain(r.topic || "", 50)}`));
    }
  }

  function wire() {
    feeds.discussion = $("#discussion");
    feeds.activity = $("#activity");
    buildFloor();

    document.querySelectorAll(".tabs [role=tab]").forEach((b) => b.addEventListener("click", () => {
      document.querySelectorAll(".tabs [role=tab]").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
      for (const name of ["discussion", "activity", "files"]) $("#" + name).hidden = name !== b.dataset.tab;
      $("#chips").hidden = b.dataset.tab === "files";
      $("#jump").hidden = true;
      const f = $("#" + b.dataset.tab);
      f.scrollTop = f.scrollHeight;
    }));
    for (const name of ["discussion", "activity"]) {
      $("#" + name).addEventListener("scroll", (ev) => {
        const f = ev.currentTarget;
        if (f.scrollHeight - f.scrollTop - f.clientHeight < 60) $("#jump").hidden = true;
      });
    }
    $("#jump").addEventListener("click", () => { const f = $("#" + currentTab()); f.scrollTop = f.scrollHeight; $("#jump").hidden = true; });

    const chatText = $("#chat-text");
    $("#chat").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const text = chatText.value.trim();
      if (!text) return;
      chatText.value = "";
      chatText.style.height = "";
      await send({ cmd: "chat", text });
    });
    chatText.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); $("#chat").requestSubmit(); }
    });
    chatText.addEventListener("input", () => { chatText.style.height = ""; chatText.style.height = Math.min(120, chatText.scrollHeight) + "px"; });

    $("#gate-form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const decision = ev.submitter ? ev.submitter.value : "later";
      const feedback = $("#gate-feedback").value.trim();
      if (decision === "later" || !state.gate) { closeModal("gate-modal"); return; }
      if (decision === "feedback" && !feedback) { $("#gate-feedback").focus(); $("#gate-feedback").placeholder = "Type your feedback first"; return; }
      const id = state.gate.id;
      closeModal("gate-modal");
      await send({ cmd: "gate_answer", id, decision, feedback });
    });
    $("#approval-form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!state.approval) { closeModal("approval-modal"); return; }
      const allow = ev.submitter && ev.submitter.value === "allow";
      const reason = $("#approval-reason").value.trim();
      const id = state.approval.id;
      closeModal("approval-modal");
      await send({ cmd: "tool_confirm", id, allow, reason: reason || undefined });
    });
    $("#budget-form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      closeModal("budget-modal");
      if (ev.submitter && ev.submitter.value === "raise") await send({ cmd: "raise_budget", dollars: Number($("#budget-new").value) });
    });
    $("#start-form").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      if (!ev.submitter || ev.submitter.value !== "start") { closeModal("start-modal"); return; }
      const topic = $("#start-topic").value.trim();
      if (!topic) { $("#start-topic").focus(); return; }
      closeModal("start-modal");
      const res = await send({ cmd: "start", topic, budget_usd: Number($("#start-budget").value) || 10,
        autonomous: $("#start-autonomous").checked, continue_run: $("#start-continue").value || null });
      if (res && res.ok === false) openModal("start-modal");
    });

    $("#answer-gate").addEventListener("click", () => { fillGate(); openModal("gate-modal"); });
    $("#new-topic").addEventListener("click", openStart);
    $("#stop").addEventListener("click", () => {
      if (window.confirm("Ask the team to stop what they're doing? You can then send them new instructions.")) send({ cmd: "interrupt" });
    });
    $("#speed").addEventListener("change", (ev) => { state.speed = Number(ev.target.value); send({ cmd: "speed", value: state.speed }); });
    $("#pause").addEventListener("click", () => {
      state.paused = !state.paused;
      $("#pause").textContent = state.paused ? "▶" : "⏸";
      send({ cmd: "pause", value: state.paused });
    });
    $("#restart").addEventListener("click", () => { state.paused = false; $("#pause").textContent = "⏸"; send({ cmd: "restart" }); });
    document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && state.cardFor) openCard(state.cardFor); });

    new ResizeObserver(() => requestAnimationFrame(fit)).observe($("#stage-wrap"));
    window.addEventListener("resize", fit);
    resetAll();
    fit();
    connect();
  }

  window.__office = { state, relayout, handle };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire);
  else wire();
})();
