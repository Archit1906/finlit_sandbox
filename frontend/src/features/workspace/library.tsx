"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ThemeSelect } from "@/components/ui/theme";
import { Field } from "@/components/ui/field";
import { CurrencyValue } from "@/components/financial/values";
import { EmptyState, Skeleton } from "@/components/ui/feedback";
import "./workspace.css";
import { Timelines } from "./timelines";

type Entry = {
  id: string;
  name: string;
  date: string;
  revision: number;
  branch: boolean;
  status: "Paused" | "Decision required" | "Complete";
};
type Balances = {
  cash: string;
  debt: string;
  investments: string;
  worth: string;
};
type Run = Omit<Entry, "branch"> & {
  version: string;
  balances: Balances;
  history: { date: string; action: string; balances: Balances }[];
};
const alertsKey = "finlit-completion-alerts";
const receipt = (entry: Entry) => `finlit-read-${entry.id}-${entry.revision}`;
function enabled() {
  try {
    return localStorage.getItem(alertsKey) !== "off";
  } catch {
    return true;
  }
}
async function load<T>(path: string): Promise<T> {
  const response = await fetch(`/api/life/${path}`, { cache: "no-store" });
  if (!response.ok) throw new Error("Unavailable");
  return response.json();
}

export function Preferences() {
  const [alerts, setAlerts] = useState(true);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    setAlerts(enabled());
  }, []);
  return (
    <div className="finance hub">
      <header className="finance-header">
        <div>
          <span>Practice workspace</span>
          <h1>Settings</h1>
        </div>
      </header>
      <section className="panel">
        <h2>Appearance</h2>
        <p>Follow the device setting or choose a theme for this browser.</p>
        <ThemeSelect />
      </section>
      <section className="panel">
        <h2>Notifications</h2>
        <label className="hub-check">
          <input
            type="checkbox"
            checked={alerts}
            onChange={(e) => {
              const value = e.target.checked;
              try {
                localStorage.setItem(alertsKey, value ? "on" : "off");
                setAlerts(value);
                setNotice("Preferences saved in this browser.");
              } catch {
                setNotice("Browser storage unavailable. Preference unchanged.");
              }
            }}
          />
          Show completed exercise reports
        </label>
        <p>
          Pending decisions always appear in your inbox. No email or push
          messages are sent.
        </p>
        <Link href="/notifications">Open notifications →</Link>
        <div role="status">{notice}</div>
      </section>
      <section className="panel">
        <h2>Profiles and account access</h2>
        <p>
          Practice profiles live in this browser. Guest cookies grant access to
          unclaimed records for up to 30 days. Clearing cookies removes guest
          access and leaves those records on the server. Claimed records require
          sign-in. Signing out leaves local profiles on this device.
        </p>
        <div className="hub-actions">
          <Link href="/login">Manage practice profiles</Link>
          <Link href="/account">Account and sign out</Link>
          <Link href="/saved-simulations">Find saved simulations</Link>
        </div>
      </section>
    </div>
  );
}

