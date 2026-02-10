# TASKS.md - Polymarket Edge

Master task list organized by phase. Each task has goals and test criteria.
Dashboard (state.json) syncs from this file.

---

## Phase 1: Research

**Goal:** Identify proven edges with data, not assumptions.
**Complete when:** We have a thesis backed by numbers on which strategy to pursue.

### R-001: Scan pair-cost arbitrage opportunities
- **Status:** ✅ Done
- **Goal:** Find binary markets where YES + NO < $1.00
- **Test:** Script scans all active markets, outputs any where sum < $0.99 with depth > $100
- **Result:** No opportunities — all 1100 markets perfectly priced
- **Deliverables:** `scripts/pair-cost-scanner.py`, `data/arb-scan-results.json`

### R-002: Scan multi-outcome bundle arbitrage
- **Status:** ✅ Done
- **Goal:** Find multi-outcome markets where sum of all outcomes < $1.00
- **Test:** Script identifies bundles with >2% arb opportunity
- **Result:** Found 3 opportunities (Presidential 2028: 3.8%, GOP Nominee: 2.05%, NBA MVP: 2.55%)
- **Deliverables:** `scripts/bundle-scanner.py`, `data/bundle-scan-results.json`

### R-003: Research Kalshi API for cross-platform arb
- **Status:** 🚫 Blocked (need Kalshi account)
- **Goal:** Compare Polymarket vs Kalshi prices on same events
- **Test:** Document API endpoints, find 3+ markets that exist on both platforms, calculate price deltas
- **Deliverables:** `research/kalshi-api.md`, `data/cross-platform-comparison.json`

### R-004: Identify top 20 whales by Sharpe ratio
- **Status:** 🔄 In Progress (4/20 analyzed)
- **Goal:** Find wallets with Sharpe >1.5 and 30+ bets
- **Test:** Output JSON with wallet, sharpe, win_rate, total_trades, profit for 20 wallets
- **Deliverables:** `data/top-whales.json`

### R-005: Deep analysis of whale strategies
- **Status:** 🔄 In Progress (surface patterns only)
- **Goal:** Understand WHY top performers win — timing, sizing, market selection
- **Test:** For each top 5 whale: document strategy pattern, entry/exit timing, position sizing, market types
- **Deliverables:** `research/whale-strategies.md`, `whales/{name}.json` for each

### R-006: Research High Probability Bonds strategy
- **Status:** ⬜ Todo
- **Goal:** Understand the "buy NO at 99%" strategy whales use
- **Test:** Calculate historical returns, identify risks, document execution mechanics
- **Deliverables:** `research/high-prob-bonds.md`

### R-007: Research thesis document
- **Status:** ⬜ Todo
- **Goal:** Synthesize all research into actionable thesis
- **Test:** Document answers: Which edge? Why? What's the expected return? What are the risks?
- **Deliverables:** `research/THESIS.md`

**Phase 1 Exit Criteria:**
- [ ] R-004 complete (20 whales with Sharpe calculated)
- [ ] R-005 complete (top 5 whale strategies documented)
- [ ] R-007 complete (thesis document with chosen strategy)

---

## Phase 2: Building

**Goal:** Build tools to execute the chosen strategy.
**Complete when:** All tools built and passing tests.

### B-001: HPB Scanner
- **Status:** ✅ Done
- **Goal:** Find High Probability Bonds on Polymarket (95-99.9% outcomes)
- **Test:** Scanner finds markets, calculates APY correctly, handles edge cases
- **Result:** 138 opportunities found, avg 100% APY, all edge cases handled
- **Deliverables:** `scripts/hpb-scanner.py`, `data/hpb-opportunities.json`

### B-002: Whale alert system
- **Status:** ✅ Done
- **Goal:** Real-time alerts when tracked whales make moves
- **Test:** Alert fires within 5 min of whale trade, includes market/direction/size
- **Result:** Script loads top 5 whales by profit from data/top-whales.json, tracks last-seen timestamps to prevent duplicates, formats alerts with whale name, market, BUY/SELL, YES/NO, size ($value), price (¢). Supports --watch for continuous monitoring.
- **Deliverables:** `scripts/whale-alerts.py`, `data/whale-alerts-state.json`

