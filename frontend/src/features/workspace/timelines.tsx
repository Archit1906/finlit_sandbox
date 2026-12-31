import { get, post } from "@/lib/api";
import type { Order, Quote } from "./orders";
import { Portfolio } from "./portfolio";
import { Marketplace } from "./marketplace";
import { Navigation, Summary, JournalView, type Overview } from "./overview";
import { Activity } from "./activity";
import { Monthly, type MonthlyChange, type MonthlyData } from "./monthly";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Field } from "@/components/ui/field";
import { directory, requestKey, type Directory } from "../finance/profiles";

const base = "account/simulations";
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
  start_date: string;
  current_date: string;
  duration_days: number;
  parent_id: string | null;
};
type Page = { items: Session[]; next_before: string | null };
type Detail = Session & {
  overview: Overview;
  checkpoint: Partial<MonthlyData> & {
    clock?: {
      end_exclusive: string;
      current_period: number | null;
      completed_periods: number;
      remaining_periods: number;
      total_periods: number;
      next_boundary: string | null;
      progress_percent: string;
      annual_percent: string;
    };
    ledger_cursor: number;
    balances: { account: string; commodity: string; amount: string }[];
    pending_decision: { id: string; options: string[] } | null;
  };
};

function SessionClock({ detail }: { detail: Detail }) {
  const clock = detail.checkpoint.clock;
  const fields = [
    ["Start date", detail.start_date],
    ["Current date", detail.current_date],
    ["Duration", `${detail.duration_days} days`],
  ];
  if (clock) {
    fields.push(
      ["End date (exclusive)", clock.end_exclusive],
      ["Current period", clock.current_period?.toString() ?? "Finished"],
      ["Next boundary", clock.next_boundary ?? "None"],
      ["Completed periods", String(clock.completed_periods)],
      ["Remaining periods", String(clock.remaining_periods)],
    );
  }
  return (
    <section aria-label="Simulation clock">
      <dl className="clock-facts">
        {fields.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      {clock ? (
        <>
          <label className="clock-progress">
            Period progress · {clock.completed_periods} of {clock.total_periods}{" "}
            ({clock.progress_percent}%)
            <progress
              value={clock.completed_periods}
              max={clock.total_periods}
            />
          </label>
          <p>
            Annual inflation assumption · {clock.annual_percent}% (educational).{" "}
            {detail.checkpoint.assumptions
              ? "Eligible expenses use the opening price index."
              : "No inflation has been applied."}
          </p>
        </>
      ) : (
        <p>
          Earlier lifecycle-only session. Monthly progress was not recorded.
        </p>
      )}
    </section>
  );
}

type Change =
  | (Order & { proof: string; confirmed: true })
  | (MonthlyChange & { revision: number })
  | { action: string; revision: number; choice?: string; decision_id?: string }
  | {
      action: string;
      profile_id: string;
      profile_version: number;
      start_date: string;
    };
export function Timelines() {
  const [profiles, setProfiles] = useState<Directory | null>();
  const [profileId, setProfileId] = useState("");
  const [automatic, setAutomatic] = useState(false);
  const [invest, setInvest] = useState(false);
  const [selected, setSelected] =
    useState<import("./investment-desk").Selection>();
  const [events, setEvents] = useState(false);
  const [date, setDate] = useState("");
  const [page, setPage] = useState<Page>();
  const [detail, setDetail] = useState<Detail>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [notice, setNotice] = useState("");
  const controller = useRef<AbortController | null>(null);
  const key = useRef<{ body: string; key: string } | null>(null);
  const choices =
    profiles?.profiles.filter((p) => p.state === "available") ?? [];
  const profile =
    choices.find((p) => p.id === profileId) ??
    choices.find((p) => p.active) ??
    choices[0];

  useEffect(() => {
    const lifecycle = new AbortController();
    controller.current = lifecycle;
    async function init() {
      const account = await directory(lifecycle.signal);
      if (account) {
        setPage(
          await get<Page>(base, {
            signal: lifecycle.signal,
            session: account.session_id,
          }),
        );
      }
      setProfiles(account);
    }
    init().catch(() => {
      if (!lifecycle.signal.aborted)
        setError("Could not load account sessions.");
    });
    return () => lifecycle.abort();
  }, []);

  function call<T>(path: string, body?: Change): Promise<T> {
    const options = { session: profiles?.session_id };
    return body
      ? post<T>(
          base + path,
          { ...body, key: requestKey(key, { path, body }) },
          options,
        )
      : get<T>(base + path, { ...options, signal: controller.current?.signal });
  }
  async function run(task: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await task();
    } catch (e) {
      setDetail(undefined);
      setPage(undefined);
      setError(
        e instanceof Error ? e.message : "Reload to check the latest save.",
      );
    } finally {
      setBusy(false);
    }
  }
  function monthly(
    change: MonthlyChange | (Order & { proof: string; confirmed: true }),
  ) {
    return run(async () => {
      if (!detail) return;
      const path = `/${detail.id}`;
      let message = "";
      try {
        if (change.action === "invest" || change.action === "sip") {
          await post(base + path, change, { session: profiles?.session_id });
          message =
            "Investment instruction recorded. Open Life portfolio for the receipt.";
        } else await call(path, { ...change, revision: detail.revision });
      } catch (e) {
        message =
          (e instanceof Error ? e.message : "Could not confirm the command.") +
          " Latest checkpoint reloaded. Check before trying again.";
      }
      const latest = await call<Detail>(`${path}/overview`);
      setSelected(undefined);
      setDetail(latest);
      setPage(
        (old) =>
          old && {
            ...old,
            items: old.items.map((r) => (r.id === latest.id ? latest : r)),
          },
      );
      setNotice(message);
      key.current = null;
    });
  }
  function save(action: string, choice?: string) {
    return run(async () => {
      const opening = action === "create";
      let body: Change;
      if (opening && profile) {
        body = {
          action:
            invest && automatic
              ? events
                ? "create_invest_auto_events"
                : "create_invest_auto"
              : invest
                ? events
                  ? "create_invest_events"
                  : "create_invest"
                : events
                  ? "create_events"
                  : action,
          profile_id: profile.id,
          profile_version: profile.version,
          start_date: date,
        };
      } else if (!opening && detail) {
        body = {
          action,
          revision: detail.revision,
          ...(choice
            ? {
                choice,
                decision_id: detail?.checkpoint.pending_decision?.id,
              }
            : {}),
        };
      } else return;
      const result = await call<{ id: string }>(
        opening ? "" : `/${detail?.id}`,
        body,
      );
      const next: Detail = await call(`/${result.id}/overview`);
      if (opening) {
        setPage(await call<Page>(""));
        setDate("");
      } else
        setPage(
          (old) =>
            old && {
              ...old,
              items: old.items.map((row) => (row.id === next.id ? next : row)),
            },
        );
      setSelected(undefined);
      setDetail(next);
      key.current = null;
    });
  }
  if (profiles === null) return null;
  const next =
    detail?.overview.capabilities.includes(actions[detail.state]) &&
    actions[detail.state];
  const controls = detail && (
    <div className="hub-actions">
      {next && (
        <Button onClick={() => save(next)}>
          {next[0].toUpperCase() + next.slice(1)} session
        </Button>
      )}
      {!detail.checkpoint.pending &&
        detail.checkpoint.pending_decision?.options.map((option) => (
          <Button key={option} onClick={() => save("choose", option)}>
            Choose {option.replaceAll("_", " ")}
          </Button>
        ))}
      {detail.overview.capabilities.includes("archive") && (
        <ConfirmDialog
          trigger="Archive session"
          title="Archive this session?"
          description="You can still inspect its checkpoint. Archiving permanently stops this timeline."
          confirmLabel="Archive timeline"
          onConfirm={() => save("archive")}
        />
      )}
    </div>
  );
  return (
    <section className="panel timelines" aria-label="Account sessions">
      <h2>Financial life sessions</h2>
      <p>
        Save and resume across devices. New sessions process one confirmed
        period at a time.
      </p>
      {error && (
        <p role="alert">
          {error}{" "}
          <Button onClick={() => location.reload()}>Reload sessions</Button>
        </p>
      )}
      {(busy || (!profiles && !error)) && (
        <p role="status">
          Checking sessions and processing any pending changes…
        </p>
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
                    onChange={(e) => {
                      setDetail(undefined);
                      setProfileId(e.target.value);
                    }}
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
                <label className="hub-check">
                  <input
                    type="checkbox"
                    checked={events}
                    onChange={(e) => setEvents(e.target.checked)}
                  />
                  Enable dynamic life events
                </label>
                <label className="hub-check">
                  <input
                    type="checkbox"
                    checked={invest}
                    onChange={(e) => setInvest(e.target.checked)}
                  />
                  Enable virtual investments · {automatic ? "v9" : "v8"}
                </label>
                {invest && (
                  <label>
                    <input
                      type="checkbox"
                      checked={automatic}
                      onChange={(e) => setAutomatic(e.target.checked)}
                    />
                    Automatic monthly SIPs · v9
                  </label>
                )}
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
              <Navigation monthly={!!detail.checkpoint.assumptions} />
              <SessionClock detail={detail} />
              <Summary data={detail.overview} />
              {detail.checkpoint.pending && (
                <p className="life-crisis" role="status">
                  Decision required · Review the event under Controls. Other
                  actions are locked until you confirm.
                </p>
              )}
              <Activity
                initial={detail.overview.health}
                key={`analysis:${detail.id}:${detail.revision}`}
                revision={detail.revision}
                load={(suffix) => call(`/${detail.id}${suffix}`)}
              />
              {notice && <p role="alert">{notice}</p>}
              {detail.checkpoint.assumptions && detail.checkpoint.clock ? (
                <Monthly
                  key={`${detail.id}:${detail.revision}`}
                  overview={detail.overview}
                  controls={controls}
                  data={detail.checkpoint as MonthlyData}
                  state={detail.state}
                  revision={detail.revision}
                  periods={detail.checkpoint.clock.total_periods}
                  cursor={detail.checkpoint.ledger_cursor}
                  load={(suffix) =>
                    call(
                      `/${detail.id}${suffix}${suffix.includes("revision=") ? "" : `${suffix.includes("?") ? "&" : "?"}revision=${detail.revision}`}`,
                    )
                  }
                  submit={monthly}
                />
              ) : (
                <div id="life-controls" tabIndex={-1}>
                  {controls}
                  <p>
                    This earlier session retains its original controls. Use
                    Create a life session above with the saved profile to start
                    monthly processing separately.
                  </p>
                </div>
              )}
              <Portfolio
                initial={selected}
                select={(id, side) => {
                  setSelected((prev) => ({
                    id,
                    side,
                    serial: (prev?.serial ?? 0) + 1,
                  }));
                  requestAnimationFrame(() =>
                    document.getElementById("investment-orders")?.focus(),
                  );
                }}
                actions={{
                  revision: detail.revision,
                  cursor: detail.checkpoint.ledger_cursor,
                  preview: (body: Order) =>
                    post<Quote>(
                      `${base}/${detail.id}/investment-preview`,
                      body,
                      { session: profiles?.session_id },
                    ),
                  commit: monthly,
                }}
                key={`portfolio:${detail.id}:${detail.revision}`}
                revision={detail.revision}
                load={(suffix) => call(`/${detail.id}${suffix}`)}
              />
              <Marketplace
                pick={
                  ["life-session-v8", "life-session-v9"].includes(
                    detail.overview.engine,
                  ) && ["running", "paused"].includes(detail.state)
                    ? (id: string, side: "buy" | "redeem") => {
                        setSelected((prev) => ({
                          id,
                          side,
                          serial: (prev?.serial ?? 0) + 1,
                        }));
                        const panel = document.getElementById("life-portfolio");
                        if (panel instanceof HTMLDetailsElement) {
                          panel.open = true;
                          panel.focus();
                          panel.scrollIntoView();
                          requestAnimationFrame(() =>
                            document
                              .getElementById("investment-orders")
                              ?.focus(),
                          );
                        }
                      }
                    : undefined
                }
                key={`market:${detail.id}:${detail.revision}`}
                revision={detail.revision}
                load={(suffix) => call(`/${detail.id}${suffix}`)}
              />
              <JournalView
                key={`journal:${detail.id}:${detail.revision}`}
                revision={detail.revision}
                load={(suffix) => call(`/${detail.id}${suffix}`)}
              />
              <p>Ledger revision {detail.checkpoint.ledger_cursor}</p>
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
                    setDetail(undefined);
                    key.current = null;
                    setSelected(undefined);
                    setDetail(await call<Detail>(`/${row.id}/overview`));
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
