import { cookies } from "next/headers";
import Link from "next/link";
import { configuration, database } from "./settings";
import { storage } from "./adapter";
import { SignIn } from "./sign-in";

export async function signedIn() {
  const jar = await cookies();
  const config = configuration();
  if (!config) return false;
  const token = jar.get(config.cookie)?.value;
  if (!token) return false;
  try {
    return !!(await storage(database(), "").session(token));
  } catch {
    return null;
  }
}

export async function Entry({ register = false }: { register?: boolean }) {
  const active = await signedIn();
  return (
    <section className="public-wrap reading" aria-label="Account access">
      {!configuration() ? (
        <p>
          Account sign-in is unavailable. You can still practise as a guest.
        </p>
      ) : active === null ? (
        <p role="alert">Unable to verify your session. Please reload.</p>
      ) : active ? (
        <Link className="action" href="/account">
          Manage account and sign out
        </Link>
      ) : (
        <SignIn
          register={register}
          expired={(await cookies()).has(configuration()?.cookie ?? "")}
        />
      )}
    </section>
  );
}
