# Proposed PostgreSQL schema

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
