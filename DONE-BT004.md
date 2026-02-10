# DONE-BT004: Risk-adjusted Position Sizing Model

**Completed:** 2026-02-04  
**Deliverable:** `scripts/position-sizer.py`

## Summary

Built a Kelly criterion-based position sizer that recommends position sizes based on market characteristics. Uses fractional Kelly (default 25%) with risk adjustments for HPB (High Probability Bonds) strategy.

## Features

### Core Kelly Calculation
- Full Kelly criterion: `f* = (bp - q) / b`
- Fractional Kelly support (default 0.25x for safety)
- Automatic edge estimation from filtered HPB win rates

### Risk Adjustments

1. **Time to Resolution**
   - < 24h: 1.0x (no penalty)
   - 24-72h: 0.9x
   - 1 week: 0.75x
   - 2 weeks: 0.6x
   - 4 weeks: 0.5x
   - > 4 weeks: 0.4x

2. **Liquidity/Slippage**
   - < 1% of liquidity: 1.0x
   - 1-2%: 0.9x
   - 2-5%: 0.75x
   - 5-10%: 0.5x
   - > 10%: 0.2x

3. **Probability Penalty** (higher prob = thinner edge)
   - < 93%: 0.8x
   - 93-95%: 0.65x
   - 95-97%: 0.5x
   - 97-98%: 0.35x
   - 98-99%: 0.25x
   - > 99%: 0.15x

### Risk Assessment
- Generates risk level: LOW, MODERATE, HIGH, EXTREME
- Automatic warnings for dangerous parameters
- Breakeven analysis (shows "1 loss wipes X wins")

### CLI Interface
```bash
# Basic usage
python3 scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000

# With custom bankroll
python3 scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000 --bankroll 5000

# Verbose mode (shows calculation breakdown)
python3 scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000 --verbose

# JSON output (for integration with other scripts)
python3 scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000 --json

# Custom Kelly fraction and max position
python3 scripts/position-sizer.py --prob 0.96 --hours 24 --liquidity 50000 --kelly-fraction 0.5 --max-position 5
```

### Arguments
| Arg | Short | Default | Description |
|-----|-------|---------|-------------|
| `--prob` | `-p` | Required | Market probability (0.96 or 96) |
| `--hours` | `-t` | Required | Hours to resolution |
| `--liquidity` | `-l` | Required | Market liquidity in USD |
| `--bankroll` | `-b` | $10,000 | Your bankroll |
| `--win-rate` | `-w` | Auto | Override true win rate |
| `--kelly-fraction` | `-k` | 0.25 | Kelly fraction (safety) |
| `--max-position` | `-m` | 10% | Max position cap |
| `--verbose` | `-v` | False | Show calculation details |
| `--json` | `-j` | False | Output JSON |

## Test Results

### Test 1: Standard HPB (96%, 24h, $50K liquidity)
```
🎯 RECOMMENDED POSITION: 3.75% of bankroll
   Amount: $375.00 (on $10,000 bankroll)
   Risk Level: LOW
```

### Test 2: High prob (98%, 1 week, $15K liquidity)
```
🎯 RECOMMENDED POSITION: 1.41% of bankroll
   Amount: $70.31 (on $5,000 bankroll)
   Risk Level: HIGH
   Warnings: thin edge, moderate liquidity
```

### Test 3: Extreme risk (99%, 1 month, $8K liquidity)
```
🎯 RECOMMENDED POSITION: 0.45% of bankroll
   Amount: $45.00 (on $10,000 bankroll)
   Risk Level: EXTREME
   Warnings: 1 loss wipes 99 wins, long lockup, low liquidity
```

## Key Design Decisions

1. **Fractional Kelly (25%)**: Full Kelly is too aggressive. Literature suggests 1/4 to 1/2 Kelly for real trading.

2. **10% max position cap**: Per BT-003 findings, never risk more than 10% on a single HPB trade.

3. **Conservative edge estimation**: We don't assume market inefficiency. Edge comes from filtered category selection (per BT-003: safe categories = 100% historical win rate).

4. **Multiplicative adjustments**: All penalties multiply together, so multiple risks compound appropriately.

## Integration Points

- JSON output works with cron/automation
- Can be called from Python as a module
- Compatible with existing `hpb-scanner.py` output

## Next Steps (for PT phase)

- Integrate with paper trading system
- Add market category input (per BT-003 safe category filtering)
- Log position recommendations to track accuracy
