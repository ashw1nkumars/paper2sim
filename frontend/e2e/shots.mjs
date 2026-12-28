// Drives the Vite dev server with every /api call stubbed and writes screenshots.
//   cd frontend && npm run dev            (in another shell)
//   PW_DIR=/path/with/playwright-core node e2e/shots.mjs <outDir> [baseUrl]
// Also asserts the behaviours that matter (stamp word, pipeline states, tabs, no horizontal scroll).
import { createRequire } from "node:module";
import { mkdirSync } from "node:fs";
import assert from "node:assert/strict";
import { jobs, allJobs, scene, reproductionMd, readFigure, figureFiles, NOW } from "./fixtures.mjs";

const require = createRequire((process.env.PW_DIR || process.cwd()) + "/");
const { chromium } = require("playwright-core");

const out = process.argv[2] || "shots";
const base = process.argv[3] || "http://localhost:5173";
mkdirSync(out, { recursive: true });

const SIZES = { desktop: { width: 1440, height: 900 }, mobile: { width: 390, height: 844 } };

async function stub(page, { offline = false, empty = false, slowSubmit = false } = {}) {
  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const p = url.pathname;
    if (offline) return route.abort("connectionrefused");
    if (p === "/api/jobs") return route.fulfill({ json: empty ? [] : jobs });
    if (p.endsWith("/reproduction.md")) {
      return route.fulfill({ body: reproductionMd, contentType: "text/markdown; charset=utf-8" });
    }
    const m = p.match(/^\/api\/jobs\/(.+)$/);
    if (m) {
      const job = allJobs.find((j) => j.id === m[1]);
      return job ? route.fulfill({ json: job }) : route.fulfill({ status: 404, json: { detail: "not found" } });
    }
    if (p === "/api/papers") {
      if (slowSubmit) await new Promise((r) => setTimeout(r, 4000));
      return route.fulfill({ json: { job_id: "sample-running" } });
    }
    const a = p.match(/^\/api\/artifacts\/(.+)$/);
    if (a) {
      if (a[1].endsWith("scene.resolved.json")) return route.fulfill({ json: scene });
      if (figureFiles[a[1]]) return route.fulfill(readFigure(a[1]));
    }
    return route.fulfill({ status: 404, json: {} });
  });
}

async function shot(browser, name, size, hash, { setup, after, opts, full = false } = {}) {
  const ctx = await browser.newContext({ viewport: SIZES[size], deviceScaleFactor: 1, colorScheme: "dark" });
  const page = await ctx.newPage();
  await page.clock.setFixedTime(new Date(NOW));
  await stub(page, opts);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(`${base}/${hash}`);
  await page.waitForTimeout(600);
  if (setup) await setup(page);
  await page.waitForTimeout(900);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  assert.ok(overflow <= 0, `${name} ${size}: horizontal overflow ${overflow}px`);
  if (after) await after(page);
  await page.screenshot({ path: `${out}/${name}-${size}.png`, fullPage: full || size === "mobile" });
  assert.deepEqual(errors, [], `${name} ${size}: page errors`);
  await ctx.close();
}

