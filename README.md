# FinLit Sandbox

A financial education platform for simulated Indian household finances and paper trading. The guest workspace includes planning, a seven-day life exercise, synthetic stock practice, decision replay, a local mentor and a learning academy. See [implementation status](docs/IMPLEMENTATION_STATUS.md) for tested scope and limitations.

## Market data and portfolio status

Back up the database and run `backend\.venv\Scripts\alembic -c backend/alembic.ini upgrade head` through 0013_automatic from the project root. Launch with start.bat.

1. Sign in and save a financial profile. Open **Saved Simulations → Create a life session**.
2. Check **Enable virtual investments**. Check **Automatic monthly SIPs · v9** for automatic processing or leave it unchecked for manual v8. Older sessions retain their original rules.
3. Prepare and start the session. Open **Life portfolio**, confirm activation and fund from the virtual bank.
4. Open **Marketplace** to compare fictional instruments or **Life portfolio** to place orders, set up SIM-GROVE monthly plans and review holdings, analytics and the journal.
5. Advance one period at a time. Resolve required events before automatic contributions can post. v9 uses the due-date NAV and records acquisitions at close. v8 requires individual confirmation before completion. Only investment cash is used. Skipped or failed dates are never automatically retried.

See [monthly processing](docs/MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md), [dashboard](docs/INVESTMENT_DASHBOARD_SPECIFICATION.md) and [Phase 6 audit](docs/PHASE_6_FINAL_AUDIT.md).

**Marketplace → View synthetic data** shows fictional references. Eligible trades and marks use only published observations. No brokerage credentials are needed. See [execution](docs/INVESTMENT_EXECUTION_SPECIFICATION.md), [SIPs](docs/SIP_ENGINE_SPECIFICATION.md) and [valuation](docs/PORTFOLIO_VALUATION_SPECIFICATION.md).

## Investment marketplace

