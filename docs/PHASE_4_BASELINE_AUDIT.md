# Phase 4.0 — Backend baseline and architecture audit

**18 December 2026 · Guest release · [eb429a3](https://github.com/Archit1906/finlit_sandbox/commit/eb429a3fa0c389af5d298894eaed4c7cc0a1170e)**

## Decision for review

Keep the modular FastAPI application, PostgreSQL transaction boundaries, current guest routes and V2.0 screens. **Resolve ownership and define replay compatibility before moving balances.** A profile is a browser record. A life run, a practice account and a quiz attempt have three independent guest credentials. Nothing currently proves that all four belong to one person. Matching names, equal balances or an open browser cannot establish that relationship.

The highest-risk integration mistakes would be crediting a practice seed to a real profile, merging unrelated guest books, or rewriting an old journal under new rules. Preserve every old identifier and exercise version, require explicit claims and reconcile a shadow projection before switching any reader.

This is a documentation-only baseline. No product features, migrations, schema changes, credential changes or data conversions were made. The permanent database inspection used a read-only transaction for schema metadata and the Alembic version. Regression writes and normal fixture cleanup stayed on isolated PostgreSQL. The checklist remains **14 modules, 114 IDs, 28 planned, 58 in progress, 8 tested, 20 deferred**. No feature status changed.

## Scope and source hierarchy

Read the root and frontend AGENTS files, README, [overview](PROJECT_OVERVIEW.pdf), [analysis](PROJECT_ANALYSIS.docx), [feature inventory](COMPLETE_FEATURE_LIST.docx), [V2.0](UI_UX_SPECIFICATION.md), [architecture](TECHNICAL_ARCHITECTURE.md), [schema proposal](DATABASE_SCHEMA.md), [rules](SIMULATION_RULES.md), [tracker](IMPLEMENTATION_STATUS.md) and [F12 audit](QUALITY_AUDIT.md). The original overview describes monthly finance, historical markets and an external mentor. The later proposal and master inventory describe candidate engines and tables. The checked-in handlers, SQL and tested guest behavior establish what exists today. The roadmap below is proposed for review.

| Location | Responsibility today |
|---|---|
| `frontend/src/app` | Next App Router public site, workspace, finance routes, legacy redirects, two staff denials. `frontend/next.config.mjs` proxies five API families. |
| `frontend/src/features` | Public setup, planning, life, shared market desk, intelligence, learning and workspace clients. Shared shell, UI, financial displays and charts live under `components`. |
| `backend/app/main.py`, `core`, `api` | One application and SQLAlchemy engine. Settings read root environment values. Six routers validate and dispatch. |
| `schemas`, `models`, `repositories` | Pydantic planning and market contracts, additional API-local request classes. No mapped tables in `Base.metadata`. Three repositories issue parameterized SQL. |
| `services`, `engines` | Life, insights, markets, learning and PDF orchestration. Eleven engine modules cover planning, life, quotes, equities, spot, markets, performance, insights, lab, academy and mentor. |
| `backend/migrations`, `data` | Four hand-written Alembic revisions. Stocks, crypto, scenarios and economic directories contain keep files only. Fixtures live in code. |
| `backend/tests`, `frontend/e2e`, `frontend/src/lib`, `scripts` | PostgreSQL/API and engine tests, Playwright, Vitest, launcher tests and Word inventory comparison. `start.bat` runs the local guest release. |

## Database inventory and retrieval

Both local PostgreSQL 17.9 instances reported head `0004_learning`. The permanent public schema has seven tables including Alembic bookkeeping. Catalog inspection showed 14 indexes including constraint indexes, row security disabled on all seven tables and zero visible application triggers. Database access control currently depends on services, scoped SQL and database privileges. There is no database-enforced append-only journal or cross-row balance check.

| Revision and table | Stored facts, keys and retrieval |
|---|---|
| Alembic · `alembic_version` | Migration cursor only. No financial state. |
| `0001_life` · `life_runs` | UUID PK, owner digest, name up to 48 characters, exercise version and creation timestamp. Owner/time index supports the guest list. Individual access locks by owner and ID. |
| `0001_life` · `life_entries` | Run FK, revision ≥ 0, UUID request ID, action and signed JSONB postings. PK (run, revision), unique (run, request ID). Read ordered entries to rebuild state and history. |
| `0002_markets` · `practice_books` | UUID PK, owner digest, constrained stocks or crypto market and version. Unique (owner, market). GET can lazily create a book and locks it. |
| `0002_markets` · `practice_events` | Book FK, positive bigint revision, UUID command ID, JSONB command and transfer list. PK (book, revision), unique (book, command ID). Orders, cash, reservations, fills, positions, watchlists, notes and clock are replayed. |
| `0003_branches` · `life_branches` | Child run PK, indexed parent, source and fork revisions, alternative choice. Both FKs cascade deletion of the link. Checks prohibit self-links and require fork before source. Same-owner and valid revision membership rely on application logic. |
| `0004_learning` · `learning_attempts` | Identity sequence PK, owner digest, request UUID, version, question, nonnegative choice and correctness. Unique (owner, request). Owner/version/sequence index. Ordered aggregation derives first answer, attempts, mistakes and any correct answer. |

The [migration scripts](../backend/migrations/versions) define the tables. The [repositories](../backend/app/repositories) implement the read and write paths. The versioned event payloads contain no general ledger line IDs or uniform posting timestamps. Use stream revisions for ordering. Never infer event time from a run's creation timestamp.

The library joins run metadata, branch flags and entries in one owner/version-scoped statement, then groups and replays in Python. The simpler life index lists all owned IDs and names without a version filter. Reports fetch a selected owned run. The browser renders a printable comparison. The PDF service reruns verified evidence and streams an in-memory ReportLab document only for completed runs. There are no persisted reports, notification rows, profiles, normalized ledger accounts, user sessions, role assignments, auth identities, stored score snapshots or historical feeds. No original opening profile ID can be recovered from a life entry.

## API inventory

Runtime OpenAPI inspection counted **14 paths and 17 method/path pairs** below `/api/v1`. Development and test expose `/docs` and `/openapi.json`. Production disables them. The frontend uses same-origin `/api` rewrites for life, markets, planning summary, lab and education. Health uses the public API base directly. The application-level CORS allowlist permits GET without credentials. Cross-origin POST and cookie behavior need review before splitting deployments.

| Method and path after prefix | Input, access and result |
|---|---|
| GET `/health` | Public process liveness, independent of database readiness. |
| POST `/planning/summary` | Public validated Plan → Summary. Up to 40 allocations and 20 goals. Stateless. Client selects example fixtures. |
| POST `/lab` | Public Experiment with return, volatility, amounts, horizon and expense timing. Returns seeded paths summarized into bands, hit counts and shortfalls. |
| GET `/life` | Bootstrap life guest or list owned IDs and names. Also used for search. |
| GET `/life/library` | Bootstrap life guest or return version-filtered ID, name, branch flag, status, date and revision. |
| GET `/life/{run_id}` | UUID and life cookie. Owned header and reconstructed balances, history, status and eligible previews. |
| POST `/life/{run_id}` | Start with name, source and optional cash/debt or Move with action, revision and key. Opens or advances a run, or records savings, sale, credit or loan. |
| GET `/life/{run_id}/insights` | Owned score history, alternatives, child branches and same-owner original decision evidence. |
| POST `/life/{run_id}/insights` | Fork with UUID key, source revision and choice. Returns the child ID. |
| GET `/markets/{market}` | Stocks or crypto. Bootstrap practice guest, create or lock corresponding book, replay and return snapshot. |
| POST `/markets/{market}` | Practice cookie and Command with key/revision. Preview, submit, advance, cancel, reset, watch or note. Returns preview or snapshot. |
| GET `/education/directory` | Public asset identities and lesson search terms. No quotes, answer keys or owner state. |
| GET `/education/catalog` | Bootstrap learning guest. Returns academy version, lessons, questions, options and guest progress. |
| POST `/education/answer` | Learning guest, version, question, strict choice index and request UUID. Server grades and returns feedback and current progress. |
| POST `/education/calculate` | Public cash, target and positive monthly savings → gap and whole months. No storage. |
| POST `/education/mentor` | Local retrieval, up to 300 characters and three explanation levels. Optional run UUID requires owned life evidence. No financial command authority. |
| GET `/education/debrief/{run_id}` | Life cookie, owned completed run. Private no-store PDF attachment. Incomplete runs return 409. |

The [app factory](../backend/app/main.py) registers [routes](../backend/app/api) and creates a single shared engine. [Next rewrites](../frontend/next.config.mjs) select the backend at build time. Rebuild after changing the target. The Windows launcher checks the schema head before starting servers. Existing processes can use different environment settings, so a successful liveness probe alone does not identify the active database.

The shared input base forbids extra fields. Only health and planning declare concrete success schemas in OpenAPI. The other 15 operations include untyped JSON results and a PDF advertised as generic JSON. Clients separately declare shapes. Contract-test before generating shared types. Preserve the existing error envelope and distinguish missing run/session (404), absent practice cookie on write (403), conflict or unsupported version (409), bad input (422), storage failure (503) and generic failure (500). Next handles `/admin` and `/faculty` directly with unconditional no-store 403 responses. Login and registration are guest profile flows.

## Browser storage and guest ownership

Searched application source for storage, cookie and persistence calls. The following keys are independent of server account identity.

| Store and exact key | Writers, readers and lifecycle |
|---|---|
| localStorage `finlit.practice.v1.{id}` | `features/public/profiles.ts` creates random IDs and JSON. Life profiles store nickname, mode, persona, income, savings, expenses, debt, risk, difficulty, goal names and custom age/dependents. Other modes store name and mode. Load merges defaults and validates. Profile list, planning and life setup consume it. Market profile selection only navigates to a desk. |
| localStorage `finlit.plan.v1.{id}` | `finance/plan.ts` reads allocations and goals, including the literal `example` key. Defaults come from examples or opening profile. `planner.tsx` requests a server summary, checks the original raw value/profile and saves locally. This is a best-effort stale-tab guard with no atomic compare-and-swap. Profile deletion removes its plan and active selection in that tab, leaving server records intact. |
| sessionStorage `finlit.practice.nickname` | `public/setup-flow.tsx` passes a nickname from registration to onboarding. A valid draft is consumed and removed. |
| sessionStorage `finlit.activeLife` | `finance/finance.tsx` uses the requested profile query parameter, then tab selection, then example. It removes the parameter after loading. This selects planning context only. |
| localStorage `finlit-theme` | `lib/theme-preference.ts`, root pre-paint script and `components/ui/theme.tsx`. Light/dark preference shared by toolbar and settings. System removes the key. |
| localStorage `finlit-completion-alerts` | `workspace/library.tsx` stores on/off. Pending decisions always appear. The inbox filters the last loaded library and has no delivery queue. |
| localStorage `finlit-read-{run UUID}-{revision}` | The same component sets “1” or removes it. A newer revision appears unread. Old flags can outlive cookie access. |

No application IndexedDB or browser-side guest token writes were found. Local storage is per origin and readable by other users of that browser profile. Session storage is tab-scoped. Changing hostname or port can change the apparent profile set. Cookies are host-scoped across ports. Switching databases behind the same host can reuse the same guest token. Browser tests need fresh contexts. The mentor keeps at most 20 exchanges in view memory, cleared on run change. Lab results, pending UI previews and filters are transient. Market journal notes are persisted inside command JSON.

| HttpOnly cookie | Creation and authority |
|---|---|
| `finlit_life` | GET life index or library. Used for runs, entries, branches, score evidence, mentor context, debrief and private saved-session search. Missing run credentials return 404. |
| `finlit_practice` | First market GET. One guest digest spans two independent market books. Any number of local stock profile names still open the same stock book for that cookie. |
| `finlit_learning` | GET catalog. Authorizes attempt writes and progress reads independently of the life score. |

Each API adapter creates a random token with `token_urlsafe(32)` when absent and stores a SHA-256 digest of the presented token as owner. Cookies have 2,592,000-second Max-Age, SameSite Strict, default path / and Secure only in production. The 30 days are enforced by the browser. No server-issued session registry, expiry check, rotation, revocation, account recovery or row purge exists. No verification binds a presented nonempty token to a previously issued session. Avoid equating a digest with a verified human identity. Concurrent first loads can receive different bootstrap tokens.

Source references for the storage trace are [profiles](../frontend/src/features/public/profiles.ts), [onboarding](../frontend/src/features/public/setup-flow.tsx), [plan loading](../frontend/src/features/finance/plan.ts), [selection](../frontend/src/features/finance/finance.tsx), [saving](../frontend/src/features/finance/planner.tsx), [theme bootstrap](../frontend/src/lib/theme-preference.ts), [theme selector](../frontend/src/components/ui/theme.tsx) and [library](../frontend/src/features/workspace/library.tsx).

The application authorizes by cookie digest before private reads and writes. In particular, entry and event queries take only the already-authorized parent ID. Keep these repository calls internal. Branch lookup checks child ownership and branch listings filter the parent owner. The link has no database guarantee that the two owners match. Validate both ends during migration. Keep staff tools closed until a trusted provider and explicit roles are approved.

## Calculation and transaction review

### Financial authority

- **Planning.** `engines/planning.py` calculates expense and transfer totals, surplus, unallocated income, goal progress and opening net worth. The example adds ₹2,80,000 of fixed investments to ₹1,24,850 cash less ₹30,000 debt. A new example life run instead starts with ₹60,000 cash, ₹1,20,000 investments and zero debt. These are distinct scenarios. A custom life start submits only opening savings and debt plus source and name. It has no profile FK, recurring income, allocation schedule or holdings import. The portfolio page uses planning context. The public scenario, example charts, repayment schedule and policy text are illustrative browser fixtures.
- **Life.** `engines/life.py` implements medical-v1, 1–7 July 2026. Signed INR entries balance against opening equity and liability accounts. Advance entries have empty postings. The ₹40,000 decision on day three blocks advancement until funded via cash, investments, card or loan. The engine checks zero sum and nonnegative cash and investments. No real interest, taxes, market sale execution or monthly processor is present.
- **Practice.** `engines/markets.py` shares one Book algorithm across six equities and six crypto pairs. Each starts with a separate virtual ₹1,00,000. Initialization is an implicit engine transfer from venue before event 1. Reset writes transfers back to venue and reseeds while old events remain. No funding bridge exists. Cash or units move from free to held before matching. Displayed ask/bid and remaining side depth determine fills, with immediate settlement, zero fees and zero extra slippage. Market remainders cancel. Limit remainders stay held until matched, cancelled or reset. An order cannot be submitted at the final tick. Snapshots include held funds and mark units at mid, without crediting unrealized gains to cash.
- **Publication and performance.** `quotes.py` fixes practice-inr-v1 to ticks 12–25 with displayed history from tick zero. Equity uses 15-minute intervals and crypto hourly intervals. `equities.py` supplies fictional fundamentals, an illustrative index and bulletins filtered through the tick. `spot.py` derives exposure, drawdown and staged shocks. `performance.py` allocates weighted-average basis to partial sales, clearing the remainder on final sale. It reconciles fill quantity with free plus held units. The snapshot checks realized plus unrealized P&L against equity less seed. No independent historical source or live exchange is connected.
- **Insights and lab.** `insights.py` replays each observed state. Health-v1 weights 25/20/20/15/10/10 cover liquidity, debt, savings, diversification, resilience and fraud. At most 55 points are observed in medical-v1. Scores normalize by observed weight. Fraud practice stays separate. Alternatives are computed from the pre-decision prefix. `lab.py` runs nominal-v1 with 1,000 PCG64 paths, seed 1906, 1–120 months and independent normal monthly returns. It applies annual mean/12 and volatility/√12 after percentage conversion, caps loss at 100%, rounds after return, adds month-end contributions, then applies optional expense with a zero floor. The baseline shares draws. No inflation, fees or taxes are charged.
- **Education and presentation.** `academy.py` grades eight lesson checks and ten scenarios and computes the nonnegative cash gap and ceiling months. SQL aggregates attempt evidence. React counts retries, mission completions and badges. `mentor.py` ranks local terms and supplies curated explanations from verified run evidence. `services/debrief.py` renders without financial write authority. TypeScript uses Number for chart coordinates, thresholds, presentation, sort/filter and timing, and BigInt for grouped displays. Do not promote browser progress displays, labels, the example flag or local amounts to trusted financial records.

### Precision, locking and retries

INR contracts use unsigned decimal strings with at most 12 integer and two fractional digits. The market quantity field permits ten integer and eight fractional digits. Whole shares and a 10⁻⁸ crypto step are enforced in the engine. INR sizing is crypto-only, limited to paise and rounded down to units. Monetary settlement, allocations and most displayed ratios use Decimal half-even to 0.01. The lab converts NumPy samples through strings. No explicit project-wide intermediate precision or database NUMERIC scale exists for JSONB amounts. A schema proposal of NUMERIC(38,18) still needs range and residual review. Test maximum growth, sub-paise fills, separately rounded partial-fill holds and final basis clearance before adopting a shared money type.

| Path | Transaction and replay behavior | Compatibility concern |
|---|---|---|
| Life open and move | One `engine.begin()` in `services/life.py`. Insert on conflict, owner-scoped row lock, version check, ordered history, guard revision, append and replay. Opening UUID doubles as request ID. Reopening checks name and opening postings. Move retry checks action and original revision and returns the historical prefix. | Open retry returns current state. Start and Move UI calls generate fresh UUIDs on new submissions. A lost response requires a stable retry key or refresh. Reads also take a row lock. |
| Decision branch | Same transaction and parent lock. `services/insights.py` uses fork key as child ID, checks parent/source revision/choice on repeats, copies the prefix, recomputes the suffix and creates new request IDs. Behavioral counts exclude child runs. | Preserve fork cursor, source revision, names, keys and both owners. Do not recalculate old alternatives using new defaults. |
| Practice | One transaction, upsert and lock per owner/market, validate stored commands, rebuild from seed and compare revision and transfers at every replayed event. Same key and command returns the historical snapshot. Changed payload or stale revision returns conflict. Preview runs on a disposable object. | Full replay cost grows with history. Duplicate keys return before later events are checked. The browser creates a fresh key per call. Preview has no persisted receipt. Changing schema defaults can invalidate old JSON. |
| Learning | One transaction, per-owner advisory transaction lock, insert on conflict and compare version/question/choice. First-answer ordering persists across retries. | Repeated key returns current aggregate progress. Wrong attempts and old content versions must survive conversion. |
| Pure reads and calculations | Planning, lab, concept-only mentor and directory require no DB transaction. Owned mentor and report context lock the run during read/replay. Rendering occurs after leaving that transaction. | Reopening a report recomputes from current code. There is no archival guarantee or receipt of a particular PDF. |

**Observed replay gap.** A read-only in-memory probe called `life.replay` with a valid ₹60,000 cash opening at revision 0, then an advance labelled revision 8 with balanced cash +₹1 and equity −₹1. It returned ₹60,001.00 cash. Replay increments by list position and accepts the supplied balanced postings. Normal API clients cannot submit postings. This demonstrates why historical imports need independent revision, action and expected-posting validation. A passing zero-sum check alone would miss this discrepancy. No synthetic row was written.


For review, compare the [life service](../backend/app/services/life.py) and [life engine](../backend/app/engines/life.py) with the [market service](../backend/app/services/markets.py), [execution engine](../backend/app/engines/markets.py) and [basis reconciler](../backend/app/engines/performance.py). Replay tests should also cover a changed JSON command default, an out-of-order branch prefix and duplicate request IDs after a reset.

## Reuse and duplication

| Retain | Consolidate behind compatibility tests |
|---|---|
| FastAPI factory, Settings, shared engine, parameterized repositories and one transaction per state-changing command | Three cookie adapters repeat token, hashing and cache behavior. Introduce a common principal resolver with domain-scoped guest fallback. Keep guest tokens distinct. |
| Shared Book, order ticket, charts, quote window, equity/spot enrichments and weighted-average reconciler | Centralize unit definitions and rounding helpers currently split across `life.amount`, `planning.two_places` and `quotes.money`. Avoid a single untyped amount for cash and units. |
| Life replay and branch provenance, validated input classes, owner checks and conflict responses | Several clients duplicate fetch, response interfaces, retry behavior and errors. Keep domain semantics but share transport and stable request tracking. Typed response schemas should cover the current envelopes before generated clients are adopted. |
| Existing score evidence, reports, lesson grading and synthetic calendars | The frontend, API and PDF maintain separate names and display rules. Derive projections from one versioned evidence model. Dashboard examples and life opening fixtures require explicit lineage. |
| Automated suites, isolated frontend builds and the launcher | Use disposable databases for tests. Document LF policy for Windows archives. Avoid mixing API overrides, test data and permanent services. |

## Risks and decisions requiring review

| Priority | Decision required before the relevant change | Failure if left implicit |
|---|---|---|
| Blocker for identity | Choose email/Google provider, issuer and audience policy, session lifetime and rotation, logout, recovery, CSRF and origin checks, rate limits, account linking, role administration and retention. | Guest cookies cannot establish cross-device identity or staff authority. |
| Blocker for migration | Decide which browser profiles and guest domains may be claimed, consent and proof, expired/lost credentials, conflicting owners, shared-device handling, duplicate practice books and deletion/export rights. | Automatic linking can expose another person's records or duplicate funds. |
| Blocker for accounting | Approve range, scale, intermediate precision, rounding boundaries and residual treatment per asset. Define counterparties, corrections, settlement and handling of implicit seed/reset and legacy sale postings. | A generic cash ledger can double count transfers, erase reservations or misprice a historical run. |
| Blocker for integration | Specify the authority for opening balances, whether an existing exercise can ever be linked to a profile, allowed future life allocations, transfer limits, valuation clock and reconciliation policy. | Current independent accounts and illustrative portfolio values could be mistaken for available life wealth. Keep life funding disabled. |
| Before broader engines | Approve monthly sequencing, shortfall priority, contribution timing, APR/day-count and minimum dues, fees, tax, insurance, inflation series/release lag, simultaneous events, seeds, score calibration and missing evidence. | The seven-day exercise and nominal lab cannot settle these assumptions. Do not retroactively score fraud practice. |
| Before external data | Confirm rights, exchange calendars, adjusted prices, delistings, effective versus published time, corrections, stale data and fill assumptions. | Current deterministic tick cutoffs do not establish historical point-in-time safety. |
| Before scale or archival use | Set replay/checkpoint interval, pagination, availability objectives, backup/restore policy and report retention. Review free-text notes, version retirement and privacy of browser storage. | Replaying every event under locks grows costly. Hard-coded version guards can strand records after a rules upgrade. |

## Migration strategy for review

1. **Inventory and rehearse.** Preserve revisions 0001–0004 and capture a tested backup and restore on an isolated clone before any upgrade. Compare actual schema with migration SQL. Empty ORM metadata makes blind autogeneration unsafe. Rehearse both a clean install and an upgrade from head. Existing downgrades drop tables and cannot serve as a data-preserving rollback.
2. **Expand additively.** Introduce new identity, session and ownership mappings behind the current contracts. Keep legacy digests and resource IDs. Use nullable links until ownership is proven. Maintain separate namespaces for guest domains. Design uniqueness for repeated claims and concurrent attempts. Keep no-claim access compatible under an approved policy.
3. **Import by consent.** Present user-selected local profiles and plans for revalidation, with import receipts keyed to owner, source and payload. Never infer a profile from a run name. Claim only accessible server resources, preserving parent and child together. Keep duplicate books separate pending an approved resolution. Exclude example fixtures from automatic funding.
4. **Project in shadow.** Pin legacy engine, rule, dataset and content versions. Backfill in bounded, restartable batches with source IDs, revision and checksum. Preserve original JSON, action ordering, seed and reset provenance and attempt order. Use consistent locks and a per-stream high-water mark to catch up changes. No independent dual commits. Quarantine missing, inconsistent or unknown versions for review.
5. **Prove parity.** Compare owner counts, IDs, contiguous revisions, expected actions, zero sums by commodity, opening balances, free/held quantities, depth, orders, fills, cash, basis, P&L, clock cutoffs, branch prefix/suffix, score coverage and first-answer history. Re-run the import twice. Exercise concurrent retries, crash recovery, conflicting claims and access denial. Require zero unexplained deltas before switching a cohort.
6. **Cut over reversibly.** Gate readers by cohort and keep one authoritative writer per command. Preserve receipt semantics for old clients. During the rollback window keep the old projection current in the same transaction or hold writes for a controlled reconciliation. If parity breaks, pause affected writes and restore verified legacy reads. Never revert to a stale writer. Retire legacy storage only after explicit retention approval and restore evidence.

## Proposed dependency map for Phase 4.1–4.7

The request names the subphase numbers without assigning their scopes. These are proposed review boundaries. None has started. Each requires a separate review, checks and verified commit before the next.

| Proposed phase | Depends on | Exit evidence to request |
|---|---|---|
| 4.1 Identity and contracts | 4.0 reviewed, provider and session decisions | Typed compatibility fixtures, authenticated principal, guest fallback, revocation, role and CSRF denial tests. |
| 4.2 Ownership and profiles | 4.1, claim and privacy policy | Owner-scoped profiles, plans, consent-based import and guest-resource mappings. Cross-user, retry and conflict tests. |
| 4.3 Accounting foundation | 4.1–4.2, monetary policy | Book-scoped accounts, balanced journals, reservations, immutable receipts and reversal strategy. Concurrency, scale and idempotency proofs. |
| 4.4 Simulation persistence | 4.2–4.3, version and checkpoint policy | Reproducible runs and branches, cursor and input provenance, validated medical-v1 parity and pause/resume evidence. |
| 4.5 Market integration | 4.3–4.4, clock and funding boundaries | Shared stock/crypto execution adapter and isolated account projections. Match old seed, reset, fills, exposure, basis and P&L. Any new transfer rule requires approval. |
| 4.6 Evidence and client integration | 4.2–4.5, retention and sharing policy | Planning, health, academy, reports, notices and mentor consume verified owned context. Contract, cutoff, privacy and UI regression evidence. |
| 4.7 Migration and release rehearsal | 4.1–4.6 | Restored clone, repeatable backfill, parity and rollback rehearsal, operational checks and explicit release decision. No automatic Phase 5. |

## Baseline verification

The initial working tree was clean on main and matched origin/main. Installed Node 24.14.0, npm 11.9.0 and Python 3.11.9. Reviewed the npm lockfile and Python pins. Key versions include Next 16.5.2, React 19.3.1, TypeScript 5.9.3, Vitest 4.1.12, Playwright 1.66.0, axe integration 4.14.1, FastAPI 0.168.1, Starlette 1.10.0, SQLAlchemy 2.0.59, Alembic 1.20.1, psycopg 3.3.10, Pydantic 2.14.4, NumPy 2.4.6, ReportLab 4.5.1 and pytest 9.2.0. Installed Python distributions matched the pinned versions.

**Reproduction.** Follow [README verification](../README.md#verification). Use a disposable PostgreSQL instance at migration head for both backend URL variables. Confirm the target before testing. This run used local port 55439 and an isolated API on 18000 with test settings. Export the baseline frontend with `git archive` to a temporary directory, extract and run the npm commands there. Set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:18000/api/v1` before build and start. Verify all five API rewrites in the production manifest point to that instance. Keep credentials out of the archive and logs.

| Check | Result |
|---|---|
| `python scripts/check_inventory.py` | All 14 modules and 114 feature IDs, titles and priorities matched the Word inventory. |
| `backend/.venv/Scripts/python -m pytest backend -q --tb=short` | 45 passed, no skips. One Starlette TestClient/httpx deprecation warning. Coverage includes planning, deterministic forecasts, owner isolation, branch replay, precision, concurrent retries and publication cutoffs. |
| `backend/.venv/Scripts/python -m unittest scripts.test_start_local` and `python -m pip check` in the venv | Three launcher tests passed. No broken requirements. |
| Alembic `current`, `heads` and `upgrade head --sql` with `-c backend/alembic.ini` | Single matching head 0004_learning. SQL generated offline. No online upgrade, downgrade or destructive migration performed. |
| `npm.cmd --prefix frontend ci --offline --no-audit --no-fund` and `npm.cmd --prefix frontend run build` | Lockfile installation and production build passed. 55 static pages generated. |
| Frontend `run typecheck`, `run lint`, `test` | TypeScript passed. Biome checked 102 files. Seven Vitest tests passed in two files. |
| Frontend `run format:check` | Standard checkout passed. Windows archive failed on 109 files with CRLF. All 123 tracked frontend files matched after LF normalization. Archive passed with `-- --end-of-line auto`. No source reformatted. |
| `npm.cmd --prefix frontend run test:e2e -- --workers=1` | Edge 41/41 passed on 3100, then Firefox 41/41 passed on 3101. Set `PLAYWRIGHT_PRODUCTION=1`, `PLAYWRIGHT_CHANNEL=msedge`, and `PLAYWRIGHT_FIREFOX=0` then `1`. |

Coverage includes keyboard navigation, theme contrast, reduced motion, reflow, recovery, decisions, practice orders, branches, notifications, lesson attempts, report printing and download, role denial and guest isolation. The same 41 browser cases ran in two browsers. These are regression results for guest flows only. No restore/cutover exercise, destructive migration, production load test, independent security review, manual assistive-technology audit, physical-device test or PDF accessibility certification was performed.

**Stop for review.** The first decisions are the identity and guest-claim policy, the proposed phase boundaries and the financial compatibility criteria. Nothing in this audit authorizes a provider, a balance conversion, cross-book funding or a subsequent implementation phase.
