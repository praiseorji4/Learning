import { expect, test, type Page } from "@playwright/test";
import { existsSync, mkdirSync, unlinkSync } from "node:fs";
import { resolve } from "node:path";

// Runs against `python -m studio serve --dev` with STUDIO_FAKE_CLAUDE=1 and STUDIO_DB=e2e (see playwright.config.ts).
const SHOTS = process.env.SHOT_DIR;
const CSV = "week02/results/_e2e_trials.csv";
const CSV_ABS = resolve(process.cwd(), "..", CSV); // tests run from studio-ui/

async function shot(page: Page, name: string) {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: `${SHOTS}/e2e-${name}.png` });
}

test.afterAll(async ({ request }) => {
  if (existsSync(CSV_ABS)) unlinkSync(CSV_ABS);
  await request.post("/api/robot/disconnect", { headers: { "X-Studio-Token": "dev" } });
});

test("first launch opens the Guide; the dashboard then shows Today", async ({ page, request }) => {
  await request.put("/api/flags/guide_seen", { headers: { "X-Studio-Token": "dev" }, data: { value: null } });
  await page.goto("/");
  await expect(page).toHaveURL(/\/guide$/);
  await expect(page.getByRole("heading", { name: "1. Start here" })).toBeVisible();
  await shot(page, "guide");
  await page.goto("/");
  await expect(page).toHaveURL(/\/$/); // only once
  await expect(page.getByText("Today", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /CS223A Lesson/ })).toBeVisible();
  await shot(page, "today");
});

test("CS223A lesson: start, streamed opening, prediction reply", async ({ page, request }) => {
  await request.post("/api/lessons/1/restart", { headers: { "X-Studio-Token": "dev" } }).catch(() => {});
  await page.goto("/lessons");
  await expect(page.getByText("How every lesson runs")).toBeVisible();
  await page.goto("/lessons/1");
  // rich lesson blocks: step heading, coloured boxes, 3D figure with a hidden answer, step tracker
  await expect(page.getByRole("heading", { name: "Step 1 · Picture" })).toBeVisible({ timeout: 20_000 });
  await expect(page.locator('aside[data-box="PREDICT"]').first()).toContainText("Your turn — predict");
  const fig = page.locator("figure").first();
  await expect(fig).toContainText("B is A turned 90° about z");
  await expect(fig.locator("canvas")).toBeVisible({ timeout: 20_000 });
  await expect(fig.getByText("?").first()).toBeVisible(); // matrix hidden until Reveal
  await expect(page.locator('[aria-current="step"]')).toContainText("Predict");
  await page.waitForTimeout(1200);
  await shot(page, "lesson");
  await fig.getByRole("button", { name: /Reveal/ }).click();
  await expect(fig.getByText("−1").first()).toBeVisible(); // B's y axis = −x of A, so the matrix shows −1
  const box = page.getByPlaceholder(/Your prediction/);
  await box.fill("It points along A's y axis.");
  await box.press("Enter");
  await expect(page.getByText("It points along A's y axis.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Step 1 · Picture" }).nth(1)).toBeVisible({ timeout: 20_000 });
  // the reply shows a ManimGL scene block; its file isn't written in tests, so it waits for it
  await expect(page.locator("[data-manim]").first()).toContainText("appears here once the tutor writes it", { timeout: 20_000 });
  // answering again re-runs the scroll-to-bottom effect; this used to crash newer browsers ("c2 is not a function")
  await box.fill("And B's y arrow points along A's minus x.");
  await box.press("Enter");
  await expect(page.getByRole("heading", { name: "Step 1 · Picture" }).nth(2)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("This page hit an error")).toHaveCount(0);
});

test("lesson tracks: CS223A and Learn ManimGL", async ({ page }) => {
  await page.goto("/lessons");
  const tabs = page.getByRole("tablist", { name: "Lesson tracks" });
  await expect(tabs.getByRole("tab", { name: /CS223A lessons/ })).toHaveAttribute("aria-selected", "true");
  await tabs.getByRole("tab", { name: /Learn ManimGL/ }).click();
  await expect(page).toHaveURL(/track=manim/);
  await expect(page.getByText("Lesson 1: Your first scene")).toBeVisible();
  await expect(page.getByText("4. Source")).toBeVisible(); // this track's step 4
  await shot(page, "lessons-manim");
  await page.getByRole("link", { name: /Start|Continue|Review/ }).first().click();
  await expect(page).toHaveURL(/\/lessons\/manim\/1$/);
  await expect(page.getByText("ManimGL lesson 1 of 7")).toBeVisible();
  await expect(page.getByRole("button", { name: "third_party/manim/example_scenes.py" })).toBeVisible();
  await expect(page.getByText("This page hit an error")).toHaveCount(0);
});

test("lecture page embeds Stanford's video next to the transcript", async ({ page }) => {
  await page.goto("/lecture/2");
  const frame = page.locator('iframe[title="CS223A Lecture 2"]');
  await expect(frame).toHaveAttribute("src", /youtube-nocookie\.com\/embed\/QKyDrUonp98/);
  await expect(page.getByPlaceholder("Find in transcript")).toBeVisible();
  await page.waitForTimeout(2500);
  await shot(page, "lecture");
});

test("dashboard shows the current week and next step", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Week");
  await expect(page.getByText("Next step", { exact: false }).first()).toBeVisible();
  await shot(page, "dashboard");
});

test("run Week 1 tests and see TODO explanations", async ({ page }) => {
  await page.goto("/week/1?tab=exercises");
  await page.getByRole("button", { name: "Run tests" }).click();
  await expect(page.getByText(/Not started yet: implement `rotx`/).first()).toBeVisible({ timeout: 45_000 });
  await shot(page, "tests");
});

