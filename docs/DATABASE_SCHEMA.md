# PostgreSQL schema

## Phase 6 deployment

[Rehearsal and recovery evidence](PHASE_6_FINAL_AUDIT.md) covers a populated 0012_execution upgrade through 0013_automatic, transactional failure and separate restoration. The final audit adds no further schema changes.

## Phase 6.7 · 0013_automatic

Extend investment_rule_set to allow reference-v1 on life-session-v9 too. Retain immutable checkpoint JSON and existing journal ownership. No conversion. Restore a verified backup separately for recovery.

## Phase 6.5–6.6 persistence

No further migration after 0012_execution. Retain a verified backup before upgrading. The downgrade refuses to drop execution history. Recover into a separate database and verify journal, checkpoint and account evidence before switching. After v8 activity, use a compatible application build. The [combined audit](PHASE_6_6_IMPLEMENTATION_REPORT.md) records isolated upgrade and restore checks.

## Phase 6.4 · 0012_execution

Extends the account rules constraint for reference-v1 and registers two three-decimal EDU units. A trigger restricts EDU commodities to compatible life books. No existing postings or sessions rewritten.

## Phase 6.3 · 0011_investments

[Account and journal constraints](INVESTMENT_ACCOUNTING_SPECIFICATION.md) add investment_accounts, investment_entries, a session reference index and integrity triggers. No backfill, seed, balance columns or account creation. Apply with Alembic upgrade head after a backup. Roll back code while retaining additive tables. If recovery is needed, restore the verified backup into a separate database and compare ownership, journal and checkpoint evidence before switching. Never drop live history.

## Phase 6.1 catalogue persistence

No migration after 0010_simulations. The read-only repository in backend/app/repositories/catalogue.py validates the seeded revision tuple on import and stores current visibility separately as a frozen set of stable IDs. Hidden revisions remain addressable by exact public version and ID. Initial instruments have no effective-date restriction for educational browsing. A future release must keep previous resolutions and introduce a new version for changed terms. Catalogue startup never writes a database row.

## Phase 5.11 compatibility

