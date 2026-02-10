#!/usr/bin/env python3
"""
Multi-Outcome Bundle Arbitrage Scanner for Polymarket

Scans all active multi-outcome markets for opportunities where:
Sum of all outcome prices < $1.00 (guaranteed profit by buying all outcomes)

Usage:
    python bundle-scanner.py [--min-profit 0.01] [--min-depth 100]
"""

import argparse
import json
import sys
from urllib.request import urlopen, Request
from urllib.error import URLError
from datetime import datetime
from collections import defaultdict

GAMMA_API = "https://gamma-api.polymarket.com"


def fetch_json(url: str, timeout: int = 30) -> dict | list | None:
    """Fetch JSON from URL."""
    try:
        req = Request(url, headers={"User-Agent": "PolymarketBundleScanner/1.0"})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (URLError, json.JSONDecodeError) as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        return None


def get_all_markets(limit: int = 100) -> list:
    """Fetch all active markets from Gamma API."""
    markets = []
    offset = 0
    
    while True:
        url = f"{GAMMA_API}/markets?active=true&closed=false&limit={limit}&offset={offset}"
        data = fetch_json(url)
        
        if not data:
            break
            
        markets.extend(data)
        
        if len(data) < limit:
            break
            
        offset += limit
        
        # Safety limit
        if offset > 2000:
            break
    
    return markets


def group_markets_by_event(markets: list) -> dict:
    """Group markets by their parent event (negRiskMarketID only)."""
    events = defaultdict(list)
    
    for m in markets:
        # Only group by negRiskMarketID - this is the reliable grouping for multi-outcome
        neg_risk_id = m.get('negRiskMarketID')
        
        if neg_risk_id:
            # Multi-outcome markets share a negRiskMarketID
            events[neg_risk_id].append(m)
    
    return events


def analyze_event_bundle(markets: list) -> dict | None:
    """Analyze a group of markets that form a complete bundle."""
    if len(markets) < 3:
        return None  # Binary markets handled by pair-cost scanner
    
    total_cost = 0
    outcomes = []
    min_liquidity = float('inf')
    event_title = ""
    event_slug = ""
    
    for m in markets:
        # Get YES price for each outcome
        prices_str = m.get('outcomePrices', '')
        if prices_str.startswith('['):
            try:
                prices = json.loads(prices_str)
            except:
                continue
        else:
            continue
        
        if len(prices) < 1:
            continue
        
        yes_price = float(prices[0])
        liquidity = float(m.get('liquidity', 0) or 0)
        
        outcomes.append({
            'market_id': m.get('id'),
            'title': m.get('groupItemTitle', m.get('question', '')[:50]),
            'yes_price': yes_price,
            'liquidity': liquidity
        })
        
        total_cost += yes_price
        min_liquidity = min(min_liquidity, liquidity)
        
        # Get event info from first market
        if not event_title:
            events = m.get('events', [])
            if events:
                event_title = events[0].get('title', '')
                event_slug = events[0].get('slug', '')
    
    if not outcomes:
        return None
    
    profit_margin = 1.0 - total_cost
    
    return {
        'event_title': event_title[:80],
        'event_slug': event_slug,
        'num_outcomes': len(outcomes),
        'total_cost': round(total_cost, 4),
        'profit_margin': round(profit_margin * 100, 2),
        'guaranteed_profit_per_dollar': round(profit_margin, 4),
        'min_liquidity': min_liquidity,
        'outcomes': outcomes,
        'url': f"https://polymarket.com/event/{event_slug}" if event_slug else ""
    }


def scan_for_bundles(min_profit: float = 0.01, min_depth: float = 100) -> list:
    """Scan all events for bundle arbitrage opportunities."""
    
    print(f"Fetching active markets...", file=sys.stderr)
    markets = get_all_markets()
    print(f"Found {len(markets)} total markets", file=sys.stderr)
    
    # Group by event
    events = group_markets_by_event(markets)
    print(f"Grouped into {len(events)} events", file=sys.stderr)
    
    # Filter for multi-outcome events (3+ outcomes)
    multi_outcome_events = {k: v for k, v in events.items() if len(v) >= 3}
    print(f"Found {len(multi_outcome_events)} multi-outcome events", file=sys.stderr)
    
    opportunities = []
    
    for event_id, event_markets in multi_outcome_events.items():
        analysis = analyze_event_bundle(event_markets)
        
        if not analysis:
            continue
        
        # Check if profitable
        if analysis['profit_margin'] >= min_profit * 100:  # Convert to percentage
            if analysis['min_liquidity'] >= min_depth:
                opportunities.append(analysis)
    
    # Sort by profit margin descending
    opportunities.sort(key=lambda x: x['profit_margin'], reverse=True)
    
    return opportunities


def main():
    parser = argparse.ArgumentParser(description="Scan Polymarket for bundle arbitrage")
    parser.add_argument('--min-profit', type=float, default=0.01, 
                       help='Minimum profit margin (default: 0.01 = 1%%)')
    parser.add_argument('--min-depth', type=float, default=100,
                       help='Minimum liquidity depth in USD (default: 100)')
    parser.add_argument('--output', type=str, default=None,
                       help='Output file path (default: stdout)')
    parser.add_argument('--json', action='store_true',
                       help='Output as JSON')
    args = parser.parse_args()
    
    print(f"\n🔍 Polymarket Multi-Outcome Bundle Scanner", file=sys.stderr)
    print(f"   Min profit: {args.min_profit*100:.1f}%", file=sys.stderr)
    print(f"   Min depth: ${args.min_depth}", file=sys.stderr)
    print(f"", file=sys.stderr)
    
    opportunities = scan_for_bundles(args.min_profit, args.min_depth)
    
    result = {
        'scan_time': datetime.now().isoformat(),
        'parameters': {
            'min_profit_pct': args.min_profit * 100,
            'min_depth_usd': args.min_depth
        },
        'opportunities_found': len(opportunities),
        'opportunities': opportunities
    }
    
    if args.json or args.output:
        output = json.dumps(result, indent=2)
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output)
            print(f"\n✅ Results saved to {args.output}", file=sys.stderr)
        else:
            print(output)
    else:
        # Pretty print
        print(f"\n{'='*60}", file=sys.stderr)
        print(f"Found {len(opportunities)} bundle opportunities", file=sys.stderr)
        print(f"{'='*60}\n", file=sys.stderr)
        
        if not opportunities:
            print("No bundle arbitrage opportunities found with current parameters.")
            print("This is expected - markets are efficiently priced.")
            print("")
            print("Bundle arb is rare because:")
            print("  1. Market makers actively balance prices")
            print("  2. Arbitrage bots close gaps quickly")
            print("  3. Most events have total_cost very close to $1.00")
        else:
            for opp in opportunities[:5]:  # Top 5
                print(f"📊 {opp['event_title']}")
                print(f"   Outcomes: {opp['num_outcomes']}")
                print(f"   Total cost: ${opp['total_cost']:.4f}")
                print(f"   💰 Profit margin: {opp['profit_margin']:.2f}%")
                print(f"   Min liquidity: ${opp['min_liquidity']:,.0f}")
                print(f"   {opp['url']}")
                print()
            
            if len(opportunities) > 5:
                print(f"... and {len(opportunities) - 5} more opportunities")


if __name__ == "__main__":
    main()
