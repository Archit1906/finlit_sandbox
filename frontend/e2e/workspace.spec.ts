import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function audit(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(
    violations.map((v) => ({
      id: v.id,
      targets: v.nodes.map((n) => n.target),
    })),
  ).toEqual([]);
}
for (const theme of ["light", "dark"] as const) {
  test(`shell navigation and search in ${theme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/workspace");
    const nav = page.getByRole("navigation", { name: "Workspace navigation" });
    await expect(page.locator(".app-shell")).toHaveCSS(
      "transition-duration",
      "0s",
    );
    await page.keyboard.press("Tab");
    await expect(
      page.getByRole("link", { name: "Skip to content" }),
    ).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("main")).toBeFocused();
    await audit(page);
    await page.getByRole("button", { name: "Collapse sidebar" }).click();
    await expect(nav).toHaveCSS("width", "64px");
    await nav.getByRole("button", { name: "Markets" }).click();
    await nav.getByRole("link", { name: "Stock Market" }).click();
    await page.getByRole("button", { name: "Expand sidebar" }).click();
    await expect(
      nav.getByRole("link", { name: "Stock Market" }),
    ).toHaveAttribute("aria-current", "page");
    await expect(
      page.getByRole("navigation", { name: "Breadcrumb" }),
    ).toContainText("Stock Market");
    await page.keyboard.press("Control+k");
    const search = page.getByRole("dialog").getByRole("combobox");
    await expect(search).toBeFocused();
    await search.fill("zzzzz");
    await expect(page.getByText("No matching destinations")).toBeVisible();
    await search.fill("market");
    await search.press("ArrowDown");
    await expect(page.getByRole("option", { selected: true })).toContainText(
      "Investment Portfolio",
    );
    await audit(page);
    await search.press("Enter");
    await expect(page).toHaveURL(/\/markets\/portfolio$/);
    await page.goBack();
    await expect(
      page.getByRole("heading", { name: "Stock Market", exact: true }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Notifications" }).click();
    await expect(page.getByText("Review decisions and reports")).toBeVisible();
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: "Appearance" }).click();
    await page
      .getByRole("combobox", { name: "Theme" })
      .selectOption(theme === "dark" ? "light" : "dark");
    await expect(page.locator("html")).toHaveCSS(
      "color-scheme",
      theme === "dark" ? "light" : "dark",
    );
    await page.keyboard.press("Escape");
    await page.getByRole("button", { name: "Account", exact: true }).click();
    await page
      .getByRole("dialog")
      .getByRole("link", { name: "Settings" })
      .click();
    await expect(page).toHaveURL(/\/settings$/);
  });
  test(`drawer in ${theme}`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: theme });
    await page.setViewportSize({ width: 320, height: 700 });
    await page.goto("/workspace");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBe(320);
    const trigger = page.getByRole("button", { name: "Open navigation" });
    await trigger.click();
    await audit(page);
    await page.keyboard.press("Escape");
    await expect(trigger).toBeFocused();
    await trigger.click();
    await page.getByRole("button", { name: "Life Simulation" }).click();
    await page
      .getByRole("dialog")
      .getByRole("link", { name: "Budget Planner" })
      .click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(page).toHaveURL(/\/budget$/);
    await page.setViewportSize({ width: 1100, height: 760 });
    await expect(
      page.getByRole("button", { name: "Expand sidebar" }),
    ).toBeVisible();
  });
}
test("directory exposes only approved guest previews", async ({
  page,
  request,
}) => {
  await page.goto("/workspace");
  const paths = await page
    .locator("main li a")
    .evaluateAll((links) => links.map((link) => link.getAttribute("href")));
  expect(new Set(paths).size).toBe(26);
  for (const [oldPath, current] of [
    ["/workspace/markets/crypto", "/markets/stocks"],
    ["/workspace/intelligence/lab", "/intelligence/health"],
  ]) {
    const response = await request.get(oldPath);
    expect(new URL(response.url()).pathname).toBe(current);
  }
  for (const path of paths) {
    expect(path).toMatch(
      /^\/(notifications$|settings$|reports$|saved-simulations$|simulation$|dashboard$|profile$|budget$|debt$|insurance$|goals$|events$|learn(\/(fraud|missions|achievements|leaderboard))?$|intelligence\/(health|behavior|replay|mentor)$|markets\/(portfolio|watchlists|journal|replay|stocks)$)/,
    );
    expect((await request.get(path as string)).status()).toBe(200);
  }
  for (const path of [
    "/workspace/admin",
    "/workspace/faculty",
    "/workspace/unknown",
  ])
    expect((await request.get(path)).status()).toBe(404);
});