No dashboard migration. The [disposable upgrade and restore rehearsal](PHASE_5_FINAL_AUDIT.md#historical-compatibility-and-recovery) compared PostgreSQL catalogs and guest rows through 0010_simulations. Current session compatibility is checked separately by replaying pinned histories.

## Phase 5.8–5.9 derived history

No DDL or backfill. Existing append-only simulation checkpoints, ledger commands and reconciled projections supply all evidence under schema 0010_simulations. Logical score identity is simulation UUID, closed period and scoring version. The verified closing revision, cursor and digest provide provenance. Pending advances have no closing result. Derived history is reproducible after restart and has no duplicate write path.

## Phase 5.7 persistence

No schema migration beyond 0010_simulations. Existing immutable command and checkpoint JSON stores the catalog and draw versions, raw word as a decimal string, resulting random state, pending receipt, prior settled total, options, decision history, next reduced period and recovery milestones. Each negative bill uses a stable session/period UUID. The essential queue carries that source and original due period across settlements. Ledger entries, payment references, debt contracts and source allocations reconcile within the same transaction. Journal history remains authoritative. No change to existing profile, guest, practice or archived data.

## Phase 5.4 and 5.5 timeline storage

Head 0010_simulations already provides immutable JSONB commands, versions, snapshots and unique user request keys. No new tables, migrations or backfills. The header query now also selects the frozen profile plan. Only v4 and v5 use that plan for budget seeding. Neither changes the hash input for older timelines.

Life-session-v4 uses budget-v1 and checkpoint-v4. Budget rows have stable identifiers and a mapping source. Statements store plan version, effective period, prorated amounts and ordered expense assignments. Life-session-v5 uses savings-v1 and checkpoint-v5. Each plan change is identified by the checkpoint revision. A goal ID comes from its first request UUID. Created revision, simulated creation date, deadline, priority and status travel with the goal. An immutable checkpoint contains reconciled earmarks, emergency settings, movement references and pending gross manual totals. Each ledger transfer references its own book and posting key. No separate mutable table holds spendable goal cash.

Preserve the full reader set when rolling back. Earlier binaries cannot open later formats. The original simulation book and snapshots stay unchanged when creating a new session.

## Phase 5.3 monthly checkpoints

Schema 0010_simulations remains current. The immutable versions JSONB pins life-session-v3, cash-basis-v1 and checkpoint-v3. Configuration events identify a schedule item by its first request UUID. Created and updated revisions reference the checkpoint recording times. Each close stores the latest statement, cumulative figures, remaining dues, frozen assumptions, schedule and ledger cursor. The immutable command row supplies the user, request ID and timestamp. A monthly posting UUID joins to ledger_receipts within the book. The checkpoint digest covers the command, previous digest, inputs, state and journal. Older rows and digests are unchanged.

No backfill or migration is required. Retain a v3-capable reader after any v3 creation. Older binaries cannot read new timelines.

## Phase 5.1 compatibility

Head remains 0010_simulations. Existing immutable versions and snapshot JSONB fields support both formats, with no DDL or backfill. The original life-session-v1 and checkpoint-v1 retain their exact event and digest shape, including historical internal completion. A new version set pins the calendar, inflation conversion and annual percentage string. Each checkpoint-v2 contains the clock, including the computed monthly factor, with its ledger evidence. Profile duration comes from the pinned version. The canonical digest covers those inputs, previous digest, command, snapshot and journal evidence. Recompute before returning detail, including historical reads. Reject unknown version sets and drift. Forks inherit the source versions. Neither list nor resume upgrades a historical record.

Rollback requires an application build supporting all persisted versions. A v1-only binary cannot open v2 records. Preserve the database and use a compatible build or a verified restore on a separate instance. Never delete a checkpoint to roll back code.

## Phase 4.8 compatibility

No change to 0010_simulations. Immutable setup JSON may include a historical difficulty. New records can omit it. Old market books, events, optional account slots and lesson attempts stay in place. The active stock catalog and learning views exclude retired products. See [scope mapping](PHASE_4_8_MANIFEST.md).

## Phase 4.7 migration and recovery

The implemented head is `0010_simulations`. Earlier proposals below are design history. The authoritative DDL lives in backend/migrations/versions. The [rehearsal](../scripts/audit_migrations.py) compares every row in all six guest tables across an intentional migration failure, retry, second upgrade and restore. It compares public constraint and index definitions against a fresh installation. PostgreSQL 17 produced 64 public indexes and 149 constraints in this run.

For a deployment, restrict writes and capture the current Alembic revision. Take an access-controlled custom-format pg_dump, preserve roles separately and verify a pg_restore into a new empty database before proceeding. Use --exit-on-error and --single-transaction for the restore. After upgrade, compare revision, constraints, row counts and reconciliations before resuming writes. Never put credentials in shell history.

On failure, keep writes stopped. Check the revision and existing objects after rollback. Inspect the cause on a clone and retry only after it is understood. The rehearsal used a deliberate table collision in a disposable database. Never remove an unknown object in a working database. If rollback cannot be verified, restore into another database, replay checks, reconcile any writes since backup and switch the application and identity connections together with operator approval. Preserve the failed database for investigation. Avoid blind stamping and destructive downgrades.

## Phase 4.5 account sessions

Migration `0010_simulations` adds two append-only tables. No legacy journal or existing balance is imported. Apply before starting the updated API. Preserve both tables on rollback.

- `simulation_sessions` holds the UUID, user, life context, unique financial book, frozen profile reference, type, start date, pinned version set, random seed and creation time. Duration comes from the immutable profile version. Old difficulty metadata remains readable. Owner-scoped foreign keys bind profile, book and optional parent. A fork references an existing parent checkpoint with a decision identifier and distinct original and alternative choices.
- `simulation_checkpoints` stores a command, derived snapshot, digest and recording timestamp per session revision, starting at zero. Unique user and request UUID pairs provide command receipts. The highest revision supplies the current state, date and modification time. The library uses descending creation time and UUID with an owner-scoped continuation cursor.

Updates and deletes are rejected by triggers. The service creates a session and its first checkpoint atomically. Profiles used by sessions can be archived and cannot be deleted. Session books are separate from wallet and independent practice accounts.

## Phase 4.4 wallet metadata

`0009_wallets` adds three tables and a nonnegative ledger balance constraint for emergency and investment cash. No existing book, profile, market or simulation data is copied. Apply before running the new API. Keep the tables during rollback.

- `wallets` pins a unique profile to its immutable version and life book. Composite foreign keys enforce profile ownership and version membership. The service also requires the selected life context. Linked profiles may be archived and retained.
- `wallet_accounts` gives each account a UUID and a unique type within its book. Core accounts cannot be archived. An archived account cannot be selected. A partial unique index allows at most one selection. The service selects the bank initially and when archiving the selected account. Account identity is immutable.
- `wallet_requests` stores the validated command, user, request UUID, book, wallet version, resulting journal revision and time. The append-only record uniquely identifies a command per user and a version per book. The wallet link and request history reject edits and deletes. Amounts are decimal strings in commands. Ledger postings and reconciled projections remain authoritative.

## Phase 4.3 deployed ledger schema

Migration `0008_ledger` is additive. Existing life and practice journals retain their own keys and rules.

| Table | Scope and invariant |
| --- | --- |
| ledger_books | UUID creation key, owner context digest, purpose, INR, ledger and quote versions, revision and creation time. A branch references its owner's parent and fork cursor. |
| ledger_accounts | Immutable book, account, commodity and scale. INR uses 2, archived crypto symbols ending in -INR use 8 and shares use 0. |
| ledger_transactions | Immutable book revision, command JSON, actor when signed in, simulated tick, recording time, optional fill price and unique earlier reversal target. |
| ledger_receipts | Unique request UUID per book and one fingerprint per revision. |
| ledger_postings | Same-book transaction and account references. Deferred triggers require the declared 2 or 4 nonzero lines, a receipt and a zero sum for each commodity at commit. |
| ledger_balances | Mutable account projection. Available, held and savings balances cannot be negative. Principal cannot be positive. |
| ledger_reservations | Remaining amount keyed by the originating receipt, including exhausted holds. |
| ledger_reconciliations | Immutable keyed result, checked revision, actor, timestamp and separate balance and hold comparisons. |

Unconstrained PostgreSQL numeric with explicit scale and magnitude checks rejects excess precision before any typmod rounding. Append-only row triggers protect history from updates and deletes. Restrict runtime privileges to the required operations and exclude DDL and TRUNCATE. Ownership, allowed templates and sequential revisions also require the service. Retain the tables during application rollback. Destructive downgrade is blocked.

## Phase 4.2 financial profiles

Migration `0007_profiles` is additive. It leaves all existing runs, identity rows and guest cookies untouched. Deploy the migration before the API. Keep the schema in place for rollback until provenance and retention have been reviewed.

| Table | Storage and constraints |
|---|---|
| financial_profiles | UUID, app_users owner, current version, creation and modification instants, state and selection. A partial unique index permits at most one active profile per user. Only available records can be active. |
| financial_profile_versions | Append-only JSONB snapshot keyed by profile and version. A deferred foreign key ensures the profile head always exists at commit. Each entry contains a validated fictional setup and optional planning override. |
| profile_requests | Immutable receipt keyed by user and command UUID. The fingerprint covers the target and typed command. Composite keys constrain ownership and version. |
| life_profile_inputs | One immutable association per account-based life run or branch, referencing the exact profile version. Legacy and example runs keep their journal openings. |

The setup stores non-negative virtual INR strings validated to twelve integer and two fractional digits, then normalized through Decimal to paise. Savings represent starting cash and debt represents opening liabilities. Income, essential and discretionary expenses are monthly. Persona, risk, goal choices, preferred days (1–36,500) and assistance accompany the amounts. The account form omits age, dependents and personal banking data. Custom budget allocations and target details use the existing planning contract. No medical exercise duration or cash-flow rule changes.

Deletion hides an unused profile and preserves its versions and receipts. Any simulation link blocks deletion. Archive and restore preserve access to version history. Updates and deletes on versions, receipts and run links are rejected by database triggers. No purge policy is implied.

## Phase 4.1 implemented schema

Revision `0005_identity` adds app_users, user_identities, app_sessions, account_contexts, session_contexts and auth_limits. A UUID user owns a unique provider and subject pair through each identity. Student is the database default. Status and role are constrained. Session credentials are stored as SHA-256 digests of opaque random tokens. A partial unique index limits personal contexts to one per user and domain. Unique domain and owner pairs and composite foreign keys bind each claim receipt and each selection to the right user and session. The claimed_from reference preserves audit evidence.

Revision `0006_passwordless` adds email_challenges and profile_drafts. Only successful consumption deletes a matching unexpired single-use challenge. Drafts are validated JSON copies with a per-user content fingerprint and source session. No existing financial, branch or learning records are rewritten. Neither migration supports automatic rollback. Removing claim links would reopen guest access. See [operations and retention](AUTHENTICATION_DECISION.md).

Migration `0004_learning` adds `learning_attempts`. The identity sequence orders first answers and retries within each owner digest and content version. Each immutable attempt stores a question code, choice index, server verdict and request UUID. Uniqueness on owner and request prevents double counting. The learning history index supports guest progress reads. This table contains no life IDs, conversation text, credentials or financial postings. Expiry of browser access does not delete stored attempts.

Phase 2 provides empty SQLAlchemy metadata and an Alembic environment. The following model guides future migrations. Use UUID primary keys, UTC timestamptz for instants and explicit simulation period/sequence for ordering.

| Owner | Entities and relationships | Constraints and indexes |
|---|---|---|
| Identity | User → profile, identity, enrollment and quiz attempt | Unique provider/subject. Index dependent rows by user. Separate role assignment from editable profile. |
| Simulation | User → run → branch → decision, event, snapshot. Branch references parent branch and fork sequence | Unique (branch, sequence). Composite parent keys enforce same run and owner. An original branch has no parent. Snapshot references a committed sequence and rule/dataset versions. |
| Accounting | Book belongs to user and optionally a run/branch. Book → account → posting. Journal transaction groups postings | Check independent books have null run and branch. Require both for integrated books. Composite FKs enforce same book for postings, accounts, orders and fills. Scope balance reads and reconciliation by book. |
| Commands | Book → command receipt → journal transaction(s) | Unique (book, idempotency key). Persist request digest, revision and result in the command transaction. Index postings by account and sequence. |
| Trading | Instrument → market observation. Account → order → reservation, fill. Positions project fills | Unique client command and fill identity. Positive quantities and prices. Lock affected balances and enforce sum of active holds within available resources. Index open orders by book/status and observations by dataset/instrument/as-of. |
| Life finance | Branch → budget, recurring instruction, goal, debt schedule, insurance policy and claim | Store effective intervals, term version and counterparty account. Index due items by branch, status and due time. Link settlement to journal entry. |
| Data and intelligence | Dataset version, assumption set, scenario version, metric observation and mentor evidence | Content hash immutable per version. Index observations by effective and available time. Analytics reference branch sequence and model version. |
| Learning | Course → lesson → assessment. User → attempt, mission progress, achievement | Unique awarded milestone per user and version. Scope teaching views to authorized cohorts. |

Each independent practice book has its own opening entry and clock. Reset by starting a new practice book. The integrated book uses life funds and clock. Transfers into an integrated trading subaccount debit and credit accounts within that book. Life net worth aggregates integrated assets and liabilities exactly once. Disallow cross-book postings and reservations.

Represent cash, prices, fees and quantities as NUMERIC with explicit scale. Candidate storage envelope NUMERIC(38,18) requires range review for each supported asset. Validate currency minor units, instrument tick and lot increments at entry and at settlement. Use Decimal with sufficient intermediate precision. Rounding mode, timing, residual account and overflow limits require an approved instrument policy. Serialize decimals as strings. Never derive ledger amounts from browser floats.

Require balanced postings per journal and commodity at commit, with explicit counterparties for exchanges, fees and opening balances. Enforce multi-row invariants using a transaction service plus database-level deferred checks. Financial corrections append reversing entries. Lock resources in stable order, use a revision guard for run advancement, and atomically persist journal, reservations, projections and receipt. Test concurrent retries against a real PostgreSQL instance.
