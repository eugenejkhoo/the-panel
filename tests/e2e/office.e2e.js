/* End-to-end check of the office against the scripted demo (no API calls).

   Run:  node tests/e2e/office.e2e.js [screenshot-dir]
         E2E_URL=http://127.0.0.1:8800/ node tests/e2e/office.e2e.js   # test an already-served page instead,
         such as the static build from scripts/build_static_demo.py
   Needs Node 18+, the `playwright` package and a Chromium it can launch
   (npm install --no-save playwright && npx playwright install chromium). */
const { spawn } = require("node:child_process");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { chromium, devices } = require("playwright");

const ROOT = path.resolve(__dirname, "..", "..");
const PORT = Number(process.env.E2E_PORT || 8799);
const STATIC = Boolean(process.env.E2E_URL); // the server-free build plays its own story in each page
const URL = process.env.E2E_URL || `http://127.0.0.1:${PORT}/`;
const SHOTS = process.argv[2] ? path.resolve(process.argv[2]) : null;
const PYTHON = process.env.PYTHON || "python3";

async function waitForServer(ms = 15000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    try { if ((await fetch(URL)).ok) return; } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error("The demo server did not start");
}

const step = (name) => console.log(`• ${name}`);

async function centers(page, keys) {
  return page.$$eval(".avatar", (els, ks) => els.filter((e) => ks.includes(e.dataset.agent)).map((e) => {
    const r = e.querySelector(".body").getBoundingClientRect();
    return { key: e.dataset.agent, loc: e.dataset.loc, x: r.x + r.width / 2, y: r.y + r.height / 2 };
  }), keys);
}

async function settle(page, keys, loc) {
  await page.waitForFunction(([ks, l]) => ks.every((k) => {
    const e = document.querySelector(`.avatar[data-agent="${k}"]`);
    return e && e.dataset.loc === l && e.dataset.arrived === "true";
  }), [keys, loc], { timeout: 20000 });
  await page.waitForTimeout(150);
}

