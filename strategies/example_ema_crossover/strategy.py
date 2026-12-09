"""
Intraday EMA Crossover — template strategy.

Rules:
  - Universe : Nifty futures, 30-minute bars
  - Entry    : Long on bar open AFTER a fresh 9/21 EMA bullish crossover
               (signal generated on completed bar, fill on next bar open)
  - Exit     : First of — target hit, trailing ATR stop hit, or 15:15 IST force-close
  - Short    : Not traded (long-only template)
  - One trade per day max
  - No lookahead: all indicator values use completed bars only
"""
from __future__ import annotations

import pandas as pd

from backtest.data_fetch import fetch_ohlcv
from backtest.costs import nse_futures_costs


def run_backtest(config: dict) -> dict:
    df = fetch_ohlcv(
        config["underlying"],
        interval="30minute",
        from_date=config["from_date"],
        to_date=config["to_date"],
    )
    if df.empty or len(df) < 30:
        return _empty_result()

    df = df.set_index("datetime").sort_index()

    # Filter to market session only
    session_start = pd.Timestamp(config.get("session_start", "09:15")).time()
    session_end   = pd.Timestamp(config.get("session_end",   "15:15")).time()
    df = df[df.index.time >= session_start]
    df = df[df.index.time <= session_end]

    if df.empty:
        return _empty_result()

    close = df["close"]
    ema9  = close.ewm(span=9,  adjust=False).mean()
    ema21 = close.ewm(span=21, adjust=False).mean()
    atr   = _atr(df, config.get("trail", {}).get("atr_period", 10))

    target_pct  = config.get("target_pct",       0.4)  / 100
    stop_pct    = config.get("initial_stop_pct", 0.25) / 100
    atr_mult    = config.get("trail", {}).get("atr_multiplier", 1.2)
    lot_size    = config.get("lot_size", 25)
    capital     = float(config.get("initial_capital", 500_000))
    force_close = pd.Timestamp(config.get("session_end", "15:15")).time()

    trades: list[dict] = []
    equity_curve: dict = {}
    portfolio   = capital
    in_trade    = False
    entry_price = trail_stop = 0.0
    entry_dt    = None
    lots        = 1
    traded_today: set = set()      # one trade per day

    for i in range(22, len(df)):
        bar_dt    = df.index[i]
        bar_date  = bar_dt.date()
        bar_open  = float(df["open"].iloc[i])
        bar_close = float(close.iloc[i])
        is_last   = bar_dt.time() >= force_close

        # Signals on completed bar i-1
        prev_cross = ema9.iloc[i - 1] > ema21.iloc[i - 1]
        prev_prev  = ema9.iloc[i - 2] > ema21.iloc[i - 2]
        signal_up  = bool(prev_cross and not prev_prev)

        # ── Entry ──────────────────────────────────────────────────────────
        if not in_trade and signal_up and bar_date not in traded_today and not is_last:
            lots        = max(1, int(portfolio * 0.9 / (bar_open * lot_size)))
            entry_price = bar_open
            entry_dt    = bar_dt
            trail_stop  = entry_price * (1 - stop_pct)
            in_trade    = True
            cost        = nse_futures_costs(entry_price * lot_size * lots, is_buy=True)
            portfolio  -= cost

        # ── Exit ───────────────────────────────────────────────────────────
        elif in_trade:
            new_trail  = bar_close - float(atr.iloc[i]) * atr_mult
            trail_stop = max(trail_stop, new_trail)

            hit_target = bar_close >= entry_price * (1 + target_pct)
            hit_stop   = bar_close <= trail_stop

            if hit_target or hit_stop or is_last:
                exit_price = bar_open if not is_last else bar_close  # MKT on force-close
                pnl_raw    = (exit_price - entry_price) * lot_size * lots
                cost       = nse_futures_costs(exit_price * lot_size * lots, is_buy=False)
                pnl        = pnl_raw - cost
                portfolio += pnl

                trades.append({
                    "entry_date":  entry_dt,
                    "exit_date":   bar_dt,
                    "entry_price": entry_price,
                    "exit_price":  exit_price,
                    "pnl":         pnl,
                    "pnl_pct":     (exit_price - entry_price) / entry_price * 100,
                    "hit_target":  bool(hit_target),
                    "hit_stop":    bool(hit_stop),
                    "force_close": bool(is_last and not hit_target and not hit_stop),
                })
                in_trade = False
                traded_today.add(bar_date)

        equity_curve[bar_dt] = portfolio

    equity = pd.Series(equity_curve)
    trades_df = (
        pd.DataFrame(trades) if trades
        else pd.DataFrame(columns=[
            "entry_date", "exit_date", "entry_price", "exit_price",
            "pnl", "pnl_pct", "hit_target", "hit_stop", "force_close",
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


def _empty_result():
    return {
        "equity": pd.Series(dtype=float),
        "trades": pd.DataFrame(columns=[
            "entry_date", "exit_date", "entry_price", "exit_price",
            "pnl", "pnl_pct", "hit_target", "hit_stop", "force_close",
        ]),
    }
