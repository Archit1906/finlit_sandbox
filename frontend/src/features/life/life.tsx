"use client";
import { privateRequest } from "../../lib/private-request";
import Link from "next/link";
import { MentorDrawer } from "@/features/learning/mentor";
import { useRouter } from "next/navigation";
import { Review } from "../public/review";
import {
  directory,
  settings,
  requestKey,
  type Directory,
  type Snapshot,
} from "../finance/profiles";
import { useEffect, useEffectEvent, useState, useRef } from "react";
import {
  ArrowRight,
  CalendarDays,
  Pause,
  Play,
  StepForward,
  HeartPulse,
  Clock3,
} from "lucide-react";
import { CurrencyValue as Money } from "@/components/financial/values";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Skeleton } from "@/components/ui/feedback";
import { loadProfiles, type SavedProfile } from "@/features/public/profiles";

const metrics = {
  cash: "Available cash",
  investments: "Investments",
  debt: "Debt",
  worth: "Net worth",
};
const fields = Object.keys(metrics) as (keyof typeof metrics)[];
type Values = Record<keyof typeof metrics, string>;
type Listing = { id: string; name: string };
const methods = {
  savings: ["Use savings", "Your cash reserve may be harder to rebuild."],
  sale: ["Sell holdings", "You give up exposure to future gains and losses."],
  credit: ["Use credit", "Carrying the card balance could incur interest."],
  loan: ["Take a loan", "Repayments may reduce future monthly flexibility."],
} as const;
type Method = keyof typeof methods;
const options = Object.keys(methods) as Method[];
type Run = Listing & {
  snapshot?: Snapshot;
  revision: number;
  date: string;
  status: string;
  balances: Values;
  history: {
    date: string;
    action: Method | "open" | "advance";
    balances: Values;
  }[];
  previews: Partial<Record<Method, Values | null>>;
};

