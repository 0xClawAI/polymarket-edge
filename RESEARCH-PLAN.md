# Polymarket Edge Research Plan

*Started: 2026-02-03*

## Mission

Find statistically proven edges on Polymarket through:
1. **Whale Tracking** - Identify wallets with anomalous returns, understand why
2. **Market Inefficiencies** - Resolution timing arb, correlated markets, mispricing

## Key Stats (Context)

- Only **0.51%** of wallets profit >$1,000
- Only **16.8%** of wallets show net gain
- Top 3 arbitrage wallets: **$4.2M profit** from 10,200+ bets
- **$40M+** extracted via arbitrage (Apr 2024 - Apr 2025)
- Bond strategy: **1800% annualized** if 2 opportunities/week at 5%

## Parameters (From Deadly)

### Whale Criteria
- Sharpe ratio: >1.5 starting threshold
- Minimum bets: 30+ for statistical significance
- Timeframe: Last 30 days primary (long-term also interesting)
- Also check: Multiple accounts using same strategy

### Edge Criteria
- Minimum edge: 3% (low risk) to 30% (higher risk)
- Arbitrage preferred (guaranteed) over statistical edge
- Quick-resolution markets may have advantages

### Process
1. **Find** - Research and identify potential edges
2. **Backtest** - Validate against historical data
3. **Paper Trade** - Simulate for a few days minimum
4. **Live** - Execute with real capital (available if proven)

---

## Phase 1: Research (Week 1)

### 1.1 Whale Tracking Research

**Objective:** Find wallets with statistically anomalous returns

**Data Sources:**
- Polymarket Leaderboard API: `gamma-api.polymarket.com/leaderboard`
- PolyTrack.app (cluster detection, advanced filters)
- Dune Analytics dashboards
- Data API: `data-api.polymarket.com` (positions, trades, P&L)

**Script: `fetch-top-wallets.py`**
- Pull top 100 wallets by P&L
- Calculate: Win rate, Sharpe, avg position size, hold time
- Filter for Sharpe >1.5, 30+ trades
- Identify specialization (politics/crypto/sports/etc)
- Flag potential related wallets (same strategy patterns)

**Output:** `whales/top-performers.json`

### 1.2 Strategy Categories to Investigate

Based on research, these are the **6 proven profitable strategies**:

| Strategy | Risk | Complexity | Our Priority |
|----------|------|------------|--------------|
| Cross-Platform Arbitrage | Near-zero | Medium | **HIGH** |
| Pair Cost Arbitrage (YES+NO) | Near-zero | Low | **HIGH** |
| Multi-Outcome Bundle Arb | Near-zero | Medium | **HIGH** |
| High Probability Bonds (95%+) | Low (tail risk) | Low | **MEDIUM** |
| Resolution Timing Edge | Medium | Medium | **HIGH** |
| Whale Copy-Trading | Medium | Medium | **MEDIUM** |

Lower priority (requires more resources):
- Speed Trading (institutional arms race)
- Information Arbitrage (need private data)
- Liquidity Provision (need capital + infrastructure)
- Domain Specialization (time investment)

### 1.3 Market Inefficiencies to Scan

**Cross-Platform Arb:**
- Polymarket vs Kalshi
- Same event, different pricing
- Key: Settlement rules may differ (government shutdown example)

**Pair Cost Arb:**
- YES + NO < $1.00
- Scan all active markets
- Factor: Slippage, liquidity depth, time to resolution

**Multi-Outcome Bundle:**
- Sum of all outcomes < $1.00
- Works on Oscar/election-style markets
- Depth across all outcomes required

**Resolution Timing:**
- Market A resolves → Market B (dependent) lags
- Example: Presidential win → Cabinet pick markets
- Quick-resolution (15 min) may have inefficiencies

**Mention Markets:**
- "Will X say Y?" often overpriced on YES
- "No" bias exploit - analyze speaker history
- 96% win rate documented by specialists

---

## Phase 2: Data Collection (Week 1-2)

