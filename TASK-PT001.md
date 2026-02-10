# PT-001: Paper Trading System

## Goal
Build a paper trading system that simulates HPB trades without real money.

## Test Criteria
Script simulates trades without real money, tracks hypothetical P&L

## Requirements

Create `scripts/paper-trader.py` that:

### 1. Market Filter (from BT-003 findings)
Only consider "safe" categories:
- Sports (`will .+ win`)
- Political (`will .+ before`)
- Elon tweets (`will elon`)
Exclude: weather, earnings, Trump phrases, deadline markets

### 2. Position Sizing Integration
Use `scripts/position-sizer.py` to determine bet size for each trade

### 3. Paper Trade Logging
Track each trade with:
- Market question
- Entry price, position size
- Expected resolution date
- Outcome (pending/won/lost)
- P&L when resolved

Store in `paper-trades.json`

### 4. Portfolio Summary
- Starting bankroll: $10,000 (simulated)
- Current bankroll
- Open positions
- Closed P&L
- Win rate

### 5. CLI Interface
```bash
# Scan for opportunities and show recommendations
python3 scripts/paper-trader.py scan

# Execute a paper trade
python3 scripts/paper-trader.py trade <market_id> --amount <$>

# Check portfolio status
python3 scripts/paper-trader.py status

# Resolve completed markets
python3 scripts/paper-trader.py resolve
```

## Integration Points
- Use Polymarket API for market data
- Use position-sizer.py for sizing
- Use category filters from failure-analysis.md

## When Done
1. Test each CLI command works
2. Create DONE-PT001.md with summary
