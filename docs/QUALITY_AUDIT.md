# FinLit Sandbox quality audit

## Final Phase 6 evidence

See [verification procedures](PHASE_6_9_IMPLEMENTATION_REPORT.md), [financial and security review](PHASE_6_FINAL_AUDIT.md) and [Module 4 evidence](PHASE_6_FEATURE_AUDIT.md). These supersede earlier exclusions for opted-in v9 only. 4.4 moves to Tested. The outstanding dependency advisory and long-history performance remain tracked.

## Phase 6.4–6.6 evidence register

[Combined results and gaps](PHASE_6_6_IMPLEMENTATION_REPORT.md) supersede the execution and valuation exclusions in the earlier foundation audit for opt-in v8 only.

| Feature | Evidence | Scope still open |
| --- | --- | --- |
| 4.1–4.3 · In progress | test_catalogue.py, test_market_data.py, test_investments.py, test_valuation.py and profiles.spec.ts | Licensed data, broader coverage and branch cloning |
| 4.4 · In progress | test_sip.py and profiles.spec.ts | Automatic monthly processing |
| 4.5 · In progress | test_execution.py and profiles.spec.ts | Synthetic reference fills only |
| 4.6 and 4.8 · Planned | Valuation provides exposure and simple P&L evidence | Scoring and advanced analysis |

## Phase 6.2 and 6.3 evidence register

| Feature | Status | Evidence | Remaining scope |
|---|---|---|---|
| 4.1 Marketplace | In progress | test_catalogue.py, profiles.spec.ts, session data retry and missing reference states | No investment execution |
| 4.2 Historical data | In progress | test_market_data.py covers fictional vintages, corrections, closure, NAV timing, OHLCV, gaps and bounded queries | Licensed live-use data and durable ingestion |
| 4.3 Portfolio | In progress | test_investments.py, test_simulations.py and profiles.spec.ts cover FIFO, reservations, ownership, branch books, empty states and rollback | Approved engine activation, actual holdings, execution and valuation |

[Verification log](PHASE_6_3_IMPLEMENTATION_REPORT.md) records 220 backend passes, 10 frontend unit passes and 44 cases per browser. The Phase 5 feature audit remains a point-in-time record.

## Phase 6.1 marketplace

[Checks and limitations](PHASE_6_1_IMPLEMENTATION_REPORT.md) include 193 backend passes, 10 frontend unit passes, 44 passes each on Edge and Firefox and disposable PostgreSQL migration recovery. Zero SQL during catalogue reads. No investment booking, provider or return model tested or enabled.

## Phase 5.10 and 5.11

[Final audit and prioritized issues](PHASE_5_FINAL_AUDIT.md) and [test log](PHASE_5_11_IMPLEMENTATION_REPORT.md) cover PostgreSQL journeys, browser interruptions, pending process recovery, accessibility, historical compatibility, dependencies and 120-month measurements. Local scope only. Track the Pillow advisory before enabling any untrusted image handling.

## Phase 5.8 and 5.9 analytics

[Timeline verification](PHASE_5_8_IMPLEMENTATION_REPORT.md) and [score verification](PHASE_5_9_IMPLEMENTATION_REPORT.md) cover the six acceptance examples, historical replay and coverage boundaries. PostgreSQL suite 164 passed. Both Edge account cases passed after correcting duplicate React keys, supplementing 42 passing cases on the first run. Firefox passed all 44 on a full rerun. Manual screen-reader, live identity-provider and production-load testing remain open.

## Phase 5.6 and 5.7 financial integration

[Debt cases](PHASE_5_6_IMPLEMENTATION_REPORT.md) and [crisis continuation evidence](PHASE_5_7_IMPLEMENTATION_REPORT.md) cover seven numerical scenarios, 138 passing backend tests, restart, authenticated retries, rollback and migration preservation. Both production browser suites passed 42 cases initially and the two account journeys passed on targeted reruns per browser. The report records the selector correction, Firefox reload timeout, synthetic identity and performance limitations.

## Phase 5.4 and 5.5 financial integration

[Budget tests](PHASE_5_4_IMPLEMENTATION_REPORT.md) and [savings checks](PHASE_5_5_IMPLEMENTATION_REPORT.md) include the five numerical cases, atomic rollback, same-key concurrency, over-allocation, arrears settlement, cross-owner denial, held cash, goal caps, archival and journal drift. Existing v3 data from af9dcc6 replayed and completed under its original model. No external identity-provider or manual assistive technology verification.

## Phase 5.2 and 5.3 monthly regression

See [income verification](PHASE_5_2_IMPLEMENTATION_REPORT.md) and [integrated results](PHASE_5_3_IMPLEMENTATION_REPORT.md). Duplicate requests after a fresh application process and a new test login preserved both numerical examples. Payment batches share the checkpoint transaction. History verification still scales with the journal prefix. Test reruns corrected a pytest origin mismatch and a projection drift fixture that assigned the existing balance.

