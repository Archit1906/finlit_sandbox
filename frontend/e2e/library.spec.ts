import { randomUUID } from "node:crypto";
import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

async function audit(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await expect(page.locator(".app-shell")).toHaveCSS(
    "transition-duration",
    "0s",
  );
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect
    .soft(violations.map((v) => [v.id, v.nodes.map((n) => n.target)]))
    .toEqual([]);
}
for (const theme of ["light", "dark"] as const) {
  test(`Saved runs, inbox and report in ${theme}`, async ({ page }) => {
    test.setTimeout(90000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize({
      width: theme === "dark" ? 320 : 1440,
      height: 900,
    });
    await page.goto("/saved-simulations");
    await expect(page.getByText("No saved exercises")).toBeVisible();
    const id = randomUUID(),
      url = `/api/life/${id}`;
    expect(
      (
        await page.request.post(url, {
          headers: { Origin: new URL(page.url()).origin },
          data: { action: "open", source: "example", name: "Medical exercise" },
        })
      ).ok(),
    ).toBeTruthy();
    await page.reload();
    await page.getByLabel("Search simulations").fill("missing");
    await expect(page.getByText("No matches")).toBeVisible();
    await page.getByLabel("Search simulations").fill("medical");
    await page.getByRole("combobox", { name: "Status" }).selectOption("Paused");
    await audit(page);
    await page
      .getByRole("link", { name: "Resume", exact: true })
      .press("Enter");
    await expect(page).toHaveURL(`/simulation/${id}`);
    await expect(
      page.getByRole("heading", { name: "Medical exercise" }),
    ).toBeVisible();
    async function advance(revision: number, action = "advance") {
      expect(
        (
          await page.request.post(url, {
            headers: { Origin: new URL(page.url()).origin },
            data: { action, revision, key: randomUUID() },
          })
        ).ok(),
      ).toBeTruthy();
    }
    await advance(0);
    await advance(1);
    await page.goto("/notifications");
    await page.getByRole("button", { name: "Mark read" }).press("Enter");
    await page.reload();
    await expect(
      page.getByText("Read · Decision required", { exact: true }),
    ).toBeVisible();
    await audit(page);
    await advance(2, "savings");
    for (let revision = 3; revision < 7; revision++) await advance(revision);
    await page.reload();
    await expect(page.getByText(/Unread · Complete/)).toBeVisible();
    await page.getByRole("link", { name: "View report" }).press("Enter");
    await expect(page.getByRole("table")).toContainText("₹20,000.00");
    await expect(page.getByText(/Paid from savings/)).toBeVisible();
    await audit(page);
    await page.emulateMedia({ media: "print" });
    await expect(page.getByRole("table")).toBeVisible();
    await expect(page.locator(".shell-topbar")).toBeHidden();
    await expect(page.getByText("Print report")).toBeHidden();
    await page.emulateMedia({
      media: "screen",
      colorScheme: theme,
      reducedMotion: "reduce",
    });
    await page.goto("/settings");
    await audit(page);
    await page.getByRole("checkbox").press("Space");
    await expect(
      page.getByText("Preferences saved in this browser."),
    ).toBeVisible();
    await page.getByText("Open notifications →").click();
    await expect(page.getByText("No active notifications")).toBeVisible();
    await page.route("**/api/life/library", (r) => r.abort());
    await page.goto("/reports");
    await expect(page.getByText(/Could not load simulations/)).toBeVisible();
    await page.unroute("**/api/life/library");
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByRole("table")).toBeVisible();
  });
}
test("Staff routes deny guest and claimed roles", async ({ request }) => {
  for (const role of ["admin", "faculty"]) {
    const result = await request.get(`/${role}?role=${role}`, {
      headers: { "X-Role": role, Cookie: `role=${role}` },
    });
    expect(result.status()).toBe(403);
    expect(result.headers()["cache-control"]).toContain("no-store");
    expect(await result.text()).toContain("access restricted");
  }
});
