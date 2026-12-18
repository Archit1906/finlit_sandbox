"use client";
import { privateRequest } from "../../lib/private-request";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/feedback";
import { formatINR as money } from "@/lib/financial-display";
import { Activity, GitBranch, History } from "lucide-react";

const titles: Record<string, string> = {
  health: "Financial Health",
  behavior: "Behavioral Analytics",
  replay: "Decision Replay",
};
const actions: Record<string, string> = {
  open: "Opening balances",
  advance: "Day advanced",
  savings: "Use savings",
  sale: "Sell holdings",
  credit: "Use credit",
  loan: "Take a loan",
};
const labels = [
  "Emergency liquidity",
  "Debt management",
  "Savings discipline",
  "Diversification",
  "Crisis resilience",
  "Fraud awareness",
];
const exercises = [
  "Try covering a second ₹40,000 expense from remaining cash.",
  "Compare the debt balance with a cash-funded payment.",
  "A monthly contribution record is needed.",
  "Individual holdings are needed.",
  "Compare a payment that avoids borrowing.",
  "Fraud practice is tracked separately from this score.",
];
type Run = { id: string; name: string };
type Values = {
  cash: string;
  debt: string;
  investments: string;
  worth: string;
};
type Snapshot = {
  score: string;
  coverage: number;
  points: (string | null)[];
  balances: Values;
};
type Entry = Snapshot & { action: string; date: string };
type Report = Run & {
  version: string;
  history: Entry[];
  revision: number;
  decision: number | null;
  weights: number[];
  alternatives: Record<string, Snapshot>;
  branches: { child: string; choice: string; source_revision: number }[];
  evidence: (Run & { action: string; revision: number })[];
};

async function read<T>(path: string, body?: object): Promise<T> {
  const res = await privateRequest(`/api/life${path}`, {
    cache: "no-store",
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {}),
  });
  if (!res.ok)
    throw new Error(
      res.status === 409
        ? "Run changed. Refresh to compare the latest decision."
        : "Could not load the exercise. Check your connection and workspace.",
    );
  return res.json();
}

