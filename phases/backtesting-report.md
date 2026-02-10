# Phase Report: Backtesting

**Completed:** 2026-02-04
**Tasks:** 4/4 done

## Summary

### BT-001: Data Collection
- Collected 195 resolved HPB markets (90 days)
- Categories: Weather (71), Sports (42), Political (28), Elon tweets (27), Trump phrases (16), Earnings (9)

### BT-002: Strategy Backtest
- **VERDICT: Unfiltered HPB strategy NOT VIABLE**
- Win rate: 89.74% (need 96%+ for profitability)
- Expected value: -6.52% per trade
- One loss at 96¢ entry wipes 24 wins

### BT-003: Failure Analysis
- **KEY FINDING: Safe categories exist**
- Dangerous: Weather (81.7%), Trump phrases (75%), Earnings (77.8%), Deadlines (50%)
- SAFE: Sports (100%), Political (100%), Elon tweets (100%)
- 97 "safe" markets with 0 upsets historically

### BT-004: Position Sizing
- Built Kelly criterion position sizer with risk adjustments
- Fractional Kelly (25%) for safety
- Adjusts for: time to resolution, liquidity, probability
- Risk levels: LOW → MODERATE → HIGH → EXTREME

## Strategic Conclusion

**Filtered HPB strategy IS viable:**
1. Only trade Sports, Political, and Elon categories
2. Use position sizer for risk-adjusted sizing
3. Never exceed 10% of bankroll per trade
4. Historical win rate on safe categories: 100%

## Handoff to Paper Trading

**Priority 1:** Set up paper trading system with filtered categories
**Priority 2:** Run 2-week simulation with position sizer
**Priority 3:** Track and evaluate results before live trading

## Key Artifacts
- `data/resolved-hpb-markets.json` — Market data
- `data/hpb-backtest-results.json` — Backtest results
- `research/failure-analysis.md` — Category analysis
- `scripts/position-sizer.py` — Position sizing tool
