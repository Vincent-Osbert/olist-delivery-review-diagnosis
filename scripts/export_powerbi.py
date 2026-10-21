"""Export the order-level view and a state lookup as CSV files for the Power BI dashboard.

Usage (from the project root, after run_analysis.py):
    py scripts/export_powerbi.py
Writes data/powerbi/order_facts.csv and data/powerbi/states.csv.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import DATABASE_PATH, PROJECT_ROOT, SQL_DIR, VIEW_FILE  # noqa: E402
from src.database import connect  # noqa: E402
from src.sql_runner import read_query  # noqa: E402

OUT_DIR = PROJECT_ROOT / "data" / "powerbi"

STATES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapa", "BA": "Bahia", "CE": "Ceara",
    "DF": "Distrito Federal", "ES": "Espirito Santo", "GO": "Goias", "MA": "Maranhao", "MG": "Minas Gerais",
    "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Para", "PB": "Paraiba", "PE": "Pernambuco",
    "PI": "Piaui", "PR": "Parana", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondonia",
    "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "Sao Paulo",
    "TO": "Tocantins",
}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = connect(DATABASE_PATH)
    try:
        con.execute(read_query(VIEW_FILE, SQL_DIR))
        facts = con.execute(
            """
            SELECT order_id, customer_state, CAST(purchased_at AS DATE) AS purchase_date, purchase_month,
                   period, CAST(is_late AS INTEGER) AS is_late, CAST(seller_late AS INTEGER) AS seller_late,
                   round(promised_days, 2) AS promised_days, round(transit_days, 2) AS transit_days,
                   round(days_vs_estimate, 2) AS days_vs_estimate, review_score
            FROM order_facts
            ORDER BY purchased_at
            """
        ).df()
    finally:
        con.close()
    facts.to_csv(OUT_DIR / "order_facts.csv", index=False)
    lookup = [{"customer_state": k, "state_name": f"{v}, Brazil"} for k, v in STATES.items()]
    import pandas as pd

    pd.DataFrame(lookup).to_csv(OUT_DIR / "states.csv", index=False)
    print(f"{len(facts):,} orders -> {OUT_DIR / 'order_facts.csv'}")


if __name__ == "__main__":
    main()
