# EMA Crossover (Template)

> **Verdict: Needs Review (only 3 trades — insufficient sample)**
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
| Total Return | -2.3% |
| CAGR | -3.3% |
| Max Drawdown | -4.0% |
| Sharpe Ratio | -2.90 |
| Win Rate | 33.3% |
| Avg Win | 0.9% |
| Avg Loss | -0.8% |
| Profit Factor | 0.56 |
| Trade Count | 6 |
| Avg Holding (days) | 4.8 |
| % Hit Target | 16.7% |
| % Hit Stop | 66.7% |

### Out-of-sample (2024-10-01 → 2025-01-31)

| Metric | Value |
|--------|-------|
| Total Return | -0.2% |
| CAGR | -0.9% |
| Max Drawdown | -1.6% |
| Sharpe Ratio | -1.60 |
| Win Rate | 33.3% |
| Avg Win | 1.6% |
| Avg Loss | -0.7% |
| Profit Factor | 1.11 |
| Trade Count | 3 |
| Avg Holding (days) | 13.0 |
| % Hit Target | 33.3% |
| % Hit Stop | 33.3% |

## 4. In-sample vs Out-of-sample

| Metric | In-Sample | Out-of-Sample |
|--------|-----------|---------------|
| Total Return | -2.3% | -0.2% |
| CAGR | -3.3% | -0.9% |
| Max Drawdown | -4.0% | -1.6% |
| Sharpe | -2.90 | -1.60 |
| Win Rate | 33.3% | 33.3% |
| Trade Count | 6 | 3 |

## 5. Sensitivity Analysis

|   target_pct |   initial_stop_pct |   total_return_pct |   cagr_pct |   max_drawdown_pct |   sharpe |   win_rate_pct |   avg_win_pct |   avg_loss_pct |   profit_factor |   trade_count |   avg_holding_days |   pct_hit_target |   pct_hit_stop |
|-------------:|-------------------:|-------------------:|-----------:|-------------------:|---------:|---------------:|--------------:|---------------:|----------------:|--------------:|-------------------:|-----------------:|---------------:|
|          1   |               0.5  |          0.0515759 |  0.0747048 |           -2.51439 | -2.07567 |        50      |      0.903845 |      -0.648575 |        1.39359  |             6 |            3.83333 |          33.3333 |        50      |
|          1   |               0.75 |         -1.02527   | -1.48146   |           -3.57243 | -2.25848 |        50      |      0.903845 |      -0.976197 |        0.925884 |             6 |            4.5     |          33.3333 |        50      |
|          1   |               1    |         -1.48757   | -2.1472    |           -4.02665 | -2.27405 |        50      |      0.903845 |      -1.11973  |        0.807202 |             6 |            4.66667 |          33.3333 |        50      |
|          1.5 |               0.5  |         -1.24378   | -1.79631   |           -2.96845 | -2.80485 |        33.3333 |      0.929936 |      -0.579409 |        0.802487 |             6 |            4.16667 |          16.6667 |        66.6667 |
|          1.5 |               0.75 |         -2.32063   | -3.34336   |           -4.02649 | -2.89682 |        33.3333 |      0.929936 |      -0.825126 |        0.563512 |             6 |            4.83333 |          16.6667 |        66.6667 |
|          1.5 |               1    |         -2.78292   | -4.00517   |           -4.48071 | -2.86368 |        33.3333 |      0.929936 |      -0.932773 |        0.49848  |             6 |            5       |          16.6667 |        66.6667 |
|          2   |               0.5  |         -1.25746   | -1.816     |           -2.96885 | -2.82449 |        33.3333 |      0.923698 |      -0.579409 |        0.797103 |             6 |            8       |          16.6667 |        66.6667 |
|          2   |               0.75 |         -2.33431   | -3.36296   |           -4.02703 | -2.91268 |        33.3333 |      0.923698 |      -0.825126 |        0.559731 |             6 |            8.66667 |          16.6667 |        66.6667 |
|          2   |               1    |         -2.7966    | -4.02473   |           -4.48131 | -2.87754 |        33.3333 |      0.923698 |      -0.932773 |        0.495135 |             6 |            8.83333 |          16.6667 |        66.6667 |

## 6. Equity Curves

### In-sample
![In-sample equity curve](assets/example_ema_crossover/equity_is.png)

### Out-of-sample
![Out-of-sample equity curve](assets/example_ema_crossover/equity_oos.png)

## 7. Conclusion

**Verdict: Needs Review (only 3 trades — insufficient sample)**

The strategy requires further review. Needs Review (only 3 trades — insufficient sample). Collect more trade data before drawing conclusions.
