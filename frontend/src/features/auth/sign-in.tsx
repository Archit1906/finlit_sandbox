"use client";
import { ApiError, get, post, leave } from "@/lib/api";
import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Field } from "@/components/ui/field";
import { Button } from "@/components/ui/button";

export function SignIn({
  register,
  expired,
}: {
  register: boolean;
  expired: boolean;
}) {
  const params = useSearchParams();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(
    params.has("error")
      ? "Sign-in failed or the link expired. Try again."
      : expired || params.has("expired")
        ? "Your session expired. Sign in again."
        : "",
  );
  async function start(provider: "google" | "resend", email = "") {
    setBusy(true);
    setMessage("Connecting…");
    try {
      const { csrfToken } = await get<{ csrfToken: string }>("auth/csrf", {
        public: true,
      });
      if (!csrfToken) throw Error();
      const { url } = await post<{ url: string }>(
        `auth/signin/${provider}`,
        new URLSearchParams({ csrfToken, email, callbackUrl: "/account" }),
        { public: true },
      );
      if (!url) throw Error();
      const target = new URL(url, location.origin);
      if (
        provider === "google" &&
        target.origin === "https://accounts.google.com"
      ) {
        location.assign(target);
        return;
      }
      if (
        target.origin === location.origin &&
        target.pathname === "/api/auth/verify-request"
      ) {
        setMessage(
          "Open the latest link in this browser within 10 minutes. Check spam if needed.",
        );
        return;
      }
      throw Error();
    } catch (e) {
      if (e instanceof ApiError && e.status === 429) {
        setMessage("Too many requests. Try again in 15 minutes.");
        return;
      }
      setMessage("Sign-in could not start. Check the address and try again.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <h2>{register ? "Create an account" : "Sign in"}</h2>
      <p>
        Your first verified sign-in creates an account. Always use the same
        method. Google and email accounts stay separate, even with the same
        address.
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void start(
            "resend",
            String(new FormData(event.currentTarget).get("email")),
          );
        }}
      >
        <Field
          name="email"
          type="email"
          autoComplete="email"
          maxLength={254}
          label="Email address"
          required
          hint="No password needed. Request a fresh link to regain access."
        />
        <div className="actions">
          <Button disabled={busy} type="submit">
            Email me a link
          </Button>
          <Button
            variant="secondary"
            disabled={busy}
            onClick={() => start("google")}
          >
            Continue with Google
          </Button>
        </div>
      </form>
      <p role="status">{message}</p>
      {expired && (
        <Button
          variant="secondary"
          disabled={busy}
          onClick={async () => {
            try {
              await post<{ signed_out: true }>(
                "account/logout",
                { everywhere: false },
                { public: true },
              );
              leave("/login");
            } catch {
              setMessage("Could not clear this session. Try again.");
            }
          }}
        >
          Clear expired session and practise as guest
        </Button>
      )}
    </>
  );
}
