import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  use: {
    channel: process.env.PLAYWRIGHT_CHANNEL,
    baseURL: "http://127.0.0.1:3100",
  },
  webServer: {
    command:
      process.env.PLAYWRIGHT_PRODUCTION === "1"
        ? "npm run start -- --port 3100"
        : "npm run dev -- --port 3100",
    url: "http://127.0.0.1:3100",
    timeout: 120000,
  },
});
