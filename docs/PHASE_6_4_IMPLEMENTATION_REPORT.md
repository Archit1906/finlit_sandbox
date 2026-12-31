# Phase 6.4 execution

Baseline 0056d99 passed 220 backend and 10 frontend tests and the inventory. Prior ledger precision was practice-specific, investment tables were fixture-only and life checkpoints had no execution path. [Approved execution rules](INVESTMENT_EXECUTION_SPECIFICATION.md) now cover opt-in v8, execution previews, confirmations, immutable receipts and settlement.

Changes span execution schemas and engine, ledger and simulation services and repositories, investment projections, simulation API, health engine registration, migration 0012_execution and the workspace orders, portfolio, marketplace and session controls. Existing health weights and diversification exclusions remain.

python -m pytest backend/tests/test_execution.py backend/tests/test_ledger.py backend/tests/test_investments.py backend/tests/test_simulations.py -q --tb=short passed 29 on disposable PostgreSQL. Includes concurrent buys, rollback, retries, missing references, tampering, order minimums, legacy and event checks. TypeScript, formatting and 10 unit cases passed. Corrected a template literal lint suggestion. The combined browser and migration gate follows in 6.6. Portfolio marks and plan automation are outside this step.
