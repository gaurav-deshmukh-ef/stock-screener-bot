"""NSE futures cost model — discount broker assumptions."""


def nse_futures_costs(trade_value: float, is_buy: bool) -> float:
    """Return total transaction cost in rupees for one trade leg."""
    brokerage = 20.0
    stt = trade_value * 0.0001 if not is_buy else 0.0  # 0.01% sell side only
    exchange = trade_value * 0.000019                   # 0.0019%
    gst = (brokerage + exchange) * 0.18                 # 18% on brokerage + exchange
    sebi = trade_value * 0.000001                       # 0.0001%
    slippage = trade_value * 0.0005                     # 0.05%
    return brokerage + stt + exchange + gst + sebi + slippage


def round_trip_cost_pct(trade_value: float) -> float:
    """Return total round-trip cost as a percentage of trade_value."""
    total = nse_futures_costs(trade_value, is_buy=True) + nse_futures_costs(trade_value, is_buy=False)
    return total / trade_value * 100
