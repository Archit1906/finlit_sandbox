import Link from "next/link";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Review } from "../public/review";
import { WalletPanel } from "./wallet";
import {
  requestKey,
  settings,
  versions,
  write,
  type Profile,
  type Directory,
  type Snapshot,
} from "./profiles";

function VersionList({ profile }: { profile: Profile }) {
  const [rows, setRows] = useState<Snapshot[]>();
  const [error, setError] = useState(false);
  return (
    <details
      onToggle={(e) => {
        if (!e.currentTarget.open || rows) return;
        setError(false);
        versions(profile.id)
          .then(setRows)
          .catch(() => setError(true));
      }}
    >
      <summary>Version history</summary>
      {error ? (
        <p role="alert">History unavailable. Close and reopen to retry.</p>
      ) : !rows ? (
        <p role="status">Loading versions…</p>
      ) : (
        rows.map((row) => (
          <details key={row.version}>
            <summary>
              Version {row.version} ·{" "}
              {new Date(row.created_at).toLocaleString()}
            </summary>
            <Review setup={settings(row.setup)} preferences={row.setup} />
            {row.plan && (
              <>
                <h4>Saved plan · INR</h4>
                <ul>
                  {row.plan.allocations.map((a) => (
                    <li key={a.category}>
                      {a.category} · {a.kind} · ₹{a.amount}
                    </li>
                  ))}
                  {row.plan.goals.map((g) => (
                    <li key={g.name}>
                      {g.name} · ₹{g.saved} of ₹{g.target} {g.deadline}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </details>
        ))
      )}
    </details>
  );
}

export function ProfileManager({
  directory,
  reload,
}: {
  directory: Directory;
  reload: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [linked, setLinked] = useState<string[]>([]);
  const [error, setError] = useState("");
  const key = useRef<{ body: string; key: string } | null>(null);
  async function change(
    profile: Profile,
    action: "select" | "archive" | "duplicate" | "restore" | "delete",
  ) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await write(
        directory.session_id,
        { profile, command: { action } },
        requestKey(key, {
          profile: profile.id,
          version: profile.version,
          action,
        }),
      );
      if (action === "select")
        sessionStorage.removeItem(
          `finlit.view.${directory.session_id}.${profile.id}`,
        );
      reload();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Profile update failed.");
      setBusy(false);
    }
  }
  return (
    <section className="panel profile-manager" aria-label="Account profiles">
      <div className="finance-header">
        <h2>Account profiles</h2>
        <Link className="action" href="/onboarding">
          New profile
        </Link>
      </div>
      <p>
        Active profiles follow your account across devices. Guest setups stay in
        this browser. Each simulation keeps its opening version.
      </p>
      {error && (
        <p role="alert">
          {error} <Button onClick={reload}>Reload profiles</Button>
        </p>
      )}
      {busy && <p role="status">Updating profiles…</p>}
      {!directory.profiles.length && <p>No account profiles yet.</p>}
      {directory.profiles.map((profile) => (
        <article key={profile.id}>
          <h3>
            {profile.setup.name} · v{profile.version}
          </h3>
          <p>
            {profile.active
              ? "Active"
              : profile.state === "archived"
                ? "Archived"
                : "Saved"}{" "}
            · {profile.setup.persona} · Updated{" "}
            {new Date(profile.updated_at).toLocaleDateString()}
          </p>
          <div className="actions">
            {profile.state === "available" ? (
              <>
                {!profile.active && (
                  <Button
                    disabled={busy}
                    onClick={() => change(profile, "select")}
                  >
                    Make active
                  </Button>
                )}
                <Link href={`/onboarding?edit=${profile.id}`}>
                  Edit profile
                </Link>
                <Button
                  disabled={busy}
                  variant="secondary"
                  onClick={() => change(profile, "duplicate")}
                >
                  Duplicate
                </Button>
                <Button
                  disabled={busy}
                  variant="secondary"
                  onClick={() => change(profile, "archive")}
                >
                  Archive
                </Button>
              </>
            ) : (
              <Button
                disabled={busy}
                onClick={() => change(profile, "restore")}
              >
                Restore
              </Button>
            )}
            {!profile.used && !linked.includes(profile.id) && (
              <ConfirmDialog
                trigger="Delete profile"
                title={`Delete ${profile.setup.name}?`}
                description="This removes the profile from your account view. Versions remain in storage. This action cannot be undone here."
                confirmLabel="Delete"
                onConfirm={() => change(profile, "delete")}
              />
            )}
          </div>
          {(profile.used || linked.includes(profile.id)) && (
            <p>
              Linked to a simulation or wallet. Archive to hide from new runs.
            </p>
          )}
          <VersionList profile={profile} />
          <WalletPanel
            profile={profile}
            session={directory.session_id}
            linked={() =>
              setLinked((ids) =>
                ids.includes(profile.id) ? ids : [...ids, profile.id],
              )
            }
          />
        </article>
      ))}
    </section>
  );
}
