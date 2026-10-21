"""A tiny hand-built Olist-shaped dataset with answers worked out by hand.

Customers A-F, nine orders. All timestamps are midnight unless noted, so day
differences are whole numbers.

=====  ====  ==========  ========  ==========  ==========  ==========  ======  ======
order  cust  purchased   carrier   ship limit  delivered   estimated   review  notes
=====  ====  ==========  ========  ==========  ==========  ==========  ======  ======
b1     A     2017-06-01  06-03     06-05       06-08       06-20       5       on time
b2     B     2017-06-02  06-10     06-06       06-25       06-20       2       late 5d, seller late
b3     C     2017-06-03  06-04     06-06       06-10       06-25       4       10:00
c2     C     2017-06-03  06-04     06-06       06-10       06-25       -       15:00, same-day basket
b4     D     2017-06-04  06-05     06-07       06-09       06-24       5       on time
d1     A     2018-02-01  02-03     02-05       02-25       02-20       1       late 5d
d2     E     2018-02-02  02-03     02-05       02-12       02-22       4       on time
d3     F     2018-03-01  03-02     03-04       03-30       03-20       2       late 10d
d4     B     2018-03-02  03-03     03-05       03-08       03-25       5       on time
x1     D     2018-02-10  -         -           -           02-28       -       canceled
=====  ====  ==========  ========  ==========  ==========  ==========  ======  ======

Hand-derived answers
* Baseline (Jun 2017), reviewed: b1 5, b2 2 (late), b3 4, b4 5 ->
  p0 = 0.25, r_late0 = 2, r_on0 = 14/3, avg0 = 4.0.
* Drop (Feb-Mar 2018), reviewed: d1 1 (late), d2 4, d3 2 (late), d4 5 ->
  p1 = 0.5, r_late1 = 1.5, r_on1 = 4.5, avg1 = 3.0, total change -1.0.
* mix = 0.25 * ((2 - 14/3) + (1.5 - 4.5)) / 2 = -0.708333
  on_time_within = 0.625 * (4.5 - 14/3) = -0.104167
  late_within = 0.375 * (1.5 - 2) = -0.1875
* Delay source, baseline delivered b1 b2 b3 c2 b4: late 1/5, seller late 1/5,
  seller share of late 1.0, transit 5 15 6 6 4 -> median 6.
  Drop delivered d1 d2 d3 d4: late 2/4, seller late 0, transit 22 9 28 5 -> median 15.5.
* Promise buffer (drop): days vs estimate +5, -10, +10, -17.
  k=0 late 0.5; k=5 late 0.25, implied review 0.25 * 1.5 + 0.75 * 4.5 = 3.75; k=10 late 0.
* Repeat (first orders before 2017-09-01): A on time -> d1 after 245 days (repeat);
  B late -> d4 after 273 days (repeat); C on time -> c2 same day (not a repeat);
  D on time -> x1 canceled (excluded, not a repeat). E and F start in 2018 (excluded).
  On time: 3 customers, 1 repeat. Late: 1 customer, 1 repeat.
"""

from __future__ import annotations

import pandas as pd

Tables = dict[str, pd.DataFrame]

ORDER_COLUMNS = [
    "order_id",
    "customer_id",
    "order_status",
    "order_purchase_timestamp",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "order_estimated_delivery_date",
]

# order, customer, status, purchased, carrier, ship limit, delivered, estimated, review
ROWS = [
    ("b1", "cA", "delivered", "2017-06-01", "2017-06-03", "2017-06-05", "2017-06-08", "2017-06-20", 5),
    ("b2", "cB1", "delivered", "2017-06-02", "2017-06-10", "2017-06-06", "2017-06-25", "2017-06-20", 2),
    ("b3", "cC1", "delivered", "2017-06-03 10:00", "2017-06-04", "2017-06-06", "2017-06-10", "2017-06-25", 4),
    ("c2", "cC2", "delivered", "2017-06-03 15:00", "2017-06-04", "2017-06-06", "2017-06-10", "2017-06-25", None),
    ("b4", "cD1", "delivered", "2017-06-04", "2017-06-05", "2017-06-07", "2017-06-09", "2017-06-24", 5),
    ("d1", "cA2", "delivered", "2018-02-01", "2018-02-03", "2018-02-05", "2018-02-25", "2018-02-20", 1),
    ("d2", "cE", "delivered", "2018-02-02", "2018-02-03", "2018-02-05", "2018-02-12", "2018-02-22", 4),
    ("d3", "cF", "delivered", "2018-03-01", "2018-03-02", "2018-03-04", "2018-03-30", "2018-03-20", 2),
    ("d4", "cB2", "delivered", "2018-03-02", "2018-03-03", "2018-03-05", "2018-03-08", "2018-03-25", 5),
    ("x1", "cD2", "canceled", "2018-02-10", None, "2018-02-12", None, "2018-02-28", None),
]

