import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function audit(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map((v) => [v.id, v.nodes.map((n) => n.target)])).toEqual(
    [],
  );
}
for (const theme of ["light", "dark"] as const) {
  test(`public experience in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.goto("/");
    await page.keyboard.press("Tab");
    await expect(
      page.getByRole("link", { name: "Skip to content" }),
    ).toBeFocused();
    await page.getByLabel("Use savings").focus();
    await page.keyboard.press("ArrowRight");
    await expect(page.getByLabel("Sell holdings")).toBeChecked();
    await expect(page.getByText("₹80,000", { exact: true })).toBeVisible();
    await page.keyboard.press("ArrowRight");
    await expect(page.getByText("₹40,000", { exact: true })).toBeVisible();
    await page.getByText("Monthly cash data").click();
    await expect(page.getByRole("table")).toBeVisible();
    await audit(page);
    await page.setViewportSize({ width: 320, height: 740 });
    for (const path of [
      "/",
      "/about",
      "/how-it-works",
      "/register",
      "/login",
      "/onboarding",
    ]) {
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
        path,
      ).toBeLessThanOrEqual(320);
      await audit(page);
    }
  });
}
test("life profile validates custom inputs, goes back and can be reopened and deleted", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Start practising" }).click();
  const next = page.getByRole("button", { name: "Continue", exact: true });
  await page.getByLabel("Nickname").fill("Riya");
  await next.click();
  await expect(page.getByLabel("Financial life")).toBeChecked();
  await next.click();
  await expect(page.getByRole("radio")).toHaveCount(7);
  await page.getByLabel("Fresh graduate").check();
  await next.click();
  await expect(page.getByLabel("Monthly income")).toHaveValue("35000");
  await page.getByRole("button", { name: "Back" }).click();
  await page.getByLabel("Custom profile").check();
  await next.click();
  for (const [label, value] of [
    ["Monthly income", "12345.00"],
    ["Starting savings", "100000"],
    ["Monthly expenses", "2500"],
    ["Outstanding debt", "-100"],
    ["Age", "23"],
    ["Dependents", "0"],
  ])
    await page.getByLabel(label).fill(value);
  await next.click();
  await expect(page.getByLabel("Outstanding debt")).toBeFocused();
  await page.getByLabel("Outstanding debt").fill("0");
  await next.click();
  await page.getByRole("button", { name: "Review setup" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(
    "Select at least one goal",
  );
  await page.getByLabel("Emergency fund").check();
  await page.getByLabel("Difficulty").selectOption("Intermediate");
  await page.getByRole("button", { name: "Review setup" }).click();
  await expect(page.getByText("₹1,00,000.00")).toBeVisible();
  await audit(page);
  await page.getByRole("button", { name: "Save profile" }).click();
  await page.getByRole("link", { name: "Practice profiles" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByText("Riya · Financial life")).toBeVisible();
  await page.reload();
  await page.getByText("Riya · Financial life").click();
  await expect(page.getByText("Intermediate")).toBeVisible();
  await page.getByRole("button", { name: "Delete profile" }).click();
  await page.getByRole("button", { name: "Delete", exact: true }).click();
  await expect(page.getByText("No profiles saved here yet.")).toBeVisible();
});
for (const [mode, route] of [
  ["Stock practice", "stocks"],
  ["Crypto practice", "crypto"],
]) {
  test(`${mode} bypasses life questions and isolates saved data`, async ({
    page,
  }) => {
    await page.goto("/onboarding");
    await page.getByLabel("Nickname").fill("Practice");
    await page.getByRole("button", { name: "Continue" }).click();
    await page.getByLabel(mode).check();
    await page.getByRole("button", { name: "Review setup" }).click();
    await page.getByRole("button", { name: "Save profile" }).click();
    await expect(
      page.getByRole("heading", { name: "Profile saved" }),
    ).toBeVisible();
    expect(
      await page.evaluate(() =>
        Object.entries(localStorage)
          .filter(([k]) => k.startsWith("finlit.practice."))
          .map(([, v]) => JSON.parse(v)),
      ),
    ).toEqual([{ name: "Practice", mode }]);
    await page.getByRole("link", { name: "Open practice market" }).click();
    await expect(page).toHaveURL(new RegExp(`/markets/${route}$`));
  });
}
