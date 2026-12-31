# Portfolio valuation at a verified revision

## Accounting boundary

An activated v8 account starts empty. All amounts are simulated INR. Replay the authenticated session and journal through the requested checkpoint using the pinned catalogue and fictional-inr-v1. Use the earlier of current simulated date and final included day at midnight IST. Never substitute a live quote. The observation must match the instrument, dataset, checksum and last scheduled effective and publication times, both at or before cutoff. A closed day can carry the previous scheduled observation. Missing or stale expected evidence leaves that position unpriced.

- Total units include free and held units once. Value each instrument at units times price, rounded half-even to paise. Remaining cost sums its open FIFO lots.
- Holding unrealized result equals mark less remaining cost. Holding return is 100 times that difference divided by remaining cost. Zero cost or unavailable price means no percentage.
- Realized result sums disposal proceeds less released FIFO cost. Separate fees and investment income affect net result once. Current execution charges zero and generates no distributions.
- Account value sums marked positions, available cash, reserved cash and outstanding settlement claims. Redemption replaces units with a claim, then the claim with cash. Internal purchases and disposals never count as contributions.
- Net result equals value plus cumulative withdrawals less funding. Require equality with realized plus unrealized plus investment income less separately posted fees. Reject inconsistent evidence.
- Allocation is 100 times each exposure divided by complete positive account value. Instrument shares subdivide classes. Cash, reservations and claims are distinct exposures. Display percentages round independently to two decimals.
- Incomplete coverage returns supported subtotal, missing IDs and null total, net result, aggregate unrealized and weights. Preserve available individual marks and costs. Integrated net worth is also unavailable until all holdings are priced. Household-only budgets exclude these balances. No diversification scoring.

## Read API

Under /api/v1/account/simulations/{id}, GET portfolio?revision=N includes the current mark and lot detail. GET performance?revision=N&before=B&limit=12 returns items in ascending revision order within the newest page and a more flag. Pass the first revision as exclusive B for older pages. Limit 1–36. N is the expected current revision. A changed session requires a refresh. Capture each active checkpoint during replay, including same-day changes in journal order. Each mark has its own cursor, cutoff, cumulative flows, holdings, basis, results and allocation. Historical lists omit lot detail. No invented daily samples. Paging bounds mark generation while verification still traverses history.

## Deferred percentage interface

Design only. No endpoint or annual performance claim. ReturnRequest carries method, opening and closing verified marks, simulated instants, ordered external flows with cursor and immediate pre/post marks. ReturnResult carries method, nullable percent and unavailable reason. Use start-exclusive and end-inclusive flows in journal order. Let A and B be opening and closing value, D deposits and W withdrawals as positive totals. Use elapsed simulated days on ACT/365. Round only final percentages half-even to two places.

| Method | Proposed percentage and eligibility |
| --- | --- |
| Absolute | 100 × (B + W − A − D) / (A + D), requiring positive supplied capital. No timing adjustment. |
| Annualized | 100 × ((B / A)^(365 / days) − 1) for positive A, nonnegative B, positive days and no intervening flows. |
| XIRR | 100 × unique r greater than −1 satisfying sum of investor cash flows discounted by (1 + r)^(elapsed days / 365) equals zero. Opening and deposits negative, withdrawals and terminal value positive. Require both signs on distinct dates, positive span and verified unique convergence. |
| Time weighted | Split immediately before each flow and restart immediately after it. Multiply each interval's ending value divided by starting value, subtract one and multiply by 100. Require every boundary mark and positive starting denominators. |

Return unavailable for missing or inconsistent evidence, mixed scope, invalid time order, unsupported method conditions or undefined denominator. Never infer flows from market price changes.
