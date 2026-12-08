"""Daily pipeline: Chartink technical screen → Screener.in data → Claude analysis
→ filter on fundamental score → notify (Telegram / e-mail / WhatsApp).

Run:  python main.py            (normal run)
      python main.py --dry-run  (no Claude calls, no messages – tests scraping)
"""
import argparse
import html
import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from chartink import fetch_chartink
from screener_data import NoFundamentalsError, fetch_screener

CHARTINK_URL = os.getenv(
    "CHARTINK_URL",
    "https://chartink.com/screener/copy-mark-minervini-trend-template-with-volume-with-5-of-150-dema")
MIN_SCORE = float(os.getenv("MIN_SCORE", "7"))          # star score out of 10
MIN_CHECKLIST = int(os.getenv("MIN_CHECKLIST", "10"))   # ✅ out of 15
MIN_MCAP_CR = float(os.getenv("MIN_MCAP_CR", "0"))      # e.g. 15000 to skip small caps
MAX_STOCKS = int(os.getenv("MAX_STOCKS", "30"))         # cost guard per run
CACHE_DAYS = int(os.getenv("CACHE_DAYS", "365"))        # reuse a report for 1 year, then re-analyse
REQUEST_GAP_SEC = float(os.getenv("REQUEST_GAP_SEC", "3"))

ROOT = Path(__file__).parent
CACHE_FILE = ROOT / "data" / "analysis_cache.json"
REPORT_DIR = ROOT / "reports" / date.today().isoformat()


def load_cache() -> dict:
    return json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}


def save_cache(cache: dict) -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, indent=2))


def is_fresh(entry: dict) -> bool:
    return datetime.fromisoformat(entry["date"]) > datetime.now() - timedelta(days=CACHE_DAYS)


def passes(summary: dict) -> bool:
    score = summary.get("score") or 0
    ok = score >= MIN_SCORE and summary.get("suitable_for") in ("Long-term", "Medium-term")
    if summary.get("checklist_passed") is not None:
        ok = ok and summary["checklist_passed"] >= MIN_CHECKLIST
    if MIN_MCAP_CR and (summary.get("market_cap_cr") or 0) < MIN_MCAP_CR:
        ok = False
    return ok


def build_messages(screened: list, results: list, errors: list,
                   skipped: list | None = None) -> tuple[str, str, str]:
    today = date.today().strftime("%d %b %Y")
    picks = sorted([r for r in results if r["pass"]], key=lambda r: -(r["summary"].get("score") or 0))
    subject = f"📈 Daily Minervini + Fundamentals – {today}: {len(picks)} pick(s)"

    h = [f"<b>{html.escape(subject)}</b>",
         f"Technical screen: {len(screened)} stocks | Analysed: {len(results)} "
         f"({sum(not r['cached'] for r in results)} new, {sum(r['cached'] for r in results)} reused) | "
         f"Passed (score ≥ {MIN_SCORE:g}): <b>{len(picks)}</b>", ""]
    p = [subject, f"Technical screen: {len(screened)} | Analysed: {len(results)} | Passed: {len(picks)}", ""]
    for i, r in enumerate(picks, 1):
        s = r["summary"]
        flags = ", ".join(s.get("red_flags") or []) or "none"
        pledge = s.get("pledge_pct")
        pledge_txt = f" | ⚠️ Pledge {pledge}%" if pledge else ""
        when = f" | report {r['analysed_on']}" if r.get("cached") else " | new report"
        line = (f"{i}. {r['symbol']} – ⭐ {s.get('score')}/10 | {s.get('suitable_for')}{when} | "
                f"CMP ₹{r.get('close')} | ROCE {s.get('roce_latest')}% | D/E {s.get('debt_to_equity_latest')}"
                f"{pledge_txt}")
        h += [f"<b>{html.escape(line)}</b>", f"   {html.escape(s.get('one_line', ''))}",
              f"   Red flags: {html.escape(flags)}",
              f'   <a href="https://www.screener.in/company/{r["symbol"]}/">Screener</a> · '
              f'<a href="https://www.tradingview.com/chart/?symbol=NSE:{r["symbol"]}">Chart</a>', ""]
        p += [line, f"   {s.get('one_line', '')}", f"   Red flags: {flags}", ""]
    if not picks:
        h.append("No stock met the fundamental threshold today.")
        p.append("No stock met the fundamental threshold today.")
    rejected = [f"{r['symbol']}({r['summary'].get('score')})" for r in results if not r["pass"]]
    if rejected:
        h.append("<i>Rejected: " + html.escape(", ".join(rejected)) + "</i>")
        p.append("Rejected: " + ", ".join(rejected))
    if errors:
        h.append("<i>Skipped (data error): " + html.escape(", ".join(errors)) + "</i>")
        p.append("Skipped (data error): " + ", ".join(errors))
    if skipped:
        h.append("<i>Skipped (ETF / no fundamentals): " + html.escape(", ".join(skipped)) + "</i>")
        p.append("Skipped (ETF / no fundamentals): " + ", ".join(skipped))
    h.append("\n<i>Automated research – not investment advice.</i>")
    p.append("\nAutomated research – not investment advice.")
    return subject, "\n".join(h), "\n".join(p)


