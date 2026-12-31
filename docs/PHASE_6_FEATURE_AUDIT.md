# Phase 6 feature evidence

The authoritative inventory preserves 114 source IDs. The revised roadmap retains 90 across 12 modules with 46 P0, 30 P1 and 14 P2. See the [24 retired IDs](PHASE_4_8_MANIFEST.md). Reviewed against the original Module 4 descriptions and the current [tracker](IMPLEMENTATION_STATUS.md).

| ID | Status | Evidence and remaining requirement |
| --- | --- | --- |
| 4.1 | In progress | Catalogue browsing, risk and terms, search, compare, published reference charts and four executable classes. Deposits and bonds remain browse-only. |
| 4.2 | In progress | Calendar, publication and missing-data tests in test_market_data.py. Synthetic references cannot reproduce actual Indian market conditions. No licensed importer. |
| 4.3 | In progress | Manual buying and selling, free and held quantities, FIFO, valuation, allocation and cash checks in test_execution.py and test_valuation.py. Interactive target rebalancing and full instrument coverage remain open. |
| 4.4 | Tested | Monthly mutual-fund plans, increase and decrease, pause, resume, cancel, anchored calendar, skips, deterministic automatic acquisition, accumulated units and performance. test_sip.py, test_automatic.py, profiles.spec.ts and the 360-month run. Coverage applies to the approved simulated fund and v9 automatic engine. v8 stays manual. |
| 4.5 | In progress | Lump-sum orders, withdrawals and FIFO redemption verified. The source also asks for a controlled lump-sum versus recurring comparison, which remains open. |
| 4.6 | Planned | Exposure evidence is available. Concentration and diversification analysis remain open. |
| 4.7 | Planned | No market news or economic-event feed. |
| 4.8 | Planned | Basic P&L supports later work. No volatility, drawdown, benchmark or inflation-adjusted analytics. |
| 4.9 | Deferred | Derivatives remain excluded. |
| 4.10 | Planned | No licensed historical scenarios or challenge evaluation. |

Independent stock practice retains its existing purpose. No archived functionality was reactivated.
