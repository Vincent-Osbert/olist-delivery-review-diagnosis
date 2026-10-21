"""Each analysis query checked against answers derived by hand in tests/synthetic.py."""

from __future__ import annotations

import pandas as pd
import pytest

from src.metrics import diff_in_proportions_ci
from src.sql_runner import load_results
from tests.conftest import requires_raw

Results = dict[str, pd.DataFrame]


def test_decomposition_matches_hand_values(synthetic_results: Results) -> None:
    row = synthetic_results["02_review_drop_decomposition"].iloc[0]
    assert row["p0"] == pytest.approx(0.25)
    assert row["p1"] == pytest.approx(0.5)
    assert row["ro0"] == pytest.approx(14 / 3)
    assert row["total_change"] == pytest.approx(-1.0)
    assert row["mix_effect"] == pytest.approx(-0.708333, abs=1e-6)
    assert row["on_time_within_effect"] == pytest.approx(-0.104167, abs=1e-6)
    assert row["late_within_effect"] == pytest.approx(-0.1875)


def test_decomposition_parts_add_up(synthetic_results: Results) -> None:
    row = synthetic_results["02_review_drop_decomposition"].iloc[0]
    parts = row["mix_effect"] + row["on_time_within_effect"] + row["late_within_effect"]
    assert parts == pytest.approx(row["total_change"])


def test_delay_source_hand_values(synthetic_results: Results) -> None:
    src = synthetic_results["03_delay_source"].set_index("period")
    assert src.loc["baseline", "delivered_orders"] == 5
    assert src.loc["baseline", "late_rate"] == pytest.approx(0.2)
    assert src.loc["baseline", "seller_late_share_of_late"] == pytest.approx(1.0)
    assert src.loc["baseline", "median_transit_days"] == pytest.approx(6)
    assert src.loc["drop", "delivered_orders"] == 4  # canceled x1 is excluded
    assert src.loc["drop", "seller_late_rate"] == pytest.approx(0.0)
    assert src.loc["drop", "median_transit_days"] == pytest.approx(15.5)


def test_buffer_simulation_hand_values(synthetic_results: Results) -> None:
    sim = synthetic_results["05_promise_buffer_simulation"].set_index("buffer_days")
    assert sim.loc[0, "late_rate"] == pytest.approx(0.5)
    assert sim.loc[5, "late_rate"] == pytest.approx(0.25)
    assert sim.loc[5, "implied_avg_review"] == pytest.approx(3.75)
    assert sim.loc[10, "late_rate"] == pytest.approx(0.0)


def test_repeat_ignores_same_day_baskets_and_canceled_orders(synthetic_results: Results) -> None:
    rep = synthetic_results["06_repeat_after_first_order"].set_index("first_late")
    assert rep.loc[False, "customers"] == 3
    assert rep.loc[False, "repeat_customers"] == 1
    assert rep.loc[True, "customers"] == 1
    assert rep.loc[True, "repeat_customers"] == 1


def test_state_query_drops_small_states(synthetic_results: Results) -> None:
    # No synthetic state reaches 100 orders in the drop period.
    assert synthetic_results["04_state_late_rate"].empty


def test_diff_in_proportions_ci() -> None:
    diff, low, high = diff_in_proportions_ci(30, 100, 20, 100)
    assert diff == pytest.approx(0.1)
    assert low < diff < high
    assert high - diff == pytest.approx(diff - low)


@requires_raw
def test_saved_results_match_fresh_sql(real_results: Results) -> None:
    saved = load_results()
    assert set(saved) == set(real_results)
    for name, fresh in real_results.items():
        fresh = fresh.copy()
        for column in fresh.select_dtypes("datetime").columns:  # CSV stores dates as text
            fresh[column] = fresh[column].dt.strftime("%Y-%m-%d")
        pd.testing.assert_frame_equal(
            saved[name].reset_index(drop=True),
            fresh.reset_index(drop=True),
            check_dtype=False,
            check_exact=False,
            rtol=1e-9,
            obj=name,
        )


@requires_raw
def test_real_data_story_holds(real_results: Results) -> None:
    row = real_results["02_review_drop_decomposition"].iloc[0]
    assert row["mix_effect"] / row["total_change"] > 0.5
    src = real_results["03_delay_source"].set_index("period")
    assert src.loc["drop", "median_transit_days"] > src.loc["baseline", "median_transit_days"] + 2
    assert abs(src.loc["drop", "median_promised_days"] - src.loc["baseline", "median_promised_days"]) < 1
