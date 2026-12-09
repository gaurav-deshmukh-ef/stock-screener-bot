# Intraday EMA Crossover (Template)

> **Verdict: Needs Review (only 13 trades — insufficient sample)**
> Generated: 2026-12-09

## 1. Hypothesis

When the 9-bar EMA crosses above the 21-bar EMA on Nifty futures 30-minute bars, price tends to continue higher intraday. We enter long on the bar after the crossover, target a fixed R:R of 1.5, trail with ATR, and force-close any open position by 15:15 IST to avoid overnight risk. This is a classic intraday trend-following template — it has NOT been tuned or validated for live trading.


## 2. Parameters and Assumptions

| Parameter | Value |
|-----------|-------|
| Instrument | Nifty Futures |
| Timeframe | 30minute |
| In-sample period | 2024-06-01 → 2024-09-30 |
| Out-of-sample period | 2024-10-01 → 2024-11-30 |
| Target | 0.4% |
| Initial stop | 0.25% |
| Trail type | atr |
| Initial capital | ₹500,000 |
| Lot size | 25 |
| Slippage | 0.05% per leg |
| Costs included | Brokerage ₹20/order, STT, exchange charges, GST, SEBI charges |

## 3. Metrics

### In-sample (2024-06-01 → 2024-09-30)

| Metric | Value |
|--------|-------|
| Total Return | -6.1% |
| CAGR | -1.1% |
| Max Drawdown | -6.9% |
| Sharpe Ratio | -3.17 |
| Win Rate | 50.0% |
| Avg Win | 0.9% |
| Avg Loss | -1.2% |
| Profit Factor | 0.72 |
| Trade Count | 28 |
| Avg Holding (days) | 0.0 |
| % Hit Target | 50.0% |
| % Hit Stop | 50.0% |

### Out-of-sample (2024-10-01 → 2024-11-30)

| Metric | Value |
|--------|-------|
| Total Return | 1.1% |
| CAGR | 0.4% |
| Max Drawdown | -1.8% |
| Sharpe Ratio | -3.98 |
| Win Rate | 61.5% |
| Avg Win | 0.8% |
| Avg Loss | -0.8% |
| Profit Factor | 1.54 |
| Trade Count | 13 |
| Avg Holding (days) | 0.0 |
| % Hit Target | 61.5% |
| % Hit Stop | 38.5% |

## 4. In-sample vs Out-of-sample

| Metric | In-Sample | Out-of-Sample |
|--------|-----------|---------------|
| Total Return | -6.1% | 1.1% |
| CAGR | -1.1% | 0.4% |
| Max Drawdown | -6.9% | -1.8% |
| Sharpe | -3.17 | -3.98 |
| Win Rate | 50.0% | 61.5% |
| Trade Count | 28 | 13 |

## 5. Sensitivity Analysis

|   target_pct |   initial_stop_pct |   total_return_pct |   cagr_pct |   max_drawdown_pct |   sharpe |   win_rate_pct |   avg_win_pct |   avg_loss_pct |   profit_factor |   trade_count |   avg_holding_days |   pct_hit_target |   pct_hit_stop |
|-------------:|-------------------:|-------------------:|-----------:|-------------------:|---------:|---------------:|--------------:|---------------:|----------------:|--------------:|-------------------:|-----------------:|---------------:|
|          0.3 |               0.2  |           -7.48948 |  -1.3625   |           -8.03259 | -3.33884 |             50 |      0.731674 |       -1.19803 |        0.61073  |            28 |                  0 |               50 |             50 |
|          0.3 |               0.25 |           -7.48948 |  -1.3625   |           -8.03259 | -3.33884 |             50 |      0.731674 |       -1.19803 |        0.61073  |            28 |                  0 |               50 |             50 |
|          0.3 |               0.3  |           -7.48948 |  -1.3625   |           -8.03259 | -3.33884 |             50 |      0.731674 |       -1.19803 |        0.61073  |            28 |                  0 |               50 |             50 |
|          0.4 |               0.2  |           -6.14635 |  -1.11162  |           -6.87413 | -3.17025 |             50 |      0.857539 |       -1.19803 |        0.71579  |            28 |                  0 |               50 |             50 |
|          0.4 |               0.25 |           -6.14635 |  -1.11162  |           -6.87413 | -3.17025 |             50 |      0.857539 |       -1.19803 |        0.71579  |            28 |                  0 |               50 |             50 |
|          0.4 |               0.3  |           -6.14635 |  -1.11162  |           -6.87413 | -3.17025 |             50 |      0.857539 |       -1.19803 |        0.71579  |            28 |                  0 |               50 |             50 |
|          0.5 |               0.2  |           -5.44285 |  -0.981402 |           -6.34502 | -3.09377 |             50 |      0.916479 |       -1.19803 |        0.764987 |            28 |                  0 |               50 |             50 |
|          0.5 |               0.25 |           -5.44285 |  -0.981402 |           -6.34502 | -3.09377 |             50 |      0.916479 |       -1.19803 |        0.764987 |            28 |                  0 |               50 |             50 |
|          0.5 |               0.3  |           -5.44285 |  -0.981402 |           -6.34502 | -3.09377 |             50 |      0.916479 |       -1.19803 |        0.764987 |            28 |                  0 |               50 |             50 |

## 6. Equity Curves

### In-sample
![In-sample equity curve](assets/example_ema_crossover/equity_is.png)

### Out-of-sample
![Out-of-sample equity curve](assets/example_ema_crossover/equity_oos.png)

## 7. Conclusion

**Verdict: Needs Review (only 13 trades — insufficient sample)**

The strategy requires further review. Needs Review (only 13 trades — insufficient sample). Collect more trade data before drawing conclusions.