### 2.1 Build Data Pipeline

**Scripts Needed:**

1. `scripts/fetch-all-markets.py` - Get all active markets
2. `scripts/fetch-order-books.py` - Order book snapshots
3. `scripts/fetch-whale-trades.py` - Track top wallet activity
4. `scripts/scan-arb-opportunities.py` - Real-time arb detection
5. `scripts/fetch-kalshi-prices.py` - Cross-platform comparison

**Data Storage:**
- `data/markets/` - Market metadata
- `data/orderbooks/` - Snapshots for backtesting
- `data/trades/` - Historical trades by wallet
- `data/arb-log/` - Detected opportunities

### 2.2 Whale Analysis Pipeline

```
1. Pull leaderboard → filter Sharpe >1.5, 30+ trades
2. For each whale:
   - Fetch all trades (last 30 days)
   - Calculate: Win rate, avg P&L, hold time, category
   - Identify entry timing (early vs late)
   - Check for related wallets (similar patterns)
3. Cluster analysis:
   - Group by strategy type
   - Look for coordinated activity
   - Identify information sources
```

---

## Phase 3: Backtesting (Week 2)

### 3.1 Arb Backtesting

- Historical pair cost opportunities
- How often do they appear?
- How long do they last?
- What size was executable?
- Net profit after slippage?

### 3.2 Whale Copy Backtesting

- If we copied top 10 wallets 30 days ago...
- Entry timing: Same block? +1 min? +5 min?
- What was P&L vs direct whale P&L?
- Slippage from copy-trading crowds?

### 3.3 Resolution Timing Backtesting

- Find historically correlated markets
- Measure lag between resolution and price movement
- Calculate executable edge

---

## Phase 4: Paper Trading (Week 3)

### 4.1 Arb Paper Trading
- Log every detected opportunity
- Simulate execution (with realistic slippage)
- Track: Hit rate, avg profit, capital efficiency

### 4.2 Whale Copy Paper Trading
- Real-time alerts on whale moves
- Simulated copy trades
- Track lag and execution quality

### 4.3 Edge Paper Trading
- Resolution timing trades
- High-probability bonds
- Mention market "No" bias

---

## Phase 5: Live Trading (Week 4+)

### Entry Criteria
- Strategy shows positive EV in paper trading (min 3 days)
- Understand failure modes
- Risk parameters defined

### Position Sizing
- Start small: $5-10 per trade
- Scale up as confidence increases
- Max 5-10% of bankroll per position
- Always have reserves (20-40%)

---

## Tools & Resources

### APIs
- Gamma API: `gamma-api.polymarket.com` (markets, prices)
- Data API: `data-api.polymarket.com` (positions, trades, P&L)
- CLOB API: `clob.polymarket.com` (order books, trading)
- Kalshi API: Needs research

### Existing Scripts (from skill)
- `fetch-polymarket-user-profile.py` - Wallet analysis
- `monitor-polymarket-market.py` - Market monitoring

### External Tools
- PolyTrack.app - Whale tracking, cluster detection
- Dune Analytics - On-chain analysis
- Polymarket Analytics - Third-party analysis

### Documentation
- Skill: `/opt/homebrew/lib/node_modules/openclaw/skills/polymarket-analysis/`
- API ref: `references/polymarket-api.md`
- Whale tracking: `references/whale-tracking.md`
- Pair cost arb: `references/pair-cost-arbitrage.md`

---

## Next Actions

1. [ ] Build `fetch-top-wallets.py` script
2. [ ] Test existing profile script on known whales
3. [ ] Scan for pair cost arb opportunities (manual first)
4. [ ] Research Kalshi API for cross-platform arb
5. [ ] Set up whale activity alerts
6. [ ] Document first 5 whales in detail

---

## Research Log

### 2026-02-03
- Initial research complete
- Key finding: $40M+ extracted via arb in one year
- Top strategies: Cross-platform arb, pair cost arb, whale copy
- Created project structure and research plan
