// Unit tests for the office movement rules. Run: node --test "tests/js/*.test.js"
const test = require("node:test");
const assert = require("node:assert/strict");
const L = require("../../council/web/static/layout.js");

const agent = (key, extra = {}) => ({ key, joined: true, ...extra });
const NOW = 1_000_000;

test("an agent that hasn't joined waits outside the door", () => {
  assert.equal(L.targetFor({ key: "critic", joined: false }, { board: { mode: "standup" } }, NOW), "door");
});

test("standup participants sit at the table; others work or take a break", () => {
  const state = { board: { mode: "standup", participants: ["critic", "researcher"] } };
  assert.equal(L.targetFor(agent("critic"), state, NOW), "seat");
  assert.equal(L.targetFor(agent("operator", { pendingTask: true }), state, NOW), "desk");
  assert.equal(L.targetFor(agent("operator"), state, NOW), "lounge");
});

test("an empty participant list means everyone attends", () => {
  assert.equal(L.targetFor(agent("operator"), { board: { mode: "huddle", participants: [] } }, NOW), "seat");
});

test("heads-down: a task or a running thread sends the agent to the desk", () => {
  const state = { board: { mode: "heads_down", participants: ["critic"] } };
  assert.equal(L.targetFor(agent("critic", { pendingTask: true }), state, NOW), "desk");
  assert.equal(L.targetFor(agent("critic", { threadStatus: "running" }), state, NOW), "desk");
  assert.equal(L.targetFor(agent("critic", { threadStatus: "idle" }), state, NOW), "lounge");
});

test("with no board at all the office falls back to heads-down", () => {
  assert.equal(L.targetFor(agent("researcher", { pendingTask: true }), {}, NOW), "desk");
  assert.equal(L.targetFor(agent("researcher"), {}, NOW), "lounge");
});

test("the Scrum Master: phone during a gate, whiteboard while writing, head of the table in meetings", () => {
  const sm = agent("scrum_master");
  assert.equal(L.targetFor(sm, { board: { mode: "vote" }, gate: { id: "g" } }, NOW), "desk");
  assert.equal(L.targetFor({ ...sm, whiteboardUntil: NOW + 1000 }, { board: { mode: "vote" } }, NOW), "whiteboard");
  assert.equal(L.targetFor({ ...sm, whiteboardUntil: NOW - 1 }, { board: { mode: "vote" } }, NOW), "seat");
  assert.equal(L.targetFor(sm, { board: { mode: "heads_down" } }, NOW), "desk");
});

test("when the topic is done the meeting breaks up", () => {
  const state = { board: { mode: "retro", participants: [] }, status: "done" };
  assert.equal(L.targetFor(agent("critic"), state, NOW), "lounge");
  assert.equal(L.targetFor(agent("scrum_master"), state, NOW), "desk");
});

test("every roster member has a desk and a table seat", () => {
  for (const r of L.ROSTER) {
    assert.ok(L.DESKS[r.key], `${r.key} has a desk`);
    assert.ok(L.SEATS[r.key], `${r.key} has a seat`);
  }
});

test("seats are inside the table area and desks are inside the walls", () => {
  const t = L.ROOMS.table, W = L.ROOMS.walls;
  for (const [key, p] of Object.entries(L.SEATS)) {
    const nx = (p.x - t.cx) / (t.rx + 45), ny = (p.y - t.cy) / (t.ry + 45);
    assert.ok(nx * nx + ny * ny <= 1, `${key}'s seat is next to the table`);
  }
  for (const [key, d] of Object.entries(L.DESKS)) {
    assert.ok(d.seat.x > W.x && d.seat.x < W.x + W.w && d.seat.y > W.y && d.seat.y < W.y + W.h, `${key}'s seat is inside`);
  }
});

test("paths walk the aisles and never cut across the meeting table", () => {
  const t = L.ROOMS.table;
  const insideTable = (p) => ((p.x - t.cx) / t.rx) ** 2 + ((p.y - t.cy) / t.ry) ** 2 < 1;
  const spots = [...Object.values(L.SEATS), ...Object.values(L.DESKS).map((d) => d.seat), ...L.LOUNGE_SPOTS,
    L.WHITEBOARD_SPOT, L.DOOR_OUTSIDE];
  for (const a of spots) for (const b of spots) {
    const path = L.planPath(a, b);
    assert.deepEqual(path[0], a);
    assert.deepEqual(path[path.length - 1], b);
    for (let i = 1; i < path.length; i++) {
      const p = path[i - 1], q = path[i];
      for (let s = 0.1; s < 1; s += 0.1) {
        const m = { x: p.x + (q.x - p.x) * s, y: p.y + (q.y - p.y) * s };
        assert.ok(!insideTable(m), `path ${JSON.stringify(a)} → ${JSON.stringify(b)} crosses the table`);
      }
    }
  }
});
