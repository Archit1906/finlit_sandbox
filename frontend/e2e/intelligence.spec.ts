import { randomUUID } from "node:crypto";
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function check(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect
    .soft(violations.map((v) => [v.id, v.nodes.map((n) => n.target)]))
    .toEqual([]);
}
for (const theme of ["light", "dark"] as const) {
  test(`Intelligence, branch and goal stress in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize(
      theme === "dark"
        ? { width: 320, height: 800 }
        : { width: 1440, height: 1000 },
    );
    await page.goto("/intelligence/health");
    await expect(page.getByText("Start with a life decision")).toBeVisible();
    const id = randomUUID(),
      url = `/api/life/${id}`;
    const create = await page.request.post(url, {
      headers: { Origin: new URL(page.url()).origin },
      data: { action: "open", source: "example", name: "July exercise" },
    });
    expect(create.ok()).toBeTruthy();
    for (const [revision, action] of [
      "advance",
      "advance",
      "savings",
    ].entries()) {
      expect(
        (
          await page.request.post(url, {
            headers: { Origin: new URL(page.url()).origin },
            data: { action, revision, key: randomUUID() },
          })
        ).ok(),
      ).toBeTruthy();
    }
    await page.goto(`/intelligence/health?run=${id}`);
    const panel = page.locator(".insights");
    await expect(panel).toContainText("77.27");
    await expect(panel).toContainText("Fraud practice is tracked separately");
    await expect(page.locator(".app-shell")).toHaveCSS(
      "transition-duration",
      "0s",
    );
    await check(page);
    await page.screenshot({
      path: test.info().outputPath(`health-${theme}.png`),
      fullPage: true,
    });
    await panel
      .getByRole("button", { name: /Opening balances/ })
      .press("Enter");
    await expect(panel).toContainText("45 of 100");
    const views = panel.getByRole("navigation");
    await views.getByText("Behavioral Analytics").click();
    await expect(panel).toContainText("July exercise · Use savings");
    await check(page);
    await views.getByText("Decision Replay").click();
    await panel.getByLabel("Alternative payment").selectOption("loan");
    await check(page);
    await panel.getByText("Save alternative run").click();
    await expect(
      panel.getByRole("link", { name: /Open branch/ }),
    ).toBeVisible();
    expect((await (await page.request.get(url)).json()).balances.cash).toBe(
      "20000.00",
    );
    await views.getByText("Future Laboratory").click();
    await panel.getByText("Stress test", { exact: true }).click();
    await expect(panel.getByLabel("One-time expense (₹)")).toHaveValue("40000");
    await panel.getByText("Run 1,000 paths").click();
    await expect(panel).toContainText("of 1,000 paths", { timeout: 20000 });
    await panel.getByLabel(/Show one path/).check();
    await panel.getByText("Monthly values").click();
    await expect(panel.locator("tbody tr")).toHaveCount(61);
    await page.keyboard.press("Tab");
    const region = panel.getByRole("region", { name: "Monthly balances" });
    await expect(region).toBeFocused();
    await region.press("PageDown");
    await expect
      .poll(() => region.evaluate((el) => el.scrollTop))
      .toBeGreaterThan(0);
    await region.press("Home");
    await check(page);
    await page.evaluate(() => scrollTo(0, 0));
    await page.screenshot({
      path: test.info().outputPath(`lab-${theme}.png`),
      fullPage: true,
    });
    await panel.getByLabel("Starting balance (₹)").fill("50");
    await expect(panel).not.toContainText("of 1,000 paths");
  });
}