export function Library({
  view,
  initial = "",
}: {
  view: "Reports" | "Saved Simulations" | "Notifications";
  initial?: string;
}) {
  const [rows, setRows] = useState<Entry[]>();
  const [error, setError] = useState(false);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("All");
  const [seen, setSeen] = useState<string[]>([]);
  const [notice, setNotice] = useState("");
  const [alerts, setAlerts] = useState(true);
  const inbox = view === "Notifications";
  useEffect(() => {
    let live = true;
    load<Entry[]>("library")
      .then((data) => {
        if (!live) return;
        setRows(data);
        setAlerts(enabled());
        try {
          setSeen(
            data
              .filter((item) => localStorage.getItem(receipt(item)) === "1")
              .map(receipt),
          );
        } catch {
          if (inbox) setNotice("Read status is unavailable in this browser.");
        }
      })
      .catch(() => {
        if (live) setError(true);
      });
    return () => {
      live = false;
    };
  }, [inbox]);
  function toggle(item: Entry) {
    const key = receipt(item);
    const read = seen.includes(key);
    try {
      if (read) localStorage.removeItem(key);
      else localStorage.setItem(key, "1");
      setSeen(read ? seen.filter((id) => id !== key) : [...seen, key]);
      setNotice(read ? "Marked unread." : "Marked read.");
    } catch {
      setNotice("Could not save read status. Check browser storage.");
    }
  }
  const visible =
    rows?.filter((item) =>
      inbox
        ? item.status === "Decision required" ||
          (alerts && item.status === "Complete")
        : item.name.toLowerCase().includes(query.trim().toLowerCase()) &&
          (status === "All" || item.status === status),
    ) ?? [];
  return (
    <div className="finance hub">
      <header className="finance-header hub-hide">
        <div>
          <span>Practice workspace · Life Simulator</span>
          <h1>{view}</h1>
        </div>
        <div className="hub-actions">
          {inbox ? (
            <Link href="/settings">Notification settings</Link>
          ) : (
            <Link href="/simulation/new">New simulation →</Link>
          )}
        </div>
      </header>
      {view === "Saved Simulations" && <Timelines />}
      {error ? (
        <div role="alert">
          Could not load simulations. Check your connection.{" "}
          <Button onClick={() => location.reload()}>Retry</Button>
        </div>
      ) : !rows ? (
        <Skeleton label="Loading simulations…" />
      ) : !rows.length ? (
        <section className="panel">
          <EmptyState
            title="No saved exercises"
            description="Start a life exercise in this browser to save your progress."
          />
          <Link href="/simulation/new">Start a life exercise →</Link>
        </section>
      ) : view === "Reports" ? (
        <Reports rows={rows} initial={initial} />
      ) : (
        <>
          {inbox ? (
            <p>
              Current decisions and report availability at last load. Read
              status is saved on this device.
            </p>
          ) : (
            <div className="hub-actions">
              <Field
                label="Search simulations"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
              <label className="field">
                Status
                <select
                  className="control"
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                >
                  {["All", "Paused", "Decision required", "Complete"].map(
                    (s) => (
                      <option key={s}>{s}</option>
                    ),
                  )}
                </select>
              </label>
            </div>
          )}
          <div role="status">{notice}</div>
          {visible.length === 0 ? (
            <EmptyState
              title={inbox ? "No active notifications" : "No matches"}
              description={
                inbox
                  ? "New decisions will appear here."
                  : "Try another status or simulation name."
              }
            />
          ) : (
            <ul className="panel">
              {visible.map((item) => {
                const done = item.status === "Complete",
                  read = seen.includes(receipt(item));
                return (
                  <li key={item.id} className="hub-row">
                    <div>
                      <small>
                        {item.branch ? "Replay branch" : "Original"} ·{" "}
                        {item.date} · Revision {item.revision}
                      </small>
                      <h2>{item.name}</h2>
                      <strong>
                        {inbox ? (read ? "Read · " : "Unread · ") : ""}
                        {done ? "Complete · Report ready" : item.status}
                      </strong>
                    </div>
                    <div className="hub-actions">
                      {(!inbox || !done) && (
                        <Link
                          href={`/simulation/${item.id}${done ? "/summary" : ""}`}
                        >
                          {done
                            ? "Summary"
                            : item.status === "Decision required"
                              ? "Review decision"
                              : "Resume"}
                        </Link>
                      )}
                      {(!inbox || done) && (
                        <Link href={`/reports?run=${item.id}`}>
                          View report
                        </Link>
                      )}
                      {inbox && (
                        <Button
                          variant="secondary"
                          onClick={() => toggle(item)}
                        >
                          {read ? "Mark unread" : "Mark read"}
                        </Button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

function Reports({ rows, initial }: { rows: Entry[]; initial: string }) {
  const [id, select] = useState(initial || rows[0].id);
  const item = rows.find((row) => row.id === id);
  return (
    <>
      <label className="field hub-hide">
        Simulation
        <select
          className="control"
          value={id}
          onChange={(e) => select(e.target.value)}
        >
          {!item && <option value={id}>Unavailable</option>}
          {rows.map((row) => (
            <option key={row.id} value={row.id}>
              {row.name} · {row.status} · {row.id.slice(0, 8)}
            </option>
          ))}
        </select>
      </label>
      {item ? (
        <Report key={id} id={item.id} />
      ) : (
        <p role="alert">
          This simulation is unavailable in this browser. Choose another
          exercise.
        </p>
      )}
    </>
  );
}

const metrics = {
  cash: "Available cash",
  investments: "Investments",
  debt: "Debt",
  worth: "Net worth",
};
const labels: Record<string, string> = {
  savings: "Paid from savings",
  credit: "Paid by credit card",
  loan: "Borrowed with a loan",
  sale: "Sold investments",
};
function Report({ id }: { id: string }) {
  const [run, setRun] = useState<Run>();
  const [error, setError] = useState(false);
  useEffect(() => {
    let live = true;
    load<Run>(id)
      .then((value) => {
        if (live) setRun(value);
      })
      .catch(() => {
        if (live) setError(true);
      });
    return () => {
      live = false;
    };
  }, [id]);
  if (error)
    return (
      <div role="alert">
        Report unavailable.{" "}
        <Button onClick={() => location.reload()}>Reload</Button>
      </div>
    );
  if (!run) return <Skeleton label="Loading report…" />;
  const decision = run.history.find((event) =>
    Object.hasOwn(labels, event.action),
  );
  return (
    <article className="panel hub-report">
      <small>
        FinLit Sandbox · {run.version} · Virtual INR · Revision {run.revision}
      </small>
      <h2>{run.name}</h2>
      <p>
        {run.status} · {run.date}
      </p>
      <table>
        <caption>Life exercise balances</caption>
        <thead>
          <tr>
            <th scope="col">Measure</th>
            <th scope="col">Opening</th>
            <th scope="col">At revision {run.revision}</th>
          </tr>
        </thead>
        <tbody>
          {(Object.keys(metrics) as (keyof Balances)[]).map((key) => (
            <tr key={key}>
              <th scope="row">{metrics[key]}</th>
              <td>
                <CurrencyValue amount={run.history[0].balances[key]} />
              </td>
              <td>
                <CurrencyValue amount={run.balances[key]} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3>Payment decision</h3>
      <p>
        {decision
          ? `${decision.date} · ${labels[decision.action]}`
          : run.status === "Decision required"
            ? "Awaiting your decision."
            : "No payment recorded."}
      </p>
      <div className="hub-actions hub-hide">
        <Button onClick={() => window.print()}>Print report</Button>
        {run.status === "Complete" ? (
          <a download href={`/api/education/debrief/${id}`}>
            Download debrief PDF
          </a>
        ) : (
          <Link href={`/simulation/${id}`}>Resume exercise</Link>
        )}
        <Link href={`/intelligence/health?run=${id}`}>Inspect score</Link>
        <Link href={`/simulation/${id}/timeline`}>Timeline</Link>
      </div>
    </article>
  );
}
