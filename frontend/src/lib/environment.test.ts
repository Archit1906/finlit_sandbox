import { expect, test } from "vitest";
import { healthUrl } from "./environment";
test("preserves the version prefix and removes a trailing slash", () => {
  expect(healthUrl("https://example.test/api/v1/")).toBe(
    "https://example.test/api/v1/health",
  );
});
test.each([
  "file:///tmp/api",
  "https://user@example.test/api",
  "https://example.test/?q=1",
  "bad",
])("rejects invalid API base %s", (base) => {
  expect(() => healthUrl(base)).toThrow();
});
