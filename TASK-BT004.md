# BT-004: Risk-adjusted Position Sizing Model

## Goal
Create a script that recommends position size based on market characteristics

## Test Criteria
Script that recommends position size based on: time to resolution, current probability, market depth

## Context
- HPB strategy at 96¢ is risky (one loss wipes 24 wins)
- Need smarter position sizing to manage risk
- Could make marginal strategies viable

## Deliverable
Create `scripts/position-sizer.py` that:
1. Takes inputs: current_probability, time_to_resolution_hours, market_liquidity
2. Calculates Kelly criterion for optimal bet size
3. Applies risk adjustments based on:
   - Higher probability = smaller edge = smaller bet
   - Shorter time = higher confidence = can bet more
   - Lower liquidity = more slippage risk = smaller bet
4. Returns recommended position as % of bankroll
5. Includes CLI interface for testing

## Example usage
```
python scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000
# Output: Recommended position: 2.1% of bankroll ($210 on $10k)
```

## When Done
1. Create DONE-BT004.md summarizing what you built
2. Test the script works
