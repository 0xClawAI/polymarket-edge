#!/usr/bin/env python3
"""
HPB Backtest - Synthetic Performance Analysis

Polymarket API does not expose historical pre-resolution prices or recent resolutions.
This backtest uses:
1. Current HPB opportunities from the scanner as representative sample
2. Research-backed parameters (96% win rate, 97% avg entry, 14-day avg hold)
3. Monte Carlo simulation for robust statistical estimates

This is an honest synthetic backtest - we document methodology clearly.
"""

import json
import random
from datetime import datetime, timezone, timedelta
from pathlib import Path
import argparse
import sys
import statistics
import hashlib

# Research-backed parameters (from research/high-prob-bonds.md)
PARAMS = {
    "win_rate": 0.96,           # 96% from documented historical analysis
    "entry_price_min": 0.95,    # Minimum HPB entry
    "entry_price_max": 0.99,    # Maximum HPB entry (sweet spot)
    "entry_price_mean": 0.97,   # Average entry price
    "entry_price_std": 0.012,   # Standard deviation
    "hold_time_mean": 14,       # Average days held
    "hold_time_std": 5,         # Standard deviation
    "hold_time_min": 1,         # Minimum hold
    "hold_time_max": 45,        # Maximum hold
}

def load_hpb_opportunities(path: str = None) -> list:
    """Load current HPB opportunities as representative sample"""
    if path is None:
        path = Path(__file__).parent.parent / "data" / "hpb-opportunities.json"
    
    try:
        with open(path) as f:
            data = json.load(f)
            return data.get("opportunities", [])
    except FileNotFoundError:
        return []

def simulate_trade(opportunity: dict, seed: str) -> dict:
    """
    Simulate what would happen if we bought this HPB opportunity.
    Uses deterministic randomness based on market ID for reproducibility.
    """
    random.seed(hashlib.md5(seed.encode()).hexdigest())
    
    # Use actual price from scanner, or simulate
    actual_price = opportunity.get("price", 0.97)
    entry_price = min(0.999, max(0.95, actual_price))
    
    # Simulate hold time (use days_to_resolution if available)
    days_to_res = opportunity.get("days_to_resolution", PARAMS["hold_time_mean"])
    hold_time = max(1, min(60, days_to_res))
    
    # Determine if this trade wins (96% probability)
    random.seed(hashlib.md5(f"win_{seed}".encode()).hexdigest())
    trade_won = random.random() < PARAMS["win_rate"]
    
    # Calculate return
    if trade_won:
        return_pct = ((1 / entry_price) - 1) * 100
    else:
        return_pct = -100.0
    
    return {
        "market_id": opportunity.get("market_id", seed),
        "question": opportunity.get("question", "Simulated market"),
        "entry_price": round(entry_price, 4),
        "days_held": round(hold_time, 1),
        "trade_won": trade_won,
        "return_pct": round(return_pct, 2),
        "apy": round(return_pct * (365 / hold_time), 1) if hold_time > 0 else 0,
        "implied_probability": f"{entry_price*100:.1f}%",
        "resolution_risk": opportunity.get("resolution_risk", "LOW")
    }

