"""Step 1 (US) – Minervini trend-template screen using yfinance + S&P 500 universe.

Finviz blocks cloud-server IPs; this implementation pulls S&P 500 tickers from
Wikipedia and applies the Minervini criteria directly on price history from Yahoo Finance.
"""
import time
from io import StringIO

import pandas as pd
import requests
import yfinance as yf

BATCH = 50          # stocks per yf.download call
MIN_PRICE = 10.0    # minimum share price
_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; stock-screener-bot/1.0)"}


def _sp500_symbols() -> list[str]:
    """Return current S&P 500 tickers from Wikipedia."""
    resp = requests.get(
        "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
        headers=_HEADERS, timeout=30,
    )
    resp.raise_for_status()
    df = pd.read_html(StringIO(resp.text))[0]
    # Wikipedia uses '.' (BRK.B) but yfinance wants '-' (BRK-B)
    return df["Symbol"].str.replace(".", "-", regex=False).tolist()


def _passes_minervini(close: pd.Series) -> bool:
    """Return True if the price series satisfies the Minervini trend template."""
    if len(close) < 200:
        return False
    price  = float(close.iloc[-1])
    sma50  = float(close.tail(50).mean())
    sma150 = float(close.tail(150).mean())
    sma200 = float(close.tail(200).mean())

    if price < MIN_PRICE:
        return False

    # Core criteria: price above all SMAs, shorter above longer
    if not (price > sma50 > sma150 > sma200):
        return False

    # 200 SMA should be trending up: compare to 20 trading days ago
    if len(close) >= 220:
        sma200_prior = float(close.iloc[-220:-20].mean())
        if sma200 <= sma200_prior:
            return False

    # 52-week high within 25% of current price (stage-2 breakout proximity)
    high_52w = float(close.tail(252).max())
    if price < 0.75 * high_52w:
        return False

    return True


def fetch_us_minervini(symbols: list[str] | None = None) -> list[dict]:
    """Return [{symbol, close}] for S&P 500 stocks passing the Minervini screen."""
    syms = symbols or _sp500_symbols()
    print(f"  Screening {len(syms)} S&P 500 stocks via yfinance…")
    picks = []

    for i in range(0, len(syms), BATCH):
        batch = syms[i:i + BATCH]
        try:
            raw = yf.download(
                " ".join(batch), period="1y",
                auto_adjust=True, progress=False, group_by="ticker"
            )
        except Exception as e:
            print(f"  batch {i//BATCH + 1} download error: {e}")
            continue

        for sym in batch:
            try:
                close = (raw[sym]["Close"] if len(batch) > 1 else raw["Close"]).dropna()
                if _passes_minervini(close):
                    picks.append({"symbol": sym, "close": float(close.iloc[-1])})
            except Exception:
                continue

        time.sleep(0.5)   # be polite to Yahoo Finance

    print(f"  {len(picks)} US stocks passed Minervini filter")
    return picks
