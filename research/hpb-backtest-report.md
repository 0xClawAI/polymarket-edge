# HPB Strategy Backtest Report

**Task:** BT-002  
**Generated:** 2026-02-04  
**Analyst:** HPB Backtester (subagent)

---

## Executive Summary

**VERDICT: ❌ STRATEGY NOT VIABLE**

The High Probability Bonds (HPB) strategy—buying 95%+ favorites—**loses money** based on 195 resolved markets from the past 90 days.

| Metric | Value |
|--------|-------|
| Markets Analyzed | 195 |
| Win Rate | 89.74% |
| Required Win Rate | 96.0% |
| Expected Value/Trade | **-6.52%** |
| Simulated Portfolio Return | **-6.60%** |

---

## The Math Problem

The HPB strategy has an asymmetric payoff:
- **Win:** +4.17% (buy at 96¢, sell at $1.00)
- **Loss:** -100% (buy at 96¢, get $0)

To break even, you need the win rate to satisfy:

```
0.96 = win_rate × 1.0417 + (1 - win_rate) × 0
Required win rate: 96.0%
```

**Observed win rate: 89.74%** — a 6.26% shortfall.

---

## Simulated Returns

Starting with $10,000 and betting equally on all 195 markets:

| Category | Amount |
|----------|--------|
| Capital per trade | $51.28 |
| Wins (175 trades × $2.14) | +$365.12 |
| Losses (20 trades × $51.28) | -$1,025.60 |
| **Net P&L** | **-$660.48** |
| Final Value | $9,339.52 |
| Return | -6.60% |

**Annualized:** -115.47% (assuming 14-day average holding period)

---

## Upset Analysis

20 out of 195 markets (10.26%) saw the 95%+ favorite lose.

### Upsets by Category

| Category | Count | % of Upsets |
|----------|-------|-------------|
| Weather exact match | 11 | 55% |
| Earnings miss | 2 | 10% |
| Trump said phrase | 2 | 10% |
| Politics unexpected | 2 | 10% |
| Sports underdog | 2 | 10% |
| Other | 1 | 5% |

### Notable Upsets

1. **Uber (UBER) missed earnings** — $21.8K volume
2. **Yum! Brands (YUM) missed earnings** — $9.1K volume
3. **Trump said "Fake News" during signing** — $30K volume (market bet NO)
4. **NYC temperature hit 32-33°F exactly** — $50.5K volume
5. **Seoul temperature hit 7°C or higher** — $17.6K volume

### Weather Markets: The Silent Killer

Weather "exact match" markets (e.g., "Will it be exactly 32°F?") represent **55% of all upsets** despite being designed as "safe" NO bets. The issue: weather is inherently unpredictable, and exact-degree markets resolve YES ~10% of the time.

---

## Breakeven Analysis

| Scenario | Entry Price | Win Return | Required Win Rate | Viable? |
|----------|-------------|------------|-------------------|---------|
| Current | 96¢ | 4.17% | 96.0% | ❌ |
| Conservative | 97¢ | 3.09% | 97.0% | ❌ |
| Aggressive | 95¢ | 5.26% | 95.0% | ❌ |
| Very Aggressive | 90¢ | 11.11% | 90.0% | ⚠️ Maybe |

To match the observed 89.74% win rate, you'd need entries at **~89-90¢**, which are rare for "95%+ favorites."

---

## Kelly Criterion

```
Kelly Fraction = (p × b - q) / b
Where: p = 0.8974, b = 0.0417, q = 0.1026

Kelly = (0.8974 × 0.0417 - 0.1026) / 0.0417
Kelly = (0.0374 - 0.1026) / 0.0417
Kelly = -1.56
```

**Negative Kelly = DO NOT BET**

The Kelly Criterion recommends zero allocation when expected value is negative.

---

## Why HPB Fails

1. **The 96% Threshold Is Too High**
   - To profit buying at 96¢, you need 96% accuracy
   - Markets only deliver ~90% accuracy at this price level
   - The edge is illusory

2. **Upsets Destroy Returns**
   - One loss wipes out 24 wins at 96¢ entry
   - With 10% upset rate, you're constantly climbing out of holes

3. **Market Categories Matter**
   - Weather exact-match: ~15% upset rate (avoid!)
   - Earnings: ~10% miss rate (companies surprise)
   - Politics: Unpredictable edge cases

4. **No Historical Price Data**
   - Can't verify actual entry prices
   - 96¢ is an optimistic assumption
   - Real entries may be worse

---

## Recommendations

### Do NOT Deploy HPB as Designed ❌

The strategy has negative expected value and will lose money over time.

### If You Must Trade HPB, Consider:

1. **Filter Market Types**
   - Exclude weather exact-match markets
   - Exclude earnings markets
   - Focus on sports and unambiguous resolutions
   - This could improve win rate to ~93-95%

2. **Lower Entry Prices**
   - Wait for 90-92¢ entries instead of 96¢
   - Requires patience and may reduce opportunity count
   - Better risk/reward ratio

3. **Position Sizing**
   - Never >5% of portfolio per position
   - Assume any position can go to zero
   - Build in loss buffer

4. **Diversify Edge**
   - HPB alone is not an edge
   - Combine with whale-following or event timing
   - Don't rely on one strategy

---

## Data Quality Notes

- Entry prices estimated at 96¢ (not actual historical data)
- Upset detection uses pattern heuristics
- Polymarket API lacks historical orderbook
- Results are **directionally accurate**, not precise

---

## Conclusion

The High Probability Bonds strategy is **not viable** at standard entry prices. The observed 89.74% win rate falls short of the required 96% breakeven threshold, resulting in negative expected value.

**Next Steps:**
- Complete BT-003 (failure case analysis) to identify filterable categories
- Explore modified HPB with stricter market selection
- Consider alternative strategies (whale following, contrarian NO)

---

*Report generated by HPB Backtester subagent for 0xClaw*
