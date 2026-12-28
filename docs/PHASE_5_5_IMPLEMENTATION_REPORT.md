# Phase 5.5 integrated savings and goals

## Release scope

The local baseline supports Phase 5.6 planning. No Phase 5.6 implementation is included. [Phase 5.4](PHASE_5_4_IMPLEMENTATION_REPORT.md) shipped as [4653f40](https://github.com/Archit1906/finlit_sandbox/commit/4653f408cf4943f98216551293df11ee2e110064). New sessions use v5. Older sessions preserve their original behavior. Use a saved profile to start a separate session for new capabilities.

## What changed

- The existing simulation router, Timeline service and shared ledger accept typed settings and confirmed movements. No arbitrary account IDs or balances come from the client. Cash moves between primary bank and emergency or savings only. Goal balances partition the underlying savings ledger. Read [calculation rules](SIMULATION_RULES.md) and [command contracts](TECHNICAL_ARCHITECTURE.md).
- The account session in Saved Simulations exposes Budget planner and Savings and goals. Monthly previews and saved statements separate operating results, deposits, withdrawals, closing bank, settled cash and net worth. The income and expense history contains prior budget comparisons. Savings history shows manual and scheduled movements.
- Budget rows inherit nominal profile amounts with explicit mapping required. Profile goal names are suggestions. Hypothetical balances never seed a bucket. The emergency target uses either a fixed INR amount or selected months of frozen essentials. General savings are optional and last in line. Paused sessions allow confirmed transfers. Only empty goals may be archived.
- The active inventory retains all 90 IDs at the approved priorities and 24 retired IDs separately. No complete product feature status was promoted.

## Numerical acceptance on PostgreSQL

| Case | Verified result |
| --- | --- |
| 1. ₹50,000 income, ₹35,000 planned expenses, ₹38,000 paid, ₹10,000 planned transfers | ₹45,000 allocated, ₹5,000 unallocated, ₹3,000 over expense budget, ₹12,000 operating surplus |
| 2. ₹1,00,000 opening bank, ₹50,000 income and ₹35,000 paid | ₹15,000 surplus, ₹5,000 emergency, ₹7,000 goal savings, ₹1,03,000 bank, ₹1,15,000 settled and net worth |
| 3. ₹6,000 surplus | ₹5,000 emergency, ₹1,000 goal savings, opening bank preserved |
| 4. Unpaid essentials | Zero automatic transfers. Explicit withdrawal allowed. Deposit rejected while essentials remain unpaid |
| 5. ₹2,000 withdrawal from case 2 | Goal ₹5,000 and bank ₹1,05,000. Net worth unchanged at ₹1,15,000 |

Additional tests cover partial months, inflation, priority ties, target caps, paused and archived goals, simulated deadlines, replay, rollback after ledger writes, duplicate and conflicting commands, concurrent deposits, foreign resources, older arrears, profile isolation, unknown goal IDs and projection drift.

## Migration and compatibility

No DDL or configuration changes. See [storage details](DATABASE_SCHEMA.md). Before editing, the unchanged af9dcc6 service created and advanced a synthetic v3 session in a disposable PostgreSQL 17 cluster. After implementation a new process and login reproduced the receipt and digest exactly, closed the next period under v3 and returned both original-format statements. V1 and v2 lifecycle regression cases passed. Branch checks preserve the original timeline. The migration rehearsal verified fresh initialization, guest upgrade, rollback, repeat upgrade and restoration through 0010_simulations with 16 guest rows, 64 indexes and 149 constraints. No destructive database test used the working database.

## Test record

| Command group | Outcome |
| --- | --- |
| backend/.venv/Scripts/python -m pytest backend -q --tb=short -s | 121 passed, zero skipped, one existing Starlette TestClient deprecation warning |
| python -m pip check and python -m unittest scripts.test_start_local | Dependencies consistent, 3 launcher tests passed |
| alembic -c backend/alembic.ini upgrade head, current and upgrade head --sql, python scripts/audit_migrations.py | Passed on disposable data |
| python scripts/check_inventory.py | 12 modules, 46 P0, 30 P1, 14 P2 and 24 retired IDs |
| npm.cmd run typecheck, lint, format:check and test in frontend | Passed, 119 files linted and 10 unit tests |
| npm.cmd run build and npm.cmd run test:e2e -- --workers=1 --reporter=dot with test identity configuration | Both production builds passed. Edge and Firefox each passed 42 cases on the full run. Two selector timeouts per browser were corrected and both cases passed on targeted profiles.spec.ts reruns (Edge 32.2s and Firefox 47.0s). 44 distinct passes each, no skips. |

Early targeted checks expected the ₹100 category overage as the total. The corrected assertion separately checks ₹1,100.01 overall, including ₹1,000.01 unbudgeted. Browser selection now uses the accessible combobox name instead of exact enclosing label text. The first Edge runner required stopping its isolated Next server after workers exited to finish reporting. The profile journeys exercise keyboard setup, comparison, reserve scheduling, goal creation, confirmation, withdrawal and history, 320px dark and 1440px light, reduced motion and axe scans.

## Performance and open risks

The integrated three-year case runs 36 separate authenticated advance requests with a budget, emergency, goal and general savings schedules. A focused run took 0.656 seconds through month 12 and 2.765 seconds through month 36. The full suite measured 0.698 and 2.922 seconds respectively. These cumulative local timings include API and database work and exclude rendering. The final savings and emergency amounts were ₹82,800 and ₹18,000.

Every command still replays its history. Long sessions, many bills, arrears and many goals increase verification cost and snapshot size. History pagination bounds the response but still verifies the journal prefix. No maximum-duration or production traffic benchmark. The planner supports 40 categories and 20 goals per session, counting archived goals. Goal deadlines are simulated dates. Funding a debt goal never repays a loan. No interest, automatic crisis withdrawals, proactive alerts or external funds. Live Google and email delivery, manual screen-reader and physical device tests were not performed. Recheck long-session costs and settle debt rules before expanding scope.
