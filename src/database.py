"""Load the raw Olist CSV files into DuckDB with explicit types and audit them.

The raw folder is treated as read-only: this module only reads the CSV files and
writes a separate DuckDB database plus a JSON quality report.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from src.config import (
    DATABASE_PATH,
    EXPECTED_ROW_COUNTS,
    EXPECTED_UNIQUE_CUSTOMERS,
    RAW_DIR,
    RAW_FILES,
    RAW_SHA256,
)
from src.io_utils import sha256_of_file

# Explicit column types. Zip code prefixes stay VARCHAR so leading zeros survive;
# money columns use DECIMAL so sums are exact in SQL.
TABLE_SCHEMAS: dict[str, dict[str, str]] = {
    "customers": {
        "customer_id": "VARCHAR",
        "customer_unique_id": "VARCHAR",
        "customer_zip_code_prefix": "VARCHAR",
        "customer_city": "VARCHAR",
        "customer_state": "VARCHAR",
    },
    "geolocation": {
        "geolocation_zip_code_prefix": "VARCHAR",
        "geolocation_lat": "DOUBLE",
        "geolocation_lng": "DOUBLE",
        "geolocation_city": "VARCHAR",
        "geolocation_state": "VARCHAR",
    },
    "order_items": {
        "order_id": "VARCHAR",
        "order_item_id": "INTEGER",
        "product_id": "VARCHAR",
        "seller_id": "VARCHAR",
        "shipping_limit_date": "TIMESTAMP",
        "price": "DECIMAL(12,2)",
        "freight_value": "DECIMAL(12,2)",
    },
    "order_payments": {
        "order_id": "VARCHAR",
        "payment_sequential": "INTEGER",
        "payment_type": "VARCHAR",
        "payment_installments": "INTEGER",
        "payment_value": "DECIMAL(12,2)",
    },
    "order_reviews": {
        "review_id": "VARCHAR",
        "order_id": "VARCHAR",
        "review_score": "INTEGER",
        "review_comment_title": "VARCHAR",
        "review_comment_message": "VARCHAR",
        "review_creation_date": "TIMESTAMP",
        "review_answer_timestamp": "TIMESTAMP",
    },
    "orders": {
        "order_id": "VARCHAR",
        "customer_id": "VARCHAR",
        "order_status": "VARCHAR",
        "order_purchase_timestamp": "TIMESTAMP",
        "order_approved_at": "TIMESTAMP",
        "order_delivered_carrier_date": "TIMESTAMP",
        "order_delivered_customer_date": "TIMESTAMP",
        "order_estimated_delivery_date": "TIMESTAMP",
    },
    "products": {
        "product_id": "VARCHAR",
        "product_category_name": "VARCHAR",
        "product_name_lenght": "INTEGER",
        "product_description_lenght": "INTEGER",
        "product_photos_qty": "INTEGER",
        "product_weight_g": "INTEGER",
        "product_length_cm": "INTEGER",
        "product_height_cm": "INTEGER",
        "product_width_cm": "INTEGER",
    },
    "sellers": {
        "seller_id": "VARCHAR",
        "seller_zip_code_prefix": "VARCHAR",
        "seller_city": "VARCHAR",
        "seller_state": "VARCHAR",
    },
    "category_translation": {
        "product_category_name": "VARCHAR",
        "product_category_name_english": "VARCHAR",
    },
}

# The source misspells "length" in two product columns; the loader fixes the names.
COLUMN_RENAMES: dict[str, dict[str, str]] = {
    "products": {
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }
}

# Primary keys (or natural keys) that should identify one row per table.
PRIMARY_KEYS: dict[str, list[str]] = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "order_reviews": ["review_id", "order_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
}

# Keys whose duplication would break every downstream join; the loader stops if they fail.
BLOCKING_KEYS: tuple[str, ...] = ("orders", "customers", "products", "sellers", "order_items")


class DataQualityError(RuntimeError):
    """Raised when a blocking data quality check fails."""


def verify_raw_files(raw_dir: Path = RAW_DIR) -> dict[str, dict[str, Any]]:
    """Compare the SHA-256 of every raw CSV with the digest recorded at download time.

    Args:
        raw_dir: Folder that contains the extracted Kaggle CSV files.

    Returns:
        Mapping of file name to ``{"sha256", "expected", "match"}``.

    Raises:
        FileNotFoundError: If a raw file is missing.
    """
    report: dict[str, dict[str, Any]] = {}
    for file_name, expected in RAW_SHA256.items():
        path = raw_dir / file_name
        if not path.exists():
            raise FileNotFoundError(
                f"{path} is missing. Run scripts/download_data.ps1 before building the database."
            )
        actual = sha256_of_file(path)
        report[file_name] = {"sha256": actual, "expected": expected, "match": actual == expected}
    return report


def _create_table_sql(table: str, csv_path: Path) -> str:
    """Build a CREATE TABLE statement that reads one CSV with explicit types."""
    schema = TABLE_SCHEMAS[table]
    columns = ", ".join(f"'{name}': '{dtype}'" for name, dtype in schema.items())
    renames = COLUMN_RENAMES.get(table, {})
    select_list = ", ".join(
        f"{name} AS {renames[name]}" if name in renames else name for name in schema
    )
    return (
        f"CREATE OR REPLACE TABLE {table} AS "
        f"SELECT {select_list} FROM read_csv('{csv_path.as_posix()}', header = true, "
        f"columns = {{{columns}}}, quote = '\"', escape = '\"', "
        f"timestampformat = '%Y-%m-%d %H:%M:%S')"
    )


def load_raw_tables(con: duckdb.DuckDBPyConnection, raw_dir: Path = RAW_DIR) -> dict[str, int]:
    """Create one typed DuckDB table per raw CSV file.

    Args:
        con: Open DuckDB connection with write access.
        raw_dir: Folder that contains the raw CSV files.

    Returns:
        Mapping of table name to loaded row count.
    """
    counts: dict[str, int] = {}
    for table, file_name in RAW_FILES.items():
        con.execute(_create_table_sql(table, raw_dir / file_name))
        counts[table] = con.execute(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    return counts


def create_tables_from_frames(
    con: duckdb.DuckDBPyConnection, frames: dict[str, pd.DataFrame]
) -> None:
    """Create DuckDB tables from in-memory DataFrames (used for synthetic tests).

    Args:
        con: Open DuckDB connection.
        frames: Mapping of table name to DataFrame with the loader's column names.
    """
    for table, frame in frames.items():
        view_name = f"_frame_{table}"
        con.register(view_name, frame)
        con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM {view_name}")
        con.unregister(view_name)


def _scalar(con: duckdb.DuckDBPyConnection, sql: str) -> Any:
    """Run a query that returns one value."""
    return con.execute(sql).fetchall()[0][0]


def run_quality_checks(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Audit the loaded tables for counts, nulls, duplicate keys, orphans, and time order.

    Args:
        con: DuckDB connection that already holds the loaded tables.

    Returns:
        JSON-serialisable report. ``blocking_failures`` lists checks that make the
        data unusable; every other entry is informational and is handled in SQL.
    """
    report: dict[str, Any] = {}
    blocking: list[str] = []

    row_counts: dict[str, dict[str, Any]] = {}
    for table, expected in EXPECTED_ROW_COUNTS.items():
        actual = _scalar(con, f"SELECT count(*) FROM {table}")
        row_counts[table] = {"actual": actual, "expected": expected, "match": actual == expected}
        if actual != expected:
            blocking.append(f"row_count:{table}")
    report["row_counts"] = row_counts

    unique_customers = _scalar(con, "SELECT count(DISTINCT customer_unique_id) FROM customers")
    report["unique_customer_unique_id"] = {
        "actual": unique_customers,
        "expected": EXPECTED_UNIQUE_CUSTOMERS,
        "match": unique_customers == EXPECTED_UNIQUE_CUSTOMERS,
    }
    if unique_customers != EXPECTED_UNIQUE_CUSTOMERS:
        blocking.append("unique_customer_unique_id")

    null_counts: dict[str, dict[str, int]] = {}
    for table in RAW_FILES:
        columns = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
        expressions = ", ".join(f"count(*) - count({column})" for column in columns)
        values = con.execute(f"SELECT {expressions} FROM {table}").fetchall()[0]
        non_zero = {column: int(value) for column, value in zip(columns, values) if value}
        null_counts[table] = non_zero
    report["null_counts"] = null_counts

    duplicates: dict[str, int] = {}
    for table, keys in PRIMARY_KEYS.items():
        key_list = ", ".join(keys)
        extra_rows = _scalar(
            con,
            f"SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT {key_list} FROM {table})) "
            f"FROM {table}",
        )
        duplicates[f"{table}({key_list})"] = int(extra_rows)
        if table in BLOCKING_KEYS and extra_rows:
            blocking.append(f"duplicate_key:{table}")
    duplicates["order_reviews(review_id) alone"] = int(
        _scalar(con, "SELECT count(*) - count(DISTINCT review_id) FROM order_reviews")
    )
    report["duplicate_keys"] = duplicates
    report["orders_with_multiple_reviews"] = int(
        _scalar(
            con,
            "SELECT count(*) FROM (SELECT order_id FROM order_reviews GROUP BY order_id "
            "HAVING count(*) > 1)",
        )
    )

    without_items = con.execute(
        """
        SELECT o.order_status, count(*) AS orders
        FROM orders AS o
        LEFT JOIN (SELECT DISTINCT order_id FROM order_items) AS i USING (order_id)
        WHERE i.order_id IS NULL
        GROUP BY o.order_status
        ORDER BY orders DESC, o.order_status
        """
    ).fetchall()
    report["orders_without_items"] = {
        "total": int(sum(row[1] for row in without_items)),
        "by_status": {row[0]: int(row[1]) for row in without_items},
    }
    report["orders_without_payment"] = int(
        _scalar(
            con,
            "SELECT count(*) FROM orders AS o WHERE NOT EXISTS "
            "(SELECT 1 FROM order_payments AS p WHERE p.order_id = o.order_id)",
        )
    )

    orphan_sql = {
        "orders.customer_id not in customers": (
            "SELECT count(*) FROM orders AS o LEFT JOIN customers AS c USING (customer_id) "
            "WHERE c.customer_id IS NULL"
        ),
        "order_items.order_id not in orders": (
            "SELECT count(*) FROM order_items AS i LEFT JOIN orders AS o USING (order_id) "
            "WHERE o.order_id IS NULL"
        ),
        "order_items.product_id not in products": (
            "SELECT count(*) FROM order_items AS i LEFT JOIN products AS p USING (product_id) "
            "WHERE p.product_id IS NULL"
        ),
        "order_items.seller_id not in sellers": (
            "SELECT count(*) FROM order_items AS i LEFT JOIN sellers AS s USING (seller_id) "
            "WHERE s.seller_id IS NULL"
        ),
        "order_payments.order_id not in orders": (
            "SELECT count(*) FROM order_payments AS p LEFT JOIN orders AS o USING (order_id) "
            "WHERE o.order_id IS NULL"
        ),
        "order_reviews.order_id not in orders": (
            "SELECT count(*) FROM order_reviews AS r LEFT JOIN orders AS o USING (order_id) "
            "WHERE o.order_id IS NULL"
        ),
    }
    orphans = {name: int(_scalar(con, sql)) for name, sql in orphan_sql.items()}
    report["orphan_foreign_keys"] = orphans
    for name, value in orphans.items():
        if value and name.startswith(("orders.", "order_items.order_id")):
            blocking.append(f"orphan:{name}")

    reversed_pairs = {
        "approved_before_purchase": ("order_approved_at", "order_purchase_timestamp"),
        "carrier_before_purchase": ("order_delivered_carrier_date", "order_purchase_timestamp"),
        "carrier_before_approved": ("order_delivered_carrier_date", "order_approved_at"),
        "delivered_before_carrier": ("order_delivered_customer_date", "order_delivered_carrier_date"),
        "delivered_before_purchase": ("order_delivered_customer_date", "order_purchase_timestamp"),
    }
    report["reversed_timestamps"] = {
        name: int(_scalar(con, f"SELECT count(*) FROM orders WHERE {later} < {earlier}"))
        for name, (later, earlier) in reversed_pairs.items()
    }

    report["delivered_status_anomalies"] = {
        "delivered_without_customer_date": int(
            _scalar(
                con,
                "SELECT count(*) FROM orders WHERE order_status = 'delivered' "
                "AND order_delivered_customer_date IS NULL",
            )
        ),
        "delivered_without_approval": int(
            _scalar(
                con,
                "SELECT count(*) FROM orders WHERE order_status = 'delivered' "
                "AND order_approved_at IS NULL",
            )
        ),
        "not_delivered_but_has_customer_date": int(
            _scalar(
                con,
                "SELECT count(*) FROM orders WHERE order_status <> 'delivered' "
                "AND order_delivered_customer_date IS NOT NULL",
            )
        ),
    }

    report["products_without_category"] = int(
        _scalar(con, "SELECT count(*) FROM products WHERE product_category_name IS NULL")
    )
    report["categories_without_translation"] = [
        row[0]
        for row in con.execute(
            """
            SELECT DISTINCT p.product_category_name
            FROM products AS p
            LEFT JOIN category_translation AS t USING (product_category_name)
            WHERE p.product_category_name IS NOT NULL AND t.product_category_name IS NULL
            ORDER BY 1
            """
        ).fetchall()
    ]
    report["delivered_orders_payment_vs_items_gap_over_1_cent"] = int(
        _scalar(
            con,
            """
            WITH paid AS (
                SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id
            ), billed AS (
                SELECT order_id, sum(price + freight_value) AS billed FROM order_items GROUP BY order_id
            )
            SELECT count(*)
            FROM orders AS o
            LEFT JOIN paid USING (order_id)
            LEFT JOIN billed USING (order_id)
            WHERE o.order_status = 'delivered'
              AND abs(coalesce(paid.paid, 0) - coalesce(billed.billed, 0)) > 0.01
            """,
        )
    )

    status_rows = con.execute(
        "SELECT order_status, count(*) FROM orders GROUP BY 1 ORDER BY 2 DESC, 1"
    ).fetchall()
    report["order_status_counts"] = {row[0]: int(row[1]) for row in status_rows}
    first, last = con.execute(
        "SELECT min(order_purchase_timestamp), max(order_purchase_timestamp) FROM orders"
    ).fetchall()[0]
    report["purchase_timestamp_range"] = {"min": str(first), "max": str(last)}

    report["blocking_failures"] = blocking
    report["passed"] = not blocking
    return report


