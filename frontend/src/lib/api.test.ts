import { afterEach, expect, it, vi } from "vitest";
import { get, post, queries } from "./api";

afterEach(() => {
  queries.clear();
  vi.unstubAllGlobals();
});

it("binds a financial write to the original workspace and never replays a failed POST", async () => {
  const fetcher = vi.fn(async (url: string, init: RequestInit) => {
    if (url === "/api/account/identity")
      return Response.json({
        session_id: null,
        expires_at: null,
        contexts: {},
      });
    if (init.method === "GET")
      return Response.json(
        { revision: 3 },
        { headers: { "X-FinLit-Context": "workspace-a" } },
      );
    throw new TypeError("connection dropped after submit");
  });
  vi.stubGlobal("fetch", fetcher);
  await get("markets/stocks");
  await expect(
    post("markets/stocks", { action: "submit", revision: 3 }),
  ).rejects.toMatchObject({ status: 0 });
  const writes = fetcher.mock.calls.filter(
    ([, init]) => init.method === "POST",
  );
  expect(writes).toHaveLength(1);
  const headers = new Headers(writes[0][1].headers);
  expect(headers.get("X-FinLit-Context")).toBe("workspace-a");
  expect(headers.get("X-FinLit-Session")).toBe("guest");
});

it("does not treat a stale simulation revision as a different user", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      url.endsWith("/identity")
        ? Response.json({ session_id: null, expires_at: null, contexts: {} })
        : Response.json(
            {
              error: {
                message:
                  "Session changed. Reload the latest checkpoint before retrying.",
              },
            },
            { status: 409 },
          ),
    ),
  );
  await expect(
    post("account/simulations/example", { revision: 1 }),
  ).rejects.toMatchObject({
    status: 409,
    message: expect.stringContaining("latest checkpoint"),
  });
});

it("propagates cancellation without replaying a read", async () => {
  const controller = new AbortController();
  const fetcher = vi.fn(async () => Response.json({ id: "discard" }));
  vi.stubGlobal("fetch", fetcher);
  controller.abort();
  await expect(
    get("education/directory", { public: true, signal: controller.signal }),
  ).rejects.toMatchObject({ name: "AbortError" });
  expect(fetcher.mock.calls.length).toBeLessThanOrEqual(1);
});
