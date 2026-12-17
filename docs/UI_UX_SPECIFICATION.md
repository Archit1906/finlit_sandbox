# FinLit Sandbox — UI/UX Specification V2.0

Status: Phase 1 written design approved for foundation planning; visual implementation and accessibility testing pending. Scope: 14 modules, 114 proposed feature entries. See COMPLETE_FEATURE_LIST.docx for full product requirements.

## Design vision
Hybrid institutional financial software and interactive educational simulation. Institutional navy, light and dark themes, balanced density (higher in trading), desktop-first responsive workspaces. Prioritize typography, data and purposeful interactions. Five experiences: financial life, stock market, crypto market, future laboratory, AI learning. Reference directions: Linear (navigation), Stripe (financial data), Zerodha Kite and TradingView (trading), Coinbase Advanced (crypto); do not copy their branding.

## Brand and tokens
FinLit Sandbox — Experience financial consequences before they become real. Geometric F / progression motif is a proposed logo, not a finalized asset.

Navy scale: 950 #0B1220; 900 #101D30; 800 #142B49; 700 #203D60; 600 #315B88; 500 #4778AE; 300 #85A9D2; 100 #DCE7F4; 50 #F0F5FB.

| Semantic token | Light | Dark |
|---|---|---|
| background | #F5F7FA | #0B1220 |
| surface | #FFFFFF | #111D2E |
| secondary surface | #EEF2F6 | #19283C |
| sidebar | #142B49 | #101D30 |
| text primary | #182538 | #F1F5F9 |
| text secondary | #526174 | #9BAABD |
| border | #DCE3EB | #29384C |
| primary action | #203D60 | #4778AE |
| chart accent | #4778AE | #85A9D2 |
| positive | #16804B | #6FCF97 |
| negative | #C43D4B | #F08086 |
| warning | #B7791F | #E8BC66 |
| information | #315B88 | #85A9D2 |

Neutral #64748B; comparison series #7865A8. Verify contrast and adjust semantic foregrounds as needed. Use semantic tokens, never repeated hardcoded values. Default to system theme initially (proposed), persist explicit preference.

## Typography and geometry
Inter body/UI, Manrope editorial, IBM Plex Mono selected prices/timestamps; tabular numerals for financial data. Hero 48–64px/600–700; page 28–32/600; section 20–24/600; panel 15–16/600; body 14/400; nav 13–14/500; metrics 24–32/600; table 12–13; chart 11–12; metadata 12. Base spacing 4px: 4,8,12,16,20,24,32,40,48,64. Sidebar 248px/64px collapsed; topbar 60px; page padding 24–32px; workspace 12–16px; gaps 16–24px; inputs 40px; buttons 36–40px; compact controls 28–32px; rows 44px or 32–36px compact; radii 4/6/8px. Flat surfaces, restrained borders, hierarchy before cards.

## Shell and information architecture
Three environments: public site, app shell, immersive workspaces. Collapsible grouped sidebar with active route and keyboard support; topbar breadcrumbs, search, theme, notifications, account. Ctrl/Cmd+K command palette searches routes, assets, concepts and sessions. Role-gated faculty/admin. Simulation controls belong to their workspaces.

| Group | Destinations |
|---|---|
| Overview | Dashboard, Financial Profile |
| Life Simulation | Life Simulator, Budget Planner, Debt & Credit, Insurance, Financial Goals, Financial Events |
| Markets | Stock Market, Crypto Market, Investment Portfolio, Watchlists, Trading Journal, Market Replay |
| Intelligence | Financial Health, Behavioral Analytics, Decision Replay, Future Laboratory, AI Mentor |
| Learning | Learning Academy, Fraud Simulator, Missions & Challenges, Achievements, Leaderboard |
| Workspace | Reports, Saved Simulations, Settings |

## Public site and onboarding
Landing: navigation, clear hero (Learn before you risk), real product preview, problem, five experiences, how it works, interactive educational scenario, educational value, CTA, privacy/terms/resources/disclaimer. No fabricated claims or testimonials. Guided onboarding: account, persona, finances, preferences/goals, review. Include all six personas and custom profile. Independent market users can skip life onboarding and create practice accounts.

## Dashboard and financial management
12-column desktop grid: four summary metrics across (net worth, available cash, investments, debt); net worth chart 8 columns and health 4; cash flow and allocation 6 each; goals 8 and events 4; full-width recent transactions. Show active simulation context and next action. Budget: editable categories and allocation, actual expense vs transfer distinction. Debt: principal, APR, next due, term, interest, amortization. Insurance: policy coverage/exclusions/premiums/claims. Goals: targets, progress, assumptions. Unified portfolio: all integrated asset classes, never mix independent holdings into life net worth.

## Life simulation workspace
Header: run, date, state; financial status strip; left collapsible chronological timeline; central event/decision panel; right impact inspector; bottom pause, advance, speed, save/exit controls. Preview known immediate consequences before confirmation, separate uncertain future effects. Required events block fast-forward. Example: ₹40,000 medical expense, options savings, sell holdings, credit or loan; display validated cash/debt/assets impact.

## Shared trading workspace
Stock and crypto share charting, watchlist, order ticket, positions/orders/history/journal components. Compact global sidebar. Desktop watchlist 250–280px; central flexible chart; order inspector 300–340px; lower tabbed panel 220–280px; workspace header 48–56px. Resize/collapse/reset panels. Account context, available and reserved balances, data source, timestamp and historical/live/delayed/synthetic status always visible. Independent practice accounts reset separately and cannot fund life simulation. Integrated accounts use allocated life funds, same simulation time. Account switch refreshes all state. Buy/sell → type → quantity/amount → estimated price, fees and total → confirm → explicit submitted/pending/partial/executed/rejected/cancelled status. No order success without confirmed state; no actual trades.

