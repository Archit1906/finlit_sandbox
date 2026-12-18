"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Dialog } from "radix-ui";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { read } from "./api";
import "./learning.css";

type Context = {
  date: string;
  revision: number;
  version: string;
  score: string;
  coverage: number;
  complete: boolean;
  method: string | null;
  balances: Record<string, string>;
};
type Response = {
  context: Context | null;
  lesson: string | null;
  text: string;
  version: string;
};
type Message = Response & { question: string; key: string };

function Conversation({
  id,
  compact = false,
}: {
  id: string;
  compact?: boolean;
}) {
  const [level, setLevel] = useState("Beginner");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [context, setContext] = useState<Context | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(Boolean(id));
  const [active, select] = useState(0);
  const message = messages[active];
  useEffect(() => {
    if (!id) return;
    let live = true;
    read<Response>("education/mentor", { run_id: id })
      .then((r) => {
        if (live) setContext(r.context);
      })
      .catch(() => {
        if (live)
          setError("Verified context unavailable. Reopen an exercise you own.");
      })
      .finally(() => {
        if (live) setPending(false);
      });
    return () => {
      live = false;
    };
  }, [id]);
  async function send(prompt: string) {
    if (!prompt.trim() || pending) return;
    if (/@|[0-9]{4,}|password|passphrase|\botp\b/i.test(prompt)) {
      setError("Remove personal details, passwords and codes before asking.");
      return;
    }
    setPending(true);
    setError("");
    try {
      const response = await read<Response>("education/mentor", {
        question: prompt,
        run_id: id || null,
        level,
      });
      setContext(response.context);
      setMessages(
        [
          { ...response, question: prompt, key: crypto.randomUUID() },
          ...messages,
        ].slice(0, 20),
      );
      select(0);
      setQuestion("");
    } catch {
      setError("Mentor unavailable. Try again or explore the academy.");
    } finally {
      setPending(false);
    }
  }
  return (
    <div className={compact ? "study-stack" : "mentor-grid"}>
      {!compact && (
        <aside className="panel study-stack">
          <h2>Conversation history</h2>
          <small>
            Last 20 questions in this view. Switching runs clears the history.
          </small>
          {messages.map((m, i) => (
            <button
              type="button"
              key={m.key}
              className="study-option"
              aria-pressed={active === i}
              onClick={() => select(i)}
            >
              {m.question}
            </button>
          ))}
        </aside>
      )}
      <section className="panel study-stack">
        <h2>Ask about a concept or decision</h2>
        <div className="finance-controls">
          {(id
            ? ["Explain my decision", "Explain my score"]
            : ["What is liquidity?", "Explain compound interest"]
          ).map((q) => (
            <Button
              key={q}
              variant="secondary"
              disabled={pending}
              onClick={() => send(q)}
            >
              {q}
            </Button>
          ))}
        </div>
        <div role="status" className="study-answer">
          {pending ? (
            "Checking local evidence…"
          ) : message ? (
            <>
              <strong>{message.question}</strong>
              <p>{message.text}</p>
              <small>
                {message.version}
                {message.context
                  ? ` · Revision ${message.context.revision}`
                  : ""}
              </small>{" "}
              {message.lesson && (
                <Link href={`/learn/${message.lesson}`}>Read lesson →</Link>
              )}
            </>
          ) : (
            "I use curated lessons and your selected exercise. I can explain outcomes but cannot make trades or change balances."
          )}
        </div>
        <form
          className="study-stack"
          onSubmit={(e) => {
            e.preventDefault();
            send(question);
          }}
        >
          <label className="study-stack">
            Explanation level
            <select
              className="control"
              value={level}
              onChange={(e) => setLevel(e.target.value)}
            >
              {["Beginner", "Intermediate", "Advanced"].map((l) => (
                <option key={l}>{l}</option>
              ))}
            </select>
          </label>
          <Field
            label="Your question"
            hint="Keep names, account details and codes private."
            required
            maxLength={300}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <Button type="submit" disabled={pending}>
            Ask mentor
          </Button>
        </form>
        {error && (
          <p role="alert">
            {error} <Link href="/learn">Open academy</Link>
          </p>
        )}
      </section>
      <Evidence id={id} data={message?.context ?? context} />
    </div>
  );
}
function Evidence({ id, data }: { id: string; data: Context | null }) {
  return (
    <aside className="panel study-stack">
      <h2>Verified context</h2>
      {data ? (
        <>
          <small>
            {data.version} · Revision {data.revision} · {data.date}
          </small>
          <dl>
            {Object.entries(data.balances).map(([field, value]) => (
              <div key={field} className="panel-title">
                <dt>{field === "worth" ? "Net worth" : field}</dt>
                <dd>₹{value}</dd>
              </div>
            ))}
          </dl>
          <strong>Health {data.score}/100</strong>
          <small>
            {data.coverage}% coverage · {data.method ?? "No decision yet"}
          </small>
          <Link href={`/intelligence/health?run=${id}`}>
            Inspect evidence →
          </Link>
          {data.complete && (
            <a href={`/api/education/debrief/${id}`} download>
              Download debrief PDF
            </a>
          )}
        </>
      ) : (
        <p>
          {id
            ? "No verified data loaded."
            : "Concepts only. Select an exercise to see recorded balances."}
        </p>
      )}
    </aside>
  );
}
export function Mentor({ initial }: { initial: string }) {
  const [runs, setRuns] = useState<{ id: string; name: string }[]>([]);
  const [id, setId] = useState(initial);
  const [error, setError] = useState(false);
  useEffect(() => {
    read<{ id: string; name: string }[]>("life")
      .then(setRuns)
      .catch(() => setError(true));
  }, []);
  return (
    <div className="finance study">
      <header className="finance-header">
        <div>
          <small>
            Local retrieval · Educational only · No external sharing
          </small>
          <h1>AI Mentor</h1>
        </div>
        <label className="study-stack">
          Life exercise
          <select
            className="control"
            value={id}
            onChange={(e) => setId(e.target.value)}
          >
            <option value="">Concepts only</option>
            {id && !runs.some((r) => r.id === id) && (
              <option value={id}>Requested exercise</option>
            )}
            {runs.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
        </label>
      </header>
      {error && (
        <p role="alert">
          Run list unavailable. You can still ask about concepts.
        </p>
      )}
      <Conversation key={id} id={id} />
    </div>
  );
}
export function MentorDrawer({ id, pause }: { id: string; pause: () => void }) {
  return (
    <Dialog.Root
      onOpenChange={(open) => {
        if (open) pause();
      }}
    >
      <Dialog.Trigger className="action action-secondary">
        Ask mentor
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay study-overlay" />
        <Dialog.Content className="finance study study-drawer study-stack">
          <div className="panel-title">
            <Dialog.Title>AI Mentor</Dialog.Title>
            <Dialog.Close className="action action-secondary">
              Close
            </Dialog.Close>
          </div>
          <Dialog.Description>
            Local lessons and verified exercise evidence. Playback pauses while
            you review.
          </Dialog.Description>
          <Conversation id={id} compact />
          <Link href={`/intelligence/mentor?run=${id}`}>
            Open full mentor →
          </Link>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
