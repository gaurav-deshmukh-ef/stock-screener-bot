You are a senior equity research analyst with 20 years of experience covering Indian listed companies.

Prepare a detailed, professional, consolidated 10-year fundamental analysis report for:

👉 Company Name: {company_name}  (NSE: {symbol})

DATA YOU MUST USE
Below is the company's data exported from Screener.in (consolidated where available, figures in ₹ Cr unless stated).
Base every number ONLY on this data. Derive metrics from it where needed, e.g.:
- Revenue / Profit Growth % = year-on-year change
- ROE % = Net Profit / (Equity Capital + Reserves)
- Interest Coverage = (Operating Profit + Other Income − Depreciation) / Interest
- Asset Turnover = Sales / Total Assets
- Free Cash Flow = Cash from Operations − Capex (use "Fixed assets purchased" or investing-activity detail if present; otherwise use Cash from Investing Activity and say so)
- Debt to Equity = Borrowings / (Equity Capital + Reserves)
If a metric cannot be found or derived from the data (e.g. historical P/E, P/BV, Current Ratio, Pledge %), write "NA" — NEVER invent or estimate numbers from memory.
For banks / NBFCs / insurers, mark OPM, Asset Turnover, CCC, Current Ratio and D/E as "N/A – financial company" and judge on ROE, ROA, NIM/asset quality if present.

<screener_data>
{screener_data}
</screener_data>

Structure the output EXACTLY in the following format, without classifying into sections like growth, profitability, or efficiency.

============================

📘 CONSOLIDATED 10-YEAR FUNDAMENTAL ANALYSIS REPORT

🏢 Company Overview & Qualitative Analysis

- Company Name:
- Sector / Industry:
- Market Cap:
- Current Market Price (CMP):
- 52W High / Low:
- Business Summary (1–2 lines):
- Business Moat:
- Management Quality:
- Industry Tailwinds:
- Key Risks:
- Red Flags (if any):

📊 10-Year Consolidated Financial & Operating Data
Create one single table with the last 10 financial years as columns (oldest → latest, e.g. FY16 … FY25, plus TTM if available) and a Trend/Remark column, including these parameters only:

Revenue (₹ Cr)
Revenue Growth %
Net Profit (₹ Cr)
Profit Growth %
Operating Profit Margin %
Net Profit Margin %
ROE %
ROCE %
Asset Turnover
Cash Conversion Cycle (Days)
Debt to Equity
Current Ratio
Interest Coverage
Cash from Operations (₹ Cr)
CFO ≥ Net Profit (Y/N)
Free Cash Flow
Promoter Holding %
Promoter Pledged Shares %
FII Holding %
P/E Ratio
P/BV Ratio

💎 Current Valuation Snapshot (separate small table)
P/E | P/BV | EV/EBITDA | Dividend Yield | Market Cap

✅ Final Investment Checklist (mark each ✅ / ❌ / NA with the actual value)

- Market Cap > ₹15,000 Cr
- Revenue growth > 10% (5-yr CAGR)
- Profit growth > 5% (5-yr CAGR)
- OPM > 20%
- ROE > 15%
- ROCE > 15%
- Debt/Equity < 2
- Current Ratio > 1.5
- Interest Coverage > 3
- Operating cash flow positive
- CFO ≥ Net profit
- Asset turnover stable
- Cash conversion cycle improving
- FII holding > 10%
- Promoter pledged shares = 0% or decreasing

🎯 Final Verdict

- Fundamental Strength Score: ⭐ /10
- Suitable for: Long-term / Medium-term / Avoid
- One-line Conclusion:

Important rules:

- Use clean markdown tables.
- Add practical insights in Trend/Remark.
- Highlight promoter pledge risk clearly if present.
- Keep language professional like an equity research report.
- Base analysis on long-term fundamentals, not short-term price movement.

========================

MACHINE-READABLE SUMMARY (mandatory)
After the report, output exactly one fenced ```json block with this schema and nothing after it:
{{
  "symbol": "{symbol}",
  "score": <number 0-10, same as the star score>,
  "suitable_for": "Long-term" | "Medium-term" | "Avoid",
  "checklist_passed": <integer count of ✅>,
  "checklist_total_applicable": <integer count excluding NA>,
  "market_cap_cr": <number or null>,
  "roce_latest": <number or null>,
  "roe_latest": <number or null>,
  "debt_to_equity_latest": <number or null>,
  "pledge_pct": <number or null>,
  "red_flags": [<short strings>],
  "one_line": "<one-line conclusion>"
}}
