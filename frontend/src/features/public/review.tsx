import { amounts, amountKeys, modes, type Setup } from "./profiles";
import { CurrencyValue } from "@/components/financial/values";
import type { Preferences } from "../finance/profiles";
export function Review({
  setup,
  preferences,
}: {
  setup: Setup;
  preferences?: Preferences;
}) {
  return (
    <dl className="setup-review">
      <div>
        <dt>Nickname</dt>
        <dd>{setup.name}</dd>
      </div>
      <div>
        <dt>Practice type</dt>
        <dd>{setup.mode}</dd>
      </div>
      {setup.mode === modes[0] ? (
        <>
          <div>
            <dt>Persona</dt>
            <dd>{setup.persona}</dd>
          </div>
          {amountKeys
            .filter((key) => !preferences || key !== "expenses")
            .map((key) => (
              <div key={key}>
                <dt>{amounts[key]}</dt>
                <dd>
                  <CurrencyValue amount={setup[key]} />
                </dd>
              </div>
            ))}
          {preferences && (
            <>
              <div>
                <dt>Essential expenses</dt>
                <dd>
                  <CurrencyValue amount={preferences.essential} />
                </dd>
              </div>
              <div>
                <dt>Discretionary expenses</dt>
                <dd>
                  <CurrencyValue amount={preferences.discretionary} />
                </dd>
              </div>
              <div>
                <dt>Duration preference</dt>
                <dd>{preferences.duration_days} days</dd>
              </div>
              <div>
                <dt>Assistance</dt>
                <dd>{preferences.assistance}</dd>
              </div>
            </>
          )}
          {!preferences && setup.persona === "Custom profile" && (
            <>
              <div>
                <dt>Age</dt>
                <dd>{setup.age}</dd>
              </div>
              <div>
                <dt>Dependents</dt>
                <dd>{setup.dependents}</dd>
              </div>
            </>
          )}
          <div>
            <dt>Difficulty</dt>
            <dd>{setup.difficulty}</dd>
          </div>
          <div>
            <dt>Risk tolerance</dt>
            <dd>{setup.risk}</dd>
          </div>
          <div>
            <dt>Goals</dt>
            <dd>{setup.goals.join(", ")}</dd>
          </div>
        </>
      ) : (
        <div>
          <dt>Account type</dt>
          <dd>Independent practice</dd>
        </div>
      )}
    </dl>
  );
}
