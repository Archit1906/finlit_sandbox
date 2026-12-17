import { expect, test } from "@playwright/test";
test("serves the foundation and exposes a keyboard-accessible health link", async ({
  page,
}) => {
  await page.goto("/foundation");
  await expect(
    page.getByRole("heading", { name: "FinLit Sandbox" }),
  ).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Open API health check" }),
  ).toBeFocused();
});
