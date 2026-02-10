#!/usr/bin/env python3
"""
Whale Alert Monitor for Polymarket

Real-time alerts when tracked whales make significant moves.
Loads top whales from data/top-whales.json (top 5 by profit).

Usage:
    python whale-alerts.py                 # One-shot check
    python whale-alerts.py --watch         # Continuous monitoring
    python whale-alerts.py --min-size 5000 # Custom threshold
    python whale-alerts.py --alert-file /path/to/alerts.log

Alert Output Format:
    🐋 WHALE ALERT: {name} {BUY/SELL} {YES/NO} ${size} @ {price}¢ on "{market}"
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError


DATA_API = "https://data-api.polymarket.com"
SCRIPT_DIR = Path(__file__).parent.resolve()
DATA_DIR = SCRIPT_DIR.parent / "data"
WHALES_FILE = DATA_DIR / "top-whales.json"
STATE_FILE = DATA_DIR / "whale-alerts-state.json"


def fetch_json(url: str, timeout: int = 30) -> dict | list | None:
    """Fetch JSON from URL."""
    try:
        req = Request(url, headers={"User-Agent": "PolymarketWhaleAlerts/1.0"})
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (URLError, json.JSONDecodeError) as e:
        print(f"[ERROR] Fetch failed: {e}", file=sys.stderr)
        return None


def load_whales(top_n: int = 5) -> dict:
    """Load top N whales by profit from data/top-whales.json."""
    if not WHALES_FILE.exists():
        print(f"[ERROR] Whales file not found: {WHALES_FILE}", file=sys.stderr)
        sys.exit(1)
    
    with open(WHALES_FILE) as f:
        data = json.load(f)
    
    # Sort by profit and take top N
    whales = sorted(data.get('whales', []), key=lambda w: w.get('profit', 0), reverse=True)[:top_n]
    
    # Build lookup dict by wallet address
    return {
        w['wallet'].lower(): {
            'name': w.get('name', w['wallet'][:12]),
            'profit': w.get('profit', 0),
            'sharpe': w.get('sharpe', 0),
            'win_rate': w.get('win_rate', 0)
        }
        for w in whales
    }


def load_state() -> dict:
    """Load last seen trade timestamps per whale."""
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {'last_seen': {}}


def save_state(state: dict):
    """Save state to file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f, indent=2)


def get_whale_trades(wallet: str, limit: int = 50) -> list:
    """Fetch recent trades for a wallet."""
    url = f"{DATA_API}/trades?user={wallet}&limit={limit}"
    return fetch_json(url) or []


def format_alert(trade: dict, whale_info: dict) -> str:
    """Format a trade as an alert message."""
    name = whale_info['name']
    side = trade.get('side', 'UNKNOWN')
    outcome = trade.get('outcome', '?')
    size = float(trade.get('size', 0))
    price = float(trade.get('price', 0))
    value = size * price
    market = trade.get('title', 'Unknown market')[:60]
    ts = trade.get('timestamp', 0)
    
    # Format timestamp
    time_str = datetime.fromtimestamp(ts).strftime('%H:%M:%S') if ts else 'Unknown'
    
    # Direction emoji
    emoji = "🟢" if side == "BUY" else "🔴"
    direction = "YES" if outcome == "Yes" else "NO" if outcome == "No" else outcome
    
    # Alert line
    return (
        f"🐋 WHALE ALERT [{time_str}]: {name} {emoji}{side} {direction} "
        f"${value:,.0f} ({size:,.0f} shares @ {price*100:.1f}¢) on \"{market}\""
    )


