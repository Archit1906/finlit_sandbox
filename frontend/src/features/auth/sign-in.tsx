"use client";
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
  async function start(provider: string, email = "") {
    setBusy(true);
    setMessage("Connecting…");
    try {
      const response = await fetch("/api/auth/csrf", { cache: "no-store" });
      const { csrfToken } = await response.json();
      if (!csrfToken) throw Error();
      const next = await fetch(`/api/auth/signin/${provider}`, {
        method: "POST",
        headers: { "X-Auth-Return-Redirect": "1" },
        body: new URLSearchParams({
          csrfToken,
          email,
          callbackUrl: "/account",
        }),
      });
      if (next.status === 429) {
        setMessage("Too many requests. Try again in 15 minutes.");
        return;
      }
      const { url } = await next.json();
      if (!next.ok || !url) throw Error();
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
    } catch {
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
              const result = await fetch("/api/account/logout", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ everywhere: false }),
              });
              if (!result.ok) throw Error();
              location.replace("/login");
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
