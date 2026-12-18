import { Pool } from "pg";

let pool: Pool | undefined;
export function database() {
  if (!pool) {
    pool = new Pool({
      connectionString: process.env.AUTH_DATABASE_URL,
      max: 5,
      connectionTimeoutMillis: 5000,
    });
    pool.on("error", () => console.error("Identity storage unavailable"));
  }
  return pool;
}

export function configuration() {
  const env = process.env;
  if (env.FINLIT_AUTH_ENABLED !== "true") return null;
  try {
    const origin = new URL(env.AUTH_URL ?? "");
    const db = new URL(env.AUTH_DATABASE_URL ?? "");
    const secure = origin.protocol === "https:";
    if (
      origin.origin !== env.AUTH_URL ||
      (!secure &&
        !/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(origin.origin)) ||
      !["postgresql:", "postgres:"].includes(db.protocol) ||
      !db.pathname.slice(1) ||
      (!["127.0.0.1", "localhost"].includes(db.hostname) &&
        db.searchParams.get("sslmode") !== "verify-full") ||
      !env.AUTH_SECRET ||
      env.AUTH_SECRET.length < 32 ||
      !env.AUTH_GOOGLE_ID ||
      !env.AUTH_GOOGLE_SECRET ||
      !env.AUTH_RESEND_KEY ||
      !env.AUTH_EMAIL_FROM
    )
      return null;
    const prefix = secure ? "__Host-" : "";
    return {
      origin: origin.origin,
      secure,
      cookie: `${prefix}finlit_session`,
      binding: `${prefix}finlit_link`,
    };
  } catch {
    return null;
  }
}
