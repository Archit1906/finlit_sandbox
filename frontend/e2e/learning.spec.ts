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
  test(`Learning and mentor in ${theme}`, async ({ page }) => {
    test.setTimeout(150000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.setViewportSize({
      width: theme === "dark" ? 320 : 1440,
      height: 900,
    });
    await page.goto("/learn");
    await page.getByRole("button", { name: "Calculate time" }).press("Enter");
    await expect(page.getByText(/8 monthly contributions/)).toBeVisible();
    await check(page);
    await page.getByRole("link", { name: /Emergency reserves/ }).click();
    await page.getByLabel("Available cash").press("Space");
    await page.getByRole("button", { name: "Check answer" }).press("Enter");
    await expect(page.getByText(/^Correct\./)).toBeVisible();
    await check(page);
    await page.goto("/learn/fraud");
    await page.getByLabel("Approve to collect").press("Space");
    const button = page.getByRole("button", { name: "Check answer" }).first();
    await button.press("Enter");
    await expect(page.getByText(/^Try again\./)).toBeVisible();
    await button.press("Enter");
    await expect(page.getByText(/2 attempts · 2 incorrect/)).toBeVisible();
    await page.getByLabel("Reject and report the request").press("Space");
    await button.press("Enter");
    await expect(
      page.getByText(/0 of 1 correct on first attempt · 2 retries/),
    ).toBeVisible();
    await check(page);
    for (const [i, option] of [0, 2, 1, 0, 2, 1, 0, 2, 1].entries()) {
      const form = page.locator(".study form").nth(i + 1);
      await form.getByRole("radio").nth(option).check();
      await form.getByRole("button").click();
      await expect(form.getByRole("status")).toContainText("Correct.");
    }
    await page.reload();
    await expect(
      page.getByText(
        /9 of 10 correct on first attempt · 2 retries · 10 of 10 passed/,
      ),
    ).toBeVisible();
    await expect(page.getByText(/3 attempts · 2 incorrect/)).toBeVisible();
    await page.goto("/learn/quizzes");
    await expect(page.getByText(/1 of 8 passed/)).toBeVisible();
    for (const [i, option] of [
      [1, 1],
      [6, 0],
    ] as const) {
      const form = page.locator(".study form").nth(i);
      await form.getByRole("radio").nth(option).check();
      await form.getByRole("button").click();
      await expect(form.getByRole("status")).toContainText(/Correct/);
    }
    await page.goto("/learn/achievements");
    await expect(page.getByText(/Earned · Build a safety net/)).toBeVisible();
    await page.request.get("/api/life");
    const id = randomUUID(),
      url = `/api/life/${id}`;
    expect(
      (
        await page.request.post(url, {
          headers: { Origin: new URL(page.url()).origin },
          data: { action: "open", source: "example", name: "July exercise" },
        })
      ).ok(),
    ).toBeTruthy();
    for (const [revision, action] of [
      "advance",
      "advance",
      "savings",
      "advance",
      "advance",
      "advance",
      "advance",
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
    await page.goto(`/simulation/${id}`);
    const open = page.getByRole("button", { name: "Ask mentor" });
    await open.press("Enter");
    const drawer = page.getByRole("dialog");
    await expect(drawer.getByText("Health 77.27/100")).toBeVisible();
    await check(page);
    await page.keyboard.press("Escape");
    await expect(open).toBeFocused();
    await page.goto(`/intelligence/mentor?run=${id}`);
    const explain = page.getByRole("button", { name: "Explain my decision" });
    await expect(explain).toBeEnabled();
    await explain.press("Enter");
    await expect(page.locator(".study-answer")).toContainText("20000.00");
    await page.getByLabel("Your question").fill("What is inflation?");
    await page.getByLabel("Your question").press("Enter");
    await expect(page.locator(".study-answer")).toContainText("basket");
    await check(page);
    const download = page.waitForEvent("download");
    await page.getByText("Download debrief PDF").click();
    expect((await download).suggestedFilename()).toBe("finlit-debrief.pdf");
    await page.route("**/api/education/mentor", (route) => route.abort());
    await page.getByRole("button", { name: "Explain my score" }).click();
    await expect(page.getByText(/Mentor unavailable/)).toBeVisible();
  });
}
