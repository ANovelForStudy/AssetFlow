import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 25_000 },
  workers: 1,
  use: {
    baseURL: "http://localhost:8080",
    trace: "retain-on-failure",
    locale: "en-US",
  },
  projects: [{ name: "chromium", use: devices["Desktop Chrome"] }],
});
