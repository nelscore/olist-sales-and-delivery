import csv
import json
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class DeliverySummaryTests(unittest.TestCase):
    def test_delivery_counts_and_review_averages(self):
        rows = read("results/delivery_summary.csv")
        self.assertEqual(len(rows), 2)
        on_time = next(row for row in rows if row["late"] == "0")
        late = next(row for row in rows if row["late"] == "1")

        self.assertEqual(sum(int(row["delivered_orders"]) for row in rows), 96470)
        self.assertEqual(int(late["delivered_orders"]), 6534)
        self.assertEqual(int(late["reviewed_orders"]), 6381)
        self.assertEqual(int(on_time["reviewed_orders"]), 89443)
        self.assertAlmostEqual(float(late["average_review"]), 2.271823, places=6)
        self.assertAlmostEqual(float(on_time["average_review"]), 4.290589, places=6)


class SellerQueueTests(unittest.TestCase):
    def test_top_seller_and_denominators(self):
        rows = read("results/seller_delivery.csv")
        self.assertGreater(len(rows), 100)
        top = rows[0]
        self.assertEqual(top["seller_id"], "4a3ca9315b744ce9f8e9374361493884")
        self.assertEqual(int(top["delivered_orders"]), 1772)
        self.assertEqual(int(top["late_orders"]), 172)
        self.assertAlmostEqual(float(top["late_rate"]), 0.097065, places=6)
        self.assertTrue(all(int(row["late_orders"]) <= int(row["delivered_orders"]) for row in rows))


class StageAndSalesTests(unittest.TestCase):
    def test_stage_medians(self):
        rows = read("results/delivery_stages.csv")
        late = next(row for row in rows if row["late"] == "1")
        on_time = next(row for row in rows if row["late"] == "0")
        self.assertEqual(int(late["eligible_orders"]) + int(on_time["eligible_orders"]), 96470)
        self.assertEqual(int(late["usable_orders"]) + int(on_time["usable_orders"]), 96281)
        self.assertAlmostEqual(float(late["median_purchase_to_carrier_days"]), 3.50, places=2)
        self.assertAlmostEqual(float(late["median_carrier_to_customer_days"]), 26.20, places=2)

    def test_monthly_and_category_totals_reconcile(self):
        monthly = read("results/monthly_sales.csv")
        category = read("results/category_sales.csv")
        monthly_total = sum(Decimal(row["item_value_brl"]) for row in monthly)
        category_total = sum(Decimal(row["item_value_brl"]) for row in category)
        self.assertLess(abs(monthly_total - category_total), Decimal("0.01"))
        self.assertGreater(monthly_total, Decimal("13000000"))


class ManifestTests(unittest.TestCase):
    def test_source_manifest(self):
        manifest = json.loads((ROOT / "results/source_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest), 5)
        for name, record in manifest.items():
            self.assertEqual(len(record["sha256"]), 64, name)
            self.assertGreater(record["rows"], 0, name)

    def test_chart_exists(self):
        self.assertGreater((ROOT / "results/delivery.png").stat().st_size, 10_000)


if __name__ == "__main__":
    unittest.main()