def check_for_alerts(whales: dict, min_size: float, state: dict) -> list:
    """Check all whales for new trades above threshold."""
    alerts = []
    
    for wallet, info in whales.items():
        trades = get_whale_trades(wallet, limit=30)
        last_seen_ts = state['last_seen'].get(wallet, 0)
        max_ts = last_seen_ts
        
        for trade in trades:
            ts = trade.get('timestamp', 0)
            size = float(trade.get('size', 0))
            price = float(trade.get('price', 0))
            value = size * price
            
            # Skip old trades and small trades
            if ts <= last_seen_ts:
                continue
            if value < min_size:
                continue
            
            # New significant trade!
            trade['whale_wallet'] = wallet
            trade['whale_info'] = info
            trade['trade_value'] = value
            alerts.append(trade)
            
            # Track highest timestamp seen
            if ts > max_ts:
                max_ts = ts
        
        # Update state
        if max_ts > last_seen_ts:
            state['last_seen'][wallet] = max_ts
    
    # Sort alerts by timestamp
    alerts.sort(key=lambda x: x.get('timestamp', 0))
    
    return alerts


def main():
    parser = argparse.ArgumentParser(description="Whale Alert Monitor for Polymarket")
    parser.add_argument('--min-size', type=float, default=1000,
                       help='Minimum trade size in USD (default: 1000)')
    parser.add_argument('--top', type=int, default=5,
                       help='Number of top whales to track (default: 5)')
    parser.add_argument('--watch', action='store_true',
                       help='Continuous monitoring mode')
    parser.add_argument('--interval', type=int, default=60,
                       help='Polling interval in seconds (default: 60)')
    parser.add_argument('--alert-file', type=str, default=None,
                       help='Append alerts to this file')
    parser.add_argument('--json', action='store_true',
                       help='Output alerts as JSON')
    parser.add_argument('--quiet', action='store_true',
                       help='Suppress status messages')
    parser.add_argument('--reset', action='store_true',
                       help='Reset state (forget seen trades)')
    args = parser.parse_args()
    
    # Load whales
    whales = load_whales(args.top)
    
    if not args.quiet:
        print(f"\n🐋 Whale Alert Monitor")
        print(f"   Tracking top {len(whales)} whales by profit:")
        for wallet, info in whales.items():
            print(f"   • {info['name']} (${info['profit']:,} profit, Sharpe {info['sharpe']:.2f})")
        print(f"   Minimum trade size: ${args.min_size:,.0f}")
        if args.watch:
            print(f"   Polling interval: {args.interval}s")
        print()
    
    # Load or reset state
    if args.reset:
        state = {'last_seen': {}}
        if not args.quiet:
            print("[INFO] State reset - will alert on all recent trades\n")
    else:
        state = load_state()
    
    # If state is empty, initialize with current timestamps to avoid flood
    if not state['last_seen']:
        if not args.quiet:
            print("[INFO] Initializing state - scanning for baseline...\n")
        for wallet, info in whales.items():
            trades = get_whale_trades(wallet, limit=5)
            if trades:
                max_ts = max(t.get('timestamp', 0) for t in trades)
                state['last_seen'][wallet] = max_ts
        save_state(state)
    
    # Main loop
    while True:
        alerts = check_for_alerts(whales, args.min_size, state)
        
        if alerts:
            for trade in alerts:
                alert_msg = format_alert(trade, trade['whale_info'])
                
                if args.json:
                    print(json.dumps({
                        'timestamp': trade.get('timestamp'),
                        'whale': trade['whale_info']['name'],
                        'wallet': trade['whale_wallet'],
                        'side': trade.get('side'),
                        'outcome': trade.get('outcome'),
                        'size': trade.get('size'),
                        'price': trade.get('price'),
                        'value': trade['trade_value'],
                        'market': trade.get('title'),
                        'conditionId': trade.get('conditionId')
                    }))
                else:
                    print(alert_msg)
                
                # Append to file if specified
                if args.alert_file:
                    with open(args.alert_file, 'a') as f:
                        f.write(f"{datetime.now().isoformat()} | {alert_msg}\n")
            
            # Save state after processing alerts
            save_state(state)
        
        elif not args.watch and not args.quiet:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] No new whale trades above ${args.min_size:,.0f}")
        
        if not args.watch:
            break
        
        if not args.quiet:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Checking again in {args.interval}s... (Ctrl+C to stop)")
        
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
