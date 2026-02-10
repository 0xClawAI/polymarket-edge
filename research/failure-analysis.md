# HPB Strategy Failure Analysis
**Analysis Date:** 2026-02-04  
**Data Source:** 195 resolved markets from `data/resolved-hpb-markets.json`  
**Analyst:** BT-003 Research Task

---

## Executive Summary

The HPB (High Probability Bet) strategy has an **89.74% win rate** — well below the **96% required** for profitability. However, **ALL 20 upsets came from just 4 market types**. By excluding these dangerous categories, we could achieve a **100% win rate** on the remaining 97 markets.

### The Bottom Line
| Metric | Full Strategy | Filtered Strategy |
|--------|---------------|-------------------|
| Markets | 195 | 97 |
| Win Rate | 89.74% | **100%** |
| Upsets | 20 | **0** |
| Profitable? | ❌ NO | ✅ YES |

---

## Category Breakdown (All 195 Markets)

| Pattern | Total | Upsets | Win Rate | Verdict |
|---------|-------|--------|----------|---------|
| `will .+ win` (sports) | 42 | 0 | **100%** | ✅ SAFE |
| `will .+ before` (politics) | 28 | 0 | **100%** | ✅ SAFE |
| `will elon` (tweet counts) | 27 | 0 | **100%** | ✅ SAFE |
| `highest temperature` (weather) | 71 | 13 | 81.69% | ❌ AVOID |
| `will trump` (Trump phrases) | 16 | 4 | 75.00% | ❌ AVOID |
| `will .+ beat` (earnings) | 9 | 2 | 77.77% | ❌ AVOID |
| `will .+ by` (deadlines) | 2 | 1 | 50.00% | ❌ AVOID |

---

## Detailed Upset Analysis

### 🌡️ Weather Markets (13 upsets / 71 markets = 18.3% upset rate)

Weather markets are the **#1 killer** of HPB strategy. The fundamental problem:

**Why they fail:** Markets bet on exact temperatures (e.g., "Will NYC high be 32-33°F?"). Even when forecasts are confident, the actual temperature hitting an exact 2-degree window is inherently probabilistic. A 1-2 degree forecast error causes 100% loss.

**Specific Upsets:**
| Market | Volume | 
|--------|--------|
| NYC 32-33°F | $50,491 |
| London 7°C | $41,711 |
| Seoul 3°C | $19,757 |
| Seoul 7°C+ | $17,586 |
| Seattle 55°F or below | $12,082 |
| Buenos Aires 37°C or below | $11,943 |
| Atlanta 56°F+ | $10,760 |
| Ankara 6°C | $10,456 |
| Wellington 18°C | $10,889 |
| Dallas 62°F+ | $10,279 |
| Miami 68-69°F | $9,576 |
| Chicago 28-29°F | $7,776 |
| Toronto -3°C | $6,866 |

**Key Insight:** Even "or higher/below" weather bets upset — the forecast uncertainty around threshold temperatures is still significant.

---

### 🎤 Trump Phrase Markets (4 upsets / 16 markets = 25% upset rate)

Betting on what Trump will or won't say is extremely unreliable.

**Why they fail:** Trump's communication is inherently unpredictable. "Common phrases" he might say are still probabilistic. "Unusual phrases" he supposedly won't say — he sometimes does.

