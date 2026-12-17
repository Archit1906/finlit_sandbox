"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useRef, useEffect, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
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
  const life = setup.mode === modes[0];
  useEffect(() => {
    if (register) return;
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
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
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
    }
    if (step === 4 && !setup.goals.length) {
      setError("Select at least one goal.");
      return;
    }
    if (step === 5) {
      try {
        setSavedId(saveProfile(setup));
      } catch {
        setError(
          "Could not save this profile. Check your entries and browser storage, then retry.",
        );
        return;
      }
    }
    move(step === 1 && !life ? 5 : step + 1);
  }
  return (
    <section className="public-wrap setup-flow">
      {step > 0 && step < 6 && (
        <p className="step-count">
          Step {life ? step : step === 1 ? 1 : 2} of {life ? 5 : 2} ·{" "}
          {setup.name}
        </p>
      )}
      <h1 tabIndex={-1} ref={heading}>
        {titles[step]}
      </h1>
      {step === 6 ? (
        <>
          <p>
            Your practice profile is saved in this browser. You can review it
            under Practice profiles.
          </p>
          <div className="actions">
            <Link href={destination(setup.mode, savedId)} className="action">
              {life ? "Open dashboard" : "Open workspace preview"}
            </Link>
            <Link href="/login">Practice profiles</Link>
          </div>
        </>
      ) : (
        <form onSubmit={submit} key={step}>
          {step === 0 && (
            <>
              <p>
                Use a fictional nickname. Your setup is saved in this browser
                and is visible to anyone who uses it. The planning API processes
                fictional figures when you open the dashboard. Email and Google
                accounts are coming later.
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
                {amountKeys.map((key) => (
                  <Field
                    key={key}
                    required
                    inputMode="decimal"
                    autoComplete="off"
                    pattern={moneyPattern}
                    title="Use 1 to 12 digits and up to two decimal places."
                    label={`${amounts[key]} (₹)`}
                    value={setup[key]}
                    onChange={(event) => update({ [key]: event.target.value })}
                  />
                ))}
                {setup.persona === "Custom profile" && (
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
                Check your choices before saving this setup in your browser.
              </p>
              <Review setup={setup} />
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
                onClick={() => move(step === 5 && !life ? 1 : step - 1)}
              >
                Back
              </Button>
            )}
            <Button type="submit">
              {step === 5
                ? "Save profile"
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
