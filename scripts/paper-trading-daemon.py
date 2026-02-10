#!/usr/bin/env python3
"""
Paper Trading Daemon
Runs 24/7 monitoring Polymarket for HPB opportunities in safe categories.
Logs what trades it WOULD make without executing.

Usage:
  python3 paper-trading-daemon.py          # Run daemon (foreground)
  python3 paper-trading-daemon.py --once   # Single scan (for testing)
  python3 paper-trading-daemon.py --status # Show current status
"""

import json
import os
import sys
import time
import argparse
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Paths
PROJECT_DIR = Path(__file__).parent.parent
DATA_DIR = PROJECT_DIR / "data"
TRADES_FILE = DATA_DIR / "paper-trades.json"
STATE_FILE = DATA_DIR / "paper-daemon-state.json"
LOG_FILE = DATA_DIR / "paper-daemon.log"

# Config
SCAN_INTERVAL_SECONDS = 300  # 5 minutes
STARTING_BANKROLL = 10000.0
MAX_POSITION_PCT = 0.10  # 10% max per trade
MIN_PROBABILITY = 0.93
MAX_PROBABILITY = 0.99

# Safe categories (from BT-003)
SAFE_PATTERNS = [
    r"will .+ win",      # Sports
    r"will .+ before",   # Political
    r"will elon",        # Elon tweets
]

DANGEROUS_PATTERNS = [
    r"weather|temperature|rain|snow|hurricane|storm",
    r"earnings|revenue|eps|profit",
    r"trump.+(say|tweet|post|announce)",
    r"by (january|february|march|april|may|june|july|august|september|october|november|december)",
]

import re