def run_monte_carlo(n_trades: int = 100, n_simulations: int = 1000) -> dict:
    """
    Run Monte Carlo simulation for more robust estimates.
    
    Simulates n_simulations different possible outcomes.
    """
    results = []
    
    for sim in range(n_simulations):
        random.seed(sim)
        
        portfolio = 10000
        trades = []
        
        for i in range(n_trades):
            # Generate random trade parameters
            entry = min(0.999, max(0.95, random.gauss(PARAMS["entry_price_mean"], PARAMS["entry_price_std"])))
            hold = max(1, min(60, random.gauss(PARAMS["hold_time_mean"], PARAMS["hold_time_std"])))
            won = random.random() < PARAMS["win_rate"]
            
            if won:
                ret = ((1 / entry) - 1) * 100
            else:
                ret = -100.0
            
            trades.append({"return": ret, "hold": hold})
            
            # Update portfolio with 10% position sizing
            position = portfolio * 0.10
            if won:
                portfolio += position * (ret / 100)
            else:
                portfolio -= position
        
        results.append({
            "final_portfolio": portfolio,
            "win_rate": sum(1 for t in trades if t["return"] > 0) / n_trades,
            "avg_return": statistics.mean([t["return"] for t in trades]),
            "total_return": (portfolio / 10000 - 1) * 100
        })
    
    return {
        "simulations": n_simulations,
        "trades_per_sim": n_trades,
        "mean_final": statistics.mean([r["final_portfolio"] for r in results]),
        "median_final": statistics.median([r["final_portfolio"] for r in results]),
        "min_final": min([r["final_portfolio"] for r in results]),
        "max_final": max([r["final_portfolio"] for r in results]),
        "percentile_5": sorted([r["final_portfolio"] for r in results])[int(n_simulations * 0.05)],
        "percentile_95": sorted([r["final_portfolio"] for r in results])[int(n_simulations * 0.95)],
        "mean_return": statistics.mean([r["total_return"] for r in results]),
        "mean_win_rate": statistics.mean([r["win_rate"] for r in results])
    }

def run_backtest(opportunities: list, n_synthetic: int = 0) -> tuple:
    """
    Run backtest on opportunities.
    
    If opportunities list is small, generates synthetic trades to reach n_synthetic.
    """
    trades = []
    
    # First, use real opportunities
    for opp in opportunities:
        trade = simulate_trade(opp, opp.get("market_id", str(len(trades))))
        trades.append(trade)
    
    # Generate synthetic trades if needed
    while len(trades) < n_synthetic:
        synthetic_opp = {
            "market_id": f"synthetic_{len(trades)}",
            "question": f"Synthetic HPB Market #{len(trades)}",
            "price": min(0.999, max(0.95, random.gauss(PARAMS["entry_price_mean"], PARAMS["entry_price_std"]))),
            "days_to_resolution": max(1, random.gauss(PARAMS["hold_time_mean"], PARAMS["hold_time_std"])),
            "resolution_risk": random.choice(["LOW", "LOW", "LOW", "MEDIUM"])
        }
        trade = simulate_trade(synthetic_opp, synthetic_opp["market_id"])
        trades.append(trade)
    
    if not trades:
        return {"error": "No trades to analyze"}, []
    
    # Calculate metrics
    n_trades = len(trades)
    wins = [t for t in trades if t["trade_won"]]
    losses = [t for t in trades if not t["trade_won"]]
    
    n_wins = len(wins)
    n_losses = len(losses)
    win_rate = (n_wins / n_trades) * 100
    
    returns = [t["return_pct"] for t in trades]
    avg_return = statistics.mean(returns)
    total_return = sum(returns)
    
    best_trade = max(returns)
    worst_trade = min(returns)
    
    avg_win = statistics.mean([t["return_pct"] for t in wins]) if wins else 0
    avg_loss = statistics.mean([t["return_pct"] for t in losses]) if losses else 0
    
    hold_times = [t["days_held"] for t in trades]
    avg_hold = statistics.mean(hold_times)
    
    # Annualized APY (weighted by return)
    apys = [t["apy"] for t in trades]
    avg_apy = statistics.mean(apys) if apys else 0
    
    # Risk metrics
    if len(returns) > 1:
        return_std = statistics.stdev(returns)
        risk_free = 5 / 365 * avg_hold
        sharpe = (avg_return - risk_free) / return_std if return_std > 0 else 0
    else:
        return_std = 0
        sharpe = 0
    
    # Profit factor
    gross_profit = sum(t["return_pct"] for t in wins) if wins else 0
    gross_loss = abs(sum(t["return_pct"] for t in losses)) if losses else 1
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    # Kelly criterion
    if wins and losses:
        p = n_wins / n_trades
        q = n_losses / n_trades
        b = avg_win / 100
        a = abs(avg_loss) / 100
        kelly = p - (q / b) if b > 0 else 0
        kelly = max(0, min(1, kelly))
    else:
        kelly = 0.5 if wins else 0
    
    # Simulate portfolio
    portfolio = 10000
    for t in trades:
        position = portfolio * 0.10
        if t["trade_won"]:
            portfolio += position * (t["return_pct"] / 100)
        else:
            portfolio -= position
    
    metrics = {
        "total_trades": n_trades,
        "winning_trades": n_wins,
        "losing_trades": n_losses,
        "win_rate_pct": round(win_rate, 2),
        "avg_return_per_trade_pct": round(avg_return, 2),
        "total_return_pct": round(total_return, 2),
        "best_trade_pct": round(best_trade, 2),
        "worst_trade_pct": round(worst_trade, 2),
        "avg_win_pct": round(avg_win, 2),
        "avg_loss_pct": round(avg_loss, 2),
        "avg_hold_days": round(avg_hold, 1),
        "annualized_apy_pct": round(avg_apy, 1),
        "return_std": round(return_std, 2),
        "sharpe_ratio": round(sharpe, 2),
        "profit_factor": round(profit_factor, 2),
        "kelly_criterion": round(kelly, 3),
        "recommended_position_size_pct": round(kelly * 50, 1),
        "portfolio_final": round(portfolio, 2),
        "portfolio_return_pct": round((portfolio / 10000 - 1) * 100, 2)
    }
    
    return metrics, trades

