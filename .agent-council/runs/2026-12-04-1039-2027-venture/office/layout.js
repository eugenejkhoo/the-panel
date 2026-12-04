/* Office geometry, the roster, path planning and the "where should this agent be?" rule.
   Pure functions only, so they can be unit-tested in Node. Logical stage size: 1000 x 680. */
(function (root) {
  "use strict";

  const STAGE = { w: 1000, h: 680 };

  const ROSTER = [
    { key: "scrum_master", name: "Scrum Master", emoji: "🧭", color: "#0ea5e9", role: "Facilitator" },
    { key: "product_leader", name: "Product Leader", emoji: "🚀", color: "#d946ef", role: "Vision & north star" },
    { key: "strategist", name: "Strategist", emoji: "💡", color: "#f59e0b", role: "Options & trade-offs" },
    { key: "researcher", name: "Researcher", emoji: "🔎", color: "#22c55e", role: "Evidence & sources" },
    { key: "critic", name: "Critic", emoji: "🛡️", color: "#ef4444", role: "Risks & pre-mortems" },
    { key: "operator", name: "Operator", emoji: "⚙️", color: "#3b82f6", role: "Execution & numbers" },
    { key: "tech_advisor", name: "Tech Advisor", emoji: "🛠️", color: "#14b8a6", role: "Engineering & feasibility" },
  ];
  const GUEST = { emoji: "🎓", color: "#a855f7", role: "Guest expert" };
  const QA = { key: "qa", name: "QA Inspector", emoji: "🧪", color: "#84cc16", role: "Grades the dossier" };

  // Furniture -------------------------------------------------------------
  const ROOMS = {
    corner: { x: 20, y: 20, w: 200, h: 150, label: "Product Leader", doorY: [48, 98] },
    project: { x: 780, y: 20, w: 200, h: 150, label: "Project room" },
    whiteboard: { x: 360, y: 20, w: 280, h: 68 },
    lounge: { x: 20, y: 540, w: 360, h: 92, label: "Coffee lounge" },
    table: { cx: 500, cy: 330, rx: 150, ry: 66 },
    door: { x: 470, w: 60, y: 640 },
    walls: { x: 10, y: 10, w: 980, h: 630 },
  };

  // Each desk, and the "seat" beside it where the avatar works.
  const DESKS = {
    product_leader: { x: 40, y: 50, seat: { x: 165, y: 72 } },
    strategist: { x: 30, y: 220, seat: { x: 165, y: 242 } },
    researcher: { x: 30, y: 320, seat: { x: 165, y: 342 } },
    critic: { x: 30, y: 420, seat: { x: 165, y: 442 } },
    operator: { x: 870, y: 220, seat: { x: 835, y: 242 } },
    tech_advisor: { x: 870, y: 320, seat: { x: 835, y: 342 } },
    scrum_master: { x: 870, y: 420, seat: { x: 835, y: 442 }, phone: true },
    guest: { x: 870, y: 520, seat: { x: 835, y: 542 }, hot: true },
  };
  const DESK_SIZE = { w: 100, h: 44 };

  // Meeting-table seats.
  const SEATS = {
    scrum_master: { x: 318, y: 330 },
    product_leader: { x: 682, y: 330 },
    strategist: { x: 400, y: 246 },
    researcher: { x: 500, y: 238 },
    critic: { x: 600, y: 246 },
    operator: { x: 400, y: 414 },
    tech_advisor: { x: 500, y: 422 },
  };
  const EXTRA_SEATS = [{ x: 600, y: 414 }, { x: 330, y: 262 }, { x: 670, y: 262 }, { x: 330, y: 398 }, { x: 670, y: 398 }];
  const LOUNGE_SPOTS = [
    { x: 60, y: 576 }, { x: 150, y: 576 }, { x: 240, y: 576 }, { x: 330, y: 576 },
    { x: 105, y: 612 }, { x: 195, y: 612 }, { x: 285, y: 612 },
  ];
  const WHITEBOARD_SPOT = { x: 470, y: 116 };
  const QA_SPOT = { x: 560, y: 116 };
  const DOOR_OUTSIDE = { x: 500, y: 668 };
  const DOOR_INSIDE = { x: 500, y: 600 };
  const PROJECT_SPOTS = (() => {
    const s = [];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 6; c++) s.push({ x: 806 + c * 30, y: 62 + r * 30 });
    return s;
  })();

  // Walkways the avatars follow (so they don't walk through desks).
  const LANES = { left: 255, right: 745, top: 192, bottom: 528 };

  function laneX(p) { return p.x <= 500 ? LANES.left : LANES.right; }

  function planPath(a, b) {
    const pts = [a];
    let start = a;
    if (a.y > 625) { pts.push(DOOR_INSIDE); start = DOOR_INSIDE; }
    const end = b.y > 625 ? DOOR_INSIDE : b;
    const close = Math.abs(start.x - end.x) + Math.abs(start.y - end.y) < 70;
    if (!close) {
      const la = laneX(start), lb = laneX(end);
      pts.push({ x: la, y: start.y });
      if (la === lb) {
        pts.push({ x: lb, y: end.y });
      } else {
        const cy = (start.y + end.y) / 2 < 330 ? LANES.top : LANES.bottom;
        pts.push({ x: la, y: cy }, { x: lb, y: cy }, { x: lb, y: end.y });
      }
    }
    pts.push(end);
    if (end !== b) pts.push(b);
    // drop consecutive duplicates
    return pts.filter((p, i) => i === 0 || Math.hypot(p.x - pts[i - 1].x, p.y - pts[i - 1].y) > 0.5);
  }

  const MEETING_MODES = ["standup", "huddle", "vote", "retro"];

  /* Decide where an agent should be. Returns a location key:
     "door" | "desk" | "seat" | "lounge" | "whiteboard". */
  function targetFor(agent, state, now) {
    if (!agent.joined) return "door";
    const board = state.board || {};
    // once the topic is done the meeting is over, whatever the last board said
    const meeting = MEETING_MODES.includes(board.mode) && state.status !== "done";
    const parts = board.participants || [];
    const participant = parts.length === 0 || parts.includes(agent.key);
    if (agent.key === "scrum_master") {
      if (state.gate) return "desk";
      if ((agent.whiteboardUntil || 0) > now) return "whiteboard";
      if (meeting) return "seat";
      return "desk";
    }
    if (meeting && participant) return "seat";
    if (agent.pendingTask || agent.threadStatus === "running") return "desk";
    return "lounge";
  }

  function pointFor(agent, loc, ctx) {
    switch (loc) {
      case "door": return DOOR_OUTSIDE;
      case "whiteboard": return WHITEBOARD_SPOT;
      case "desk":
        if (agent.guest) return guestDesk(ctx.guestIndex || 0);
        return (DESKS[agent.key] || DESKS.guest).seat;
      case "seat":
        if (SEATS[agent.key]) return SEATS[agent.key];
        return EXTRA_SEATS[(ctx.guestIndex || 0) % EXTRA_SEATS.length];
      case "lounge":
        return LOUNGE_SPOTS[(ctx.loungeIndex || 0) % LOUNGE_SPOTS.length];
      default: return DOOR_OUTSIDE;
    }
  }

  function guestDesk(i) {
    const s = DESKS.guest.seat;
    return { x: s.x - i * 46, y: s.y + (i % 2) * 8 };
  }

  const api = {
    STAGE, ROSTER, GUEST, QA, ROOMS, DESKS, DESK_SIZE, SEATS, EXTRA_SEATS, LOUNGE_SPOTS,
    WHITEBOARD_SPOT, QA_SPOT, DOOR_OUTSIDE, DOOR_INSIDE, PROJECT_SPOTS, LANES, MEETING_MODES,
    planPath, targetFor, pointFor,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.OfficeLayout = api;
})(typeof window !== "undefined" ? window : globalThis);
