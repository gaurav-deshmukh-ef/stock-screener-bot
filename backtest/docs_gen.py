"""Generate Markdown docs for each strategy result and update the index."""
from __future__ import annotations
from datetime import date
from pathlib import Path

import pandas as pd

DOCS_DIR = Path("docs") / "strategies"
ASSETS_DIR = DOCS_DIR / "assets"


def write_strategy_doc(slug, config, is_m, oos_m, sens_df, is_result, oos_result, verdict):
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    asset_dir = ASSETS_DIR / slug
    asset_dir.mkdir(parents=True, exist_ok=True)

    _save_charts(slug, is_result, oos_result, asset_dir)
    md = _build_md(slug, config, is_m, oos_m, sens_df, verdict)
    (DOCS_DIR / f"{slug}.md").write_text(md, encoding="utf-8")
    print(f"  Wrote docs/strategies/{slug}.md")


def _fmt(val, fmt=".1f", suffix=""):
    if val is None or (isinstance(val, float) and val != val):
        return "N/A"
    if isinstance(val, float) and val == float("inf"):
        return "∞"
    return f"{val:{fmt}}{suffix}"


def _metrics_table(m: dict) -> str:
    rows = [
        ("Total Return",        _fmt(m["total_return_pct"],  suffix="%")),
        ("CAGR",                _fmt(m["cagr_pct"],          suffix="%")),
        ("Max Drawdown",        _fmt(m["max_drawdown_pct"],  suffix="%")),
        ("Sharpe Ratio",        _fmt(m["sharpe"],            ".2f")),
        ("Win Rate",            _fmt(m["win_rate_pct"],      suffix="%")),
        ("Avg Win",             _fmt(m["avg_win_pct"],       suffix="%")),
        ("Avg Loss",            _fmt(m["avg_loss_pct"],      suffix="%")),
        ("Profit Factor",       _fmt(m["profit_factor"],     ".2f")),
        ("Trade Count",         str(m["trade_count"])),
        ("Avg Holding (days)",  _fmt(m["avg_holding_days"],  ".1f")),
        ("% Hit Target",        _fmt(m["pct_hit_target"],    suffix="%")),
        ("% Hit Stop",          _fmt(m["pct_hit_stop"],      suffix="%")),
    ]
    lines = ["| Metric | Value |", "|--------|-------|"]
    for k, v in rows:
        lines.append(f"| {k} | {v} |")
    return "\n".join(lines)


def _build_md(slug, config, is_m, oos_m, sens_df, verdict) -> str:
    name        = config.get("name", slug)
    instrument  = config.get("instrument", "")
    timeframe   = config.get("timeframe", "")
    hypothesis  = config.get("hypothesis", "")
    description = config.get("description", "")
    is_range    = f"{config['in_sample']['from']} → {config['in_sample']['to']}"
    oos_range   = f"{config['out_of_sample']['from']} → {config['out_of_sample']['to']}"

    sens_md = ""
    if sens_df is not None and not sens_df.empty:
        sens_md = "\n## 5. Sensitivity Analysis\n\n" + sens_df.to_markdown(index=False) + "\n"

    return f"""# {name}

> **Verdict: {verdict}**
> Generated: {date.today()}

## 1. Hypothesis

{hypothesis or description}

## 2. Parameters and Assumptions

| Parameter | Value |
|-----------|-------|
| Instrument | {instrument} |
| Timeframe | {timeframe} |
| In-sample period | {is_range} |
| Out-of-sample period | {oos_range} |
| Target | {config.get('target_pct', 1.0)}% |
| Initial stop | {config.get('initial_stop_pct', 0.5)}% |
| Trail type | {config.get('trail', {}).get('type', 'None')} |
| Initial capital | ₹{config.get('initial_capital', 1_000_000):,.0f} |
| Lot size | {config.get('lot_size', 50)} |
| Slippage | 0.05% per leg |
| Costs included | Brokerage ₹20/order, STT, exchange charges, GST, SEBI charges |

## 3. Metrics

### In-sample ({is_range})

{_metrics_table(is_m)}

### Out-of-sample ({oos_range})

{_metrics_table(oos_m)}

## 4. In-sample vs Out-of-sample

| Metric | In-Sample | Out-of-Sample |
|--------|-----------|---------------|
| Total Return | {_fmt(is_m['total_return_pct'], suffix='%')} | {_fmt(oos_m['total_return_pct'], suffix='%')} |
| CAGR | {_fmt(is_m['cagr_pct'], suffix='%')} | {_fmt(oos_m['cagr_pct'], suffix='%')} |
| Max Drawdown | {_fmt(is_m['max_drawdown_pct'], suffix='%')} | {_fmt(oos_m['max_drawdown_pct'], suffix='%')} |
| Sharpe | {_fmt(is_m['sharpe'], '.2f')} | {_fmt(oos_m['sharpe'], '.2f')} |
| Win Rate | {_fmt(is_m['win_rate_pct'], suffix='%')} | {_fmt(oos_m['win_rate_pct'], suffix='%')} |
| Trade Count | {is_m['trade_count']} | {oos_m['trade_count']} |
{sens_md}
## 6. Equity Curves

### In-sample
![In-sample equity curve](assets/{slug}/equity_is.png)

### Out-of-sample
![Out-of-sample equity curve](assets/{slug}/equity_oos.png)

## 7. Conclusion

**Verdict: {verdict}**

{_conclusion(verdict, oos_m, config)}
"""