Sign in and open a life session under [Saved Simulations](http://127.0.0.1:3000/saved-simulations). Choose **Marketplace**. Filter by asset class or search for a symbol such as SIM-GROVE. Expand a row to inspect fictional terms. Select **Compare** on two instruments, including across filters. Closing the panel or switching sessions clears comparison. No funding, trading or external provider setup is involved. See the [catalogue report](docs/PHASE_6_1_IMPLEMENTATION_REPORT.md).

## Simulation control centre

Open [Saved Simulations](http://127.0.0.1:3000/saved-simulations) after signing in and select **Open session**. The overview identifies the frozen profile, simulation clock and current revision. Use the section buttons to review statements, transfers, debt, events and signed journal entries. Confirm a month only after checking the preview. If a request is interrupted, wait for the verified reload or reopen the session before acting again. Completed runs retain their final summary. The separate profile wallet and stock practice balances stay outside this view.

See the [Phase 5 audit](docs/PHASE_5_FINAL_AUDIT.md) for local verification and deployment limits.

## Decision Timeline and Financial Health

Sign in, open [Saved Simulations](http://127.0.0.1:3000/saved-simulations) and open an account session. Expand **Decision Timeline** to filter activity by period or category. Open a resolved choice to inspect original options, immediate effects and ledger postings. **Financial Health** shows the latest reconciled monthly score and earlier results. Use **View period activity** to check supporting transactions. Unfinished periods do not produce scores. Older sessions may lack evidence.

[Timeline report](docs/PHASE_5_8_IMPLEMENTATION_REPORT.md) · [Health report](docs/PHASE_5_9_IMPLEMENTATION_REPORT.md) · [Scoring rules](docs/SIMULATION_RULES.md)

## Virtual loans and life events

In [Saved Simulations](http://127.0.0.1:3000/saved-simulations), create a session from a saved profile. Select **Enable dynamic life events** for the new v7 scenario, or leave it clear for v6 debt practice. Prepare and start the session. Open **Loans and credit cards** to preview installments, assign existing debt or confirm a new virtual transaction.

Use **Review next month** to inspect a fixed draw. If the month pauses, reopen that session to review the same options and confirm one. Recording the unpaid bill requires no loan. Review the last saved month or statement history for consequences and recovery. All rates, probabilities and funds are fictional. [Evidence and limitations](docs/PHASE_5_7_IMPLEMENTATION_REPORT.md).

## Simulation budgets and savings

Sign in, open [Saved Simulations](http://127.0.0.1:3000/saved-simulations) and create a life session with a saved profile. Existing sessions stay on their original engine. New sessions use the current budget and savings model.

1. Under **Budget planner**, name an allocation, choose Expense or Transfer and map it to a bill, class, baseline or savings bucket. Saved profile allocations start unmapped. The plan never authorizes a cash movement.
2. Open **Savings and goals**. Set the emergency target and monthly requests, including optional general savings. Save each goal with its priority. Only these schedules authorize recurring deposits from surplus. Leave requests at zero for manual funding only.
3. Prepare and start. Review the next month and expand **Budget versus actual**. Confirming the month stores the statement. Expand income and expense history for previous periods.
4. While running or paused, use **Transfer virtual cash** for a confirmed deposit or withdrawal. Review **Savings history**. Withdraw the entire balance before archiving a goal. No transfers can be made after simulation completion.

The profile planner and wallet remain independent. No new environment variables or schema upgrade are needed on 0010_simulations. See the [budget report](docs/PHASE_5_4_IMPLEMENTATION_REPORT.md) and [savings report](docs/PHASE_5_5_IMPLEMENTATION_REPORT.md).

## Simulation clock

See the [Phase 5 baseline](docs/PHASE_5_BASELINE_AUDIT.md) and [clock report](docs/PHASE_5_1_IMPLEMENTATION_REPORT.md). In [Saved Simulations](http://127.0.0.1:3000/saved-simulations), sign in and open a financial life session. New sessions show the verified calendar, next boundary, completed and remaining periods, and an illustrative annual assumption. Older sessions retain their lifecycle-only view. Start, pause and resume change status without moving time. For new sessions, open **Income and recurring expense setup** before starting. Save any bills individually. Included bills allocate part of the frozen essential or discretionary base. Confirm additional charges separately. After **Prepare session** and **Start session**, choose **Review next month**, inspect the preview and select **Advance Month** then **Confirm month**. Review posted statements under **Income and expense history**. Legacy saves retain their controls. Create a new session from an available saved profile to use the [baseline monthly model](docs/PHASE_5_3_IMPLEMENTATION_REPORT.md).

## Active scope

Phase 4.8 retains 90 features in 12 modules. See the [scope report](docs/PHASE_4_8_IMPLEMENTATION_REPORT.md) and [retired IDs](docs/PHASE_4_8_MANIFEST.md). Original planning documents and earlier reports are historical. No new migration is required beyond 0010_simulations. Existing profiles, guest records, balances and simulations stay in place.

## Phase 4 verification

See the [implementation report](docs/PHASE_4_IMPLEMENTATION_REPORT.md) for the release decision, test environments, performance measurements and remaining provider checks. The application uses revision `0010_simulations`. The audit adds no migration or environment setting to the running app.

For a migration rehearsal only, use a separate disposable PostgreSQL 17 cluster on a non-default loopback port. Set `FINLIT_TEST_DATABASE_URL` to its SQLAlchemy psycopg URL with a maintenance database and a local role allowed to create databases. Put PostgreSQL 17 tools on PATH. From the repository root run `backend/.venv/Scripts/python scripts/audit_migrations.py`. This requires Git history through `eb429a3`. The script creates three randomly named databases and removes only those it created. Never point tests at a working database.

## Repository

```text
.
├── AGENTS.md, README.md, .env.example, .gitignore
├── docs/
│   ├── PROJECT_OVERVIEW.pdf, PROJECT_ANALYSIS.docx, COMPLETE_FEATURE_LIST.docx
│   ├── UI_UX_SPECIFICATION.md, TECHNICAL_ARCHITECTURE.md
│   └── DATABASE_SCHEMA.md, SIMULATION_RULES.md, IMPLEMENTATION_STATUS.md
├── frontend/
│   ├── src/{app,features}, src/components/{ui,layout,financial,charts}
│   ├── src/{hooks,lib,services,stores,types,styles,mocks}
│   └── e2e/ and frontend tool configuration
├── backend/
│   ├── app/{api,core,models,schemas,engines,services,repositories,utilities}
│   ├── migrations/versions, tests/
│   └── alembic.ini, pytest.ini, requirements.in, requirements.txt
├── data/{stocks,economic,scenarios}
└── scripts/check_inventory.py
```

Use the workspace directory as the repository root. The four supplied documents are retained. The overview describes the initial concept. The feature list and V2.0 UI specification expand it to include dedicated market simulators and account isolation. Example portfolios, loan rates, providers and score weights are illustrative. See [implementation status](docs/IMPLEMENTATION_STATUS.md) for the full inventory.

## Daily startup on Windows

After the one-time setup below, double-click [start.bat](start.bat) in the project folder. Keep the FinLit console open while you work. Your default browser opens [FinLit Sandbox](http://127.0.0.1:3000) after the database and both servers respond. A second launch reuses healthy servers. You can create a desktop shortcut to the batch file. Keep the file itself in the repository.

Press **Ctrl+C** in the original console to stop the services it launched. Confirm with **Y** if Windows asks. Independently started servers stay running. To start without a browser, run `.\start.bat --no-browser` in PowerShell.

PostgreSQL should start automatically with Windows. If it stays stopped, open `services.msc` and start PostgreSQL. The launcher checks your configured database and migration version without editing the database. It uses ports 3000 and 8000 and leaves unrelated listeners alone. Check the console if startup fails.

The launcher builds the production frontend on first use or after frontend input changes. Restart it after code changes. For live editing, use the two manual commands below instead.

## Local setup on Windows

Use Node 24 LTS, npm and Python 3.11. Run these commands from the repository root on first setup. The example configuration supports local liveness without database credentials.

```powershell
Copy-Item .env.example .env
Copy-Item frontend/.env.example frontend/.env.local
npm.cmd --prefix frontend ci
py -3.11 -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
```

For the Life Simulator, set FINLIT_DATABASE_URL in the ignored root .env to a dedicated PostgreSQL database, then run `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head`. Start each service from the root in a separate terminal.

```powershell
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

```powershell
npm.cmd --prefix frontend run dev
```

Open [FinLit Sandbox](http://127.0.0.1:3000) to compare the three payment choices. Choose **Start practising** to set up a fictional profile. Visit [Profiles](http://127.0.0.1:3000/login) to inspect saved choices, open the dashboard or practice markets, or delete a profile. Anyone with access to this browser can open local profiles.

## Optional account sign-in

Guest mode works without external providers. Existing installations need `npm.cmd --prefix frontend ci` and `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head` before restarting both services. Keep the existing environment files. See [Auth.js setup and verification](docs/AUTHENTICATION_DECISION.md#setup) for Google, Resend, database permissions and the two server configurations. The [account page](http://127.0.0.1:3000/account) controls sign-out, separate workspace claims and unverified financial drafts. Use the same sign-in method each time.

The [foundation verification page](http://127.0.0.1:3000/foundation) links to [API liveness](http://127.0.0.1:8000/api/v1/health). Development OpenAPI is available at [interactive docs](http://127.0.0.1:8000/docs).

## Connected accounts and dashboards

Phase 4.6 uses schema `0010_simulations` and the existing environment files. Restart both services after updating. Open [Financial Profile](http://127.0.0.1:3000/profile) to select a saved profile and open its virtual wallet. The [Dashboard](http://127.0.0.1:3000/dashboard) shows verified balances and the five most recent wallet entries. A profile without a wallet still supports planning. Profile edits, planned transfers and goals do not fund the wallet.

Use [Account](http://127.0.0.1:3000/account) to claim guest records and select a workspace. Life, learning and independent practice have separate selections. To inspect market accounting, open History on the stock desk and expand the verified practice journal. Practice equity never enters the life dashboard. Monthly processing uses a separate simulation book. Integrated market execution remains unavailable.

After an interrupted command, reload the record to check its latest revision before deciding whether to submit another command. The client does not automatically retry writes. For integration checks see [client and identity boundaries](docs/TECHNICAL_ARCHITECTURE.md#phase-46-client-and-identity-boundaries).

## Saved financial life sessions

Run `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head` through `0010_simulations` before starting both services. Sign in, save a financial profile and open [Saved Simulations](http://127.0.0.1:3000/saved-simulations). Choose **Create a life session**, select a profile and start date, then create, prepare and start the session. Use **Pause session** and reopen from the same account and life workspace on another device. A stale tab must reload and reopen the latest save before submitting another action.

Each session opens an isolated virtual book from its frozen profile version. Only a confirmed monthly command advances the clock. Outstanding essential charges remain separate from opening debt. Archiving is terminal and preserves read access. Existing medical exercises continue in their original library.

See [session persistence](docs/TECHNICAL_ARCHITECTURE.md#phase-45-account-timelines). Against a migrated disposable PostgreSQL database run `backend/.venv/Scripts/python -m pytest backend/tests/test_simulations.py -q`. With the [identity test settings](docs/AUTHENTICATION_DECISION.md#verification), run `npm.cmd --prefix frontend run test:e2e -- --workers=1 profiles.spec.ts library.spec.ts`.

## Virtual wallets

Upgrade to `0009_wallets` with `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head` and restart both services. No additional credentials are needed. Sign in, save a financial life profile and go to [Financial Profile](http://127.0.0.1:3000/profile). Expand **Virtual wallet** under a saved profile. Review the opening version and balances before confirming. Each profile can open one wallet. If you switch life workspaces, return to the original workspace to see its wallet.

Add a savings, emergency or investment cash account. Select a source account, choose the destination, enter a virtual INR amount and review the transfer before confirming. **View transactions** shows the selected account’s signed ledger lines. Use the account filter to restore an empty archived account. Profile edits and plans do not move money. Independent practice remains on the market pages. Integrated trading is unavailable.

See [metric definitions](docs/SIMULATION_RULES.md#phase-44-virtual-wallets) and [wallet API](docs/TECHNICAL_ARCHITECTURE.md#phase-44-virtual-account-service). Use a migrated disposable PostgreSQL database for `backend/.venv/Scripts/python -m pytest backend/tests/test_wallets.py -q`. With the [identity test settings](docs/AUTHENTICATION_DECISION.md#verification), run `npm.cmd --prefix frontend run test:e2e -- --workers=1 profiles.spec.ts`.

## Shared financial ledger

From the repository root run `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head` through `0008_ledger` before starting the API. No import or credential change is required. See [ledger architecture](docs/TECHNICAL_ARCHITECTURE.md) and [posting rules](docs/SIMULATION_RULES.md).

With the existing owner session, FastAPI exposes `GET /api/v1/ledger/life/{run_id}` and `GET /api/v1/ledger/practice/stocks` for stocks. Pin `through` to a revision for consistent balances and use `after` (exclusive, default -1) and `limit` (1–500, default 100) for journal pages. Amounts are decimal strings. The existing pages continue using their original APIs.

Run `backend/.venv/Scripts/python -m pytest backend/tests/test_ledger.py -q` with FINLIT_TEST_DATABASE_URL pointing to a migrated disposable PostgreSQL database. The tests deliberately simulate projection and source corruption. Never use the permanent database for these tests.

## Configuration

### Financial profiles

Upgrade through head and restart both services. After signing in, choose [New profile](http://127.0.0.1:3000/onboarding) and select Financial life. Provide fictional INR amounts, goals and preferences. Saving activates the new profile. Use [Financial Profile](http://127.0.0.1:3000/profile) to edit, duplicate, switch, inspect versions, archive, restore or remove an unused profile. Saved budget and target changes also create versions. Removing an unused profile hides it and retains history. Archive profiles linked to runs.

In [New simulation](http://127.0.0.1:3000/simulation/new), check the account profile and version before starting. The seven-day exercise uses opening cash and debt only. Expand the frozen profile in a run to review its assumptions. Guest profiles remain browser-local. No local profile is automatically uploaded.

### Environment

| Variable | Consumer | Meaning |
|---|---|---|
| NEXT_PUBLIC_API_BASE_URL | Next.js | Public HTTP(S) endpoint including /api/v1. Baked into the verification link during production build. |
| FINLIT_ENVIRONMENT | API | development, test or production. Production disables interactive API documentation. |
| FINLIT_DATABASE_URL | API and Alembic | PostgreSQL URL using postgresql+psycopg. Set credentials through the environment or ignored root .env. |
| FINLIT_TEST_DATABASE_URL | Pytest | Export a migrated, disposable PostgreSQL URL in the test process environment to enable the integration cases. Without it those cases skip. |
| FINLIT_CORS_ORIGINS | API | JSON array of exact origins. Default empty. The example enables the local frontend. |
| FINLIT_LOG_LEVEL | API | FinLit application logger threshold, DEBUG, INFO, WARNING or ERROR. |

The API reads root .env independently of the launch directory. Next reads frontend/.env.local. Environment variables override example values. Never put credentials in a NEXT_PUBLIC variable. Provision a dedicated PostgreSQL database and set its URL before running the online migration through head.

## Verification

```powershell
backend/.venv/Scripts/python -m unittest scripts.test_start_local
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run format:check
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
backend/.venv/Scripts/python -m pytest backend -q
backend/.venv/Scripts/python -m pip check
backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head --sql
python scripts/check_inventory.py
git status --short --branch
```

Keep FastAPI running on port 8000 against a migrated test database for the planning and simulation tests. Playwright creates guest runs. For the browser test use an installed Edge browser on Windows, or install Playwright Chromium with `npx.cmd playwright install chromium` from frontend and omit the channel setting.

```powershell
$env:PLAYWRIGHT_CHANNEL='msedge'
npm.cmd --prefix frontend run test:e2e
```

Playwright starts its own development server on port 3100. Start the test API with `FINLIT_ENVIRONMENT=test` against a disposable database to allow the two loopback Playwright origins. [Identity test settings](docs/AUTHENTICATION_DECISION.md#verification) enable the optional callback test. After a successful build, `npm.cmd --prefix frontend start` serves production output. To run migrations against the configured database, use `backend/.venv/Scripts/alembic -c backend/alembic.ini upgrade head`.

## Cross-browser quality checks

Build once and run the following from the repository root with the API connected to a migrated test database. Run suites sequentially to keep memory use down. Edge uses port 3100 and Firefox uses 3101. The Firefox browser install is needed only once per Playwright version.

```powershell
frontend/node_modules/.bin/playwright.cmd install firefox
$env:PLAYWRIGHT_PRODUCTION='1'
$env:PLAYWRIGHT_CHANNEL='msedge'
$env:PLAYWRIGHT_FIREFOX='0'
npm.cmd --prefix frontend run test:e2e -- --workers=1
$env:PLAYWRIGHT_FIREFOX='1'
npm.cmd --prefix frontend run test:e2e -- --workers=1
$env:PLAYWRIGHT_FIREFOX='0'
```

Append `quality.spec.ts` to either browser command for route titles, keyboard search and responsive boundaries. See the [quality audit](docs/QUALITY_AUDIT.md) for coverage and open manual checks.

## Dependencies

Exact JavaScript versions are in [package-lock.json](frontend/package-lock.json). The Python 3.11 environment is pinned in [requirements.txt](backend/requirements.txt) with direct version constraints in [requirements.in](backend/requirements.in). Fonts ship locally. Shadcn is configured through components.json with local source ownership and Radix primitives. Biome handles linting, Prettier formatting. Future agents should begin with [AGENTS.md](AGENTS.md) and the [V2.0 design specification](docs/UI_UX_SPECIFICATION.md).


## Guest workspace

Use [Saved Simulations](http://127.0.0.1:3000/saved-simulations) to find original exercises and replay branches. Continue a paused session or review a pending decision. [Reports](http://127.0.0.1:3000/reports) compares opening and current balances and supports browser printing. Completed runs also offer a PDF. [Notifications](http://127.0.0.1:3000/notifications) lists decisions and completed reports when opened. [Settings](http://127.0.0.1:3000/settings) controls appearance and completion notices on this browser. Guest access to /faculty and /admin returns HTTP 403 until verified staff access exists.

Run the production browser checks below with `-- --workers=1 library.spec.ts workspace.spec.ts` for the workspace subset.

## Mentor and learning

Install the pinned backend requirements including ReportLab. Apply the README migration command through head and run both services. The [local mentor](http://127.0.0.1:3000/intelligence/mentor) needs no API key. Ask about a concept or select an owned life exercise. Use **Ask mentor** during a simulation to pause and inspect it. Complete 07 Jul to download the PDF from the summary or mentor.

Start at the [academy](http://127.0.0.1:3000/learn) for lessons, glossary, a savings calculator and checks. The [fraud simulator](http://127.0.0.1:3000/learn/fraud) uses fictional messages and fixed responses. First answers determine practice accuracy. A successful retry earns completion and leaves the first result intact. The guest cookie lasts 30 days. Clearing it loses access. Questions stay out of the database. Keep credentials and personal information out of all exercises.

Run `backend/.venv/Scripts/python -m pytest backend/tests/test_learning.py -q` against the migrated test database. For browser coverage use the production test settings below with `npm.cmd --prefix frontend run test:e2e -- --workers=1 learning.spec.ts`.

## Financial intelligence

Apply migrations through head and run both services. Start a [life exercise](http://127.0.0.1:3000/simulation/new), advance to 03 Jul and pay the bill. Open [Financial Health](http://127.0.0.1:3000/intelligence/health) to inspect each revision, then review [Behavioral Analytics](http://127.0.0.1:3000/intelligence/behavior) or [Decision Replay](http://127.0.0.1:3000/intelligence/replay). A saved alternative appears as a separate run. Only original runs count toward observed payment patterns.

## Paper trading

Use the same PostgreSQL setup as Life Simulator and apply Alembic through head. Open [Practice markets](http://127.0.0.1:3000/markets). Select an instrument, preview a market or limit order, and confirm. **Next quote** advances the synthetic exercise. The virtual stock account resets to ₹1,00,000. Life funds are unavailable. Each browser shares its stock book through a 30-day guest cookie. Use fictional journal notes. A reset keeps the previous event history on the server.

Try the [stock screener](http://127.0.0.1:3000/markets/screener). The stock exercise covers one fictional session. Replay controls reveal one observation at a time. No real prices, keys or orders are involved.

## Life simulation

Open [Life Simulator](http://127.0.0.1:3000/simulation) and select **New simulation**. Start from the example or the opening cash and debt of a local life profile. Advance one day at a time or select a speed and press Play. At the required decision, compare payment options and confirm one. Each completed step saves automatically. Return through **Save & exit** to resume a run.

Use fictional data. The exercise has a separate virtual book. Its server records survive deletion of the source profile. Access depends on a 30-day browser cookie. Clearing the cookie loses access, and anyone sharing that browser can open the runs. Production requires HTTPS.

## Financial dashboard

With both servers running, open the [dashboard](http://127.0.0.1:3000/dashboard). Choose the example household for six months of illustrative activity or select a saved financial life profile for its opening snapshot. Try **Edit budget**, mark a savings allocation as a transfer and save. The unallocated amount changes while spending stays the same. Set targets and saved amounts under **Financial Goals**.

Use fictional data only. The planning service receives balances, income, budget categories and goal details to calculate the display. Plans stay in this browser and are removed with their profile. Independent market profiles cannot contribute to household totals.

## Workspace navigation

Open [the directory](http://127.0.0.1:3000/workspace) from the foundation page. Expand a sidebar group or press Ctrl+K or Cmd+K to search destinations, instruments, lesson concepts and your guest simulations. Arrow keys change the active result, Enter opens it and Escape closes the palette. The directory includes a deferred leaderboard notice. Staff areas are excluded.

## Shared design system

With the frontend running, open [the component reference](http://127.0.0.1:3000/design-system). The reference includes theme selection, field validation, confirmation, numeric display, chart alternatives and feedback. Usage contracts are in [technical architecture](docs/TECHNICAL_ARCHITECTURE.md).

To run the accessibility checks against a production build while developing, run these commands from the repository root. The test server uses port 3100.

```powershell
npm.cmd --prefix frontend run build
$env:PLAYWRIGHT_PRODUCTION='1'
$env:PLAYWRIGHT_CHANNEL='msedge'
npm.cmd --prefix frontend run test:e2e
```
