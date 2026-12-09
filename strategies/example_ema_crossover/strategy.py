"""
EMA Crossover template strategy.
Signals use only completed bars; fills on the NEXT bar open (no lookahead).
"""
from __future__ import annotations

import pandas as pd

from backtest.data_fetch import fetch_candles
from backtest.costs import nse_futures_costs


def run_backtest(config: dict) -> dict:
    """
    Returns:
        equity : pd.Series (index=date, values=portfolio value)
        trades : pd.DataFrame
    """
    df = fetch_candles(
        config["instrument_key"],
        interval="day",
        from_date=config["from_date"],
        to_date=config["to_date"],
    )
    if df.empty or len(df) < 30:
        return _empty_result(config)

    df = df.set_index("datetime").sort_index()
    close = df["close"]

    # Indicators — computed on completed bars only
    ema9  = close.ewm(span=9,  adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()
    atr_period = config.get("trail", {}).get("atr_period", 14)
    atr = _atr(df, atr_period)

    target_pct = config.get("target_pct", 1.5) / 100
    stop_pct   = config.get("initial_stop_pct", 0.75) / 100
    atr_mult   = config.get("trail", {}).get("atr_multiplier", 1.5)
    lot_size   = config.get("lot_size", 50)
    capital    = config.get("initial_capital", 1_000_000)

    trades: list[dict] = []
    equity_curve: dict = {}
    portfolio  = float(capital)
    in_trade   = False
    entry_price = trail_stop = 0.0
    entry_date  = None
    lots = 1

    for i in range(22, len(df)):
        bar_date  = df.index[i]
        bar_open  = float(df["open"].iloc[i])   # fill price (next bar open)
        bar_close = float(close.iloc[i])

        prev_cross  = ema9.iloc[i - 1] > ema21.iloc[i - 1]
        prev_prev   = ema9.iloc[i - 2] > ema21.iloc[i - 2]
        signal_up   = bool(prev_cross and not prev_prev)   # fresh crossover on completed bar i-1
        signal_down = bool(not prev_cross and prev_prev)   # fresh cross-under

        if not in_trade and signal_up:
            lots = max(1, int(portfolio * 0.9 / (bar_open * lot_size)))
            entry_price = bar_open
            entry_date  = bar_date
            trail_stop  = entry_price * (1 - stop_pct)
            in_trade    = True
            cost = nse_futures_costs(entry_price * lot_size * lots, is_buy=True)
            portfolio -= cost

        elif in_trade:
            # Update trailing stop
            new_trail = bar_close - float(atr.iloc[i]) * atr_mult
            trail_stop = max(trail_stop, new_trail)

            hit_target  = bar_close >= entry_price * (1 + target_pct)
            hit_stop    = bar_close <= trail_stop
            exit_signal = signal_down

            if hit_target or hit_stop or exit_signal:
                exit_price = bar_open  # fill on next bar open
                pnl_raw = (exit_price - entry_price) * lot_size * lots
                cost = nse_futures_costs(exit_price * lot_size * lots, is_buy=False)
                pnl = pnl_raw - cost
                portfolio += pnl

                trades.append({
                    "entry_date":  entry_date,
                    "exit_date":   bar_date,
                    "entry_price": entry_price,
                    "exit_price":  exit_price,
                    "pnl":         pnl,
                    "pnl_pct":     (exit_price - entry_price) / entry_price * 100,
                    "hit_target":  bool(hit_target),
                    "hit_stop":    bool(hit_stop),
                })
                in_trade = False

        equity_curve[bar_date] = portfolio

    equity = pd.Series(equity_curve)
    trades_df = (
        pd.DataFrame(trades) if trades
        else pd.DataFrame(columns=[
            "entry_date", "exit_date", "entry_price", "exit_price",
            "pnl", "pnl_pct", "hit_target", "hit_stop",
        ])
    )
    return {"equity": equity, "trades": trades_df}


def _atr(df: pd.DataFrame, period: int) -> pd.Series:
    high, low, prev_close = df["high"], df["low"], df["close"].shift(1)
    tr = pd.concat(
        [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return tr.ewm(span=period, adjust=False).mean()


def _empty_result(config):
    return {
        "equity": pd.Series(dtype=float),
        "trades": pd.DataFrame(columns=[
            "entry_date", "exit_date", "entry_price", "exit_price",
            "pnl", "pnl_pct", "hit_target", "hit_stop",
        ]),
    }
