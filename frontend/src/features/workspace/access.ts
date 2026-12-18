// No trusted staff principal exists yet. Never accept browser-supplied roles.
export function denyStaffAccess(area: "Faculty" | "Administration") {
  return new Response(
    `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>Access restricted | FinLit Sandbox</title></head><body><main><h1>${area} access restricted</h1><p>This workspace requires a verified staff account. Staff sign-in is unavailable.</p><a href="/workspace">Return to workspace</a></main></body></html>`,
    {
      status: 403,
      headers: {
        "Content-Type": "text/html; charset=utf-8",
        "Cache-Control": "private, no-store",
        "Content-Security-Policy":
          "default-src 'none'; base-uri 'none'; frame-ancestors 'none'",
      },
    },
  );
}
