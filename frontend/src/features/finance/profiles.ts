import { initial, type Setup } from "../public/profiles";
import type { Plan } from "./plan";

export type Preferences = {
  essential: string;
  discretionary: string;
  duration_days: number;
  assistance: string;
};
export type Inputs = Omit<Setup, "age" | "dependents" | "mode" | "expenses"> &
  Preferences;
export type Snapshot = {
  version: number;
  setup: Inputs;
  plan: Plan | null;
  created_at: string;
};
export type Profile = Snapshot & {
  id: string;
  updated_at: string;
  active: boolean;
  used: boolean;
  state: "available" | "archived";
};
export type Directory = { profiles: Profile[]; session_id: string };
export function settings(data: Inputs): Setup {
  return { ...initial, ...data };
}

const base = "/api/account/profiles";
export async function directory(
  signal?: AbortSignal,
): Promise<Directory | null> {
  const res = await fetch(base, { cache: "no-store", signal });
  if (res.status === 401) return null;
  if (!res.ok)
    throw Error(
      "Unable to load account profiles. Check your connection and retry.",
    );
  return res.json();
}
export async function versions(id: string): Promise<Snapshot[]> {
  const res = await fetch(`${base}/${id}/versions`, { cache: "no-store" });
  if (!res.ok)
    throw Error("Version history unavailable. Refresh your profiles.");
  return res.json();
}

export type Command =
  | { action: "edit"; setup: Inputs }
  | { action: "plan"; plan: Plan }
  | { action: "archive" | "restore" | "select" | "delete" | "duplicate" };
export async function write(
  session: string,
  change: { profile: Profile; command: Command } | { setup: Inputs },
  key: string,
): Promise<{ id: string; version: number }> {
  const existing = "profile" in change;
  const res = await fetch(existing ? `${base}/${change.profile.id}` : base, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-FinLit-Session": session,
    },
    body: JSON.stringify(
      existing
        ? { key, version: change.profile.version, ...change.command }
        : { key, setup: change.setup },
    ),
  }).catch(() => {
    throw Error(
      "Save could not be confirmed. Retry the same action or reload to check.",
    );
  });
  if (res.status === 401) throw Error("Session expired. Sign in again.");
  if (res.status === 409)
    throw Error(
      "The profile or session changed. Reload before continuing. Archive profiles used by simulations.",
    );
  if (res.status === 404)
    throw Error("This profile is unavailable. Reload to check your account.");
  if (res.status === 422)
    throw Error("Check your profile fields, goals and amounts before saving.");
  if (!res.ok)
    throw Error("Save could not be confirmed. Retry or reload to check.");
  return res.json();
}

// Keep the key for retries after an uncertain network outcome, never across different inputs.
export function requestKey(
  ref: { current: { body: string; key: string } | null },
  value: unknown,
) {
  const body = JSON.stringify(value);
  if (ref.current?.body !== body)
    ref.current = { body, key: crypto.randomUUID() };
  return ref.current.key;
}