def _conclusion(verdict: str, oos_m: dict, config: dict) -> str:
    if verdict.startswith("Pass"):
        return (
            f"The strategy passes all criteria on out-of-sample data. "
            f"OOS return of {_fmt(oos_m['total_return_pct'], suffix='%')} with max drawdown "
            f"{_fmt(oos_m['max_drawdown_pct'], suffix='%')} stays within the "
            f"{config.get('max_drawdown_limit_pct', 30)}% limit. "
            f"Win rate {_fmt(oos_m['win_rate_pct'], suffix='%')}, profit factor "
            f"{_fmt(oos_m['profit_factor'], '.2f')}. Proceed with paper trading before live deployment."
        )
    if verdict.startswith("Fail"):
        return (
            f"The strategy fails out-of-sample. {verdict}. "
            f"Do not trade live. Review the hypothesis and parameters."
        )
    return (
        f"The strategy requires further review. {verdict}. "
        f"Collect more trade data before drawing conclusions."
    )


def _save_charts(slug, is_result, oos_result, asset_dir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.dates as mdates

        for label, result in [("is", is_result), ("oos", oos_result)]:
            eq = result.get("equity")
            if eq is None or eq.empty:
                continue
            fig, (ax1, ax2) = plt.subplots(
                2, 1, figsize=(10, 6), sharex=True,
                gridspec_kw={"height_ratios": [3, 1]},
            )
            ax1.plot(eq.index, eq.values, linewidth=1.5, color="#2563eb")
            ax1.set_ylabel("Portfolio Value (₹)")
            ax1.set_title(f"Equity Curve — {'In-sample' if label == 'is' else 'Out-of-sample'}")
            ax1.grid(True, alpha=0.3)

            roll_max = eq.cummax()
            dd = (eq - roll_max) / roll_max * 100
            ax2.fill_between(dd.index, dd.values, 0, alpha=0.5, color="#ef4444")
            ax2.set_ylabel("Drawdown %")
            ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            ax2.grid(True, alpha=0.3)

            plt.tight_layout()
            plt.savefig(asset_dir / f"equity_{label}.png", dpi=100)
            plt.close(fig)
    except Exception as e:
        print(f"  Warning: chart generation failed: {e}")


def update_index(summaries: list[dict]):
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today()
    rows = []
    for s in summaries:
        om = s["oos_metrics"]
        rows.append(
            f"| [{s['name']}]({s['slug']}.md) | {today} | {s['instrument']} | "
            f"{om['total_return_pct']:.1f}% | {om['cagr_pct']:.1f}% | "
            f"{om['max_drawdown_pct']:.1f}% | {om['trade_count']} | "
            f"{om['win_rate_pct']:.1f}% | {om['total_return_pct']:.1f}% | "
            f"**{s['verdict']}** |"
        )
    table = "\n".join(rows) if rows else "_No strategies run yet._"
    md = f"""# Strategy Backtest Index

Generated: {today}

## Verdict Rules

- **Pass**: OOS net return (after all costs) is positive; average return per trade ≥ target_pct; max drawdown within the strategy's limit; result holds across the majority of the sensitivity grid.
- **Fail**: OOS results are negative, or the edge disappears outside in-sample.
- **Needs Review**: Anything in between, or fewer than 20 trades — state the count.

## Results

| Strategy | Date Run | Instrument | Total Return | CAGR | Max DD | Trades | Win Rate | OOS Return | Verdict |
|----------|----------|------------|-------------|------|--------|--------|----------|------------|---------|
{table}
"""
    (DOCS_DIR / "index.md").write_text(md, encoding="utf-8")
    print("  Wrote docs/strategies/index.md")
