"""Read the numbered .sql files, run them on DuckDB, and save the results."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import duckdb
import pandas as pd

from src.config import QUERY_FILES, RESULTS_DIR, SQL_DIR, VIEW_FILE


def read_query(file_name: str, sql_dir: Path = SQL_DIR) -> str:
    """Return the text of one query file.

    Args:
        file_name: File name inside ``sql_dir``, e.g. ``"01_monthly_revenue_growth.sql"``.
        sql_dir: Folder that holds the query files.

    Returns:
        The SQL text without the trailing semicolon, ready for ``execute``.
    """
    text = (sql_dir / file_name).read_text(encoding="utf-8").strip()
    return text[:-1] if text.endswith(";") else text


def query_name(file_name: str) -> str:
    """Return the result name of a query file (its stem)."""
    return Path(file_name).stem


def _normalise_types(frame: pd.DataFrame) -> pd.DataFrame:
    """Convert DECIMAL objects to float and DuckDB dates to pandas timestamps."""
    result = frame.copy()
    for column in result.columns:
        series = result[column]
        if series.dtype == object:
            sample = series.dropna()
            if not sample.empty and isinstance(sample.iloc[0], Decimal):
                result[column] = series.astype(float)
            elif not sample.empty and hasattr(sample.iloc[0], "isoformat"):
                result[column] = pd.to_datetime(series)
    return result


def run_query(
    con: duckdb.DuckDBPyConnection, file_name: str, sql_dir: Path = SQL_DIR
) -> pd.DataFrame:
    """Execute one query file and return its result as a DataFrame.

    Args:
        con: Connection that holds the Olist tables.
        file_name: Query file name inside ``sql_dir``.
        sql_dir: Folder that holds the query files.

    Returns:
        Query result with DECIMAL columns converted to float.
    """
    return _normalise_types(con.execute(read_query(file_name, sql_dir)).df())


def run_all_queries(
    con: duckdb.DuckDBPyConnection,
    query_files: list[str] | None = None,
    sql_dir: Path = SQL_DIR,
) -> dict[str, pd.DataFrame]:
    """Run every analysis query in order.

    Args:
        con: Connection that holds the Olist tables.
        query_files: Subset of query files; defaults to all files in ``QUERY_FILES``.
        sql_dir: Folder that holds the query files.

    Returns:
        Mapping of query name (file stem) to result DataFrame.
    """
    files = query_files or QUERY_FILES
    # Every query reads the temp view order_facts, so create it first.
    con.execute(read_query(VIEW_FILE, sql_dir))
    return {query_name(file_name): run_query(con, file_name, sql_dir) for file_name in files}


def save_results(results: dict[str, pd.DataFrame], results_dir: Path = RESULTS_DIR) -> list[Path]:
    """Write each result to ``<results_dir>/<query name>.csv``.

    Args:
        results: Mapping returned by :func:`run_all_queries`.
        results_dir: Destination folder.

    Returns:
        Paths of the written CSV files.
    """
    results_dir.mkdir(parents=True, exist_ok=True)
    for old in results_dir.glob("*.csv"):
        old.unlink()
    written: list[Path] = []
    for name, frame in results.items():
        path = results_dir / f"{name}.csv"
        frame.to_csv(path, index=False, float_format="%.12g")
        written.append(path)
    return written


def load_results(results_dir: Path = RESULTS_DIR) -> dict[str, pd.DataFrame]:
    """Read saved result CSVs back (used by the dashboard and the notebook).

    Args:
        results_dir: Folder with the CSV files written by :func:`save_results`.

    Returns:
        Mapping of query name to DataFrame. Missing files are skipped.
    """
    frames: dict[str, pd.DataFrame] = {}
    for file_name in QUERY_FILES:
        path = results_dir / f"{query_name(file_name)}.csv"
        if path.exists():
            frames[query_name(file_name)] = pd.read_csv(path)
    return frames