async function request<T>(id = "", payload?: object): Promise<T> {
  const response = await privateRequest(id ? `/api/life/${id}` : "/api/life", {
    cache: "no-store",
    ...(payload
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      : {}),
  });
  if (!response.ok)
    throw new Error(
      response.status === 404
        ? "Run unavailable in this browser."
        : response.status === 409
          ? "This run has changed. Reload before continuing."
          : "Cannot reach simulation storage. Check the API and PostgreSQL connection.",
    );
  return response.json();
}
function Failure({ message }: { message: string }) {
  return (
    <div role="alert">
      <p>{message}</p>
      <Button onClick={() => location.reload()}>Reload</Button>{" "}
      <Link href="/simulation">All runs</Link>
    </div>
  );
}
export function Life({ id, view }: { id?: string; view?: string }) {
  const [run, setRun] = useState<Run>();
  const [list, setList] = useState<Listing[]>();
  const [account, setAccount] = useState<Directory | null>(null);
  const [profiles, setProfiles] = useState<SavedProfile[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    async function load() {
      if (id && id !== "new") {
        const data = await request<Run>(id);
        if (active) setRun(data);
      } else {
        const [data, saved] = await Promise.all([
          request<Listing[]>(),
          directory(),
        ]);
        if (active) {
          setAccount(saved);
          try {
            setProfiles(
              loadProfiles().filter(
                (p) =>
                  p.setup.mode === "Financial life" &&
                  !p.id.startsWith("account:"),
              ),
            );
          } catch {
            if (!saved) throw Error("Browser storage unavailable.");
          }
          setList(data);
        }
      }
    }
    load().catch((e) => {
      if (active) setError(e.message);
    });
    return () => {
      active = false;
    };
  }, [id]);
  return (
    <div className="life">
      {error ? (
        <Failure message={error} />
      ) : run ? (
        <Workspace run={run} view={view} update={setRun} />
      ) : list ? (
        id === "new" ? (
          <NewRun profiles={profiles} account={account} />
        ) : (
          <section className="life-library">
            <header className="finance-header">
              <h1>Life Simulator</h1>
              <Link className="action" href="/simulation/new">
                New simulation
              </Link>
            </header>
            <div className="panel">
              <h2>One week with an unexpected expense</h2>
              <p>
                Advance day by day, or let the clock run until a decision needs
                you. Compare how each choice affects your cash, investments and
                debt before you commit.
              </p>
              <Link href="/simulation/new">Set up a practice run →</Link>
            </div>
            <h2>Saved runs</h2>
            <p>
              {account
                ? "Virtual INR · Signed-in life workspace. Profile versions are frozen when you start a run."
                : "Virtual INR · Access is tied to this browser’s 30-day guest cookie. Anyone using this browser can open these runs."}
            </p>
            {list.length === 0 ? (
              <p>No runs yet. Your first run will appear here.</p>
            ) : (
              <ul>
                {list.map((item) => (
                  <li key={item.id}>
                    <Link href={`/simulation/${item.id}`}>
                      <span>{item.name}</span>{" "}
                      <small>Run {item.id.slice(0, 8)}</small>{" "}
                      <ArrowRight size={16} aria-hidden />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )
      ) : (
        <Skeleton label="Loading simulation…" />
      )}
    </div>
  );
}

function NewRun({
  profiles,
  account,
}: {
  profiles: SavedProfile[];
  account: Directory | null;
}) {
  const attempt = useRef<{ body: string; key: string } | null>(null);
  const active = account?.profiles.find((p) => p.active);
  const router = useRouter();
  const [source, select] = useState(
    active ? `account:${active.id}` : "example",
  );
  const [pending, busy] = useState(false);
  const [error, fail] = useState("");
  const saved = account?.profiles.find((p) => source === `account:${p.id}`);
  const setup = saved?.setup ?? profiles.find((p) => p.id === source)?.setup;
  return (
    <section className="life-library">
      <h1>New simulation</h1>
      <p>01–07 Jul 2026 · Seven-day exercise · Virtual INR</p>
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          if (pending) return;
          const name = String(new FormData(e.currentTarget).get("name")).trim();
          busy(true);
          try {
            const result = await request<Run>(
              requestKey(attempt, { name, source, setup }),
              {
                name,
                action: "open",
                ...(saved
                  ? {
                      source: "account",
                      profile_id: saved.id,
                      version: saved.version,
                    }
                  : setup
                    ? {
                        source: "Financial life",
                        cash: setup.savings,
                        debt: setup.debt,
                      }
                    : { source: "example" }),
              },
            );
            router.replace(`/simulation/${result.id}`);
          } catch (e) {
            fail(e instanceof Error ? e.message : "Unable to start.");
            busy(false);
          }
        }}
      >
        <Field
          label="Run name"
          name="name"
          defaultValue="Emergency planning"
          maxLength={48}
          pattern=".*\S.*"
          required
        />
        <label className="field">
          Opening balances
          <select
            className="control"
            value={source}
            onChange={(e) => select(e.target.value)}
          >
            <option value="example">Example household</option>
            {account?.profiles
              .filter((p) => p.state === "available")
              .map((p) => (
                <option key={p.id} value={`account:${p.id}`}>
                  Account · {p.setup.name} · v{p.version}
                </option>
              ))}
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.setup.name} · Guest
              </option>
            ))}
          </select>
        </label>
        <p>
          Cash <Money amount={setup?.savings ?? "60000"} /> · Investments{" "}
          <Money amount={setup ? "0" : "120000"} /> · Debt{" "}
          <Money amount={setup?.debt ?? "0"} />
        </p>
        <p>
          This isolated exercise models only the immediate cost of a shock.
          Income, recurring costs, price changes, taxes, fees and interest are
          excluded. Credit and loan options assume approval.
        </p>
        <p>
          {saved
            ? "Opening amounts come from the saved account version shown above. Later edits cannot change this run."
            : "Use fictional details. Removing a guest profile leaves its runs intact."}
        </p>
        <div className="actions">
          <Button type="submit" disabled={pending}>
            Start run
          </Button>
          <Link href="/simulation">Cancel</Link>
        </div>
        {error && <Failure message={error} />}
      </form>
    </section>
  );
}

