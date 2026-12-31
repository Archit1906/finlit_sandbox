# Investment dashboard

Following 2edbbcb, the [selected-session workspace](INVESTMENT_DASHBOARD_SPECIFICATION.md) reuses portfolio, orders, marketplace, performance, mandate and timeline components. investment-desk.tsx provides the sortable table and journal. workspace.css supports native table scrolling. Backend valuation, portfolio schema and investment service supply the monetary values and plan summaries. No additional database change.

python -m pytest backend/tests/test_automatic.py backend/tests/test_valuation.py backend/tests/test_execution.py backend/tests/test_sip.py backend/tests/test_overview.py -q --tb=short passed 20 cases. npm run typecheck, format:check and 10 unit cases passed. Initial lint rejected a generic scroll region and its tab stop. Used a native named section and retained the keyboard stop with a documented table-scrolling exception. Lint then passed. Full builds and browser journeys are in the final audit.

Synthetic examples only. History filters operate on loaded pages. No contractual instruments, percentage extensions or scoring changes.
