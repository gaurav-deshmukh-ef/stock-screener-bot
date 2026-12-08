"""Step 1 – Fetch today's stocks from a Chartink screener.

Chartink loads results with an AJAX POST to /screener/process carrying the
scan's `scan_clause` plus the page's CSRF token. We replicate that call.
"""
import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://chartink.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _extract_scan_clause(html: str) -> str | None:
    """Try to pull the scan clause embedded in the screener page."""
    patterns = [
        r'"scan_clause"\s*:\s*"((?:[^"\\]|\\.)+)"',
        r"scan_clause[\"']?\s*[:=]\s*'((?:[^'\\]|\\.)+)'",
        r'scan-clause="([^"]+)"',
    ]
    for p in patterns:
        m = re.search(p, html)
        if m:
            raw = m.group(1)
            try:
                return json.loads(f'"{raw}"')          # unescape \" & etc.
            except json.JSONDecodeError:
                return raw.replace("&quot;", '"').replace("&amp;", "&")
    return None


def fetch_chartink(screener_url: str, scan_clause_file: str = "scan_clause.txt") -> list[dict]:
    """Return a list of dicts: nsecode, name, bsecode, close, per_chg, volume."""
    s = requests.Session()
    s.headers.update({"User-Agent": UA})

    page = s.get(screener_url, timeout=30)
    page.raise_for_status()
    soup = BeautifulSoup(page.text, "html.parser")
    meta = soup.find("meta", {"name": "csrf-token"})
    if not meta:
        raise RuntimeError("Chartink CSRF token not found – page layout may have changed.")
    token = meta["content"]

    # Prefer the clause saved in scan_clause.txt (most reliable), else scrape it.
    clause_path = Path(scan_clause_file)
    scan_clause = clause_path.read_text().strip() if clause_path.exists() else None
    scan_clause = scan_clause or _extract_scan_clause(page.text)
    if not scan_clause:
        raise RuntimeError(
            "Could not find the scan clause. Open the screener in Chrome → DevTools → "
            "Network → click 'Run Scan' → select the 'process' request → copy the "
            "'scan_clause' form value into scan_clause.txt")

    r = s.post(
        f"{BASE}/screener/process",
        data={"scan_clause": scan_clause},
        headers={
            "X-CSRF-TOKEN": token,
            "X-Requested-With": "XMLHttpRequest",
            "Referer": screener_url,
        },
        timeout=60,
    )
    r.raise_for_status()
    rows = r.json().get("data", [])
    # Normalise and de-duplicate
    seen, out = set(), []
    for row in rows:
        sym = (row.get("nsecode") or "").strip()
        if sym and sym not in seen:
            seen.add(sym)
            out.append({
                "symbol": sym,
                "name": row.get("name", sym),
                "close": row.get("close"),
                "per_chg": row.get("per_chg"),
                "volume": row.get("volume"),
            })
    return out


if __name__ == "__main__":
    import os
    url = os.getenv("CHARTINK_URL",
                    "https://chartink.com/screener/copy-mark-minervini-trend-template-with-volume-with-5-of-150-dema")
    for s in fetch_chartink(url):
        print(s)
