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
