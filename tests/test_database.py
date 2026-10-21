"""Loader, raw-file integrity, and data quality checks."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src.config import EXPECTED_ROW_COUNTS, RAW_FILES
from src.database import (
    DataQualityError,
    build_database,
    create_tables_from_frames,
    run_quality_checks,
    verify_raw_files,
)
from tests.conftest import requires_raw
from tests.synthetic import delivery_story_tables


@requires_raw
def test_raw_files_match_recorded_sha256() -> None:
    report = verify_raw_files()
    mismatched = [name for name, entry in report.items() if not entry["match"]]
    assert mismatched == []


@requires_raw
def test_real_data_matches_published_counts(real_connection: duckdb.DuckDBPyConnection) -> None:
    report = run_quality_checks(real_connection)
    assert report["passed"], report["blocking_failures"]
    assert {table: entry["actual"] for table, entry in report["row_counts"].items()} == EXPECTED_ROW_COUNTS
    assert report["unique_customer_unique_id"]["actual"] == 96_096
    assert report["duplicate_keys"]["orders(order_id)"] == 0
    assert report["orphan_foreign_keys"]["order_items.order_id not in orders"] == 0


@requires_raw
def test_loader_applies_explicit_types(real_connection: duckdb.DuckDBPyConnection) -> None:
    types = set(
        real_connection.execute(
            "SELECT table_name, column_name || ':' || data_type FROM information_schema.columns "
            "WHERE table_name IN ('orders', 'order_items', 'customers', 'products')"
        ).fetchall()
    )
    assert ("orders", "order_purchase_timestamp:TIMESTAMP") in types
    assert ("order_items", "price:DECIMAL(12,2)") in types
    assert ("customers", "customer_zip_code_prefix:VARCHAR") in types
    assert ("products", "product_name_length:INTEGER") in types  # source typo "lenght" fixed
    leading_zero = real_connection.execute(
        "SELECT count(*) FROM customers WHERE customer_zip_code_prefix LIKE '0%'"
    ).fetchall()[0][0]
    assert leading_zero > 0  # zip prefixes keep leading zeros


def _broken_tables() -> dict[str, pd.DataFrame]:
    """Synthetic tables with one duplicate order, one reversed timestamp, one empty order."""
    tables = delivery_story_tables()
    orders = tables["orders"]
    reversed_row = orders.loc[orders["order_id"].eq("b1")].copy()
    reversed_row["order_id"] = "rev"
    reversed_row["order_delivered_carrier_date"] = reversed_row["order_delivered_customer_date"] + pd.Timedelta(days=1)
    empty_row = orders.loc[orders["order_id"].eq("b3")].copy()
    empty_row["order_id"] = "empty"
    empty_row["order_status"] = "unavailable"
    duplicate = orders.loc[orders["order_id"].eq("d1")]
    tables["orders"] = pd.concat([orders, reversed_row, empty_row, duplicate], ignore_index=True)
    return tables


def test_quality_checks_flag_planted_problems() -> None:
    con = duckdb.connect()
    try:
        create_tables_from_frames(con, _broken_tables())
        report = run_quality_checks(con)
    finally:
        con.close()
    assert not report["passed"]
    assert "duplicate_key:orders" in report["blocking_failures"]
    assert "row_count:orders" in report["blocking_failures"]
    assert report["duplicate_keys"]["orders(order_id)"] == 1
    assert report["reversed_timestamps"]["delivered_before_carrier"] == 1
    # "rev" and "empty" are new order ids without items
    assert report["orders_without_items"]["by_status"] == {"delivered": 1, "unavailable": 1}
    assert report["categories_without_translation"] == ["pc_gamer"]


def test_build_database_refuses_changed_raw_files(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    for file_name in RAW_FILES.values():
        (raw_dir / file_name).write_text("not the original file\n", encoding="utf-8")
    with pytest.raises(DataQualityError):
        build_database(raw_dir, tmp_path / "test.duckdb")
    assert not (tmp_path / "test.duckdb").exists()


def test_build_database_requires_raw_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        build_database(tmp_path / "missing", tmp_path / "test.duckdb")
