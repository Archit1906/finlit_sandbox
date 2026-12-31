# Simulation rules for review

## Phase 6 closeout

The [final audit](PHASE_6_FINAL_AUDIT.md) records coverage and exclusions. All v9 monthly due dates use the approved UUID tie-breaker. There is no new fee, funding, health or valuation rule in 6.9.

## Phase 6.7

[Approved monthly integration](MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md) applies to v9 only. Keep manual processing on v8.

## Phase 6.6 valuation

Use [verified checkpoint marks](PORTFOLIO_VALUATION_SPECIFICATION.md) for active v8 accounts. An incomplete mark cannot produce a complete account total or life net worth. Market appreciation never funds purchases. No health weights change.

## Phase 6.5 monthly plans

[Approved manual SIP policy](SIP_ENGINE_SPECIFICATION.md) covers funding, timing, failure and pause rules.

## Phase 6.4 investing

[Approved execution policy](INVESTMENT_EXECUTION_SPECIFICATION.md) pins the synthetic data, immediate settlement, zero fees, FIFO and confirmed cash restrictions for new v8 books.

## Phase 6.3 fixture accounting

[Investment accounting](INVESTMENT_ACCOUNTING_SPECIFICATION.md) defines approved FIFO, paise residual handling and reserved-unit conservation. These rules run on controlled fixtures only. No change to live engine versions, medical or practice journals, integrated-health-v1 or portfolio valuation.

## Phase 6.2 synthetic references

[Approved calendar and price conventions](MARKET_DATA_ENGINE_SPECIFICATION.md) are display-only. No change to simulation state, life RNG, health evidence, ledger or independent practice.

## Phase 6.1 fictional instrument terms

catalogue-v1 is synthetic educational metadata only. Stock and ETF increments are one share or unit. A fund unit and gold gram permit a proposed 0.001 step. The fund describes SIP and lump sum with a ₹500 minimum. A single ₹1,000 minimum deposit illustrates 6% simple annual interest over 12 months. A ₹1,000 face-value bond illustrates a 7% annual coupon and 36 months. These are fictional contract examples. No accrual, maturity, sale, settlement or price exists. Where a minimum would depend on a quote it is unspecified. The ledger does not recognize SIM- symbols.

Risk labels reflect the primary exposure by class. Stocks illustrate one company, funds a pooled basket, ETFs tracking divergence, deposits term restrictions, bonds issuer payment risk and gold a single commodity price. They imply no ranking, probability, rating or recommendation. integrated-health-v1 still leaves diversification unassessed.

## Phase 5.11 reconciliation evidence

