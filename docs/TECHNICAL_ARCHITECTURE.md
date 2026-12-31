# Technical architecture

## Phase 6.9 verification

[Performance and controls](PHASE_6_FINAL_AUDIT.md) cover the v9 automatic stage. Full verification still precedes mutation under the existing locks. Verify the new investment suffix after appending instead of fetching the verified prefix twice. No background workers, mutable schedules or cross-request private caches.

## Phase 6.8

[Investment dashboard and portfolio response](INVESTMENT_DASHBOARD_SPECIFICATION.md) use server-side read projections with local interaction state.

## Phase 6.7

[Monthly child operations and API](MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md) share the existing transaction, lock and replay path.

## Phase 6.6 valuation reads

[Performance API contract](PORTFOLIO_VALUATION_SPECIFICATION.md) uses a replay callback under authorized timeline verification. The current portfolio includes FIFO detail. Historical pages materialize marks while the corresponding ledger state is in scope. Overview uses the same publication checks. No materialized valuation table or additional migration.

## Phase 6.5 SIP commands

[Mandate API](SIP_ENGINE_SPECIFICATION.md) replays schedule changes and installment receipts in the original session transaction and checkpoint chain.

## Phase 6.4 compatible books

[Execution API](INVESTMENT_EXECUTION_SPECIFICATION.md) uses existing owner locking, ledger replay and checkpoint chains with isolated ledger-life-v2 books.

## Phase 6.3 private portfolio API

GET /api/v1/account/simulations/{id}/portfolio?revision={revision} returns a single verified account status, book, engine, cursor, positions and newest transactions. For older history pass an exclusive before cursor and limit 1–60 (default 20). All six positions fit in the response. Unknown ownership returns 404, stale revision or inconsistent evidence returns 409. No POST handler. Current engines return unsupported, execution false, empty arrays and null financial metrics. Only the explicit test environment can resolve fixture rows. [Storage and future posting contract](INVESTMENT_ACCOUNTING_SPECIFICATION.md).

## Phase 6.2 data API

GET /api/v1/catalogue/data returns mode and coverage metadata. GET /api/v1/catalogue/data/{instrument}?cutoff={aware timestamp}&days=30 returns synthetic observations and the latest eligible reference. GET /api/v1/account/simulations/{id}/observations/{instrument}?revision={revision}&days=30 verifies ownership, history and revision before deriving the cutoff. Each request covers 1–90 days. See [resolution policy](MARKET_DATA_ENGINE_SPECIFICATION.md).

## Phase 6.1 public instrument reads

GET /api/v1/catalogue accepts category, q (up to 80 characters), offset (0–100000) and limit (1–50, default 20). Case-insensitive literal name or symbol search precedes pagination in release order. Results carry full typed terms for inline detail and comparison. GET /api/v1/catalogue/capabilities returns classes, version, mode and disabled execution and data flags. GET /api/v1/catalogue/{version}/{instrument_id} resolves an exact public revision or 404.

Next forwards /api/catalogue through the existing API base. The selected session mounts a keyed disclosure. Opening loads public metadata with the shared cancellable query client. A list response supplies all comparison fields, avoiding per-row requests. Session switches discard selection. No user ID, book, amounts, checkpoint or context token is needed for catalogue queries. Private simulation loading still requires authenticated ownership. No financial command is exposed.

## Phase 6.0 investment boundary

[Investment architecture](INVESTMENT_ARCHITECTURE.md) defines ownership, version bundles and ledger reconciliation. [Proposed source evaluation](MARKET_DATA_SOURCE_EVALUATION.md) lists historical coverage and licensing gates. No external feed or execution.

## Phase 5.11 verification boundary

