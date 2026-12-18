"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { BookOpen, ShieldCheck, CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { read } from "./api";
import "./learning.css";

type Question = {
  id: string;
  title: string;
  prompt: string;
  options: string[];
  fraud: boolean;
};
type Progress = Record<
  string,
  { first: boolean; attempts: number; complete: boolean; mistakes: number }
>;
type Catalog = {
  version: string;
  lessons: {
    id: string;
    title: string;
    principle: string;
    example: string;
    exercise: string;
  }[];
  questions: Question[];
  progress: Progress;
};
type Result = { correct: boolean; explanation: string; progress: Progress };
const pages: Record<string, string> = {
  home: "Learning Academy",
  quizzes: "Financial literacy quizzes",
  fraud: "Fraud Simulator",
  missions: "Missions & Challenges",
  achievements: "Achievements",
  leaderboard: "Leaderboard",
};
const learningPaths = (questions: Question[]) => [
  {
    title: "Build a safety net",
    ids: ["reserves", "debt", "insurance"],
    badge: "Safety planner",
  },
  {
    title: "Understand investing",
    ids: ["compound", "inflation", "funds", "risk"],
    badge: "Risk explorer",
  },
  {
    title: "Recognize suspicious requests",
    ids: ["safety", ...questions.filter((q) => q.fraud).map((q) => q.id)],
    badge: "Fraud spotter",
  },
];

function Practice({
  item,
  version,
  progress,
  update,
}: {
  item: Question;
  version: string;
  progress: Progress;
  update: (value: Progress) => void;
}) {
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState<{ choice: number; key: string }>();
  const saved = progress[item.id];
  return (
    <form
      className="panel study-stack"
      onSubmit={async (e) => {
        e.preventDefault();
        const choice = Number(new FormData(e.currentTarget).get("choice"));
        const key = retry?.choice === choice ? retry.key : crypto.randomUUID();
        setBusy(true);
        try {
          const result = await read<Result>("education/answer", {
            question: item.id,
            choice,
            version,
            request_id: key,
          });
          update(result.progress);
          setRetry(undefined);
          setFeedback(
            (result.correct ? "Correct. " : "Try again. ") + result.explanation,
          );
        } catch {
          setRetry({ choice, key });
          setFeedback(
            "Unable to confirm your attempt. Retry or reload the lesson.",
          );
        } finally {
          setBusy(false);
        }
      }}
    >
      <div className="panel-title">
        <h2>{item.title}</h2>
        <small>
          {saved
            ? (saved.complete ? "Passed" : "In progress") +
              " · " +
              saved.attempts +
              (saved.attempts === 1 ? " attempt" : " attempts")
            : "New"}
          {saved && saved.mistakes > 0 && ` · ${saved.mistakes} incorrect`}
        </small>
      </div>
      <fieldset disabled={busy} className="study-stack">
        <legend>{item.prompt}</legend>
        {item.options.map((option, i) => (
          <label key={option} className="study-option">
            <input
              type="radio"
              name="choice"
              value={i}
              required
              onChange={() => setFeedback("")}
            />
            {option}
          </label>
        ))}
      </fieldset>
      <div>
        <Button type="submit" disabled={busy}>
          {busy ? "Checking…" : "Check answer"}
        </Button>
      </div>
      <div role="status">{feedback}</div>
    </form>
  );
}

function Calculator() {
  const [result, setResult] = useState("");
  return (
    <form
      className="panel study-stack"
      onSubmit={async (e) => {
        e.preventDefault();
        const values = Object.fromEntries(new FormData(e.currentTarget));
        try {
          const data = await read<{ gap: string; months: number }>(
            "education/calculate",
            values,
          );
          setResult(
            "Remaining gap ₹" +
              data.gap +
              " · " +
              data.months +
              " monthly contributions",
          );
        } catch {
          setResult(
            "Check the amounts and connection. Monthly savings must be positive.",
          );
        }
      }}
    >
      <h2>Time to a cash goal</h2>
      <small>
        Virtual INR · Fixed monthly savings without interest or fees
      </small>
      {[
        ["cash", "Cash saved", "20000"],
        ["target", "Target", "40000"],
        ["monthly", "Monthly savings", "2500"],
      ].map(([name, label, value]) => (
        <Field
          key={name}
          label={label}
          name={name}
          defaultValue={value}
          required
          inputMode="decimal"
          pattern="[0-9]{1,12}([.][0-9]{1,2})?"
          onChange={() => setResult("")}
        />
      ))}
      <Button type="submit">Calculate time</Button>
      <div role="status">{result}</div>
      <Link href="/intelligence/lab">Explore uncertain returns →</Link>
    </form>
  );
}

