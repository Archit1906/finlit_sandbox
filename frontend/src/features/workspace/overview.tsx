import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { AnalysisProps } from "./activity";
import type { Result } from "./health";

export type Overview = {
  simulation: string;
  persona: string;
  engine: string;
  cursor: number;
  completed: number;
  revision: number;
  capabilities: string[];
  balances: Record<string, string | null>;
  health: Result;
  event_paid: string | null;
  final: Record<string, string | null> | null;
  activity: Record<string, string>;
  counts: Record<string, number>;
  dues: {
    id: string;
    name: string;
    past: string;
    installment: string | null;
    next_boundary: string | null;
  }[];
};

function Metrics({ values }: { values: Record<string, string | null> }) {
  return (
    <dl className="clock-facts">
      {Object.entries(values).map(([key, value]) => (
        <div key={key}>
          <dt>{key}</dt>
          <dd>{value == null ? "Unavailable" : `₹${value}`}</dd>
        </div>
      ))}
    </dl>
  );
}

const targets = [
  ["overview", "Overview"],
  ["controls", "Controls"],
  ["statement", "Statements"],
  ["budget", "Budget & expenses"],
  ["savings", "Savings & goals"],
  ["debt", "Cards & loans"],
  ["events", "Events & recovery"],
  ["decisions", "Timeline"],
  ["health", "Health"],
  ["portfolio", "Life portfolio"],
  ["marketplace", "Marketplace"],
  ["transactions", "Transactions"],
];
function jump(id: string) {
  const panel = document.getElementById(`life-${id}`);
  if (!panel) return;
  if (panel instanceof HTMLDetailsElement) panel.open = true;
  else if (["life-savings", "life-budget", "life-debt"].includes(panel.id)) {
    const details = panel.querySelector("details");
    if (details) details.open = true;
  }
  panel.focus({ preventScroll: true });
  panel.scrollIntoView({ block: "start" });
}
export function Navigation({ monthly }: { monthly: boolean }) {
  return (
    <nav aria-label="Selected simulation" className="life-nav">
      {targets
        .filter(
          ([id]) =>
            monthly ||
            [
              "overview",
              "controls",
              "decisions",
              "health",
              "portfolio",
              "marketplace",
              "transactions",
            ].includes(id),
        )
        .map(([id, label]) => (
          <button key={id} type="button" onClick={() => jump(id)}>
            {label}
          </button>
        ))}
    </nav>
  );
}

export function Summary({ data: o }: { data: Overview }) {
  const score = o.health.latest;
  const primary = [
    "Available bank",
    "Settled cash",
    "Liabilities",
    "Net worth",
  ];
  const rest = Object.fromEntries(
    Object.entries(o.balances).filter(([name]) => !primary.includes(name)),
  );
  return (
    <section
      id="life-overview"
      tabIndex={-1}
      className="cashflow"
      aria-label="Simulation overview"
    >
      <h3>Life book · virtual INR</h3>
      <p>
        Session {o.simulation} · {o.persona} · {o.engine}
      </p>
      <div className="life-metrics">
        <Metrics
          values={Object.fromEntries(primary.map((k) => [k, o.balances[k]]))}
        />
      </div>
      <Metrics values={rest} />
      <p>
        Net worth includes settled cash, marked holdings and pending proceeds
        less principal and accrued interest. Settled cash includes reserved
        funds, emergency cash and savings once. Required installments are part
        of debt. Unpaid essential bills are separate. Profile wallets and
        independent stock practice are excluded.
      </p>
      {!("General savings" in o.balances) && (
        <p>Detailed savings allocations unavailable for this engine.</p>
      )}
      {!("Loan principal" in o.balances) && (
        <p>
          Contract breakdown unavailable. Recorded liabilities are included.
        </p>
      )}
      {score ? (
        <p className="bill">
          <strong>
            Last completed score · {score.score}/100 · {score.classification}
          </strong>{" "}
          · Period {score.period} · {score.coverage}% coverage{" "}
          {score.limited && "· Limited"}
        </p>
      ) : (
        <p>No completed score available. Open Financial Health for details.</p>
      )}
      {!!Object.keys(o.activity).length && (
        <details>
          <summary>Posted since the last close</summary>
          <p>These movements are already included in current balances.</p>
          <Metrics values={o.activity} />
        </details>
      )}
      {o.final && (
        <section aria-label="Final summary" className="bill">
          <h3>Final summary</h3>
          <Metrics values={o.final} />
          <p>
            Completion stops the clock. Remaining debts and bills stay
            outstanding. See final balances above and the timeline for
            milestones.
          </p>
          {!("Earned income" in o.final) && (
            <p>Monthly totals were not recorded in this engine.</p>
          )}
          {!("Events at close" in o.counts) && (
            <p>Dynamic event and recovery metrics unavailable.</p>
          )}
        </section>
      )}
      <dl className="clock-facts">
        {Object.entries(o.counts).map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

type Journal = {
  more: boolean;
  items: {
    id: string;
    date: string;
    cursor: number;
    revision: number;
    kind: string;
    postings: string[];
    inherited: boolean;
  }[];
};
export function JournalView({ load, revision }: AnalysisProps) {
  const [rows, setRows] = useState<Journal>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function read() {
    setBusy(true);
    setError("");
    const last = rows?.items.at(-1);
    try {
      const page = await load<Journal>(
        `/transactions?revision=${revision}${last ? `&before=${last.cursor}` : ""}`,
      );
      setRows({
        items: [...(rows?.items ?? []), ...page.items],
        more: page.more,
      });
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Unable to verify history. Reopen this session.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details
      className="cashflow"
      id="life-transactions"
      tabIndex={-1}
      onToggle={(e) => {
        if (e.currentTarget.open && !rows && !busy && !error) void read();
      }}
    >
      <summary>Transaction history</summary>
      <p>
        Newest first. Signed journal entries show debits as positive and credits
        as negative.
      </p>
      {busy && <p role="status">Reconciling journal…</p>}
      {error && <p role="alert">{error}</p>}
      {rows && !rows.items.length && <p>No transactions yet.</p>}
      {rows?.items.map((t) => (
        <div className="bill" key={t.id}>
          <strong>
            #{t.cursor} · {t.kind.replaceAll("_", " ")}
          </strong>
          <p>
            {t.inherited ? "Inherited at fork" : "Recorded"} · {t.date} ·
            Revision {t.revision}
          </p>
          <p>{t.postings.join(" · ")}</p>
          <small>{t.id}</small>
        </div>
      ))}
      {(rows?.more || error) && (
        <Button disabled={busy} onClick={() => read()}>
          {error ? "Retry history" : "Earlier transactions"}
        </Button>
      )}
    </details>
  );
}
