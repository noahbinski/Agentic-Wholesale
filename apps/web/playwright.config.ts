import { defineConfig, devices } from "@playwright/test";

const WEB_URL = process.env.E2E_BASE_URL ?? "http://127.0.0.1:3000";

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : [["list"]],
  timeout: 45_000,
  expect: { timeout: 10_000 },

  use: {
    baseURL: WEB_URL,
    trace: "on-first-retry",
    screenshot: "only-on-failure",
    // Every scenario runs against synthetic demo data. No credential, no
    // external call, and no operational record is involved.
    extraHTTPHeaders: { "X-E2E": "1" },
  },

  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],

  // Assumes the API and web server are already running (`make dev`). Starting
  // them here would hide a misconfigured API behind a passing suite.
  webServer: process.env.E2E_START_SERVER
    ? {
        command: "pnpm dev",
        url: WEB_URL,
        reuseExistingServer: true,
        timeout: 120_000,
      }
    : undefined,
});
