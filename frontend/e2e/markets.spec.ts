import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function audit(page: Page) {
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
  test(`Spot wallet and heatmap in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    const mobile = theme === "dark";
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize(
      mobile ? { width: 320, height: 820 } : { width: 1440, height: 960 },
    );
    await page.goto("/markets/crypto/ETH-INR");
    const desk = page.locator(".desk");
    await desk.getByText("Market heatmap").click();
    await desk.getByText(/Asset information/).click();
    await expect(desk).toContainText("Normal trading");
    await audit(page);
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({
      path: test.info().outputPath(`wallet-${theme}.png`),
      fullPage: true,
    });
    if (mobile) await desk.getByText("Trade", { exact: true }).click();
    await desk.getByLabel("Enter in").selectOption("INR");
    await desk.getByLabel("Amount (₹)").fill("1000");
    await desk.getByText("Preview order").click();
    await expect(desk.getByText("Confirm order")).toBeVisible();
    await audit(page);
    await desk.getByText("Confirm order").click();
    await expect(desk).toContainText("Order #1 · Executed");
    await desk.getByRole("link", { name: "Stocks", exact: true }).click();
    await expect(desk.locator(".balances")).toContainText("₹1,00,000.00");
    await desk.getByRole("link", { name: "Crypto", exact: true }).click();
    await expect(desk.locator(".balances")).toContainText("₹99,000.00");
    await desk.getByLabel("Replay speed").selectOption("4");
    await desk.getByText("Play replay").click();
    await expect(desk).toContainText("Weekend sell-off", { timeout: 15000 });
    await desk.getByText("Pause replay").click();
  });
}
test("Equity research, replay and execution", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/markets/stocks/ARUN");
  const desk = page.locator(".desk");
  await desk.getByText("Stock screener", { exact: true }).click();
  await desk.getByLabel("Sector").selectOption("Banking");
  await expect(desk.getByRole("link", { name: "Open NAV" })).toBeVisible();
  await expect(desk.getByRole("link", { name: "Open INK" })).toHaveCount(0);
  await audit(page);
  await desk.getByText("Stock screener", { exact: true }).click();
  await desk.getByText("SMA 5", { exact: true }).click();
  await desk.getByText("Session news").click();
  await expect(desk).not.toContainText("maintenance delay");
  await desk.getByText("Next quote").click();
  await expect(desk).toContainText("Next quote published");
  await desk.getByText("Next quote", { exact: true }).click();
  await expect(desk).toContainText("maintenance delay");
  await desk.getByLabel("Shares").fill("2");
  await desk.getByText("Preview order").click();
  await desk.getByText("Confirm order").click();
  await expect(desk).toContainText("Order #3 · Executed");
  await desk.getByRole("button", { name: "Holdings" }).click();
  await expect(desk.locator(".activity")).toContainText("Unrealized −₹0.40");
  await page.screenshot({
    path: test.info().outputPath("stocks.png"),
    fullPage: true,
  });
});
for (const theme of ["light", "dark"] as const) {
  test(`Shared practice desk in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    const mobile = theme === "dark";
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize(
      mobile ? { width: 320, height: 820 } : { width: 1440, height: 970 },
    );
    await page.goto("/markets");
    const desk = page.locator(".desk");
    const button = (name: string) =>
      desk.getByRole("button", { name, exact: true });
    await expect(desk).toContainText("₹1,00,000.00");
    await expect(page.locator(".app-shell")).toHaveCSS(
      "transition-duration",
      "0s",
    );
    await audit(page);
    await button("Watch ARUN").click();
    await expect(button("Watch ARUN")).toHaveAttribute("aria-pressed", "false");
    await button("Last 6 ticks").click();
    await desk.getByText("Quote table", { exact: false }).click();
    await expect(desk.locator("figure tbody tr")).toHaveCount(6);
    if (mobile) await button("Trade").click();
    await desk.getByLabel("Order type").selectOption("Limit");
    await desk.getByLabel("Shares").fill("3");
    await desk.getByLabel("Limit price (₹)").fill("100");
    await button("Preview order").press("Enter");
    await expect(button("Confirm order")).toBeVisible();
    await audit(page);
    await button("Confirm order").click();
    await expect(desk).toContainText("Order #2 · Pending");
    await expect(desk.locator(".balances")).toContainText("₹99,700.00");
    if (mobile) await page.locator(".mobile-tabs").getByText("Orders").click();
    await button("Cancel #2").click();
    await expect(desk.locator(".balances")).toContainText("₹1,00,000.00");
    await button("History").click();
    await expect(desk.getByText(/Verified practice journal/)).toBeVisible();
    await button("Journal").click();
    await desk.getByLabel(/Decision note/).fill("Watch the spread");
    await button("Save note").click();
    await expect(desk).toContainText("Note saved");
    await page.goto("/markets/journal");
    await expect(desk).toContainText("Watch the spread");
    await button("Reset account").click();
    await page.getByRole("button", { name: "Reset", exact: true }).click();
    await expect(desk).toContainText("Practice account reset");
    await expect(desk).not.toContainText("Watch the spread");
  });
}
