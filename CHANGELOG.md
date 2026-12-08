# Changelog

Dates are ISO (YYYY-MM-DD).

## 2026-12-08
- Added MIT licence, output tests (`tests/test_results.py`) and a GitHub Actions workflow.
- Refactored the delivery chart into `delivery_chart.py`; `make_chart.py` rebuilds it from the saved aggregates.

## 2026-12-07
- Rebuilt delivery analysis from raw CSVs with order-level SQL views.
- Added seller queue, delivery-stage medians, monthly/category sales and the source manifest.
- Reconciled totals: 96,470 delivered orders, 6,534 late (6.8%).

## 2026-12-04
- Initial commit and project documentation.
