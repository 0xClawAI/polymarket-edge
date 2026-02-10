#!/usr/bin/env python3
"""
Whale Monitor for Polymarket

Monitors known whale wallets for trading activity.
Alerts when a whale makes a significant trade.

Usage:
    python whale-monitor.py [--min-size 5000] [--watch]
"""

import argparse
import json
import sys
import time
from urllib.request import urlopen, Request
from urllib.error import URLError
from datetime import datetime, timedelta

DATA_API = "https://data-api.polymarket.com"

# Known whales from our research
KNOWN_WHALES = {
    "0x9d84ce0306f8551e02efef1680475fc0f1dc1344": {
        "name": "Domer",
        "specialty": "Politics/LP",
        "profit": "$1M+"
    },
    "0x448861155279dbf833d041b963e3ac854599e319": {
        "name": "Flipadelphia",
        "specialty": "US Elections",
        "profit": "$250K+"
    },
    "0x6b3d278a0a62230364f55f1684ad24c1c12d76dd": {
        "name": "sigh",
        "specialty": "Geopolitics",
        "profit": "$200K+"
    },
    "0x9b979a065641e8cfde3022a30ed2d9415cf55e12": {
        "name": "Verrissimus",
        "specialty": "Sports",
        "profit": "Unknown"
    }
}


def fetch_json(url: str, timeout: int = 30) -> dict | list | None:
    """Fetch JSON from URL."""
    try:
        req = Request(url, headers={"User-Agent": "PolymarketWhaleMonitor/1.0"})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (URLError, json.JSONDecodeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return None


def get_whale_positions(wallet: str) -> list:
    """Get current positions for a whale."""
    url = f"{DATA_API}/positions?user={wallet}"
    return fetch_json(url) or []


def get_whale_trades(wallet: str, limit: int = 20) -> list:
    """Get recent trades for a whale."""
    url = f"{DATA_API}/trades?user={wallet}&limit={limit}"
    return fetch_json(url) or []


def format_trade(trade: dict, whale_name: str) -> str:
    """Format a trade for display."""
    side = trade.get('side', 'UNKNOWN')
    size = float(trade.get('size', 0))
    price = float(trade.get('price', 0))
    value = size * price
    title = trade.get('title', 'Unknown market')[:50]
    outcome = trade.get('outcome', '?')
    ts = trade.get('timestamp', 0)
    
    time_str = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M') if ts else 'Unknown'
    
    emoji = "🟢" if side == "BUY" else "🔴"
    
    return f"{emoji} {whale_name} {side} {outcome} @ ${price:.3f} (${value:,.0f}) - {title} [{time_str}]"


def get_recent_trades_all_whales(min_size: float = 5000, hours: int = 24) -> list:
    """Get significant trades from all whales in the last N hours."""
    cutoff = datetime.now() - timedelta(hours=hours)
    cutoff_ts = cutoff.timestamp()
    
    significant_trades = []
    
    for wallet, info in KNOWN_WHALES.items():
        trades = get_whale_trades(wallet, limit=50)
        
        for trade in trades:
            ts = trade.get('timestamp', 0)
            size = float(trade.get('size', 0))
            price = float(trade.get('price', 0))
            value = size * price
            
            if ts >= cutoff_ts and value >= min_size:
                trade['whale_name'] = info['name']
                trade['whale_wallet'] = wallet
                trade['trade_value'] = value
                significant_trades.append(trade)
    
    # Sort by timestamp descending
    significant_trades.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
    
    return significant_trades


def get_whale_summary(wallet: str) -> dict:
    """Get summary of a whale's current positions."""
    info = KNOWN_WHALES.get(wallet, {"name": wallet[:10], "specialty": "Unknown"})
    positions = get_whale_positions(wallet)
    
    total_value = sum(float(p.get('currentValue', 0)) for p in positions)
    total_unrealized = sum(float(p.get('cashPnl', 0)) for p in positions)
    
    # Get top positions
    sorted_positions = sorted(positions, key=lambda x: float(x.get('currentValue', 0)), reverse=True)
    top_positions = []
    for p in sorted_positions[:5]:
        top_positions.append({
            'market': p.get('title', 'Unknown')[:40],
            'outcome': p.get('outcome', '?'),
            'value': float(p.get('currentValue', 0)),
            'pnl': float(p.get('cashPnl', 0))
        })
    
    return {
        'name': info['name'],
        'specialty': info['specialty'],
        'position_count': len(positions),
        'total_value': total_value,
        'unrealized_pnl': total_unrealized,
        'top_positions': top_positions
    }


def main():
    parser = argparse.ArgumentParser(description="Monitor Polymarket whales")
    parser.add_argument('--min-size', type=float, default=5000,
                       help='Minimum trade size in USD (default: 5000)')
    parser.add_argument('--hours', type=int, default=24,
                       help='Look back N hours (default: 24)')
    parser.add_argument('--watch', action='store_true',
                       help='Continuous monitoring mode')
    parser.add_argument('--summary', action='store_true',
                       help='Show whale position summaries')
    parser.add_argument('--json', action='store_true',
                       help='Output as JSON')
    args = parser.parse_args()
    
    if args.summary:
        print(f"\n🐋 Whale Position Summaries\n{'='*60}\n")
        
        summaries = []
        for wallet in KNOWN_WHALES:
            summary = get_whale_summary(wallet)
            summaries.append(summary)
            
            if not args.json:
                print(f"📊 {summary['name']} ({summary['specialty']})")
                print(f"   Positions: {summary['position_count']}")
                print(f"   Total Value: ${summary['total_value']:,.0f}")
                print(f"   Unrealized P&L: ${summary['unrealized_pnl']:+,.0f}")
                print(f"   Top Positions:")
                for pos in summary['top_positions']:
                    pnl_str = f"+${pos['pnl']:.0f}" if pos['pnl'] >= 0 else f"-${abs(pos['pnl']):.0f}"
                    print(f"     • {pos['market']} ({pos['outcome']}) - ${pos['value']:.0f} ({pnl_str})")
                print()
        
        if args.json:
            print(json.dumps(summaries, indent=2))
        
        return
    
    print(f"\n🐋 Polymarket Whale Monitor")
    print(f"   Tracking: {len(KNOWN_WHALES)} whales")
    print(f"   Min trade size: ${args.min_size:,.0f}")
    print(f"   Lookback: {args.hours} hours\n")
    
    while True:
        trades = get_recent_trades_all_whales(args.min_size, args.hours)
        
        if args.json:
            print(json.dumps(trades, indent=2))
        else:
            print(f"{'='*60}")
            print(f"Significant Trades (last {args.hours}h, >${args.min_size:,.0f})")
            print(f"{'='*60}")
            
            if not trades:
                print("No significant trades in this period.")
            else:
                for trade in trades[:20]:
                    print(format_trade(trade, trade.get('whale_name', 'Unknown')))
            
            print()
        
        if not args.watch:
            break
        
        print(f"Refreshing in 60 seconds... (Ctrl+C to stop)")
        time.sleep(60)


if __name__ == "__main__":
    main()