The overview includes four recent score results for initial rendering. Further journal and analytics pages verify the selected history on demand. Response pagination does not bound the cost of replay. [Measurements and limitations](PHASE_5_FINAL_AUDIT.md#performance) include both the projection and full response.

## Phase 5.10 consolidated session reads

GET /account/simulations/{id}/overview within the versioned API verifies identity, workspace and ownership then locks and replays the book and checkpoint chain once. Return the unchanged latest checkpoint and digest with frozen persona, capabilities, balances, activity since close, final summary when complete and four recent integrated-health-v1 results. Derive totals by journal kind. GET /transactions returns descending signed entries by exclusive cursor and /statements annotates older statements with event expenses within essentials. Both require the active revision. Savings history and EMI accept an expected revision for older client compatibility. The workspace supplies that guard for dependent reads. Mutation uncertainty triggers a fresh read or blocks the workspace until reload. A new selection remounts private panels. No market or profile wallet projections participate.

## Phase 5.9 integrated health and evaluation

GET /api/v1/account/simulations/{simulation}/health uses the timeline verification transaction. Optional revision guards the loaded workspace. The response contains latest plus a page of completed periods descending, with exclusive before and limit 1–60. Each carries cursor, digest, revision, simulated closing boundary, version, classification, assessed weight, missing components, component inputs and explanations. Full validation runs before pagination. Derived views never post or mutate. Opening or partial-period processing without close cannot append a score.

The integrated-health-v1 mapping covers original monthly engines v3–v7. Keep this evaluator available when adding future engine versions. Earlier engines and inherited branch histories return an explicit reason for unavailable scoring. V3–4 have no savings evidence. V5 adds savings, v6 adds servicing and v7 adds recovery. The older medical health-v1 API retains its own scoring basis.

A future verified evidence provider must supply the same component contract (bounded Decimal fraction or None, structured inputs and basis) bound to owner, session, book, closing cursor and evidence version. Until a new approved model admits that source the investment and fraud slots always return missing. The decision evaluator separates observed deltas, interest postings and recovery at close from educational text. It makes no counterfactual claims.

The client loads panels on demand and discards local results when the session or revision changes. Score evidence opens the same period in Decision Timeline. Historical options remain frozen. The latest closed recovery label is a separate current annotation.

## Phase 5.8 verified timeline

The authenticated session GET /timeline accepts revision, period, category, entry UUID, offset and limit (1–60). Read under the existing workspace, owner and book locks. Verify the entire journal, projections and every checkpoint digest before deriving entries. Revision mismatch returns 409. Filter before paging. Entry identity is UUIDv5 in the session namespace over timeline-v1, checkpoint revision and stable emission sequence. A branch starts at its fork checkpoint. Simulated monthly dates use exclusive closing boundaries. Manual decisions use the current date.

Crisis comparisons start at the pending checkpoint. Undo the verified automatic deposit suffix on a copy of closing allocations, reconcile settled assets and exclude those instructions from immediate effects. Current recovery is labeled separately from historic options. No writes or new database tables.

## Phase 5.7 interrupted periods

POST to the existing account simulations collection with action `create_events` for life-session-v7. Ordinary `create` retains life-session-v6. Both use debt-v1. The monthly GET preview simulates the next ledger entries and PCG64 state without persisting either. The workspace renders verified options and sends only the choice plus concurrency and confirmation fields.

An advance returns a closed statement or a pending receipt. The latter commits income through discretionary spending, freezes the event_decision stage and updates the journal cursor without closing the clock. A pending timeline rejects unrelated commands. POST `resolve_event` with the decision UUID, option key, confirmation, revision, ledger cursor and unique command key. Verified replay reconstructs the saved stage and option set. The continuation posts only the selected effects and remaining transfers. It rechecks cash, allocations and liabilities, then appends the decision and one closed statement atomically. Old receipts remain replayable by command key. The months endpoint excludes unfinished statements. Event resolutions do not use the legacy choose/fork path.

## Phase 5.6 debt commands

V6 pins servicing-v1, debt-v1, liabilities-v1 and checkpoint-v6. Existing account simulation POST supports loan, card, purchase, repay and close_card. Each requires confirmation, revision, key and ledger cursor. GET /emi under the owned simulation returns a hypothetical schedule. Current debt and open-period activity are in detail. Closed activity remains in /months. The ordered expense settlement calls debt service before the discretionary class. Replay compares each generated command with exactly its journal slice and reconciles aggregate principal and interest payable. Old engine shapes and the existing interest expense posting remain unchanged.

## Phase 5.5 integrated savings

The account simulations router retains the same ownership checks and transaction boundary. Version selection keeps v1 through v4 checkpoint shapes intact. V5 includes the current funds view and name suggestions, never the profile planner's hypothetical saved amounts. Only a verified projection may be displayed. Savings transfers use existing ledger CashTransfer instructions scoped to the timeline bank and either savings or emergency cash.

POST to /api/v1/account/simulations/{id} with the existing session, workspace, key and expected revision. reserve_plan sets target or months, monthly reserve and general requests. goal sets the goal terms, optional simulated deadline, priority and state. Omit goal_id on creation and supply it for subsequent edits. Configuration is available before start and between periods while running or paused. move requires explicit confirmation, ledger_cursor, direction, amount, bucket and a matching goal_id only for goal transfers. GET detail provides current balances and targets. GET /savings?offset=0&limit=20 returns newest verified movements first, including the inherited prefix of a branch. Reload from offset zero after a revision change.

Preview uses the frozen or latest effective plan, prices and settles expenses, derives the surplus, simulates savings and reports gross transfer utilization alongside operating comparisons. Advance regenerates the same instructions under lock. Replay checks the entire command sequence, including exact cash-transfer keys, against ledger entries. Reconstruct earmarks from the prior verified state and commands. Reconcile the projected bank, separate reserve, savings and goal totals before inserting the fingerprinted checkpoint. Failure rolls back the complete batch. Clock, amounts and deadlines are independent of real elapsed time.

## Phase 5.4 budget versions

V4 uses budget-v1 and checkpoint-v4. GET simulation detail exposes the current plan. POST budget with key, revision and mapped Allocation creates a row. Include row_id for updates and a null allocation to remove. The first key identifies a new row. Frozen profile rows use IDs derived from simulation and position. Reuse Budget validation. Each edit applies from the next unprocessed period. Preview, monthly receipt and months history include the comparison and source assignments aligned with expense lines. V3 uses its original model and digest.

## Phase 5.3 monthly commands

Under /api/v1/account/simulations/{id}, GET returns a verified checkpoint, including the latest statement, schedule, obligations and assumptions for v3. GET /preview?revision=N computes a read-only statement. GET /months?before=P&limit=L returns newest first, exclusive of P, default 12 and maximum 60. Each receipt includes income and individual expense history. Branches inherit verified history through the fork. Historical detail remains available via through=revision.

POST configure accepts a request key, expected revision, income type and optionally one named recurring item. It is available only before start. POST advance accepts a request key, expected revision and ledger_cursor. Only a running v3 session without a pending decision can close one period. Reusing the same request returns the original receipt. A changed payload or target conflicts.

1. Verify identity, workspace and ownership, serialize the user command, lock the timeline and book, verify frozen inputs, checkpoint chain, journal and projections.
2. Compute anchored boundaries and exact day ratio, credit net income, price charges, settle outstanding and current essentials then discretionary items. Recurring lines participate once in their class. Record arrears and skips.
3. Reconcile obligations, cash and totals. Append the ordered ledger batch against the verified opening state, verify projections and close the clock. Write the fingerprinted statement and checkpoint in the same transaction. Any exception rolls back the full period.
4. On replay regenerate and compare the exact ordered ledger commands for every period. No second full journal replay per close. The browser reloads verified detail after a write, including an uncertain outcome, without replaying the mutation.

Budget, debt, savings, valuation, events, decision generation and health processing remain extension points. The earlier stage list describes the prior planning contract.

## Phase 5.2 period planning

Use clock.preview on the locked checkpoint. Calculate net income, then require expense settlement before closing. Only the transaction owner may append the resulting ordered batch to a replayed book. Each key binds session, period, posting kind and source. The previous stage list remains an extension contract for future work.

## Phase 5.1 clock and monthly processing contract

The existing account simulation routes are unchanged. GET detail reconstructs a verified checkpoint before exposing its clock. The paginated directory remains a summary. A clock preview accepts only a consistent running checkpoint, an expected revision and its session identifier. It returns an immutable MonthPlan with opening and proposed closing calendars, book, ledger cursor and ordered stages. It is an internal calculation, never a receipt or a public operation. No calendar method reads elapsed wall time.

| Order | Responsibility | Required inputs and outputs |
| --- | --- | --- |
| 1 | State and clock | Freeze session, branch, profile, version set, cursor, obligations, date window and random state. Derive boundaries from the opening date. |
| 2 | Income | Determine eligible income for the pinned period. Submit balanced entries through the ledger. |
| 3 | Budget | Evaluate category limits and available funds. Allocations alone cannot move cash. |
| 4–5 | Expenses and recurring bills | Determine eligible charges, deduplicate recurring obligations and record separate expense classifications. |
| 6 | Debt | Resolve due obligations with separate principal and interest postings under approved contract rules. |
| 7 | Savings | Process contributions as authorized transfers with no net worth creation. |
| 8–9 | Valuation and inflation | Value eligible holdings at the publication cutoff. Produce a versioned index for approved uses without posting price marks as cash. |
| 10–11 | Life events and decisions | Use pinned random streams. Stop at unresolved choices and retain a continuation and ledger cursor. |
| 12–13 | Ledger and financial health | Verify commodity balances, active holds and projections. Score observed evidence after reconciliation. |
| 14–15 | Clock close and persistence | Close exactly one period, complete only at the exclusive end, append the verified checkpoint and return its receipt. |

Only calendar computation, the assumption and the ordered contract are new. Existing medical, health, stock, wallet and ledger behavior stays separate. The ordering is a dependency plan for the future processor. It does not decide cash shortfall policy, partial-period financial proration or which categories inflate.

### Future command transaction

Use one FastAPI service transaction. Verify identity, selected workspace and ownership. Serialize by user, bind the command UUID to session and payload, return identical receipts and reject conflicting retries. Lock session then book, replay the chain and check the expected revision and ledger cursor. Derive each stage identity from timeline, period and step. Keep monetary writes inside Ledger. Persist any mandatory decision as a separate atomic stop with an exact continuation and unchanged closed-period count. A later authorized command resumes from that point without repeating prior stages. Commit the new clock only with reconciled postings, random state and checkpoint. Roll back every write on exceptions. No public month command exists in 5.1.

## Phase 5.0 baseline

[Audit](PHASE_5_BASELINE_AUDIT.md) describes the existing transaction, replay and profile boundaries. Product priority changes do not alter financial rules, migration history or implementation status.

## Phase 4.8 active boundaries

The [scope manifest](PHASE_4_8_MANIFEST.md) maps 12 active modules and 90 features to original IDs. Only stocks pass public market, journal and practice wallet validation. Legacy commodity definitions stay available internally. Requests to retired product pages redirect to stock practice or financial health. The projection endpoint and engine were removed. Financial goals, decision alternatives, risk analytics and simulation checkpoints keep their existing code paths. Old optional trading slots are hidden after reconciliation. If an old empty slot was selected, the wallet displays bank selection without updating the database.

## Phase 4.7 verification cost

Wallet history and dashboard overview collect entries during the existing authorized journal replay. The collector retains only a requested page or the last five entries. No result leaves the transaction until the entire journal and projections pass verification. Transfers read account metadata under the book lock and rely on Ledger.post for pre-post verification. The final wallet snapshot still checks the committed candidate before transaction exit.

This removes duplicate reads without making checkpoints authoritative. Full verification still grows with journal length. Session lists use the owner and creation cursor index plus a latest-checkpoint lookup per returned row. Session detail replays the journal. See [measurements and scope](PHASE_4_IMPLEMENTATION_REPORT.md).

## Phase 4.6 client and identity boundaries

The browser uses the same-origin /api/ prefix in `frontend/src/lib/api.ts`. Next rewrites FastAPI resources using NEXT_PUBLIC_API_BASE_URL. Auth.js keeps its own form and CSRF protocol. Feature clients supply typed request and result shapes. The shared transport handles no-store requests, cancellation, normalized errors, session and workspace markers and invalidation. No command is automatically retried or queued offline. Confirm uncertain outcomes by reloading. Auth.js provider redirects remain restricted by the sign-in screen.

GET /api/v1/account/identity returns guest status or a verified session UUID, expiry and three opaque workspace markers. It never returns a session token or owner digest. A missing cookie allows guest practice. A rejected session sends the browser back to sign-in. FastAPI validates supplied session markers on private reads and writes, requires them for signed account mutations and rechecks context ownership. The signed-in session UUID cannot grant access without the cookie.

TanStack Query handles scoped reads, active market and learning data, verified dashboard and practice history queries. Inactive queries have zero retention. Components can also pass an AbortSignal directly for disposable reads. POST responses invalidate affected resources. Cross-tab notices contain only resource names or an identity-change flag. Zustand holds transient connection and identity-check status. Persistent financial values stay in PostgreSQL. Existing guest profiles and plans, UI settings, drafts and selections retain their own storage rules.

Identity is checked on first private access, focus, visibility restoration, reconnect, peer notifications and periodically while visible. Session or workspace changes cancel pending requests, clear the query cache and workspace markers and reload the document to remove component state. Back-forward cache restoration forces a fresh load. A failed authenticated recheck hides private records pending reconnection.

GET /api/v1/account/wallets/overview/{profile}?version=N verifies the current profile version and selected life workspace. One transaction locks the book, verifies balances and holds and retrieves the five latest journal entries. The dashboard, portfolio and debt screens use those balances. Frozen wallet version and current planning version may differ. A missing wallet leaves actual balances unavailable. The example household is explicitly illustrative. Independent market History requests the practice wallet at the displayed revision and checks available INR, held INR and equity before showing signed postings.

Use the README verification commands with a disposable migrated test database. The integration tests cover mismatched sessions and contexts, profile isolation, precision and projection drift. Frontend tests exercise a dropped POST, canceled read and revision conflict. The profile browser suite switches identities in the same tab, checks wallet balances after a plan edit and expires the cookie. Use the identity test environment for the callback and cross-account scenarios.

## Phase 4.5 account timelines

FastAPI serves `/api/v1/account/simulations` through the existing Next account proxy. Signed-in users access their selected life workspace. Session mutations require the session header, origin checks and a request UUID. The browser echoes the workspace marker. User-level command serialization, session and book locks and a single PostgreSQL transaction protect concurrent starts and updates. Identical retries return the original session and revision. Conflicting key reuse and stale revisions return 409. Reload current state before deciding whether to submit another change.

| Request relative to simulations | Result |
| --- | --- |
| GET root | Session summaries ordered newest first. Use limit 1–100 and pass next_before as before. |
| POST root | Send action create, key, profile_id, profile_version and start_date in YYYY-MM-DD format. Opens a new isolated life book. |
| GET /{id} | Verified detail and checkpoint. Optional through selects an exact historical session revision. |
| POST /{id} | Send key, expected revision and a lifecycle action. Choose requires decision_id and choice. Fork requires decision_id, checkpoint and alternative. |

Checkpoint verification replays the journal once, capturing signed balances, active reservations and a cumulative command digest at each required ledger cursor. A second pass derives lifecycle state from immutable events, compares each snapshot and checks its digest against the prior digest, pinned profile, journal and command. The current ledger must also match balance and hold projections. The library lists metadata only. Retrieval and mutation fail closed on unsupported versions or drift. Historical reads stop at their requested cursor. Restore and repair tools remain outside this release.

The engine-only Require and Complete contracts allow effects in the same transaction. No browser command can create an obligation, mark a session completed, submit postings or move time. A fork references the checkpoint immediately before an actual recorded choice. The service verifies the option and clones the ledger prefix into a new branch book. A zero-entry prefix gets a separate empty life book because the ledger requires a positive branch cursor. Both forms retain session lineage. The child starts at revision zero with the alternative recorded and remains paused. Existing medical-v1 forks and guest cookies retain their prior paths.

The initial version performs full replay on verification. Benchmark long histories and introduce verified replay acceleration before enabling large-scale monthly processing. Retain the v1 reader and inputs when adding new rules.

## Phase 4.4 virtual account service

FastAPI serves `/api/v1/account/wallets` through the existing Next.js `/api/account/wallets` proxy. The profile panel loads on demand. The server verifies the signed-in session, active life workspace, book purpose, profile owner and account membership. Writes require the session header and existing origin checks. The panel echoes the workspace marker and keeps a request UUID for identical retries.

| Endpoint relative to wallets | Behavior |
| --- | --- |
| GET and POST at root | List owned references or explicitly open from profile_id, profile_version and key. A profile can fund one wallet across workspaces. |
| GET /{book} | Return verified account balances, selection and whole-book summary. Optional kind and archived filters affect the account list only. |
| POST /{book} | Create an optional type, select, archive, restore or transfer. Include key, current wallet version and ledger revision. Transfer accepts source and destination account UUIDs and a decimal amount. |
| GET /{book}/accounts/{account}/history | Signed account legs, simulated tick and recording time. Use exclusive revision after and limit up to 500. Archived history remains available. |
| GET /practice/{market} | Read the current guest or account practice context. Uses verified stock replay with through, after and limit, quote timestamps and unit holds. Never opens a life book. |

The service serializes profile and wallet changes for an owner, locks the ledger book, checks both cursors and verifies balances and holds. Metadata and financial changes share one transaction. Request replay returns the original receipt. Conflicting keys and stale versions fail. Selection, creation and archival advance the wallet version only. A cash transfer also advances the ledger revision. No second money store exists.

Future integrated execution must bind the verified simulation tick, reserve the appropriate investment cash and settle against its own account. Current generic INR holds belong to the bank. The wallet exposes no trade or external funding command. Independent matching and resets continue exclusively through the existing market service.

## Phase 4.3 shared ledger

Use `app.services.ledger.transaction(engine, credentials)` or construct `Ledger(db, credentials)` inside the caller's existing transaction. Let failures escape so the whole command rolls back. The service resolves the active guest or account workspace, locks the owner-scoped book and checks purpose and versions. A BookSpec UUID identifies creation retries. Forks copy one verified life or branch prefix under lock. Every other posting takes a UUID key, expected revision and nondecreasing simulation tick. Identical retries return the recorded revision. Changed command content under the same key conflicts, including a change in decimal string representation.

The pure engine generates postings from typed commands. There is no public write route for raw financial entries. The service replays receipts and commands, checks the stored legs and compares balances and individual holds before writing. It persists the journal, receipt, projection and revision together and verifies the result. Reconcile records drift without repairing history. A failed replay blocks further posting. Only an admin in the owning context can append a reasoned reversal. Production support workflows and projection repair tools remain future work.

The FastAPI ledger GET routes adapt the authoritative medical-v1 and practice-inr-v1 journals in memory. The medical adapter validates opening lines, replays decisions and compares each balance snapshot. Market replay checks original transfers at each revision, outstanding orders and marked equity at the requested cursor. A synthetic opening at revision zero represents the implicit seed once. Reset transfers already include funding. Empty advances and nonfinancial events retain their cursors. Repeated reads never import transactions. Unknown versions and discrepancies fail closed. Keep historical engines and inputs available when introducing another version.

Both paths currently replay the full requested prefix under a book lock. Pagination bounds response size only. Measure long histories before introducing verified checkpoints. The existing exercises still write exclusively to their original streams. A future cutover needs a separately reviewed mapping, a unique source book and revision per import, shadow reconciliation and a single writer.

## Phase 4.2 account profiles

FastAPI owns financial profiles. Next forwards `/api/account/profiles` through the existing account rewrite. All endpoints require a verified session. Mutations additionally require the matching session marker, same-origin JSON and a UUID request key. Each command takes an owner-scoped PostgreSQL transaction lock, checks its receipt, verifies ownership and expected version, and commits the requested changes and receipt together. Replaying the same key returns the same profile ID and version. Reusing it for another command conflicts. Reads exclude deleted profiles.

| Method | Path under /api/v1/account/profiles | Result |
|---|---|---|
| GET | collection | Available and archived profiles, active flag and session marker |
| POST | collection | Create version 1 and make it active |
| GET | /{id} | Current setup, planning override, status and usage |
| GET | /{id}/versions | Newest-first frozen history |
| POST | /{id} | Typed edit, plan, duplicate, select, archive, restore or delete command |

The planning UI sends category amounts and targets to the existing server summary engine. Without a saved plan, it uses both opening expense categories and the profile's selected goals. Saving a plan appends a version. Later setup edits preserve the separately saved plan. A duplicate begins at version 1 and stays inactive. Selection is account-wide. An explicit guest or example view is tab-local and leaves the saved account selection intact. Unverified draft copies from Phase 4.1 remain separate.

For `POST /api/v1/life/{id}`, source `account` accepts a profile UUID and version in place of browser amounts. Creation, ownership, version validation, the frozen link and balanced journal opening share a transaction. New runs require the current available version. A retry against an existing run checks the original link. Replay branches inherit it. No account profile can fund market practice.

## Phase 4.0 architecture review

The [verified baseline and proposed dependencies](PHASE_4_BASELINE_AUDIT.md) distinguish the seven current PostgreSQL tables from the target schema. Local profiles and the three cookie domains have separate ownership boundaries. Preserve legacy IDs, journal ordering and versioned semantics during future integration. Identity, claim rules, monetary policy and cutover remain review decisions. No Phase 4 runtime changes have been made.

## Foundation boundary

The App Router serves the foundation verification route and a static component reference at /design-system. Its link resolves the public API base at build time. The synchronous FastAPI application exposes GET /api/v1/health, returning HTTP 200 and {"status":"ok"} while the process can serve requests. This liveness contract is independent of PostgreSQL. The development OpenAPI document is at /openapi.json. Errors have an error object with code and message. Validation errors omit submitted values. Configuration selects allowed origins, environment and log level.

## Planned module boundaries

One backend deployment owns PostgreSQL. API handlers accept typed requests. Services authorize and execute commands inside a database transaction. Repositories perform scoped queries. Engines consume explicit state, clock, assumptions and random streams and return proposed effects. Adapters alone access external data. No network calls inside financial transactions.

| Boundary | Responsibility |
|---|---|
| Identity and learning | User identity, profiles, role-scoped assessments, courses, missions and progress |
| Life simulation | Run clock, budgets, loans, goals, policies, events, mandatory decisions and snapshots |
| Accounting | Books, cash and asset journals, reservations, reconciliation and balance projections |
| Markets | Instrument catalogue, point-in-time feeds, market rules, shared order lifecycle and fills |
| Intelligence | Read models for scoring, behavior, branch comparisons and mentor evidence |

Stock adapters implement the session calendar, permitted share increment and price selection. A shared service validates context, reserves resources and posts fills. The UI uses one terminal with instrument-specific fields. Context keys include owner, account, run/branch, dataset and as-of time. Changing account invalidates account-scoped queries and unsent orders.

Prefer server components for route composition. Use client components for interactive controls. TanStack Query manages server responses, Zustand transient workspace state. Recharts covers explanatory plots and Lightweight Charts price/volume. The shadcn configuration targets local components backed by Radix. Copy components into the project as needed. Theme tokens and typography precede the design-system phase.

## Proposed contracts and authentication

Private resources will use /api/v1 namespaces. A command such as POST /accounts/{account_id}/orders takes an idempotency key, expected state revision, instrument, side, quantity as a decimal string and order parameters. Return the authoritative order ID, status, revision and reserved amounts. Use 409 for conflicting reuse or stale state and 422 for invalid quantities. Paginate journal reads by stable sequence cursor. Encode timestamps with UTC offset, monetary values with currency and decimal strings.

Plan email and Google sign-in through a reviewed identity provider. Backend verifies issuer, audience, expiry and identity before establishing a rotated, revocable session in a Secure, HttpOnly cookie. Apply same-site policy, origin and CSRF checks to cookie-authenticated mutations. Keep browser/API same-origin in production where possible. Scope each query by principal and validate run, account and branch membership. Faculty and administration require explicit roles. Provider selection, retention and session lifetime remain open.

## Data, analytics and mentor

Dataset manifests record version, source, rights, timezone, units, ingestion time, publication timestamps and checksum. Feed adapters return observations known at the simulation clock and explicitly signal missing or stale values. Use the same contract for labeled synthetic series. Replay pins manifests and engine versions. Statistical arrays may use floating point for estimated distributions. Only reviewed Decimal rules can create ledger postings.

The mentor reads an owner-scoped evidence snapshot and vetted educational material. Include metric provenance and timestamps. Keep provider credentials in backend configuration. Generated scenarios require validation and review before publication. Give the mentor no ledger, trading, database write or payment tools.

## Verification strategy

Exercise settings, error contracts and CORS with Pytest, deterministic engines with seeded fixtures, and SQL transactions with PostgreSQL concurrency tests. Compare ledger and replay results exactly. Use Vitest for frontend contracts and Playwright for keyboard access and critical routes. Later feature gates include historical cutoff fixtures, partial-fill/cancellation races, accessible chart tables and interrupted-month resume tests.


## F7 stock practice

The /markets/stocks and /markets/stocks/[symbol] routes share a desk with /markets/screener. The practice-inr-v1 stock calendar contains one synthetic Wednesday session sampled every 15 minutes, 09:15 through 15:30 IST. The final quotation closes the exercise. Fundamentals are fixed opening inputs. Only published news and samples through the active tick reach the browser. Practice 6 starts at 1,000 and weights the six percentage changes equally. No licensed historical coverage is implied.

For stocks, weighted average cost is derived from settled fills. Partial sales release a proportional share of remaining basis rounded half-even to paise. Full liquidation releases all remaining basis. Snapshot construction reconciles quantities to free plus reserved units and total realized plus unrealized P&L to equity less opening capital.

## Windows launcher

The root batch file resolves its own directory and invokes scripts/start_local.py with the backend virtual environment. It checks PostgreSQL through the existing Settings and engine, reads the Alembic head and waits briefly for local database startup. It never installs packages or runs migrations. It starts Uvicorn and the installed Next.js production CLI on loopback, reusing responding instances. The frontend build is refreshed when missing or older than source, public assets or configuration inputs.

The launcher probes backend health and the FinLit directory, then checks the homepage and proxied life library before requesting the default browser. Its console supervises only processes it started. Development servers and unrelated listeners are never stopped. Use the README development commands when live reload is needed.

## F12 navigation and quality checks

The command palette filters locally. Opening it loads public synthetic instrument identifiers and curated lesson terms from GET /api/v1/education/directory, plus only the current guest's session names and IDs from the existing private life index. The public projection excludes prices, answer keys and account state. Browser queries are never sent to a search service. Closing aborts pending requests and clears dynamic results. A failed source leaves static navigation available. The application validates run ownership again at the destination.

Page titles use route-level descriptions, with public ticker codes where relevant. Simulation names and private balances stay out of browser titles. The production Playwright setup supports Edge and Firefox with separate ports and ignored result directories. See [the audit](QUALITY_AUDIT.md) for reproducible coverage and limits.

## F11 guest workspace and staff boundary

GET /api/v1/life/library uses the life guest cookie. The service replays the owner's medical-v1 journals from one PostgreSQL statement, sorted by creation time and revision, and returns only run ID, name, date, revision, branch flag and status. The guest library is currently unpaginated. A report selector accepts IDs only from that list. The existing owner-checked run endpoint supplies both opening and current balances for the print view. A finished exercise also links to the separately authorized PDF. No independent practice book enters a life report.

The notification inbox reflects the last loaded simulation snapshot. Browser storage records read flags per run and revision and an optional preference to hide completions. Pending decisions stay visible. No background delivery is implied. The toolbar and settings share theme storage. Notifications are reachable through the bell and workspace navigation.

The application has no trusted staff principal. Next.js handlers deny /admin and /faculty with HTTP 403 and no-store for all guests, including requests that assert a role. Staff workspaces and scenario management require a future verified identity provider. No client role switch or private staff data is shipped.

## F10 local mentor and learning

The education router shares FastAPI and the existing database engine. Concept retrieval ranks curated academy-v1 terms by inverse document frequency. Beginner responses explain the idea, intermediate responses include an example and advanced responses add a reflection exercise. Unknown requests fall back to available topics. No provider, external model, tools or financial writes are involved. The view keeps up to 20 exchanges in memory and clears them on context change. The API stores no mentor prompts or generated reports.

Run questions and PDF requests authenticate the life guest cookie, lock the owned row and replay medical-v1 through its committed revision. The response omits owner identifiers, labels and other books. Only recorded decisions unlock alternatives. Health-v1 retains its original coverage. A finished run unlocks an in-memory ReportLab summary with balances, payment, observed scores, counterfactuals and a practice prompt. Goals and longer-term patterns are unavailable for this exercise.

Academy attempts use an independent guest cookie, one transaction per submission and a per-owner advisory lock to order concurrent retries. The server validates the question, choice and version before grading. First answers determine accuracy, any correct answer completes a check and repeat errors remain visible. Missions and badges derive from passed checks. No trading activity or health scores enter progress. Cash goal calculations use validated decimal INR and round the required contribution count up to whole months.

## F9 intelligence

The health, behavior and replay views read GET /api/v1/life/{id}/insights using the existing guest cookie. The service checks ownership and reconstructs each checkpoint from the life journal. The selected payment becomes available only when committed. The behavior panel counts payments from the guest's original medical-v1 exercises, cites runs and revisions and excludes alternate branches. It draws no conclusions about psychological traits. Market orders and profile plans never enter these scores.

POST to the same endpoint takes a branch UUID, expected revision and alternative payment. Within one locked transaction it checks the source version and revision, copies the prefix, revalidates the alternative and replays subsequent day advances to the source cursor. Migration 0003_branches stores parent, child, source revision, pre-decision revision and choice. Identical retries return the original child. Conflicting reuse and unavailable choices fail. Both journals remain independently resumable.

## F6 shared paper markets

Next proxies /api/markets/{market} to FastAPI. A dedicated 30-day HttpOnly SameSite Strict guest cookie identifies the independent stock book by digest and market. There is no life transfer endpoint. Migration 0002_markets creates practice_books and practice_events. Each request locks its own book inside one PostgreSQL transaction, replays ordered commands against practice-inr-v1 and checks transfers against stored postings. The opening endowment is a deterministic versioned input. Resets append a new command. Only the active exercise is visible after reset. Commands carry a UUID and expected revision. A retry returns the original result. The preview runs on a discarded projection.

Each book starts with ₹1,00,000. Stock quantities use whole shares. Money uses Decimal and half-even rounding to paise. Prices are synthetic midpoint observations. The server discloses only quotes through the current step. Buys consume displayed asks, sells consume bids. The book reserves cash or units before settlement, with no additional fee or slippage. Unfilled market quantity cancels. Limit orders retain holds and match in submission order at the next eligible tick. Each quote replenishes one level of depth per side. Settlement pairs venue and practice transfers by asset. Marked value never increases available cash. No real order routing or wallet credentials exist.

## F5 life simulation

The /simulation library opens /simulation/new, /simulation/[id], /timeline and /summary under the run. Next proxies /api/life to the same FastAPI service at /api/v1/life. The index establishes a random HttpOnly, SameSite Strict guest cookie, Secure in production. PostgreSQL stores only its digest. All reads and commands are guest-scoped. A missing or foreign run returns 404. This is temporary browser access without account recovery or cross-device identity. No automated record expiry is implemented.

Revision 0001_life creates life_runs and life_entries. The run UUID identifies creation retries. Subsequent commands supply a UUID and expected revision. A transaction locks the owned run, checks prior receipts before rejecting stale revisions, validates the action and appends a balanced journal entry. The projection is reconstructed from signed decimal INR postings through the requested sequence. A repeated move returns the original sequence. Playback speed changes browser scheduling only. Each tick requests a single server transition.

The medical-v1 exercise spans 01–07 Jul 2026. It reveals the mandatory ₹40,000 expense on 03 Jul and prevents advancement until payment. Cash and investment balances must cover a chosen payment. A sale represents immediate liquidation at the fixed illustrative value. Card and loan choices book separate principal liabilities. All four choices debit the same medical expense. No market order, revenue, interest, fee, tax or recurring posting occurs. The example uses the public exercise balances. A local financial life profile supplies only opening savings and debt. Independent market records never supply balances. The full monthly model remains subject to the open rules in SIMULATION_RULES.md.

## F4 financial planning

The shared shell serves /dashboard, /profile, /budget, /goals, /events, /debt, /insurance and /markets/portfolio. Previous directory URLs redirect to these pages. A tab remembers the selected life profile. Each plan has a separate versioned local storage key. Saving checks the original stored value and profile existence to catch stale edits. This check cannot guarantee atomic writes across tabs.

Next forwards POST /api/planning/summary to FastAPI at /api/v1/planning/summary. The request carries fictional INR amounts, allocations, goal details, life mode and an example flag. No profile ID or nickname is required. The endpoint validates the payload and calls a deterministic Decimal engine. Outputs use two places with half-even rounding. Net worth includes opening cash and integrated investments less debt. Expenses reduce surplus, transfers reduce the unallocated remainder. Progress is saved divided by target in percentage points, unset for zero targets.

The example uses fixed June 2026 valuations, monthly history, recent cash activity, policy and equal-principal loan schedule. Saved profiles have no assumed holdings, policy, loan terms or history. The client renders values and converts them to numbers only for chart geometry. No server records, ledger mutations, authentication or simulation clock are involved.

## F3 public pages and practice setup

The public route group owns /, /about, /how-it-works, /register, /login and /onboarding. Developer checks live at /foundation. The homepage uses fixed educational outcomes from feature 6.2 and an illustrative eight-month cash chart. The visitor changes which example is displayed. No financial command or balance change occurs.

Registration passes a fictional nickname through session storage to onboarding. Unsaved form values live in component state. Saving writes one versioned local record per UUID. The life flow captures a persona, decimal strings for INR amounts, risk tolerance and goals. Custom profiles also record age and dependents. Independent market records contain only nickname and market choice. The profile picker validates stored data before rendering, supports deletion and opens the life dashboard or an independent market preview.

These profiles are accessible to anyone sharing the browser. They convey no identity, permissions or account ownership. The provider and session strategy above remains pending. A future API must authorize requests and validate every field independently before creating a run or trading account.

## F2 application shell

The /workspace layout wraps the directory and a single destination preview template. The shared navigation registry in frontend/src/components/layout/navigation.ts supplies the sidebar, directory, breadcrumbs, search index and static path allowlist. Preview paths prefix the planned destination with /workspace so later product routes can own their approved URLs. Unknown paths and privileged areas are excluded. Future private routes must verify authenticated roles on the server before exposing content or search results.

The layout uses an expanded 248px sidebar at desktop widths, a 64px rail by default from 1024 to 1279px, and a modal drawer below 1024px. The toolbar reuses the shared appearance selector. Notifications and account show guest state. Search matches destination names, groups and related terms locally. Asset, lesson and saved-session records require future owner-scoped sources. No balances, account identity or market observations are synthesized.

## F1 shared component contract

Use frontend/src/components/ui for buttons, labeled fields, confirmation dialogs, feedback and captioned data tables. Components accept native button/input properties. Field associates labels, hints and errors with the input. ConfirmDialog uses Radix AlertDialog, starts focus on Cancel and restores it to the trigger. Supply an explicit action label and invoke a state change only on confirmation. A table column declares its heading, renderer and numeric alignment. Supply a stable row key and a descriptive caption.

CurrencyValue accepts a backend-quantized INR decimal string with up to two fractional places. PercentageChange accepts a percentage-point string such as "1.24" for +1.24%. Both preserve integer precision. ChartFigure pairs a labeled visual with a summary, provenance and an expandable data table. Supply those elements from the same dataset. The reference route uses illustrative observations.

The V2.0 base palette lives in globals.css. design-system.css adds semantic text, control-boundary and focus colours, type sizes, control and row dimensions, radii and motion durations. Use the ink variants for status text and reserve the original warning colour for graphics. The document follows the OS scheme until a user selects an override. A small pre-paint script restores the saved choice, and the native selector supports returning to System. Reduced motion zeroes the shared transition and dialog durations.

## Phase 4.1 identity boundary

The [approved Auth.js design](AUTHENTICATION_DECISION.md) supersedes earlier provider proposals. Next.js owns Google and email callbacks with a narrow PostgreSQL adapter. FastAPI independently verifies opaque sessions and account status in the same transaction as each protected operation. Ownership resolution supplies one domain digest to existing repositories. Neither frontend roles nor owner IDs grant access. Staff routes remain closed. Guest and signed-in mode share the same engines and retain separate journals.
