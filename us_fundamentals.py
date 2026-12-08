"""Step 2 (US) – Fetch fundamental data via yfinance (Yahoo Finance)."""
import yfinance as yf


class NoFundamentalsError(Exception):
    pass


def fetch_us_fundamentals(symbol: str) -> dict:
    """Return {name, url, text} ready for the Claude prompt."""
    ticker = yf.Ticker(symbol)
    info = ticker.info

    if not info or info.get("quoteType") in ("ETF", "MUTUALFUND", "INDEX"):
        raise NoFundamentalsError(f"{symbol} is an ETF/fund — skipped")

    name = info.get("longName") or info.get("shortName") or symbol
    url  = f"https://finance.yahoo.com/quote/{symbol}"
    text = _format(symbol, name, info, ticker)
    return {"name": name, "url": url, "text": text}


def _fmt(val, prefix="", suffix="", decimals=2):
    if val is None or val == "N/A":
        return "NA"
    try:
        return f"{prefix}{float(val):,.{decimals}f}{suffix}"
    except (TypeError, ValueError):
        return str(val)


def _millions(val):
    if val is None:
        return "NA"
    try:
        return f"${float(val)/1e6:,.1f}M"
    except (TypeError, ValueError):
        return "NA"


def _format(symbol: str, name: str, info: dict, ticker) -> str:
    lines = [
        f"FUNDAMENTAL DATA FOR {name} (NASDAQ/NYSE: {symbol})",
        f"Source: Yahoo Finance  |  Currency: USD",
        "",
        "── Company Overview ──────────────────────────────",
        f"Sector:           {info.get('sector','NA')}",
        f"Industry:         {info.get('industry','NA')}",
        f"Market Cap:       {_millions(info.get('marketCap'))}",
        f"Employees:        {info.get('fullTimeEmployees','NA')}",
        f"Business Summary: {(info.get('longBusinessSummary') or 'NA')[:300]}",
        "",
        "── Current Market Data ───────────────────────────",
        f"CMP:              {_fmt(info.get('currentPrice') or info.get('regularMarketPrice'), '$')}",
        f"52W High / Low:   {_fmt(info.get('fiftyTwoWeekHigh'), '$')} / {_fmt(info.get('fiftyTwoWeekLow'), '$')}",
        f"Beta:             {_fmt(info.get('beta'))}",
        "",
        "── Valuation ─────────────────────────────────────",
        f"Trailing P/E:     {_fmt(info.get('trailingPE'))}",
        f"Forward P/E:      {_fmt(info.get('forwardPE'))}",
        f"P/B:              {_fmt(info.get('priceToBook'))}",
        f"EV/EBITDA:        {_fmt(info.get('enterpriseToEbitda'))}",
        f"Dividend Yield:   {_fmt(info.get('dividendYield'), suffix='%') if info.get('dividendYield') else 'NA'}",
        "",
        "── Key Ratios (trailing) ─────────────────────────",
        f"ROE:              {_fmt(info.get('returnOnEquity'), suffix='%')}",
        f"ROA:              {_fmt(info.get('returnOnAssets'), suffix='%')}",
        f"Profit Margin:    {_fmt(info.get('profitMargins'), suffix='%')}",
        f"Operating Margin: {_fmt(info.get('operatingMargins'), suffix='%')}",
        f"Revenue Growth:   {_fmt(info.get('revenueGrowth'), suffix='%')}",
        f"Earnings Growth:  {_fmt(info.get('earningsGrowth'), suffix='%')}",
        f"Debt / Equity:    {_fmt(info.get('debtToEquity'))}",
        f"Current Ratio:    {_fmt(info.get('currentRatio'))}",
        f"Quick Ratio:      {_fmt(info.get('quickRatio'))}",
        f"Free Cash Flow:   {_millions(info.get('freeCashflow'))}",
        "",
    ]

    # Annual financials (up to 5 years from yfinance)
    for label, df in [
        ("Income Statement (Annual, USD)", ticker.financials),
        ("Balance Sheet (Annual, USD)",    ticker.balance_sheet),
        ("Cash Flow (Annual, USD)",        ticker.cashflow),
    ]:
        lines.append(f"── {label} {'─'*(48-len(label))}")
        try:
            if df is not None and not df.empty:
                lines.append(df.to_string())
            else:
                lines.append("  (data not available)")
        except Exception as e:
            lines.append(f"  (error reading data: {e})")
        lines.append("")

    # Institutional / insider ownership
    lines += [
        "── Ownership ──────────────────────────────────────",
        f"Institutional Holding: {_fmt(info.get('heldPercentInstitutions'), suffix='%')}",
        f"Insider Holding:       {_fmt(info.get('heldPercentInsiders'), suffix='%')}",
        f"Short % of Float:      {_fmt(info.get('shortPercentOfFloat'), suffix='%')}",
    ]

    return "\n".join(lines)
