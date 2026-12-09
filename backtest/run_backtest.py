"""CLI: python -m backtest.run_backtest [slug [slug ...]] or --all"""
import argparse
import sys

from backtest.runner import run_strategy, run_all


def main():
    parser = argparse.ArgumentParser(description="Run strategy backtests")
    parser.add_argument("slugs", nargs="*", help="Strategy slug(s) to backtest")
    parser.add_argument("--all", action="store_true", help="Backtest all strategies")
    args = parser.parse_args()

    if args.all or not args.slugs:
        run_all()
    else:
        from backtest.docs_gen import update_index
        summaries = []
        for slug in args.slugs:
            try:
                summaries.append(run_strategy(slug))
            except Exception as e:
                print(f"ERROR {slug}: {e}", file=sys.stderr)
                sys.exit(1)
        update_index(summaries)


if __name__ == "__main__":
    main()
