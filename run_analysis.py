"""Command-line entry point. All logic lives in ``src/``.

Usage:
    py run_analysis.py              # rebuild DuckDB from data/raw and refresh reports
    py run_analysis.py --reuse-db   # keep data/olist.duckdb, rerun queries only
"""

from __future__ import annotations

import argparse

from src.config import PROJECT_ROOT
from src.io_utils import read_json
from src.pipeline import run_pipeline


def main() -> None:
    """Parse arguments, run the pipeline, and print a short summary."""
    parser = argparse.ArgumentParser(description="Olist delivery and review diagnosis")
    parser.add_argument(
        "--reuse-db",
        action="store_true",
        help="reuse the existing DuckDB file instead of rebuilding it from data/raw",
    )
    args = parser.parse_args()

    outputs = run_pipeline(rebuild_database=not args.reuse_db)
    quality = read_json(outputs.data_quality)
    metrics = read_json(outputs.key_metrics)["metrics"]

    print(f"Database:         {outputs.database.relative_to(PROJECT_ROOT)}")
    print(f"Quality passed:   {quality['passed']} (blocking failures: {quality['blocking_failures']})")
    print(f"Result CSV files: {len(outputs.results)} in reports/results/")
    print(f"Figures:          {len(outputs.figures)} in reports/figures/")
    for name in (
        "baseline_avg_review",
        "drop_avg_review",
        "mix_effect_share",
        "baseline_late_rate",
        "drop_late_rate",
        "drop_median_transit_days",
        "top3_states",
    ):
        print(f"  {name:<38} {metrics[name]['value']}")


if __name__ == "__main__":
    main()
