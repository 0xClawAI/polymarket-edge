#!/usr/bin/env python3
"""
Paper Trading System for Polymarket HPB Strategy

Simulates trades without real money to track hypothetical P&L.
Uses filtered categories from BT-003 failure analysis.

PT-001: Paper Trading System
"""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

# Constants
GAMMA_API_BASE = "https://gamma-api.polymarket.com"
DATA_DIR = Path(__file__).parent.parent / "data"
PAPER_TRADES_FILE = DATA_DIR / "paper-trades.json"
DEFAULT_BANKROLL = 10000.0
MIN_PROBABILITY = 0.95
MAX_PROBABILITY = 0.999
MIN_LIQUIDITY = 5000


@dataclass
class PaperTrade:
    """A paper trade record."""
    trade_id: str
    market_id: str
    question: str
    outcome: str
    entry_price: float
    position_size: float
    expected_end_date: str
    status: str  # "open", "won", "lost"
    pnl: Optional[float]
    opened_at: str
    closed_at: Optional[str]
    resolution_price: Optional[float]


@dataclass
class Portfolio:
    """Paper trading portfolio state."""
    starting_bankroll: float
    current_bankroll: float
    open_positions: list
    closed_trades: list
    total_trades: int
    wins: int
    losses: int
    realized_pnl: float
    unrealized_value: float


# =============================================================================
# Market Category Filters (from BT-003 failure-analysis.md)
# =============================================================================

SAFE_PATTERNS = [
    r"will .+ win",      # Sports (100% win rate)
    r"will .+ before",   # Political speculation (100% win rate)
    r"will elon",        # Elon tweet counts (100% win rate)
]

UNSAFE_PATTERNS = [
    r"temperature",      # Weather markets (18.3% upset rate)
    r"highest.+\d+[°fc]", # Weather temperature
    r"weather",
    r"will trump",       # Trump phrase markets (25% upset rate)
    r"trump say",
    r"trump says",
    r"will .+ beat",     # Earnings markets (22.2% upset rate)
    r"beat earnings",
    r"earnings",
    r"will .+ by \w+ \d+",  # Deadline markets (50% upset rate)
]


def is_safe_category(question: str) -> bool:
    """Check if market question belongs to a safe category."""
    q_lower = question.lower()

    # First check if it matches any unsafe pattern
    for pattern in UNSAFE_PATTERNS:
        if re.search(pattern, q_lower):
            return False

    # Then check if it matches a safe pattern
    for pattern in SAFE_PATTERNS:
        if re.search(pattern, q_lower):
            return True

    # Unknown category - be conservative
    return False


def get_category(question: str) -> str:
    """Determine the category of a market question."""
    q_lower = question.lower()

    # Check unsafe first
    for pattern in UNSAFE_PATTERNS:
        if re.search(pattern, q_lower):
            if "temperature" in q_lower or "weather" in q_lower or "°" in q_lower:
                return "weather"
            if "trump" in q_lower:
                return "trump"
            if "beat" in q_lower or "earnings" in q_lower:
                return "earnings"
            if re.search(r"will .+ by \w+ \d+", q_lower):
                return "deadline"
            return "unsafe"

    # Check safe patterns
    if re.search(r"will .+ win", q_lower):
        return "sports"
    if re.search(r"will .+ before", q_lower):
        return "political"
    if re.search(r"will elon", q_lower):
        return "elon"

    return "unknown"


# =============================================================================
# Polymarket API
# =============================================================================

def fetch_markets(limit: int = 100, offset: int = 0) -> list:
    """Fetch active, non-closed markets from Polymarket."""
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


def fetch_market_by_id(market_id: str) -> Optional[dict]:
    """Fetch a single market by ID."""
    url = f"{GAMMA_API_BASE}/markets/{market_id}"
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        return None


def parse_outcome_prices(outcomes_str: str, prices_str: str) -> list[tuple[str, float]]:
    """Parse outcomes and prices from JSON strings."""
    try:
        outcomes = json.loads(outcomes_str)
        prices = json.loads(prices_str)
        return list(zip(outcomes, [float(p) for p in prices]))
    except (json.JSONDecodeError, ValueError):
        return []


def days_until(end_date: str) -> Optional[float]:
    """Calculate days until resolution."""
    try:
        end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        days = (end_dt - now).total_seconds() / 86400
        return round(days, 1) if days > 0 else None
    except Exception:
        return None


def hours_until(end_date: str) -> Optional[float]:
    """Calculate hours until resolution."""
    try:
        end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        hours = (end_dt - now).total_seconds() / 3600
        return round(hours, 1) if hours > 0 else None
    except Exception:
        return None


