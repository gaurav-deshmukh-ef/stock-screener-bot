"""Step 2a – Pull 10+ years of fundamentals for a symbol from Screener.in.

We read the public company page (consolidated first, standalone as fallback)
and turn each data table into compact CSV text that is fed to Claude, so the
analysis is grounded in real numbers instead of the model's memory.
"""
import time
from io import StringIO
from urllib.parse import quote

import pandas as pd
import requests
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
SECTIONS = {
    "profit-loss": "PROFIT & LOSS (annual)",
    "balance-sheet": "BALANCE SHEET (annual)",
    "cash-flow": "CASH FLOW (annual)",
    "ratios": "RATIOS (annual)",
    "shareholding": "SHAREHOLDING PATTERN",
}

class NoFundamentalsError(RuntimeError):
    """Symbol has no company fundamentals (ETF, index fund, etc.)."""


_session = requests.Session()
_session.headers.update({"User-Agent": UA})


def _get(url: str) -> requests.Response | None:
    for attempt in range(3):
        r = _session.get(url, timeout=30)
        if r.status_code == 429:                 # rate-limited → back off
            time.sleep(10 * (attempt + 1))
            continue
        return r if r.status_code == 200 else None
    return None


def _year_columns(table) -> int:
    df = pd.read_html(StringIO(str(table)))[0]
    return df.shape[1] - 1


def _table_to_csv(section) -> str:
    # Shareholding has quarterly & yearly tabs – prefer yearly.
    container = section.find(id="yearly-shp") or section
    table = container.find("table")
    if table is None:
        return "NA"
    df = pd.read_html(StringIO(str(table)))[0]
    df = df.rename(columns={df.columns[0]: "Metric"})
    df["Metric"] = df["Metric"].astype(str).str.replace(r"\s*\+\s*$", "", regex=True)
    return df.to_csv(index=False)


def fetch_screener(symbol: str) -> dict:
    """Return {'url','symbol','about','top_ratios','text'} or raise."""
    soup, used_url = None, None
    sym = quote(symbol, safe="")             # e.g. J&KBANK -> J%26KBANK
    for path in (f"https://www.screener.in/company/{sym}/consolidated/",
                 f"https://www.screener.in/company/{sym}/"):
        r = _get(path)
        if not r:
            continue
        s = BeautifulSoup(r.text, "lxml")
        pl = s.find("section", id="profit-loss")
        # Some consolidated pages exist but are empty → fall back to standalone.
        if pl and pl.find("table") and _year_columns(pl.find("table")) >= 5:
            soup, used_url = s, path
            break
    if soup is None:
        raise NoFundamentalsError(f"No Screener.in data for {symbol} (likely an ETF/index)")

    name = soup.find("h1").get_text(strip=True) if soup.find("h1") else symbol
    about = soup.select_one(".company-profile .about")
    about = about.get_text(" ", strip=True) if about else ""

    top = {}
    for li in soup.select("#top-ratios li"):
        k = li.select_one(".name")
        v = li.select_one(".value")
        if k and v:
            top[k.get_text(strip=True)] = " ".join(v.get_text(" ", strip=True).split())

    parts = [f"COMPANY: {name} (NSE: {symbol})",
             f"SOURCE: {used_url}",
             f"ABOUT: {about}",
             "TOP RATIOS (current): " + "; ".join(f"{k}: {v}" for k, v in top.items())]
    for sec_id, title in SECTIONS.items():
        sec = soup.find("section", id=sec_id)
        parts.append(f"\n### {title}\n" + (_table_to_csv(sec) if sec else "NA"))

    return {"url": used_url, "symbol": symbol, "name": name,
            "about": about, "top_ratios": top, "text": "\n".join(parts)}


if __name__ == "__main__":
    import sys
    print(fetch_screener(sys.argv[1] if len(sys.argv) > 1 else "COALINDIA")["text"])
