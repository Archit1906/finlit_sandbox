# Phase 5.0 baseline audit

Baseline a8f570e on main, clean before work. The 254 tracked paths include a single FastAPI backend, Next.js frontend, synthetic data directories, launcher, migration tools, tests and design records. The Phase 4.8 manifest governs exclusions. No removed feature returns. The approved revised priorities replace the active 33/43/14 split with 46/30/14. The checker compares the exact ID sets and counts, independent of progress. All 24 archived rows retain their original labels and priorities.

## What exists and what to reuse

| Boundary | Evidence and risk |
| --- | --- |
| Identity and profiles | FastAPI services/access.py verifies a database session and selected workspace. services/profiles.py serializes user commands. Immutable financial_profile_versions are referenced by ID and version. Read historical JSON as stored, including records with and without old metadata. |
| Profile wallet | services/wallets.py maintains an independent book, holds, history and verified balances. It is never a source of simulation transfers. |
| Account timeline | api/simulations.py accepts create and lifecycle commands. schemas/simulations.py separates internal require and complete from public actions. services/simulations.py locks the header and book, validates receipts, checks optimistic revision and appends snapshots in one transaction. |
| Journal | Ledger.open_profile posts the frozen savings and debt to each new scenario book. These are hypothetical opening assumptions, never copies of current wallet postings. Ledger replay verifies commodity postings, balances and reservations. A branch uses its own book and inherits the checkpoint, seed and input versions. Never sum these contexts. |
| Clock and replay | engines/simulations.py pins life-session-v1, lifecycle-v1 and checkpoint-v1. PCG64 has no draws. Date remains the start and period remains zero through lifecycle changes. Complete is an internal lifecycle event with no duration guard. A single accepted versions dictionary prevents concurrent version support. Adding defaults to serialized v1 would invalidate its digest. |
| Storage | repositories/simulations.py joins frozen inputs and uses indexed, paginated summaries. The detail path reconstructs the verified chain through a requested revision. 0010_simulations stores immutable JSONB versions and snapshots. Extend these without rewriting rows. Library summaries alone cannot prove replay. |
| Guest and markets | The medical-v1 seven-day workflow uses life_runs and life_entries with its own decision gate and branches. Stock practice uses practice_books and practice_events. Neither can feed integrated net worth or the account clock. |
| Frontend | Library mounts Timelines in Saved Simulations. It already supports session creation, pause, resume, stale reload, pending decisions and journal review. Extend verified detail here. Keep the medical workspace separate. The shared API client cancels stale requests and never automatically retries commands. |

## Baseline verification before implementation

Disposable PostgreSQL 17 on loopback. Backend pytest 75 passed with one existing Starlette TestClient warning. Dependency check and three launcher tests passed. Alembic offline SQL, fresh head 0010_simulations and scripts/audit_migrations.py passed including failed upgrade rollback, repeat upgrade and restore of 16 guest rows. Fresh and restored schema matched 64 indexes and 149 constraints. Saved a synthetic paused revision 3 and independent wallet for a cross-version comparison.

Frontend typecheck, lint, format:check, ten Vitest tests and isolated production build passed. Edge ran profiles.spec.ts and life.spec.ts with five passes, using seeded identity fixtures. The final integration gate covers the full browser suites. Live external sign-in and production load were outside this baseline.

## Implementation constraints

Retain original lifecycle replay, isolate calendar calculations from wall time and assign a distinct version to new snapshots. Clamp monthly anniversaries from the original day and clip the last interval to the exclusive end. Pin the approved educational inflation input. No monthly write endpoint, monetary processing or reassignment of historical sessions. Verify rollback, stale requests, concurrency, fork isolation and end boundaries before enabling later processing.
