import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";

// Also run in the installed Microsoft Edge: Playwright's bundled Chromium is older than the browser the app
// really runs in, and missed a crash that only newer browsers trigger (scrollIntoView returning a Promise).
const EDGE = ["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"];
const hasEdge = process.platform === "win32" && EDGE.some((p) => existsSync(p));

// Smoke test against a running server started in dev-token mode with a fake tutor CLI:
//   STUDIO_FAKE_CLAUDE=1 python -m studio serve --dev --no-browser --port 8766
// or let Playwright start it (webServer below).
const PORT = 8766;

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  use: { baseURL: `http://127.0.0.1:${PORT}`, viewport: { width: 1440, height: 900 } },
  workers: 1, // the projects share one server and one e2e database
  projects: [{ name: "chromium" }, ...(hasEdge ? [{ name: "msedge", use: { channel: "msedge" } }] : [])],
  webServer: {
    command: `cd .. && ${process.platform === "win32" ? ".venv\\Scripts\\python" : ".venv/bin/python"} -m studio serve --dev --no-browser --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: true,
    env: { STUDIO_FAKE_CLAUDE: "1", STUDIO_DB: "e2e" },
    timeout: 60_000,
  },
});
