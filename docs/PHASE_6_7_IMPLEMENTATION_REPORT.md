# Monthly integration

Baseline 95a288d passed 227 backend tests, 10 frontend cases and the inventory. [Approved v9 contract](MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md) extends the simulation engine, schema, timeline, health engine registration, investment repository, execution and SIP engine, service replay, session selection and mandate controls. No changes to scoring weights.

Migration 0013_automatic widens investment_rule_set. Disposable PostgreSQL 17 rollback of interrupted constraint replacement, double upgrade and backup restoration preserved fingerprints over 135 sessions, 738 checkpoints, 1,052 transactions, seven investment accounts and 36 entries. Working database deployment awaits final checks.

python -m pytest backend/tests/test_automatic.py backend/tests/test_sip.py backend/tests/test_execution.py backend/tests/test_valuation.py backend/tests/test_events.py -q --tb=short passed 23 tests. A fresh test browser initially omitted its session header and received 409. Regression now asserts rejection before continuing with verified credentials. Covers rollback, concurrency, pending resolution, final partial date, paused and same-day outcomes, unactivated sessions and manual compatibility. Frontend lint, typecheck, format:check and ten tests passed. Browser and long-history evidence follow in the final audit.
