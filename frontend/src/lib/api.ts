import { QueryClient, queryOptions } from "@tanstack/react-query";
import { create } from "zustand";

type Domain = "life" | "practice" | "learning";
type Identity = {
  session_id: string | null;
  expires_at: string | null;
  contexts: Partial<Record<Domain, string>>;
};
type Options = {
  signal?: AbortSignal;
  session?: string;
  public?: boolean;
  validation?: string;
};
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}
export const queries = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      networkMode: "always",
      gcTime: 0,
      refetchOnWindowFocus: false,
    },
    mutations: { retry: false, networkMode: "always" },
  },
});
export const useConnection = create<{
  offline: boolean;
  checking: boolean;
  blocked: boolean;
}>(() => ({ offline: false, checking: false, blocked: false }));
let actor: Identity | undefined;
let pending: Promise<Identity> | undefined;
let expiry: ReturnType<typeof setTimeout> | undefined;
let stopped = false;
const lifetime = new AbortController();
const markers = new Map<Domain, string>();
let channel: BroadcastChannel | undefined;
const root = "/api/";

function domain(path: string): Domain | undefined {
  if (
    path.startsWith("markets/") ||
    path.startsWith("account/wallets/practice/")
  )
    return "practice";
  if (/^education\/(answer|catalog)/.test(path)) return "learning";
  if (/^(life|education\/mentor|account\/(wallets|simulations))/.test(path))
    return "life";
}
function resource(path: string) {
  return path.startsWith("account/")
    ? path.split("/")[1].split("?")[0]
    : path.split("/")[0];
}
function dispose() {
  if (stopped) return;
  stopped = true;
  document.body.hidden = true;
  lifetime.abort();
  queries.clear();
  markers.clear();
  actor = undefined;
  clearTimeout(expiry);
}
function clear(expired = false) {
  dispose();
  if (expired) location.replace("/login?expired=1");
  else location.reload();
}
export function leave(destination: string) {
  channel?.postMessage({ identity: true });
  dispose();
  location.replace(destination);
}
async function transport(path: string, init: RequestInit) {
  const signal = init.signal
    ? AbortSignal.any([init.signal, lifetime.signal])
    : lifetime.signal;
  try {
    const result = await fetch(root + path, {
      ...init,
      signal,
      credentials: "same-origin",
      cache: "no-store",
    });
    signal.throwIfAborted();
    useConnection.setState({ offline: false });
    return result;
  } catch (error) {
    if (signal.aborted) throw error;
    useConnection.setState({ offline: true });
    throw new ApiError(
      0,
      init.method === "POST"
        ? "Could not confirm this request. Refresh to check before trying again."
        : "Service unavailable. Check your connection and retry.",
    );
  }
}
async function check(response: Response, options: Options = {}) {
  if (response.ok) return;
  const status = response.status;
  const detail = await response.json().catch(() => null);
  const reason = detail?.error?.message;
  if (!options.public) {
    if (status === 401) clear(true);
    if (
      status === 409 &&
      /^(Session|Workspace) changed\. Reload before continuing\.$/.test(
        reason ?? "",
      )
    )
      clear();
  }
  const message =
    status === 401
      ? "Session expired. Sign in again."
      : status === 429
        ? "Too many requests. Try again later."
        : status >= 500
          ? "Service unavailable. Refresh to check the latest saved state."
          : status === 422 && options.validation
            ? options.validation
            : typeof reason === "string"
              ? reason
              : "Request failed. Reload and try again.";
  throw new ApiError(status, message);
}
export function identity(refresh = false): Promise<Identity> {
  if (pending) return pending;
  if (actor && !refresh) return Promise.resolve(actor);
  if (!actor) useConnection.setState({ checking: true });
  pending = (async () => {
    const response = await transport("account/identity", {});
    await check(response);
    const next: Identity = await response.json();
    if (
      actor &&
      (actor.session_id !== next.session_id ||
        JSON.stringify(actor.contexts) !== JSON.stringify(next.contexts))
    ) {
      clear(!!actor?.session_id && !next.session_id);
      throw new ApiError(409, "Session changed.");
    }
    lifetime.signal.throwIfAborted();
    if (!actor && next.session_id) channel?.postMessage({ identity: true });
    actor = next;
    clearTimeout(expiry);
    if (next.expires_at) {
      const remaining = Date.parse(next.expires_at) - Date.now();
      if (remaining <= 0) {
        clear(true);
        throw new ApiError(401, "Session expired.");
      }
      expiry = setTimeout(() => clear(true), Math.min(remaining, 2147483647));
    }
    useConnection.setState({ blocked: false });
    return next;
  })().finally(() => {
    pending = undefined;
    useConnection.setState({ checking: false });
  });
  return pending;
}
function invalidate(tag: string, peers = false) {
  const tags =
    tag === "profiles"
      ? ["profiles", "wallets", "simulations"]
      : tag === "markets"
        ? ["markets", "wallets"]
        : [tag];
  for (const key of tags)
    void queries.invalidateQueries({
      queryKey: [key],
      refetchType: peers ? "active" : "none",
    });
}
export function monitor() {
  const verify = () => {
    if (!actor || stopped || document.hidden) return;
    void identity(true)
      .catch(() => {
        if (actor?.session_id) useConnection.setState({ blocked: true });
      })
      .finally(() => {
        if (!stopped && !document.hidden) document.body.hidden = false;
      });
  };
  const visibility = () => {
    if (document.hidden && actor?.session_id) document.body.hidden = true;
    else verify();
  };
  const restore = (e: PageTransitionEvent) => {
    if (e.persisted) clear();
  };
  const hide = (e: PageTransitionEvent) => {
    if (e.persisted) document.body.hidden = true;
  };
  if (typeof BroadcastChannel !== "undefined") {
    channel = new BroadcastChannel("finlit-invalidation");
    channel.onmessage = ({ data }) => {
      if (data?.identity) verify();
      else if (typeof data?.tag === "string") invalidate(data.tag, true);
    };
  }
  const poll = setInterval(verify, 30000);
  window.addEventListener("focus", verify);
  window.addEventListener("online", verify);
  document.addEventListener("visibilitychange", visibility);
  window.addEventListener("pageshow", restore);
  window.addEventListener("pagehide", hide);
  return () => {
    clearInterval(poll);
    channel?.close();
    channel = undefined;
    window.removeEventListener("focus", verify);
    window.removeEventListener("online", verify);
    document.removeEventListener("visibilitychange", visibility);
    window.removeEventListener("pageshow", restore);
    window.removeEventListener("pagehide", hide);
  };
}

