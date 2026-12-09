# EMA Crossover (Template)

> **Verdict: Needs Review (only 1 trades — insufficient sample)**
> Generated: 2026-12-09

## 1. Hypothesis

When the 9-day EMA crosses above the 21-day EMA on Nifty 50 futures (daily bars), price tends to continue higher. We go long on the crossover and exit on the reverse crossover, a target hit, or a trailing stop. This is a classic trend-following hypothesis and is expected to work in trending markets but suffer in choppy ones. This strategy is a TEMPLATE to verify the pipeline — it has not been tuned or validated.


## 2. Parameters and Assumptions

| Parameter | Value |
|-----------|-------|
| Instrument | Nifty Futures |
| Timeframe | day |
| In-sample period | 2024-01-01 → 2024-09-30 |
| Out-of-sample period | 2024-10-01 → 2025-01-31 |
| Target | 1.5% |
| Initial stop | 0.75% |
| Trail type | atr |
| Initial capital | ₹1,000,000 |
| Lot size | 50 |
| Slippage | 0.05% per leg |
| Costs included | Brokerage ₹20/order, STT, exchange charges, GST, SEBI charges |

## 3. Metrics

### In-sample (2024-01-01 → 2024-09-30)

| Metric | Value |
|--------|-------|
| Total Return | 1.5% |
| CAGR | 2.3% |
| Max Drawdown | -0.8% |
| Sharpe Ratio | -1.65 |
| Win Rate | 80.0% |
| Avg Win | 0.6% |
| Avg Loss | -0.5% |
| Profit Factor | 4.47 |
| Trade Count | 5 |
| Avg Holding (days) | 8.0 |
| % Hit Target | 40.0% |
| % Hit Stop | 60.0% |

### Out-of-sample (2024-10-01 → 2025-01-31)

| Metric | Value |
|--------|-------|
| Total Return | 0.3% |
| CAGR | 1.4% |
| Max Drawdown | -0.1% |
| Sharpe Ratio | -6.17 |
| Win Rate | 100.0% |
| Avg Win | 0.4% |
| Avg Loss | 0.0% |
| Profit Factor | ∞ |
| Trade Count | 1 |
| Avg Holding (days) | 13.0 |
| % Hit Target | 0.0% |
| % Hit Stop | 100.0% |

## 4. In-sample vs Out-of-sample

| Metric | In-Sample | Out-of-Sample |
|--------|-----------|---------------|
| Total Return | 1.5% | 0.3% |
| CAGR | 2.3% | 1.4% |
| Max Drawdown | -0.8% | -0.1% |
| Sharpe | -1.65 | -6.17 |
| Win Rate | 80.0% | 100.0% |
| Trade Count | 5 | 1 |

## 5. Sensitivity Analysis

|   target_pct |   initial_stop_pct |   total_return_pct |   cagr_pct |   max_drawdown_pct |    sharpe |   win_rate_pct |   avg_win_pct |   avg_loss_pct |   profit_factor |   trade_count |   avg_holding_days |   pct_hit_target |   pct_hit_stop |
|-------------:|-------------------:|-------------------:|-----------:|-------------------:|----------:|---------------:|--------------:|---------------:|----------------:|--------------:|-------------------:|-----------------:|---------------:|
|          1   |               0.5  |           2.77651  |   4.3798   |         -0.0657914 | -0.973097 |            100 |      0.59704  |       0        |       inf       |             5 |                6.6 |               60 |             40 |
|          1   |               0.75 |           2.77651  |   4.3798   |         -0.0657914 | -0.973097 |            100 |      0.59704  |       0        |       inf       |             5 |                6.6 |               60 |             40 |
|          1   |               1    |           1.73291  |   2.72563  |         -0.792422  | -1.59475  |             80 |      0.645256 |      -0.548559 |         4.7051  |             5 |                7.4 |               60 |             40 |
|          1.5 |               0.5  |           1.49482  |   2.34958  |         -0.771563  | -1.64771  |             80 |      0.577465 |      -0.516363 |         4.47333 |             5 |                8   |               40 |             60 |
|          1.5 |               0.75 |           1.49482  |   2.34958  |         -0.771563  | -1.64771  |             80 |      0.577465 |      -0.516363 |         4.47333 |             5 |                8   |               40 |             60 |
|          1.5 |               1    |           0.45122  |   0.707158 |         -1.50527   | -2.18613  |             60 |      0.635228 |      -0.532461 |         1.78951 |             5 |                8.8 |               40 |             60 |
|          2   |               0.5  |           1.53404  |   2.41149  |         -0.771563  | -1.60596  |             80 |      0.585738 |      -0.516363 |         4.53742 |             5 |                9.6 |               20 |             80 |
|          2   |               0.75 |           1.53404  |   2.41149  |         -0.771563  | -1.60596  |             80 |      0.585738 |      -0.516363 |         4.53742 |             5 |                9.6 |               20 |             80 |
|          2   |               1    |           0.490444 |   0.768715 |         -1.50527   | -2.14112  |             60 |      0.646259 |      -0.532461 |         1.82058 |             5 |               10.4 |               20 |             80 |

## 6. Equity Curves

### In-sample
![In-sample equity curve](assets/example_ema_crossover/equity_is.png)

### Out-of-sample
![Out-of-sample equity curve](assets/example_ema_crossover/equity_oos.png)

## 7. Conclusion

**Verdict: Needs Review (only 1 trades — insufficient sample)**

The strategy requires further review. Needs Review (only 1 trades — insufficient sample). Collect more trade data before drawing conclusions.
