#!/usr/bin/env python3
"""
BT-001: Collect resolved HPB (High Probability Bond) markets
Finds markets where any outcome hit 95%+ before resolution.
"""

import json
import requests
import time
from datetime import datetime, timedelta
import sys

# Unbuffered output
sys.stdout.reconfigure(line_buffering=True)

GAMMA_API = "https://gamma-api.polymarket.com"
CLOB_API = "https://clob.polymarket.com"

def get_closed_markets(min_volume=5000, days_back=90):
    """Get recently closed markets with decent volume."""
    cutoff = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    
    all_markets = []
    offset = 0
    limit = 100
    
    while True:
        url = f"{GAMMA_API}/markets?closed=true&limit={limit}&offset={offset}&order=closedTime&ascending=false"
        print(f"Fetching markets offset={offset}...")
        
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            markets = resp.json()
        except Exception as e:
            print(f"Error fetching markets: {e}")
            break
        
        if not markets:
            break
            
        for m in markets:
            closed_time = m.get("closedTime")
            if not closed_time:
                continue
            
            # Check if within date range
            if closed_time[:10] < cutoff:
                # Past our date range, stop
                return all_markets
            
            # Filter by volume
            vol = m.get("volumeNum", 0) or 0
            if vol >= min_volume:
                all_markets.append(m)
        
        offset += limit
        time.sleep(0.3)  # Rate limiting
        
        # Safety limit
        if offset > 2000:
            break
    
    return all_markets

def get_price_history(condition_id):
    """Get price history for a market."""
    url = f"{CLOB_API}/prices-history?market={condition_id}&interval=all&fidelity=60"
    
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data.get("history", [])
    except Exception as e:
        print(f"  Error fetching price history: {e}")
        return []

def analyze_market(market):
    """Analyze if market qualifies as HPB (95%+ at some point)."""
    condition_id = market.get("conditionId")
    if not condition_id:
        return None
    
    # Get price history
    history = get_price_history(condition_id)
    
    if not history:
        return None
    
    # Parse outcomes
    try:
        outcomes = json.loads(market.get("outcomes", "[]"))
        outcome_prices = json.loads(market.get("outcomePrices", "[]"))
    except:
        outcomes = []
        outcome_prices = []
    
    if len(outcomes) != 2:
        # Only binary markets for HPB
        return None
    
    # Find max price for each outcome
    max_prices = {outcomes[0]: 0, outcomes[1]: 0}
    price_at_95 = {outcomes[0]: None, outcomes[1]: None}
    
    for point in history:
        prices = point.get("prices", [])
        if len(prices) >= 2:
            p0 = float(prices[0]) if prices[0] else 0
            p1 = float(prices[1]) if prices[1] else 0
            
            if p0 > max_prices[outcomes[0]]:
                max_prices[outcomes[0]] = p0
            if p1 > max_prices[outcomes[1]]:
                max_prices[outcomes[1]] = p1
            
            # Track when it first hit 95%
            if p0 >= 0.95 and price_at_95[outcomes[0]] is None:
                price_at_95[outcomes[0]] = {"time": point.get("t"), "price": p0}
            if p1 >= 0.95 and price_at_95[outcomes[1]] is None:
                price_at_95[outcomes[1]] = {"time": point.get("t"), "price": p1}
    
    # Check if any outcome hit 95%+
    hpb_outcome = None
    hpb_max_price = 0
    
    for outcome in outcomes:
        if max_prices[outcome] >= 0.95:
            if max_prices[outcome] > hpb_max_price:
                hpb_outcome = outcome
                hpb_max_price = max_prices[outcome]
    
    if not hpb_outcome:
        return None
    
    # Determine actual resolution
    final_prices = []
    try:
        final_prices = [float(p) if p else 0 for p in outcome_prices]
    except:
        pass
    
    winning_outcome = None
    if len(final_prices) == 2:
        if final_prices[0] == 1:
            winning_outcome = outcomes[0]
        elif final_prices[1] == 1:
            winning_outcome = outcomes[1]
    
    # Did the favorite (95%+) win?
    favorite_won = (winning_outcome == hpb_outcome)
    
    return {
        "market_id": market.get("id"),
        "condition_id": condition_id,
        "question": market.get("question"),
        "slug": market.get("slug"),
        "closed_time": market.get("closedTime"),
        "volume": market.get("volumeNum"),
        "outcomes": outcomes,
        "hpb_outcome": hpb_outcome,
        "hpb_max_probability": round(hpb_max_price * 100, 2),
        "first_95_timestamp": price_at_95.get(hpb_outcome, {}).get("time") if price_at_95.get(hpb_outcome) else None,
        "winning_outcome": winning_outcome,
        "favorite_won": favorite_won,
        "resolution": "EXPECTED" if favorite_won else "UPSET",
        "final_prices": final_prices
    }

def main():
    print("=" * 60)
    print("BT-001: Collecting resolved HPB markets (90 days)")
    print("=" * 60)
    
    # Get closed markets
    print("\nFetching closed markets...")
    markets = get_closed_markets(min_volume=5000, days_back=90)
    print(f"Found {len(markets)} closed markets with volume > $5000")
    
    # Analyze each market for HPB qualification
    hpb_markets = []
    
    for i, market in enumerate(markets):
        question = market.get("question", "")[:50]
        print(f"[{i+1}/{len(markets)}] Analyzing: {question}...")
        
        result = analyze_market(market)
        
        if result:
            hpb_markets.append(result)
            status = "✓ EXPECTED" if result["favorite_won"] else "✗ UPSET"
            print(f"  -> HPB FOUND: {result['hpb_max_probability']}% favorite {status}")
        
        time.sleep(0.2)  # Rate limiting
    
    # Summary
    print("\n" + "=" * 60)
    print(f"RESULTS: Found {len(hpb_markets)} HPB markets")
    print("=" * 60)
    
    wins = sum(1 for m in hpb_markets if m["favorite_won"])
    losses = len(hpb_markets) - wins
    
    if hpb_markets:
        win_rate = (wins / len(hpb_markets)) * 100
        print(f"Favorites won: {wins} ({win_rate:.1f}%)")
        print(f"Favorites lost (upsets): {losses}")
    
    # Find notable upsets
    upsets = [m for m in hpb_markets if not m["favorite_won"]]
    if upsets:
        print("\nNOTABLE UPSETS (95%+ favorites that lost):")
        for u in upsets[:10]:
            print(f"  - {u['question'][:60]}")
            print(f"    {u['hpb_outcome']} was {u['hpb_max_probability']}% but lost to {u['winning_outcome']}")
    
    # Save results
    output = {
        "generated": datetime.now().isoformat(),
        "criteria": {
            "min_volume": 5000,
            "days_back": 90,
            "min_probability": 0.95
        },
        "summary": {
            "total_markets": len(hpb_markets),
            "favorites_won": wins,
            "favorites_lost": losses,
            "win_rate": round(win_rate, 2) if hpb_markets else 0
        },
        "markets": hpb_markets
    }
    
    output_path = "data/resolved-hpb-markets.json"
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"\n✓ Saved to {output_path}")
    return len(hpb_markets)

if __name__ == "__main__":
    count = main()
    sys.exit(0 if count >= 50 else 1)