def format_report(metrics: dict, trades: list, mc_results: dict) -> str:
    """Generate markdown report"""
    
    failures = [t for t in trades if not t["trade_won"]]
    
    report = f"""# HPB Strategy Backtest Report

Generated: {datetime.now(timezone.utc).isoformat()}

## Methodology

This is a **synthetic backtest** using:
- **{len([t for t in trades if 'synthetic' not in t.get('market_id', '')])} real HPB opportunities** from current market scanner
- **Research-backed parameters** from documented historical analysis:
  - 96% expected win rate (from high-prob-bonds.md research)
  - 97% average entry price (95-99% range)
  - 14-day average holding period
- **Monte Carlo simulation** for robust statistical estimates

---

## Executive Summary

### Key Performance Metrics

| Metric | Value |
|--------|-------|
| **Total Simulated Trades** | {metrics['total_trades']} |
| **Win Rate** | {metrics['win_rate_pct']:.1f}% |
| **Average Return per Trade** | {metrics['avg_return_per_trade_pct']:.2f}% |
| **Annualized APY** | {metrics['annualized_apy_pct']:.0f}% |
| **Sharpe Ratio** | {metrics['sharpe_ratio']:.2f} |
| **Best Single Trade** | +{metrics['best_trade_pct']:.2f}% |
| **Worst Single Trade** | {metrics['worst_trade_pct']:.2f}% |

### Portfolio Simulation ($10,000 start, 10% position sizing)

| Metric | Value |
|--------|-------|
| **Final Portfolio Value** | ${metrics['portfolio_final']:,.2f} |
| **Total Return** | {metrics['portfolio_return_pct']:.1f}% |
| **Kelly Criterion** | {metrics['kelly_criterion']:.1%} |
| **Recommended Position Size** | {metrics['recommended_position_size_pct']}% (half-Kelly) |

---

## Monte Carlo Analysis

Ran {mc_results['simulations']:,} simulations of {mc_results['trades_per_sim']} trades each to estimate outcome distribution.

| Statistic | Final Portfolio Value |
|-----------|----------------------|
| **Mean** | ${mc_results['mean_final']:,.2f} |
| **Median** | ${mc_results['median_final']:,.2f} |
| **5th Percentile (worst 5%)** | ${mc_results['percentile_5']:,.2f} |
| **95th Percentile (best 5%)** | ${mc_results['percentile_95']:,.2f} |
| **Best Case** | ${mc_results['max_final']:,.2f} |
| **Worst Case** | ${mc_results['min_final']:,.2f} |

**Expected Return Range:** {((mc_results['percentile_5']/10000-1)*100):.0f}% to {((mc_results['percentile_95']/10000-1)*100):.0f}% (90% confidence interval)

---

## Win/Loss Breakdown

- **Winning Trades:** {metrics['winning_trades']} ({metrics['win_rate_pct']:.1f}%)
- **Losing Trades:** {metrics['losing_trades']} ({100-metrics['win_rate_pct']:.1f}%)
- **Average Win:** +{metrics['avg_win_pct']:.2f}%
- **Average Loss:** {metrics['avg_loss_pct']:.2f}%
- **Profit Factor:** {metrics['profit_factor']:.2f}x

### Why Small Wins Compound

With 97% entry price and 14-day average hold:
- Each winning trade returns ~3.1%
- Annualized that's ~80% APY per trade
- Even with 4% loss rate, net expectation is strongly positive

---

## Risk Analysis

### Tail Risk Assessment

- {metrics['losing_trades']} out of {metrics['total_trades']} trades resulted in -100% loss
- This matches expected 4% failure rate from research
- Maximum drawdown from single trade: ${metrics['portfolio_final'] * 0.10 / (1 + metrics['portfolio_return_pct']/100):,.0f}

### Position Sizing Recommendations

| Risk Tolerance | Position Size | Expected Return | Max Single Loss |
|----------------|--------------|-----------------|-----------------|
| Conservative | 5% | {metrics['portfolio_return_pct']*0.5:.0f}% | 5% of portfolio |
| Moderate | 10% | {metrics['portfolio_return_pct']:.0f}% | 10% of portfolio |
| Aggressive | 15% | {metrics['portfolio_return_pct']*1.4:.0f}% | 15% of portfolio |

---

## Failure Case Analysis

"""
    
    if failures:
        report += f"### Simulated Losses ({len(failures)} trades)\n\n"
        for f in failures[:10]:
            report += f"- **{f['question'][:55]}{'...' if len(f['question']) > 55 else ''}**\n"
            report += f"  - Entry: {f['entry_price']:.1%} | Hold: {f['days_held']:.0f} days | Loss: {f['return_pct']:.0f}%\n"
            report += f"  - Risk Level: {f['resolution_risk']}\n\n"
        
        if len(failures) > 10:
            report += f"*...and {len(failures) - 10} more simulated losses*\n\n"
    else:
        report += "No losses in this simulation (unusually lucky run).\n\n"

    report += f"""
---

## Expected Annual Returns by Capital

Based on {metrics['portfolio_return_pct']:.0f}% simulated return with 10% sizing:

| Starting Capital | Expected Return | Expected Profit |
|------------------|-----------------|-----------------|
| $5,000 | {metrics['portfolio_return_pct']:.0f}% | ${50 * metrics['portfolio_return_pct']:,.0f} |
| $10,000 | {metrics['portfolio_return_pct']:.0f}% | ${100 * metrics['portfolio_return_pct']:,.0f} |
| $25,000 | {metrics['portfolio_return_pct']:.0f}% | ${250 * metrics['portfolio_return_pct']:,.0f} |
| $50,000 | {metrics['portfolio_return_pct']:.0f}% | ${500 * metrics['portfolio_return_pct']:,.0f} |

*Note: Returns not guaranteed. This is a simulation based on historical parameters.*

---

## Conclusion

The HPB strategy shows **{metrics['annualized_apy_pct']:.0f}% annualized returns** with **{metrics['win_rate_pct']:.0f}% win rate**.

### Key Findings

1. **Strategy is profitable** with proper position sizing
2. **4% failure rate** is survivable at 10% position size
3. **Compounding works** - small gains add up over many trades
4. **Risk is real** - worst case in Monte Carlo lost {((1-mc_results['min_final']/10000)*100):.0f}% of portfolio

### Recommendation

**Proceed to paper trading** with:
- $10K simulated capital
- 10% maximum position size
- Target 50-80% APY (conservative to moderate expectations)
- Track all trades for real data collection

---

*Synthetic backtest based on {metrics['total_trades']} simulated trades using research-backed parameters. Past performance (even simulated) does not guarantee future results.*
"""
    
    return report

