"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { destinations } from "@/components/layout/navigation";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/feedback";
import { Dashboard } from "./dashboard";
import { Planner } from "./planner";
import { Details } from "./details";
import { getContext, summarize, type Context, type Summary } from "./plan";

const selection = "finlit.activeLife";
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

  const title = destinations.find((item) => item.href === `/${section}`)?.label;
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      setError("");
      setState(undefined);
      try {
        const url = new URL(window.location.href);
        const requested = url.searchParams.get("profile");
        const id = requested ?? sessionStorage.getItem(selection) ?? "example";
        const context = getContext(id);
        const summary = await summarize(
          context,
          context.plan,
          controller.signal,
        );
        if (controller.signal.aborted) return;
        sessionStorage.setItem(selection, id);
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
  function select(id: string) {
    try {
      sessionStorage.setItem(selection, id);
      window.history.replaceState(
        window.history.state,
        "",
        window.location.pathname,
      );
      retry();
    } catch {
      setError("Allow browser storage to open a plan.");
    }
  }
  if (error)
    return (
      <section>
        <h1>{title}</h1>
        <p role="alert">{error}</p>
        <div className="actions">
          <Button onClick={retry}>Retry</Button>
          <Button variant="secondary" onClick={() => select("example")}>
            Use example household
          </Button>
          <Link href="/login">Practice profiles</Link>
        </div>
      </section>
    );
  if (!state) return <Skeleton label="Loading your financial plan…" />;
  const { context, summary } = state;
  return (
    <div className="finance">
      <header className="finance-header">
        <div>
          <h1>{title}</h1>
          <span>
            {context.id === "example"
              ? "Illustrative household · 30 Jun 2026"
              : "Opening plan · Virtual INR"}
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
              {context.profiles.map((p) => (
                <option value={p.id} key={p.id}>
                  {p.setup.name} · {p.setup.persona}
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
      {section === "dashboard" ? (
        <Dashboard {...state} />
      ) : section === "budget" || section === "goals" ? (
        <Planner
          key={context.id}
          section={section}
          context={context}
          summary={summary}
          onSave={setState}
        />
      ) : (
        <Details section={section} {...state} />
      )}
    </div>
  );
}
