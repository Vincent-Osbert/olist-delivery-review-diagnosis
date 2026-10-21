"""Derive the headline numbers in README from the saved query results.

Every metric records its definition and the CSV it comes from, so a reader can
recompute it from ``reports/results/`` without running SQL.
"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

Results = dict[str, pd.DataFrame]


def _source(name: str) -> str:
    """Relative path of a result CSV."""
    return f"reports/results/{name}.csv"


def _metric(value: Any, unit: str, definition: str, source: str) -> dict[str, Any]:
    """Bundle one metric with its unit, definition, and source file."""
    if isinstance(value, float):
        value = round(value, 6)
    return {"value": value, "unit": unit, "definition": definition, "source": source}


def diff_in_proportions_ci(x1: int, n1: int, x2: int, n2: int, z: float = 1.96) -> tuple[float, float, float]:
    """Difference p1 - p2 with a normal-approximation 95% confidence interval.

    Args:
        x1, n1: Successes and trials of the first group.
        x2, n2: Successes and trials of the second group.
        z: Critical value (1.96 for 95%).

    Returns:
        (difference, lower bound, upper bound).
    """
    p1, p2 = x1 / n1, x2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p1 - p2
    return diff, diff - z * se, diff + z * se


def compute_key_metrics(results: Results) -> dict[str, Any]:
    """Collect the numbers quoted in README, each with its definition and source.

    Args:
        results: Mapping of query name to DataFrame (see ``src.sql_runner``).

    Returns:
        JSON-serialisable mapping with a ``metrics`` dictionary.
    """
    monthly = results["01_monthly_satisfaction"]
    decomposition = results["02_review_drop_decomposition"].iloc[0]
    source = results["03_delay_source"].set_index("period")
    states = results["04_state_late_rate"]
    buffers = results["05_promise_buffer_simulation"].set_index("buffer_days")
    repeat = results["06_repeat_after_first_order"].set_index("first_late")

    worst = monthly.loc[monthly["avg_review"].idxmin()]
    total = float(decomposition["total_change"])
    top3 = states.head(3)
    on_time, late = repeat.loc[False], repeat.loc[True]
    diff, low, high = diff_in_proportions_ci(
        int(on_time["repeat_customers"]), int(on_time["customers"]),
        int(late["repeat_customers"]), int(late["customers"]),
    )

    m: dict[str, Any] = {}
    s1, s2, s3, s4, s5, s6 = (_source(n) for n in (
        "01_monthly_satisfaction", "02_review_drop_decomposition", "03_delay_source",
        "04_state_late_rate", "05_promise_buffer_simulation", "06_repeat_after_first_order",
    ))
    m["worst_month"] = _metric(str(worst["purchase_month"])[:7], "month", "Purchase month with the lowest average review", s1)
    m["worst_month_avg_review"] = _metric(float(worst["avg_review"]), "score 1-5", "Average review in the worst month", s1)
    m["worst_month_late_rate"] = _metric(float(worst["late_rate"]), "ratio", "Late delivery rate in the worst month", s1)
    m["baseline_avg_review"] = _metric(float(decomposition["avg0"]), "score 1-5", "Average review, May-Oct 2017 purchases", s2)
    m["drop_avg_review"] = _metric(float(decomposition["avg1"]), "score 1-5", "Average review, Feb-Mar 2018 purchases", s2)
    m["review_change"] = _metric(total, "score points", "Drop average review minus baseline average review", s2)
    for name in ("mix_effect", "on_time_within_effect", "late_within_effect"):
        m[f"{name}_share"] = _metric(float(decomposition[name]) / total, "ratio", f"{name} / total review change", s2)
    m["review_on_time_baseline"] = _metric(float(decomposition["ro0"]), "score 1-5", "Average review of on-time orders, baseline", s2)
    m["review_late_drop"] = _metric(float(decomposition["rl1"]), "score 1-5", "Average review of late orders, Feb-Mar 2018", s2)
    m["review_late_baseline"] = _metric(float(decomposition["rl0"]), "score 1-5", "Average review of late orders, baseline", s2)
    m["review_on_time_drop"] = _metric(float(decomposition["ro1"]), "score 1-5", "Average review of on-time orders, Feb-Mar 2018", s2)
    gap = monthly["avg_review_on_time"] - monthly["avg_review_late"]
    m["monthly_review_gap_min"] = _metric(float(gap.min()), "score points", "Smallest monthly gap: on-time minus late average review", s1)
    m["monthly_review_gap_max"] = _metric(float(gap.max()), "score points", "Largest monthly gap: on-time minus late average review", s1)
    m["months_late_rated_lower"] = _metric(int((gap > 0).sum()), "months", "Months where late orders have a lower average review", s1)
    nov = monthly.loc[monthly["purchase_month"].astype(str).str.startswith("2017-11")].iloc[0]
    m["nov_2017_seller_late_rate"] = _metric(float(nov["seller_late_rate"]), "ratio", "Seller late-handover rate, Nov 2017 purchases", s1)
    for period in ("baseline", "drop", "recovery"):
        row = source.loc[period]
        m[f"{period}_late_rate"] = _metric(float(row["late_rate"]), "ratio", f"Late delivery rate, {period} period", s3)
        m[f"{period}_median_transit_days"] = _metric(float(row["median_transit_days"]), "days", f"Median carrier transit, {period}", s3)
        m[f"{period}_median_promised_days"] = _metric(float(row["median_promised_days"]), "days", f"Median promised delivery time, {period}", s3)
        m[f"{period}_seller_late_rate"] = _metric(float(row["seller_late_rate"]), "ratio", f"Orders handed to the carrier after the seller's limit, {period}", s3)
        m[f"{period}_p90_transit_days"] = _metric(float(row["p90_transit_days"]), "days", f"90th percentile carrier transit, {period}", s3)
        m[f"{period}_median_days_late"] = _metric(float(row["median_days_late"]), "days", f"Median days late among late orders, {period}", s3)
        m[f"{period}_seller_late_share_of_late"] = _metric(
            float(row["seller_late_share_of_late"]), "ratio", f"Late orders where the seller missed the handover limit, {period}", s3)
    seller_rise = float(source.loc["drop", "seller_late_rate"] - source.loc["baseline", "seller_late_rate"])
    late_rise = float(source.loc["drop", "late_rate"] - source.loc["baseline", "late_rate"])
    m["seller_rise_max_share_of_late_rise"] = _metric(seller_rise / late_rise, "ratio",
        "Upper bound: rise in seller late-handover rate / rise in late rate (if every extra seller delay became a late order)", s3)
    m["top3_states"] = _metric(", ".join(top3["customer_state"]), "states", "States with the most extra late orders", s4)
    m["top3_states_share_of_extra_late"] = _metric(float(top3["share_of_extra_late"].sum()), "ratio",
                                                   "Share of extra late orders (net, all states) in the top 3 states", s4)
    m["rj_late_rate_drop"] = _metric(float(states.set_index("customer_state").loc["RJ", "drop_late_rate"]), "ratio",
                                     "Late rate for Rio de Janeiro customers, Feb-Mar 2018", s4)
    rj = states.set_index("customer_state").loc["RJ"]
    m["rj_share_of_extra_late"] = _metric(float(rj["share_of_extra_late"]), "ratio", "Rio de Janeiro share of extra late orders (all states)", s4)
    m["rj_median_transit_baseline"] = _metric(float(rj["base_median_transit"]), "days", "Median transit to RJ, baseline", s4)
    m["rj_median_transit_drop"] = _metric(float(rj["drop_median_transit"]), "days", "Median transit to RJ, Feb-Mar 2018", s4)
    m["rj_late_rate_baseline"] = _metric(float(states.set_index("customer_state").loc["RJ", "base_late_rate"]), "ratio",
                                         "Late rate for Rio de Janeiro customers, baseline", s4)
    for k in (3, 7):
        m[f"buffer_{k}d_late_rate"] = _metric(float(buffers.loc[k, "late_rate"]), "ratio", f"Simulated late rate with a {k}-day promise buffer", s5)
        m[f"buffer_{k}d_implied_review"] = _metric(float(buffers.loc[k, "implied_avg_review"]), "score 1-5",
                                                   f"Implied average review with a {k}-day buffer", s5)
    m["repeat_rate_first_on_time"] = _metric(float(on_time["repeat_rate"]), "ratio", "365-day repeat rate after an on-time first order", s6)
    m["repeat_rate_first_late"] = _metric(float(late["repeat_rate"]), "ratio", "365-day repeat rate after a late first order", s6)
    m["repeat_first_late_customers"] = _metric(int(late["customers"]), "customers", "Cohort customers whose first order was late", s6)
    m["repeat_rate_diff"] = _metric(diff, "ratio", "On-time minus late repeat rate", s6)
    m["repeat_rate_diff_ci95_low"] = _metric(low, "ratio", "Lower bound, normal-approximation 95% CI", s6)
    m["repeat_rate_diff_ci95_high"] = _metric(high, "ratio", "Upper bound, normal-approximation 95% CI", s6)
    return {"metrics": m}
