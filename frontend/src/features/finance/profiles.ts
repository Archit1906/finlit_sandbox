import { get, post, identity } from "@/lib/api";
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

const base = "account/profiles";
export async function directory(
  signal?: AbortSignal,
): Promise<Directory | null> {
  const actor = await identity();
  if (!actor.session_id) return null;
  return get<Directory>(base, { signal, session: actor.session_id });
}
export async function versions(id: string): Promise<Snapshot[]> {
  return get<Snapshot[]>(`${base}/${id}/versions`);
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
  return post<{ id: string; version: number }>(
    existing ? `${base}/${change.profile.id}` : base,
    existing
      ? { key, version: change.profile.version, ...change.command }
      : { key, setup: change.setup },
    {
      session,
      validation: "Check your profile fields, goals and amounts before saving.",
    },
  );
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
