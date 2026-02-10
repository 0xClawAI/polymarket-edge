#!/usr/bin/env python3
"""
Position Sizer for Polymarket HPB Strategy

Uses Kelly criterion with risk adjustments based on:
- Current probability (higher prob = smaller edge = smaller bet)
- Time to resolution (shorter = more confidence = larger bet)
- Market liquidity (lower = more slippage = smaller bet)

BT-004: Risk-adjusted Position Sizing Model
"""

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Optional


@dataclass
class PositionRecommendation:
    """Position sizing recommendation with full breakdown."""
    
    # Inputs
    probability: float
    hours_to_resolution: float
    liquidity: float
    bankroll: float
    
    # Kelly components
    edge: float
    odds: float
    full_kelly: float
    
    # Adjustments
    time_multiplier: float
    liquidity_multiplier: float
    probability_penalty: float
    fractional_kelly: float
    
    # Final recommendation
    adjusted_kelly: float
    recommended_pct: float
    recommended_amount: float
    max_position_pct: float
    
    # Risk metrics
    risk_level: str
    warnings: list


def calculate_kelly(p_win: float, b_odds: float) -> float:
    """
    Kelly Criterion: f* = (bp - q) / b
    
    Where:
    - f* = fraction of bankroll to bet
    - b = decimal odds - 1 (net profit per $1 bet)
    - p = probability of winning
    - q = probability of losing (1 - p)
    
    For HPB: buy at probability p, win 1/p if correct
    Example: buy YES at 0.96, if correct you get $1 back on $0.96 investment
    """
    if p_win <= 0 or p_win >= 1:
        return 0.0
    
    q_lose = 1 - p_win
    
    # For HPB: you pay `p` to potentially win `1`
    # Net profit on win = (1 - p) / p per unit bet
    # But we need odds in terms of profit ratio
    b = b_odds
    
    kelly = (b * p_win - q_lose) / b
    return max(0.0, kelly)


def calculate_hpb_kelly(entry_price: float, true_prob: float) -> float:
    """
    HPB-specific Kelly calculation.
    
    Entry: Buy at `entry_price` (e.g., 0.96)
    Win: Get $1 back (profit = 1 - entry_price)
    Lose: Lose entire stake
    
    Assuming true_prob equals entry_price (market is efficient),
    we actually have ZERO edge. The edge comes from:
    1. Market inefficiency (true prob > market prob)
    2. Filtered categories with higher win rates (BT-003 findings)
    
    For filtered HPB (safe categories): ~100% historical win rate
    We'll use a conservative estimate based on confidence.
    """
    if entry_price <= 0 or entry_price >= 1:
        return 0.0
    
    # Profit on win per $1 bet
    profit_on_win = (1 - entry_price) / entry_price
    
    # The "edge" is if true probability > entry price
    # For filtered HPB, historical win rate is ~100%, but we conservatively estimate
    p_win = true_prob
    q_lose = 1 - p_win
    
    # Kelly: (bp - q) / b where b = profit_on_win
    kelly = (profit_on_win * p_win - q_lose) / profit_on_win
    return max(0.0, kelly)


def time_adjustment(hours: float) -> float:
    """
    Adjust position based on time to resolution.
    
    Shorter time = more confidence = can bet more
    - < 24h: 1.0 (no penalty)
    - 24-72h: 0.9
    - 72h-1 week: 0.75
    - 1-2 weeks: 0.6
    - 2-4 weeks: 0.5
    - > 4 weeks: 0.4
    
    Returns multiplier [0.4, 1.0]
    """
    if hours <= 24:
        return 1.0
    elif hours <= 72:
        return 0.9
    elif hours <= 168:  # 1 week
        return 0.75
    elif hours <= 336:  # 2 weeks
        return 0.6
    elif hours <= 672:  # 4 weeks
        return 0.5
    else:
        return 0.4


def liquidity_adjustment(liquidity: float, position_size: float) -> float:
    """
    Adjust for slippage risk based on liquidity.
    
    If position is large relative to liquidity, reduce size.
    Rule: Position should be < 5% of liquidity for minimal slippage
    
    Returns multiplier [0.2, 1.0]
    """
    if liquidity <= 0:
        return 0.2
    
    # Impact ratio: how much of liquidity we're taking
    impact_ratio = position_size / liquidity
    
    if impact_ratio <= 0.01:  # < 1% of liquidity
        return 1.0
    elif impact_ratio <= 0.02:
        return 0.9
    elif impact_ratio <= 0.05:
        return 0.75
    elif impact_ratio <= 0.10:
        return 0.5
    else:
        return 0.2


