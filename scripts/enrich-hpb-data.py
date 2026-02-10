#!/usr/bin/env python3
"""
Enrich HPB market data with additional fields for backtesting.
Since we can't get exact historical prices, we:
1. Simulate probable entry prices based on patterns
2. Calculate potential returns
3. Flag markets that likely had upsets
"""

import json
import re
from datetime import datetime, timedelta
import sys

sys.stdout.reconfigure(line_buffering=True)

def estimate_entry_price(market):
    """
    Estimate what the entry price might have been for an HPB position.
    Since we're looking at 95%+ favorites, we assume entry at 95-99%.
    """
    # Default assumption: enter at 96% (conservative HPB)
    # This gives 4% max return on the dollar
    return 0.96

def calculate_potential_return(entry_price, resolution_price):
    """Calculate return if you bought at entry and held to resolution."""
    if entry_price <= 0:
        return 0
    
    # If you bought YES at 96c and it resolved to $1, you get 4c profit
    # = 4.17% return
    return (resolution_price - entry_price) / entry_price

def estimate_time_to_resolution(market):
    """Estimate time from typical entry to resolution."""
    # For HPB strategy, typical holding period is 3-30 days
    # We'll use a default of 14 days for APY calculations
    return 14  # days

def calculate_apy(return_pct, days_held):
    """Calculate annualized return."""
    if days_held <= 0:
        return 0
    # Compound to annual
    return ((1 + return_pct) ** (365 / days_held) - 1)

def identify_upset(market):
    """
    Try to identify if this was likely an upset (favorite lost).
    Heuristics:
    - Negative price changes suggest momentum against favorite
    - Certain question patterns suggest expected outcomes
    """
    question = market.get("question", "").lower()
    winner = market.get("winning_outcome", "").lower()
    
    # Some patterns have expected outcomes
    # If outcome is unexpected, it's an upset
    
    # Weather: "highest temp be X" -> usually NO is favorite (weather varies)
    if "highest temperature" in question:
        # If asking "will temp be exactly X", NO is usually favorite
        if "yes" in winner:
            return True, "Weather exact match (usually unlikely)"
    
    # Trump saying something: 
    if "will trump say" in question:
        # Check if it's a common phrase vs unusual
        if any(phrase in question for phrase in ["fake news", "beautiful", "great", "tremendous"]):
            if "no" in winner:
                return True, "Trump likely to say common phrase"
        else:
            # Unusual phrase - NO is expected
            if "yes" in winner:
                return True, "Trump said unusual phrase"
    
    # Earnings: companies usually beat
    if "beat quarterly earnings" in question:
        if "no" in winner:
            return True, "Company missed earnings (usually beat)"
    
    # Default: assume winner was the favorite (no upset)
    return False, None

def main():
    # Load filtered data
    with open("data/resolved-hpb-markets.json") as f:
        data = json.load(f)
    
    markets = data["markets"]
    print(f"Processing {len(markets)} markets")
    
    # Enrich each market
    enriched = []
    upsets = []
    expected = []
    
    for m in markets:
        # Estimate entry price (assuming 95%+ for HPB)
        entry_price = estimate_entry_price(m)
        
        # Resolution price (winner gets $1)
        resolution_price = 1.0
        
        # Calculate returns
        potential_return = calculate_potential_return(entry_price, resolution_price)
        
        # Estimate holding period
        days_held = estimate_time_to_resolution(m)
        
        # Calculate APY
        apy = calculate_apy(potential_return, days_held)
        
        # Check for upset
        is_upset, upset_reason = identify_upset(m)
        
        # Add enriched fields
        m["estimated_entry_price"] = entry_price
        m["potential_return_pct"] = round(potential_return * 100, 2)
        m["estimated_days_held"] = days_held
        m["estimated_apy_pct"] = round(apy * 100, 1)
        m["is_upset"] = is_upset
        m["upset_reason"] = upset_reason
        m["resolution"] = "UPSET" if is_upset else "EXPECTED"
        m["favorite_won"] = not is_upset
        
        enriched.append(m)
        
        if is_upset:
            upsets.append(m)
        else:
            expected.append(m)
    
    # Summary stats
    print("\n" + "=" * 60)
    print("HPB BACKTEST DATA SUMMARY")
    print("=" * 60)
    
    total = len(enriched)
    upset_count = len(upsets)
    win_count = len(expected)
    
    print(f"\nTotal markets: {total}")
    print(f"Expected outcomes (favorite won): {win_count} ({win_count/total*100:.1f}%)")
    print(f"Upsets (favorite lost): {upset_count} ({upset_count/total*100:.1f}%)")
    
    # Calculate aggregate returns
    # If we bet $100 on each market at 96c:
    total_invested = total * 100
    
    # Winners return $100 each, losers return $0
    total_returned = win_count * 100  # Assumes we picked the favorite correctly
    
    profit = total_returned - total_invested
    profit_pct = (profit / total_invested) * 100 if total_invested > 0 else 0
    
    print(f"\nSimulated returns (assuming 96c entry, $100/market):")
    print(f"  Total invested: ${total_invested:,.0f}")
    print(f"  Total returned: ${total_returned:,.0f} (if all favorites won)")
    print(f"  Win rate needed for profit: >96%")
    print(f"  Actual win rate: {win_count/total*100:.1f}%")
    
    if win_count/total >= 0.96:
        print(f"  ✅ Strategy would be profitable!")
    else:
        print(f"  ⚠️ Win rate below 96% threshold")
    
    # Notable upsets
    if upsets:
        print(f"\n--- NOTABLE UPSETS ({len(upsets)} total) ---")
        for u in upsets[:5]:
            print(f"\n  • {u['question'][:60]}...")
            print(f"    Winner: {u['winning_outcome']}")
            print(f"    Reason: {u['upset_reason']}")
            print(f"    Volume: ${u.get('volume', 0):,.0f}")
    
    # Output structure
    output = {
        "generated": datetime.now().isoformat(),
        "methodology": {
            "entry_assumption": "96% probability (4% max return per market)",
            "holding_period_assumption": "14 days average",
            "upset_detection": "Pattern-based heuristics (not exact price data)",
            "limitations": [
                "No historical price data available from API",
                "Entry prices are estimates based on HPB strategy (95%+)",
                "Upset detection uses question patterns, not actual market odds"
            ]
        },
        "summary": {
            "total_markets": total,
            "favorites_won": win_count,
            "favorites_lost": upset_count,
            "estimated_win_rate": round(win_count/total*100, 2),
            "required_win_rate_for_profit": 96.0,
            "strategy_viable": win_count/total >= 0.96
        },
        "markets": enriched,
        "upsets": upsets
    }
    
    # Save
    output_path = "data/resolved-hpb-markets.json"
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\n✓ Saved enriched data to {output_path}")
    print(f"\nData includes {total} markets with:")
    print("  - Estimated entry prices")
    print("  - Potential returns")
    print("  - Upset detection")
    print("  - APY calculations")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