# customer_id -> (customer_unique_id, state); Olist issues a new customer_id per order.
CUSTOMERS = {
    "cA": ("A", "SP"), "cA2": ("A", "SP"), "cB1": ("B", "RJ"), "cB2": ("B", "RJ"),
    "cC1": ("C", "RJ"), "cC2": ("C", "RJ"), "cD1": ("D", "SP"), "cD2": ("D", "SP"),
    "cE": ("E", "MG"), "cF": ("F", "SP"),
}


def _ts(value: str | None) -> pd.Timestamp:
    """Parse a timestamp string; ``None`` becomes NaT."""
    return pd.Timestamp(value) if value else pd.NaT


def _as_us(values: list) -> pd.Series:
    """Timestamps at microsecond precision (maps to DuckDB TIMESTAMP)."""
    return pd.Series([_ts(v) for v in values]).astype("datetime64[us]")


def delivery_story_tables() -> Tables:
    """Every table the loader creates, filled with the rows documented above."""
    orders = pd.DataFrame(
        {
            "order_id": [r[0] for r in ROWS],
            "customer_id": [r[1] for r in ROWS],
            "order_status": [r[2] for r in ROWS],
            "order_purchase_timestamp": _as_us([r[3] for r in ROWS]),
            "order_approved_at": _as_us([r[3] for r in ROWS]),
            "order_delivered_carrier_date": _as_us([r[4] for r in ROWS]),
            "order_delivered_customer_date": _as_us([r[6] for r in ROWS]),
            "order_estimated_delivery_date": _as_us([r[7] for r in ROWS]),
        }
    )
    items = pd.DataFrame(
        {
            "order_id": [r[0] for r in ROWS],
            "order_item_id": 1,
            "product_id": "p1",
            "seller_id": "s1",
            "shipping_limit_date": _as_us([r[5] for r in ROWS]),
            "price": 100.0,
            "freight_value": 10.0,
        }
    )
    reviewed = [r for r in ROWS if r[8] is not None]
    reviews = pd.DataFrame(
        {
            "review_id": [f"r_{r[0]}" for r in reviewed],
            "order_id": [r[0] for r in reviewed],
            "review_score": [r[8] for r in reviewed],
            "review_comment_title": pd.Series([None] * len(reviewed), dtype="string"),
            "review_comment_message": pd.Series([None] * len(reviewed), dtype="string"),
            "review_creation_date": _as_us([r[6] for r in reviewed]),
            "review_answer_timestamp": _as_us([r[6] for r in reviewed]),
        }
    )
    customers = pd.DataFrame(
        {
            "customer_id": list(CUSTOMERS),
            "customer_unique_id": [v[0] for v in CUSTOMERS.values()],
            "customer_zip_code_prefix": "01000",
            "customer_city": "sao paulo",
            "customer_state": [v[1] for v in CUSTOMERS.values()],
        }
    )
    payments = pd.DataFrame(
        {
            "order_id": [r[0] for r in ROWS],
            "payment_sequential": 1,
            "payment_type": "credit_card",
            "payment_installments": 1,
            "payment_value": 110.0,
        }
    )
    products = pd.DataFrame({"product_id": ["p1"], "product_category_name": ["pc_gamer"]})
    translation = pd.DataFrame(
        {"product_category_name": ["beleza_saude"], "product_category_name_english": ["health_beauty"]}
    )
    sellers = pd.DataFrame(
        {"seller_id": ["s1"], "seller_zip_code_prefix": ["01000"], "seller_city": ["sao paulo"], "seller_state": ["SP"]}
    )
    geolocation = pd.DataFrame(
        {
            "geolocation_zip_code_prefix": ["01000"],
            "geolocation_lat": [-23.5],
            "geolocation_lng": [-46.6],
            "geolocation_city": ["sao paulo"],
            "geolocation_state": ["SP"],
        }
    )
    return {
        "orders": orders,
        "order_items": items,
        "order_reviews": reviews,
        "customers": customers,
        "order_payments": payments,
        "products": products,
        "category_translation": translation,
        "sellers": sellers,
        "geolocation": geolocation,
    }
