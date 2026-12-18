// A tab that loaded an older book must not submit its commands to a new owner.
const contexts = new Map<string, string>();
export async function privateRequest(path: string, options: RequestInit) {
  const domain = path.startsWith("/api/markets")
    ? "practice"
    : path.startsWith("/api/education/catalog") ||
        path.startsWith("/api/education/answer")
      ? "learning"
      : "life";
  const headers = new Headers(options.headers);
  const previous = contexts.get(domain);
  if (options.method === "POST" && previous)
    headers.set("X-FinLit-Context", previous);
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401) window.location.replace("/login?expired=1");
  const current = response.headers.get("X-FinLit-Context");
  if (response.ok && current) contexts.set(domain, current);
  return response;
}
