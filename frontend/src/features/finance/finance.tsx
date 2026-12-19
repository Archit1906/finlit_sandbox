"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { overviewQuery } from "./wallet";
import { useEffect, useState } from "react";
import { destinations } from "@/components/layout/navigation";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/feedback";
import { directory, write, type Directory } from "./profiles";
import { ProfileManager } from "./profile-manager";
import { Dashboard } from "./dashboard";
import { Planner } from "./planner";
import { Details } from "./details";
import { getContext, summarize, type Context, type Summary } from "./plan";

function selection(account: Directory | null) {
  const active = account?.profiles.find((p) => p.active);
  return account
    ? `finlit.view.${account.session_id}.${active?.id ?? "none"}`
    : "finlit.activeLife";
}
export function Finance({ section }: { section: string }) {
  const [revision, reload] = useState(0);
  return (
    <FinanceView
      section={section}
      key={revision}
      retry={() => reload((value) => value + 1)}
    />
  );
}
function FinanceView({
  section,
  retry,
}: {
  section: string;
  retry: () => void;
}) {
  const [state, setState] = useState<{ context: Context; summary: Summary }>();
  const [error, setError] = useState("");
  const [empty, setEmpty] = useState<Directory>();
  const selected = state?.context.current;
  const needsWallet =
    !!selected && ["dashboard", "markets/portfolio", "debt"].includes(section);
  const overview = useQuery({
    ...overviewQuery(
      selected?.id ?? "",
      selected?.version ?? 0,
      state?.context.account?.session_id ?? "",
    ),
    enabled: needsWallet,
    refetchOnWindowFocus: true,
  });

  const title = destinations.find((item) => item.href === `/${section}`)?.label;
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setError("");
      setState(undefined);
      try {
        const url = new URL(window.location.href);
        const requested = url.searchParams.get("profile");
        const account = await directory(controller.signal);
        const active = account?.profiles.find((p) => p.active);
        const key = selection(account);
        if (account && !active && !requested && !sessionStorage.getItem(key)) {
          if (!controller.signal.aborted) setEmpty(account);
          return;
        }
        const id =
          requested ??
          sessionStorage.getItem(key) ??
          (active ? `account:${active.id}` : "example");
        const context = getContext(id, account);
        const summary = await summarize(
          context,
          context.plan,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        if (!context.current) sessionStorage.setItem(key, id);
        if (requested) {
          url.searchParams.delete("profile");
          window.history.replaceState(window.history.state, "", url);
        }
        setState({ context, summary });
      } catch (err) {
        if (!controller.signal.aborted)
          setError(
            err instanceof Error ? err.message : "Unable to load this plan.",
          );
      }
    }
    load();
    return () => controller.abort();
  }, []);
  async function select(id: string) {
    try {
      const account = state?.context.account ?? null;
      const target = account?.profiles.find((p) => id === `account:${p.id}`);
      if (account && target) {
        await write(
          account.session_id,
          { profile: target, command: { action: "select" } },
          crypto.randomUUID(),
        );
        sessionStorage.removeItem(
          `finlit.view.${account.session_id}.${target.id}`,
        );
      } else sessionStorage.setItem(selection(account), id);
      window.history.replaceState(
        window.history.state,
        "",
        window.location.pathname,
      );
      retry();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Allow browser storage to open a plan.",
      );
    }
  }
  if (error || overview.error)
    return (
      <section>
        <h1>{title}</h1>
        <p role="alert">{error || overview.error?.message}</p>
        <div className="actions">
          <Button onClick={retry}>Retry</Button>
          <Button variant="secondary" onClick={() => select("example")}>
            Use example household
          </Button>
          <Link href="/login">Practice profiles</Link>
        </div>
      </section>
    );
  if (empty)
    return (
      <div className="finance">
        <h1>{title}</h1>
        <p>
          No active account profile. Select a saved profile or create one to see
          your plan.
        </p>
        <ProfileManager directory={empty} reload={retry} />
        <Button
          variant="secondary"
          onClick={() => {
            sessionStorage.setItem(selection(empty), "example");
            retry();
          }}
        >
          Use example household
        </Button>
      </div>
    );
  if (!state) return <Skeleton label="Loading your financial plan…" />;
  if (needsWallet && !overview.data)
    return <Skeleton label="Checking wallet balances…" />;
  const { context, summary } = state;
  const wallet = overview.data?.wallet;
  const bank = wallet?.accounts.find((a) => a.kind === "bank");
  if (wallet && !bank)
    return (
      <p role="alert">
        Primary account unavailable. Refresh before using these balances.
      </p>
    );
  const verified =
    wallet && bank
      ? {
          ...summary,
          net_worth: wallet.summary.net_worth,
          cash: wallet.summary.available_cash,
          investments: wallet.summary.investment_holdings,
          debt: wallet.summary.outstanding_liabilities,
          assets: {
            "Primary bank": bank.settled,
            Savings: wallet.summary.savings,
            "Emergency fund": wallet.summary.emergency_reserves,
            "Investment cash": wallet.summary.investment_cash,
            Holdings: wallet.summary.investment_holdings,
          },
        }
      : summary;
  return (
    <div className="finance">
      <header className="finance-header">
        <div>
          <h1>{title}</h1>
          <span>
            {context.current
              ? `Account profile · Version ${context.current.version} · Virtual INR`
              : context.id === "example"
                ? "Illustrative household · 30 Jun 2026"
                : "Guest profile · Opening assumptions · Virtual INR"}
          </span>
        </div>
        <div className="finance-controls">
          <label>
            <span className="sr-only">Life profile</span>
            <select
              className="control"
              value={context.id}
              onChange={(e) => select(e.target.value)}
            >
              <option value="example">Example household</option>
              {context.account?.profiles
                .filter((p) => p.state === "available")
                .map((p) => (
                  <option key={p.id} value={`account:${p.id}`}>
                    Account · {p.setup.name} · v{p.version}
                  </option>
                ))}
              {context.profiles.map((p) => (
                <option value={p.id} key={p.id}>
                  {p.setup.name} · {p.setup.persona} · Guest
                </option>
              ))}
            </select>
          </label>
          {section === "dashboard" ? (
            <Link className="action" href="/budget">
              Edit budget
            </Link>
          ) : (
            <Link href="/dashboard">Dashboard</Link>
          )}
        </div>
      </header>
      {section === "profile" && context.account && (
        <ProfileManager directory={context.account} reload={retry} />
      )}
      {needsWallet && (
        <section className="panel profile-snapshot">
          {wallet ? (
            <>
              <h2>
                Integrated virtual wallet · Frozen profile v
                {wallet.profile_version}
              </h2>
              <p>
                Ledger revision {wallet.revision} · Independent practice and
                simulation books excluded.
              </p>
            </>
          ) : (
            <>
              <h2>Wallet balances unavailable</h2>
              <p>
                No wallet for this profile in the selected life workspace. Check
                your workspace or open a virtual wallet.
              </p>
            </>
          )}
          <Link href="/profile">Manage wallet</Link>
        </section>
      )}
      {section === "dashboard" ? (
        <Dashboard
          context={context}
          summary={verified}
          overview={overview.data}
        />
      ) : section === "budget" || section === "goals" ? (
        <Planner
          key={context.id}
          section={section}
          context={context}
          summary={summary}
          onSave={setState}
        />
      ) : needsWallet && !wallet ? null : (
        <Details section={section} context={context} summary={verified} />
      )}
    </div>
  );
}