def probability_penalty(prob: float) -> float:
    """
    Higher probability = smaller edge = smaller bet.
    
    At 96%, edge is only 4 cents per dollar.
    At 99%, edge is only 1 cent per dollar.
    
    One loss at 96¢ wipes 24 wins (breakeven needs 96% win rate)
    One loss at 99¢ wipes 99 wins (breakeven needs 99% win rate)
    
    Returns penalty multiplier [0.25, 1.0]
    """
    if prob < 0.90:
        return 1.0  # Not HPB territory
    elif prob < 0.93:
        return 0.8
    elif prob < 0.95:
        return 0.65
    elif prob < 0.97:
        return 0.5  # Standard HPB at 96%
    elif prob < 0.98:
        return 0.35
    elif prob < 0.99:
        return 0.25
    else:
        return 0.15  # Very thin edge, very small bet


def assess_risk_level(prob: float, hours: float, liquidity: float) -> tuple[str, list]:
    """
    Assess overall risk level and generate warnings.
    
    Returns (risk_level, warnings)
    """
    warnings = []
    risk_score = 0
    
    # Probability risk
    if prob >= 0.99:
        risk_score += 3
        warnings.append("EXTREME: 99%+ probability = 1 loss wipes 99 wins")
    elif prob >= 0.97:
        risk_score += 2
        warnings.append("HIGH: 97%+ probability = thin edge, high risk")
    elif prob >= 0.95:
        risk_score += 1
    
    # Time risk
    if hours > 672:  # > 4 weeks
        risk_score += 2
        warnings.append("LONG LOCKUP: >4 weeks = high opportunity cost")
    elif hours > 336:  # > 2 weeks
        risk_score += 1
        warnings.append("MODERATE LOCKUP: 2-4 weeks")
    
    # Liquidity risk
    if liquidity < 10000:
        risk_score += 2
        warnings.append("LOW LIQUIDITY: <$10K = high slippage risk")
    elif liquidity < 25000:
        risk_score += 1
        warnings.append("MODERATE LIQUIDITY: $10-25K")
    
    # Determine risk level
    if risk_score >= 5:
        return "EXTREME", warnings
    elif risk_score >= 3:
        return "HIGH", warnings
    elif risk_score >= 2:
        return "MODERATE", warnings
    else:
        return "LOW", warnings