# =============================================================================
# Position Sizing Integration
# =============================================================================

def get_position_size(
    probability: float,
    hours_to_resolution: float,
    liquidity: float,
    bankroll: float
) -> dict:
    """Call position-sizer.py to get recommended position size."""
    script_path = Path(__file__).parent / "position-sizer.py"

    cmd = [
        sys.executable, str(script_path),
        "--prob", str(probability),
        "--hours", str(hours_to_resolution),
        "--liquidity", str(liquidity),
        "--bankroll", str(bankroll),
        "--json"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0:
            return json.loads(result.stdout)
        else:
            print(f"Position sizer error: {result.stderr}", file=sys.stderr)
            return None
    except (subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"Position sizer failed: {e}", file=sys.stderr)
        return None


# =============================================================================
# Paper Trades Storage
# =============================================================================

def load_portfolio() -> dict:
    """Load portfolio from JSON file."""
    if PAPER_TRADES_FILE.exists():
        with open(PAPER_TRADES_FILE) as f:
            return json.load(f)

    return {
        "starting_bankroll": DEFAULT_BANKROLL,
        "current_bankroll": DEFAULT_BANKROLL,
        "trades": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }


def save_portfolio(portfolio: dict):
    """Save portfolio to JSON file."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    portfolio["updated_at"] = datetime.now(timezone.utc).isoformat()
    with open(PAPER_TRADES_FILE, 'w') as f:
        json.dump(portfolio, f, indent=2)


def get_open_trades(portfolio: dict) -> list:
    """Get all open trades."""
    return [t for t in portfolio.get("trades", []) if t["status"] == "open"]


def get_closed_trades(portfolio: dict) -> list:
    """Get all closed trades."""
    return [t for t in portfolio.get("trades", []) if t["status"] in ("won", "lost")]


# =============================================================================
# CLI Commands
# =============================================================================

def cmd_scan(args):
    """Scan for HPB opportunities in safe categories."""
    print("=" * 60)
    print("PAPER TRADER - SCANNING FOR SAFE HPB OPPORTUNITIES")
    print("=" * 60)
    print(f"Filters: {MIN_PROBABILITY*100:.0f}%-{MAX_PROBABILITY*100:.0f}% probability")
    print(f"Safe categories: sports, political, elon tweets")
    print(f"Excluded: weather, trump, earnings, deadlines")
    print("=" * 60)

    portfolio = load_portfolio()
    bankroll = portfolio.get("current_bankroll", DEFAULT_BANKROLL)

    opportunities = []
    offset = 0
    batch_size = 100
    max_markets = args.max_markets or 500

    while offset < max_markets:
        try:
            markets = fetch_markets(limit=batch_size, offset=offset)
            if not markets:
                break

            for market in markets:
                if market.get('closed', True):
                    continue

                question = market.get('question', '')
                if not is_safe_category(question):
                    continue

                liquidity = market.get('liquidityNum', 0) or 0
                if liquidity < MIN_LIQUIDITY:
                    continue

                outcomes_prices = parse_outcome_prices(
                    market.get('outcomes', '[]'),
                    market.get('outcomePrices', '[]')
                )

                if not outcomes_prices:
                    continue

                for outcome, price in outcomes_prices:
                    if MIN_PROBABILITY <= price <= MAX_PROBABILITY:
                        end_date = market.get('endDate', '')
                        days_left = days_until(end_date)
                        hours_left = hours_until(end_date)

                        if days_left is None or days_left <= 0:
                            continue

                        # Get position sizing recommendation
                        sizing = get_position_size(
                            probability=price,
                            hours_to_resolution=hours_left or 24,
                            liquidity=liquidity,
                            bankroll=bankroll
                        )

                        rec_amount = 0
                        risk_level = "UNKNOWN"
                        if sizing:
                            rec_amount = sizing.get("recommendation", {}).get("position_amount", 0)
                            risk_level = sizing.get("recommendation", {}).get("risk_level", "UNKNOWN")

                        category = get_category(question)

                        opp = {
                            "market_id": market.get('id'),
                            "question": question,
                            "category": category,
                            "outcome": outcome,
                            "price": round(price, 4),
                            "days_to_resolution": days_left,
                            "end_date": end_date[:10] if end_date else "Unknown",
                            "liquidity": round(liquidity, 0),
                            "recommended_amount": round(rec_amount, 2),
                            "risk_level": risk_level,
                        }
                        opportunities.append(opp)

            offset += batch_size
            if not args.quiet:
                print(f"  Scanned {offset} markets...")

        except requests.RequestException as e:
            print(f"Error fetching markets: {e}", file=sys.stderr)
            break

    # Sort by recommended amount (highest first, indicating best risk-adjusted opportunities)
    opportunities.sort(key=lambda x: x['recommended_amount'], reverse=True)

    # Display results
    print(f"\n{'=' * 60}")
    print(f"FOUND {len(opportunities)} SAFE OPPORTUNITIES")
    print(f"{'=' * 60}\n")

    if not opportunities:
        print("No safe HPB opportunities found matching criteria.")
        return 0

    # Show top opportunities
    limit = args.limit or 10
    for i, opp in enumerate(opportunities[:limit], 1):
        cat_emoji = {
            "sports": "🏈",
            "political": "🏛️",
            "elon": "🐦"
        }.get(opp['category'], "❓")

        risk_emoji = {
            "LOW": "🟢",
            "MODERATE": "🟡",
            "HIGH": "🔴",
            "EXTREME": "💀"
        }.get(opp['risk_level'], "⚪")

        print(f"{i}. {cat_emoji} {opp['question'][:60]}{'...' if len(opp['question']) > 60 else ''}")
        print(f"   ID: {opp['market_id']}")
        print(f"   {opp['outcome']} @ {opp['price']*100:.1f}% | {opp['days_to_resolution']} days | ${opp['liquidity']:,.0f} liq")
        print(f"   Recommended: ${opp['recommended_amount']:.2f} | Risk: {risk_emoji} {opp['risk_level']}")
        print()

    if len(opportunities) > limit:
        print(f"... and {len(opportunities) - limit} more opportunities")

    print(f"\n💡 To execute a trade: python3 scripts/paper-trader.py trade <market_id> --amount <$>")
    return 0


def cmd_trade(args):
    """Execute a paper trade."""
    market_id = args.market_id
    amount = args.amount

    if amount <= 0:
        print("Error: Amount must be positive", file=sys.stderr)
        return 1

    # Fetch market data
    market = fetch_market_by_id(market_id)
    if not market:
        print(f"Error: Market {market_id} not found", file=sys.stderr)
        return 1

    question = market.get('question', 'Unknown')

    # Check if safe category (warn but allow)
    if not is_safe_category(question):
        category = get_category(question)
        print(f"⚠️  WARNING: This market is in category '{category}' which has historical upsets!")
        if not args.force:
            confirm = input("Are you sure you want to proceed? (y/N): ")
            if confirm.lower() != 'y':
                print("Trade cancelled.")
                return 0

    # Parse outcomes and prices
    outcomes_prices = parse_outcome_prices(
        market.get('outcomes', '[]'),
        market.get('outcomePrices', '[]')
    )

    if not outcomes_prices:
        print("Error: Could not parse market outcomes/prices", file=sys.stderr)
        return 1

    # Find the high probability outcome
    hpb_outcome = None
    hpb_price = 0
    for outcome, price in outcomes_prices:
        if MIN_PROBABILITY <= price <= MAX_PROBABILITY:
            if price > hpb_price:
                hpb_outcome = outcome
                hpb_price = price

    if not hpb_outcome:
        print(f"Error: No outcome in {MIN_PROBABILITY*100:.0f}%-{MAX_PROBABILITY*100:.0f}% range", file=sys.stderr)
        return 1

    # Allow override
    if args.outcome:
        for outcome, price in outcomes_prices:
            if outcome.lower() == args.outcome.lower():
                hpb_outcome = outcome
                hpb_price = price
                break

    # Load portfolio
    portfolio = load_portfolio()
    current_bankroll = portfolio.get("current_bankroll", DEFAULT_BANKROLL)

    if amount > current_bankroll:
        print(f"Error: Insufficient bankroll. Have ${current_bankroll:.2f}, need ${amount:.2f}", file=sys.stderr)
        return 1

    # Check if already have open position in this market
    open_trades = get_open_trades(portfolio)
    for trade in open_trades:
        if trade["market_id"] == market_id:
            print(f"Warning: Already have open position in this market ({trade['position_size']:.2f})", file=sys.stderr)
            if not args.force:
                return 1

    # Create trade record
    trade_id = f"PT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{market_id[:8]}"

    trade = {
        "trade_id": trade_id,
        "market_id": market_id,
        "question": question,
        "outcome": hpb_outcome,
        "entry_price": hpb_price,
        "position_size": amount,
        "expected_end_date": market.get('endDate', '')[:10],
        "status": "open",
        "pnl": None,
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "closed_at": None,
        "resolution_price": None,
        "category": get_category(question)
    }

    # Update portfolio
    portfolio["trades"].append(trade)
    portfolio["current_bankroll"] = current_bankroll - amount
    save_portfolio(portfolio)

    # Display confirmation
    print("=" * 60)
    print("📝 PAPER TRADE EXECUTED")
    print("=" * 60)
    print(f"Trade ID: {trade_id}")
    print(f"Market: {question[:60]}...")
    print(f"Outcome: {hpb_outcome} @ {hpb_price*100:.2f}%")
    print(f"Position: ${amount:.2f}")
    print(f"Expected Resolution: {trade['expected_end_date']}")
    print(f"Potential Profit: ${amount * (1 - hpb_price) / hpb_price:.2f}")
    print(f"Max Loss: ${amount:.2f}")
    print("=" * 60)
    print(f"Remaining Bankroll: ${portfolio['current_bankroll']:.2f}")

    return 0


def cmd_status(args):
    """Display portfolio status."""
    portfolio = load_portfolio()

    starting = portfolio.get("starting_bankroll", DEFAULT_BANKROLL)
    current = portfolio.get("current_bankroll", DEFAULT_BANKROLL)
    trades = portfolio.get("trades", [])

    open_trades = [t for t in trades if t["status"] == "open"]
    closed_trades = [t for t in trades if t["status"] in ("won", "lost")]
    wins = [t for t in trades if t["status"] == "won"]
    losses = [t for t in trades if t["status"] == "lost"]

    # Calculate metrics
    unrealized_value = sum(t["position_size"] for t in open_trades)
    realized_pnl = sum(t.get("pnl", 0) or 0 for t in closed_trades)

    win_rate = len(wins) / len(closed_trades) * 100 if closed_trades else 0

    print("=" * 60)
    print("📊 PAPER TRADING PORTFOLIO STATUS")
    print("=" * 60)

    print(f"\n💰 BANKROLL:")
    print(f"   Starting:    ${starting:,.2f}")
    print(f"   Available:   ${current:,.2f}")
    print(f"   In Positions: ${unrealized_value:,.2f}")
    print(f"   Total Value: ${current + unrealized_value:,.2f}")

    print(f"\n📈 PERFORMANCE:")
    print(f"   Realized P&L: ${realized_pnl:,.2f}")
    print(f"   Total Return: {((current + unrealized_value + realized_pnl - starting) / starting) * 100:.2f}%")

    print(f"\n🎯 STATISTICS:")
    print(f"   Total Trades: {len(trades)}")
    print(f"   Open:        {len(open_trades)}")
    print(f"   Closed:      {len(closed_trades)}")
    print(f"   Wins:        {len(wins)}")
    print(f"   Losses:      {len(losses)}")
    print(f"   Win Rate:    {win_rate:.1f}%")

    if open_trades:
        print(f"\n📂 OPEN POSITIONS ({len(open_trades)}):")
        print("-" * 60)
        for trade in open_trades:
            pot_profit = trade['position_size'] * (1 - trade['entry_price']) / trade['entry_price']
            print(f"   {trade['trade_id']}")
            print(f"   {trade['question'][:50]}...")
            print(f"   {trade['outcome']} @ {trade['entry_price']*100:.1f}% | ${trade['position_size']:.2f}")
            print(f"   Resolves: {trade['expected_end_date']} | Pot. Profit: ${pot_profit:.2f}")
            print()

    if args.verbose and closed_trades:
        print(f"\n📋 CLOSED TRADES ({len(closed_trades)}):")
        print("-" * 60)
        for trade in closed_trades[-10:]:  # Show last 10
            status_emoji = "✅" if trade["status"] == "won" else "❌"
            print(f"   {status_emoji} {trade['trade_id']} | ${trade.get('pnl', 0):+.2f}")
            print(f"      {trade['question'][:45]}...")
            print()

    print("=" * 60)
    return 0


def cmd_resolve(args):
    """Check and resolve completed markets."""
    portfolio = load_portfolio()
    open_trades = get_open_trades(portfolio)

    if not open_trades:
        print("No open positions to resolve.")
        return 0

    print("=" * 60)
    print("🔍 CHECKING FOR RESOLVED MARKETS")
    print("=" * 60)

    resolved_count = 0

    for trade in open_trades:
        market = fetch_market_by_id(trade["market_id"])
        if not market:
            print(f"⚠️  Could not fetch market {trade['market_id']}")
            continue

        # Check if market is resolved
        if not market.get('closed', False):
            days_left = days_until(market.get('endDate', ''))
            print(f"⏳ {trade['trade_id']}: Still open ({days_left or '?'} days remaining)")
            continue

        # Market is closed - determine outcome
        outcomes_prices = parse_outcome_prices(
            market.get('outcomes', '[]'),
            market.get('outcomePrices', '[]')
        )

        # Find resolution price for our outcome
        resolution_price = None
        for outcome, price in outcomes_prices:
            if outcome == trade["outcome"]:
                resolution_price = price
                break

        if resolution_price is None:
            print(f"⚠️  Could not determine resolution for {trade['trade_id']}")
            continue

        # Determine win/loss (price >= 0.99 means resolved YES, <= 0.01 means resolved NO)
        won = resolution_price >= 0.99

        # Calculate P&L
        if won:
            # We get $1 per share, paid entry_price
            pnl = trade["position_size"] * (1 - trade["entry_price"]) / trade["entry_price"]
            trade["status"] = "won"
        else:
            # We lose our entire position
            pnl = -trade["position_size"]
            trade["status"] = "lost"

        trade["pnl"] = round(pnl, 2)
        trade["closed_at"] = datetime.now(timezone.utc).isoformat()
        trade["resolution_price"] = resolution_price

        # Return capital + profit to bankroll
        if won:
            portfolio["current_bankroll"] += trade["position_size"] + pnl
        # If lost, position_size was already deducted when trade opened

        status_emoji = "✅" if won else "❌"
        print(f"{status_emoji} {trade['trade_id']}: {'WON' if won else 'LOST'} ${pnl:+.2f}")
        print(f"   {trade['question'][:50]}...")

        resolved_count += 1

    if resolved_count > 0:
        save_portfolio(portfolio)
        print(f"\n💾 Resolved {resolved_count} trades. Portfolio updated.")
    else:
        print("\nNo trades resolved.")

    return 0


def cmd_reset(args):
    """Reset the paper trading portfolio."""
    if not args.force:
        confirm = input("⚠️  This will delete all paper trades and reset bankroll. Continue? (y/N): ")
        if confirm.lower() != 'y':
            print("Reset cancelled.")
            return 0

    bankroll = args.bankroll or DEFAULT_BANKROLL

    portfolio = {
        "starting_bankroll": bankroll,
        "current_bankroll": bankroll,
        "trades": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    save_portfolio(portfolio)

    print(f"✅ Portfolio reset. Starting bankroll: ${bankroll:,.2f}")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Paper Trading System for Polymarket HPB Strategy",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  scan      Scan for safe HPB opportunities
  trade     Execute a paper trade
  status    Show portfolio status
  resolve   Check and resolve completed markets
  reset     Reset the portfolio

Examples:
  python3 scripts/paper-trader.py scan
  python3 scripts/paper-trader.py trade abc123 --amount 100
  python3 scripts/paper-trader.py status
  python3 scripts/paper-trader.py resolve
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan for safe HPB opportunities")
    scan_parser.add_argument("--max-markets", type=int, default=500, help="Maximum markets to scan")
    scan_parser.add_argument("--limit", type=int, default=10, help="Number of opportunities to display")
    scan_parser.add_argument("--quiet", "-q", action="store_true", help="Suppress progress output")

    # Trade command
    trade_parser = subparsers.add_parser("trade", help="Execute a paper trade")
    trade_parser.add_argument("market_id", help="Market ID to trade")
    trade_parser.add_argument("--amount", type=float, required=True, help="Amount to trade in USD")
    trade_parser.add_argument("--outcome", help="Override outcome selection (YES/NO)")
    trade_parser.add_argument("--force", "-f", action="store_true", help="Skip confirmations")

    # Status command
    status_parser = subparsers.add_parser("status", help="Show portfolio status")
    status_parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed trade history")

    # Resolve command
    resolve_parser = subparsers.add_parser("resolve", help="Check and resolve completed markets")

    # Reset command
    reset_parser = subparsers.add_parser("reset", help="Reset the portfolio")
    reset_parser.add_argument("--bankroll", type=float, help=f"Starting bankroll (default: ${DEFAULT_BANKROLL:,.0f})")
    reset_parser.add_argument("--force", "-f", action="store_true", help="Skip confirmation")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    commands = {
        "scan": cmd_scan,
        "trade": cmd_trade,
        "status": cmd_status,
        "resolve": cmd_resolve,
        "reset": cmd_reset
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
