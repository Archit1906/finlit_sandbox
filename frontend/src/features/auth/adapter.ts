import { createHash, randomBytes } from "node:crypto";
import type { Adapter } from "next-auth/adapters";
import type { Pool } from "pg";

export const digest = (value: string) =>
  createHash("sha256").update(value).digest("hex");
export const randomToken = () => randomBytes(32).toString("base64url");
const fields =
  'id,display_name AS name,verified_email AS email,updated_at AS "emailVerified"';

// Request-local binding. The adapter never persists OAuth credentials or accepts
// an identity from form fields. Auth.js calls signIn after verifying the grant.
export function storage(pool: Pool, browser: string) {
  let verified:
    { provider: string; subject: string; email: string } | undefined;
  async function one(sql: string, params: unknown[]) {
    return (await pool.query(sql, params)).rows[0] ?? null;
  }
  function requireIdentity() {
    if (!verified) throw new Error("Missing verified identity");
    return verified;
  }
  async function lookup(provider: string, subject: string) {
    return one(
      `SELECT ${fields} FROM app_users WHERE id=(
     SELECT user_id FROM user_identities WHERE provider=$1 AND subject=$2)`,
      [provider, subject],
    );
  }
  async function session(sessionToken: string) {
    const row = await one(
      `SELECT ${fields} FROM app_users WHERE status='active' AND id=(
      SELECT user_id FROM app_sessions WHERE digest=$1 AND revoked_at IS NULL AND expires_at>now())`,
      [digest(sessionToken)],
    );
    if (!row) return null;
    const current = await one(
      "SELECT expires_at AS expires FROM app_sessions WHERE digest=$1 AND revoked_at IS NULL AND expires_at>now()",
      [digest(sessionToken)],
    );
    return current
      ? {
          user: row,
          session: { sessionToken, userId: row.id, expires: current.expires },
        }
      : null;
  }
  const adapter: Adapter = {
    getUser: (id) => one(`SELECT ${fields} FROM app_users WHERE id=$1`, [id]),
    getUserByEmail: (email) =>
      verified?.provider === "google"
        ? Promise.resolve(null)
        : lookup("email", email),
    getUserByAccount: ({ provider, providerAccountId }) =>
      lookup(provider, providerAccountId),
    async createUser(user) {
      const { provider, subject, email } = requireIdentity();
      // Either both inserts commit or neither does, including concurrent registrations.
      return one(
        `WITH created AS (
       INSERT INTO app_users(display_name,verified_email) VALUES($1,$2) RETURNING *
     ), linked AS (
       INSERT INTO user_identities(provider,subject,user_id) SELECT $3,$4,id FROM created
     ) SELECT ${fields} FROM created`,
        [
          user.name?.trim().slice(0, 100) || email.split("@")[0].slice(0, 100),
          email,
          provider,
          subject,
        ],
      );
    },
    async linkAccount(account) {
      const { provider, subject } = requireIdentity();
      if (
        provider !== account.provider ||
        subject !== account.providerAccountId ||
        (await lookup(provider, subject))?.id !== account.userId
      )
        throw new Error("Link denied");
    },
    async updateUser({ id }) {
      const { provider, subject } = requireIdentity();
      if ((await lookup(provider, subject))?.id !== id)
        throw new Error("Update denied");
      return one(
        `UPDATE app_users SET updated_at=now() WHERE id=$1 RETURNING ${fields}`,
        [id],
      );
    },
    async createSession(input) {
      const { provider, subject, email } = requireIdentity();
      const row = await one(
        `WITH verified AS (
       UPDATE app_users SET updated_at=now(),verified_email=$4 WHERE status='active' AND id=$1
       AND id=(SELECT user_id FROM user_identities WHERE provider=$2 AND subject=$3) RETURNING id
     ) INSERT INTO app_sessions(user_id,digest,expires_at)
       SELECT id,$5,now()+interval '8 hours' FROM verified RETURNING id`,
        [input.userId, provider, subject, email, digest(input.sessionToken)],
      );
      if (!row) throw new Error("Session denied");
      return input;
    },
    getSessionAndUser: session,
    async updateSession({ sessionToken }) {
      return (await session(sessionToken))?.session ?? null;
    },
    async deleteSession(token) {
      await pool.query(
        "UPDATE app_sessions SET revoked_at=now() WHERE digest=$1 AND revoked_at IS NULL",
        [digest(token)],
      );
    },
    async createVerificationToken(input) {
      if (!browser) throw new Error("Missing browser binding");
      await pool.query(
        "INSERT INTO email_challenges(identifier,token,expires) VALUES($1,$2,$3)",
        [input.identifier, digest(input.token + browser), input.expires],
      );
      return input;
    },
    async useVerificationToken({ identifier, token }) {
      if (!browser) return null;
      return one(
        "DELETE FROM email_challenges WHERE identifier=$1 AND token=$2 AND expires>now() RETURNING identifier,expires,token",
        [identifier, digest(token + browser)],
      );
    },
  };
  return {
    adapter,
    session,
    verify(provider: string, subject: string, email: string) {
      verified = { provider, subject, email };
    },
  };
}

export async function allow(pool: Pool, key: string, limit: number) {
  const result = await pool.query(
    `INSERT INTO auth_limits(bucket,until_at,hits)
 VALUES ($1,now()+interval '15 minutes',1) ON CONFLICT(bucket) DO UPDATE SET
 hits=CASE WHEN auth_limits.until_at<=now() THEN 1 ELSE auth_limits.hits+1 END,
 until_at=CASE WHEN auth_limits.until_at<=now() THEN excluded.until_at ELSE auth_limits.until_at END
 RETURNING hits`,
    [digest(key)],
  );
  return result.rows[0].hits <= limit;
}