export function Academy({ course }: { course: string }) {
  const [data, setData] = useState<Catalog>();
  const [error, setError] = useState(false);
  const [term, setTerm] = useState("");
  useEffect(() => {
    let active = true;
    read<Catalog>("education/catalog")
      .then((value) => {
        if (active) setData(value);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => {
      active = false;
    };
  }, []);
  if (error)
    return <div role="alert">Academy unavailable. Reload to reconnect.</div>;
  if (!data) return <div role="status">Loading lessons…</div>;
  const { progress, questions, lessons } = data;
  const lesson = lessons.find((l) => l.id === course);
  const fraud = course === "fraud";
  const items = questions.filter((q) =>
    lesson ? q.id === course : q.fraud === fraud,
  );
  const attempted = items.filter((q) => progress[q.id]);
  const retries = attempted.reduce(
    (sum, q) => sum + progress[q.id].attempts - 1,
    0,
  );
  const completed = (ids: string[]) =>
    ids.filter((id) => progress[id]?.complete).length;
  const paths = learningPaths(questions);
  const missions = paths.filter(
    (p) => completed(p.ids) === p.ids.length,
  ).length;
  const practice = (
    <div className="study-grid">
      {items.map((item) => (
        <Practice
          key={item.id}
          item={item}
          version={data.version}
          progress={progress}
          update={(fresh) =>
            setData((current) => {
              if (!current) return current;
              // A slower response from a different card must not roll back progress.
              const progress = { ...current.progress };
              for (const [key, value] of Object.entries(fresh)) {
                if ((progress[key]?.attempts ?? 0) < value.attempts)
                  progress[key] = value;
              }
              return { ...current, progress };
            })
          }
        />
      ))}
    </div>
  );
  const cards = (
    <div className="study-grid">
      {paths.map(({ title, ids, badge }, i) => {
        const done = completed(ids);
        return (
          <section className="panel study-stack" key={title}>
            <div className="panel-title">
              {done === ids.length ? (
                <CheckCircle2 aria-hidden />
              ) : i === 2 ? (
                <ShieldCheck aria-hidden />
              ) : (
                <BookOpen aria-hidden />
              )}
              <small>
                {done} of {ids.length} passed
              </small>
            </div>
            <h2>{course === "achievements" ? badge : title}</h2>
            <progress value={done} max={ids.length} aria-label={title} />
            {course === "achievements" ? (
              <p>
                {done === ids.length
                  ? "Earned"
                  : "Complete each check to earn this badge"}{" "}
                · {title}
              </p>
            ) : (
              <small>Badge · {badge}</small>
            )}
            {lessons
              .filter((l) => ids.includes(l.id))
              .map((l) => (
                <Link key={l.id} href={`/learn/${l.id}`}>
                  {l.title}
                  {progress[l.id]?.complete ? " ✓" : " →"}
                </Link>
              ))}
            {i === 2 && (
              <Link href="/learn/fraud">Practice fraud scenarios →</Link>
            )}
          </section>
        );
      })}
    </div>
  );
  return (
    <div className="finance study study-stack">
      <header className="finance-header">
        <div>
          <small>
            {data.version} · {missions} of 3 missions complete
          </small>
          <h1>
            {lesson?.title ??
              (Object.hasOwn(pages, course)
                ? pages[course]
                : "Lesson unavailable")}
          </h1>
        </div>
        <nav className="finance-controls" aria-label="Learning activities">
          {Object.entries(pages)
            .slice(0, 5)
            .map(([key, label]) => (
              <Link
                key={key}
                aria-current={key === course ? "page" : undefined}
                href={key === "home" ? "/learn" : `/learn/${key}`}
              >
                {label}
              </Link>
            ))}
        </nav>
      </header>
      {course === "home" ? (
        <>
          {cards}
          <div className="study-grid">
            <section className="panel study-stack">
              <h2>Concept glossary</h2>
              <Field
                label="Find a concept"
                type="search"
                value={term}
                onChange={(e) => setTerm(e.target.value)}
              />
              {lessons
                .filter((l) =>
                  `${l.title} ${l.principle}`
                    .toLowerCase()
                    .includes(term.trim().toLowerCase()),
                )
                .map((l) => (
                  <details key={l.id}>
                    <summary>{l.title}</summary>
                    <p>{l.principle}</p>
                    <Link href={`/learn/${l.id}`}>Open lesson →</Link>
                  </details>
                ))}
              <Link href="/intelligence/mentor">Ask the local mentor →</Link>
            </section>
            <Calculator />
          </div>
        </>
      ) : lesson ? (
        <>
          <article className="panel study-stack">
            <h2>Core idea</h2>
            <p>{lesson.principle}</p>
            <h2>Worked example</h2>
            <p>{lesson.example}</p>
            <strong>{lesson.exercise}</strong>
            {course === "inflation" && (
              <a href="https://investor.sebi.gov.in/moneymatters-inflation.html">
                SEBI guide to inflation
              </a>
            )}
          </article>
          {practice}
        </>
      ) : fraud || course === "quizzes" ? (
        <>
          <section className="panel study-stack">
            <h2>{fraud ? "Fraud awareness" : "Quiz progress"}</h2>
            <strong>
              {attempted.filter((q) => progress[q.id].first).length} of{" "}
              {attempted.length} correct on first attempt · {retries}{" "}
              {retries === 1 ? "retry" : "retries"} ·{" "}
              {completed(items.map((q) => q.id))} of {items.length} passed
            </strong>
            {fraud && (
              <>
                <p>
                  These messages are fictional. Choose what you would do. Never
                  share credentials. Practice results stay separate from your
                  life score.
                </p>
                <div className="finance-controls">
                  <a href="https://www.npci.org.in/fraud-awareness">
                    NPCI fraud guidance
                  </a>
                  <a href="https://investor.sebi.gov.in/spot-any-scam.html">
                    SEBI warning signs
                  </a>
                </div>
              </>
            )}
          </section>
          {practice}
        </>
      ) : course === "missions" || course === "achievements" ? (
        cards
      ) : course === "leaderboard" ? (
        <p>Public rankings are deferred. Your practice results are private.</p>
      ) : (
        <Link href="/learn">Browse available lessons</Link>
      )}
      <small>
        Guest progress is tied to this browser for 30 days. Clearing cookies
        removes access.
      </small>
    </div>
  );
}
