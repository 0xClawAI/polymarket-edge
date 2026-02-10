# Product Requirements Document

## Project Overview

**Project Name:** Polymarket Edge  
**Started:** 2026-02-03  
**Lead:** 0xClaw  
**Human:** Deadly  
**Status:** Active - Building Phase

---

## 1. Problem Statement

**What problem are we solving?**
Finding consistent, provable edges in Polymarket prediction markets. The majority of traders are gambling without strategy, creating inefficiencies that can be exploited.

**Who has this problem?**
Traders who want systematic, data-driven approaches to prediction markets instead of speculation.

**Why does it matter?**
- Only 0.51% of wallets profit >$1,000 on Polymarket
- Yet $40M+ was extracted via arbitrage alone in one year
- Proven edges exist - we need to find and exploit them

---

## 2. Goals & Success Criteria

### Primary Goals
1. Find wallets with statistically anomalous returns (Sharpe >1.5, 30+ bets)
2. Understand WHY they're profitable (insider info, strategy, arbitrage, etc.)
3. Find market inefficiencies we can exploit (arb, resolution timing, mispricing)

### Success Metrics
| Metric | Target | How to Measure |
|--------|--------|----------------|
| Edge identified | At least 1 proven edge | Backtesting shows positive EV |
| Paper trading | 3+ days profitable | Simulated returns |
| Win rate | >55% on paper trades | Track all simulated positions |

### Non-Goals (Out of Scope)
- Automated trading execution (for now - finding edges first)
- Building a trading bot (later phase)
- Deploying real capital (until edge is proven)

---

## 3. Solution Overview

**What are we building?**
A research and analysis system with two parallel tracks:
1. **Arbitrage Scanner** - Detect pair-cost arb, multi-outcome bundles, cross-platform arb
2. **Whale Intelligence** - Track top performers, understand their strategies, build copy signals

**How does it work?**
1. Scan Polymarket markets for mathematical arbitrage opportunities
2. Track top-performing wallets and analyze their patterns
3. Backtest any discovered edges
4. Paper trade to validate
5. Go live when proven

**Key Features:**
1. Pair-cost arb scanner (YES+NO < $1) - guaranteed profit detection
2. Whale tracking with alerts - know when smart money moves
3. Cross-platform comparison (Polymarket vs Kalshi) - price discrepancies
4. Live dashboard - see all opportunities and progress

---

## 4. Strategies to Investigate

Based on research of 95M on-chain transactions:

| Strategy | Risk | Priority | Proven Returns |
|----------|------|----------|----------------|
| Cross-Platform Arb | Near-zero | HIGH | $40M+ extracted yearly |
| Pair Cost Arb | Near-zero | HIGH | Mathematical guarantee |
| Multi-Outcome Bundle | Near-zero | HIGH | Documented |
| Resolution Timing | Medium | HIGH | Correlated market lag |
| Whale Copy-Trading | Medium | MEDIUM | 16.8% vs 0.51% win rate |
| High Probability Bonds | Low | MEDIUM | 1800% annualized potential |

---

## 5. Technical Requirements

### APIs
- Gamma API: `gamma-api.polymarket.com` (markets, prices)
- Data API: `data-api.polymarket.com` (positions, trades, P&L)
- CLOB API: `clob.polymarket.com` (order books)
- Kalshi API: TBD (needs account)

### Tools
- PolyTrack (FREE) - Whale tracking, alerts
- Dune Analytics (Free tier) - Historical queries
- Python scripts for scanning and analysis

### Existing Assets
- Polymarket analysis skill with scripts
- Whale profile fetcher
- Basic analysis script

---

## 6. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Arb windows too fast | High | High | Focus on less competitive opportunities |
| API rate limits | Medium | Medium | Implement caching, respect limits |
| Kalshi geo-restriction | Medium | High | VPN or focus on single-platform arb |
| Whale strategies change | Medium | Medium | Continuous monitoring, adapt |

---

## 7. Timeline & Phases

### Phase 1: Building (Current) - Feb 3-7
- [x] Research complete
- [ ] Pair-cost arb scanner
- [ ] Multi-outcome bundle scanner
- [ ] Whale tracking setup
- [ ] Cross-platform research (pending Kalshi)

### Phase 2: Backtesting - Feb 7-14
- [ ] Historical arb opportunity analysis
- [ ] Whale copy simulation
- [ ] Edge validation

### Phase 3: Paper Trading - Feb 14-21
- [ ] Simulate trades for 3+ days
- [ ] Track win rate and returns
- [ ] Refine strategy

### Phase 4: Live Trading - Feb 21+
- [ ] Deploy with real capital (if proven)
- [ ] Start small, scale up
- [ ] Continuous monitoring

---

## 8. Open Questions

- [x] What Sharpe ratio threshold? → >1.5
- [x] Minimum trades for significance? → 30+
- [x] Minimum edge worth pursuing? → 3% (low risk) to 30% (higher risk)
- [ ] Kalshi geo-restrictions for Deadly?
- [ ] Best time windows for arb (when books are thin)?

---

## 9. Decisions Log

| Date | Decision | Rationale | Decided By |
|------|----------|-----------|------------|
| 2026-02-03 | Focus on arb + whales parallel | Both have proven returns | Deadly |
| 2026-02-03 | Sharpe >1.5, 30+ trades | Statistical significance | Deadly |
| 2026-02-03 | Paper trade before live | Prove edge first | Deadly |
| 2026-02-03 | Kalshi account needed | Cross-platform arb | Deadly |

---

## Appendix

### Tracked Whales
| Name | Wallet | Profit | Specialty |
|------|--------|--------|-----------|
| Domer | 0x9d84c...dc1344 | $1M+ | Politics/LP |
| Flipadelphia | 0x44886...99e319 | $250K+ | US Elections |
| sigh | 0x6b3d2...76dd | $200K+ | Geopolitics |
| Verrissimus | 0x9b979...55e12 | Unknown | Sports |
| Fredi9999 | TBD | $85M | Info Arb |

### Research Sources
- ChainCatcher 6 Strategies Report (95M tx analysis)
- PolyTrack whale tracking
- DataWallet strategy guide
- Academic research from IMDEA Networks Institute

---

*This is a living document. Updated as requirements evolve.*