export function Reports({
  section,
  initial,
}: {
  section: string;
  initial: string;
}) {
  const [runs, list] = useState<Run[]>();
  const [report, set] = useState<Report>();
  const [error, fail] = useState("");
  const router = useRouter();
  useEffect(() => {
    let active = true;
    async function load() {
      const all = await read<Run[]>("");
      if (!active) return;
      list(all);
      if (!all.length) return;
      const id = initial || all[0].id;
      if (!all.some((r) => r.id === id))
        throw new Error("Run unavailable in this browser.");
      const value = await read<Report>(`/${id}/insights`);
      if (active) set(value);
    }
    load().catch((e) => {
      if (active) fail(e.message);
    });
    return () => {
      active = false;
    };
  }, [initial]);
  return (
    <div className="insights">
      <header className="finance-header">
        <div>
          <small>Life simulation · Virtual INR</small>
          <h1>{titles[section]}</h1>
        </div>
        {runs && runs.length > 0 && (
          <label>
            Life run{" "}
            <select
              className="control"
              value={report?.id ?? ""}
              onChange={(e) =>
                router.push(`/intelligence/${section}?run=${e.target.value}`)
              }
            >
              <option disabled value="">
                Choose run
              </option>
              {runs.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.name} · {r.id.slice(0, 6)}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>
      <nav className="insight-tabs" aria-label="Intelligence">
        {Object.entries(titles).map(([key, title]) => (
          <Link
            key={key}
            href={`/intelligence/${key}${report ? `?run=${report.id}` : ""}`}
            aria-current={key === section ? "page" : undefined}
          >
            {title}
          </Link>
        ))}
        <Link href="/intelligence/lab">Future Laboratory</Link>
      </nav>
      {error ? (
        <div role="alert">
          {error} <Button onClick={() => location.reload()}>Refresh</Button>
        </div>
      ) : runs?.length === 0 ? (
        <section className="panel">
          <h2>Start with a life decision</h2>
          <p>
            Create a seven-day run and choose how to pay the medical bill.
            Return here to inspect your score and compare other choices.
          </p>
          <Link href="/simulation/new">New simulation →</Link>
        </section>
      ) : !report ? (
        <Skeleton label="Reading the decision journal…" />
      ) : (
        <>
          <div className="insight-meta">
            <span>
              {report.history.at(-1)?.date} · Revision {report.revision} ·{" "}
              {report.version}
            </span>
            <Link href={`/simulation/${report.id}`}>Open run →</Link>
          </div>
          {section === "health" ? (
            <Health report={report} />
          ) : section === "behavior" ? (
            <Behavior report={report} />
          ) : (
            <Replay report={report} />
          )}
        </>
      )}
    </div>
  );
}

function Health({ report: r }: { report: Report }) {
  const [index, select] = useState(r.revision);
  const event = r.history[index];
  const b = event.balances;
  const detail = [
    `${money(b.cash)} cash against ₹40,000, capped at full coverage.`,
    `${money(b.debt)} debt against cash and investments. The debt-free share is floored at zero.`,
    exercises[2],
    exercises[3],
    event.points[4] === null
      ? "Awaiting payment."
      : `${actions[r.history[r.decision ?? 0].action]} · share paid without borrowing.`,
    exercises[5],
  ];
  return (
    <div className="insight-grid">
      <section className="panel">
        <h2>
          <Activity aria-hidden size={18} />
          Observed score
        </h2>
        <div className="big-score">
          {event.score}
          <small> / 100</small>
        </div>
        <strong>{event.coverage} of 100 weighted points observed</strong>
        <p>
          Earned points divided by available weight. Missing measures are
          excluded. A change in coverage can change the score.
        </p>
        <small>Educational exercise · {event.date}</small>
        <h3>Practice next</h3>
        {event.points.map((p, i) =>
          p !== null && Number(p) < r.weights[i] ? (
            <p key={labels[i]}>{exercises[i]}</p>
          ) : null,
        )}
        <Link href={`/intelligence/replay?run=${r.id}`}>
          Compare alternatives →
        </Link>
      </section>
      <section className="panel">
        <h2>Six components</h2>
        {labels.map((label, i) => (
          <div key={label} className="measure">
            <div className="insight-meta">
              <strong>{label}</strong>
              <span>
                {event.points[i] ?? "Unscored"} / {r.weights[i]}
              </span>
            </div>
            {event.points[i] !== null && (
              <progress
                aria-label={label}
                value={Number(event.points[i])}
                max={r.weights[i]}
              />
            )}
            <small>{detail[i]}</small>
          </div>
        ))}
      </section>
      <section className="panel">
        <h2>
          <History size={18} aria-hidden />
          Score history
        </h2>
        <p>Select a revision to inspect its evidence.</p>
        {r.history.map((h, i) => (
          <button
            type="button"
            key={h.date + h.action}
            className="revision"
            aria-pressed={index === i}
            onClick={() => select(i)}
          >
            <span>
              {h.date}
              <small>{actions[h.action]}</small>
            </span>
            <strong>{h.score}</strong>
          </button>
        ))}
      </section>
    </div>
  );
}

function Behavior({ report: r }: { report: Report }) {
  const counts = Object.entries(actions).filter(([id]) =>
    r.evidence.some((e) => e.action === id),
  );
  return (
    <div className="insight-grid">
      <section className="panel">
        <h2>Observed choices</h2>
        <div className="big-score">{r.evidence.length}</div>
        <p>
          Recorded payments across original runs in this browser. Alternative
          branches are excluded.
        </p>
        {counts.map(([id, label]) => (
          <div key={id} className="measure">
            <strong>
              {label} · {r.evidence.filter((e) => e.action === id).length}
            </strong>
            <small>
              {id === "credit" || id === "loan"
                ? "The payment preserved cash and increased debt."
                : id === "sale"
                  ? "The payment reduced investments."
                  : "The payment reduced liquid reserves."}
            </small>
          </div>
        ))}
      </section>
      <section className="panel">
        <h2>Decision evidence</h2>
        {r.evidence.length === 0 && (
          <p>Complete a payment in the life simulator to see its evidence.</p>
        )}
        {r.evidence.map((e) => (
          <div key={e.id} className="measure">
            <Link href={`/intelligence/replay?run=${e.id}`}>
              {e.name} · {actions[e.action]} →
            </Link>
            <small>
              03 Jul 2026 · Revision {e.revision} · ₹40,000 medical expense
            </small>
          </div>
        ))}
      </section>
      <section className="panel">
        <h2>Reflection exercise</h2>
        <p>
          Which balance were you trying to protect? Compare that payment with
          another option under the same conditions.
        </p>
        <p>
          Repeated exercises describe choices here. They cannot establish a
          personality trait or motivation.
        </p>
        <Link href={`/intelligence/replay?run=${r.id}`}>
          Replay selected run →
        </Link>
      </section>
    </div>
  );
}

function Replay({ report: r }: { report: Report }) {
  const [choice, choose] = useState(Object.keys(r.alternatives)[0]);
  const [pending, busy] = useState(false);
  const [error, fail] = useState("");
  const [saved, save] = useState(r.branches);
  const [key] = useState(() => new Map<string, string>());
  if (r.decision === null)
    return (
      <section className="panel">
        <h2>No payment recorded yet</h2>
        <p>Confirm a payment before comparing alternative decisions.</p>
        <Link href={`/simulation/${r.id}`}>Continue run →</Link>
      </section>
    );
  const original = r.history[r.decision];
  const alt = r.alternatives[choice];
  const fields: [keyof Values, string][] = [
    ["cash", "Cash"],
    ["investments", "Investments"],
    ["debt", "Debt"],
    ["worth", "Net worth"],
  ];
  async function fork() {
    busy(true);
    fail("");
    try {
      const id = key.get(choice) ?? crypto.randomUUID();
      key.set(choice, id);
      const result = await read<{ id: string }>(`/${r.id}/insights`, {
        key: id,
        revision: r.revision,
        choice,
      });
      save([
        { child: result.id, choice, source_revision: r.revision },
        ...saved,
      ]);
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unable to save. Retry.");
    } finally {
      busy(false);
    }
  }
  return (
    <div className="insight-grid">
      <section className="panel">
        <h2>Decision timeline</h2>
        {r.history.map((h) => (
          <div key={h.date + h.action} className="measure">
            <small>{h.date}</small>
            <strong>{actions[h.action]}</strong>
          </div>
        ))}
      </section>
      <section className="panel">
        <h2>₹40,000 medical bill</h2>
        <p>Original · {actions[original.action]}</p>
        <label className="field">
          Alternative payment
          <select
            className="control"
            value={choice}
            disabled={pending}
            onChange={(e) => choose(e.target.value)}
          >
            {Object.keys(r.alternatives).map((a) => (
              <option key={a} value={a}>
                {actions[a]}
              </option>
            ))}
          </select>
        </label>
        <p>
          Only payments affordable at the original checkpoint are available.
        </p>
        <table>
          <caption>Balances immediately after payment</caption>
          <thead>
            <tr>
              <th>Measure</th>
              <th>Original</th>
              <th>Alternative</th>
            </tr>
          </thead>
          <tbody>
            {fields.map(([k, label]) => (
              <tr key={k}>
                <th>{label}</th>
                <td>{money(original.balances[k])}</td>
                <td>{money(alt.balances[k])}</td>
              </tr>
            ))}
            <tr>
              <th>Score</th>
              <td>{original.score}</td>
              <td>{alt.score}</td>
            </tr>
          </tbody>
        </table>
        <p>
          Both runs use the same bill, opening balances and dates. Interest,
          investment returns and fees are excluded.
        </p>
        <Button
          disabled={
            pending ||
            saved.some(
              (b) => b.choice === choice && b.source_revision === r.revision,
            )
          }
          onClick={fork}
        >
          {pending ? "Saving…" : "Save alternative run"}
        </Button>
        {error && <p role="alert">{error}</p>}
        <div role="status">
          {saved.map((b) => (
            <p key={b.child}>
              <Link href={`/simulation/${b.child}`}>
                Open branch · {actions[b.choice]} · {b.child.slice(0, 6)} →
              </Link>
            </p>
          ))}
        </div>
      </section>
      <section className="panel">
        <h2>
          <GitBranch aria-hidden size={18} />
          Balance comparison
        </h2>
        <p>Solid bars show the original. Striped bars show the alternative.</p>
        {fields.slice(0, 3).map(([k, label]) => {
          const max = Math.max(
            1,
            Number(alt.balances[k]),
            Number(original.balances[k]),
          );
          return (
            <div className="measure" key={k}>
              <strong>{label}</strong>
              <div aria-hidden="true">
                {[original, alt].map((s) => (
                  <div
                    className="bar"
                    key={s === original ? "before" : "after"}
                    style={{ width: `${(Number(s.balances[k]) / max) * 100}%` }}
                  />
                ))}
              </div>
            </div>
          );
        })}
        <small>
          Each pair uses its own scale. The table gives exact amounts. Saved
          branches continue independently from the original.
        </small>
      </section>
    </div>
  );
}
