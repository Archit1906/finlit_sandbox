"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import {
  loadProfiles,
  type SavedProfile,
  type Setup,
} from "../public/profiles";
import { Review } from "../public/review";

const labels = {
  life: "Life simulations and branches",
  practice: "Stock and crypto books",
  learning: "Learning attempts",
};
type Domain = keyof typeof labels;
type Details = {
  display_name: string;
  verified_email: string;
  session_id: string;
  expires_at: string;
  available: Domain[];
  contexts: {
    id: string;
    domain: Domain;
    selected: boolean;
    claimed: boolean;
    created_at: string;
  }[];
  drafts: { id: string; payload: Setup }[];
};

export function Account() {
  const [data, setData] = useState<Details>();
  const [profiles, setProfiles] = useState<SavedProfile[]>();
  const [message, setMessage] = useState("Checking session…");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    fetch("/api/account/me", { cache: "no-store", signal: abort.signal })
      .then(async (r) => {
        if (r.status === 401) {
          location.replace("/login?expired=1");
          return;
        }
        if (!r.ok) throw Error();
        setData(await r.json());
        setMessage("");
      })
      .catch(() => {
        if (!abort.signal.aborted)
          setMessage("Account unavailable. Reload to retry.");
      });
    try {
      setProfiles(
        loadProfiles().filter((p) => p.setup.mode === "Financial life"),
      );
    } catch {
      setProfiles(undefined);
    }
    return () => abort.abort();
  }, []);
  useEffect(() => {
    if (!data) return;
    const timer = setTimeout(
      () => location.replace("/login?expired=1"),
      Math.max(0, Date.parse(data.expires_at) - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [data]);
  async function send(action: string, body: unknown) {
    if (!data || busy) return;
    setBusy(true);
    setMessage("Saving…");
    try {
      const response = await fetch(`/api/account/${action}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-FinLit-Session": data.session_id,
        },
        body: JSON.stringify(body),
      });
      if (response.status === 401) {
        location.replace("/login?expired=1");
        return;
      }
      if (!response.ok) throw Error();
      if (action === "logout") location.replace("/login");
      else location.reload();
    } catch {
      setMessage(
        "Could not save. Reload and verify the selected account or profile before retrying.",
      );
      setBusy(false);
    }
  }
  return (
    <>
      <p role="status">{message}</p>
      {data && (
        <>
          <p>
            {data.display_name} · {data.verified_email}
          </p>
          <div className="actions">
            <Button
              disabled={busy}
              onClick={() => send("logout", { everywhere: false })}
            >
              Sign out
            </Button>
            <Button
              disabled={busy}
              variant="secondary"
              onClick={() => send("logout", { everywhere: true })}
            >
              Sign out everywhere
            </Button>
          </div>
          <h2>Financial profiles</h2>
          <p>
            <Link href="/profile">Manage saved profiles</Link> ·{" "}
            <Link href="/onboarding">Create a profile</Link>
          </p>
          <h2>Practice workspaces</h2>
          <p>
            Each sign-in starts with your personal workspaces. Switching changes
            this session across tabs. Reload other tabs before continuing.
            Balances stay separate.
          </p>
          {data.contexts.map((c) => (
            <div className="saved-profile" key={c.id}>
              <strong>{labels[c.domain]}</strong>
              <p>
                {c.claimed
                  ? `Guest records claimed ${new Date(c.created_at).toLocaleString()}`
                  : "Personal"}
              </p>
              {c.selected ? (
                <span>In use</span>
              ) : (
                <Button
                  disabled={busy}
                  onClick={() => send("select", { context: c.id })}
                >
                  Use this workspace
                </Button>
              )}
            </div>
          ))}
          <Link href="/workspace" className="action">
            Open workspace
          </Link>
          <h2>Claim guest records</h2>
          <p>
            Only claim your own work. Records stay intact and become accessible
            only through this account. Select the claimed workspace above to use
            it.
          </p>
          {!data.available.length && (
            <p>No eligible records in this browser.</p>
          )}
          {data.available.map((domain) => (
            <div key={domain} className="saved-profile">
              <ConfirmDialog
                trigger={`Claim ${labels[domain]}`}
                title={`Claim ${labels[domain]}?`}
                description={`This permanently links these guest records to ${data.verified_email}. Guest access ends. No balances will be combined.`}
                confirmLabel="Claim records"
                onConfirm={() => send("claim", { domain })}
              />
            </div>
          ))}
          <h2>Local financial profiles</h2>
          <p>
            Copy a fictional setup as an unverified draft. This keeps the
            original in your browser and grants no access to balances or
            journals.
          </p>
          {!profiles ? (
            <p>Browser storage unavailable.</p>
          ) : (
            !profiles.length && <p>No local financial profiles.</p>
          )}
          {profiles?.map(({ id, setup }) => (
            <details className="saved-profile" key={id}>
              <summary>{setup.name}</summary>
              <Review setup={setup} />
              <ConfirmDialog
                trigger="Copy draft"
                title="Save this draft?"
                description="The displayed setup will be stored on your account."
                confirmLabel="Save draft"
                onConfirm={() => send("draft", setup)}
              />
            </details>
          ))}
          {data.drafts.map((d) => (
            <details className="saved-profile" key={d.id}>
              <summary>Unverified draft · {d.payload.name}</summary>
              <Review setup={d.payload} />
            </details>
          ))}
        </>
      )}
    </>
  );
}
