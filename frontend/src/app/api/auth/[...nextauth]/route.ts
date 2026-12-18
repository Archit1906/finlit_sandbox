import NextAuth from "next-auth";
import Google from "next-auth/providers/google";
import Resend from "next-auth/providers/resend";
import { NextResponse, type NextRequest } from "next/server";
import { allow, randomToken, storage } from "@/features/auth/adapter";
import { configuration, database } from "@/features/auth/settings";

const paths = [
  "/csrf",
  "/signin/google",
  "/signin/resend",
  "/callback/google",
  "/callback/resend",
];
function denied(status: number) {
  return NextResponse.json(
    { error: "Sign-in unavailable." },
    { status, headers: { "Cache-Control": "no-store" } },
  );
}
async function handle(req: NextRequest) {
  const config = configuration();
  if (!config) return denied(503);
  const { origin, cookie, binding, secure } = config;
  const action = req.nextUrl.pathname.slice("/api/auth".length);
  const post = req.method === "POST";
  if (!paths.includes(action) || post !== action.startsWith("/signin/"))
    return denied(404);
  if (
    req.headers.get("host") !== new URL(origin).host ||
    (post &&
      (req.nextUrl.search !== "" ||
        req.headers.get("origin") !== origin ||
        req.headers.get("sec-fetch-site") === "cross-site" ||
        !req.headers
          .get("content-type")
          ?.startsWith("application/x-www-form-urlencoded")))
  )
    return denied(403);
  const emailStart = action === "/signin/resend";
  const browser = emailStart
    ? randomToken()
    : (req.cookies.get(binding)?.value ?? "");
  try {
    const pool = database();
    const store = storage(pool, browser);
    if (action !== "/csrf") {
      if (!(await allow(pool, `total:${action}`, 300))) return denied(429);
      const existing = req.cookies.get(cookie)?.value;
      if (existing && (await store.session(existing)))
        return NextResponse.redirect(`${origin}/account`, 303);
    }
    if (post) {
      if (Number(req.headers.get("content-length")) > 4096) return denied(413);
      const form = await req.clone().formData();
      if (
        [...form.keys()].some(
          (key) => !["csrfToken", "email", "callbackUrl"].includes(key),
        )
      )
        return denied(422);
      if (emailStart && form.getAll("email").length !== 1) return denied(422);
      const email = String(form.get("email") ?? "")
        .trim()
        .toLowerCase();
      if (emailStart) {
        if (
          email.length > 254 ||
          !/^[a-z0-9_+.-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$/.test(email)
        )
          return denied(422);
        if (!(await allow(pool, `mail:${email}`, 4))) return denied(429);
      }
    }
    const { handlers } = NextAuth({
      trustHost: true,
      useSecureCookies: secure,
      adapter: store.adapter,
      logger: {
        error() {
          console.error("Authentication failed");
        },
        warn() {
          console.warn("Authentication warning");
        },
        debug() {},
      },
      providers: [
        Google({
          clientId: process.env.AUTH_GOOGLE_ID,
          clientSecret: process.env.AUTH_GOOGLE_SECRET,
          checks: ["pkce", "state", "nonce"],
        }),
        Resend({
          apiKey: process.env.AUTH_RESEND_KEY,
          from: process.env.AUTH_EMAIL_FROM,
          maxAge: 600,
        }),
      ],
      session: {
        strategy: "database",
        maxAge: 86400,
        generateSessionToken: randomToken,
      },
      cookies: {
        sessionToken: {
          name: cookie,
          options: { httpOnly: true, secure, sameSite: "lax", path: "/" },
        },
      },
      pages: {
        error: "/login",
        signIn: "/login",
        verifyRequest: "/login?sent=1",
      },
      callbacks: {
        redirect() {
          return `${origin}/account`;
        },
        signIn({ account, profile, user, email }) {
          if (email?.verificationRequest) return true;
          if (
            account?.provider === "google" &&
            profile?.email_verified === true &&
            profile.email &&
            profile.sub === account.providerAccountId
          ) {
            store.verify("google", account.providerAccountId, profile.email);
            return true;
          }
          if (
            account?.provider === "resend" &&
            user.email &&
            user.email === account.providerAccountId
          ) {
            store.verify("email", user.email, user.email);
            return true;
          }
          return false;
        },
      },
    });
    const response = await (post ? handlers.POST(req) : handlers.GET(req));
    const result = new NextResponse(response.body, {
      status: response.status,
      headers: response.headers,
    });
    result.headers.set("Cache-Control", "private, no-store");
    result.headers.set("Referrer-Policy", "no-referrer");
    if (emailStart)
      result.cookies.set(binding, browser, {
        secure,
        httpOnly: true,
        sameSite: "lax",
        path: "/",
        maxAge: 600,
      });
    return result;
  } catch {
    return denied(503);
  }
}
export { handle as GET, handle as POST };
