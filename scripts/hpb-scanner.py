#!/usr/bin/env python3
"""
HPB Scanner - High Probability Bonds Finder for Polymarket
Finds markets where YES or NO is trading at 95-99.9% (near-certain outcomes)

Strategy: Buy near-certain outcomes for small guaranteed gains
- APY can be 30-80% depending on lockup period
- Risk: UMA oracle manipulation (avoid ambiguous resolutions)
"""

import json
import requests
from datetime import datetime, timezone
from typing import Optional
import argparse
import sys
from pathlib import Path

# Constants
GAMMA_API_BASE = "https://gamma-api.polymarket.com"
MIN_PROBABILITY = 0.95  # 95%
MAX_PROBABILITY = 0.999  # 99.9%
MIN_LIQUIDITY = 100  # $100 minimum depth

def fetch_markets(limit: int = 100, offset: int = 0) -> list:
    """Fetch active, non-closed markets from Polymarket"""
    url = f"{GAMMA_API_BASE}/markets"
    params = {
        "limit": limit,
        "offset": offset,
        "active": "true",
        "closed": "false"
    }
    
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()

def parse_outcome_prices(outcomes_str: str, prices_str: str) -> list[tuple[str, float]]:
    """Parse outcomes and prices from JSON strings"""
    try:
        outcomes = json.loads(outcomes_str)
        prices = json.loads(prices_str)
        return list(zip(outcomes, [float(p) for p in prices]))
    except (json.JSONDecodeError, ValueError):
        return []

def calculate_apy(current_price: float, end_date: str) -> Optional[float]:
    """
    Calculate implied APY for buying at current_price and holding to resolution
    
    Formula: APY = ((1 / price) - 1) * (365 / days_to_resolution)
    """
    try:
        end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        
        if end_dt <= now:
            return None
            
        days_to_resolution = (end_dt - now).total_seconds() / 86400
        
        if days_to_resolution <= 0 or current_price <= 0 or current_price >= 1:
            return None
        
        # Profit = 1 - price (if outcome is YES)
        # Return = (1 - price) / price
        # Annualized = return * (365 / days)
        profit_per_dollar = (1 / current_price) - 1
        apy = profit_per_dollar * (365 / days_to_resolution)
        
        return round(apy * 100, 2)  # Return as percentage
    except Exception:
        return None

def days_until(end_date: str) -> Optional[float]:
    """Calculate days until resolution"""
    try:
        end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        days = (end_dt - now).total_seconds() / 86400
        return round(days, 1) if days > 0 else None
    except Exception:
        return None

def assess_resolution_risk(description: str) -> str:
    """
    Basic heuristic to assess ambiguity risk
    High risk: vague language, "at discretion", complex conditions
    """
    risk_phrases = [
        "at the discretion",
        "sole discretion", 
        "may be resolved",
        "ambiguity",
        "unclear",
        "judgment"
    ]
    
    desc_lower = description.lower() if description else ""
    risk_count = sum(1 for phrase in risk_phrases if phrase in desc_lower)
    
    if risk_count >= 2:
        return "HIGH"
    elif risk_count == 1:
        return "MEDIUM"
    return "LOW"

def scan_for_hpb(
    min_prob: float = MIN_PROBABILITY,
    max_prob: float = MAX_PROBABILITY,
    min_liquidity: float = MIN_LIQUIDITY,
    max_markets: int = 500
) -> list[dict]:
    """
    Scan all active markets for HPB opportunities
    
    Returns list of opportunities with:
    - market name, slug, url
    - winning outcome + price
    - days to resolution
    - implied APY
    - liquidity
    - resolution risk assessment
    """
    opportunities = []
    offset = 0
    batch_size = 100
    
    print(f"Scanning markets for HPB opportunities ({min_prob*100:.1f}%-{max_prob*100:.1f}%)...")
    
    while offset < max_markets:
        try:
            markets = fetch_markets(limit=batch_size, offset=offset)
            if not markets:
                break
                
            for market in markets:
                # Skip closed markets
                if market.get('closed', True):
                    continue
                    
                # Check liquidity
                liquidity = market.get('liquidityNum', 0) or 0
                if liquidity < min_liquidity:
                    continue
                
                # Parse outcomes and prices
                outcomes_prices = parse_outcome_prices(
                    market.get('outcomes', '[]'),
                    market.get('outcomePrices', '[]')
                )
                
                if not outcomes_prices:
                    continue
                
                # Find high probability outcomes
                for outcome, price in outcomes_prices:
                    if min_prob <= price <= max_prob:
                        end_date = market.get('endDate', '')
                        days_left = days_until(end_date)
                        
                        if days_left is None or days_left <= 0:
                            continue
                        
                        apy = calculate_apy(price, end_date)
                        if apy is None or apy <= 0:
                            continue
                        
                        risk = assess_resolution_risk(market.get('description', ''))
                        
                        opp = {
                            "market_id": market.get('id'),
                            "question": market.get('question', 'Unknown'),
                            "slug": market.get('slug', ''),
                            "url": f"https://polymarket.com/event/{market.get('slug', '')}",
                            "outcome": outcome,
                            "price": round(price, 4),
                            "implied_probability": f"{price*100:.2f}%",
                            "days_to_resolution": days_left,
                            "end_date": end_date[:10] if end_date else "Unknown",
                            "implied_apy": apy,
                            "liquidity_usd": round(liquidity, 2),
                            "volume_24h": market.get('volume24hr', 0),
                            "resolution_risk": risk,
                            "description_snippet": (market.get('description', '')[:200] + "...") if market.get('description') else "",
                            "scanned_at": datetime.now(timezone.utc).isoformat()
                        }
                        
                        opportunities.append(opp)
            
            offset += batch_size
            print(f"  Scanned {offset} markets, found {len(opportunities)} opportunities...")
            
        except requests.RequestException as e:
            print(f"Error fetching markets at offset {offset}: {e}")
            break
    
    # Sort by APY (highest first)
    opportunities.sort(key=lambda x: x['implied_apy'], reverse=True)
    
    return opportunities

