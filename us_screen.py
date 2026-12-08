"""Step 1 (US) – Minervini trend-template screen using yfinance + S&P 500 universe.

Price history is cached in data/us_price_cache.json and updated incrementally each
run — only new trading day(s) are downloaded rather than a full 1-year pull.
"""
import json
import time
from datetime import date, timedelta
from io import StringIO
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

BATCH = 50
MIN_PRICE = 10.0
PRICE_CACHE_FILE = Path(__file__).parent / "data" / "us_price_cache.json"
FULL_REFRESH_DAYS = 7   # force full re-download if cache is this stale

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; stock-screener-bot/1.0)"}


def _sp500_symbols() -> list[str]:
    resp = requests.get(
        "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
        headers=_HEADERS, timeout=30,
    )
    resp.raise_for_status()
    df = pd.read_html(StringIO(resp.text))[0]
    return df["Symbol"].str.replace(".", "-", regex=False).tolist()


def _load_price_cache() -> dict:
    return json.loads(PRICE_CACHE_FILE.read_text()) if PRICE_CACHE_FILE.exists() else {}


def _save_price_cache(cache: dict) -> None:
    PRICE_CACHE_FILE.parent.mkdir(exist_ok=True)
    PRICE_CACHE_FILE.write_text(json.dumps(cache, separators=(",", ":")))


def _last_cached_date(cache: dict) -> str | None:
    dates = [max(v) for v in cache.values() if v]
    return max(dates) if dates else None


def _download_closes(syms: list[str], **kwargs) -> dict[str, dict]:
    """Batch-download close prices. Returns {symbol: {date_str: close}}."""
    result: dict = {}
    for i in range(0, len(syms), BATCH):
        batch = syms[i:i + BATCH]
        try:
            raw = yf.download(
                " ".join(batch), auto_adjust=True, progress=False,
                group_by="ticker", **kwargs,
            )
        except Exception as e:
            print(f"  batch {i // BATCH + 1} error: {e}")
            continue
        for sym in batch:
            try:
                close = (raw[sym]["Close"] if len(batch) > 1 else raw["Close"]).dropna()
                result[sym] = {str(d.date()): float(v) for d, v in close.items()}
            except Exception:
                continue
        time.sleep(0.5)
    return result


def _passes_minervini(close: pd.Series) -> bool:
    if len(close) < 200:
        return False
    price  = float(close.iloc[-1])
    sma50  = float(close.tail(50).mean())
    sma150 = float(close.tail(150).mean())
    sma200 = float(close.tail(200).mean())

    if price < MIN_PRICE:
        return False
    if not (price > sma50 > sma150 > sma200):
        return False
    if len(close) >= 220:
        sma200_prior = float(close.iloc[-220:-20].mean())
        if sma200 <= sma200_prior:
            return False
    high_52w = float(close.tail(252).max())
    if price < 0.75 * high_52w:
        return False
    return True


def fetch_us_minervini(symbols: list[str] | None = None) -> list[dict]:
    """Return [{symbol, close}] for S&P 500 stocks passing the Minervini screen."""
    syms = symbols or _sp500_symbols()
    cache = _load_price_cache()
    last_date = _last_cached_date(cache)
    today = date.today().isoformat()

    if last_date is None or (date.today() - date.fromisoformat(last_date)).days > FULL_REFRESH_DAYS:
        print(f"  Full price download for {len(syms)} S&P 500 stocks…")
        cache = _download_closes(syms, period="1y")
    elif last_date >= today:
        print(f"  Price cache is current (last: {last_date}), skipping download")
    else:
        start = (date.fromisoformat(last_date) + timedelta(days=1)).isoformat()
        end   = (date.today() + timedelta(days=1)).isoformat()
        print(f"  Incremental price download {start} → {today}…")
        new_data = _download_closes(syms, start=start, end=end)
        for sym, dates in new_data.items():
            if sym in cache:
                cache[sym].update(dates)
            else:
                cache[sym] = dates

    _save_price_cache(cache)

    # Run Minervini screen on cached data
    picks = []
    for sym in syms:
        if sym not in cache:
            continue
        sorted_dates = sorted(cache[sym])
        close = pd.Series(
            [cache[sym][d] for d in sorted_dates],
            index=pd.to_datetime(sorted_dates),
        )
        if _passes_minervini(close):
            picks.append({"symbol": sym, "close": float(close.iloc[-1])})

    print(f"  {len(picks)} US stocks passed Minervini filter")
    return picks
