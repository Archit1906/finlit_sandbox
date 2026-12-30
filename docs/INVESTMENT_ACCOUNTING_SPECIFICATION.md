# Investment accounting specification

## Scope and identity

The approved policy is fixture-only initialization with no new life engine. ledger-inr-v1 accepts no new units. Investment cash is the existing INR investment_cash ledger account. The table has no cash balance. Current life sessions expose neither a balance nor a valuation for an unsupported account. Empty fixture positions are distinct from missing market values. No profile wallet, medical run, parent branch or independent stock account can supply cash or positions.

0011_investments adds a unique reference index to simulation_sessions. An immutable account is unique by book and by simulation. A composite foreign key binds simulation UUID (also the timeline), user, owner workspace digest and book. A trigger verifies the pinned engine. The only allowed rules are investment-fixture-v1, catalogue-v1 and fifo-v1. Only isolated tests insert these rows. A branch has a new book and timeline. There is no automatic inheritance or initialization.

Entries have a unique per-account request UUID, a unique reference to an existing book and ledger revision, an effective date, typed event, amount or quantity and optional same-account reference to a hold or claim. Replay rejects out-of-order effects, wrong ownership, changed retries, wrong legs and inconsistent totals. The account and its entries are append-only. Positions, lots, holds, pending claims and realized amounts derive from the event stream. No separate writable position or cash total exists. The repository is read-only, with no public or internal production order handler.

## Proposed journal interface exercised under fixtures

| Event | Debit | Credit | Control |
|---|---|---|---|
| Fund or withdraw | Investment cash or bank | Bank or investment cash | Same book, sufficient free INR |
| Cash hold | Investment reserved | Investment cash | Full release reverses the same hold |
| Acquisition | Venue INR and available units | Reserved INR and venue units | Consume matching hold and create a lot |
| Unit hold | Reserved units | Available units | Full release restores availability |
| Disposal | Settlement claim and venue units | Venue INR and reserved units | Consume exact hold, remove FIFO basis |
| Settlement | Investment cash | Settlement claim | Match claim once |
| Fee | Fee | Investment cash | Explicit expense separate from basis |
| Investment income | Investment cash | Investment income | Separate from salary |

Each commodity balances independently. Acquisition is an exchange, with no living expense. An unsettled claim is unavailable for spending. Include each asset once in any future valuation, including reserved quantities in total units, and replace claims with cash at settlement. This interface generates proposed legs in memory only. It cannot post to the existing ledger. The test projection starts from explicit fixture cash. Any later writer must combine checkpoint locking, idempotency, reservations, ledger and receipt in a single PostgreSQL transaction and reconcile to the complete life ledger at each step.

## Precision and FIFO

Positive INR strings below 10¹⁸ use up to two places. Stock, ETF, deposit contract and bond denomination counts are whole. Fund units and gold grams allow three decimal places. No silent quantity rounding. Weighted average compresses acquisition history into one pooled basis. Approved FIFO keeps a trace from each disposal to the oldest remaining acquisition and preserves its actual date, units and basis. Standalone stock accounting is unchanged.

On a partial lot, allocate remaining basis times consumed quantity divided by remaining units, half-even to paise. Exhaustion takes the entire remaining basis. Cash proceeds less allocated basis is the fixture realized result. Fees are separate. The reference test buys 0.002 units for ₹10.01 then 0.001 for ₹4.00. Selling 0.001 for ₹7 consumes ₹5.00 of cost, leaves ₹9.01 total and recognizes ₹2.00. Selling the last 0.002 for ₹8 clears all cost and realizes −₹1.01. The net realized result is ₹0.99. Position and settlement analytics remain unavailable to users.

## Activation gates

Production needs a new compatible engine, approved activation and funding policy, new ledger commodity registry and postings, venue calendars, price and fill evidence, actual settlement timing, fee and entitlement policies and branch rules. Fixture holds and settlements are all-or-nothing. No price multiplied by a position, portfolio performance or health diversification evidence is produced here.
