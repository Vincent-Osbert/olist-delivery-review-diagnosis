"""Shared fixtures: the real Olist data in DuckDB, plus a hand-built synthetic dataset."""

from __future__ import annotations

from collections.abc import Iterator

import duckdb
import pandas as pd
import pytest

from src.config import RAW_DIR, RAW_FILES
from src.database import create_tables_from_frames, load_raw_tables
from src.sql_runner import run_all_queries
from tests.synthetic import delivery_story_tables

RAW_AVAILABLE = all((RAW_DIR / name).exists() for name in RAW_FILES.values())
requires_raw = pytest.mark.skipif(
    not RAW_AVAILABLE, reason="data/raw is empty; download the Kaggle archive first (see README)"
)


@pytest.fixture(scope="session")
def real_connection() -> Iterator[duckdb.DuckDBPyConnection]:
    """In-memory DuckDB loaded from data/raw with the project loader."""
    if not RAW_AVAILABLE:
        pytest.skip("data/raw is empty; download the Kaggle archive first (see README)")
    con = duckdb.connect()
    load_raw_tables(con, RAW_DIR)
    yield con
    con.close()


@pytest.fixture(scope="session")
def real_results(real_connection: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    """All SQL results on the real data."""
    return run_all_queries(real_connection)


@pytest.fixture()
def synthetic_results() -> dict[str, pd.DataFrame]:
    """All SQL results on the hand-built dataset in tests/synthetic.py."""
    con = duckdb.connect()
    try:
        create_tables_from_frames(con, delivery_story_tables())
        return run_all_queries(con)
    finally:
        con.close()
