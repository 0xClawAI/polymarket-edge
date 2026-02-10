#!/usr/bin/env python3
"""
Position Tracker for Polymarket
B-005: Track positions and P&L for any wallet

Usage:
    python position-tracker.py [wallet_address]
    python position-tracker.py 0xD50406FcD7115cC55A88d77d3E62cE39c9fA99B1
    
Features:
- Shows all current positions
- Entry prices, current prices, P&L (cash and %)
- Redeemable positions (resolved markets)
- Summary statistics
"""

import argparse
import json
import requests
import sys
from datetime import datetime
from pathlib import Path

# Configuration
API_BASE = "https://data-api.polymarket.com"
DEFAULT_WALLET = "0xD50406FcD7115cC55A88d77d3E62cE39c9fA99B1"  # Our wallet
OUTPUT_DIR = Path(__file__).parent.parent / "data"


def fetch_positions(wallet: str, limit: int = 500, size_threshold: float = 0.0) -> list:
    """Fetch positions from Polymarket Data API."""
    url = f"{API_BASE}/positions"
    params = {
        "user": wallet,
        "limit": limit,
        "sizeThreshold": size_threshold,
        "sortBy": "CURRENT",
        "sortDirection": "DESC"
    }
    
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching positions: {e}")
        return []


def fetch_trades(wallet: str, limit: int = 100) -> list:
    """Fetch recent trades for context."""
    url = f"{API_BASE}/trades"
    params = {
        "user": wallet,
        "limit": limit
    }
    
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching trades: {e}")
        return []


def format_currency(value: float) -> str:
    """Format value as currency."""
    if abs(value) >= 1000:
        return f"${value:,.2f}"
    return f"${value:.2f}"


def format_pnl(cash_pnl: float, percent_pnl: float) -> str:
    """Format P&L with color indicators."""
    sign = "+" if cash_pnl >= 0 else ""
    return f"{sign}{format_currency(cash_pnl)} ({sign}{percent_pnl:.1f}%)"


def display_positions(positions: list, wallet: str):
    """Display positions in a readable format."""
    print("\n" + "=" * 80)
    print(f"  POLYMARKET POSITION TRACKER")
    print(f"  Wallet: {wallet}")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    if not positions:
        print("\n  📭 No open positions found for this wallet.\n")
        return
    
    # Separate active and redeemable positions
    active = [p for p in positions if not p.get("redeemable", False)]
    redeemable = [p for p in positions if p.get("redeemable", False)]
    
    # Summary stats
    total_initial = sum(p.get("initialValue", 0) for p in positions)
    total_current = sum(p.get("currentValue", 0) for p in positions)
    total_pnl = sum(p.get("cashPnl", 0) for p in positions)
    realized_pnl = sum(p.get("realizedPnl", 0) for p in positions)
    
    print(f"\n  📊 SUMMARY")
    print(f"  ├─ Open Positions: {len(active)}")
    print(f"  ├─ Redeemable:     {len(redeemable)}")
    print(f"  ├─ Total Invested: {format_currency(total_initial)}")
    print(f"  ├─ Current Value:  {format_currency(total_current)}")
    print(f"  ├─ Unrealized P&L: {format_pnl(total_pnl, (total_pnl/total_initial*100) if total_initial else 0)}")
    print(f"  └─ Realized P&L:   {format_currency(realized_pnl)}")
    
    # Active positions
    if active:
        print(f"\n  📈 ACTIVE POSITIONS ({len(active)})")
        print("-" * 80)
        
        for i, pos in enumerate(active, 1):
            title = pos.get("title", "Unknown")[:50]
            outcome = pos.get("outcome", "?")
            size = pos.get("size", 0)
            avg_price = pos.get("avgPrice", 0)
            cur_price = pos.get("curPrice", 0)
            initial_val = pos.get("initialValue", 0)
            current_val = pos.get("currentValue", 0)
            cash_pnl = pos.get("cashPnl", 0)
            pct_pnl = pos.get("percentPnl", 0)
            end_date = pos.get("endDate", "N/A")
            
            emoji = "🟢" if cash_pnl >= 0 else "🔴"
            
            print(f"\n  {i}. {emoji} {title}")
            print(f"     Position: {outcome} @ {size:,.2f} shares")
            print(f"     Entry: ${avg_price:.4f} → Current: ${cur_price:.4f}")
            print(f"     Value: {format_currency(initial_val)} → {format_currency(current_val)}")
            print(f"     P&L: {format_pnl(cash_pnl, pct_pnl)}")
            print(f"     End Date: {end_date}")
    
    # Redeemable positions
    if redeemable:
        print(f"\n  ✅ REDEEMABLE POSITIONS ({len(redeemable)})")
        print("-" * 80)
        
        for i, pos in enumerate(redeemable, 1):
            title = pos.get("title", "Unknown")[:50]
            outcome = pos.get("outcome", "?")
            current_val = pos.get("currentValue", 0)
            cash_pnl = pos.get("cashPnl", 0)
            
            emoji = "💰" if current_val > 0 else "❌"
            
            print(f"  {i}. {emoji} {title} ({outcome})")
            print(f"     Redeemable: {format_currency(current_val)} | P&L: {format_currency(cash_pnl)}")
    
    print("\n" + "=" * 80 + "\n")


