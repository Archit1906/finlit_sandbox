# Phase 6 final audit

## Decision and boundary

This is an educational release on fictional-inr-v1. The approved product scope is 90 active features across 12 modules and 24 archived identifiers. [Feature decisions](PHASE_6_FEATURE_AUDIT.md) and [test record](PHASE_6_9_IMPLEMENTATION_REPORT.md) distinguish release coverage from product completeness.

The catalogue and versioned market calendar from 6.0–6.2, ledger and FIFO projection from 6.3, reviewed execution from 6.4, mandates from 6.5 and valuation from 6.6 feed the [v9 close](MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md) and [workspace](INVESTMENT_DASHBOARD_SPECIFICATION.md). The first six reports remain historical. v1–v8 retain their selected rules. v8 manual and v9 automatic use the same confirmed order, reservation, settlement and FIFO pipeline. Deposits and bonds remain illustrative. Only bank transfers can fund the account. The integrated-health-v1 investment category remains unscored.

## Findings and resolution

| Severity | Finding | Evidence and disposition |
| --- | --- | --- |
| High | A revision-only receipt cursor could hide siblings when several plans closed together and a page split the revision. | Fixed in 6.7 by keeping every receipt at the boundary revision. test_double_date_and_no_nav exercises a one-item request and both siblings. The limit is soft for this case. |
| Medium | A manual processing command on v9 could consume an occurrence before the closing stage without a server guard. | Prevented at the shared command boundary. test_automatic rejects the manual request. No reliance on hidden buttons. |
| Medium | Replay grows with journal and lot history. The old post-write check reread the entire investment stream after the prefix was verified under the same lock. | Verify the entire prefix once and compare every appended row to expected postings. test_missing_journal_suffix injects an omitted write and verifies rollback. FIFO invariant checks retain quantity and cost validation and avoid building response objects for each posting. Full replay remains material at 360 months. |
| Medium | Installed Pillow 13.0.0 flagged by pip-audit for CVE-2026-137940. | No fixed version reported by this run. Keep external image ingestion out of reporting. Track a patched compatible release and repeat the dependency audit. No package exception added. |
| Low | A test client copying only cookies cannot submit the pending decision. | Expected 409 retained as a test. Verified session header restores access. |
| Low | Starlette warns about httpx TestClient deprecation. | Test dependency maintenance remains open. |

No unresolved Critical or High finding identified within the reviewed scope. This is application review and regression evidence, not a penetration test or assurance for all deployments.

## Financial evidence

- The January 31, 2028 contribution uses the January 28 NAV of ₹100.62. ₹500 buys 4.969 units. ₹499.98078 rounds to ₹499.98, leaving ₹500.02 of ₹1,000. This test retains unpaid essentials and confirms only prefunded cash is used. A completion date of February 29 caps valuation at February 28 midnight, so February 25 is the last eligible publication.
- Independent opening balances, transfer, claim, fee, income and disposal fixtures exercise net result and return denominators. Portfolio value includes available and reserved cash, settlement claims and marked units once. No market movement produces a cash entry. The closing account subtotal is included once in net worth. Ordinary household flow excludes investment postings. Incomplete coverage withholds the integrated total.
- The bank, held cash, inventory, FIFO lots and claim projection must agree with the locked ledger. Unit and INR legs each sum to zero. Insufficient shares or cash, invalid increments, stale proofs, unauthorized access, same-key conflicts and concurrent purchases have rejection paths. Full sale clears residual basis. A concurrent duplicate close returns one receipt and one lot.
- January 31 anchors, leap February, two scheduled dates inside one period, a final partial period, insufficient cash, missing NAV and paused mandates are covered. A paused session cannot advance. The decision boundary persists earlier payments without an SIP. A fresh client confirms once and the same request replays. No extra batch endpoint exists. Multiple-month runs issue the same advance command once per period and verify replay at each committed revision.

## Authorization and data safety

FastAPI verifies an active server session and request context. Profile serialization, scoped session lookup and book ownership precede financial application. The session pins its book and account. Plans are reconstructed only from that timeline. Test coverage includes another owner's read, another book's mandate ID, invalid proofs, price injection, conflicting keys and rollback. Existing guest and independent stock regressions are retained. No changes to CSRF, CORS, OAuth, private caching or server credential storage. Test identities are fictional. Live Google and Resend were not exercised.

0013_automatic replaces only the account rules constraint. No old engine is upgraded. Populated 0012 fingerprints were compared before and after two upgrades and a separate dump restoration. An induced error after dropping the constraint within a disposable transaction restored the constraint on rollback. Keep backups and recovery separate from the working database. Investment-enabled forks remain blocked.

## Performance

One local Windows run, PostgreSQL 17.9, Python TestClient, production accounting paths, 360 individual HTTP advances from January 31, 2028, ₹500,000 opening savings, ₹250,000 prefunding, one ₹500 monthly mandate and no random events. The run shared a laptop with development and verification work. No warm-up normalization. SQL counts include verification. Prefixes are successive observations of the same growing book. Memory is peak Python process working set during a separate fresh replay, excluding PostgreSQL and browser processes.

| Months | Cumulative advance s | Of which verification s | Last advance ms | Last SIP stage ms | Overview ms | Portfolio ms | History 12 ms | Journal cursor | Checkpoint bytes | Fresh replay peak MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 1.52 | 0.56 | 166.1 | 1.34 | 132.8 | 99.8 | 118.1 | 62 | 63,384 | 107.9 |
| 60 | 15.52 | 10.65 | 491.3 | 1.72 | 528.7 | 379.9 | 392.7 | 302 | 292,720 | 111.7 |
| 120 | 52.29 | 42.08 | 732.4 | 1.28 | 915.5 | 722.6 | 667.1 | 602 | 641,280 | 116.6 |
| 360 | 582.04 | 541.30 | 3,795.5 | 2.09 | 4,463.1 | 4,451.3 | 4,478.9 | 1,765 | 2,656,552 | 137.5 |

Each sampled advance used 60 SQL statements and each read used 15. SIP timing isolates the closing calculation. Checkpoint bytes sum PostgreSQL row sizes, excluding index and out-of-line overhead. The original Windows memory reader reported zero. The corrected reader measured peaks in a separate process over the saved prefixes. That process verified 12, 60, 120 and 360 months in 195.2, 514.3, 1,554.4 and 3,657.6 ms respectively. Reopening the completed history on the final code verified 360 acquisitions and 360 lots. Overview, portfolio and history took 5,242.6, 3,972.6 and 6,490.5 ms, peaking at 144 MiB. The accumulating run began before the suffix and projection changes. These different workloads cannot establish a speedup.

The [Phase 5 benchmark](PHASE_5_FINAL_AUDIT.md) reported 147.6 and 872.4 ms at 12 and 120 months for a different event, loan and goal workload. The earlier Phase 6 baseline contains suite times but no comparable 360-month sample. The one-day and 36,500-day calendar boundaries were evaluated without building a century of observations. Prioritize verified replay acceleration and bounded history payloads before scaling. There is no production throughput claim.

## Readiness

Ready for Phase 7 planning within the educational scope. Treat multi-second reads on long histories as a constraint. External market licensing, contract execution, dividends, coupons, advanced returns, diversification scoring, branch cloning, market news, derivatives and real brokerage connectivity remain outside this release. No Phase 7 implementation.