def build_database(
    raw_dir: Path = RAW_DIR, db_path: Path = DATABASE_PATH
) -> tuple[Path, dict[str, Any]]:
    """Rebuild the DuckDB file from the raw CSVs and audit it.

    Args:
        raw_dir: Folder with the raw CSV files (read only).
        db_path: Destination DuckDB file. An existing file is replaced.

    Returns:
        The database path and the quality report (including the raw file hashes).

    Raises:
        DataQualityError: If a raw file hash or a blocking quality check fails.
    """
    hashes = verify_raw_files(raw_dir)
    mismatched = [name for name, entry in hashes.items() if not entry["match"]]
    if mismatched:
        raise DataQualityError(f"Raw files differ from the recorded SHA-256: {mismatched}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    try:
        load_raw_tables(con, raw_dir)
        report = run_quality_checks(con)
    finally:
        con.close()

    report["raw_file_sha256"] = hashes
    if not report["passed"]:
        raise DataQualityError(f"Blocking quality checks failed: {report['blocking_failures']}")
    return db_path, report


def connect(db_path: Path = DATABASE_PATH, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Open the project DuckDB file.

    Args:
        db_path: DuckDB file created by :func:`build_database`.
        read_only: Open without write access (default) so analysis cannot alter tables.

    Returns:
        An open DuckDB connection.
    """
    if not db_path.exists():
        raise FileNotFoundError(f"{db_path} does not exist. Run run_analysis.py first.")
    return duckdb.connect(str(db_path), read_only=read_only)
