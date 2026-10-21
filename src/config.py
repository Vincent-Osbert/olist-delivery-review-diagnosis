"""Project-wide paths, analysis window, and expected properties of the raw data.

Every module imports its constants from here so that the SQL files, tests, and
the documentation describe the same scope.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
RAW_DIR: Path = PROJECT_ROOT / "data" / "raw"
DATABASE_PATH: Path = PROJECT_ROOT / "data" / "olist.duckdb"
SQL_DIR: Path = PROJECT_ROOT / "sql"
REPORTS_DIR: Path = PROJECT_ROOT / "reports"
RESULTS_DIR: Path = REPORTS_DIR / "results"
FIGURES_DIR: Path = REPORTS_DIR / "figures"
DATA_QUALITY_PATH: Path = REPORTS_DIR / "data_quality.json"
KEY_METRICS_PATH: Path = REPORTS_DIR / "key_metrics.json"

SOURCE_URL: str = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
DOWNLOAD_URL: str = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"

# Purchase window used by sql/00_order_facts.sql (documentation only; the SQL holds the dates).
ANALYSIS_START: date = date(2017, 1, 1)
ANALYSIS_END_EXCLUSIVE: date = date(2018, 9, 1)

# Table name in DuckDB -> raw CSV file name.
RAW_FILES: dict[str, str] = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

# SHA-256 of the files extracted from the Kaggle archive downloaded on 2026-10-21.
RAW_SHA256: dict[str, str] = {
    "olist_customers_dataset.csv": "983a422239e1712ded753b3bf9ecf47dc73f144d306029dcfa99e70a226883d2",
    "olist_geolocation_dataset.csv": "b514f6fc991b9566aeba02aa5d67e2c3630f034b60a0e05aa0d082a3b66d88d6",
    "olist_order_items_dataset.csv": "0bc4d068c4fe38cbb01bd90e8746e3c613fe7b4baef75fab7b0e329701c3e279",
    "olist_order_payments_dataset.csv": "4f713964f2815dbbaa40b9488268c55aac3627bfce5aa96cf58d1f3616de3cc0",
    "olist_order_reviews_dataset.csv": "012b61c7593e34f51fa614efdf802b9c7056ce6aae5307ddb93236e7cfc797d7",
    "olist_orders_dataset.csv": "8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf",
    "olist_products_dataset.csv": "3e6569628a17fbc75fd206ee357b59e20364b9afa90f5b6cd5b4d624c58aa9cc",
    "olist_sellers_dataset.csv": "1f643d2b950373b85735e7794b20986f528d7a000432e7c6f9bcbb44d0846a0e",
    "product_category_name_translation.csv": "a81f0d1f27b27e7293f761bc79e3ce8f348ee39c4b3ed3e49bde38f478586278",
}

# Row counts published on the Kaggle dataset page (excluding the header row).
EXPECTED_ROW_COUNTS: dict[str, int] = {
    "customers": 99_441,
    "geolocation": 1_000_163,
    "order_items": 112_650,
    "order_payments": 103_886,
    "order_reviews": 99_224,
    "orders": 99_441,
    "products": 32_951,
    "sellers": 3_095,
    "category_translation": 71,
}
EXPECTED_UNIQUE_CUSTOMERS: int = 96_096

# Creates the shared temp view ``order_facts``; runs before every analysis query.
VIEW_FILE: str = "00_order_facts.sql"

# Ordered list of analysis queries. The stem doubles as the result CSV name.
QUERY_FILES: list[str] = [
    "01_monthly_satisfaction.sql",
    "02_review_drop_decomposition.sql",
    "03_delay_source.sql",
    "04_state_late_rate.sql",
    "05_promise_buffer_simulation.sql",
    "06_repeat_after_first_order.sql",
]