def calculate_position(
    probability: float,
    hours_to_resolution: float,
    liquidity: float,
    bankroll: float = 10000.0,
    true_win_rate: Optional[float] = None,
    fractional_kelly: float = 0.25,
    max_position_pct: float = 10.0
) -> PositionRecommendation:
    """
    Calculate recommended position size.
    
    Args:
        probability: Current market probability (e.g., 0.96 for 96%)
        hours_to_resolution: Hours until market resolves
        liquidity: Market liquidity in USD
        bankroll: Your total bankroll in USD
        true_win_rate: Your estimated true win rate (default: use filtered HPB estimate)
        fractional_kelly: Kelly fraction to use (default: 0.25 = quarter Kelly)
        max_position_pct: Maximum position as % of bankroll (default: 10%)
    
    Returns:
        PositionRecommendation with full breakdown
    """
    warnings = []
    
    # Validate inputs
    if probability <= 0 or probability >= 1:
        raise ValueError(f"Probability must be between 0 and 1, got {probability}")
    if hours_to_resolution <= 0:
        raise ValueError(f"Hours must be positive, got {hours_to_resolution}")
    if liquidity < 0:
        raise ValueError(f"Liquidity must be non-negative, got {liquidity}")
    if bankroll <= 0:
        raise ValueError(f"Bankroll must be positive, got {bankroll}")
    
    # If no true win rate provided, estimate based on filtered HPB findings
    # BT-003 showed safe categories have ~100% win rate, but we're conservative
    if true_win_rate is None:
        # Conservative estimate: probability + small edge from category filtering
        # Higher prob = less room for edge
        edge_boost = (1 - probability) * 0.3  # 30% of the gap as edge
        true_win_rate = min(0.995, probability + edge_boost)
    
    # Calculate edge
    edge = true_win_rate - probability
    if edge <= 0:
        warnings.append("NO EDGE: True win rate <= market probability")
    
    # Calculate odds (net profit per dollar on win)
    odds = (1 - probability) / probability
    
    # Calculate full Kelly
    full_kelly = calculate_hpb_kelly(probability, true_win_rate)
    
    # Apply fractional Kelly (safer)
    base_kelly = full_kelly * fractional_kelly
    
    # Apply adjustments
    time_mult = time_adjustment(hours_to_resolution)
    prob_penalty = probability_penalty(probability)
    
    # Initial adjusted Kelly (before liquidity)
    adjusted = base_kelly * time_mult * prob_penalty
    
    # Calculate position amount for liquidity check
    initial_amount = adjusted * bankroll
    
    # Liquidity adjustment (iterative - position affects adjustment)
    liq_mult = liquidity_adjustment(liquidity, initial_amount)
    
    # Final adjusted Kelly
    final_adjusted = adjusted * liq_mult
    
    # Apply max position cap
    capped_pct = min(final_adjusted * 100, max_position_pct)
    final_amount = (capped_pct / 100) * bankroll
    
    # Risk assessment
    risk_level, risk_warnings = assess_risk_level(probability, hours_to_resolution, liquidity)
    warnings.extend(risk_warnings)
    
    # Cap warning
    if final_adjusted * 100 > max_position_pct:
        warnings.append(f"CAPPED: Kelly suggested {final_adjusted*100:.1f}%, capped at {max_position_pct}%")
    
    return PositionRecommendation(
        # Inputs
        probability=probability,
        hours_to_resolution=hours_to_resolution,
        liquidity=liquidity,
        bankroll=bankroll,
        
        # Kelly components
        edge=edge,
        odds=odds,
        full_kelly=full_kelly,
        
        # Adjustments
        time_multiplier=time_mult,
        liquidity_multiplier=liq_mult,
        probability_penalty=prob_penalty,
        fractional_kelly=fractional_kelly,
        
        # Final recommendation
        adjusted_kelly=final_adjusted,
        recommended_pct=capped_pct,
        recommended_amount=final_amount,
        max_position_pct=max_position_pct,
        
        # Risk metrics
        risk_level=risk_level,
        warnings=warnings
    )


