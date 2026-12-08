"""Regenerate the published delivery chart from the saved aggregates.

Run from the repository root:

    python make_chart.py
"""
from pathlib import Path

import pandas as pd

from delivery_chart import plot_delivery

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def main() -> None:
    delivery = pd.read_csv(RESULTS / "delivery_summary.csv")
    assert len(delivery) == 2
    assert delivery.delivered_orders.sum() == 96470
    plot_delivery(delivery, RESULTS / "delivery.png")
    print("Saved results/delivery.png")


if __name__ == "__main__":
    main()
