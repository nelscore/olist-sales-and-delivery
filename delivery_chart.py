"""Shared delivery chart for the Olist analysis.

Keeping the figure in one module means the full pipeline and the
chart-only refresh produce exactly the same image.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

TEAL = "#0E7C86"
RUST = "#C0563B"
INK = "#1F2937"
MUTED = "#6B7280"


def plot_delivery(delivery, out: Path) -> None:
    """Plot delivered orders and mean review score for on-time vs late orders."""
    labels = delivery.late.map({0: "On time", 1: "Late"})
    colors = [TEAL if late == 0 else RUST for late in delivery.late]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), dpi=160, layout="constrained")

    orders = axes[0].bar(labels, delivery.delivered_orders, color=colors, width=0.56, zorder=3)
    axes[0].bar_label(orders, labels=[f"{value:,.0f}" for value in delivery.delivered_orders],
                      padding=3, fontsize=10, fontweight="bold", color=INK)
    axes[0].set_title("Delivered orders", loc="left", fontsize=12, fontweight="bold", color=INK)
    axes[0].set_ylim(0, 105000)
    axes[0].yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))

    reviews = axes[1].bar(labels, delivery.average_review, color=colors, width=0.56, zorder=3)
    axes[1].bar_label(reviews, labels=[f"{value:.2f}" for value in delivery.average_review],
                      padding=3, fontsize=10, fontweight="bold", color=INK)
    axes[1].set_title("Mean review score (1–5)", loc="left", fontsize=12, fontweight="bold", color=INK)
    axes[1].set_ylim(0, 5.3)

    for ax in axes:
        ax.tick_params(colors=MUTED, labelsize=10)
        ax.grid(axis="y", color="#E5E7EB", linewidth=0.7, zorder=0)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.spines["left"].set_color("#D1D5DB")
        ax.spines["bottom"].set_color("#D1D5DB")

    fig.suptitle(
        "Late deliveries: 6.8% of orders, 2.27/5 average review",
        x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK,
    )
    fig.text(
        0.01, -0.02,
        "Source: Olist orders with both a delivery date and an estimate (n=96,470). "
        "Review averages use orders with feedback; unreviewed orders stay in the delivery count.",
        fontsize=8, color=MUTED, ha="left",
    )
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
