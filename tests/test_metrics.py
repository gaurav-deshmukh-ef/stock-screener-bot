"""Unit tests for backtest.costs and backtest.metrics."""
import math
import pandas as pd
import pytest

from backtest.costs import nse_futures_costs, round_trip_cost_pct
from backtest.metrics import compute_metrics, sensitivity_table


# ── costs ─────────────────────────────────────────────────────────────────────

def test_buy_has_no_stt():
    cost_buy  = nse_futures_costs(1_000_000, is_buy=True)
    cost_sell = nse_futures_costs(1_000_000, is_buy=False)
    # STT is 0.01% of 1_000_000 = 100; sell should be higher by that
    assert cost_sell > cost_buy, "sell cost must exceed buy cost (STT applied on sell)"
    assert abs((cost_sell - cost_buy) - 100.0) < 0.01, "sell-buy difference should equal STT (₹100)"


def test_buy_cost_components():
    tv = 1_000_000.0
    cost = nse_futures_costs(tv, is_buy=True)
    brokerage = 20.0
    exchange  = tv * 0.000019
    gst       = (brokerage + exchange) * 0.18
    sebi      = tv * 0.000001
    slippage  = tv * 0.0005
    expected  = brokerage + exchange + gst + sebi + slippage
    assert abs(cost - expected) < 0.01, f"buy cost mismatch: {cost} vs {expected}"


def test_sell_cost_includes_stt():
    tv = 1_000_000.0
    cost = nse_futures_costs(tv, is_buy=False)
    stt = tv * 0.0001
    assert cost > stt, "sell cost must be greater than STT alone"


def test_round_trip_cost_pct_positive_and_bounded():
    pct = round_trip_cost_pct(1_000_000)
    assert pct > 0, "round-trip cost must be positive"
    assert pct < 2.0, f"round-trip cost {pct:.4f}% seems too high (expected < 2%)"


def test_round_trip_cost_scales_with_value():
    pct_small = round_trip_cost_pct(100_000)
    pct_large = round_trip_cost_pct(10_000_000)
    # Flat brokerage (₹20/order) makes % higher for smaller trades
    assert pct_small > pct_large, "smaller trade should have higher cost %"


# ── compute_metrics ───────────────────────────────────────────────────────────

def _make_equity(start=1_000_000, end=1_200_000, n=252):
    """Linear equity curve from start to end over n days."""
    values = [start + (end - start) * i / (n - 1) for i in range(n)]
    idx = pd.bdate_range("2024-01-02", periods=n)
    return pd.Series(values, index=idx)


def _make_trades(n_wins=10, n_losses=5, win_pct=2.0, loss_pct=-1.0,
                 include_target=True, include_stop=True):
    rows = []
    for i in range(n_wins):
        rows.append({
            "entry_date": pd.Timestamp("2024-01-02") + pd.Timedelta(days=i * 2),
            "exit_date":  pd.Timestamp("2024-01-02") + pd.Timedelta(days=i * 2 + 1),
            "entry_price": 100.0, "exit_price": 102.0,
            "pnl": 200.0, "pnl_pct": win_pct,
            "hit_target": True, "hit_stop": False,
        })
    for i in range(n_losses):
        rows.append({
            "entry_date": pd.Timestamp("2024-06-01") + pd.Timedelta(days=i * 2),
            "exit_date":  pd.Timestamp("2024-06-01") + pd.Timedelta(days=i * 2 + 1),
            "entry_price": 100.0, "exit_price": 99.0,
            "pnl": -100.0, "pnl_pct": loss_pct,
            "hit_target": False, "hit_stop": True,
        })
    return pd.DataFrame(rows)


def test_total_return_pct():
    eq = _make_equity(1_000_000, 1_200_000)
    trades = _make_trades()
    m = compute_metrics(eq, trades, {})
    assert abs(m["total_return_pct"] - 20.0) < 0.01, f"expected ~20%, got {m['total_return_pct']}"


def test_cagr_positive():
    eq = _make_equity(1_000_000, 1_200_000)
    trades = _make_trades()
    m = compute_metrics(eq, trades, {})
    assert m["cagr_pct"] > 0, "CAGR must be positive for a rising equity curve"


def test_max_drawdown_zero_for_monotonic():
    eq = _make_equity(1_000_000, 1_200_000)
    trades = _make_trades()
    m = compute_metrics(eq, trades, {})
    assert m["max_drawdown_pct"] >= -0.001, (
        f"monotonically rising curve should have ~0 drawdown, got {m['max_drawdown_pct']}"
    )


