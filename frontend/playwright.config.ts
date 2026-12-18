import { defineConfig } from "@playwright/test";
const firefox = process.env.PLAYWRIGHT_FIREFOX === "1";
const port = firefox ? 3101 : 3100;
const baseURL = `http://127.0.0.1:${port}`;
export default defineConfig({
  testDir: "./e2e",
  outputDir: firefox ? "test-results-firefox" : "test-results",
  use: {
    browserName: firefox ? "firefox" : "chromium",
    channel: firefox ? undefined : process.env.PLAYWRIGHT_CHANNEL,
    baseURL,
  },
  webServer: {
    command:
      process.env.PLAYWRIGHT_PRODUCTION === "1"
        ? `npm run start -- --port ${port}`
        : `npm run dev -- --port ${port}`,
    url: baseURL,
    timeout: 120000,
  },
});