const browser = await chromium.launch();
for (const size of Object.keys(SIZES)) {
  await shot(browser, "start", size, "", {
    after: async (p) => assert.ok(await p.getByRole("button", { name: "Simulate" }).isVisible()),
  });
  await shot(browser, "result-supported", size, "#/job/rec-math-semicircle", {
    after: async (p) => {
      assert.equal(await p.locator(".stamp").innerText(), "SUPPORTED");
      assert.equal(await p.locator(".stage.done").count(), 4);
      assert.equal(await p.locator(".figure img").count(), 1);
    },
  });
  await shot(browser, "result-cs", size, "#/job/rec-cs-hyperloglog");
  await shot(browser, "result-inconclusive", size, "#/job/rec-physics-pendulum", {
    after: async (p) => assert.equal(await p.locator(".stamp").innerText(), "INCONCLUSIVE"),
  });
  await shot(browser, "3d", size, "#/job/mock-run", {
    setup: async (p) => {
      await p.getByRole("tab", { name: "3D" }).click();
      await p.waitForTimeout(2500); // the GLB loads and meshes
    },
    after: async (p) => {
      assert.match(await p.locator(".scene3d-legend").innerText(), /unit sphere octant[\s\S]*watertight/);
    },
  });
  await shot(browser, "method", size, "#/job/mock-run", {
    setup: (p) => p.getByRole("tab", { name: "Method" }).click(),
    after: async (p) => {
      assert.equal(await p.locator(".method-img").count(), 1);
      assert.ok(await p.locator(".method-img").evaluate((el) => el.complete && el.naturalWidth > 0));
      assert.ok(await p.getByRole("link", { name: "Download SVG" }).isVisible());
    },
  });
  await shot(browser, "checks", size, "#/job/mock-run", {
    setup: (p) => p.getByRole("tab", { name: "Checks" }).click(),
    after: async (p) => {
      assert.equal((await p.locator(".badge-verdict").innerText()).toLowerCase(), "supported");
      assert.equal(await p.locator(".checks-claimed").count(), 0);
      assert.equal(await p.locator(".checks-table tbody tr").count(), 3); // C1, C2 and one control
    },
  });
  // Constructed example: the script claims "supported", the gate judges "refuted".
  await shot(browser, "checks-claimed-vs-judged", size, "#/job/constructed-refuted", {
    setup: (p) => p.getByRole("tab", { name: "Checks" }).click(),
    after: async (p) => {
      assert.equal(await p.locator(".stamp").innerText(), "REFUTED");
      assert.match(await p.locator(".stamp-claim").innerText(), /script claimed: supported/);
      assert.equal((await p.locator(".badge-verdict").innerText()).toLowerCase(), "refuted");
      assert.match(await p.locator(".checks-claimed").innerText(), /script claimed: supported/);
      assert.ok((await p.locator(".badge-fail").count()) >= 1);
    },
  });
  await shot(browser, "reproduction", size, "#/job/mock-run", {
    setup: (p) => p.getByRole("tab", { name: "Reproduction" }).click(),
    after: async (p) => {
      assert.match(await p.locator("#repro-table").textContent(), /Paper vs measured/);
      assert.ok(await p.locator('a[href$="/reproduction.md"]').first().isVisible());
    },
  });
  await shot(browser, "code", size, "#/job/mock-run", {
    setup: (p) => p.getByRole("tab", { name: "Code" }).click(),
    after: async (p) => assert.ok((await p.locator(".code-line").count()) > 10),
  });
  await shot(browser, "log", size, "#/job/mock-run", { setup: (p) => p.getByRole("tab", { name: "Log" }).click() });
  await shot(browser, "running", size, "#/job/sample-running", {
    after: async (p) => {
      assert.equal(await p.locator(".stage.active").count(), 1);
      assert.match(await p.locator(".stage.active").innerText(), /run in sandbox/);
      assert.equal(await p.locator(".stamp").count(), 0);
    },
  });
  await shot(browser, "failed", size, "#/job/sample-failed", {
    after: async (p) => {
      assert.match(await p.locator(".stage.failed").innerText(), /write simulation/);
      assert.ok(await p.getByRole("button", { name: "Try again" }).first().isVisible());
    },
  });
  await shot(browser, "focus", size, "#/job/mock-run", {
    setup: async (p) => {
      for (let i = 0; i < 5; i++) await p.keyboard.press("Tab");
    },
  });
  await shot(browser, "empty", size, "", { opts: { empty: true } });
  await shot(browser, "offline", size, "", { opts: { offline: true } });
  await shot(browser, "submitting", size, "", {
    opts: { slowSubmit: true },
    setup: async (p) => {
      await p.getByRole("textbox").fill("1706.03762");
      await p.getByRole("button", { name: "Simulate" }).click();
      await p.waitForTimeout(200);
    },
  });
}
await browser.close();
console.log("ok");
