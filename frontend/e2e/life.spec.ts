import AxeBuilder from "@axe-core/playwright";
import { test, expect, type Page } from "@playwright/test";

test("Profile balances, stale tabs and insufficient funds", async ({
  page,
  context,
}) => {
  await page.goto("/login");
  await page.evaluate(() => {
    localStorage.setItem(
      "finlit.practice.v1.a",
      JSON.stringify({
        name: "Asha",
        mode: "Financial life",
        persona: "College student",
        income: "8000",
        expenses: "7000",
        savings: "39999.99",
        debt: "0",
        goals: ["Home"],
      }),
    );
    localStorage.setItem(
      "finlit.practice.v1.b",
      JSON.stringify({ name: "Other", mode: "Stock practice" }),
    );
  });
  await page.goto("/simulation/new");
  const source = page.getByRole("combobox", { name: "Opening balances" });
  await expect(source.locator("option")).toHaveCount(2);
  await source.selectOption("a");
  await page.getByText("Start run").click();
  await expect(page.locator(".life-strip")).toContainText("39,999.99");
  const second = await context.newPage();
  await second.goto(page.url());
  await second.getByText("Advance a day").waitFor();
  await page.getByText("Advance a day").click();
  await expect(page.locator(".life-status")).toContainText("02 Jul");
  await second.getByText("Advance a day").click();
  await expect(second.getByText(/This run has changed/)).toBeVisible();
  await page.getByText("Advance a day").click();
  await expect(page.getByRole("radio", { name: /Use savings/ })).toBeDisabled();
  await expect(
    page.getByRole("radio", { name: /Sell holdings/ }),
  ).toBeDisabled();
  await page.getByRole("radio", { name: "Take a loan" }).check();
  await page.getByText("Confirm payment").click();
  await expect(page.locator(".life-strip")).toContainText("40,000.00");
});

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
  test(`Life exercise in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize(
      theme === "dark"
        ? { width: 320, height: 800 }
        : { width: 1440, height: 960 },
    );
    await page.goto("/simulation");
    await page.getByRole("link", { name: "New simulation" }).waitFor();
    await check(page);
    await page.getByRole("link", { name: "New simulation" }).click();
    await page.getByLabel("Run name").fill("Week one");
    await check(page);
    await page.getByRole("button", { name: "Start run" }).click();
    const main = page.getByRole("main");
    const button = (name: string) =>
      main.getByRole("button", { name, exact: true });
    await expect(main).toContainText("01 Jul 2026");
    await expect(page.locator(".app-shell")).toHaveCSS(
      "transition-duration",
      "0s",
    );
    await button("Play").click();
    await button("Pause").click();
    await button("Advance a day").click();
    await expect(main).toContainText("02 Jul 2026");
    await page.getByLabel("Speed").selectOption("4");
    await button("Play").click();
    await expect(main).toContainText("Decision required");
    await expect(button("Advance a day")).toBeDisabled();
    await expect(button("Play")).toBeDisabled();
    const radio = page.getByRole("radio", { name: "Use savings" });
    await radio.focus();
    await radio.press("Space");
    await expect(page.locator(".life-impact")).toContainText("₹20,000.00");
    await page.screenshot({
      path: test.info().outputPath("decision.png"),
      fullPage: true,
    });
    await check(page);
    await button("Confirm payment").click();
    await expect(page.locator(".life-strip")).toContainText("₹20,000.00");
    await main.getByText("Save & exit").click();
    await main.getByRole("link", { name: /Week one/ }).click();
    await expect(page.locator(".life-strip")).toContainText("₹20,000.00");
    await main.getByRole("link", { name: "Timeline", exact: true }).click();
    await expect(main).toContainText("Use savings");
    await check(page);
    await main.getByRole("link", { name: "Workspace", exact: true }).click();
    await page.getByLabel("Speed").selectOption("4");
    await button("Play").click();
    await expect(main).toContainText("Week complete", { timeout: 12000 });
    await main.getByText("View final summary", { exact: false }).click();
    await expect(main).toContainText("Final summary");
    await check(page);
  });
}
