# Simulation rules for review

## Phase 4.7 verified boundaries

The audit changed read efficiency only. A history page limit never shortens financial verification. Every displayed wallet page must reconcile even when an inconsistent posting falls outside that page. Session opening values still come from a frozen profile in a separate book. Switching workspaces changes visibility only. Independent practice equity, hypothetical projections and wallet balances must never be added together. No new financial assumptions or monthly processing were introduced.

## Phase 4.5 lifecycle and checkpoints

Financial life sessions pin the selected saved profile version. Opening savings and liabilities use the same paired entries as wallet initialization in a separate book. Each scenario is independent. No wallet funds move. The profile supplies duration in days and difficulty. The chosen calendar date remains fixed at period zero. No income, interest, expense, time advance or random draw is generated here.

| From | Action | To |
| --- | --- | --- |
| Created | Prepare | Ready |
| Ready | Start | Running |
| Running | Pause | Paused |
| Paused | Resume | Running |
| Running | Engine requires a decision | Decision required |
| Decision required | Resolve the matching decision with an allowed option | Paused |
| Running | Engine completes the scenario | Completed |
| Created, ready, paused or completed | Archive | Archived |

Reject other transitions. An unresolved decision blocks resume, completion and archival. Archive is terminal. Every accepted action creates an immutable checkpoint. A saved choice records intent only. Financial consequences require a future versioned engine. The prior decision checkpoint supplies the branch’s exact outstanding obligations, reservations, profile, clock and random state.

The v1 envelope pins engine, rules, checkpoint format, ledger, synthetic dataset and PCG64. A server-generated 128-bit seed initializes the generator once per new timeline. Store its initial state as decimal strings for lossless transport. Replays reconstruct and verify that state. Branches inherit it. Phase 5 must version any draw order and time advancement.

## Phase 4.4 virtual wallets

Explicit opening freezes one saved profile version. Savings become primary bank cash against opening equity. Opening debt credits principal against equity without issuing cash. Omit zero lines. Later income, expenses and profile edits have no automatic effect. A transfer moves positive virtual INR instantly, fee-free, between two different active cash accounts in one life book. It consumes only the source’s available amount. Time remains at the latest ledger tick. A transfer has equal and opposite lines and leaves wealth unchanged.

| Metric | Computation within one book |
| --- | --- |
| Available cash | Sum of free bank, savings, emergency and investment cash. For independent practice use only that book’s free INR. |
| Reserved cash | Held INR. The current integrated reserve interface holds primary bank cash. Independent orders hold their own practice cash. |
| Settled cash | Available plus reserved cash. Per account, free plus that account’s holds. |
| Savings, emergency reserves, investment cash | Individual INR sub-balances already included in settled cash. Investment cash is uninvested. |
| Investment holdings | Sum of marked positions. Each quantity is available plus held units, valued once at the simulated midpoint and rounded half-even to paise. Positions carry symbol, dataset, price and simulated IST timestamp. |
| Outstanding liabilities | Negated signed principal. Liability accounts have no available funds. |
| Net worth | Settled cash plus marked holdings minus outstanding liabilities, checked against the ledger. |

Marks, forecasts, budgets and illustrative amounts never fund transfers. Profile wallets, medical exercises and independent books represent separate scenarios. Do not sum their worth. Integrated market accounts are disabled until an authorized simulation clock and execution flow exist. No real-money or blockchain operation is supported.

## Approved Phase 4.3 accounting conventions

Ledger-inr-v1 uses signed debit-positive entries. Each commodity balances independently within one book. Virtual INR and prices have at most two places, stocks use whole shares and crypto uses up to eight places. Supply unsigned fixed-point strings for positive command amounts. Reject extra places, nonfinite numbers and magnitudes at or above 10^18 for native amounts, prices and balances. Multiply exactly and round the trade total once to paise, half-even. Reject fills rounding to zero. Legacy rules and limits stay pinned.

- Opening equity, income, refunds and insurance settlements credit their own accounts against available cash. Essentials, discretionary expenses, interest, premiums and fees debit separate accounts. Borrowing credits principal and increases available cash. Repayment reduces both debt and cash.
- Savings contributions and returns move INR between available and savings. A reservation moves available cash or units into held. Release returns only the unused amount of that reservation. Count held assets once. Never sum independent practice or branch books into life wealth.
- Purchases exchange reserved INR for available units via two balanced venue pairs. Sales exchange reserved units for available INR. Enforce the pinned ask or bid and remaining depth per symbol, side and tick. Existing matching, settlement and weighted-average cost rules remain with the market engine.
- For native marks, the calling engine supplies the authorized simulation tick and revision. Value available plus held units per symbol at its published simulated price, half-even to paise. Add cash, held INR, savings and signed principal. Outside quote coverage, nonzero positions make worth unavailable. Marks never post cash.
- Reverse once by negating the original lines at a new revision. A reversed fill restores the hold and leaves historical depth consumption intact. Use explicit release to free the hold. Reject reversals that would overdraw a protected account.