[Controlled reconciliation](PHASE_5_FINAL_AUDIT.md#financial-integrity) verifies that explicit borrowing and principal repayment change bank and debt equally. Manual activity leaves earlier statements and their health assessments at the original closing revision. No changes to rates, weights, schedules, event draws or scoring rules.

## Phase 5.9 integrated-health-v1

The medical health-v1 formula remains separate. Recompute the integrated series only from fully reconciled non-branch v3–v7 monthly closes. There is no score at initialization, on a manual action or while a period is pending. Each close uses only its own and earlier evidence.

| Component | Weight | Verified rule |
| --- | ---: | --- |
| Liquidity | 25 | Available bank plus emergency cash divided by full-month essentials, capped at one. Use the period index and per-line rounding. Include active fixed and indexed essential bills with included amounts deducted once from baseline. Exclude event charges, holds and other savings. Zero denominator is unassessed. |
| Debt management | 20 | Clamp one minus (recognized principal plus accrued interest) divided by settled assets to [0, 1]. Debt-free earns one for this measure even without assets. Debt with zero assets earns zero for this measure. If required payments exist, average burden with cumulative payment compliance. |
| Savings discipline | 20 | Automatic deposits this period divided by eligible requests, capped at one. Use actual days over anchored days, applying each target cap immediately before automatic funding. Include emergency, active goals and general savings. Exclude manual deposits from the numerator. Zero requests are unassessed. Limited cash and blocked deposits leave the denominator intact. |
| Investment diversification | 15 | Unassessed. Independent practice holdings are excluded. |
| Crisis resilience | 10 | Average all negative events recorded by this close. For a payable shock, average fraction paid and the binary Recovered milestone. Income interruptions use only the milestone. No credit from quiet periods or refunds alone. No negative evidence means unassessed. |
| Fraud awareness | 10 | Unassessed. Unrelated attempts are excluded. |

Contract statements add only new required rupees to cumulative dues. Subtract the verified remaining dues once to get satisfied rupees. This credits later catch-up and excludes extra principal prepayments from compliance. No dues means burden only. Outstanding event bills remain cash-basis obligations, separate from recognized debt.

Use Decimal precision 64 for aggregation. Divide unrounded earned points by assessed weight and multiply by 100. Round the final result half-even to hundredths. Display component points independently to hundredths. Coverage is the sum of assessed weights, limited below 50%. With no assessed evidence return null score and classification. Apply Strong at 80 or above, Stable at 60, Vulnerable at 40 and Critical below 40. Example 57 of 75 gives 76.00 and 75% coverage. Comparisons require matching components and versions. This is an educational indicator only.

## Phase 5.7 recovery-v1

V7 verifies the opening checkpoint and calendar, pays eligible income, then essential arrears and charges including recurring bills, debt interest and authorized installments, then affordable optional charges. Each expense stays in its original class. Events precede scheduled savings, budget comparison, recovery evaluation, reconciliation and close.

events-v1 consumes one PCG64 word per period from the saved state. Take floor(word × 20 / 2⁶⁴). Slots 0–11 are quiet. Each other slot has a fictional 5% weight. No redraw on ineligibility, preview or retry.

| Slot | Scenario | Effect in virtual INR |
| --- | --- | --- |
| 12 | Medical | 35,000 |
| 13 | Vehicle | 20,000 |
| 14 | Housing | 15,000 |
| 15 | Family | 8,000 |
| 16 | Technology | 12,000 |
| 17 | Education | 6,000 |
| 18 | Income interruption | Next period only, pay 75% of base with ordinary proration. Quiet if already reduced, zero base or no next period |
| 19 | Refund | Add 3,000 to cash and surplus, separate from earned income |

Slots 12–17 require confirmation. Pay up to the cost from one chosen positive source, defer the bill, or explicitly borrow the full cost if a contract slot is available. A reserve or earmark release posts to bank first. Borrowing uses 12% nominal over 12 months with automatic installments starting next period. Event costs reduce eligible surplus even when financed. Unpaid amounts enter the essential queue once and block scheduled deposits. Cash-basis obligations remain separate from principal and interest.

At close, reconcile payments by event source. Report unpaid bills first, then outstanding linked borrowing. Immediate settlement alone does not establish recovery. Restore emergency cash to the pre-release level, clear required dues and linked debt, and reach a later quiet or refund period without an income cut and with nonnegative cash flow after debt payments. Freeze the first qualifying milestone. An interruption records the actual lost income in its affected period. Recovery is educational and has no score.

## Phase 5.6 debt-v1

For v6 onward, opening debt stays unscheduled at zero accrual until explicitly assigned. Assignment partitions principal without cash. Borrowing creates available INR and equal principal. Manual commands require confirmation and a running or paused session. Apply payments to interest before principal and clear oldest scheduled claims first. Amounts already due are never added to liabilities again.

Enter fictional nominal annual percentages 0–100. Use the outstanding principal after manual payments. Accrue once per period at annual percent divided by 1200, multiplied by actual days over full anchored days. Round half-even to paise. Never compound interest. No new installment or minimum on a clipped final period. Earlier dues remain payable. No penalties, capitalization, cash advances or automatic borrowing.

For 1–600 months and monthly rate r, EMI is principal times r divided by (1 minus (1+r) raised to negative tenure). At zero rate divide by tenure. Keep EMI after prepayment and reduce projected tenure where possible. Final dues cover remaining principal and accrued interest less existing claims. Projected rows assume full on-time payments.

Card purchases debit credit expense and credit principal without moving cash. A statement closes each simulated period. Charge only prior-statement principal still carried after manual repayments. Current purchases enter the next interest base. Each full close adds a minimum of the greater of the configured floor or percentage of total outstanding (defaults ₹500 and 5%), capped at the amount not already due. Available credit excludes unpaid interest. Block purchases above capacity. Warn at 75% utilization, over-limit balances, unpaid requirements, rising interest and two consecutive shortfalls. All are illustrative.

After essentials, accrue interest and service authorized dues by oldest period then contract UUID. Allow partial payment. Unpaid required dues block discretionary spending and scheduled savings. Manual payments already affect opening cash. Net operating surplus excludes financing. Savings capacity also deducts manual and scheduled payments. Net worth subtracts principal and interest payable once.

## Phase 5.5 virtual savings

The v5 timeline keeps the v3 expense order and v4 nominal budget. Start with zero earmarks and zero emergency cash, even when a profile has hypothetical savings goals. Profile starting capital remains bank cash. Select an explicit emergency target or multiply the frozen essential assumption by a chosen number of months. This planning input is illustrative. No interest, rewards or crisis withdrawals.

Operating surplus is net income less cash expenses, including payments against earlier obligations. If essentials remain unpaid, scheduled funding is zero. Otherwise limit funding to the lesser of positive operating surplus and spendable bank cash. Prorate each request separately, half-even to paise. Fill emergency first, then active goals by ascending priority number and ascending stable UUID, then optional general savings. Each may receive a partial amount. Never exceed remaining target capacity. Retain the rest in the bank.

Confirmed manual transfers in running or paused sessions use available cash, including earlier savings in the bank. Unpaid essentials block deposits. Withdrawals may return only the selected bucket's balance to bank. Held cash cannot fund deposits. Deposits count toward their mapped transfer plan in the upcoming period, alongside scheduled contributions. Withdrawals are shown separately. Manual movements already affect period opening cash. Closing bank equals opening bank plus operating surplus less scheduled transfers. A transfer never changes income, expense or total assets.

Total savings equals unallocated savings plus all goal balances. Emergency reserves use a separate account. Settled cash equals available bank plus held INR, savings and emergency cash. Baseline net worth adds signed opening principal to settled cash. Unpaid essential bills are separate from net worth. No loan repayment is implied by funding a debt goal.

A goal is complete at its exact target and retains its funds. A withdrawal from a completed goal reactivates it. Paused goals accept manual movements but skip scheduling. Empty goals may be archived and then remain read-only. A simulated date later than an unfunded active or paused goal's deadline marks it overdue without charging fees. Changing a target below its funded amount is rejected.

## Phase 5.4 nominal budgets

Prorate each allocation once with the same day counts and half-even rule as income. The planned operating result is income less planned expenses. Subtract planned transfers to obtain unallocated income. Negative means overallocated. Paid expenses map first to a specific recurring or baseline source, then its spending class, otherwise unbudgeted. Count each payment once including settlement of old dues. Report old and current payments separately. A row's remainder is plan less paid. Overspend is the positive excess. Utilization is paid divided by plan times 100, rounded half-even to two places, or null for zero plan. Never roll forward, index, reserve or enforce a budget.

## Phase 5.3 baseline monthly cash flow

For new v3 sessions, use the Phase 5.1 calendar and fictional 4.00% assumption below. Period p uses the pinned multiplier raised to p−1, with no intermediate money rounding. Use a 23,000-digit Decimal context for the index and proration to cover the supported horizon. Store the index, dates, numerator and denominator. Income is nominal. Deduct each active included nominal amount from its class before applying inflation. Index the residual and each eligible bill separately. Fixed bills only prorate. Round each final charge half-even to paise. Independent line rounding can differ by a paise from rounding a combined amount.

One-based schedules include both effective endpoints. An omitted end means the last period. Inactive and expired items allocate nothing. Additional expenses require explicit confirmation. Reject over-allocation in any overlapping period. Freeze classification and schedule at start. A corrected setup after start requires a new session.

Only available primary INR can be spent. After income, process essentials in due-period and stable ID order, including prior unpaid amounts at face value. Pay what is available. Keep each remainder with its original due period and source. Then pay each affordable discretionary item in stable order and skip unaffordable items in full. Never finance a shortfall. Recurring payments are a subset of the two classes. Only paid amounts post. Scheduled totals include new charges once. Cumulative scheduled equals paid plus skipped plus remaining obligations. Surplus or deficit equals received income less cash paid. Closing available equals opening available plus that result.

Outstanding essentials are disclosed separately, excluded from ledger net worth and never added to loan principal. No debt service, interest, penalties, tax, salary changes, investment, savings or budget automation. The final checkpoint retains residual obligations.

## Phase 5.2 net income

Credit the single frozen profile income before payments. Multiply by actual days and divide by the full anchored interval, rounding once to paise half-even. Neither classification nor inflation changes income. Zero income has no journal entry.

## Phase 5.1 calendar and inflation

Historical Phase 5.1 sessions pin life-session-v2, calendar-v1, checkpoint-v2, anniversary-v1 and effective-annual-v1. The ISO start date and the immutable profile's 1–36,500 days define a half-open interval. The exclusive end is start plus duration in Gregorian days. Reject invalid or overflowing dates. Boundary n uses the original day in month n, clamped to that month's last day. Never advance from a previously clamped day. Clip the last period at the exclusive end and count any positive remainder as one period. An exact anniversary adds no extra period.

For example, 60 days from 31 January 2024 ends on 31 March after boundaries on 29 February and 31 March. The same duration starting 31 January 2023 reaches 28 February, 31 March and a final one-day period ending 1 April. No monthly monetary proration is defined.

The stored period counts fully closed intervals from zero. Current period is one-based while time remains. Current date is the last closed boundary or the start. Progress is 100 times closed periods divided by total periods, rounded half-even to two percentage decimals. At the exclusive end progress is 100.00%, remaining periods are zero and both current period and next boundary are absent. A version 2 completion before this boundary fails. Only the pure internal preview can calculate a proposed next clock. Paused, unresolved, created, ready, completed and archived states cannot preview a step. Lifecycle events never close periods. There is no public advance operation for v2.

The approved fictional effective annual rate is 4.00 percent. Compute (1 + 4.00 / 100) raised to (1 / 12) in an isolated 60-digit Decimal context. Round the multiplier once to 18 decimal places using half-even rounding, yielding 1.003273739782198864. The corresponding fractional rate is that multiplier minus one. Future INR postings must use the ledger's half-even paise rule. No inflation, salary, expense, savings, debt, event or score changes occur here. Changes to assumptions or rounding require another pinned rule version.

## Phase 4.8 scope

Financial profiles have no difficulty control. Retired metadata has no effect on calculations. The independent stock simulator, health scoring, risk analysis, decision comparisons and strategy benchmarks remain in scope. The seven current fraud exercises count only active question IDs. No existing attempts are rewritten. Simulation random state remains pinned for reproducibility.

## Phase 4.7 verified boundaries

The audit changed read efficiency only. A history page limit never shortens financial verification. Every displayed wallet page must reconcile even when an inconsistent posting falls outside that page. Session opening values still come from a frozen profile in a separate book. Switching workspaces changes visibility only. Independent practice equity, hypothetical projections and wallet balances must never be added together. No new financial assumptions or monthly processing were introduced.

## Phase 4.5 lifecycle and checkpoints

Financial life sessions pin the selected saved profile version. Opening savings and liabilities use the same paired entries as wallet initialization in a separate book. Each scenario is independent. No wallet funds move. The profile supplies duration in days. The chosen calendar date remains fixed at period zero. No income, interest, expense, time advance or random draw is generated here.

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

Ledger-inr-v1 uses signed debit-positive entries. Each commodity balances independently within one book. Virtual INR and prices have at most two places, stocks use whole shares. Historical crypto journals retain up to eight places. Supply unsigned fixed-point strings for positive command amounts. Reject extra places, nonfinite numbers and magnitudes at or above 10^18 for native amounts, prices and balances. Multiply exactly and round the trade total once to paise, half-even. Reject fills rounding to zero. Legacy rules and limits stay pinned.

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

Validate ownership, account context, allowed market session, symbol, quantity increment, available funds or units and order type. Reserve funds/units before acknowledging acceptance. At each permitted execution point, select only information available then. Atomically write fills, fee postings, position changes and remaining reservation. Partial fills consume only their covered reservation. Release unused holds on cancellation, rejection or final settlement. Equity uses its exchange calendar. Historical candles cannot justify unknown intrabar ordering. Fill prices, slippage, liquidity, fees, settlement delays, holidays, corporate actions and handling of ambiguous candles remain open by instrument and dataset.

## Debt, inflation and events

Version principal, rate type, term, installment dates and payment allocation. Accrue using the contract's stated period and day-count basis. Separate principal, accrued interest, fees and payments in the schedule and journal. Verify final residual and zero-rate behavior before shipping. Compounding convention, minimum dues, penalties, grace periods and tax treatment are unresolved.

Record nominal values and the base/current price-index versions used for real values. Apply category inflation only where supported. Avoid counting inflation twice when using historical nominal prices. External index selection and publication lag remain open. The fictional session assumption follows Phase 5.1. Evaluate event eligibility against the current state. Persist options, known immediate impacts and chosen action. Event probabilities, chain rules, insurance coverage and score weights require versioned approval.

## F9 health model

Health-v1 uses weights of 25 for liquidity, 20 for debt management, 20 for savings discipline, 15 for diversification, 10 for crisis resilience and 10 for fraud awareness. Liquidity is cash divided by ₹40,000 capped at one. Debt uses the nonnegative debt-free fraction of gross assets. With zero assets, outstanding debt earns zero and a zero balance on both sides leaves this measure unscored. After payment, resilience measures the share paid without borrowing. Medical-v1 has no savings history, holdings breakdown or fraud exercises. Omit those weights from the denominator. Display earned points divided by assessed weight on a 100-point scale alongside actual coverage. Display rounding uses half-even to two places.

## Reproducibility and replay

Each snapshot includes branch, period/step, outstanding obligations, pending choices, reservations, ledger cursor, state revision, seed and PRNG algorithm/state, engine, rules and dataset identifiers. Record stable input ordering. Enforce both effective-time and availability-time cutoffs for news, fundamentals and corrected prices. Pin point-in-time corporate actions and delisting history. Dataset licensing and completeness require review.

Fork at the selected decision's prior checkpoint. Reuse pinned inputs and event-specific random streams for comparable outcomes. Record alternate choices on the new branch. The original timeline is append-only. Verify resume and repeated playback reach the same journal and state digest. A changed rule version starts a separately identified experiment.
