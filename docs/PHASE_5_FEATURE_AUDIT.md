# Phase 5 feature evidence register

This is a point-in-time audit of the [active inventory](IMPLEMENTATION_STATUS.md#product-inventory). The [retirement manifest](PHASE_4_8_MANIFEST.md) retains the other 24 original IDs. Status labels are carried forward. A file or test may cover only a related part of the proposed feature. The gap column describes limits beyond that evidence. No status was promoted.

Locations are relative to frontend/src/features for TSX or backend/app/engines for Python. Tests are relative to backend/tests. A dash means no dedicated implementation or acceptance test was found.

| ID | Feature | Priority | Status | Location | Test evidence | Gap or scope limit | Dependency | Next action |
|---|---|---|---|---|---|---|---|---|
| 1.1 | User authentication | P0 | In progress | auth/sign-in.tsx | test_identity.py | Live Google and email flows unverified | Provider configuration | Rehearse sign-in, revocation and expiry |
| 1.2 | Financial persona selection | P0 | In progress | public/setup-flow.tsx | test_profiles.py | Persona-specific outcomes beyond frozen setup | Scenario catalog | Check all six presets end to end |
| 1.3 | Custom financial profile | P0 | In progress | finance/profile-manager.tsx | test_profiles.py | Extreme inputs and cross-device usability | Persistent identities | Review boundary and recovery journeys |
| 1.4 | Financial goal selection | P0 | In progress | workspace/savings.tsx | test_savings.py | Goal continuity across future engines | Profile goal mapping | Validate complete lifecycle for each goal type |
| 1.6 | Initial financial literacy assessment | P1 | Planned | - | - | No diagnostic assessment | Question bank and rubric | Approve assessment objectives |
| 2.1 | Time-accelerated simulation | P0 | In progress | workspace/timelines.tsx | test_clock.py | No general multi-period speed controls | Decision-safe scheduler | Test stopping at every decision boundary |
| 2.2 | Monthly financial processing engine | P0 | In progress | monthly.py | test_overview.py | Only currently supported transaction classes | Versioned stage contracts | Extend reconciliation fixtures with each future engine |
| 2.3 | Virtual banking system | P0 | Planned | finance/wallet.tsx | test_wallets.py | Profile wallet and life book are independent | Approved account boundary | Verify all permitted virtual account journeys |
| 2.4 | Financial command centre | P0 | In progress | workspace/overview.tsx | test_overview.py | Full product contexts and manual accessibility remain open | Verified module APIs | Test navigation with assistive technology |
| 2.5 | Dynamic income and career progression | P1 | Planned | - | - | Fixed income and temporary events only | Career progression rules | Specify career transitions |
| 2.6 | Inflation engine | P0 | In progress | clock.py | test_cashflow.py | One pinned educational assumption | Reviewed inflation series | Test alternate pinned vintages before introduction |
| 2.7 | Save and resume simulation | P0 | In progress | workspace/library.tsx | test_simulations.py | Long-history and physical device handoff limits | Identity and durable sessions | Benchmark maximum-duration restores |
| 3.1 | Monthly budget allocation | P0 | In progress | workspace/budget.tsx | test_budgets.py | Only current allocation mappings verified | Category definitions | Validate each future transaction class |
| 3.2 | Expense tracking | P0 | In progress | expenses.py | test_cashflow.py | No universal categorized ledger across future engines | Expense taxonomy | Review treatment of credit purchases |
| 3.3 | Lifestyle decision system | P1 | Planned | - | - | No lifestyle choice model | Choice definitions | Approve cost scenarios |
| 3.4 | Recurring expense management | P0 | In progress | expenses.py | test_cashflow.py | Recurring configuration limited to setup | Effective-date rules | Specify prospective schedule revisions |
| 3.5 | Emergency fund management | P0 | Planned | savings.py | test_events.py | Reserve targets and crisis payments only | Recovery and goal policies | Test simultaneous multi-shock depletion |
| 3.6 | Goal-based savings | P0 | In progress | workspace/savings.tsx | test_savings.py | Cash-only goals and fixed priority | Goal policies | Review deadline and reprioritization journeys |
| 3.7 | Budget alerts | P1 | Planned | - | - | No proactive alerts | Notification and threshold rules | Define opt-in triggers |
| 4.1 | Multi-asset investment marketplace | P0 | Planned | - | - | No integrated marketplace | Eligible assets and pricing | Review book isolation before integration |
| 4.2 | Historical market data engine | P0 | Planned | - | - | No life-market historical dataset | Licensed vintages and timestamps | Establish point-in-time data contracts |
| 4.3 | Investment portfolio management | P0 | In progress | finance/dashboard.tsx | test_planning.py | Planning display lacks integrated holdings | Custody and valuation | Design reconciled position reads |
| 4.4 | SIP investment engine | P0 | Planned | - | - | No scheduled investing | Investment execution and calendars | Specify recurring instructions |
| 4.5 | Lump-sum investment | P0 | Planned | - | - | No life-book investment execution | Execution and funding | Define atomic funding semantics |
| 4.6 | Portfolio diversification analysis | P1 | Planned | - | - | No eligible integrated holdings | Instrument classification | Define coverage and missing data |
| 4.7 | Market news and economic events | P1 | Planned | - | - | No economic news ingestion | Licensed publication times | Review source provenance |
| 4.8 | Risk and return analytics | P1 | Planned | - | - | No life portfolio performance series | Cash-flow adjusted valuations | Approve return conventions |
| 4.9 | F&O risk demonstration | P2 | Deferred | - | - | No derivatives teaching scenario | Risk and scope approval | Keep deferred |
| 4.10 | Historical market challenges | P2 | Planned | - | - | No dated challenge library | Historical data and rubrics | Define scenario checkpoints |
| 5.1 | Virtual credit card system | P0 | Planned | workspace/debt.tsx | test_debt.py | Simplified one-cycle card terms | Billing model | Expand card statement edge cases |
| 5.3 | Loan and EMI system | P0 | In progress | debt.py | test_overview.py | Only fixed rates and full-period EMI assumptions | Contract policy | Review payoff and overdue examples |
| 5.4 | Virtual creditworthiness score | P1 | Planned | - | - | No creditworthiness score | Independent scoring approval | Keep separate from health |
| 5.5 | Debt repayment strategy simulator | P1 | Planned | - | - | No strategy benchmarking | Comparable scenarios | Define comparison criteria |
| 5.6 | Debt trap warning system | P0 | Planned | debt.py | test_debt.py | Only approved shortfall and utilization rules | Educational thresholds | Validate warnings across debt mixes |
| 6.1 | Dynamic life event engine | P0 | In progress | events.py | test_events.py | Eight scenarios with fixed fictional probabilities | Catalog governance | Assess additional eligibility combinations |
| 6.2 | Interactive crisis decisions | P0 | In progress | workspace/events.tsx | test_events.py | One source per decision | Funding and consent rules | Review multi-source requirements |
| 6.3 | Chain reaction system | P1 | Planned | - | - | No chained consequences | Causality rules | Specify bounded event graphs |
| 6.4 | Insurance simulator | P1 | In progress | finance/details.tsx | test_planning.py | Illustrative coverage only | Policy terms and claim logic | Define verified premium and settlement flows |
| 6.5 | Recession survival mode | P2 | Planned | - | - | No recession scenario | Macroeconomic assumptions | Define controlled shocks |
| 6.6 | Financial recovery engine | P0 | Planned | events.py | test_health.py | Recovery criteria limited to current catalog | Linked liability evidence | Review overlapping recovery milestones |
| 7.1 | Interactive UPI scam simulator | P0 | Tested | academy.py | test_learning.py | Existing fictional mission scope only | Curated UPI examples | Retest after content changes |
| 7.2 | Phishing detection challenges | P0 | Tested | academy.py | test_learning.py | Existing safe phishing examples only | Curated content | Review scenario freshness |
| 7.3 | Investment scam awareness | P0 | Tested | academy.py | test_learning.py | Limited to recorded scam exercises | Curated investment examples | Maintain first-attempt evidence |
| 7.4 | Social engineering scenarios | P1 | Deferred | - | - | No dedicated role-play | Safe content design | Keep deferred |
| 7.5 | Fraud awareness score | P0 | Tested | learning/academy.tsx | test_learning.py | First-attempt exercise metric only | Learning ownership | Retest score isolation |
| 7.6 | Fraud recovery education | P1 | Deferred | - | - | No incident recovery workflow | Approved learning content | Keep deferred |
| 8.1 | Dynamic Financial Health Score | P0 | In progress | health.py | test_health.py | Maximum 75% coverage | Verified investment and fraud evidence | Reassess only under new score version |
| 8.2 | Financial decision evaluation | P0 | In progress | timeline.py | test_timeline.py | Only observable financial consequences | Decision provenance | Expand verified explanation fixtures |
| 8.3 | Behavioral bias detection | P1 | In progress | mentor.py | test_learning.py | Local explanations only, no bias inference | Approved behavioral evidence | Define evidence limits |
| 8.4 | Financial personality classification | P2 | Deferred | - | - | No classification model | Ethics and validation review | Keep deferred |
| 8.5 | Financial health history | P0 | In progress | workspace/health.tsx | test_health.py | No full inherited branch series | Complete historical provenance | Review branch evidence requirements |
| 8.6 | Personalized vulnerability map | P1 | In progress | intelligence/reports.tsx | test_intelligence.py | No individual vulnerability map | Consent and reliable evidence | Review allowed evidence scope |
| 9.1 | Financial decision timeline | P0 | In progress | workspace/activity.tsx | test_timeline.py | Legacy decisions lack full options and deltas | Versioned checkpoint evidence | Profile long histories |
| 9.2 | Rewind and replay | P1 | In progress | life.py | test_life.py | Generic and medical branches only | Verified prefixes and decision contracts | Define rewind boundaries |
| 9.3 | What-if analysis | P1 | In progress | insights.py | test_life.py | Medical alternatives only | Frozen inputs and replay | Specify comparable decision conditions |
| 9.4 | Side-by-side timeline comparison | P1 | In progress | intelligence/reports.tsx | test_life.py | Limited medical comparison | Aligned historical metrics | Define comparison boundaries |
| 9.5 | Financial strategy benchmarking | P2 | Deferred | - | - | No strategy benchmark | Controlled baselines | Keep deferred |
| 11.1 | Context-aware financial assistant | P1 | In progress | learning/mentor.tsx | test_learning.py | Local retrieval on limited context | Verified minimized evidence | Evaluate additional sources |
| 11.2 | AI decision explanation | P0 | Tested | mentor.py | test_learning.py | Existing exercise explanations only | Curated evidence | Retain cutoff tests |
| 11.3 | Post-simulation AI debrief | P1 | In progress | intelligence/reports.tsx | test_intelligence.py | Medical debrief only | Authorized session facts | Specify integrated report content |
| 11.4 | AI-powered personalized learning | P1 | Deferred | - | - | No adaptive curriculum | Progress and consent design | Keep deferred |
| 11.5 | AI scenario generator | P2 | Deferred | - | - | No generated scenarios | Content safety review | Keep deferred |
| 11.6 | AI financial report generator | P1 | In progress | intelligence/reports.tsx | test_intelligence.py | Limited exercise PDF | Report provenance | Review accessible export needs |
| 11.7 | Financial concept assistant | P0 | Tested | learning/mentor.tsx | test_learning.py | Local concept library only | Reviewed lesson index | Maintain retrieval tests |
| 11.8 | AI mentor assistance modes | P2 | Deferred | - | - | No mentor mode selection | Assistance policy | Keep deferred |
| 12.1 | Financial missions | P0 | In progress | learning/academy.tsx | test_learning.py | Selected missions only | Mission catalog | Review more completion paths |
| 12.2 | Achievement and badge system | P1 | In progress | learning/academy.tsx | test_learning.py | Limited progress indicators | Achievement rules | Specify durable awards |
| 12.3 | Financial learning academy | P0 | In progress | learning/academy.tsx | test_learning.py | Curated subset of lessons | Curriculum review | Verify learning objectives |
| 12.4 | Financial literacy quizzes | P0 | Tested | academy.py | test_learning.py | Existing quiz bank only | Versioned questions | Retest retries and scoring |
| 12.5 | Financial challenge leaderboard | P2 | Deferred | - | - | No ranking service | Consent and fair comparison | Keep deferred |
| 12.6 | Multiplayer financial challenges | P2 | Deferred | - | - | No shared simulations | Participant authorization | Keep deferred |
| 12.7 | Faculty and institution dashboard | P2 | Deferred | - | - | Privileged route closed | Trusted roles and class scope | Keep deferred |
| 12.8 | Admin scenario management | P2 | Deferred | - | - | Privileged route closed | Trusted administrator provisioning | Keep deferred |
| 12.9 | Course completion certificate | P2 | Deferred | - | - | No credential issuance | Completion criteria | Keep deferred |
| 13.1 | Stock market simulation modes | P0 | In progress | markets/stocks.tsx | test_markets.py | Independent synthetic practice only | Approved mode contracts | Verify mode isolation |
| 13.2 | Virtual trading account | P0 | In progress | markets/ticket.tsx | test_markets.py | Virtual practice account only | Practice book rules | Test extended account journeys |
| 13.3 | Stock marketplace | P0 | In progress | markets/desk.tsx | test_markets.py | Limited synthetic catalog | Approved data sources | Review instrument coverage |
| 13.4 | Advanced interactive charts | P0 | In progress | markets/quote-chart.tsx | test_markets.py | Limited price history and tools | Time-series data | Test additional chart intervals |
| 13.5 | Technical analysis indicators | P1 | In progress | markets/quote-chart.tsx | test_markets.py | Limited indicator evidence | Point-in-time history | Specify indicator reference cases |
| 13.6 | Stock order execution engine | P0 | In progress | markets.py | test_markets.py | Synthetic fills and displayed depth only | Execution rules | Test further order lifecycle cases |
| 13.7 | Watchlist management | P0 | In progress | markets/desk.tsx | test_markets.py | Practice watchlist scope | Selection persistence | Verify cross-device expectations |
| 13.8 | Fundamental analysis dashboard | P1 | In progress | equities.py | test_markets.py | Synthetic research fields only | Dated fundamentals | Validate publication boundaries |
| 13.9 | Stock screener | P1 | In progress | markets/desk.tsx | test_markets.py | Limited filter catalog | Comparable instrument data | Define screening predicates |
| 13.10 | Portfolio and holdings dashboard | P0 | In progress | performance.py | test_markets.py | Independent weighted-average practice only | Cost-basis rules | Extend realized return fixtures |
| 13.11 | Market replay engine | P1 | In progress | markets/desk.tsx | test_markets.py | Limited synthetic replay controls | Historical quote vintages | Validate time navigation |
| 13.12 | Trading journal | P1 | In progress | markets/activity.tsx | test_markets.py | Practice transactions only | Journal metadata | Review annotation requirements |
| 13.13 | Trading performance analytics | P1 | In progress | performance.py | test_markets.py | Limited practice statistics | Benchmark definitions | Verify longer performance windows |
| 13.14 | Corporate actions engine | P1 | Planned | - | - | No corporate actions | Event data and entitlement rules | Define adjustment policy |
| 13.15 | Trading strategy backtesting | P2 | Deferred | - | - | No backtesting engine | Historical universe | Keep deferred |
| 13.16 | Intraday and F&O educational simulator | P2 | Deferred | - | - | No intraday derivatives execution | Risk controls | Keep deferred |