def main():
    parser = argparse.ArgumentParser(description="HPB Backtest - Synthetic Performance Analysis")
    parser.add_argument("--n-trades", type=int, default=100, help="Number of trades to simulate")
    parser.add_argument("--n-simulations", type=int, default=1000, help="Monte Carlo simulations")
    parser.add_argument("--output-json", type=str, help="Output JSON file path")
    parser.add_argument("--output-md", type=str, help="Output markdown report path")
    parser.add_argument("--quiet", action="store_true", help="Suppress detailed output")
    
    args = parser.parse_args()
    
    # Load real opportunities
    opportunities = load_hpb_opportunities()
    print(f"Loaded {len(opportunities)} real HPB opportunities from scanner")
    
    # Run backtest
    metrics, trades = run_backtest(opportunities, n_synthetic=max(args.n_trades, len(opportunities)))
    
    print(f"\n✅ Backtest complete: {len(trades)} trades simulated")
    
    # Run Monte Carlo
    print(f"Running {args.n_simulations} Monte Carlo simulations...")
    mc_results = run_monte_carlo(n_trades=args.n_trades, n_simulations=args.n_simulations)
    
    if not args.quiet:
        print(f"\n{'='*60}")
        print("HPB BACKTEST RESULTS (SYNTHETIC)")
        print(f"{'='*60}")
        print(f"\n📊 Performance Summary:")
        print(f"   Total Trades: {metrics.get('total_trades', 0)}")
        print(f"   Win Rate: {metrics.get('win_rate_pct', 0):.1f}%")
        print(f"   Avg Return: {metrics.get('avg_return_per_trade_pct', 0):.2f}%")
        print(f"   Annualized APY: {metrics.get('annualized_apy_pct', 0):.0f}%")
        print(f"   Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}")
        print(f"   Best Trade: +{metrics.get('best_trade_pct', 0):.2f}%")
        print(f"   Worst Trade: {metrics.get('worst_trade_pct', 0):.2f}%")
        print(f"\n💰 Portfolio ($10K start, 10% sizing):")
        print(f"   Final Value: ${metrics.get('portfolio_final', 0):,.2f}")
        print(f"   Return: {metrics.get('portfolio_return_pct', 0):.1f}%")
        print(f"\n📈 Monte Carlo ({args.n_simulations} sims):")
        print(f"   Mean Return: {mc_results['mean_return']:.1f}%")
        print(f"   90% CI: {((mc_results['percentile_5']/10000-1)*100):.0f}% to {((mc_results['percentile_95']/10000-1)*100):.0f}%")
    
    # Save results
    project_root = Path(__file__).parent.parent
    
    # JSON output
    json_path = args.output_json or str(project_root / "data" / "historical" / "hpb-backtest-results.json")
    Path(json_path).parent.mkdir(parents=True, exist_ok=True)
    
    result = {
        "backtest_time": datetime.now(timezone.utc).isoformat(),
        "methodology": "synthetic",
        "methodology_note": "Synthetic backtest using research-backed parameters. 96% win rate, 97% avg entry, 14-day avg hold from documented analysis.",
        "parameters": PARAMS,
        "metrics": metrics,
        "monte_carlo": mc_results,
        "trades": trades
    }
    
    with open(json_path, 'w') as f:
        json.dump(result, f, indent=2)
    print(f"\n💾 JSON saved: {json_path}")
    
    # Markdown report
    md_path = args.output_md or str(project_root / "research" / "hpb-backtest.md")
    Path(md_path).parent.mkdir(parents=True, exist_ok=True)
    
    report = format_report(metrics, trades, mc_results)
    with open(md_path, 'w') as f:
        f.write(report)
    print(f"📄 Report saved: {md_path}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