function Timeline({ run, full = false }: { run: Run; full?: boolean }) {
  return (
    <ol className="life-log">
      {run.history.map((entry) => (
        <li key={entry.date + entry.action}>
          <small>{entry.date}</small>
          <strong>
            {entry.action === "open"
              ? "Opening balances"
              : entry.action === "advance"
                ? entry.date === "03 Jul 2026"
                  ? "Medical bill arrived"
                  : entry.date === "07 Jul 2026"
                    ? "Week complete"
                    : "Day advanced"
                : methods[entry.action][0]}
          </strong>
          {full && (
            <span>
              Net worth <Money amount={entry.balances.worth} />
            </span>
          )}
        </li>
      ))}
    </ol>
  );
}
function Impact({ before, after }: { before: Values; after: Values }) {
  return (
    <dl className="life-impact">
      {fields.map((key) => (
        <div key={key}>
          <dt>{metrics[key]}</dt>
          <dd>
            <Money amount={before[key]} />
            <span aria-hidden> → </span>
            <span className="sr-only"> to </span>
            <strong>
              <Money amount={after[key]} />
            </strong>
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Workspace({
  run,
  view,
  update,
}: {
  run: Run;
  view?: string;
  update: (run: Run) => void;
}) {
  const [playing, play] = useState(false);
  const [speed, setSpeed] = useState("1");
  const [choice, choose] = useState<Method>();
  const [pending, busy] = useState(false);
  const [error, fail] = useState("");
  const required = run.status === "Decision required";
  const done = run.status === "Complete";
  const preview = choice && run.previews[choice];
  const path = `/simulation/${run.id}`;
  const paid = run.history.find(
    (item) => item.action !== "open" && item.action !== "advance",
  );
  async function send(action: string) {
    if (pending || error) return;
    busy(true);
    try {
      const next = await request<Run>(run.id, {
        action,
        revision: run.revision,
        key: crypto.randomUUID(),
      });
      if (next.status !== "Paused") play(false);
      update(next);
      choose(undefined);
    } catch (e) {
      play(false);
      fail(e instanceof Error ? e.message : "Reload to check the saved state.");
    } finally {
      busy(false);
    }
  }
  const tick = useEffectEvent(() => send("advance"));
  useEffect(() => {
    if (!playing || pending || required || done) return;
    const timer = setTimeout(tick, 3000 / Number(speed));
    return () => clearTimeout(timer);
  }, [playing, pending, required, done, speed]);
  return (
    <>
      <header className="finance-header">
        <div>
          <small>Life Simulator · Virtual INR</small>
          <h1>{run.name}</h1>
        </div>
        <MentorDrawer id={run.id} pause={() => play(false)} />
        <div className="life-status" role="status">
          <CalendarDays aria-hidden size={17} />
          {run.date}
          <strong>{playing ? "Playing" : run.status}</strong>
        </div>
      </header>
      {run.snapshot && (
        <details className="panel profile-snapshot">
          <summary>
            Frozen account profile · {run.snapshot.setup.name} · v
            {run.snapshot.version}
          </summary>
          <p>
            Opening assumptions at run creation. Later changes to this profile
            do not affect this exercise.
          </p>
          <Review
            setup={settings(run.snapshot.setup)}
            preferences={run.snapshot.setup}
          />
        </details>
      )}
      <nav aria-label="Run views">
        {[
          ["", "Workspace"],
          ["/timeline", "Timeline"],
          ["/summary", "Summary"],
        ].map(([suffix, label]) => (
          <Link
            key={label}
            aria-current={
              (view ? `/${view}` : "") === suffix ? "page" : undefined
            }
            href={path + suffix}
          >
            {label}
          </Link>
        ))}
      </nav>
      <dl className="life-strip">
        {fields.map((key) => (
          <div key={key}>
            <dt>{metrics[key]}</dt>
            <dd>
              <Money amount={run.balances[key]} />
            </dd>
          </div>
        ))}
      </dl>
      {error && <Failure message={error} />}
      {view === "timeline" ? (
        <section className="panel">
          <h2>Decision timeline</h2>
          <Timeline run={run} full />
        </section>
      ) : view === "summary" ? (
        <section className="panel">
          <h2>{done ? "Final summary" : "Run so far"}</h2>
          <p>
            Opening balances compared with {run.date}.{" "}
            {paid && paid.action !== "advance" && paid.action !== "open"
              ? methods[paid.action][1]
              : "No payment recorded."}
          </p>
          <Impact before={run.history[0].balances} after={run.balances} />
          <Link href={`/intelligence/health?run=${run.id}`}>
            Inspect financial health →
          </Link>
          {done && (
            <div>
              <Link href={`/intelligence/mentor?run=${run.id}`}>
                Review with mentor →
              </Link>
              {" · "}
              <a href={`/api/education/debrief/${run.id}`} download>
                Download debrief PDF
              </a>
            </div>
          )}
        </section>
      ) : (
        <>
          <div className="life-grid">
            <details className="panel life-history" open>
              <summary>Timeline</summary>
              <Timeline run={run} />
            </details>
            <section className="panel life-event">
              {required ? (
                <>
                  <div className="life-kicker">
                    <HeartPulse size={20} aria-hidden />
                    Required decision
                  </div>
                  <h2>A ₹40,000 medical bill arrives</h2>
                  <p>
                    Payment is due today. The clock will wait until you confirm
                    how to cover it.
                  </p>
                  <fieldset disabled={pending || !!error}>
                    <legend>Payment method</legend>
                    {options.map((method) => (
                      <label key={method}>
                        <input
                          type="radio"
                          name="method"
                          disabled={!run.previews[method]}
                          checked={choice === method}
                          onChange={() => choose(method)}
                        />
                        {methods[method][0]}
                        {!run.previews[method] && (
                          <small>Insufficient balance</small>
                        )}
                      </label>
                    ))}
                  </fieldset>
                </>
              ) : (
                <>
                  <div className="life-kicker">
                    <Clock3 size={18} aria-hidden />
                    01–07 Jul 2026
                  </div>
                  <h2>
                    {done
                      ? "Week complete"
                      : paid
                        ? "Medical bill settled"
                        : "Your week is underway"}
                  </h2>
                  <p>
                    {done
                      ? "Review your opening and closing balances, or start a separate run to try another choice."
                      : paid
                        ? "Your payment is recorded. Advance through the rest of the week to review the outcome."
                        : "Review your opening balances. Advance one day or press Play to move automatically. The clock stops for required decisions."}
                  </p>
                  <Link href={done ? `${path}/summary` : `${path}/timeline`}>
                    {done ? "View final summary" : "Review timeline"} →
                  </Link>
                </>
              )}
            </section>
            <aside className="panel" aria-label="Impact inspector">
              <h2>{required ? "Immediate impact" : "Balance changes"}</h2>
              <div aria-live="polite">
                {required && !preview ? (
                  <p>
                    Select a payment method to compare current and resulting
                    balances.
                  </p>
                ) : (
                  <Impact
                    before={required ? run.balances : run.history[0].balances}
                    after={preview || run.balances}
                  />
                )}
                {preview && choice && (
                  <>
                    <h3>Possible future effects</h3>
                    <p>
                      {methods[choice][1]} Fees, taxes and interest are
                      excluded.
                    </p>
                  </>
                )}
              </div>
              {preview && choice && (
                <Button
                  disabled={pending || !!error}
                  onClick={() => send(choice)}
                >
                  Confirm payment
                </Button>
              )}
              {!required && (
                <p>
                  Opening → current · Illustrative values. Only the immediate
                  expense is modeled.
                </p>
              )}
            </aside>
          </div>
          <footer>
            {done ? (
              <Link href="/simulation/new">Start another run</Link>
            ) : (
              <>
                <Button
                  variant="secondary"
                  disabled={required || !!error}
                  onClick={() => play(!playing)}
                >
                  {playing ? (
                    <Pause aria-hidden size={16} />
                  ) : (
                    <Play aria-hidden size={16} />
                  )}
                  {playing ? "Pause" : "Play"}
                </Button>
                <Button
                  disabled={required || pending || playing || !!error}
                  onClick={() => send("advance")}
                >
                  <StepForward size={16} aria-hidden />
                  Advance a day
                </Button>
                <label>
                  Speed{" "}
                  <select
                    className="control"
                    value={speed}
                    onChange={(e) => setSpeed(e.target.value)}
                  >
                    {["1", "2", "4"].map((s) => (
                      <option key={s} value={s}>
                        {s}×
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
            <small>
              {pending
                ? "Saving…"
                : error
                  ? "Check saved state"
                  : "Progress saved"}
            </small>
            {!pending && (
              <Link href="/simulation" onClick={() => play(false)}>
                Save &amp; exit
              </Link>
            )}
          </footer>
        </>
      )}
    </>
  );
}