## Phase 5.1 clock regression

See [Phase 5.1 verification](PHASE_5_1_IMPLEMENTATION_REPORT.md). All 87 backend tests and both 44-case browser runs passed. A pre-change v1 fixture resumed without changing its historical digest or profile wallet. New tests cover the final partial period, leap years, checkpoint drift, stale commands and transaction rollback on early completion. Live identity-provider and manual assistive technology checks remain open.

## Phase 4.8 scope regression

The [scope report](PHASE_4_8_IMPLEMENTATION_REPORT.md) records 75 passing backend tests and 44 distinct browser cases per browser across runs. The final affected subsets passed 18/18 on both Edge and Firefox. Prior counts below refer to historical suites. Removed interfaces have redirect and API rejection checks. The updated inventory has 12 active modules and 90 features. Historical checkpoint reproduction and guest migration rehearsal passed on disposable PostgreSQL.

## Phase 4.7 · 21 December 2026

The [integration report](PHASE_4_IMPLEMENTATION_REPORT.md) records testing on disposable PostgreSQL 17, Edge and Firefox. Both browsers passed 45 tests each, including automated accessibility, responsive layouts, light and dark themes, keyboard interactions and guest and authenticated flows. Session fixtures captured user switching, expiry and stale revisions. The full backend suite passed 82 tests with one Starlette TestClient deprecation warning.

The audit found repeated journal reads on transfer, history and overview. Regression tests now count those reads and ensure a complete first page cannot hide projection drift. The guest migration rehearsal compares rows and schema definitions through failure and restoration. No live OAuth consent, email delivery, production HTTPS, physical device handoff or manual screen reader assessment was performed.

## Phase 3 F12 quality audit

18 December 2026 · Guest release · V2.0

## Scope and evidence

Use the [README verification commands](../README.md#verification) with both services on loopback and a migrated disposable PostgreSQL database. Run the [production browser commands](../README.md#cross-browser-quality-checks) sequentially. Tests create fictional runs. The [implementation tracker](IMPLEMENTATION_STATUS.md) records the outcomes separately from product coverage.

| Area | Reproducible evidence | Limits |
| --- | --- | --- |
| Routing | quality.spec.ts checks 45 public and guest URLs for HTTP 200, visible main headings, distinct page titles and uncaught page errors. workspace.spec.ts checks the directory and hidden preview paths. | Dynamic paths use representative instruments and a lesson. HTTP availability of a deferred screen indicates an explanation only. |
| Responsive layout | quality.spec.ts resizes dashboard, stocks, academy and settings in both themes at 320, 767, 768, 1023, 1024, 1279, 1280, 1439 and 1440 CSS pixels. It checks document width and navigation mode. | Desktop browser emulation does not establish physical touch-device behavior. |
| Accessibility | Axe scans across feature suites, focus-ring and control contrast tests, keyboard dialogs, focus return, reduced motion, drawer, print media and keyboard command search. | Manual screen-reader use, zoom and text spacing, physical print and tagged PDF accessibility remain unverified. |
| Guest isolation | test_life.py, test_learning.py and test_markets.py exercise independent guest contexts. library.spec.ts checks staff requests carrying claimed roles. | No trusted sign-in provider is configured. Guest cookies are bearer credentials and browser profiles are shared on a device. |
| Financial integrity | PostgreSQL suite covers decimal boundaries, ledger replay, competing commands, retries, decisions, synthetic quote cutoff and branch isolation. | Synthetic instruments and a single life event limit conclusions about real markets or longer-term behavior. |
| Recovery | Library request failure and retry, static search fallback, mentor failure, stale revisions and rejected practice orders. | Offline writes and background notifications are unavailable. |
| Dependencies | npm audit, pip check, production build and offline Alembic SQL generation. | pip check tests package compatibility only. This audit does not certify production security or load capacity. |

## Findings and changes

- Generic and inherited browser titles obscured the current task. Route-specific titles distinguish markets, intelligence views, lessons and simulation steps.
- The keyboard palette indexed navigation only. It now includes public assets, concepts and owned run names. Closing clears the temporary index. A failed request leaves navigation available.
- The health breakdown implied that completing fraud practice affected the life score. It now describes the approved separation. No scoring formula changed.
- A keyboard test could submit before run evidence arrived. The test waits for the mentor action to be enabled. The saved-session test uses the accessible status combobox name.
- Running two browser suites simultaneously caused resource contention and timeouts. The documented workflow runs them sequentially.

## Release boundaries

The audit covers the current guest implementation. Keep privileged routes closed pending identity integration. Before public deployment, review retention and session expiry, browser data on shared devices, guest-library pagination, real-device and assistive-technology behavior, and backup and restore procedures. No real funds, credentials, live trading, external AI provider or institutional records are required for this audit.