def test_win_rate():
    eq = _make_equity()
    trades = _make_trades(n_wins=10, n_losses=5)
    m = compute_metrics(eq, trades, {})
    expected = 10 / 15 * 100
    assert abs(m["win_rate_pct"] - expected) < 0.01, (
        f"win rate: expected {expected:.2f}%, got {m['win_rate_pct']:.2f}%"
    )


def test_profit_factor():
    eq = _make_equity()
    trades = _make_trades(n_wins=10, n_losses=5, win_pct=2.0, loss_pct=-1.0)
    m = compute_metrics(eq, trades, {})
    # gross_profit = 10*2 = 20; gross_loss = 5*1 = 5; pf = 4.0
    assert abs(m["profit_factor"] - 4.0) < 0.01, (
        f"profit factor: expected 4.0, got {m['profit_factor']}"
    )


def test_pct_hit_target_and_stop():
    eq = _make_equity()
    trades = _make_trades(n_wins=10, n_losses=5)
    m = compute_metrics(eq, trades, {})
    # 10 hit_target=True out of 15 → 66.67%
    assert abs(m["pct_hit_target"] - 10 / 15 * 100) < 0.01
    # 5 hit_stop=True out of 15 → 33.33%
    assert abs(m["pct_hit_stop"] - 5 / 15 * 100) < 0.01


def test_avg_win_avg_loss():
    eq = _make_equity()
    trades = _make_trades(n_wins=10, n_losses=5, win_pct=2.0, loss_pct=-1.0)
    m = compute_metrics(eq, trades, {})
    assert abs(m["avg_win_pct"] - 2.0) < 0.001, f"avg win: {m['avg_win_pct']}"
    assert abs(m["avg_loss_pct"] - (-1.0)) < 0.001, f"avg loss: {m['avg_loss_pct']}"


def test_avg_holding_days():
    eq = _make_equity()
    trades = _make_trades(n_wins=5, n_losses=0)
    m = compute_metrics(eq, trades, {})
    assert abs(m["avg_holding_days"] - 1.0) < 0.001, (
        f"expected 1 day holding, got {m['avg_holding_days']}"
    )


# ── edge cases ────────────────────────────────────────────────────────────────

def test_empty_trades():
    eq = _make_equity()
    empty_trades = pd.DataFrame(columns=[
        "entry_date", "exit_date", "entry_price", "exit_price",
        "pnl", "pnl_pct", "hit_target", "hit_stop",
    ])
    m = compute_metrics(eq, empty_trades, {})
    assert m["trade_count"] == 0
    assert m["win_rate_pct"] == 0.0
    assert m["profit_factor"] == 0.0


def test_empty_equity():
    empty_eq = pd.Series(dtype=float)
    trades = _make_trades(n_wins=5, n_losses=2)
    m = compute_metrics(empty_eq, trades, {})
    assert m["total_return_pct"] == 0.0
    assert m["max_drawdown_pct"] == 0.0


def test_single_row_equity():
    eq = pd.Series([1_000_000], index=[pd.Timestamp("2024-01-02")])
    trades = _make_trades(n_wins=3, n_losses=1)
    m = compute_metrics(eq, trades, {})
    assert m["total_return_pct"] == 0.0
    assert m["sharpe"] == 0.0


def test_no_losing_trades_profit_factor_inf():
    eq = _make_equity()
    trades = _make_trades(n_wins=5, n_losses=0)
    m = compute_metrics(eq, trades, {})
    assert m["profit_factor"] == float("inf"), (
        f"profit factor should be inf when no losses, got {m['profit_factor']}"
    )


# ── sensitivity_table ─────────────────────────────────────────────────────────

def test_sensitivity_table_shape():
    def dummy_run(cfg):
        return {"total_return_pct": cfg.get("target_pct", 1.0) * 10}

    grid = {"target_pct": [1.0, 2.0], "stop_pct": [0.5, 1.0]}
    df = sensitivity_table(dummy_run, {}, grid)
    assert len(df) == 4, f"expected 4 rows (2x2), got {len(df)}"
    assert "target_pct" in df.columns
    assert "stop_pct" in df.columns
    assert "total_return_pct" in df.columns


def test_sensitivity_table_values():
    def dummy_run(cfg):
        return {"score": cfg["x"] + cfg["y"]}

    df = sensitivity_table(dummy_run, {}, {"x": [1, 2], "y": [10, 20]})
    scores = sorted(df["score"].tolist())
    assert scores == [11, 21, 12, 22].sort() or set(scores) == {11, 21, 12, 22}
