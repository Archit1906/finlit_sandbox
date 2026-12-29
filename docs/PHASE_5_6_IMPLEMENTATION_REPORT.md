# Phase 5.6 debt management

Baseline 0f67d38 passed 121 backend tests, 10 frontend tests, pip check and inventory verification. Saved a funded v5 fixture before changing code. Schema 0010_simulations supports versioned contracts and ledger postings without DDL.

V6 adds confirmed loan creation, opening assignment, cards, purchases, prepayments, automatic servicing by authorization, monthly statements and educational warnings. The workspace shows a server-calculated hypothetical amortization table before committing a loan. Current activity is in detail and closed-period activity is in statement history. See [rules](SIMULATION_RULES.md) and [architecture](TECHNICAL_ARCHITECTURE.md).

| Numerical case | Observed INR |
| --- | --- |
| Borrow 100,000 from 50,000 opening | 150,000 bank, 100,000 principal, 50,000 net worth |
| Repay 10,000 | 140,000 bank, 90,000 principal, 50,000 net worth |
| Assign opening 120,000 at 12% | 1,200 interest after one full period. Paying it preserved net worth and the next period accrued 1,200 |
| Card purchase 10,000 | Bank 50,000, card principal 10,000 and net worth 40,000 |

PostgreSQL pytest passed 126 cases, including debt precision, shortfalls, over-limit cards, partial periods and concurrency. The five targeted debt tests passed again with stable activity sequence IDs. An initial lint failure led to native section semantics and stable keys. Lint, typecheck, format:check and 10 frontend tests then passed. Production and browser verification is combined with Phase 5.7.

Educational simplifications include one billing cycle per simulation period, no grace-period modeling beyond the first purchase cycle, no late fees, no capitalization and no credit approval. Contract terms and automatic authorization are set at creation. Up to 32 contracts including closed accounts. No credit score or strategy engine.
