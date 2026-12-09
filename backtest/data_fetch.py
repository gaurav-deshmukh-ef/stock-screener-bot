"""
Price data fetcher for NSE futures backtesting.

Resolution order for a given underlying (e.g. "NIFTY", "BANKNIFTY"):
  1. Upstox expired-contract API  — requires Upstox Plus plan
                                    (UPSTOX_ACCESS_TOKEN + Plus subscription)
  2. yfinance index proxy          — free, years of history, no auth needed
                                    NIFTY  → ^NSEI
                                    BANKNIFTY → ^NSEBANK

For live order placement (future use), keep:
  UPSTOX_ACCESS_TOKEN  — OAuth2 bearer token
  UPSTOX_API_KEY       — app key
  UPSTOX_API_SECRET    — app secret

The Upstox client helpers (_upstox_headers, upstox_get) are intentionally kept
here so order-placement code can import and reuse them without duplicating auth.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).parent.parent / "data" / "candle_cache"
UPSTOX_BASE = "https://api.upstox.com"

logger = logging.getLogger(__name__)

# Maps underlying symbol → yfinance ticker (index proxy for free backtesting)
_YF_PROXY: dict[str, str] = {
    "NIFTY":     "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "FINNIFTY":  "^NIFTY_FIN_SERVICE",
    "MIDCPNIFTY": "^NIFTY_MIDCAP_100",
}


# ── Upstox auth helpers (reusable for order placement) ────────────────────────

def upstox_token() -> str | None:
    return os.getenv("UPSTOX_ACCESS_TOKEN")


def upstox_headers() -> dict:
    """Return auth headers for Upstox API calls. Import this in order-placement code."""
    token = upstox_token()
    if not token:
        raise EnvironmentError("UPSTOX_ACCESS_TOKEN not set")
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def upstox_get(path: str, params: dict | None = None, retries: int = 4) -> dict:
    """
    GET wrapper with exponential backoff for rate limits.
    Raises HTTPError on non-recoverable failures.
    Reuse this in order-placement modules.
    """
    import requests
    url = f"{UPSTOX_BASE}{path}"
    headers = upstox_headers()
    for attempt in range(retries):
        resp = requests.get(url, headers=headers, params=params, timeout=30)
        if resp.status_code == 429:
            time.sleep(2 ** attempt)
            continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError(f"Upstox API failed after {retries} retries: {url}")


# ── Cache helpers ──────────────────────────────────────────────────────────────

def _cache_path(key: str, interval: str, from_date: str, to_date: str) -> Path:
    h = hashlib.md5(f"{key}|{interval}|{from_date}|{to_date}".encode()).hexdigest()[:12]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{h}.parquet"


def _save_cache(df: pd.DataFrame, path: Path) -> None:
    df.to_parquet(path, index=False)


def _load_cache(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path)


# ── Public API ─────────────────────────────────────────────────────────────────

def fetch_ohlcv(
    underlying: str,        # e.g. "NIFTY", "BANKNIFTY"
    from_date: str,         # "YYYY-MM-DD"
    to_date: str,           # "YYYY-MM-DD"
    interval: str = "day",  # "day", "30minute", "1minute"
    use_cache: bool = True,
) -> pd.DataFrame:
    """
    Fetch OHLCV for the given underlying and date range.
    Returns DataFrame[datetime, open, high, low, close, volume, oi].

    Resolution order:
      1. Disk cache (if use_cache=True)
      2. Upstox expired-contract API (if UPSTOX_ACCESS_TOKEN set + Plus plan)
      3. yfinance index proxy (free fallback)
    """
    cache_file = _cache_path(underlying, interval, from_date, to_date)
    if use_cache and cache_file.exists():
        logger.info("cache hit: %s", cache_file.name)
        return _load_cache(cache_file)

    df = None

    # Try Upstox expired-contract API first
    if upstox_token():
        try:
            df = _fetch_upstox(underlying, interval, from_date, to_date)
            logger.info("Upstox: fetched %d rows for %s", len(df), underlying)
        except Exception as e:
            logger.warning(
                "Upstox fetch failed (%s) — falling back to yfinance proxy. "
                "Note: expired contract data requires an Upstox Plus plan.", e
            )

    # Fall back to yfinance
    if df is None or df.empty:
        df = _fetch_yfinance(underlying, interval, from_date, to_date)

    if df is not None and not df.empty and use_cache:
        _save_cache(df, cache_file)

    return df if df is not None else _empty_df()


# ── Upstox expired-contract fetcher ───────────────────────────────────────────

def _fetch_upstox(underlying: str, interval: str, from_date: str, to_date: str) -> pd.DataFrame:
    """
    Stitch together monthly expiry contracts for the given date range.
    Requires Upstox Plus plan — raises on UDAPI1149 (plan restriction).
    """
    expiries = _get_expiries(underlying, from_date, to_date)
    if not expiries:
        raise ValueError(f"No expiries found for {underlying} between {from_date} and {to_date}")

    frames = []
    for exp_date in expiries:
        try:
            key = _get_expired_key(underlying, exp_date)
            chunk = _fetch_expired_candles(key, interval, from_date, to_date)
            if not chunk.empty:
                frames.append(chunk)
        except Exception as e:
            logger.warning("Skipping expiry %s: %s", exp_date, e)
            continue

    if not frames:
        return _empty_df()

    df = pd.concat(frames).drop_duplicates("datetime").sort_values("datetime").reset_index(drop=True)
    return df


def _get_expiries(underlying: str, from_date: str, to_date: str) -> list[str]:
    """Return list of expiry date strings (YYYY-MM-DD) for the date range."""
    underlying_key = f"NSE_INDEX|{_upstox_index_name(underlying)}"
    data = upstox_get("/v2/expired-instruments/expiries", {"instrument_key": underlying_key})
    all_expiries = data.get("data", [])
    return [e for e in all_expiries if from_date <= e <= to_date]


def _get_expired_key(underlying: str, expiry_date: str) -> str:
    """Resolve instrument_key for an expired futures contract."""
    underlying_key = f"NSE_INDEX|{_upstox_index_name(underlying)}"
    data = upstox_get(
        "/v2/expired-instruments/future/contract",
        {"instrument_key": underlying_key, "expiry_date": expiry_date},
    )
    return data["data"]["instrument_key"]


def _fetch_expired_candles(instrument_key: str, interval: str, from_date: str, to_date: str) -> pd.DataFrame:
    encoded = instrument_key.replace("|", "%7C")
    path = f"/v2/expired-instruments/historical-candle/{encoded}/{interval}/{to_date}/{from_date}"
    data = upstox_get(path)
    candles = data.get("data", {}).get("candles", [])
    return _parse_upstox_candles(candles)


def _upstox_index_name(underlying: str) -> str:
    return {"NIFTY": "Nifty 50", "BANKNIFTY": "Nifty Bank",
            "FINNIFTY": "Nifty Fin Service", "MIDCPNIFTY": "Nifty Midcap 50"}.get(underlying, underlying)


def _parse_upstox_candles(candles: list) -> pd.DataFrame:
    rows = [
        {
            "datetime": pd.to_datetime(c[0]).tz_localize(None),
            "open": float(c[1]), "high": float(c[2]),
            "low": float(c[3]),  "close": float(c[4]),
            "volume": int(c[5]), "oi": int(c[6]) if len(c) > 6 else 0,
        }
        for c in candles
    ]
    return pd.DataFrame(rows).sort_values("datetime").reset_index(drop=True) if rows else _empty_df()


# ── yfinance proxy fetcher (free fallback) ─────────────────────────────────────

def _fetch_yfinance(underlying: str, interval: str, from_date: str, to_date: str) -> pd.DataFrame:
    ticker = _YF_PROXY.get(underlying.upper())
    if not ticker:
        logger.warning("No yfinance proxy for '%s' — using synthetic data", underlying)
        return _synthetic_stub(from_date, to_date, interval)

    yf_interval = {"day": "1d", "30minute": "30m", "1minute": "1m"}.get(interval, "1d")
    logger.info("yfinance: fetching %s (%s) %s→%s", ticker, yf_interval, from_date, to_date)
    try:
        import yfinance as yf
        raw = yf.download(ticker, start=from_date, end=to_date,
                          interval=yf_interval, auto_adjust=True, progress=False)
        if raw.empty:
            logger.warning("yfinance returned empty data for %s", ticker)
            return _synthetic_stub(from_date, to_date, interval)

        if getattr(raw.columns, "nlevels", 1) > 1:
            raw.columns = raw.columns.get_level_values(0)

        df = pd.DataFrame({
            "datetime": raw.index.tz_localize(None) if raw.index.tzinfo else raw.index,
            "open":    raw["Open"].values.astype(float),
            "high":    raw["High"].values.astype(float),
            "low":     raw["Low"].values.astype(float),
            "close":   raw["Close"].values.astype(float),
            "volume":  raw["Volume"].fillna(0).values.astype(int),
            "oi":      0,
        }).dropna(subset=["close"]).reset_index(drop=True)
        logger.info("yfinance: got %d rows for %s", len(df), ticker)
        return df
    except Exception as e:
        logger.warning("yfinance failed for %s: %s — using synthetic data", ticker, e)
        return _synthetic_stub(from_date, to_date, interval)


# ── Synthetic stub (last resort / unit tests) ──────────────────────────────────

def _synthetic_stub(from_date: str, to_date: str, interval: str) -> pd.DataFrame:
    """Deterministic synthetic OHLCV. Used when all real sources fail."""
    import numpy as np
    logger.warning("Using synthetic stub data — results are not based on real prices")
    rng = np.random.default_rng(42)
    start, end = pd.to_datetime(from_date), pd.to_datetime(to_date)
    dates = pd.bdate_range(start, end) if interval in ("day", "week") else (
        pd.date_range(start, end, freq="30min")
    )
    n = len(dates)
    if n == 0:
        return _empty_df()
    base = 22000.0
    closes = base + np.cumsum(rng.normal(0, 100, n))
    opens  = closes + rng.normal(0, 30, n)
    highs  = np.maximum(opens, closes) + abs(rng.normal(0, 50, n))
    lows   = np.minimum(opens, closes) - abs(rng.normal(0, 50, n))
    return pd.DataFrame({
        "datetime": dates, "open": opens, "high": highs,
        "low": lows, "close": closes,
        "volume": rng.integers(50000, 200000, n), "oi": 0,
    })


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame(columns=["datetime", "open", "high", "low", "close", "volume", "oi"])
