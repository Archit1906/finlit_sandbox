import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { Pool } from "pg";
import {
  digest,
  randomToken,
  storage,
  allow,
} from "../src/features/auth/adapter";

test("account requires sign-in", async ({ page }) => {
  await page.goto("/account");
  await expect(page).toHaveURL(/\/login$/);
});

test("browser-bound email callback, protected account and logout", async ({
  page,
  context,
  baseURL,
}) => {
  test.skip(
    !process.env.FINLIT_IDENTITY_TEST_DB,
    "Needs isolated identity test configuration",
  );
  test.setTimeout(90000);
  const url = process.env.FINLIT_IDENTITY_TEST_DB;
  if (
    !baseURL ||
    !url ||
    url !== process.env.AUTH_DATABASE_URL ||
    baseURL !== process.env.AUTH_URL ||
    !process.env.AUTH_SECRET
  )
    throw Error("Use the dedicated test database and matching origin");
  const pool = new Pool({ connectionString: url });
  const binding = randomToken();
  const token = randomToken();
  const email = `practice-${randomToken().toLowerCase()}@example.test`;
  const store = storage(pool, binding);
  try {
    const run = `/api/life/${crypto.randomUUID()}`;
    expect((await page.request.get("/api/life")).ok()).toBe(true);
    const opened = await page.request.post(run, {
      headers: { Origin: baseURL },
      data: { action: "open", name: "Guest practice", source: "example" },
    });
    expect(opened.ok()).toBe(true);
    await page.goto("/login");
    await expect(page.getByLabel("Email address")).toBeVisible();
    await page.getByLabel("Email address").focus();
    await page.keyboard.press("Tab");
    await expect(
      page.getByRole("button", { name: "Email me a link" }),
    ).toBeFocused();
    const refused = await page.request.post("/api/auth/signin/resend", {
      headers: { Origin: "https://untrusted.example" },
      form: { email },
    });
    expect(refused.status()).toBe(403);
    const csrf = await page.request.get("/api/auth/csrf");
    expect((await csrf.json()).csrfToken).toBeTruthy();
    const invalid = await page.request.post(
      "/api/auth/signin/google?redirect_uri=https://untrusted.example",
      {
        headers: { Origin: baseURL },
        form: { csrfToken: "invalid" },
      },
    );
    expect(invalid.status()).toBe(403);
    const bucket = randomToken();
    expect(await allow(pool, bucket, 1)).toBe(true);
    expect(await allow(pool, bucket, 1)).toBe(false);
    // Seed a single verification challenge in place of sending an external message.
    const input = {
      identifier: email,
      token: digest(token + process.env.AUTH_SECRET),
      expires: new Date(Date.now() + 600000),
    };
    const stale = {
      ...input,
      token: digest(randomToken()),
      expires: new Date(0),
    };
    await store.adapter.createVerificationToken?.(stale);
    const consume = store.adapter.useVerificationToken;
    expect(await consume?.(stale)).toBeNull();
    await store.adapter.createVerificationToken?.(input);
    const path = `/api/auth/callback/resend?${new URLSearchParams({ email, token, callbackUrl: "/account" })}`;
    const noProof = await page.request.get(path, { maxRedirects: 0 });
    expect(noProof.headers().location).toContain("/login");
    await context.addCookies([
      {
        name: "finlit_link",
        value: binding,
        url: baseURL,
        httpOnly: true,
        sameSite: "Lax",
      },
    ]);
    await page.goto(path);
    await expect(page).toHaveURL(/\/account$/);
    await expect(page.getByText(email, { exact: false })).toBeVisible();
    const session = (await context.cookies()).find(
      (c) => c.name === "finlit_session",
    );
    expect(session?.httpOnly).toBe(true);
    expect(session?.sameSite).toBe("Lax");
    const original = await store.adapter.getUserByEmail?.(email);
    if (!original) throw Error("Email identity missing");
    const google = storage(pool, "");
    const subject = randomToken();
    google.verify("google", subject, email);
    expect(await google.adapter.getUserByEmail?.(email)).toBeNull();
    const separate = await google.adapter.createUser?.(original);
    expect(separate?.id).not.toBe(original.id);
    expect(
      (
        await google.adapter.getUserByAccount?.({
          provider: "google",
          providerAccountId: subject,
        })
      )?.id,
    ).toBe(separate?.id);
    await expect(
      Promise.resolve(
        google.adapter.createSession?.({
          userId: original.id,
          sessionToken: randomToken(),
          expires: new Date(),
        }),
      ),
    ).rejects.toThrow("Session denied");
    for (const theme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
      await page.setViewportSize({ width: 320, height: 760 });
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBeLessThanOrEqual(320);
      const result = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(result.violations.map((v) => v.id)).toEqual([]);
    }
    expect((await page.request.get(run)).status()).toBe(404);
    await page
      .getByRole("button", { name: "Claim Life simulations and branches" })
      .click();
    await page.getByRole("button", { name: "Claim records" }).click();
    await page.getByRole("button", { name: "Use this workspace" }).click();
    await expect
      .poll(async () => (await page.request.get(run)).status())
      .toBe(200);
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page).toHaveURL(/\/login$/);
    expect((await page.request.get(run)).status()).toBe(404);
    expect(await store.session(session?.value ?? "")).toBeNull();
    await page.goto(path);
    await expect(page).toHaveURL(/\/login\?error=/);
  } finally {
    await pool.end();
  }
});
