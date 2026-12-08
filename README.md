# Daily Minervini + Fundamentals Screener Bot

Chartink technical screen → Screener.in 10-yr data → Claude fundamental report →
keep stocks with score ≥ 7 → Telegram / e-mail / WhatsApp. Runs free on GitHub Actions.

```
chartink.py        Step 1  fetch today's screener stocks (POST /screener/process)
screener_data.py   Step 2a pull P&L, balance sheet, cash flow, ratios, shareholding
analyst.py         Step 2b Claude API call with prompts/fundamental_prompt.md, parse JSON score
main.py            Step 3  orchestrate, cache (30 days), filter, build message, save reports
notify.py          Step 4  Telegram (recommended) / SMTP e-mail / Twilio WhatsApp
.github/workflows/daily-screener.yml   Step 5 schedule: 4:30 PM IST, Mon–Fri
```

## Setup (≈20 minutes)

1. **Scan clause** – open the Chartink screener in Chrome → F12 → Network tab →
   click *Run Scan* → click the `process` request → *Payload* → copy the
   `scan_clause` value into a new file `scan_clause.txt` in this folder.
   (The code also tries to scrape it automatically, but the file is the reliable path.)
2. **Telegram bot** – message `@BotFather` → `/newbot` → copy the token.
   Send any message to your bot, then open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
3. **Anthropic API key** – console.anthropic.com → API keys.
4. **Local test**
   ```bash
   pip install -r requirements.txt
   cp .env.example .env   # fill values, then: set -a; source .env; set +a
   python main.py --dry-run     # scraping only, no Claude cost
   MAX_STOCKS=2 python main.py  # 2 stocks end-to-end
   ```
5. **Automate** – push to a *private* GitHub repo, add the secrets
   (Settings → Secrets and variables → Actions): `ANTHROPIC_API_KEY`,
   `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (+ SMTP_* for e-mail).
   Actions tab → *Daily stock screener* → *Run workflow* to test.

## Tuning (env vars)
`MIN_SCORE` (7) · `MIN_CHECKLIST` (10 of 15) · `MIN_MCAP_CR` (0) ·
`MAX_STOCKS` (30, cost guard) · `CACHE_DAYS` (365 – a stock's report is reused for a year, then re-analysed and replaced) ·
`CLAUDE_MODEL` (claude-sonnet-5-5; use claude-opus-5-5 for deeper reports).

## Known data limits
Screener.in's free page has no historical P/E, P/BV, pledge % or current-assets split,
so those cells come out "NA" (the prompt forbids inventing numbers). Screener premium
"Export to Excel" or an NSE shareholding feed can fill them later.
Scraping relies on page layouts that can change – the run reports skipped stocks so breakage is visible.

Not investment advice.
