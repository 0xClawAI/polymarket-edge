#!/usr/bin/env python3
"""
Analyze a Polymarket whale's trading performance.
Usage: python analyze-whale.py <wallet_address>
"""

import argparse
import json
import sys
from urllib.request import urlopen, Request
from urllib.error import URLError
from datetime import datetime
import math

DATA_API = "https://data-api.polymarket.com"


def fetch_api(endpoint: str) -> dict | list | None:
    """Fetch data from Data API."""
    url = f"{DATA_API}{endpoint}"
    try:
        req = Request(url, headers={"User-Agent": "PolymarketAnalyzer/1.0"})
        with urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except (URLError, json.JSONDecodeError) as e:
        print(f"Error fetching {endpoint}: {e}", file=sys.stderr)
        return None


def analyze_trades(trades: list) -> dict:
    """Analyze trade history for key metrics."""
    if not trades:
        return {"error": "No trades found"}
    
    # Calculate metrics
    total_trades = len(trades)
    
    # Group by market to determine wins/losses
    markets = {}
    for t in trades:
        cid = t.get("conditionId", "unknown")
        if cid not in markets:
            markets[cid] = {
                "title": t.get("title", "Unknown")[:50],
                "trades": [],
                "total_bought": 0,
                "total_sold": 0,
                "outcome": t.get("outcome")
            }
        
        size = float(t.get("size", 0))
        price = float(t.get("price", 0))
        side = t.get("side", "")
        
        markets[cid]["trades"].append({
            "side": side,
            "size": size,
            "price": price,
            "value": size * price
        })
        
        if side == "BUY":
            markets[cid]["total_bought"] += size * price
        else:
            markets[cid]["total_sold"] += size * price
    
    # Calculate P&L per market
    pnl_list = []
    for cid, data in markets.items():
        # Simplified P&L: sold - bought (ignoring settlement for now)
        realized_pnl = data["total_sold"] - data["total_bought"]
        pnl_list.append(realized_pnl)
    
    # Win rate (simplified: markets with positive realized P&L)
    wins = sum(1 for p in pnl_list if p > 0)
    losses = sum(1 for p in pnl_list if p < 0)
    total_markets = wins + losses
    win_rate = (wins / total_markets * 100) if total_markets > 0 else 0
    
    # Total P&L
    total_pnl = sum(pnl_list)
    
    # Average trade size
    avg_trade_size = sum(float(t.get("size", 0)) * float(t.get("price", 0)) 
                        for t in trades) / total_trades if total_trades > 0 else 0
    
    # Calculate simple Sharpe-like metric (mean/std of returns)
    if len(pnl_list) > 1:
        mean_pnl = sum(pnl_list) / len(pnl_list)
        variance = sum((p - mean_pnl) ** 2 for p in pnl_list) / len(pnl_list)
        std_pnl = math.sqrt(variance) if variance > 0 else 1
        sharpe_proxy = mean_pnl / std_pnl if std_pnl > 0 else 0
    else:
        sharpe_proxy = 0
    
    # Recent activity
    if trades:
        timestamps = [t.get("timestamp", 0) for t in trades if t.get("timestamp")]
        if timestamps:
            latest = max(timestamps)
            latest_date = datetime.fromtimestamp(latest).strftime("%Y-%m-%d")
        else:
            latest_date = "Unknown"
    else:
        latest_date = "Unknown"
    
    return {
        "total_trades": total_trades,
        "unique_markets": len(markets),
        "wins": wins,
        "losses": losses,
        "win_rate": round(win_rate, 1),
        "total_realized_pnl": round(total_pnl, 2),
        "avg_trade_size": round(avg_trade_size, 2),
        "sharpe_proxy": round(sharpe_proxy, 3),
        "last_trade_date": latest_date
    }


def analyze_positions(positions: list) -> dict:
    """Analyze current positions."""
    if not positions:
        return {"open_positions": 0, "total_value": 0}
    
    total_value = sum(float(p.get("currentValue", 0)) for p in positions)
    total_unrealized = sum(float(p.get("cashPnl", 0)) for p in positions)
    
    return {
        "open_positions": len(positions),
        "total_value": round(total_value, 2),
        "unrealized_pnl": round(total_unrealized, 2)
    }


def main():
    parser = argparse.ArgumentParser(description="Analyze Polymarket whale")
    parser.add_argument("wallet", help="Wallet address (0x...)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    wallet = args.wallet.lower()
    if not wallet.startswith("0x"):
        print("Error: Invalid wallet address", file=sys.stderr)
        sys.exit(1)

    print(f"Analyzing whale: {wallet[:10]}...{wallet[-6:]}\n")
    
    # Fetch data
    positions = fetch_api(f"/positions?user={wallet}") or []
    trades = fetch_api(f"/trades?user={wallet}") or []
    
    # Analyze
    pos_analysis = analyze_positions(positions)
    trade_analysis = analyze_trades(trades)
    
    result = {
        "wallet": wallet,
        "positions": pos_analysis,
        "trades": trade_analysis
    }
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("## Positions")
        print(f"  Open positions: {pos_analysis['open_positions']}")
        print(f"  Total value: ${pos_analysis['total_value']}")
        print(f"  Unrealized P&L: ${pos_analysis['unrealized_pnl']}")
        print()
        print("## Trade Analysis")
        print(f"  Total trades: {trade_analysis.get('total_trades', 'N/A')}")
        print(f"  Unique markets: {trade_analysis.get('unique_markets', 'N/A')}")
        print(f"  Win rate: {trade_analysis.get('win_rate', 'N/A')}%")
        print(f"  Wins/Losses: {trade_analysis.get('wins', 'N/A')}/{trade_analysis.get('losses', 'N/A')}")
        print(f"  Total realized P&L: ${trade_analysis.get('total_realized_pnl', 'N/A')}")
        print(f"  Avg trade size: ${trade_analysis.get('avg_trade_size', 'N/A')}")
        print(f"  Sharpe proxy: {trade_analysis.get('sharpe_proxy', 'N/A')}")
        print(f"  Last trade: {trade_analysis.get('last_trade_date', 'N/A')}")


if __name__ == "__main__":
    main()