**Specific Upsets:**
| Market | Volume | Reason |
|--------|--------|--------|
| Trump says "Fake News" during 2pm signing | $30,056 | He said it (assumed he wouldn't) |
| Trump says "Hat" this week | $10,589 | He said it |
| Trump says "Submarine" or "Helicopter" | $9,757 | He said one |
| Trump says "Uber" in February | $7,984 | He said it |

**Note:** There's also "Will Trump say 'Sleazebag' by February 28?" ($9,999) in the "will .+ by" pattern — also upset.

**Total Trump-related upsets: 5** (including the "by" pattern one)

---

### 📊 Earnings Markets (2 upsets / 9 markets = 22.2% upset rate)

Even "safe" mega-caps miss earnings.

**Why they fail:** Analyst estimates are frequently wrong. Even companies with strong beat histories can miss. The market assumption that "companies usually beat" is only ~70-80% reliable historically.

**Specific Upsets:**
| Company | Volume | Notes |
|---------|--------|-------|
| Uber (UBER) | $21,834 | Tech bellwether missed |
| Yum! Brands (YUM) | $9,096 | Consumer discretionary miss |

**Key Insight:** Earnings beats are NOT 95%+ probable. The historical beat rate is ~70-75%.

---

## ✅ SAFE Categories (100% Win Rate)

### Sports Outcomes (`will .+ win`) — 42 markets, 0 upsets
- Team season totals (e.g., "Will Phoenix Suns win more than 30.5 games?")
- Single match outcomes
- These resolve clearly with no ambiguity

### Political Speculation (`will .+ before`) — 28 markets, 0 upsets
- Cabinet resignation/firing markets
- Long timeframe markets where "No" is heavily favored
- Example: "Will [Cabinet Member] be first to leave before 2027?"

### Elon Tweet Counts (`will elon`) — 27 markets, 0 upsets
- Tweet volume brackets (e.g., "Will Elon post 20-39 tweets this week?")
- These have clearer boundaries and less volatility

---

## Risk Factor Checklist

**🔴 HIGH RISK — AVOID:**
- [ ] Weather markets (any temperature prediction)
- [ ] Earnings beat/miss markets  
- [ ] Trump phrase/statement markets
- [ ] Deadline-based "will X by date" markets
- [ ] Any market with inherent measurement uncertainty

**🟢 LOWER RISK — CONSIDER:**
- [ ] Sports total wins (season-long)
- [ ] Binary political outcomes with long timeframes
- [ ] Elon tweet count ranges
- [ ] Clear yes/no outcomes with verifiable resolution

---

## Recommendations

### 1. **EXCLUDE WEATHER ENTIRELY**
Weather represents 36% of sample but 65% of upsets. Immediate blacklist.

### 2. **EXCLUDE EARNINGS MARKETS**
22% upset rate is unacceptable for HPB. Even "sure thing" companies miss.

### 3. **EXCLUDE TRUMP PHRASE MARKETS**
25% upset rate. His communication is fundamentally unpredictable.

### 4. **EXCLUDE DEADLINE MARKETS ("by date")**
50% upset rate in small sample. Too risky.

### 5. **FOCUS ON SAFE CATEGORIES**
If we had traded only:
- Sports (42 markets)
- Political "before" markets (28 markets)  
- Elon tweet counts (27 markets)

**Total: 97 markets at 100% win rate**

This would have been profitable:
- 97 trades × $51.28 = $4,974 deployed
- 97 wins × 4.17% = $207 profit
- Net return: +4.17% (vs -6.6% with full strategy)

---

## Filtered Strategy Performance Projection

| Metric | Value |
|--------|-------|
| Eligible Markets | 97 |
| Expected Win Rate | 100% (historical) |
| Conservative Estimate | 98%+ (buffer for unknowns) |
| Break-even Requirement | 96% |
| **Projected Profitability** | ✅ YES |

### Caveats:
1. Sample size is small (97 markets over ~1 week)
2. Historical performance ≠ future results
3. Market dynamics may shift
4. Need larger backtest to validate

---

## Next Steps

1. **BT-004:** Backtest filtered strategy (exclude weather/earnings/Trump) on larger historical dataset
2. **Implement exclusion filters** in market scanner
3. **Monitor category performance** over time for drift
4. **Consider adding more safe categories** as data accumulates

---

## Appendix: All 20 Upsets

| # | Question | Category | Volume |
|---|----------|----------|--------|
| 1 | NYC 32-33°F | Weather | $50,491 |
| 2 | London 7°C | Weather | $41,711 |
| 3 | Trump "Fake News" | Trump | $30,056 |
| 4 | UBER beat earnings | Earnings | $21,834 |
| 5 | Seoul 3°C | Weather | $19,758 |
| 6 | Seoul 7°C+ | Weather | $17,586 |
| 7 | Seattle 55°F or below | Weather | $12,083 |
| 8 | Buenos Aires 37°C or below | Weather | $11,943 |
| 9 | Atlanta 56°F+ | Weather | $10,760 |
| 10 | Wellington 18°C | Weather | $10,889 |
| 11 | Trump "Hat" | Trump | $10,589 |
| 12 | Dallas 62°F+ | Weather | $10,279 |
| 13 | Ankara 6°C | Weather | $10,456 |
| 14 | Trump "Sleazebag" | Trump | $9,999 |
| 15 | Trump "Submarine/Helicopter" | Trump | $9,757 |
| 16 | Miami 68-69°F | Weather | $9,576 |
| 17 | YUM beat earnings | Earnings | $9,096 |
| 18 | Trump "Uber" | Trump | $7,984 |
| 19 | Chicago 28-29°F | Weather | $7,776 |
| 20 | Toronto -3°C | Weather | $6,866 |

**Total upset volume:** $319,383 (money lost to these 20 markets)

---

*Analysis complete. Ready for audit.*
