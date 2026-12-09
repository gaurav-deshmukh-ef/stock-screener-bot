# Strategy Backtest Index

No strategies have been run yet. Push a strategy under `strategies/<slug>/` to trigger a backtest.

## Verdict Rules

- **Pass**: OOS net return (after all costs) is positive; average return per trade ≥ target_pct; max drawdown within the strategy's limit; result holds across the majority of the sensitivity grid.
- **Fail**: OOS results are negative, or the edge disappears outside in-sample.
- **Needs Review**: Anything in between, or fewer than 20 trades.
