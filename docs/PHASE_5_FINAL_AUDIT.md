# Phase 5 final audit

**Local integration gate passed for the tested scope.** No unresolved critical or high finding was identified in the exercised workflows. Live deployment remains unverified. [Implementation and test log](PHASE_5_11_IMPLEMENTATION_REPORT.md) · [Feature register](PHASE_5_FEATURE_AUDIT.md)

## Financial integrity

The controlled PostgreSQL case in test_overview.py opens ₹100,000, earns ₹50,000 and pays ₹35,000. The ₹15,000 operating surplus precedes ₹5,000 emergency and ₹7,000 goal transfers.

| Boundary | Bank ₹ | Emergency ₹ | Goal ₹ | Principal ₹ | Settled ₹ | Net worth ₹ |
|---|---:|---:|---:|---:|---:|---:|
| First close | 103,000 | 5,000 | 7,000 | 0 | 115,000 | 115,000 |
| Explicit borrowing | 123,000 | 5,000 | 7,000 | 20,000 | 135,000 | 115,000 |
| Partial repayment | 118,000 | 5,000 | 7,000 | 15,000 | 130,000 | 115,000 |

The earlier statement retains ₹103,000 bank. The current journal shows the principal repayment. The next close accrues ₹150 interest. Account projections check the debt subledger against journal liabilities. Held cash and earmarks are counted once. Scheduled dues classify existing principal and accrued interest. A ₹35,000 shock with ₹100 paid leaves ₹34,900 of unpaid essentials and zero recognized debt. Event payments are included within expenses. Health follows completed periods, preserving the closed score across later manual transactions. Diversification and fraud remain unassessed.

Ledger, monthly, savings, budget, debt, event, timeline and health regressions cover precision, reservations, atomic rollback, recurring bills, concurrent transfers, funding priorities, recovery and historical comparisons. The four new journeys reconcile each posting, checkpoint cash, monthly receipts, booked income versus financing, remaining principal, arrears and final debt. Identical concurrent requests return one outcome. Conflicting keys, stale revisions, wrong cursors and invalid transitions fail. Preview preserves the checkpoint. A pending session allows only resolution. Completed and archived summaries agree and archived advancement fails.

## Security and private state

The browser tests create temporary synthetic provider sessions. Backend checks cover authenticated identity, expiry, revocation, roles, request schemas, CSRF, exact origin configuration and guest ownership. The simulation API accepts typed domain commands. Journal postings are generated inside the service boundary. Overview, statements and journal reject another owner with 404 and wrong workspace context with 409. Revision checks reject stale detail requests. Session changes remount detail panels. An uncertain write triggers verified recovery without a second POST. Existing profile wallet, guest medical and independent stock flows keep separate books. Tracked configuration uses example files. Test credentials stayed outside the commits. This review does not certify production configuration or historical secret absence.

## Historical compatibility and recovery

- v1 lifecycle, v2 calendar and v3 cashflow exercise legacy reads without manufactured evidence. test_health.py covers pinned v4 budget and v5 savings histories. v6 servicing and v7 event sessions exercise the new end-to-end paths. Verification replays pinned versions and compares digests. No conversion of existing runs.
- PostgreSQL 17 disposable fresh schema had 64 indexes and 149 constraints. The 0004_learning guest fixture preserved two life runs, eight entries, a branch, a learning attempt, two practice books and two events. A deliberate relation collision rolled back to 0004 with matching records. After clearing the fixture collision, upgrade and repeat upgrade matched the fresh catalog. Custom pg_dump and transactional pg_restore into a separate database reproduced the records and 0010_simulations schema.
- The guest upgrade fixture predates account sessions. Profile version, wallet, session and retirement checks come from the application regressions and inventory, not a production backup. On real failure stop writers, verify the recorded revision and data, resolve the cause, rehearse retry or restore into a new database and compare catalog, ownership, journal and digest evidence before switching. No working data reset or migration.

## Performance

Single local samples on disposable PostgreSQL with two amortizing loans, two goals, recurring expenses, emergency and general savings and dynamic events. Times include local test-client overhead. Advancement elapsed includes reads and decisions. Projection probes verify the saved prefixes for 12 and 36 months and current state for 120. Each read column is milliseconds for a first page. SQL counts include verification.

| Months | Cumulative s | Decisions | Revision / cursor | SQL per read | Overview | Health | Timeline | Journal | Overview projection bytes before → after |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 12 | 4.635 | 5 | 25 / 153 | 11 | 147.6 | 70.9 | 67.2 | 66.6 | 48,656 → 25,728 |
| 36 | 27.437 | 15 | 59 / 405 | 11 | 265.6 | 225.1 | 199.0 | 190.0 | 102,530 → 40,585 |
| 120 | 108.105 | 39 | 167 / 913 | 13 | 872.4 | 849.7 | 783.5 | 813.7 | 278,628 → 110,051 |

The actual 120-month overview including checkpoint took 879.1 ms, 13 statements and 184,987 characters reserialized in Python. Final net worth ₹3,583,135.47 from ₹95,000 plus ₹5,862,500 earnings and ₹24,000 refunds less ₹2,387,655.17 cash expenses and ₹10,709.36 interest. ₹32,000 financing was fully repaid. The four-result overview replaces a second initial health fetch. Payloads decreased. These samples do not establish a latency improvement. Each separate page still verifies history. Journal and timeline output stays bounded per page while loaded client rows, recovery evidence and replay cost grow. Avoid caching private balances across revisions.

## Frontend and remaining issues

Browser coverage includes 320 and 1440 pixel widths, a 768 × 1024 tablet check, both themes, reduced motion, keyboard activation, accessible names, automated accessibility and overflow checks, pending decisions, error recovery, session switching, back and forward. Automation cannot establish complete screen-reader usability, focus visibility or chart readability on every device.

| Severity | Finding | Next action |
|---|---|---|
| Medium | [Pillow CVE-2026-137940](https://access.redhat.com/security/cve/cve-2026-137940) flagged against 13.0.0 via reporting dependencies. No fixed version listed by the audit. No untrusted image processing found in the report path | Keep image input excluded, monitor and upgrade when fixed, repeat audit |
| Medium | Live Google, Resend inbox and hosted HTTPS cookie behavior unverified | Gate deployment on staging sign-in, recovery, expiration and revocation |
| Medium | Replay and evidence growth beyond 120 periods, sustained parallel load and maximum duration unmeasured | Benchmark longest runs and contention before scaling. Preserve journal verification |
| Medium | Firefox onboarding timing exposed a race with the scheduled focus change in automation. Added a focus assertion before filling fields | Track fast keyboard entry and collect a trace if repeated |
| Low | Physical devices, manual screen-reader, keyboard focus and chart review incomplete | Review with assistive technology in both themes |
| Low | TestClient deprecation warning | Review supported transport on dependency update |

## Readiness

Ready for Phase 6 planning review only. No Phase 6 implementation. Phase 5 integration does not complete all 46 P0 entries or the entire roadmap. All 90 active statuses remain unchanged, including conservative Planned labels where partial evidence exists. The [retirement manifest](PHASE_4_8_MANIFEST.md) keeps 24 IDs separate.
