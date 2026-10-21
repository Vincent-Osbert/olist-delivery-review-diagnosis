"""Static charts for README, one per step of the diagnosis, drawn from the query results."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import MultipleLocator, PercentFormatter  # noqa: E402

from src.config import FIGURES_DIR  # noqa: E402

Results = dict[str, pd.DataFrame]

PRIMARY = "#1f4e79"
ACCENT = "#c0504d"
MUTED = "#9aa5b1"
DROP_SHADE = "#f3d9d8"

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlesize": 12,
        "font.size": 10,
    }
)


def plot_review_vs_late(results: Results) -> plt.Figure:
    """Monthly average review (line) against late delivery rate (bars)."""
    monthly = results["01_monthly_satisfaction"].copy()
    monthly["label"] = pd.to_datetime(monthly["purchase_month"]).dt.strftime("%b %y")
    x = range(len(monthly))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    drop = [i for i, m in enumerate(pd.to_datetime(monthly["purchase_month"])) if m in (pd.Timestamp("2018-02-01"), pd.Timestamp("2018-03-01"))]
    ax.axvspan(min(drop) - 0.5, max(drop) + 0.5, color=DROP_SHADE, zorder=0)
    ax.bar(x, monthly["late_rate"], color=MUTED, label="Late delivery rate (left)")
    ax.yaxis.set_major_locator(MultipleLocator(0.05))
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Orders delivered late")
    ax2 = ax.twinx()
    ax2.plot(x, monthly["avg_review"], color=ACCENT, marker="o", linewidth=2, label="Average review (right)")
    ax2.set_ylim(3.6, 4.5)
    ax2.set_ylabel("Average review (axis starts at 3.6)")
    ax2.spines["top"].set_visible(False)
    ax.set_xticks(list(x), monthly["label"], rotation=45, ha="right")
    ax.set_title("Reviews fell when late deliveries spiked (Feb-Mar 2018 shaded)")
    handles = ax.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    ax.legend(handles, [h.get_label() for h in handles], loc="upper left", frameon=False)
    fig.tight_layout()
    return fig


def plot_decomposition(results: Results) -> plt.Figure:
    """Split of the review change into mix and within-group effects."""
    row = results["02_review_drop_decomposition"].iloc[0]
    parts = {
        "More orders arrived late\n(mix)": row["mix_effect"],
        "On-time orders rated\nslightly lower": row["on_time_within_effect"],
        "Late orders rated\neven lower": row["late_within_effect"],
    }
    fig, ax = plt.subplots(figsize=(8, 3.6))
    colors = [ACCENT, MUTED, MUTED]
    bars = ax.barh(list(parts), list(parts.values()), color=colors)
    for bar, value in zip(bars, parts.values()):
        ax.text(value - 0.005, bar.get_y() + bar.get_height() / 2, f"{value:+.2f} ({value / row['total_change']:.0%})",
                va="center", ha="right", fontsize=9)
    ax.invert_yaxis()
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlim(row["mix_effect"] * 1.45, 0.02)
    ax.set_xlabel("Change in average review (points)")
    ax.set_title(f"Average review {row['avg0']:.2f} -> {row['avg1']:.2f}: what explains the {row['total_change']:+.2f}")
    fig.tight_layout()
    return fig


def plot_delay_source(results: Results) -> plt.Figure:
    """Carrier transit, promise, and seller share by period."""
    src = results["03_delay_source"].set_index("period").loc[["baseline", "drop", "recovery"]]
    labels = ["Baseline\nMay-Oct 17", "Drop\nFeb-Mar 18", "Recovery\nApr-Jul 18"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    panels = [
        ("median_transit_days", "Median carrier transit (days)", "{:.1f}"),
        ("median_promised_days", "Median promised delivery (days)", "{:.1f}"),
        ("seller_late_rate", "Orders the seller handed over late", "{:.1%}"),
    ]
    for ax, (column, title, fmt) in zip(axes, panels):
        colors = [MUTED, ACCENT, MUTED]
        bars = ax.bar(labels, src[column], color=colors)
        for bar, value in zip(bars, src[column]):
            ax.text(bar.get_x() + bar.get_width() / 2, value, fmt.format(value), ha="center", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    fig.suptitle("Transit time jumped, the promise did not move; seller delays explain at most a fifth", fontweight="bold")
    fig.tight_layout()
    return fig


def plot_states(results: Results, top_n: int = 10) -> plt.Figure:
    """Extra late orders per customer state in the drop period."""
    states = results["04_state_late_rate"].head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    colors = [ACCENT if i >= top_n - 3 else MUTED for i in range(len(states))]
    bars = ax.barh(states["customer_state"], states["extra_late_orders"], color=colors)
    for bar, (_, row) in zip(bars, states.iterrows()):
        ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
                f"late {row['base_late_rate']:.0%} -> {row['drop_late_rate']:.0%}", va="center", fontsize=9)
    ax.set_xlabel("Extra late orders vs baseline rate (Feb-Mar 2018)")
    ax.set_title(f"Three states hold {results['04_state_late_rate'].head(3)['share_of_extra_late'].sum():.0%} of the extra late orders nationwide")
    ax.set_xlim(0, states["extra_late_orders"].max() * 1.35)
    fig.tight_layout()
    return fig


def plot_buffer(results: Results) -> plt.Figure:
    """Simulated late rate and implied review for a padded promise."""
    sim = results["05_promise_buffer_simulation"]
    base_review = results["02_review_drop_decomposition"].iloc[0]["avg0"]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(sim["buffer_days"], sim["implied_avg_review"], color=ACCENT, marker="o", linewidth=2)
    ax.axhline(base_review, color=PRIMARY, linestyle="--", linewidth=1)
    ax.text(0, base_review + 0.01, f"Baseline review {base_review:.2f}", color=PRIMARY, fontsize=9)
    for _, row in sim.iloc[[0, 3, 7, 10]].iterrows():
        ax.annotate(f"{row['late_rate']:.0%} late", (row["buffer_days"], row["implied_avg_review"]),
                    textcoords="offset points", xytext=(0, -16), ha="center", fontsize=8)
    ax.set_ylim(sim["implied_avg_review"].min() - 0.06, base_review + 0.05)
    ax.set_xlabel("Days added to the promised delivery date")
    ax.set_ylabel("Implied average review")
    ax.set_title("Padding the promise alone does not get reviews back to baseline")
    fig.tight_layout()
    return fig


FIGURES: dict[str, Callable[[Results], plt.Figure]] = {
    "01_review_vs_late": plot_review_vs_late,
    "02_review_drop_decomposition": plot_decomposition,
    "03_delay_source": plot_delay_source,
    "04_state_extra_late": plot_states,
    "05_promise_buffer": plot_buffer,
}


def save_all_figures(results: Results, figures_dir: Path = FIGURES_DIR) -> list[Path]:
    """Render every figure to PNG.

    Args:
        results: Mapping of query name to DataFrame.
        figures_dir: Destination folder; old PNG files are removed first.

    Returns:
        Paths of the written PNG files.
    """
    figures_dir.mkdir(parents=True, exist_ok=True)
    for old in figures_dir.glob("*.png"):
        old.unlink()
    written: list[Path] = []
    for name, builder in FIGURES.items():
        fig = builder(results)
        path = figures_dir / f"{name}.png"
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        written.append(path)
    return written
