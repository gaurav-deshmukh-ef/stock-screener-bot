"""Backtest metrics computation."""
from __future__ import annotations
import math
from itertools import product

import pandas as pd


def compute_metrics(equity: pd.Series, trades: pd.DataFrame, config: dict) -> dict:
    initial_capital = config.get("initial_capital", 1_000_000)
    rfr = config.get("risk_free_rate", 0.065)

    # ── equity-based metrics ───────────────────────────────────────────────
    if equity is None or equity.empty:
        total_return_pct = 0.0
        cagr_pct = 0.0
        max_dd_pct = 0.0
        sharpe = 0.0
    else:
        start_val = float(equity.iloc[0])
        end_val   = float(equity.iloc[-1])
        n_days    = len(equity)

        total_return_pct = (end_val - start_val) / start_val * 100

        years = n_days / 252
        if years > 0 and end_val > 0 and start_val > 0:
            cagr_pct = ((end_val / start_val) ** (1 / years) - 1) * 100
        else:
            cagr_pct = 0.0

        roll_max = equity.cummax()
        dd = (equity - roll_max) / roll_max * 100
        max_dd_pct = float(dd.min()) if not dd.empty else 0.0

        daily_returns = equity.pct_change().dropna()
        if len(daily_returns) > 1:
            daily_rfr = rfr / 252
            excess = daily_returns - daily_rfr
            std = float(excess.std())
            sharpe = float(excess.mean() / std * math.sqrt(252)) if std > 0 else 0.0
        else:
            sharpe = 0.0

    # ── trade-based metrics ────────────────────────────────────────────────
    if trades is None or trades.empty:
        return {
            "total_return_pct": total_return_pct,
            "cagr_pct": cagr_pct,
            "max_drawdown_pct": max_dd_pct,
            "sharpe": sharpe,
            "win_rate_pct": 0.0,
            "avg_win_pct": 0.0,
            "avg_loss_pct": 0.0,
            "profit_factor": 0.0,
            "trade_count": 0,
            "avg_holding_days": 0.0,
            "pct_hit_target": 0.0,
            "pct_hit_stop": 0.0,
        }

    n = len(trades)
    wins  = trades[trades["pnl_pct"] > 0]
    losses = trades[trades["pnl_pct"] <= 0]

    win_rate_pct = len(wins) / n * 100 if n > 0 else 0.0
    avg_win_pct  = float(wins["pnl_pct"].mean())  if not wins.empty  else 0.0
    avg_loss_pct = float(losses["pnl_pct"].mean()) if not losses.empty else 0.0

    gross_profit = float(wins["pnl_pct"].sum())   if not wins.empty  else 0.0
    gross_loss   = float(losses["pnl_pct"].sum())  if not losses.empty else 0.0
    if gross_loss == 0:
        profit_factor = float("inf") if gross_profit > 0 else 0.0
    else:
        profit_factor = gross_profit / abs(gross_loss)

    if "entry_date" in trades.columns and "exit_date" in trades.columns:
        try:
            holding = (pd.to_datetime(trades["exit_date"]) - pd.to_datetime(trades["entry_date"])).dt.days
            avg_holding_days = float(holding.mean())
        except Exception:
            avg_holding_days = 0.0
    else:
        avg_holding_days = 0.0

    pct_hit_target = float(trades["hit_target"].sum() / n * 100) if "hit_target" in trades.columns else 0.0
    pct_hit_stop   = float(trades["hit_stop"].sum()   / n * 100) if "hit_stop"   in trades.columns else 0.0

    return {
        "total_return_pct": total_return_pct,
        "cagr_pct": cagr_pct,
        "max_drawdown_pct": max_dd_pct,
        "sharpe": sharpe,
        "win_rate_pct": win_rate_pct,
        "avg_win_pct": avg_win_pct,
        "avg_loss_pct": avg_loss_pct,
        "profit_factor": profit_factor,
        "trade_count": n,
        "avg_holding_days": avg_holding_days,
        "pct_hit_target": pct_hit_target,
        "pct_hit_stop": pct_hit_stop,
    }


def sensitivity_table(run_fn, base_config: dict, param_grid: dict) -> pd.DataFrame:
    """Run run_fn over every combination in param_grid; return results DataFrame."""
    keys = list(param_grid.keys())
    values = [param_grid[k] for k in keys]
    rows = []
    for combo in product(*values):
        cfg = {**base_config, **dict(zip(keys, combo))}
        try:
            m = run_fn(cfg)
        except Exception as e:
            m = {"error": str(e)}
        row = dict(zip(keys, combo))
        row.update(m)
        rows.append(row)
    return pd.DataFrame(rows)