async function main() {
  if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
  const server = STATIC ? null : spawn(PYTHON, ["run.py", "--demo", "--no-browser", "--port", String(PORT)], { cwd: ROOT, stdio: "inherit" });
  const errors = [];
  let browser;
  try {
    await waitForServer();
    browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: SHOTS ? 2 : 1 });
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", (e) => errors.push(String(e)));
    await page.goto(URL);
    await page.selectOption("#speed", "4");

    step("standup: every participant walks to the meeting table");
    await page.waitForFunction(() => window.__office.state.board && window.__office.state.board.mode === "standup", null, { timeout: 30000 });
    await page.click("#pause");
    const standup = await page.evaluate(() => window.__office.state.board.participants);
    assert.ok(standup.length >= 4, "standup has participants");
    await settle(page, [...standup, "scrum_master"], "seat");
    const table = await page.locator("#meeting-table").boundingBox();
    const pad = 60 * (table.width / 300); // seats sit just outside the table's edge
    for (const c of await centers(page, [...standup, "scrum_master"])) {
      assert.ok(c.x > table.x - pad && c.x < table.x + table.width + pad && c.y > table.y - pad && c.y < table.y + table.height + pad,
        `${c.key} should be at the table, is at ${Math.round(c.x)},${Math.round(c.y)}`);
    }
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, "1-standup.png") });
    await page.click("#pause");

    step("heads-down: agents with a task go to their desks");
    await page.waitForFunction(() => {
      const s = window.__office.state;
      return s.board && s.board.mode === "heads_down" && ["strategist", "critic", "operator", "tech_advisor"].every((k) => s.agents.get(k).pendingTask);
    }, null, { timeout: 30000 });
    await page.click("#pause");
    const workers = ["strategist", "critic", "operator", "tech_advisor"];
    await settle(page, workers, "desk");
    for (const c of await centers(page, workers)) {
      const desk = await page.locator(`[data-desk="${c.key}"]`).boundingBox();
      const near = c.x > desk.x - 80 && c.x < desk.x + desk.width + 80 && c.y > desk.y - 50 && c.y < desk.y + desk.height + 50;
      assert.ok(near, `${c.key} should be at their desk`);
    }
    const idle = await page.$eval('.avatar[data-agent="product_leader"]', (e) => e.dataset.loc);
    assert.equal(idle, "lounge", "an agent with no task waits in the lounge");
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, "2-heads-down.png") });
    await page.click("#pause");

    step("the conversation renders as Markdown");
    await page.waitForSelector("#discussion .entry.report strong");
    assert.ok(await page.locator("#discussion .entry.task").count() > 0);

    step("agent text is sanitised");
    await page.fill("#chat-text", '<img src=x onerror="window.__xss=1"><script>window.__xss=2</script>**bold move** <a href="javascript:alert(1)">x</a>');
    await page.click("#chat button[type=submit]");
    const human = page.locator("#discussion .entry.human", { hasText: "bold move" }).last();
    await human.waitFor();
    assert.equal(await human.locator("script, img").count(), 0, "no script or img survives");
    assert.equal(await human.locator("strong").count(), 1, "Markdown still renders");
    const href = await human.locator("a").getAttribute("href").catch(() => null);
    assert.ok(!href || !href.startsWith("javascript:"), "javascript: links are stripped");
    await page.waitForTimeout(300);
    assert.equal(await page.evaluate(() => window.__xss), undefined, "no injected code ran");
    await page.locator("#discussion .entry.sm", { hasText: "demo reply" }).waitFor();

    step("phase gate: the modal opens and Approve answers it");
    await page.waitForSelector("#gate-modal[open]", { timeout: 60000 });
    assert.ok(await page.locator("#gate-options li").count() >= 2);
    assert.equal(await page.$eval('.avatar[data-agent="scrum_master"]', (e) => e.dataset.loc), "desk", "the Scrum Master takes the call at the desk");
    assert.ok(await page.locator("#phone.ringing").count() === 1, "the phone rings");
    await page.fill("#gate-feedback", "Go, but keep total spend under $3,500.");
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, "3-gate.png") });
    await page.click('#gate-form button[value="approve"]');
    await page.waitForFunction(() => !document.querySelector("#gate-modal").open);
    await page.locator("#discussion .entry.human", { hasText: "APPROVED: Go, but keep total spend" }).waitFor();
    assert.equal(await page.locator("#phone.ringing").count(), 0);

    step("grader, retro and the files tab");
    await page.waitForFunction(() => window.__office.state.status === "done", null, { timeout: 90000 });
    assert.ok(await page.locator("#discussion .entry.grader").count() >= 2, "both grader verdicts are shown");
    await page.click('.tabs [data-tab="files"]');
    await page.locator("#file-viewer h1", { hasText: "dossier" }).waitFor();
    assert.equal(await page.locator("#files .file").count(), 3);
    await settle(page, ["product_leader", "strategist", "researcher", "critic", "operator", "tech_advisor"], "lounge");
    await settle(page, ["scrum_master"], "desk");
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, "4-done-files.png") });

    step("agent card");
    await page.click('.tabs [data-tab="discussion"]');
    await page.click('.avatar[data-agent="critic"] .body');
    await page.locator("#agent-card h3", { hasText: "Critic" }).waitFor();
    await page.keyboard.press("Escape");

    step(STATIC ? "phone width: no sideways scrolling" : "phone width: no sideways scrolling, history replays instantly");
    const phone = await browser.newContext({ ...devices["iPhone 13"] });
    const mobile = await phone.newPage();
    mobile.on("console", (m) => { if (m.type() === "error") errors.push("phone: " + m.text()); });
    mobile.on("pageerror", (e) => errors.push("phone: " + String(e)));
    await mobile.goto(URL);
    if (STATIC) await mobile.waitForFunction(() => window.__office.state.board, null, { timeout: 30000 });
    else await mobile.waitForFunction(() => window.__office.state.status === "done");
    const overflow = await mobile.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert.ok(overflow <= 1, `page scrolls sideways by ${overflow}px`);
    if (SHOTS) await mobile.screenshot({ path: path.join(SHOTS, "5-phone.png"), fullPage: false });
    await phone.close();

    assert.deepEqual(errors, [], "no console errors");
    console.log("✅ office e2e passed");
  } finally {
    if (browser) await browser.close();
    if (server) server.kill();
  }
}

main().catch((err) => { console.error("❌", err.message); process.exitCode = 1; });