def format_opportunity(opp: dict) -> str:
    """Format a single opportunity for display"""
    risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🔴"}.get(opp['resolution_risk'], "⚪")
    
    return f"""
┌─────────────────────────────────────────────────────────
│ {opp['question'][:70]}{'...' if len(opp['question']) > 70 else ''}
├─────────────────────────────────────────────────────────
│ Outcome: {opp['outcome']} @ {opp['implied_probability']}
│ Implied APY: {opp['implied_apy']:.1f}%
│ Days to Resolution: {opp['days_to_resolution']}
│ Liquidity: ${opp['liquidity_usd']:,.0f}
│ 24h Volume: ${opp['volume_24h']:,.0f}
│ Resolution Risk: {risk_emoji} {opp['resolution_risk']}
│ URL: {opp['url']}
└─────────────────────────────────────────────────────────"""

def main():
    parser = argparse.ArgumentParser(description="HPB Scanner - Find High Probability Bonds on Polymarket")
    parser.add_argument("--min-prob", type=float, default=0.95, help="Minimum probability (0-1)")
    parser.add_argument("--max-prob", type=float, default=0.999, help="Maximum probability (0-1)")
    parser.add_argument("--min-liquidity", type=float, default=100, help="Minimum liquidity in USD")
    parser.add_argument("--max-markets", type=int, default=500, help="Maximum markets to scan")
    parser.add_argument("--output", type=str, help="Output JSON file path")
    parser.add_argument("--quiet", action="store_true", help="Suppress detailed output")
    
    args = parser.parse_args()
    
    opportunities = scan_for_hpb(
        min_prob=args.min_prob,
        max_prob=args.max_prob,
        min_liquidity=args.min_liquidity,
        max_markets=args.max_markets
    )
    
    if not args.quiet:
        print(f"\n{'='*60}")
        print(f"HPB SCANNER RESULTS")
        print(f"{'='*60}")
        print(f"Found {len(opportunities)} opportunities")
        print(f"Criteria: {args.min_prob*100:.1f}%-{args.max_prob*100:.1f}% probability, >${args.min_liquidity} liquidity")
        print(f"{'='*60}")
        
        if opportunities:
            # Show top 10
            for opp in opportunities[:10]:
                print(format_opportunity(opp))
            
            if len(opportunities) > 10:
                print(f"\n... and {len(opportunities) - 10} more opportunities")
    
    # Summary stats
    if opportunities:
        avg_apy = sum(o['implied_apy'] for o in opportunities) / len(opportunities)
        low_risk = sum(1 for o in opportunities if o['resolution_risk'] == 'LOW')
        
        print(f"\n📊 SUMMARY:")
        print(f"   Total opportunities: {len(opportunities)}")
        print(f"   Average APY: {avg_apy:.1f}%")
        print(f"   Low-risk opportunities: {low_risk}")
        print(f"   Best APY: {opportunities[0]['implied_apy']:.1f}% ({opportunities[0]['question'][:40]}...)")
    
    # Save to file
    output_path = args.output or str(Path(__file__).parent.parent / "data" / "hpb-opportunities.json")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    result = {
        "scan_time": datetime.now(timezone.utc).isoformat(),
        "criteria": {
            "min_probability": args.min_prob,
            "max_probability": args.max_prob,
            "min_liquidity_usd": args.min_liquidity
        },
        "total_opportunities": len(opportunities),
        "opportunities": opportunities
    }
    
    with open(output_path, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"\n💾 Results saved to: {output_path}")
    
    return 0 if opportunities else 1

if __name__ == "__main__":
    sys.exit(main())
