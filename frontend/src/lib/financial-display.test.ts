import { expect, test } from "vitest";
import { formatChange, formatINR } from "./financial-display";
test("formats exact server amounts using Indian grouping, sign and paise", () => {
  expect(formatINR("-9007199254740993.01")).toBe(
    "−₹9,00,71,99,25,47,40,993.01",
  );
  expect(formatINR("0")).toBe("₹0.00");
  expect(() => formatINR("1.001")).toThrow();
});
test("preserves percentage precision and labels direction", () => {
  expect(formatChange("0.0010")).toBe("+0.0010%");
  expect(formatChange("-1.00")).toBe("−1.00%");
  expect(formatChange("-0.00")).toBe("0.00%");
  expect(() => formatChange("NaN")).toThrow();
});
