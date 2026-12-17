"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import {
  deleteProfile,
  loadProfiles,
  destination,
  type SavedProfile,
} from "./profiles";
import { Review } from "./review";

export function ProfileList() {
  const [profiles, setProfiles] = useState<SavedProfile[]>();
  const [error, setError] = useState(false);
  useEffect(() => {
    function sync() {
      try {
        setProfiles(loadProfiles());
        setError(false);
      } catch {
        setError(true);
      }
    }
    sync();
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  return (
    <section className="public-wrap reading">
      <h1>Practice profiles</h1>
      <p>
        Open a profile saved in this browser. Anyone on this device with access
        to this browser can use it. Email and Google sign-in are still in
        development.
      </p>
      {error ? (
        <p role="alert">
          Browser storage is unavailable. Allow site storage and reload to use
          saved profiles.
        </p>
      ) : null}
      {!profiles && !error && <p role="status">Looking for saved profiles…</p>}
      {profiles?.length === 0 && <p>No profiles saved here yet.</p>}
      {profiles?.map(({ id, setup }) => (
        <details className="saved-profile" key={id}>
          <summary>
            {setup.name} · {setup.mode}
          </summary>
          <Review setup={setup} />
          <div className="actions">
            <Link className="action" href={destination(setup.mode, id)}>
              {setup.mode === "Financial life"
                ? "Open dashboard"
                : "Open workspace preview"}
            </Link>
            <ConfirmDialog
              trigger="Delete profile"
              title={`Delete ${setup.name}?`}
              description="This removes the saved setup and any budget and goals from this browser."
              confirmLabel="Delete"
              onConfirm={() => {
                try {
                  deleteProfile(id);
                  setProfiles(loadProfiles());
                } catch {
                  setError(true);
                }
              }}
            />
          </div>
        </details>
      ))}
      <Link href="/register" className="action">
        Create a practice profile
      </Link>
    </section>
  );
}
