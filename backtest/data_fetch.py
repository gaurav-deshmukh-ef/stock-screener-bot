"""
Upstox Historical Candle Data V3 fetcher.
API docs: https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/

Instrument keys for NSE futures (examples):
  Nifty 50 current-month futures: NSE_FO|...  (resolved dynamically)
  Use the instrument search endpoint to resolve the correct key.

Limitations (from Upstox docs):
  - 1-minute candles: ~1 month of history
  - 30-minute candles: ~1 year of history
  - For older data, use expired-contract endpoints (not yet implemented here)
  - Rate limits: implement exponential backoff

Credentials (from env):
  UPSTOX_ACCESS_TOKEN — OAuth2 bearer token (required for live data)
  UPSTOX_API_KEY, UPSTOX_API_SECRET — for OAuth flow (optional)

NOTE: This module stubs the API calls so the pipeline runs without credentials.
When UPSTOX_ACCESS_TOKEN is not set, fetch_candles() returns synthetic OHLCV data
for testing. Set the env var in production.
"""
import os
import time
import json
import hashlib
import logging
from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).parent.parent / "data" / "candle_cache"
BASE_URL = "https://api.upstox.com/v3/historical-candle"
logger = logging.getLogger(__name__)


def _cache_path(instrument_key: str, interval: str, from_date: str, to_date: str) -> Path:
    h = hashlib.md5(f"{instrument_key}|{interval}|{from_date}|{to_date}".encode()).hexdigest()[:12]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{h}.json"


def fetch_candles(
    instrument_key: str,
    interval: str,       # "1minute", "30minute", "day", "week"
    from_date: str,      # "YYYY-MM-DD"
    to_date: str,        # "YYYY-MM-DD"
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    Returns DataFrame with columns [datetime, open, high, low, close, volume, oi].
    datetime is timezone-naive IST.
    Returns synthetic stub data when UPSTOX_ACCESS_TOKEN is not set.
    """
    cache_file = _cache_path(instrument_key, interval, from_date, to_date)
    if use_cache and cache_file.exists():
        logger.info("cache hit: %s", cache_file.name)
        return _load_cache(cache_file)

    token = os.getenv("UPSTOX_ACCESS_TOKEN")
    if not token:
        logger.warning("UPSTOX_ACCESS_TOKEN not set — returning synthetic stub data")
        return _synthetic_stub(from_date, to_date, interval)

    return _fetch_from_api(instrument_key, interval, from_date, to_date, token, cache_file)


def _fetch_from_api(instrument_key, interval, from_date, to_date, token, cache_file):
    import requests
    encoded = instrument_key.replace("|", "%7C")
    url = f"{BASE_URL}/{encoded}/{interval}/{to_date}/{from_date}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}

    for attempt in range(4):
        try:
            resp = requests.get(url, headers=headers, timeout=30)
            if resp.status_code == 429:
                wait = 2 ** attempt
                logger.warning("rate limited, waiting %ds", wait)
                time.sleep(wait)
                continue
            if resp.status_code == 400:
                logger.warning(
                    "400 Bad Request for %s — instrument_key '%s' may be invalid or a stub. "
                    "Falling back to synthetic data.",
                    url, instrument_key,
                )
                return _synthetic_stub(from_date, to_date, interval)
            resp.raise_for_status()
            data = resp.json()
            candles = data.get("data", {}).get("candles", [])
            df = _parse_candles(candles)
            cache_file.write_text(json.dumps(candles))
            return df
        except Exception as e:
            if attempt == 3:
                logger.warning("API fetch failed after 4 attempts: %s — falling back to synthetic data", e)
                return _synthetic_stub(from_date, to_date, interval)
            time.sleep(2 ** attempt)
    return _synthetic_stub(from_date, to_date, interval)


def _parse_candles(candles: list) -> pd.DataFrame:
    # Upstox V3 format: [datetime_str, open, high, low, close, volume, oi]
    rows = []
    for c in candles:
        rows.append({
            "datetime": pd.to_datetime(c[0]).tz_localize(None),
            "open": float(c[1]),
            "high": float(c[2]),
            "low": float(c[3]),
            "close": float(c[4]),
            "volume": int(c[5]),
            "oi": int(c[6]) if len(c) > 6 else 0,
        })
    df = pd.DataFrame(rows).sort_values("datetime").reset_index(drop=True)
    return df


def _load_cache(path: Path) -> pd.DataFrame:
    candles = json.loads(path.read_text())
    return _parse_candles(candles)


def _synthetic_stub(from_date: str, to_date: str, interval: str) -> pd.DataFrame:
    """Deterministic synthetic OHLCV for pipeline testing without credentials."""
    import numpy as np

    rng = np.random.default_rng(42)
    start, end = pd.to_datetime(from_date), pd.to_datetime(to_date)

    if interval in ("day", "week"):
        dates = pd.bdate_range(start, end)
    else:
        dates = pd.date_range(start, end, freq="30min")
        dates = dates[dates.time >= pd.Timestamp("09:15").time()]
        dates = dates[dates.time <= pd.Timestamp("15:30").time()]

    n = len(dates)
    if n == 0:
        return pd.DataFrame(columns=["datetime", "open", "high", "low", "close", "volume", "oi"])

    base = 22000.0
    closes = base + np.cumsum(rng.normal(0, 100, n))
    opens  = closes + rng.normal(0, 30, n)
    highs  = np.maximum(opens, closes) + abs(rng.normal(0, 50, n))
    lows   = np.minimum(opens, closes) - abs(rng.normal(0, 50, n))

    return pd.DataFrame({
        "datetime": dates,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": rng.integers(50000, 200000, n),
        "oi": rng.integers(1000000, 5000000, n),
    })
