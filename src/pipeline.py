"""End-to-end pipeline: raw CSV -> DuckDB -> SQL results -> metrics and figures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.config import (
    DATA_QUALITY_PATH,
    DATABASE_PATH,
    FIGURES_DIR,
    KEY_METRICS_PATH,
    RAW_DIR,
    RESULTS_DIR,
)
from src.database import build_database, connect
from src.figures import save_all_figures
from src.io_utils import write_json
from src.metrics import compute_key_metrics
from src.sql_runner import load_results, run_all_queries, save_results


@dataclass(frozen=True)
class PipelineOutputs:
    """Paths written by :func:`run_pipeline`."""

    database: Path
    data_quality: Path
    results: list[Path]
    key_metrics: Path
    figures: list[Path]


def run_pipeline(
    raw_dir: Path = RAW_DIR,
    db_path: Path = DATABASE_PATH,
    rebuild_database: bool = True,
) -> PipelineOutputs:
    """Build the database, run all queries, and write every report artefact.

    Args:
        raw_dir: Folder with the raw Olist CSV files (never modified).
        db_path: DuckDB file to create or reuse.
        rebuild_database: Rebuild the DuckDB file and the quality report. When
            False, the existing database is reused and the quality report is kept.

    Returns:
        Paths of the database, quality report, result CSVs, metrics, and figures.
    """
    if rebuild_database or not db_path.exists():
        _, quality = build_database(raw_dir, db_path)
        write_json(DATA_QUALITY_PATH, quality)

    con = connect(db_path, read_only=True)
    try:
        results = run_all_queries(con)
    finally:
        con.close()

    result_paths = save_results(results, RESULTS_DIR)
    # Metrics are computed from the CSV files just written, so key_metrics.json is
    # reproducible from the committed results alone.
    write_json(KEY_METRICS_PATH, compute_key_metrics(load_results(RESULTS_DIR)))
    figure_paths = save_all_figures(results, FIGURES_DIR)
    return PipelineOutputs(
        database=db_path,
        data_quality=DATA_QUALITY_PATH,
        results=result_paths,
        key_metrics=KEY_METRICS_PATH,
        figures=figure_paths,
    )
