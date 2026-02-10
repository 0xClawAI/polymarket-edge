#!/usr/bin/env python3
"""
Pair Cost Arbitrage Scanner for Polymarket

Scans all active binary markets for opportunities where:
YES price + NO price < $1.00 (guaranteed profit)

Usage:
    python pair-cost-scanner.py [--min-profit 0.01] [--min-depth 100]
"""

import argparse
import json
import sys
from urllib.request import urlopen, Request
from urllib.error import URLError
from datetime import datetime

GAMMA_API = "https://gamma-api.polymarket.com"
CLOB_API = "https://clob.polymarket.com"


def fetch_json(url: str, timeout: int = 30) -> dict | list | None:
    """Fetch JSON from URL."""
    try:
        req = Request(url, headers={"User-Agent": "PolymarketArbScanner/1.0"})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (URLError, json.JSONDecodeError) as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        return None


def get_active_markets(limit: int = 100) -> list:
    """Fetch active binary markets from Gamma API."""
    markets = []
    offset = 0
    
    while True:
        url = f"{GAMMA_API}/markets?active=true&closed=false&limit={limit}&offset={offset}"
        data = fetch_json(url)
        
        if not data:
            break
            
        # Filter for binary markets (2 outcomes)
        for m in data:
            outcomes = m.get('outcomes', '[]')
            if isinstance(outcomes, str):
                try:
                    outcomes = json.loads(outcomes)
                except:
                    outcomes = []
            if len(outcomes) == 2:
                markets.append(m)
        
        if len(data) < limit:
            break
            
        offset += limit
        
        # Safety limit
        if offset > 1000:
            break
    
    return markets


def get_market_prices(market: dict) -> dict | None:
    """Get current prices for a market's outcomes."""
    try:
        # Get outcome prices - it's a JSON array string
        outcome_prices_str = market.get('outcomePrices', '')
        
        # Parse JSON array
        if outcome_prices_str.startswith('['):
            outcome_prices = json.loads(outcome_prices_str)
        else:
            outcome_prices = outcome_prices_str.split(',')
        
        if len(outcome_prices) != 2:
            return None
            
        yes_price = float(outcome_prices[0]) if outcome_prices[0] else None
        no_price = float(outcome_prices[1]) if outcome_prices[1] else None
        
        if yes_price is None or no_price is None:
            return None
            
        return {
            'yes_price': yes_price,
            'no_price': no_price,
            'pair_cost': yes_price + no_price
        }
    except (ValueError, IndexError, json.JSONDecodeError):
        return None


def get_order_book_depth(token_id: str) -> float:
    """Get order book depth for a token."""
    url = f"{CLOB_API}/book?token_id={token_id}"
    data = fetch_json(url)
    
    if not data:
        return 0
    
    # Sum up bid liquidity
    bids = data.get('bids', [])
    total_depth = sum(float(b.get('size', 0)) for b in bids[:5])  # Top 5 levels
    
    return total_depth


def scan_for_arbitrage(min_profit: float = 0.01, min_depth: float = 100) -> list:
    """Scan all markets for pair-cost arbitrage opportunities."""
    
    print(f"Fetching active markets...", file=sys.stderr)
    markets = get_active_markets()
    print(f"Found {len(markets)} binary markets", file=sys.stderr)
    
    opportunities = []
    
    for i, market in enumerate(markets):
        if i % 20 == 0:
            print(f"Scanning market {i+1}/{len(markets)}...", file=sys.stderr)
        
        prices = get_market_prices(market)
        
        if not prices:
            continue
        
        pair_cost = prices['pair_cost']
        profit_margin = 1.0 - pair_cost
        
        # Check if profitable (YES + NO < $1.00)
        if profit_margin >= min_profit:
            # Get market details
            slug = market.get('slug', '')
            question = market.get('question', market.get('title', 'Unknown'))
            volume = float(market.get('volume', 0) or 0)
            liquidity = float(market.get('liquidity', 0) or 0)
            
            # Get token IDs for depth check
            tokens = market.get('clobTokenIds', '').split(',')
            
            opportunity = {
                'market_id': market.get('id'),
                'slug': slug,
                'question': question[:100],
                'yes_price': round(prices['yes_price'], 4),
                'no_price': round(prices['no_price'], 4),
                'pair_cost': round(pair_cost, 4),
                'profit_margin': round(profit_margin * 100, 2),  # As percentage
                'guaranteed_profit_per_dollar': round(profit_margin, 4),
                'volume_24h': volume,
                'liquidity': liquidity,
                'url': f"https://polymarket.com/event/{market.get('eventSlug', slug)}"
            }
            
            # Only include if liquidity meets minimum
            if liquidity >= min_depth or volume >= min_depth * 10:
                opportunities.append(opportunity)
    
    # Sort by profit margin descending
    opportunities.sort(key=lambda x: x['profit_margin'], reverse=True)
    
    return opportunities


def main():
    parser = argparse.ArgumentParser(description="Scan Polymarket for pair-cost arbitrage")
    parser.add_argument('--min-profit', type=float, default=0.01, 
                       help='Minimum profit margin (default: 0.01 = 1%%)')
    parser.add_argument('--min-depth', type=float, default=100,
                       help='Minimum liquidity depth in USD (default: 100)')
    parser.add_argument('--output', type=str, default=None,
                       help='Output file path (default: stdout)')
    parser.add_argument('--json', action='store_true',
                       help='Output as JSON')
    args = parser.parse_args()
    
    print(f"\n🔍 Polymarket Pair-Cost Arbitrage Scanner", file=sys.stderr)
    print(f"   Min profit: {args.min_profit*100:.1f}%", file=sys.stderr)
    print(f"   Min depth: ${args.min_depth}", file=sys.stderr)
    print(f"", file=sys.stderr)
    
    opportunities = scan_for_arbitrage(args.min_profit, args.min_depth)
    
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
        print(f"Found {len(opportunities)} opportunities", file=sys.stderr)
        print(f"{'='*60}\n", file=sys.stderr)
        
        if not opportunities:
            print("No arbitrage opportunities found with current parameters.")
            print("Try lowering --min-profit or --min-depth")
        else:
            for opp in opportunities[:10]:  # Top 10
                print(f"📊 {opp['question']}")
                print(f"   YES: ${opp['yes_price']:.4f} | NO: ${opp['no_price']:.4f}")
                print(f"   Pair cost: ${opp['pair_cost']:.4f}")
                print(f"   💰 Profit margin: {opp['profit_margin']:.2f}%")
                print(f"   Liquidity: ${opp['liquidity']:,.0f}")
                print(f"   {opp['url']}")
                print()
            
            if len(opportunities) > 10:
                print(f"... and {len(opportunities) - 10} more opportunities")


if __name__ == "__main__":
    main()