async function execute<T>(
  path: string,
  body: object | undefined,
  options: Options,
): Promise<T> {
  const headers = new Headers();
  const scope = domain(path);
  const form = body instanceof URLSearchParams;
  if (!options.public) {
    const current = await identity();
    const session = current.session_id ?? "guest";
    if (options.session && options.session !== session) {
      clear();
      throw new ApiError(409, "Session changed.");
    }
    headers.set("X-FinLit-Session", session);
    const marker = scope && (current.contexts[scope] ?? markers.get(scope));
    if (marker) headers.set("X-FinLit-Context", marker);
  }
  if (options.public && path === "account/logout")
    headers.set("X-FinLit-Session", "guest");
  if (form) headers.set("X-Auth-Return-Redirect", "1");
  else if (body) headers.set("Content-Type", "application/json");
  const response = await transport(path, {
    method: body ? "POST" : "GET",
    headers,
    signal: options.signal,
    body: form ? body : body ? JSON.stringify(body) : undefined,
  });
  await check(response, options);
  const marker = response.headers.get("X-FinLit-Context");
  if (scope && marker) markers.set(scope, marker);
  const value: T = await response.json();
  lifetime.signal.throwIfAborted();
  if (body && !options.public) {
    const tag = resource(path);
    invalidate(tag);
    if (["claim", "select", "logout"].includes(tag))
      channel?.postMessage({ identity: true });
    else if ((body as { action?: string }).action !== "preview")
      channel?.postMessage({ tag });
  }
  return value;
}
export function query<T>(path: string, options: Options = {}) {
  return queryOptions({
    queryKey: [resource(path), path, options.session ?? ""],
    queryFn: ({ signal }) =>
      execute<T>(path, undefined, { ...options, signal }),
  });
}
export function get<T>(path: string, options: Options = {}): Promise<T> {
  return options.signal || options.public
    ? execute<T>(path, undefined, options)
    : queries.fetchQuery(query<T>(path, options));
}
export function post<T>(path: string, body: object, options: Options = {}) {
  return execute<T>(path, body, options);
}
