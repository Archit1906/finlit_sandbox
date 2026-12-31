import AxeBuilder from "@axe-core/playwright";
import { test, expect, type Page } from "@playwright/test";
import { Pool } from "pg";
import { randomToken, storage } from "../src/features/auth/adapter";

async function audit(page: Page) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(
    results.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
  ).toEqual([]);
}

for (const theme of ["light", "dark"] as const) {
  test(`Account profiles and frozen runs in ${theme}`, async ({
    page,
    browser,
    baseURL,
  }) => {
    test.setTimeout(420000);
    page.setDefaultTimeout(10000);
    const url = process.env.FINLIT_IDENTITY_TEST_DB;
    test.skip(!url, "Requires a disposable profile database");
    if (
      !url ||
      url !== process.env.AUTH_DATABASE_URL ||
      !baseURL ||
      baseURL !== process.env.AUTH_URL
    )
      throw Error("Check test database and origin");
    const pool = new Pool({ connectionString: url });
    const auth = storage(pool, "");
    const email = `${randomToken()}@example.test`;
    auth.verify("email", email, email);
    try {
      const user = await auth.adapter.createUser?.({
        id: crypto.randomUUID(),
        email,
        emailVerified: new Date(),
        name: "Student",
      });
      if (!user) throw Error("Missing test user");
      const userId = user.id;
      async function connect(tab: Page, owner = userId, provider = auth) {
        const sessionToken = randomToken();
        await provider.adapter.createSession?.({
          sessionToken,
          userId: owner,
          expires: new Date(Date.now() + 3600000),
        });
        await tab.context().addCookies([
          {
            url: baseURL,
            name: "finlit_session",
            value: sessionToken,
            httpOnly: true,
            sameSite: "Lax",
          },
        ]);
      }
      await connect(page);
      await page.setViewportSize({
        width: theme === "light" ? 1440 : 320,
        height: 900,
      });
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      const button = (name: string) =>
        page.getByRole("button", { name, exact: true });
      const next = button("Continue");
      await page.goto("/onboarding");
      await page.getByLabel("Nickname").fill("Mira");
      await next.press("Enter");
      await next.click();
      await page.getByLabel("Custom profile").check();
      await next.click();
      await expect(
        page.getByRole("heading", { name: "Set your finances" }),
      ).toBeFocused();
      for (const [label, amount] of [
        ["Monthly income", "12345.67"],
        ["Starting capital", "40000.01"],
        ["Opening liabilities", "2.22"],
        ["Essential monthly", "3000"],
        ["Discretionary monthly", "1000.01"],
      ]) {
        const field = page.getByLabel(label);
        await field.fill(amount);
        await expect(field).toHaveValue(amount);
      }
      await audit(page);
      await next.click();
      await page.getByLabel("Home", { exact: true }).check();
      await page.getByLabel("Preferred simulation duration").fill("90");
      await page
        .getByRole("combobox", { name: "Assistance" })
        .selectOption("Guided");
      await button("Review setup").click();
      await button("Save profile").click();
      await page.getByRole("link", { name: "Manage account profiles" }).click();
      await expect(page.getByText("Mira · v1", { exact: true })).toBeVisible({
        timeout: 30000,
      });
      await page.getByText("Virtual wallet", { exact: true }).press("Enter");
      await button("Open virtual wallet").press("Enter");
      await button("Open wallet").click();
      await button("Add Savings").press("Enter");
      await page.getByLabel("Transfer amount (₹)").fill("123.45");
      await button("Review transfer").press("Enter");
      await button("Confirm transfer").click();
      await expect(
        page.locator(".wallet-row").filter({ hasText: "Savings" }),
      ).toContainText("₹123.45 available");
      await button("Select Savings").click();
      await expect(page.getByText("Selected account · Savings")).toBeVisible();
      await button("View transactions").click();
      await expect(
        page.getByText(/cash transfer · savings 123.45 INR/),
      ).toBeVisible();
      await audit(page);
      await page.getByText("Virtual wallet", { exact: true }).press("Enter");
      await page.getByText("Version history", { exact: true }).press("Enter");
      await expect(page.getByText(/Version 1 ·/).first()).toBeVisible();
      await audit(page);
      expect(
        await page.evaluate(() =>
          Object.keys(localStorage).filter(
            (k) =>
              k.startsWith("finlit.practice.") || k.startsWith("finlit.plan."),
          ),
        ),
      ).toEqual([]);
      const other = await browser.newPage({ baseURL });
      other.setDefaultTimeout(10000);
      try {
        await connect(other);
        await other.goto("/dashboard");
        await expect(other.locator(".metrics")).toContainText("39,997.79");
        await expect(
          other.getByText("Recent wallet transactions · Signed postings"),
        ).toBeVisible();
        await expect(other.locator(".asset-mix")).toContainText("123.45");
        await expect(other.locator(".asset-mix")).toContainText("39,876.56");
        await page.goto("/saved-simulations");
        await page.getByText("Create a life session").press("Enter");
        await page.getByLabel("Simulation start date").fill("2028-02-29");
        await button("Create session").press("Enter");
        const clock = page.getByRole("region", { name: "Simulation clock" });
        await expect(clock).toContainText("2028-02-29");
        await expect(clock).toContainText("2028-03-29");
        await expect(clock).toContainText("2028-05-29");
        await expect(clock).toContainText("90 days");
        await expect(clock).toContainText("4.00%");
        await expect(clock.getByRole("progressbar")).toHaveAttribute(
          "max",
          "3",
        );
        await expect(clock.getByRole("progressbar")).toHaveAttribute(
          "value",
          "0",
        );
        await page
          .getByText("Income and recurring expense setup")
          .press("Enter");
        await page.getByLabel("Income classification").selectOption("salary");
        await page.getByLabel("Bill description").fill("Campus rent");
        await page.getByLabel("Monthly bill (₹)").fill("1000");
        await audit(page);
        await button("Save recurring expense").press("Enter");
        await expect(page.getByText(/Campus rent · ₹1000/)).toBeVisible();
        await page.getByText("Budget planner", { exact: true }).press("Enter");
        await page.getByLabel("Allocation name").fill("Living");
        await page.getByLabel("Planned amount (₹)").fill("2900");
        await page.getByLabel("Match payments").selectOption("essential");
        await audit(page);
        await button("Save allocation").press("Enter");
        await expect(
          page.getByText("Saved · created · Revision 2"),
        ).toBeVisible();
        const openSavings = () =>
          page.getByText("Savings and goals", { exact: true }).press("Enter");
        await openSavings();
        await page
          .getByText("Reserve and general savings schedule")
          .press("Enter");
        await page.getByLabel("Emergency target (₹)").fill("10000");
        await page.getByLabel("Monthly emergency deposit (₹)").fill("500");
        await button("Save savings schedule").click();
        await expect(
          page.getByText("Saved · created · Revision 3"),
        ).toBeVisible();
        await openSavings();
        await page.getByText("Manage financial goals").press("Enter");
        await page.getByLabel("Goal name", { exact: true }).fill("Travel");
        await page.getByLabel("Goal target (₹)").fill("7000");
        await page.getByLabel("Monthly goal deposit (₹)").fill("700");
        await audit(page);
        await button("Save goal").click();
        await expect(
          page.getByText("Saved · created · Revision 4"),
        ).toBeVisible();
        await button("Prepare session").click();
        await button("Start session").click();
        await button("Pause session").press("Enter");
        await expect(
          page.getByText("Saved · paused · Revision 7"),
        ).toBeVisible();
        await page.getByText("Verified journal balances").press("Enter");
        await expect(page.getByText("available · 40000.01 INR")).toBeVisible();
        await audit(page);
        await other.goto("/saved-simulations");
        await other.getByRole("button", { name: "Open session" }).click();
        await other.getByRole("button", { name: "Resume session" }).click();
        await expect(
          other.getByText("Saved · running · Revision 8"),
        ).toBeVisible();
        await expect(
          other.getByRole("progressbar", { name: /Period progress/ }),
        ).toHaveAttribute("value", "0");
        await other
          .getByRole("button", { name: "Review next month" })
          .press("Enter");
        await other
          .getByRole("button", { name: "Advance Month" })
          .press("Enter");
        await other
          .getByRole("button", { name: "Cancel", exact: true })
          .click();
        await expect(
          other.getByText("Saved · running · Revision 8"),
        ).toBeVisible();
        await other.getByRole("button", { name: "Advance Month" }).click();
        await other
          .getByRole("button", { name: "Confirm month" })
          .press("Enter");
        await expect(
          other.getByText("Saved · running · Revision 9"),
        ).toBeVisible();
        await other
          .getByText("Income and expense history", { exact: true })
          .click();
        await other
          .getByRole("button", { name: "Load monthly history" })
          .click();
        await expect(
          other.getByText(/Period 1 · Income ₹12345.67/),
        ).toBeVisible();
        await button("Resume session").click();
        await expect(button("Reload sessions")).toBeVisible();
        await page.reload();
        await button("Open session").click();
        await expect(page.getByText("Last saved month")).toBeVisible();
        await page.getByText("Budget versus actual").press("Enter");
        await expect(
          page.getByText(/Overspend ₹1100.01 · Unbudgeted ₹1000.01/),
        ).toBeVisible();
        await expect(
          page.getByText(/Over ₹100.00 · 103.45% used/),
        ).toBeVisible();
        await openSavings();
        await expect(page.getByText(/₹700.00 of ₹7000/)).toBeVisible();
        await page.getByText("Transfer virtual cash").press("Enter");
        await page
          .getByRole("combobox", { name: "Savings account", exact: true })
          .selectOption({ index: 2 });
        await page
          .getByRole("combobox", { name: "Direction", exact: true })
          .selectOption("withdraw");
        await page
          .getByLabel("Transfer amount (₹)", { exact: true })
          .fill("200");
        await audit(page);
        await button("Review transfer").press("Enter");
        await button("Confirm transfer").press("Enter");
        await expect(
          page.getByText("Saved · running · Revision 10"),
        ).toBeVisible();
        await openSavings();
        await page.getByText("Savings history").press("Enter");
        await button("Load transfers").click();
        await expect(page.getByText(/Manual withdraw · ₹200.00/)).toBeVisible();
        await button("Review next month").click();
        await expect(button("Advance Month")).toBeVisible();
        await audit(page);
        await page
          .getByText("Loans and credit cards", { exact: true })
          .press("Enter");
        await page.getByText("Loan and EMI calculator").press("Enter");
        await page
          .getByRole("combobox", { name: "Funding" })
          .selectOption("borrow");
        await page.getByLabel("Loan principal (₹)").fill("100");
        await page.getByLabel("Annual loan rate (%)").fill("12");
        await page.getByLabel("Tenure in months").fill("12");
        await page.getByLabel("Authorize scheduled installments").check();
        await button("Preview loan").press("Enter");
        await page
          .getByText("Hypothetical amortization · full periods")
          .press("Enter");
        await audit(page);
        await button("Confirm debt action").press("Enter");
        await button("Commit transaction").press("Enter");
        await expect(
          page.getByText("Saved · running · Revision 11"),
        ).toBeVisible();
        const overview = page.getByRole("region", {
          name: "Simulation overview",
        });
        const navigation = page.getByRole("navigation", {
          name: "Selected simulation",
        });
        const go = (name: string) =>
          navigation.getByRole("button", { name, exact: true }).press("Enter");
        await expect(overview).toContainText("life-session-v6");
        const market = page.locator("#life-marketplace");
        const snapshot = await overview.innerText();
        await page.route("**/api/catalogue?*", (route) => route.abort(), {
          times: 1,
        });
        await go("Marketplace");
        await market
          .getByRole("button", { name: "Retry catalogue" })
          .press("Enter");
        await expect(market).toContainText("6 instruments · catalogue-v1");
        await expect(market).toContainText(
          "Historical market data unavailable",
        );
        await market.getByLabel("Compare SIM-LOOM").press("Space");
        const classes = market.getByLabel("Asset class");
        await classes.selectOption("Mutual funds");
        await expect(market).toContainText("1 instrument ·");
        await market.getByLabel("Compare SIM-GROVE").check();
        const comparison = market.getByRole("region", {
          name: "Instrument comparison",
        });
        await expect(comparison).toContainText("₹500.00");
        await expect(comparison).toContainText("SIM-LOOM");
        await audit(page);
        await button("Remove SIM-LOOM").click();
        await button("Remove SIM-GROVE").click();
        await classes.selectOption("Bonds");
        await market
          .locator("summary")
          .filter({ hasText: "SIM-SPAN" })
          .press("Enter");
        await expect(market.getByText("7% annual")).toBeVisible();
        await page.route(
          "**/observations/edu-005?*",
          (route) => route.abort(),
          { times: 1 },
        );
        await button("View synthetic data").press("Enter");
        await button("Retry observations").press("Enter");
        await expect(market).toContainText("Synthetic · cycle-v1");
        await expect(market.getByRole("img")).toBeVisible();
        await market.getByText("Observation history · INR").press("Enter");
        await audit(page);
        const search = market.getByLabel("Symbol or instrument name");
        await search.fill("Dunegrain");
        await search.press("Enter");
        await expect(market).toContainText("No matches");
        await classes.selectOption("Gold-linked");
        await expect(market).toContainText("SIM-DUNE");
        await expect(
          market.getByRole("button", { name: /buy|sell|deposit|start sip/i }),
        ).toHaveCount(0);
        expect(await overview.innerText()).toBe(snapshot);
        await market.locator("summary").first().press("Enter");
        await go("Life portfolio");
        const portfolio = page.locator("#life-portfolio");
        await expect(portfolio).toContainText(
          "Investment accounts are unavailable",
        );
        await expect(portfolio).toContainText("Valuation unavailable");
        await expect(portfolio).toContainText(
          "No integrated holdings recorded",
        );
        await expect(portfolio).not.toContainText("₹0");
        await audit(page);
        await button("Explore marketplace").press("Enter");
        await expect(market).toHaveAttribute("open", "");
        await market.locator("summary").first().press("Enter");
        await go("Cards & loans");
        await page.getByText("Open virtual credit card").press("Enter");
        await page.getByLabel("Card name").fill("Campus");
        await page.getByLabel("Credit limit (₹)").fill("2000");
        await page.getByLabel("Annual card rate (%)").fill("12");
        await page.getByLabel("Authorize minimum payments").check();
        await button("Review card").click();
        await button("Confirm debt action").click();
        await button("Commit transaction").click();
        await expect(
          page.getByText("Saved · running · Revision 12"),
        ).toBeVisible();
        await go("Cards & loans");
        await page.getByLabel("Purchase description").fill("Books");
        await page.getByLabel("Credit purchase (₹)").fill("1000");
        await button("Review purchase").click();
        await button("Confirm debt action").click();
        await button("Commit transaction").click();
        await expect(
          page.getByText("Saved · running · Revision 13"),
        ).toBeVisible();
        await expect(overview).toContainText("₹1000.00");
        await go("Controls");
        await button("Review next month").click();
        await button("Advance Month").click();
        let writes = 0;
        await page.route("**/api/account/simulations/*", async (route) => {
          if (route.request().method() !== "POST") return route.continue();
          writes++;
          const response = await route.fetch();
          expect(response.ok()).toBeTruthy();
          await route.abort("failed");
        });
        await button("Confirm month").click();
        await expect(
          page.getByText("Saved · running · Revision 14"),
        ).toBeVisible();
        await expect(
          page.getByText(/Latest checkpoint reloaded/),
        ).toBeVisible();
        expect(writes).toBe(1);
        await page.unroute("**/api/account/simulations/*");
        await go("Transactions");
        await expect(page.locator("#life-transactions")).toContainText(
          "principal repayment",
        );
        await button("Review next month").click();
        await button("Advance Month").click();
        // Refresh while the final write is in flight from the browser's perspective.
        // Wait for durable commit so the assertion does not depend on server speed.
        let committed = false;
        await page.route("**/api/account/simulations/*", async (route) => {
          if (route.request().method() !== "POST") return route.continue();
          writes++;
          const response = await route.fetch();
          expect(response.ok()).toBeTruthy();
          committed = true;
          await page.waitForEvent("framenavigated");
          await route.abort();
        });
        await button("Confirm month").click();
        await expect.poll(() => committed).toBe(true);
        await page.reload();
        await page.unroute("**/api/account/simulations/*");
        expect(writes).toBe(2);
        await page
          .locator(".hub-row")
          .filter({ hasText: "completed · Revision 15" })
          .getByRole("button", { name: "Open session" })
          .click();
        const final = page.getByRole("region", { name: "Final summary" });
        await expect(final).toContainText("₹1000.00");
        await expect(button("Review next month")).toHaveCount(0);
        const original = page.viewportSize();
        await page.setViewportSize({ width: 768, height: 1024 });
        await audit(page);
        if (original) await page.setViewportSize(original);
        await page.reload();
        await page.getByText("Create a life session").press("Enter");
        await page.getByLabel("Enable dynamic life events").check();
        await page.getByLabel("Simulation start date").fill("2028-01-01");
        await button("Create session").press("Enter");
        await button("Prepare session").click();
        await button("Start session").click();
        await button("Review next month").click();
        await expect(
          page.getByRole("region", { name: "Life event", exact: true }),
        ).toBeVisible();
        await audit(page);
        const interrupted = await page
          .getByText(/This period will pause/)
          .isVisible();
        await button("Advance Month").click();
        await button("Confirm month").click();
        if (interrupted) {
          await auditAfterDecision();
        }
        async function auditAfterDecision() {
          await expect(button("Record the unpaid bill")).toBeVisible();
          await page.reload();
          await page
            .locator(".hub-row")
            .filter({ hasText: "decision required" })
            .getByRole("button", { name: "Open session" })
            .click();
          await expect(button("Record the unpaid bill")).toBeVisible();
          await page
            .locator("summary")
            .filter({ hasText: "Financial Health" })
            .press("Enter");
          await expect(
            page.getByText(/Complete a full decision cycle/),
          ).toBeVisible();
          await audit(page);
          await button("Record the unpaid bill").press("Enter");
          await button("Confirm decision").press("Enter");
          await page
            .getByText(/Financial recovery · at period close/)
            .press("Enter");
          await expect(
            page.getByRole("heading", { name: /Outstanding event obligation/ }),
          ).toBeVisible();
          await expect(
            page.getByRole("region", { name: "Simulation history" }),
          ).toHaveCount(1);
          await page
            .getByText("Decision Timeline", { exact: true })
            .press("Enter");
          await page.getByLabel("Activity category").selectOption("decision");
          await button("Show activity").click();
          await page
            .locator("summary")
            .filter({ hasText: "· resolved" })
            .press("Enter");
          await expect(page.getByText("Immediate impact · INR")).toBeVisible();
          await audit(page);
        }
        await expect(page.getByText("Last saved month")).toBeVisible();
        await page
          .locator("summary")
          .filter({ hasText: "Financial Health" })
          .press("Enter");
        await expect(page.getByText("Component evidence")).toBeVisible();
        await page
          .locator("summary")
          .filter({ hasText: "Debt management ·" })
          .press("Enter");
        await audit(page);
        await button("View period 1 activity").press("Enter");
        await expect(page.getByLabel("Period number")).toHaveValue("1");
        await expect(overview).toContainText("life-session-v7");
        await go("Marketplace");
        await expect(market).toContainText("6 instruments · catalogue-v1");
        await expect(search).toHaveValue("");
        await market.getByLabel("Compare SIM-ARC").check();
        await page.route(
          "**/observations/edu-003?*",
          async (route) => {
            const response = await route.fetch();
            const series = await response.json();
            await route.fulfill({
              response,
              json: {
                ...series,
                latest: null,
                status: "missing observation",
                gaps: [series.cutoff.slice(0, 10)],
                observations: [],
              },
            });
          },
          { times: 1 },
        );
        await market
          .locator("summary")
          .filter({ hasText: "SIM-ARC" })
          .press("Enter");
        await market
          .getByRole("button", { name: "View synthetic data" })
          .click();
        await expect(market).toContainText("No eligible observation available");
        await expect(market.getByRole("img")).toHaveCount(0);
        await expect(final).toHaveCount(0);
        await page
          .locator(".hub-row")
          .filter({ hasText: "completed · Revision 15" })
          .getByRole("button", { name: "Open session" })
          .click();
        await expect(overview).toContainText("life-session-v6");
        await expect(final).toContainText("₹1000.00");
        await expect(market).not.toHaveAttribute("open", "");
        await expect(page.locator("#life-decisions")).not.toHaveAttribute(
          "open",
          "",
        );
        await page.reload();
        await page.getByText("Create a life session").press("Enter");
        await page.getByLabel(/Enable virtual investments/).check();
        await page.getByLabel("Simulation start date").fill("2028-01-31");
        await button("Create session").press("Enter");
        await expect(overview).toContainText("life-session-v8");
        await button("Prepare session").click();
        await button("Start session").click();
        await expect(
          page.getByText("Saved · running · Revision 2"),
        ).toBeVisible();
        await go("Life portfolio");
        const confirmTrade = async (rev: number, sip = false) => {
          await button(sip ? "Confirm SIP" : "Confirm investment").press(
            "Enter",
          );
          await button(sip ? "Commit SIP" : "Commit investment").press("Enter");
          await expect(
            page.getByText(`Saved · running · Revision ${rev}`),
          ).toBeVisible();
          await go("Life portfolio");
          await expect(portfolio).toContainText("Active virtual account");
        };
        await button("Review activation").press("Enter");
        await confirmTrade(3);
        await portfolio.getByLabel("Investment amount (₹)").fill("5000");
        await button("Preview investment").press("Enter");
        await confirmTrade(4);
        await portfolio
          .getByRole("combobox", { name: "Investment action" })
          .selectOption("buy");
        await portfolio.getByLabel("Order entry").selectOption("quantity");
        await portfolio.getByLabel("Investment quantity").fill("2");
        await button("Preview investment").press("Enter");
        await confirmTrade(5);
        await portfolio.getByText(/Monthly SIPs/).press("Enter");
        await portfolio.getByLabel("Monthly SIP amount (₹)").fill("500");
        await button("Review new SIP").click();
        await confirmTrade(6, true);
        await portfolio.getByText(/Monthly SIPs/).press("Enter");
        await button("Review due installment").click();
        await confirmTrade(7, true);
        await portfolio.getByText("Portfolio value history").press("Enter");
        await expect(portfolio.getByRole("img")).toBeVisible();
        await expect(portfolio).toContainText("executed");
        await audit(page);
        await portfolio
          .getByRole("combobox", { name: "Investment action" })
          .selectOption("redeem");
        await portfolio.getByLabel("Investment quantity").fill("1");
        await button("Preview investment").click();
        await confirmTrade(8);
        await expect(portfolio).toContainText("Realized result");
        // Choose a real decision-bearing fixture by inspecting previews. Never edit a seed.
        for (let candidate = 0; candidate < 40; candidate++) {
          await page.goto("/saved-simulations");
          await page.reload();
          await page.getByText("Create a life session").press("Enter");
          await page.getByLabel(/Enable virtual investments/).check();
          await page.getByLabel(/Automatic monthly SIPs/).check();
          await page.getByLabel("Enable dynamic life events").check();
          await page.getByLabel("Simulation start date").fill("2028-01-01");
          await button("Create session").click();
          await expect(overview).toContainText("life-session-v9");
          await button("Prepare session").click();
          await button("Start session").click();
          await button("Review next month").click();
          await expect(button("Advance Month")).toBeVisible();
          if (await page.getByText(/This period will pause/).isVisible()) break;
        }
        await expect(page.getByText(/This period will pause/)).toBeVisible();
        await go("Life portfolio");
        await button("Review activation").press("Enter");
        await confirmTrade(3);
        await portfolio.getByLabel("Investment amount (₹)").fill("8000");
        await button("Preview investment").press("Enter");
        await confirmTrade(4);
        await go("Marketplace");
        await market
          .locator("summary")
          .filter({ hasText: "SIM-LOOM" })
          .press("Enter");
        await button("Buy SIM-LOOM").press("Enter");
        await portfolio.getByLabel("Order entry").selectOption("quantity");
        await portfolio.getByLabel("Investment quantity").fill("3");
        await button("Preview investment").click();
        await confirmTrade(5);
        await portfolio.getByText("Monthly SIPs · SIM-GROVE").press("Enter");
        await portfolio.getByLabel("Monthly SIP amount (₹)").fill("500");
        await button("Review new SIP").click();
        await confirmTrade(6, true);
        await expect(button("Review due installment")).toHaveCount(0);
        await button("Pause session").press("Enter");
        await button("Resume session").press("Enter");
        await expect(
          page.getByText("Saved · running · Revision 8"),
        ).toBeVisible();
        let revision = 8;
        async function closePeriod(last = false) {
          await go("Controls");
          await button("Review next month").click();
          await expect(button("Advance Month")).toBeVisible();
          const decision = await page
            .getByText(/This period will pause/)
            .isVisible();
          await button("Advance Month").click();
          await button("Confirm month").click();
          revision++;
          if (decision) {
            await expect(button("Record the unpaid bill")).toBeVisible();
            await button("Record the unpaid bill").press("Enter");
            await button("Confirm decision").press("Enter");
            revision++;
          }
          await expect(
            page.getByText(
              `Saved · ${last ? "completed" : "running"} · Revision ${revision}`,
            ),
          ).toBeVisible();
          await go("Life portfolio");
          await expect(portfolio).toContainText("Processed at close");
        }
        await closePeriod();
        expect(revision).toBe(10);
        await portfolio
          .locator("summary")
          .filter({ hasText: "SIM-GROVE", hasNotText: "Monthly SIPs" })
          .first()
          .press("Enter");
        await expect(
          portfolio.getByRole("heading", { name: "Remaining FIFO lots" }),
        ).toBeVisible();
        await portfolio.getByText("Portfolio value history").press("Enter");
        await portfolio
          .getByLabel("Chart series")
          .selectOption("holding_value");
        await expect(portfolio.getByRole("img")).toBeVisible();
        await portfolio.getByLabel("Sort holdings").selectOption("value");
        await portfolio.getByLabel("Find holdings").fill("Loomfin");
        await portfolio.getByLabel("Search receipts").fill("executed");
        await audit(page);
        await button("Redeem SIM-LOOM").click();
        await portfolio.getByLabel("Investment quantity").fill("1");
        await button("Preview investment").click();
        await confirmTrade(++revision);
        await portfolio
          .getByRole("combobox", { name: "Investment action" })
          .selectOption("withdraw");
        await portfolio.getByLabel("Investment amount (₹)").fill("500");
        await button("Preview investment").click();
        await confirmTrade(++revision);
        await closePeriod();
        await closePeriod(true);
        await page.reload();
        await page
          .locator(".hub-row")
          .filter({ hasText: `completed · Revision ${revision}` })
          .first()
          .getByRole("button", { name: "Open session" })
          .click();
        await expect(final).toBeVisible();
        await go("Life portfolio");
        await expect(portfolio).toContainText("Processed at close");
        await portfolio.getByText("Monthly SIPs · SIM-GROVE").press("Enter");
        await expect(portfolio).toContainText("3 executed");
        await expect(button("Preview investment")).toHaveCount(0);
        await audit(page);

        await page.goto("/dashboard");
        await page.goBack();
        await expect(page.getByText("Financial life sessions")).toBeVisible();
        await page.goForward();
        await expect(page).toHaveURL(/dashboard/);
        await page.goto("/profile");
        await other.goto("/simulation/new");
        await expect(
          other.getByLabel("Opening balances").locator("option:checked"),
        ).toContainText("Mira");
        await other.getByText("Start run", { exact: true }).click();
        await expect(other.locator(".life-strip")).toContainText("40,000.01");
        await page.getByRole("link", { name: "Edit profile" }).click();
        await next.click();
        await next.click();
        await page.getByLabel("Starting capital").fill("50000");
        await next.click();
        await button("Review setup").click();
        await button("Save new version").click();
        await page
          .getByRole("link", { name: "Manage account profiles" })
          .click();
        await expect(
          page.getByText("Mira · v2", { exact: true }),
        ).toBeVisible();
        await other.reload({ timeout: 30000 });
        await expect(
          other.getByText(/Frozen account profile · Mira · v1/),
        ).toBeVisible();
        await expect(other.locator(".life-strip")).toContainText("40,000.01");
        await button("Duplicate").click();
        await page.getByText("Mira (copy) · v1", { exact: true }).waitFor();
        await button("Make active").click();
        await expect(
          page.getByLabel("Life profile").locator("option:checked"),
        ).toContainText("Mira (copy)");
        await other.goto("/profile");
        await expect(
          other.getByLabel("Life profile").locator("option:checked"),
        ).toContainText("Mira (copy)");
        const copy = page
          .getByRole("article")
          .filter({ hasText: "Mira (copy)" });
        await copy.getByRole("button", { name: "Archive" }).click();
        await copy.getByRole("button", { name: "Restore" }).waitFor();
        await copy.getByRole("button", { name: "Delete profile" }).click();
        await button("Delete").click();
        await expect(
          page.getByText("Mira (copy) · v1", { exact: true }),
        ).toHaveCount(0);
        await expect(
          page.getByText("Mira · v2", { exact: true }),
        ).toBeVisible();
        await button("Make active").click();
        await expect(
          page.getByLabel("Life profile").locator("option:checked"),
        ).toContainText("Mira · v2");
        await page.goto("/budget");
        await page.getByLabel("Amount (₹)").first().fill("101.23");
        await button("Save plan").click();
        await expect(
          page.getByText(/Plan saved to your account/),
        ).toBeVisible();
        await other.goto("/budget");
        await expect(other.getByLabel("Amount (₹)").first()).toHaveValue(
          "101.23",
        );
        await expect(
          other.getByText(/Account profile · Version 3/),
        ).toBeVisible();
        await page.goto("/dashboard");
        await expect(page.locator(".metrics")).toContainText("39,997.79");
        await expect(page.getByText(/Frozen profile v1/)).toBeVisible();
        await audit(page);
        const secondEmail = `${randomToken()}@example.test`;
        const otherAuth = storage(pool, "");
        otherAuth.verify("email", secondEmail, secondEmail);
        const secondUser = await otherAuth.adapter.createUser?.({
          id: crypto.randomUUID(),
          email: secondEmail,
          emailVerified: new Date(),
          name: "Other student",
        });
        if (!secondUser) throw Error("Second test user missing");
        await connect(page, secondUser.id, otherAuth);
        await page.evaluate(() => window.dispatchEvent(new Event("focus")));
        await expect(page.getByText(/No active account profile/)).toBeVisible({
          timeout: 15000,
        });
        await expect(page.locator("body")).not.toContainText("Mira");
        await expect(page.locator(".metrics")).toHaveCount(0);
        await page.context().clearCookies({ name: "finlit_session" });
        await page.evaluate(() => window.dispatchEvent(new Event("focus")));
        await expect(page).toHaveURL(/login\?expired=1/);
        expect(
          await page.evaluate(() =>
            Object.keys(localStorage).filter((key) =>
              key.startsWith("finlit.plan."),
            ),
          ),
        ).toEqual([]);
      } finally {
        await other.context().close();
      }
    } finally {
      await pool.end();
    }
  });
}