def format_output(rec: PositionRecommendation, verbose: bool = False) -> str:
    """Format recommendation for display."""
    lines = []
    
    # Header
    lines.append("=" * 60)
    lines.append("POSITION SIZING RECOMMENDATION")
    lines.append("=" * 60)
    
    # Main recommendation
    lines.append(f"\n🎯 RECOMMENDED POSITION: {rec.recommended_pct:.2f}% of bankroll")
    lines.append(f"   Amount: ${rec.recommended_amount:,.2f} (on ${rec.bankroll:,.0f} bankroll)")
    lines.append(f"   Risk Level: {rec.risk_level}")
    
    # Inputs
    lines.append(f"\n📊 INPUTS:")
    lines.append(f"   Probability: {rec.probability*100:.1f}%")
    lines.append(f"   Hours to resolution: {rec.hours_to_resolution:.0f}h ({rec.hours_to_resolution/24:.1f} days)")
    lines.append(f"   Liquidity: ${rec.liquidity:,.0f}")
    
    if verbose:
        # Kelly breakdown
        lines.append(f"\n📈 KELLY CALCULATION:")
        lines.append(f"   Edge (est. win rate - price): {rec.edge*100:.2f}%")
        lines.append(f"   Odds (profit on win): {rec.odds:.4f} ({rec.odds*100:.2f}%)")
        lines.append(f"   Full Kelly: {rec.full_kelly*100:.2f}%")
        lines.append(f"   Fractional Kelly ({rec.fractional_kelly}x): {rec.full_kelly*rec.fractional_kelly*100:.2f}%")
        
        # Adjustments
        lines.append(f"\n🔧 ADJUSTMENTS:")
        lines.append(f"   Time multiplier: {rec.time_multiplier:.2f}x")
        lines.append(f"   Probability penalty: {rec.probability_penalty:.2f}x")
        lines.append(f"   Liquidity multiplier: {rec.liquidity_multiplier:.2f}x")
        lines.append(f"   Combined adjustment: {rec.time_multiplier * rec.probability_penalty * rec.liquidity_multiplier:.3f}x")
        lines.append(f"   Final Kelly (before cap): {rec.adjusted_kelly*100:.2f}%")
    
    # Warnings
    if rec.warnings:
        lines.append(f"\n⚠️  WARNINGS:")
        for w in rec.warnings:
            lines.append(f"   • {w}")
    
    # Expected value (quick math)
    win_profit = rec.recommended_amount * ((1 - rec.probability) / rec.probability)
    lose_amount = rec.recommended_amount
    # Assuming true win rate from Kelly calc
    true_wr = rec.probability + rec.edge
    ev = (true_wr * win_profit) - ((1 - true_wr) * lose_amount)
    
    lines.append(f"\n💰 EXPECTED VALUE:")
    lines.append(f"   If win: +${win_profit:.2f}")
    lines.append(f"   If lose: -${lose_amount:.2f}")
    lines.append(f"   Expected value: ${ev:.2f} per trade")
    
    # Breakeven analysis
    breakeven_wr = rec.probability / 1  # To break even, need win rate = entry price
    trades_to_wipe = int(1 / (1 - rec.probability)) if rec.probability < 1 else 999
    
    lines.append(f"\n📊 BREAKEVEN ANALYSIS:")
    lines.append(f"   Breakeven win rate: {breakeven_wr*100:.1f}%")
    lines.append(f"   1 loss wipes {trades_to_wipe} wins at this price")
    
    lines.append("\n" + "=" * 60)
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Position sizer for Polymarket HPB strategy using Kelly criterion"
    )
    
    # Required inputs
    parser.add_argument(
        "--prob", "-p",
        type=float,
        required=True,
        help="Current market probability (e.g., 0.96 or 96)"
    )
    parser.add_argument(
        "--hours", "-t",
        type=float,
        required=True,
        help="Hours until market resolution"
    )
    parser.add_argument(
        "--liquidity", "-l",
        type=float,
        required=True,
        help="Market liquidity in USD"
    )
    
    # Optional inputs
    parser.add_argument(
        "--bankroll", "-b",
        type=float,
        default=10000.0,
        help="Your bankroll in USD (default: $10,000)"
    )
    parser.add_argument(
        "--win-rate", "-w",
        type=float,
        default=None,
        help="Your estimated true win rate (default: auto-calculated)"
    )
    parser.add_argument(
        "--kelly-fraction", "-k",
        type=float,
        default=0.25,
        help="Fraction of Kelly to use (default: 0.25 = quarter Kelly)"
    )
    parser.add_argument(
        "--max-position", "-m",
        type=float,
        default=10.0,
        help="Maximum position as %% of bankroll (default: 10%%)"
    )
    
    # Output options
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed calculation breakdown"
    )
    parser.add_argument(
        "--json", "-j",
        action="store_true",
        help="Output as JSON"
    )
    
    args = parser.parse_args()
    
    # Normalize probability (accept both 0.96 and 96)
    prob = args.prob
    if prob > 1:
        prob = prob / 100
    
    # Normalize win rate if provided
    win_rate = args.win_rate
    if win_rate is not None and win_rate > 1:
        win_rate = win_rate / 100
    
    try:
        rec = calculate_position(
            probability=prob,
            hours_to_resolution=args.hours,
            liquidity=args.liquidity,
            bankroll=args.bankroll,
            true_win_rate=win_rate,
            fractional_kelly=args.kelly_fraction,
            max_position_pct=args.max_position
        )
        
        if args.json:
            output = {
                "inputs": {
                    "probability": rec.probability,
                    "hours_to_resolution": rec.hours_to_resolution,
                    "liquidity": rec.liquidity,
                    "bankroll": rec.bankroll
                },
                "kelly": {
                    "edge": rec.edge,
                    "odds": rec.odds,
                    "full_kelly": rec.full_kelly,
                    "fractional_kelly": rec.fractional_kelly
                },
                "adjustments": {
                    "time_multiplier": rec.time_multiplier,
                    "liquidity_multiplier": rec.liquidity_multiplier,
                    "probability_penalty": rec.probability_penalty
                },
                "recommendation": {
                    "position_pct": rec.recommended_pct,
                    "position_amount": rec.recommended_amount,
                    "max_position_pct": rec.max_position_pct,
                    "risk_level": rec.risk_level
                },
                "warnings": rec.warnings
            }
            print(json.dumps(output, indent=2))
        else:
            print(format_output(rec, verbose=args.verbose))
            
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