def export_positions(positions: list, wallet: str, output_path: Path):
    """Export positions to JSON file."""
    output = {
        "meta": {
            "wallet": wallet,
            "timestamp": datetime.now().isoformat(),
            "positions_count": len(positions),
            "api_source": "data-api.polymarket.com"
        },
        "summary": {
            "total_positions": len(positions),
            "active_positions": len([p for p in positions if not p.get("redeemable", False)]),
            "redeemable_positions": len([p for p in positions if p.get("redeemable", False)]),
            "total_initial_value": sum(p.get("initialValue", 0) for p in positions),
            "total_current_value": sum(p.get("currentValue", 0) for p in positions),
            "total_unrealized_pnl": sum(p.get("cashPnl", 0) for p in positions),
            "total_realized_pnl": sum(p.get("realizedPnl", 0) for p in positions)
        },
        "positions": [
            {
                "title": p.get("title"),
                "slug": p.get("slug"),
                "outcome": p.get("outcome"),
                "size": p.get("size"),
                "entry_price": p.get("avgPrice"),
                "current_price": p.get("curPrice"),
                "initial_value": p.get("initialValue"),
                "current_value": p.get("currentValue"),
                "unrealized_pnl": p.get("cashPnl"),
                "percent_pnl": p.get("percentPnl"),
                "realized_pnl": p.get("realizedPnl"),
                "redeemable": p.get("redeemable"),
                "mergeable": p.get("mergeable"),
                "end_date": p.get("endDate"),
                "condition_id": p.get("conditionId"),
                "asset": p.get("asset"),
                "event_slug": p.get("eventSlug"),
                "icon": p.get("icon")
            }
            for p in positions
        ]
    }
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)
    
    print(f"📁 Exported to: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Track Polymarket positions and P&L"
    )
    parser.add_argument(
        "wallet",
        nargs="?",
        default=DEFAULT_WALLET,
        help=f"Wallet address to track (default: {DEFAULT_WALLET})"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Maximum positions to fetch (default: 500)"
    )
    parser.add_argument(
        "--min-size",
        type=float,
        default=0.0,
        help="Minimum position size in tokens (default: 0)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output JSON file path (default: data/positions.json)"
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only output JSON, no display"
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Minimal output"
    )
    
    args = parser.parse_args()
    
    # Validate wallet address
    wallet = args.wallet.strip()
    if not wallet.startswith("0x") or len(wallet) != 42:
        print(f"❌ Invalid wallet address: {wallet}")
        sys.exit(1)
    
    if not args.quiet:
        print(f"🔍 Fetching positions for {wallet[:10]}...{wallet[-6:]}...")
    
    # Fetch positions
    positions = fetch_positions(
        wallet=wallet,
        limit=args.limit,
        size_threshold=args.min_size
    )
    
    # Display results
    if not args.json_only:
        display_positions(positions, wallet)
    
    # Export to JSON
    output_path = Path(args.output) if args.output else OUTPUT_DIR / "positions.json"
    export_positions(positions, wallet, output_path)
    
    # Return exit code based on positions
    return 0 if positions else 1


if __name__ == "__main__":
    sys.exit(main())
