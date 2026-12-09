"""
Backtest runner. Loads strategy.yaml + strategy.py from a slug directory,
calls run_backtest(config), generates docs, returns results.
"""
import importlib.util
import traceback
from pathlib import Path

import pandas as pd
import yaml

from backtest.metrics import compute_metrics, sensitivity_table
from backtest.docs_gen import write_strategy_doc, update_index


def _load_strategy(slug: str):
    base = Path("strategies") / slug
    cfg_path = base / "strategy.yaml"
    py_path  = base / "strategy.py"

    if not cfg_path.exists():
        raise FileNotFoundError(f"strategy.yaml not found: {cfg_path}")
    if not py_path.exists():
        raise FileNotFoundError(f"strategy.py not found: {py_path}")

    with open(cfg_path) as f:
        config = yaml.safe_load(f)
    config["slug"] = slug

    spec = importlib.util.spec_from_file_location(f"strategy_{slug}", py_path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    return config, mod


def run_strategy(slug: str) -> dict:
    """Run backtest for one slug, write docs, return summary dict."""
    print(f"\n=== Backtesting: {slug} ===")
    config, mod = _load_strategy(slug)

    # In-sample
    is_config = {**config, "from_date": config["in_sample"]["from"], "to_date": config["in_sample"]["to"]}
    is_result = mod.run_backtest(is_config)
    is_metrics = compute_metrics(is_result["equity"], is_result["trades"], config)

    # Out-of-sample
    oos_config = {**config, "from_date": config["out_of_sample"]["from"], "to_date": config["out_of_sample"]["to"]}
    oos_result = mod.run_backtest(oos_config)
    oos_metrics = compute_metrics(oos_result["equity"], oos_result["trades"], config)

    # Sensitivity (use in-sample range)
    sens_df = pd.DataFrame()
    if "sensitivity" in config:
        def run_fn(cfg):
            r = mod.run_backtest({**is_config, **cfg})
            return compute_metrics(r["equity"], r["trades"], cfg)
        sens_df = sensitivity_table(run_fn, is_config, config["sensitivity"])

    verdict = _verdict(oos_metrics, config)

    write_strategy_doc(slug, config, is_metrics, oos_metrics, sens_df,
                       is_result, oos_result, verdict)

    summary = {
        "slug": slug,
        "name": config.get("name", slug),
        "instrument": config.get("instrument", ""),
        "is_metrics": is_metrics,
        "oos_metrics": oos_metrics,
        "verdict": verdict,
    }
    print(f"  Verdict: {verdict}  |  OOS return: {oos_metrics['total_return_pct']:.1f}%")
    return summary


def _verdict(oos: dict, config: dict) -> str:
    max_dd_limit = abs(config.get("max_drawdown_limit_pct", 30))
    target_pct   = config.get("target_pct", 1.0)
    min_trades   = 20

    if oos["trade_count"] < min_trades:
        return f"Needs Review (only {oos['trade_count']} trades — insufficient sample)"
    if oos["total_return_pct"] < 0:
        return "Fail (negative OOS return)"
    if abs(oos["max_drawdown_pct"]) > max_dd_limit:
        return f"Fail (OOS drawdown {oos['max_drawdown_pct']:.1f}% exceeds limit -{max_dd_limit}%)"
    if oos["avg_win_pct"] < target_pct:
        return f"Needs Review (avg win {oos['avg_win_pct']:.2f}% < target {target_pct}%)"
    return "Pass"


def run_all() -> list[dict]:
    slugs = sorted(
        p.name for p in Path("strategies").iterdir()
        if p.is_dir() and (p / "strategy.yaml").exists()
    )
    summaries = []
    for slug in slugs:
        try:
            summaries.append(run_strategy(slug))
        except Exception as e:
            print(f"  ERROR in {slug}: {e}")
            traceback.print_exc()
    update_index(summaries)
    return summaries