def log(msg):
    """Log message to file and stdout."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")

def load_state():
    """Load daemon state."""
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {
        "started_at": datetime.now().isoformat(),
        "bankroll": STARTING_BANKROLL,
        "total_scans": 0,
        "trades_made": 0,
        "trades_won": 0,
        "trades_lost": 0,
        "total_pnl": 0.0,
        "last_scan": None,
    }

def save_state(state):
    """Save daemon state."""
    STATE_FILE.write_text(json.dumps(state, indent=2))

def load_trades():
    """Load paper trades."""
    if TRADES_FILE.exists():
        return json.loads(TRADES_FILE.read_text())
    return {"trades": [], "summary": {}}

def save_trades(trades):
    """Save paper trades."""
    TRADES_FILE.write_text(json.dumps(trades, indent=2))

def is_safe_category(question):
    """Check if market is in a safe category."""
    q_lower = question.lower()
    
    # Check dangerous patterns first
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, q_lower):
            return False
    
    # Check safe patterns
    for pattern in SAFE_PATTERNS:
        if re.search(pattern, q_lower):
            return True
    
    return False

def get_position_size(prob, hours, liquidity, bankroll):
    """Call position-sizer.py to get recommended position."""
    try:
        cmd = [
            "python3", str(PROJECT_DIR / "scripts" / "position-sizer.py"),
            "--prob", str(prob),
            "--hours", str(hours),
            "--liquidity", str(liquidity),
            "--bankroll", str(bankroll),
            "--json"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            return data
        else:
            log(f"Position sizer error: {result.stderr}")
            return None
    except Exception as e:
        log(f"Position sizer exception: {e}")
        return None

def fetch_markets():
    """Fetch active markets from Polymarket."""
    try:
        import urllib.request
        url = "https://gamma-api.polymarket.com/markets?closed=false&limit=500"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        log(f"Error fetching markets: {e}")
        return []

def scan_opportunities(state, trades_data):
    """Scan for HPB opportunities and log decisions."""
    log("Starting market scan...")
    
    markets = fetch_markets()
    if not markets:
        log("No markets fetched")
        return
    
    opportunities = []
    
    for market in markets:
        question = market.get("question", "")
        
        # Skip if not safe category
        if not is_safe_category(question):
            continue
        
        # Get best price (highest YES probability)
        try:
            # outcomePrices is a JSON string like "[\"0.95\", \"0.05\"]"
            prices_str = market.get("outcomePrices", "[]")
            if isinstance(prices_str, str):
                prices = json.loads(prices_str)
            else:
                prices = prices_str
            
            if not prices or len(prices) < 1:
                continue
            
            yes_price = float(prices[0])
            no_price = 1 - yes_price
            
            # Check if YES or NO side is HPB
            if MIN_PROBABILITY <= yes_price <= MAX_PROBABILITY:
                bet_side = "YES"
                entry_price = yes_price
            elif MIN_PROBABILITY <= no_price <= MAX_PROBABILITY:
                bet_side = "NO"
                entry_price = no_price
            else:
                continue
            
            # Calculate hours to resolution
            end_date = market.get("endDate") or market.get("resolutionDate")
            if not end_date:
                continue
            
            try:
                end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
                hours_to_resolution = (end_dt - datetime.now(end_dt.tzinfo)).total_seconds() / 3600
                if hours_to_resolution < 1:
                    continue
            except:
                continue
            
            # Get liquidity
            liquidity = float(market.get("liquidity", 0) or market.get("volume", 10000))
            
            opportunities.append({
                "id": market.get("id") or market.get("conditionId"),
                "question": question,
                "probability": entry_price,
                "bet_side": bet_side,
                "hours_to_resolution": round(hours_to_resolution, 1),
                "liquidity": liquidity,
                "end_date": end_date,
            })
            
        except Exception as e:
            continue
    
    log(f"Found {len(opportunities)} safe-category opportunities in target range")
    
    # For each opportunity, check if we should "trade"
    existing_ids = {t["market_id"] for t in trades_data.get("trades", []) if t.get("status") == "open"}
    
    log(f"Evaluating top opportunities...")
    for opp in opportunities[:10]:  # Limit to top 10 per scan
        if opp["id"] in existing_ids:
            log(f"  SKIP (already open): {opp['question'][:40]}...")
            continue
        
        # Get position size recommendation
        log(f"  Sizing: {opp['question'][:40]}...")
        sizing = get_position_size(
            opp["probability"],
            opp["hours_to_resolution"],
            opp["liquidity"],
            state["bankroll"]
        )
        
        if not sizing:
            log(f"    -> No sizing returned")
            continue
        
        rec = sizing.get("recommendation", sizing)
        recommended_pct = rec.get("position_pct", rec.get("position_percent", 0))
        amount = rec.get("position_amount", 0)
        risk_level = rec.get("risk_level", "UNKNOWN")
        
        log(f"    -> Recommended: {recommended_pct:.2f}% ${amount:.0f} (risk: {risk_level})")
        
        # Check if position is worth taking
        if recommended_pct < 0.1:  # Skip tiny positions
            log(f"    -> SKIP (too small)")
            continue
        
        # Skip extreme risk
        if risk_level == "EXTREME":
            log(f"SKIP (extreme risk): {opp['question'][:60]}...")
            continue
        
        # Log the paper trade
        trade = {
            "market_id": opp["id"],
            "question": opp["question"],
            "bet_side": opp.get("bet_side", "YES"),
            "entry_price": opp["probability"],
            "amount": amount,
            "position_pct": recommended_pct,
            "risk_level": risk_level,
            "entry_time": datetime.now().isoformat(),
            "expected_resolution": opp["end_date"],
            "status": "open",
            "outcome": None,
            "pnl": None,
        }
        
        trades_data["trades"].append(trade)
        state["trades_made"] += 1
        
        log(f"PAPER TRADE: {opp['question'][:45]}... | {opp.get('bet_side','YES')} ${amount:.2f} @ {opp['probability']*100:.1f}% | Risk: {risk_level}")
    
    # Update state
    state["total_scans"] += 1
    state["last_scan"] = datetime.now().isoformat()
    
    return opportunities

def check_resolutions(state, trades_data):
    """Check if any open trades have resolved."""
    log("Checking for resolved markets...")
    
    markets = fetch_markets()
    market_map = {m.get("id") or m.get("conditionId"): m for m in markets}
    
    for trade in trades_data.get("trades", []):
        if trade.get("status") != "open":
            continue
        
        market = market_map.get(trade["market_id"])
        if not market:
            # Market not in active list, might be resolved
            # Try to fetch resolution
            pass
        
        # Check if past expected resolution
        try:
            expected = datetime.fromisoformat(trade["expected_resolution"].replace("Z", "+00:00"))
            if datetime.now(expected.tzinfo) > expected + timedelta(hours=24):
                # Assume resolved - would need to check actual outcome
                # For now mark as needs_resolution
                trade["status"] = "needs_resolution"
                log(f"NEEDS RESOLUTION CHECK: {trade['question'][:50]}...")
        except:
            pass

def print_status(state, trades_data):
    """Print current daemon status."""
    print("\n" + "="*60)
    print("PAPER TRADING DAEMON STATUS")
    print("="*60)
    print(f"Started: {state.get('started_at', 'Unknown')}")
    print(f"Last scan: {state.get('last_scan', 'Never')}")
    print(f"Total scans: {state.get('total_scans', 0)}")
    print(f"\nBANKROLL: ${state.get('bankroll', STARTING_BANKROLL):,.2f}")
    print(f"Total P&L: ${state.get('total_pnl', 0):+,.2f}")
    print(f"\nTrades made: {state.get('trades_made', 0)}")
    print(f"  Won: {state.get('trades_won', 0)}")
    print(f"  Lost: {state.get('trades_lost', 0)}")
    
    open_trades = [t for t in trades_data.get("trades", []) if t.get("status") == "open"]
    print(f"  Open: {len(open_trades)}")
    
    if open_trades:
        print("\nOPEN POSITIONS:")
        for t in open_trades[:5]:
            print(f"  • {t['question'][:45]}... | ${t['amount']:.2f} @ {t['entry_price']*100:.1f}%")
        if len(open_trades) > 5:
            print(f"  ... and {len(open_trades)-5} more")
    
    print("="*60 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Paper Trading Daemon")
    parser.add_argument("--once", action="store_true", help="Single scan then exit")
    parser.add_argument("--status", action="store_true", help="Show status and exit")
    args = parser.parse_args()
    
    # Ensure data directory exists
    DATA_DIR.mkdir(exist_ok=True)
    
    state = load_state()
    trades_data = load_trades()
    
    if args.status:
        print_status(state, trades_data)
        return
    
    if args.once:
        scan_opportunities(state, trades_data)
        check_resolutions(state, trades_data)
        save_state(state)
        save_trades(trades_data)
        print_status(state, trades_data)
        return
    
    # Daemon mode
    log("="*50)
    log("PAPER TRADING DAEMON STARTED")
    log(f"Scan interval: {SCAN_INTERVAL_SECONDS}s")
    log(f"Starting bankroll: ${STARTING_BANKROLL:,.2f}")
    log("="*50)
    
    while True:
        try:
            scan_opportunities(state, trades_data)
            check_resolutions(state, trades_data)
            save_state(state)
            save_trades(trades_data)
            
            log(f"Sleeping {SCAN_INTERVAL_SECONDS}s until next scan...")
            time.sleep(SCAN_INTERVAL_SECONDS)
            
        except KeyboardInterrupt:
            log("Daemon stopped by user")
            break
        except Exception as e:
            log(f"Error in main loop: {e}")
            time.sleep(60)  # Wait a minute on error

if __name__ == "__main__":
    main()
