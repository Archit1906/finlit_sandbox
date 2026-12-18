import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { destinations } from "../src/components/layout/navigation";
test("V2 route titles, navigation and responsive boundaries", async ({
  page,
}) => {
  test.setTimeout(180000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const routes = new Set([
    "/",
    "/about",
    "/how-it-works",
    "/register",
    "/login",
    "/onboarding",
    "/workspace",
    ...destinations.map((d) => d.href),
    "/simulation/new",
    "/markets",
    "/markets/screener",
    "/markets/backtesting",
    "/markets/crypto/BTC-INR",
    "/markets/stocks/ARUN",
    "/intelligence/lab/monte-carlo",
    "/intelligence/lab/stress-test",
    "/learn/reserves",
    "/learn/quizzes",
  ]);
  const titles = new Map<string, string>();
  for (const route of routes) {
    const response = await page.goto(route);
    expect.soft(response?.status(), route).toBe(200);
    await expect(page.locator("main h1").first(), route).toBeVisible();
    const title = await page.title();
    expect.soft(title, route).not.toMatch(/Foundation|404/i);
    expect
      .soft(titles.get(title), `${route} duplicate title ${title}`)
      .toBeUndefined();
    titles.set(title, route);
  }
  expect(errors).toEqual([]);
});
for (const theme of ["dark", "light"] as const) {
  test(`Responsive navigation at layout boundaries in ${theme}`, async ({
    page,
  }) => {
    test.setTimeout(120000);
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    for (const route of [
      "/dashboard",
      "/markets/stocks",
      "/learn",
      "/settings",
    ]) {
      await page.goto(route);
      await expect(page.locator("main h1").first()).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      for (const width of [320, 767, 768, 1023, 1024, 1279, 1280, 1439, 1440]) {
        await page.setViewportSize({ width, height: 900 });
        const button = page.getByRole("button", {
          name:
            width < 1024
              ? "Open navigation"
              : width < 1280 || route === "/markets/stocks"
                ? "Expand sidebar"
                : "Collapse sidebar",
        });
        await expect(button).toBeVisible();
        await expect
          .poll(
            () => page.evaluate(() => document.documentElement.scrollWidth),
            { message: `${route} at ${width}` },
          )
          .toBe(width);
      }
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect
        .soft(
          violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
          route,
        )
        .toEqual([]);
    }
  });
}
test("Keyboard lookup opens assets, concepts and owned sessions", async ({
  page,
}) => {
  await page.goto("/workspace");
  await page.request.get("/api/life");
  const id = crypto.randomUUID();
  expect(
    (
      await page.request.post(`/api/life/${id}`, {
        headers: { Origin: new URL(page.url()).origin },
        data: { action: "open", source: "example", name: "Autumn practice" },
      })
    ).ok(),
  ).toBeTruthy();
  for (const [query, path] of [
    ["ARUN", "/markets/stocks/ARUN"],
    ["Bitcoin", "/markets/crypto/BTC-INR"],
    ["purchasing power", "/learn/inflation"],
    ["Autumn practice", `/simulation/${id}`],
  ]) {
    await page.keyboard.press("Control+k");
    const input = page.getByRole("dialog").getByRole("combobox");
    await input.fill(query);
    if (query === "Bitcoin") {
      await expect(page.getByRole("option", { name: /BTC-INR/ })).toBeVisible();
      await input.press("ArrowDown");
      await expect(page.getByRole("option", { selected: true })).toContainText(
        "BTC-INR",
      );
    }
    await expect(page.getByRole("option", { selected: true })).toBeVisible();
    await input.press("Enter");
    await expect(page).toHaveURL(path);
    await expect(page.locator("main h1").first()).toBeVisible();
  }
  await page.setViewportSize({ width: 320, height: 800 });
  await page.route("**/api/life", (route) => route.abort());
  await page.keyboard.press("Control+k");
  const search = page.getByRole("dialog").getByRole("combobox");
  await search.fill("Autumn practice");
  await expect(
    page.getByText("Some practice results are unavailable."),
  ).toBeVisible();
  await expect(page.getByRole("option")).toHaveCount(0);
  await search.fill("settings");
  await expect(page.getByRole("option", { selected: true })).toContainText(
    "Settings",
  );
  await search.press("Enter");
  await expect(page).toHaveURL("/settings");
});
