import AxeBuilder from "@axe-core/playwright";
import { test, expect } from "@playwright/test";

for (const theme of ["light", "dark"] as const) {
  test(`Financial pages reflow and pass axe in ${theme}`, async ({ page }) => {
    test.setTimeout(120000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize(
      theme === "dark"
        ? { width: 320, height: 800 }
        : { width: 1440, height: 1000 },
    );
    for (const path of [
      "dashboard",
      "profile",
      "budget",
      "goals",
      "debt",
      "insurance",
      "events",
      "markets/portfolio",
    ]) {
      await page.goto(`/${path}`);
      await expect(page.locator(".finance")).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        path,
      ).toBe(true);
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect
        .soft(
          violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
          path,
        )
        .toEqual([]);
    }
  });
}

test("Dashboard retries and supports keyboard range selection", async ({
  page,
}) => {
  await page.route(
    "**/api/planning/summary",
    (route) => route.fulfill({ status: 503 }),
    { times: 1 },
  );
  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Retry" }).click();
  const range = page.getByLabel("Net worth range");
  await range.focus();
  await range.press("ArrowDown");
  await expect(range).toHaveValue("3");
  await range.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator(".finance details").first()).toHaveAttribute(
    "open",
    "",
  );
});

test("Life budgets and goals persist separately and are removed with the profile", async ({
  page,
}) => {
  await page.goto("/login");
  await page.evaluate(() => {
    localStorage.setItem(
      "finlit.practice.v1.life",
      JSON.stringify({
        name: "Nila",
        mode: "Financial life",
        income: "35000",
        savings: "100000",
        expenses: "20000",
        debt: "5000",
        persona: "Fresh graduate",
        goals: ["Home"],
      }),
    );
    localStorage.setItem(
      "finlit.practice.v1.coin",
      JSON.stringify({ name: "Coin", mode: "Crypto practice" }),
    );
  });
  await page.reload();
  await page.getByText("Nila · Financial life").click();
  await page.getByText("Open dashboard").click();
  const profile = page.getByLabel("Life profile");
  await expect(profile).toHaveValue("life");
  await expect(profile.locator("option")).toHaveCount(2);
  await expect(page.locator(".finance")).toContainText("95,000.00");
  await page.getByText("Edit budget").click();
  await page.getByText("Add category").click();
  await page.getByLabel("Category", { exact: true }).last().fill("Reserve");
  await page
    .getByRole("combobox", { name: "Type" })
    .last()
    .selectOption("Transfer");
  await page.getByLabel("Amount (₹)").last().fill("100.01");
  const save = page.getByRole("button", { name: "Save plan" });
  await save.click();
  await expect(page.locator(".finance-list")).toContainText("14,899.99");
  await expect(page.locator(".finance-list")).toContainText("20,000.00");
  await page.goto("/goals");
  await page.getByLabel("Target (₹)").fill("2000");
  await page.getByLabel("Saved (₹)").fill("500");
  await save.click();
  await expect(page.getByText("Plan saved in this browser.")).toBeVisible();
  await page.reload();
  await expect(page.locator(".finance-list")).toContainText("25.00%");
  await profile.selectOption("example");
  await expect(page.getByLabel("Goal name").first()).toHaveValue(
    "Emergency fund",
  );
  await profile.selectOption("life");
  await expect(page.getByLabel("Goal name").first()).toHaveValue("Home");
  await page.goto("/budget");
  await expect(page.getByLabel("Category", { exact: true }).last()).toHaveValue(
    "Reserve",
  );
  await page.goto("/login");
  await page.getByText("Nila · Financial life").click();
  await page.getByRole("button", { name: "Delete profile" }).click();
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByText("Nila · Financial life")).toHaveCount(0);
  expect(
    await page.evaluate(() => localStorage.getItem("finlit.plan.v1.life")),
  ).toBeNull();
});
