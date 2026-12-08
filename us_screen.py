"""Step 1 (US) – Technical screen via Finviz for Minervini trend-template stocks."""
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
# Minervini trend-template filters on Finviz (free screener):
#   price > $10, above 50/150/200 SMA, 50 SMA > 200 SMA, RS >= 70
DEFAULT_URL = (
    "https://finviz.com/screener.ashx?v=111"
    "&f=sh_price_o10,ta_sma20_pa,ta_sma50_pa,ta_sma150_pa,ta_sma200_pa"
    ",ta_sma50_pb200,ta_rsi_nos70"
    "&ft=4"
)


def fetch_finviz(url: str = DEFAULT_URL) -> list[dict]:
    """Return [{symbol, close}] for all stocks passing the Finviz screen."""
    stocks, start = [], 1
    while True:
        resp = requests.get(url + f"&r={start}", headers=HEADERS, timeout=30)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Finviz wraps results in a table with id="screener-views-table"
        table = soup.find("table", {"id": "screener-views-table"})
        if not table:
            break

        rows = table.find_all("tr")[1:]   # skip header row
        if not rows:
            break

        for tr in rows:
            tds = tr.find_all("td")
            if len(tds) < 10:
                continue
            sym = tds[1].get_text(strip=True)
            try:
                price = float(tds[8].get_text(strip=True).replace(",", ""))
            except ValueError:
                price = None
            if sym:
                stocks.append({"symbol": sym, "close": price})

        if len(rows) < 20:   # last page has fewer than 20 rows
            break
        start += 20
        time.sleep(1)        # be polite to Finviz

    return stocks