Stock overview: indices, session status, sectors, gainers/losers, search, news; stock explorer, chart workspace, fundamentals, screener, holdings, orders, journal, replay and backtesting. Use trading calendar; point-in-time information only in replay. Crypto: fractional quantity/value input, INR spot pairs initially, 24/7 clock, virtual wallet, heatmap, asset supply/network info, order book and spread (label synthetic), crisis scenarios. Staking and leverage education deferred. No keys or actual wallets. Unsupported timeframes unavailable, no fabricated candles.

## Intelligence and education
Health page: score, six-component breakdown, history, evidence for changes, exercises. Behavioral patterns must cite observed decisions, not diagnose personality. Replay: left decisions, center original/alternative choice, branch comparison chart and table; immutable original, disclose shared assumptions. Future lab: left inputs, center results, right interpretation; percentile fan charts by default, optional paths, goal probability, stress test, retirement, optimization, model assumptions and uncertainty. AI mentor: conversation history, central dialogue, right context/evidence, composer and contextual drawer; grounded in verified simulated data, no write authority. Learning academy: paths, glossary, lessons, quizzes, calculators, exercises. Fraud: fictional messages, response and explanation, no real credentials. Missions/achievements restrained, no speculative trading rewards. Reports print-friendly, saved sessions resume, settings, notifications, role-gated faculty/admin.

## Visualization and interaction
Line/area for wealth, candles/volume for OHLCV, grouped bars for cash flow, allocation charts, radar for vulnerability, fan charts for uncertainty. Clear units, tooltips, time ranges, accessible tables, source labels. Chart zoom/pan/crosshair and indicators only when supported. Format INR using en-IN (₹1,24,850.00), compact lakh/crore with exact tooltip, signed percent, whole equity shares where applicable, asset-specific crypto precision, dates DD MMM YYYY, timestamp with timezone. Consistent original/alternative colors. Motion: hover 100–150ms, dropdown 120–180, sidebar 180–220, drawer 180–250, modal 150–200, chart/timeline 200–350; reduced-motion support. No counting animation on prices.

## Responsive and accessibility
1440+: full workspace; 1280–1439 compact; 1024–1279 collapsed nav/optional inspector; 768–1023 stacked tablet; below 768 mobile navigation and stacked panels; trading tabs Chart/Trade/Holdings/Orders. Target WCAG 2.2 AA subject to tests: contrast, keyboard focus, labels, accessible names, dialog focus management, non-color-only signs/status, chart summaries, touch targets, reduced motion. Loading skeleton, empty, error, stale/offline, insufficient balance, rejected order, mandatory event and AI unavailable states. Never silently substitute fake quotes.

## Routes
Public: /, /about, /how-it-works, /login, /register, /onboarding. App: /dashboard, /profile, /simulation, /simulation/new, /simulation/[id], /simulation/[id]/timeline, /simulation/[id]/summary, /budget, /debt, /insurance, /goals, /events. Markets: /markets, /markets/stocks, /markets/stocks/[symbol], /markets/crypto, /markets/crypto/[pair], /markets/portfolio, /markets/watchlists, /markets/orders, /markets/journal, /markets/replay, /markets/screener, /markets/backtesting. Intelligence: /intelligence/health, /intelligence/behavior, /intelligence/replay, /intelligence/lab, /intelligence/lab/monte-carlo, /intelligence/lab/stress-test, /intelligence/mentor. Learning: /learn, /learn/[course], /learn/fraud, /learn/quizzes, /learn/missions, /learn/achievements, /learn/leaderboard. Other: /reports, /saved-simulations, /notifications, /settings, /faculty, /admin.

## Components
AppSidebar, Topbar, Breadcrumbs, CommandPalette, PageHeader, WorkspaceLayout, ResizablePanel, InspectorPanel, CurrencyValue, PercentageChange, FinancialMetric, BalanceSummary, DataTable, MarketTable, TransactionsTable, HoldingsTable, SimulationTimeline, SimulationControls, EventPanel, DecisionPreview, TradingChart, Watchlist, OrderTicket, OrderBook, MarketStatus, HealthScore, ComparisonChart, RiskBreakdown, ProjectionChart, MentorMessage, EvidencePanel, ContextSelector, MentorDrawer, LessonLayout, QuizPanel, ChallengePanel, ProgressIndicator, EmptyState, ErrorState, Skeleton, ConfirmDialog, CurrencyInput, QuantityInput, DateSelector, FilterBar.

## Anti-AI-slop rules
No generic templates, excessive gradients, glassmorphism, neon glows, random purple/cyan, giant in-app headings, cards around everything, arbitrary spacing, oversized radii, decorative AI illustrations, fake statistics, placeholder buttons posing as functional, redundant badges, unnecessary motion, speculative profit celebrations. Use actual product previews, meaningful charts, consistent icons and purposeful layouts. Clearly identify mock data and deferred features.

## Implementation sequence
F0 initialization (Phase 2); F1 design system; F2 app shell; F3 public/onboarding; F4 dashboard/financial management; F5 life workspace; F6 shared trading; F7 stocks; F8 crypto; F9 intelligence; F10 AI/learning; F11 remaining screens; F12 quality audit. Review and approve each. P2 features deferred or explicitly unavailable. This file is a textual implementation specification reconstructed from the Phase 1 conversation; interactive wireframes and external reference images are not embedded.