The feature list §2.2 defines the monthly sequence. The rules below propose engineering behavior for implementing it. Illustrative persona amounts, APRs, events and market movements in the planning documents are examples.

1. Freeze the run clock, opening revision, versioned inputs and random stream state. Generate eligible income.
2. Post essential and recurring expenses with distinct categories.
3. Apply due debt accrual and repayments according to the versioned loan terms.
4. Process scheduled savings and investments using available funds and eligible prices.
5. Value holdings and apply the period's inflation assumptions.
6. Draw eligible life events from the scenario's seeded stream and record the draw.
7. Pause at mandatory decisions, including during fast-forward. Persist a pending checkpoint and resume from the exact next operation after a validated choice.
8. Reconcile postings, close the period, compute net worth and health metrics, and snapshot the committed sequence.

Give each step a stable identity per branch/period. A retry must return the prior result without reapplying salary, fees or interest. Advance the period once using a revision guard. Contributions versus return cutoff, priority when cash is insufficient, and simultaneous-event ordering require approval.

## Accounting and valuation

Transfers and reservations preserve total wealth. Expenses reduce cash, debt principal repayments reduce both cash and liability, and interest is a separate expense. Use the journal as the source for reconciliation. Cash available equals settled cash less active cash holds. Reconcile held units separately. Value positions from eligible units and the most recent permitted observation at the simulated instant. Record price, units, currency, dataset and valuation time. Missing or stale prices must produce an explicit valuation state. Mark-to-market changes must never create spendable cash.

## Order execution

Validate ownership, account context, allowed market session, symbol, quantity increment, available funds or units and order type. Reserve funds/units before acknowledging acceptance. At each permitted execution point, select only information available then. Atomically write fills, fee postings, position changes and remaining reservation. Partial fills consume only their covered reservation. Release unused holds on cancellation, rejection or final settlement. Equity uses its exchange calendar, crypto spot its continuous clock. Historical candles cannot justify unknown intrabar ordering. Fill prices, slippage, liquidity, fees, settlement delays, holidays, corporate actions and handling of ambiguous candles remain open by instrument and dataset.

## Debt, inflation and events

Version principal, rate type, term, installment dates and payment allocation. Accrue using the contract's stated period and day-count basis. Separate principal, accrued interest, fees and payments in the schedule and journal. Verify final residual and zero-rate behavior before shipping. Compounding convention, minimum dues, penalties, grace periods and tax treatment are unresolved.

Record nominal values and the base/current price-index versions used for real values. Apply category inflation only where supported. Avoid counting inflation twice when using historical nominal prices. Index selection, annual-to-month conversion and publication lag remain open. Evaluate event eligibility against the current state. Persist options, known immediate impacts and chosen action. Event probabilities, chain rules, insurance coverage and score weights require versioned approval.

## F9 approved educational models

Health-v1 uses weights of 25 for liquidity, 20 for debt management, 20 for savings discipline, 15 for diversification, 10 for crisis resilience and 10 for fraud awareness. Liquidity is cash divided by ₹40,000 capped at one. Debt uses the nonnegative debt-free fraction of gross assets. With zero assets, outstanding debt earns zero and a zero balance on both sides leaves this measure unscored. After payment, resilience measures the share paid without borrowing. Medical-v1 has no savings history, holdings breakdown or fraud exercises. Omit those weights from the denominator. Display earned points divided by assessed weight on a 100-point scale alongside actual coverage. Display rounding uses half-even to two places.

Nominal-v1 draws 1,000 paths from NumPy PCG64 seed 1906, in month-major order over 1–120 months. Monthly normal returns use annual arithmetic mean divided by 12 and annual volatility divided by the square root of 12. Percent inputs are converted to fractions. Limit each loss to 100%. Convert draws via decimal strings. Round balances half-even to paise after returns, add month-end contributions and then subtract a single optional expense. Floor the account at zero, report insufficient coverage and leave unpaid costs outside the exercise. Baseline paths use the same draws without the expense. Report nearest-rank percentiles 10, 50 and 90. Goal success means ending balance at or above target. Exclude taxes, inflation and fees. These are illustrations without predictive calibration.

## Reproducibility and replay

Each snapshot includes branch, period/step, outstanding obligations, pending choices, reservations, ledger cursor, state revision, seed and PRNG algorithm/state, engine, rules and dataset identifiers. Record stable input ordering. Enforce both effective-time and availability-time cutoffs for news, fundamentals and corrected prices. Pin point-in-time corporate actions and delisting history. Dataset licensing and completeness require review.

Fork at the selected decision's prior checkpoint. Reuse pinned inputs and event-specific random streams for comparable outcomes. Record alternate choices on the new branch. The original timeline is append-only. Verify resume and repeated playback reach the same journal and state digest. A changed rule version starts a separately identified experiment.
