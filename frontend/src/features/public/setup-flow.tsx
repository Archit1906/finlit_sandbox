"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useRef, useEffect, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import {
  directory,
  settings,
  write,
  requestKey,
  type Profile,
  type Preferences,
} from "../finance/profiles";
import { Review } from "./review";
import {
  initial,
  amountKeys,
  amounts,
  moneyPattern,
  modes,
  difficulties,
  goals,
  personas,
  riskLevels,
  saveProfile,
  destination,
  type Setup,
} from "./profiles";

const draftKey = "finlit.practice.nickname";
const titles = [
  "Create a practice profile",
  "Choose your practice",
  "Choose a persona",
  "Set your finances",
  "Preferences and goals",
  "Review your setup",
  "Profile saved",
];
export function SetupFlow({ register = false }: { register?: boolean }) {
  const [savedId, setSavedId] = useState<string>();
  const [step, setStep] = useState(0);
  const [setup, setSetup] = useState(initial);
  const [error, setError] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const router = useRouter();
  const [session, setSession] = useState<string | null>();
  const [editing, setEditing] = useState<Profile>();
  const [local, setLocal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [preferences, setPreferences] = useState<Preferences>({
    essential: "",
    discretionary: "",
    duration_days: 7,
    assistance: "On demand",
  });
  const receipt = useRef<{ body: string; key: string } | null>(null);
  const [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    const abort = new AbortController();
    const edit = register
      ? null
      : new URLSearchParams(location.search).get("edit");
    directory(abort.signal)
      .then((data) => {
        if (abort.signal.aborted) return;
        if (edit) {
          const item = data?.profiles.find(
            (p) => p.id === edit && p.state === "available",
          );
          if (!item) throw Error();
          setEditing(item);
          setSetup(settings(item.setup));
          const { essential, discretionary, duration_days, assistance } =
            item.setup;
          setPreferences({
            essential,
            discretionary,
            duration_days,
            assistance,
          });
        }
        setSession(data?.session_id ?? null);
      })
      .catch(() => {
        if (!abort.signal.aborted) setUnavailable(true);
      });
    return () => abort.abort();
  }, [register]);
  const life = setup.mode === modes[0];
  const account = !!session && life && !local;
  useEffect(() => {
    if (register || new URLSearchParams(location.search).has("edit")) return;
    try {
      const name = sessionStorage.getItem(draftKey);
      if (name?.trim() && name.length <= 40) {
        setSetup((value) => ({ ...value, name }));
        setStep(1);
        sessionStorage.removeItem(draftKey);
      }
    } catch {
      setError("Allow browser storage to save a practice profile.");
    }
  }, [register]);
  function move(next: number) {
    setStep(next);
    setError("");
    requestAnimationFrame(() => heading.current?.focus());
  }
  function update(values: Partial<Setup>) {
    setSetup({ ...setup, ...values });
    setError("");
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving) return;
    if (step === 0) {
      const name = setup.name.trim();
      if (!name) {
        setError("Enter a nickname.");
        return;
      }
      if (register) {
        try {
          sessionStorage.setItem(draftKey, name);
          router.push("/onboarding");
        } catch {
          setError("Allow site storage to continue with a local profile.");
        }
        return;
      }
      update({ name });
      if (editing) {
        move(2);
        return;
      }
    }
    if (step === 4 && !setup.goals.length) {
      setError("Select at least one goal.");
      return;
    }
    if (step === 5) {
      try {
        if (account && session) {
          setSaving(true);
          const {
            name,
            persona,
            income,
            savings,
            debt,
            goals,
            risk,
            difficulty,
          } = setup;
          const values = {
            name,
            persona,
            income,
            savings,
            debt,
            goals,
            risk,
            difficulty,
            ...preferences,
          };
          const result = await write(
            session,
            editing
              ? { profile: editing, command: { action: "edit", setup: values } }
              : { setup: values },
            requestKey(receipt, values),
          );
          setSavedId(result.id);
        } else setSavedId(saveProfile(setup));
      } catch (reason) {
        setSaving(false);
        if (account && reason instanceof Error) {
          setError(reason.message);
          return;
        }
        setError(
          "Could not save this profile. Check your entries and browser storage, then retry.",
        );
        return;
      }
    }
    move(step === 1 && !life ? 5 : step + 1);
  }
  if (unavailable)
    return (
      <section className="public-wrap setup-flow">
        <h1>Profile unavailable</h1>
        <p role="alert">Check your session or open a different profile.</p>
        <Button onClick={() => location.reload()}>Retry</Button>{" "}
        <Button
          variant="secondary"
          onClick={() => {
            setUnavailable(false);
            setSession(null);
            setLocal(true);
          }}
        >
          Continue as guest
        </Button>{" "}
        <Link href="/profile">Profiles</Link>
      </section>
    );
  if (session === undefined)
    return (
      <section className="public-wrap setup-flow">
        <h1>{titles[0]}</h1>
        <p role="status">Checking profile access…</p>
      </section>
    );
  return (
    <section className="public-wrap setup-flow">
      {step > 0 && step < 6 && (
        <p className="step-count">
          Step {life ? step : step === 1 ? 1 : 2} of {life ? 5 : 2} ·{" "}
          {setup.name}
        </p>
      )}
      <h1 tabIndex={-1} ref={heading}>
        {editing && step === 0 ? "Edit account profile" : titles[step]}
      </h1>
      {step === 6 ? (
        <>
          <p>
            {account
              ? "Saved to your account. Existing simulations keep their original versions."
              : "Your practice profile is saved in this browser. You can review it under Practice profiles."}
          </p>
          <div className="actions">
            <Link
              href={account ? "/profile" : destination(setup.mode, savedId)}
              className="action"
            >
              {account
                ? "Manage account profiles"
                : life
                  ? "Open dashboard"
                  : "Open practice market"}
            </Link>
            <Link href="/login">Practice profiles</Link>
          </div>
        </>
      ) : (
        <form onSubmit={submit} key={step}>
          {step === 0 && (
            <>
              <p>
                {session
                  ? "Use fictional details only. Financial life profiles can be saved to your account."
                  : "Use a fictional nickname. Guest profiles are visible to anyone using this browser."}
              </p>
              <Field
                label="Nickname"
                autoComplete="off"
                required
                maxLength={40}
                value={setup.name}
                onChange={(event) => update({ name: event.target.value })}
                error={error || undefined}
              />
            </>
          )}
          {step === 1 && (
            <>
              <p>
                Independent market practice skips the life profile and keeps
                virtual funds separate.
              </p>
              <fieldset className="choices">
                <legend>Practice type</legend>
                {modes.map((mode) => (
                  <label key={mode}>
                    <input
                      type="radio"
                      name="mode"
                      checked={setup.mode === mode}
                      onChange={() =>
                        update({ ...initial, name: setup.name, mode })
                      }
                    />
                    {mode}
                  </label>
                ))}
              </fieldset>
              {session && life && (
                <label className="choices">
                  <input
                    type="checkbox"
                    checked={local}
                    onChange={(e) => setLocal(e.target.checked)}
                  />{" "}
                  Save only in this browser as a guest profile
                </label>
              )}
            </>
          )}
          {step === 2 && (
            <>
              <p>
                Pick an illustrative starting point. You can edit the amounts
                next.
              </p>
              <fieldset className="choices">
                <legend>Persona</legend>
                {personas.map((person) => (
                  <label key={person.name}>
                    <input
                      required
                      type="radio"
                      name="persona"
                      checked={setup.persona === person.name}
                      onChange={() =>
                        update({
                          persona: person.name,
                          income: person.income,
                          savings: person.savings,
                          difficulty: person.difficulty,
                        })
                      }
                    />
                    {person.name}
                  </label>
                ))}
              </fieldset>
            </>
          )}
          {step === 3 && (
            <>
              <p>
                Use fictional amounts in rupees, with up to two decimal places.
                Enter zero where appropriate.
              </p>
              <div className="setup-fields">
                {amountKeys
                  .filter((key) => !account || key !== "expenses")
                  .map((key) => (
                    <Field
                      key={key}
                      required
                      inputMode="decimal"
                      autoComplete="off"
                      pattern={moneyPattern}
                      title="Use 1 to 12 digits and up to two decimal places."
                      label={`${account && key === "savings" ? "Starting capital" : account && key === "debt" ? "Opening liabilities" : amounts[key]} (₹)`}
                      value={setup[key]}
                      onChange={(event) =>
                        update({ [key]: event.target.value })
                      }
                    />
                  ))}
                {account &&
                  (["essential", "discretionary"] as const).map((key) => (
                    <Field
                      key={key}
                      required
                      pattern={moneyPattern}
                      inputMode="decimal"
                      label={
                        key === "essential"
                          ? "Essential monthly expenses (₹)"
                          : "Discretionary monthly expenses (₹)"
                      }
                      value={preferences[key]}
                      onChange={(e) =>
                        setPreferences({
                          ...preferences,
                          [key]: e.target.value,
                        })
                      }
                    />
                  ))}
                {!account && setup.persona === "Custom profile" && (
                  <>
                    <Field
                      required
                      label="Age"
                      inputMode="numeric"
                      pattern="[1-9][0-9]{0,2}"
                      value={setup.age}
                      onChange={(event) => update({ age: event.target.value })}
                    />
                    <Field
                      required
                      label="Dependents"
                      inputMode="numeric"
                      pattern="[0-9]{1,2}"
                      value={setup.dependents}
                      onChange={(event) =>
                        update({ dependents: event.target.value })
                      }
                    />
                  </>
                )}
              </div>
            </>
          )}
          {step === 4 && (
            <>
              <div className="setup-fields">
                <label className="field">
                  Difficulty
                  <select
                    className="control"
                    value={setup.difficulty}
                    onChange={(event) =>
                      update({ difficulty: event.target.value })
                    }
                  >
                    {difficulties.map((level) => (
                      <option key={level}>{level}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Risk tolerance
                  <select
                    className="control"
                    value={setup.risk}
                    onChange={(event) => update({ risk: event.target.value })}
                  >
                    {riskLevels.map((level) => (
                      <option key={level}>{level}</option>
                    ))}
                  </select>
                </label>
              </div>
              {account && (
                <>
                  <div className="setup-fields">
                    <Field
                      type="number"
                      label="Preferred simulation duration (days)"
                      min={1}
                      max={36500}
                      required
                      value={preferences.duration_days || ""}
                      onChange={(e) =>
                        setPreferences({
                          ...preferences,
                          duration_days: Number(e.target.value),
                        })
                      }
                    />
                    <label className="field">
                      Assistance
                      <select
                        className="control"
                        value={preferences.assistance}
                        onChange={(e) =>
                          setPreferences({
                            ...preferences,
                            assistance: e.target.value,
                          })
                        }
                      >
                        {["Guided", "On demand", "Minimal"].map((item) => (
                          <option key={item}>{item}</option>
                        ))}
                      </select>
                    </label>
                  </div>
                  <p>
                    These preferences are saved for future simulations. The
                    medical exercise lasts seven days.
                  </p>
                </>
              )}
              <fieldset className="choices">
                <legend>Choose one or more goals</legend>
                {goals.map((goal) => (
                  <label key={goal}>
                    <input
                      type="checkbox"
                      checked={setup.goals.includes(goal)}
                      onChange={(event) =>
                        update({
                          goals: event.target.checked
                            ? [...setup.goals, goal]
                            : setup.goals.filter((value) => value !== goal),
                        })
                      }
                    />
                    {goal}
                  </label>
                ))}
              </fieldset>
            </>
          )}
          {step === 5 && (
            <>
              <p>
                {account
                  ? editing
                    ? "Save a new version. Existing runs and separately saved plans stay unchanged."
                    : "Save this setup to your account and make it active."
                  : "Check your choices before saving this setup in your browser."}
              </p>
              <Review
                setup={setup}
                preferences={account ? preferences : undefined}
              />
            </>
          )}
          {error && step !== 0 && (
            <p role="alert" className="tone-negative">
              {error}
            </p>
          )}
          <div className="actions">
            {step > 0 && (
              <Button
                variant="secondary"
                disabled={saving}
                onClick={() =>
                  move(
                    editing && step === 2
                      ? 0
                      : step === 5 && !life
                        ? 1
                        : step - 1,
                  )
                }
              >
                Back
              </Button>
            )}
            <Button type="submit" disabled={saving}>
              {saving
                ? "Saving…"
                : step === 5
                  ? editing
                    ? "Save new version"
                    : "Save profile"
                  : step === 4 || (step === 1 && !life)
                    ? "Review setup"
                    : "Continue"}
            </Button>
            {step === 0 && <Link href="/login">Open a saved profile</Link>}
          </div>
        </form>
      )}
    </section>
  );
}