test("reader opens Craig at the requested page", async ({ page, request }) => {
  const lib = await (await request.get("/api/library", { headers: { "X-Studio-Token": "dev" } })).json();
  test.skip(!lib.books.find((b: { id: string; available: boolean }) => b.id === "craig")?.available, "Craig PDF not on this machine");
  await page.goto("/read/craig?page=81");
  await expect(page.getByLabel("PDF page")).toHaveValue("81", { timeout: 20_000 });
  await expect(page.locator('[data-page="81"] canvas')).toBeVisible();
  await page.waitForTimeout(1500);
  await shot(page, "reader");
});

test("simulated arm: connect, pose by hand, FK overlay", async ({ page }) => {
  await page.goto("/robot");
  await page.getByRole("button", { name: /Connect simulated arm/ }).click();
  await expect(page.getByRole("link", { name: /Simulated arm/ })).toBeVisible();
  const slider = page.getByRole("slider", { name: "elbow_flex" });
  await slider.fill("0.6");
  await expect(page.getByLabel("elbow_flex value")).toHaveValue(/34\.\d°/);
  await page.waitForTimeout(2500);
  await shot(page, "robot");
  await page.getByRole("tab", { name: /Pose recorder/ }).click();
  await page.getByRole("button", { name: /Capture joint readings/ }).click();
  await expect(page.getByText(/Predicted \(reference FK\)/)).toBeVisible();
  await shot(page, "recorder");
});

test("evaluation session: fixed n, live CI, locked after n", async ({ page }) => {
  if (existsSync(CSV_ABS)) unlinkSync(CSV_ABS);
  await page.goto("/eval");
  await page.getByRole("button", { name: "New session" }).first().click();
  await page.getByPlaceholder("ACT-v1").fill(`e2e-policy-${Date.now()}`);
  await page.getByPlaceholder("pick_place_cube").fill("reach");
  await page.getByRole("spinbutton").fill("3");
  await page.getByPlaceholder("weekNN/results/trials.csv").fill(CSV);
  await page.getByRole("button", { name: "Start session" }).click();
  await expect(page.getByText(/^Trial$/)).toBeVisible();
  for (const key of ["s", "s", "f"]) {
    await page.keyboard.press(key);
    await page.waitForTimeout(300);
  }
  await expect(page.getByText(/Session complete — 2\/3 successes/)).toBeVisible();
  await shot(page, "eval");
});

test("tutor answers with math and a clickable citation", async ({ page }) => {
  await page.goto("/week/1");
  await page.getByRole("button", { name: /Ask tutor/ }).first().click();
  const box = page.getByPlaceholder(/Ask a question/);
  await box.fill("How do I pick the DH frames for the SO-101?");
  await box.press("Enter");
  await expect(page.getByText("Hint 1.", { exact: false })).toBeVisible({ timeout: 20_000 });
  await expect(page.locator("aside .katex").first()).toBeVisible();
  await box.fill("And which axes are parallel?");
  await box.press("Enter");
  await expect(page.getByText("Hint 1.", { exact: false }).nth(1)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText("This page hit an error")).toHaveCount(0);
  await shot(page, "tutor");
  // both answers cite §3.4; the second may still be streaming, so click the first answer's citation
  await page.getByRole("button", { name: /Craig §3.4, p. 81/ }).first().click();
  await expect(page).toHaveURL(/\/read\/craig\?page=81/);
});

// ---- robustness ---------------------------------------------------------------------------------
const H = { "X-Studio-Token": "dev" };
const NOTE = "week12/notes/zz_e2e_undo.md";

test("undo can never empty a note on disk", async ({ page, request }) => {
  const original = "# Scratch note\n\nKeep me.\n";
  await request.put("/api/notes/file", { headers: H, data: { path: NOTE, text: original, force: true } });
  try {
    await page.goto(`/notes?week=12&file=${encodeURIComponent(NOTE)}`);
    const ed = page.locator(".cm-content").first();
    await expect(ed).toContainText("Keep me.");
    await ed.click();
    await page.keyboard.press("Control+End");
    await page.keyboard.type(" typed", { delay: 20 });
    for (let i = 0; i < 8; i++) await page.keyboard.press("Control+z"); // more undos than edits
    await page.waitForTimeout(2500); // past the 1 s autosave
    const disk = await (await request.get("/api/notes/file", { headers: H, params: { path: NOTE } })).json();
    expect(disk.text.trim().length).toBeGreaterThan(0);
    expect(disk.text).toContain("Keep me.");
    await expect(ed).toContainText("Keep me."); // the load itself is not undoable
  } finally {
    const fs = await import("node:fs");
    fs.rmSync(resolve(process.cwd(), "..", NOTE), { force: true });
  }
});

test("a restarted server shows a reload banner instead of silently failing", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  // after a restart every API call from this old tab is refused with "wrong studio token"
  await page.route("**/api/**", (r) => r.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "missing or wrong studio token" }) }));
  await page.getByRole("link", { name: "Settings", exact: true }).click(); // a page this tab hasn't loaded yet
  await expect(page.getByRole("alert")).toContainText("The app was restarted");
  await page.unroute("**/api/**");
  await page.getByRole("alert").getByRole("button", { name: "Reload" }).click();
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("browser errors are written to the client error log", async ({ page, request }) => {
  await page.goto("/guide");
  const marker = `e2e-boom-${Date.now()}`;
  await page.evaluate((m) => setTimeout(() => { throw new Error(m); }), marker);
  await expect
    .poll(async () => JSON.stringify(await (await request.get("/api/client-errors", { headers: H })).json()), { timeout: 10_000 })
    .toContain(marker);
});