### B-003: Whale copy-trade signal generator
- **Status:** ⬜ Todo
- **Goal:** Generate actionable signals from whale activity
- **Test:** Signal includes: market, direction, suggested size, confidence score
- **Deliverables:** `scripts/copy-signals.py`, `data/signals.json`

### B-004: Bundle arb executor (if pursuing)
- **Status:** ⬜ Todo
- **Goal:** Tool to execute bundle arb (buy all outcomes)
- **Test:** Can calculate exact amounts needed, estimate gas, execute on testnet
- **Deliverables:** `scripts/bundle-executor.py`

### B-005: Position tracker
- **Status:** ✅ Done
- **Goal:** Track our positions and P&L
- **Test:** Shows current positions, entry prices, current value, unrealized P&L
- **Result:** Fully functional tracker with CLI flags (--limit, --min-size, --output, --json-only, --quiet). Validates wallets, handles empty wallets gracefully, P&L math verified correct.
- **Deliverables:** `scripts/position-tracker.py`, `data/positions.json`

**Phase 2 Exit Criteria:**
- [ ] All tools for chosen strategy built
- [ ] Each tool passes its test criteria
- [ ] Can generate signals without manual intervention

---

## Phase 3: Backtesting

**Goal:** Validate strategy on historical data.
**Complete when:** Positive expected value proven over 30+ simulated trades.

### BT-001: Historical data collection
- **Status:** ⬜ Todo
- **Goal:** Collect historical whale trades and market outcomes
- **Test:** 90+ days of data, includes entry/exit prices and resolutions
- **Deliverables:** `data/historical/`

### BT-002: Backtest whale copy strategy
- **Status:** ⬜ Todo
- **Goal:** Simulate following whale signals historically
- **Test:** Report shows: # trades, win rate, total return, max drawdown, Sharpe
- **Deliverables:** `research/backtest-results.md`

### BT-003: Optimize signal parameters
- **Status:** ⬜ Todo
- **Goal:** Find optimal timing, sizing, whale selection
- **Test:** Parameter sweep shows which settings maximize risk-adjusted returns
- **Deliverables:** `research/optimal-params.md`

**Phase 3 Exit Criteria:**
- [ ] Backtest shows positive EV (>5% return over test period)
- [ ] Win rate >55%
- [ ] Max drawdown <20%

---

## Phase 4: Paper Trading

**Goal:** Validate strategy in real-time without real money.
**Complete when:** 7+ days profitable with documented trades.

### PT-001: Paper trading system
- **Status:** ⬜ Todo
- **Goal:** Track simulated trades in real-time
- **Test:** System logs entry/exit, tracks virtual P&L, alerts on signals
- **Deliverables:** `scripts/paper-trader.py`, `data/paper-trades.json`

### PT-002: 7-day paper trade
- **Status:** ⬜ Todo
- **Goal:** Run strategy for minimum 7 days
- **Test:** Daily log of trades, cumulative P&L positive
- **Deliverables:** `research/paper-trading-log.md`

**Phase 4 Exit Criteria:**
- [ ] 7+ days of paper trading
- [ ] Net positive P&L
- [ ] No catastrophic drawdown events

---

## Phase 5: Live Trading

**Goal:** Deploy real capital and generate returns.
**Complete when:** Consistently profitable over 30 days.

### L-001: Initial deployment
- **Status:** ⬜ Todo
- **Goal:** Deploy small position ($50-100) to validate live execution
- **Test:** Successfully execute 3 trades, verify P&L tracking works
- **Deliverables:** `data/live-trades.json`

### L-002: Scale up
- **Status:** ⬜ Todo
- **Goal:** Increase position size as strategy proves out
- **Test:** Document scaling rules, stick to risk limits
- **Deliverables:** `research/scaling-plan.md`

**Phase 5 Exit Criteria:**
- [ ] 30 days of live trading
- [ ] Net positive returns
- [ ] Risk limits never breached

---

## Task Status Legend
- ⬜ Todo
- 🔄 In Progress
- ✅ Done
- 🚫 Blocked
- ⏸️ Paused
