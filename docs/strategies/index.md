# Strategy Backtest Index

Generated: 2026-12-09

## Verdict Rules

- **Pass**: OOS net return (after all costs) is positive; average return per trade ≥ target_pct; max drawdown within the strategy's limit; result holds across the majority of the sensitivity grid.
- **Fail**: OOS results are negative, or the edge disappears outside in-sample.
- **Needs Review**: Anything in between, or fewer than 20 trades — state the count.

## Results

| Strategy | Date Run | Instrument | Total Return | CAGR | Max DD | Trades | Win Rate | OOS Return | Verdict |
|----------|----------|------------|-------------|------|--------|--------|----------|------------|---------|
| [Intraday EMA Crossover (Template)](example_ema_crossover.md) | 2026-12-09 | Nifty Futures | 1.1% | 0.4% | -1.8% | 13 | 61.5% | 1.1% | **Needs Review (only 13 trades — insufficient sample)** |
