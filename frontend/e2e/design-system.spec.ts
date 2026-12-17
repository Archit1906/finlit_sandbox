import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

async function audit(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags([
      "wcag2a",
      "wcag2aa",
      "wcag21a",
      "wcag21aa",
      "wcag22a",
      "wcag22aa",
    ])
    .analyze();
  expect(
    violations.map((v) => ({
      rule: v.id,
      nodes: v.nodes.map((n) => n.target),
    })),
  ).toEqual([]);
}

for (const theme of ["light", "dark"] as const) {
  test(`${theme}: control boundaries and focus rings contrast with adjacent surfaces`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: theme });
    await page.goto("/design-system");
    const pairs = await page.evaluate(() => {
      const probe = document.createElement("span");
      document.body.append(probe);
      function luminance(token: string) {
        probe.style.color = `var(--${token})`;
        const rgb = getComputedStyle(probe).color.match(/[\d.]+/g);
        if (rgb?.length !== 3) throw new Error(`Unresolved colour ${token}`);
        const [r, g, b] = rgb.map((component) => {
          const n = Number(component) / 255;
          return n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
      }
      const results = [];
      for (const mark of ["control-border", "focus-ring"]) {
        for (const surface of ["background", "surface", "secondary"]) {
          const a = luminance(mark),
            b = luminance(surface);
          results.push({
            mark,
            surface,
            ratio: (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05),
          });
        }
      }
      probe.remove();
      return results;
    });
    for (const pair of pairs)
      expect(
        pair.ratio,
        `${pair.mark} on ${pair.surface}`,
      ).toBeGreaterThanOrEqual(3);
  });
  test(`${theme}: components, validation and modal keyboard access`, async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" });
    await page.goto("/design-system");
    await expect(page.locator("html")).toHaveCSS("color-scheme", theme);
    await page.getByText("View data table", { exact: true }).click();
    await expect(
      page.getByRole("table", { name: "Sample duration" }),
    ).toBeVisible();
    const name = page.getByRole("textbox", { name: "Sample name" });
    await name.fill("");
    await page.getByRole("button", { name: "Save sample" }).click();
    await expect(name).toBeFocused();
    await expect(name).toHaveAttribute("aria-invalid", "true");
    await expect(name).toHaveAccessibleDescription(
      "Used only in this preview. Enter a sample name.",
    );
    await audit(page);
    await name.fill("Revised");
    await name.press("Enter");
    await expect(page.getByText("Sample saved: Revised")).toBeVisible();
    const trigger = page.getByRole("button", { name: "Reset sample" });
    await trigger.focus();
    await trigger.press("Enter");
    const modal = page.getByRole("alertdialog", { name: "Reset sample?" });
    const cancel = modal.getByRole("button", { name: "Cancel" });
    await expect(cancel).toBeFocused();
    await expect(cancel).toHaveCSS("outline-style", "solid");
    await expect(modal).toHaveCSS("animation-duration", "0s");
    await page.keyboard.press("Shift+Tab");
    await expect(
      modal.getByRole("button", { name: "Reset name" }),
    ).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(cancel).toBeFocused();
    await audit(page);
    await page.keyboard.press("Escape");
    await expect(trigger).toBeFocused();
    await expect(name).toHaveValue("Revised");
    await trigger.press("Enter");
    await modal.getByRole("button", { name: "Reset name" }).click();
    await expect(name).toHaveValue("Baseline");
    await expect(trigger).toBeFocused();
  });
  test(`${theme}: narrow reflow and accessible controls`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 720 });
    await page.emulateMedia({ colorScheme: theme });
    await page.goto("/design-system");
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(320);
    for (const control of await page
      .locator("select,input,button,summary")
      .all()) {
      if (await control.isVisible()) {
        const box = await control.boundingBox();
        expect(box?.height).toBeGreaterThanOrEqual(24);
        expect(box?.width).toBeGreaterThanOrEqual(24);
      }
    }
    await audit(page);
  });
}
test("explicit theme survives reload and System follows the device", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/design-system");
  const theme = page.getByRole("combobox", { name: "Theme" });
  await theme.selectOption("light");
  await page.reload();
  await expect(theme).toHaveValue("light");
  await expect(page.locator("html")).toHaveCSS("color-scheme", "light");
  await theme.selectOption("dark");
  await page.emulateMedia({ colorScheme: "light" });
  await expect(page.locator("html")).toHaveCSS("color-scheme", "dark");
  await theme.selectOption("system");
  await expect(page.locator("html")).toHaveCSS("color-scheme", "light");
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("html")).toHaveCSS("color-scheme", "dark");
});
