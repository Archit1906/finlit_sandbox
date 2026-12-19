import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field } from "@/components/ui/field";
import { directory, requestKey, type Directory } from "../finance/profiles";

const base = "/api/account/simulations";
const actions: Record<string, string> = {
  created: "prepare",
  ready: "start",
  running: "pause",
  paused: "resume",
};
type Session = {
  id: string;
  name: string;
  state: string;
  revision: number;
  profile_version: number;
  current_date: string;
  duration_days: number;
  difficulty: string;
  parent_id: string | null;
};
type Page = { items: Session[]; next_before: string | null };
type Detail = Session & {
  checkpoint: {
    ledger_cursor: number;
    balances: { account: string; commodity: string; amount: string }[];
    pending_decision: { id: string; options: string[] } | null;
  };
};

async function checked(response: Response) {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw Error(
      body?.error?.message ??
        "Session unavailable. Reload to check the latest save.",
    );
  }
  return response.json();
}

export function Timelines() {
  const [profiles, setProfiles] = useState<Directory | null>();
  const [profileId, setProfileId] = useState("");
  const [date, setDate] = useState("");
  const [page, setPage] = useState<Page>();
  const [detail, setDetail] = useState<Detail>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const context = useRef("");
  const key = useRef<{ body: string; key: string } | null>(null);
  const choices =
    profiles?.profiles.filter((p) => p.state === "available") ?? [];
  const profile =
    choices.find((p) => p.id === profileId) ??
    choices.find((p) => p.active) ??
    choices[0];

  useEffect(() => {
    const controller = new AbortController();
    async function init() {
      const account = await directory(controller.signal);
      if (account) {
        const response = await fetch(base, {
          cache: "no-store",
          signal: controller.signal,
        });
        context.current = response.headers.get("X-FinLit-Context") ?? "";
        setPage(await checked(response));
      }
      setProfiles(account);
    }
    init().catch(() => {
      if (!controller.signal.aborted)
        setError("Could not load account sessions.");
    });
    return () => controller.abort();
  }, []);

  async function call(path: string, body?: object) {
    return checked(
      await fetch(base + path, {
        method: body ? "POST" : "GET",
        cache: "no-store",
        headers: {
          "X-FinLit-Session": profiles?.session_id ?? "",
          ...(context.current ? { "X-FinLit-Context": context.current } : {}),
          ...(body ? { "Content-Type": "application/json" } : {}),
        },
        body: body
          ? JSON.stringify({ ...body, key: requestKey(key, { path, body }) })
          : undefined,
      }),
    );
  }
  async function run(task: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Reload to check the latest save.",
      );
    } finally {
      setBusy(false);
    }
  }
  function save(action: string, choice?: string) {
    return run(async () => {
      const opening = action === "create";
      if (opening ? !profile : !detail) return;
      const result = await call(
        opening ? "" : `/${detail?.id}`,
        opening
          ? {
              action,
              profile_id: profile.id,
              profile_version: profile.version,
              start_date: date,
            }
          : {
              action,
              revision: detail?.revision,
              ...(choice
                ? {
                    choice,
                    decision_id: detail?.checkpoint.pending_decision?.id,
                  }
                : {}),
            },
      );
      const next: Detail = await call(`/${result.id}`);
      if (opening) {
        setPage(await call(""));
        setDate("");
      } else
        setPage(
          (old) =>
            old && {
              ...old,
              items: old.items.map((row) => (row.id === next.id ? next : row)),
            },
        );
      setDetail(next);
      key.current = null;
    });
  }
  if (profiles === null) return null;
  const next = detail && actions[detail.state];
  return (
    <section className="panel timelines" aria-label="Account sessions">
      <h2>Financial life sessions</h2>
      <p>
        Save and resume across devices. The simulation clock stays at the start
        date until monthly processing is available.
      </p>
      {error && (
        <p role="alert">
          {error}{" "}
          <Button onClick={() => location.reload()}>Reload sessions</Button>
        </p>
      )}
      {(busy || (!profiles && !error)) && (
        <p role="status">Checking saved sessions…</p>
      )}
      {profiles && (
        <fieldset disabled={busy || !!error}>
          <legend className="sr-only">Manage account sessions</legend>
          {profile ? (
            <details>
              <summary>Create a life session</summary>
              <p>
                Start a separate virtual book with ₹{profile.setup.savings} in
                cash and ₹{profile.setup.debt} in debt. Your wallet stays
                unchanged.
              </p>
              <div className="hub-actions">
                <label className="field">
                  Saved profile
                  <select
                    className="control"
                    value={profile.id}
                    onChange={(e) => setProfileId(e.target.value)}
                  >
                    {choices.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.setup.name} · v{p.version}
                      </option>
                    ))}
                  </select>
                </label>
                <Field
                  label="Simulation start date"
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                />
                <Button disabled={!date} onClick={() => save("create")}>
                  Create session
                </Button>
              </div>
            </details>
          ) : (
            <Link href="/onboarding">Save a financial profile to begin</Link>
          )}
          {detail && (
            <div className="timeline-detail">
              <h3>
                {detail.name} · Frozen profile v{detail.profile_version}
              </h3>
              <p role="status">
                Saved · {detail.state.replaceAll("_", " ")} · Revision{" "}
                {detail.revision}
              </p>
              <p>
                {detail.current_date} · {detail.duration_days} days ·{" "}
                {detail.difficulty} · Ledger revision{" "}
                {detail.checkpoint.ledger_cursor}
              </p>
              <details>
                <summary>Verified journal balances</summary>
                <p>Signed ledger values. Liabilities carry a credit balance.</p>
                {detail.checkpoint.balances.map((b) => (
                  <p key={`${b.commodity}-${b.account}`}>
                    {b.account} · {b.amount} {b.commodity}
                  </p>
                ))}
                {!detail.checkpoint.balances.length && (
                  <p>No posted amounts.</p>
                )}
              </details>
              <div className="hub-actions">
                {next && (
                  <Button onClick={() => save(next)}>
                    {next[0].toUpperCase() + next.slice(1)} session
                  </Button>
                )}
                {detail.checkpoint.pending_decision?.options.map((option) => (
                  <Button key={option} onClick={() => save("choose", option)}>
                    Choose {option.replaceAll("_", " ")}
                  </Button>
                ))}
                {["created", "ready", "paused", "completed"].includes(
                  detail.state,
                ) && (
                  <ConfirmDialog
                    trigger="Archive session"
                    title="Archive this session?"
                    description="You can still inspect its checkpoint. Archiving permanently stops this timeline."
                    confirmLabel="Archive timeline"
                    onConfirm={() => save("archive")}
                  />
                )}
              </div>
            </div>
          )}
          {page?.items.map((row) => (
            <div key={row.id} className="hub-row">
              <div>
                <strong>
                  {row.name} · v{row.profile_version}
                  {row.parent_id ? " · Branch" : ""}
                </strong>
                <p>
                  {row.current_date} · {row.state.replaceAll("_", " ")} ·
                  Revision {row.revision} · {row.id.slice(0, 8)}
                </p>
              </div>
              <Button
                variant="secondary"
                onClick={() =>
                  run(async () => {
                    setDetail(await call(`/${row.id}`));
                  })
                }
              >
                Open session
              </Button>
            </div>
          ))}
          {page?.next_before && (
            <Button
              variant="secondary"
              onClick={() =>
                run(async () => {
                  const more: Page = await call(`?before=${page.next_before}`);
                  setPage({ ...more, items: [...page.items, ...more.items] });
                })
              }
            >
              More sessions
            </Button>
          )}
        </fieldset>
      )}
    </section>
  );
}
