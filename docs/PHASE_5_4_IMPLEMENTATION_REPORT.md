# Phase 5.4 integrated budgets

Baseline af9dcc6 passed 108 backend and 10 frontend tests, dependency and inventory checks on disposable PostgreSQL 17. A real v3 receipt was saved for continuation testing before changing the application.

V4 adds a versioned nominal plan to the existing account timeline. Saved profile allocations seed unmapped rows. Edit them in Saved Simulations under Budget planner. Match one class, baseline or specific recurring bill per row. Transfers are separate plans. The profile planner remains hypothetical. Setup changes apply to the first period. Later commands explicitly version the next unprocessed period. The receipt freezes evaluated amounts, row IDs, category assignments, version and actual payments. No ledger or calendar movement occurs when editing.

The ₹50,000 case produced ₹45,000 allocated, ₹5,000 unallocated, ₹3,000 overspend and ₹12,000 operating surplus. Tests include partial periods, inflation, zero budgets, zero income, over-allocation, duplicate mappings, unbudgeted payments, historical versions and v3 continuation. Backend pytest passed 111 tests with the existing TestClient warning. After correcting a TypeScript union typo, typecheck, lint, formatting and 10 frontend unit tests passed. Combined production and browser checks are reported in Phase 5.5.

No DDL. No automatic enforcement, rollover or proactive alerts. V4 evaluates expense payments and has no automatic transfers. See SIMULATION_RULES.md and TECHNICAL_ARCHITECTURE.md.