def main(dry_run: bool = False) -> None:
    screened = fetch_chartink(CHARTINK_URL)
    print(f"Chartink returned {len(screened)} stocks")
    if not screened:
        return

    cache, results, errors, skipped = load_cache(), [], [], []
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    if not dry_run:
        if not os.getenv("ANTHROPIC_API_KEY", "").strip():
            raise SystemExit("ANTHROPIC_API_KEY is empty. Add it under repo Settings -> Secrets and "
                             "variables -> Actions -> Repository secrets (exact name, no spaces).")
        import anthropic
        from analyst import analyse, strip_json      # imported late so dry-run needs no API key

    for stock in screened[:MAX_STOCKS]:
        sym = stock["symbol"]
        try:
            if sym in cache and is_fresh(cache[sym]):
                summary, report = cache[sym]["summary"], cache[sym].get("report", "")
                analysed_on, cached = cache[sym]["date"][:10], True
                print(f"  {sym}: reused report from {analysed_on}, score {summary.get('score')}")
            else:
                data = fetch_screener(sym)
                time.sleep(REQUEST_GAP_SEC)          # be polite to Screener.in
                if dry_run:
                    print(f"  {sym}: fetched {len(data['text'])} chars from {data['url']}")
                    continue
                report, summary = analyse(data["name"], sym, data["text"])
                report = strip_json(report)
                analysed_on, cached = date.today().isoformat(), False
                cache[sym] = {"date": datetime.now().isoformat(), "summary": summary, "report": report}
                save_cache(cache)
                print(f"  {sym}: score {summary.get('score')} → {summary.get('suitable_for')}")
            (REPORT_DIR / f"{sym}.md").write_text(report)
            results.append({**stock, "summary": summary, "report": report, "pass": passes(summary),
                            "analysed_on": analysed_on, "cached": cached})
        except NoFundamentalsError:
            print(f"  {sym}: skipped (ETF / no fundamentals)")
            skipped.append(sym)
        except Exception as e:
            if not dry_run and isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
                raise SystemExit(f"Anthropic API rejected the key: {e}")
            print(f"  {sym}: ERROR {e}")
            errors.append(sym)

    if dry_run:
        return

    subject, html_msg, plain_msg = build_messages(screened, results, errors, skipped)
    picks = [r for r in results if r["pass"]]
    bundle = REPORT_DIR / f"shortlist_{date.today().isoformat()}.md"
    bundle.write_text(f"# {subject}\n\n" + "\n\n---\n\n".join(
        f"# {r['symbol']} (analysed {r['analysed_on']})\n\n{r['report']}" for r in picks) if picks else plain_msg)
    (REPORT_DIR / "summary.txt").write_text(plain_msg)

    from notify import broadcast
    broadcast(subject, html_msg, plain_msg, bundle if picks else None)
    print(plain_msg)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    main(ap.parse_args().dry_run)
