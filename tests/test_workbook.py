"""Offline validation of the delivered workbook. Excel COM is tested separately."""
import csv
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FIELDS = "ym state n late gmv freight paid reviewed stars".split()


class WorkbookTest(unittest.TestCase):
    def test_source_and_pivot_cache(self):
        with (ROOT / "reports/periods.csv").open(encoding="utf-8-sig") as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len(rows), 556)
        self.assertEqual(len({(r["ym"], r["state"]) for r in rows}), 556)
        with ZipFile(ROOT / "Olist-Management.xlsx") as workbook:
            self.assertIsNone(workbook.testzip())
            sheet = ET.fromstring(workbook.read("xl/worksheets/sheet3.xml"))
            definition = ET.fromstring(workbook.read("pivotCache/pivotCacheDefinition1.xml"))
            records = ET.fromstring(workbook.read("pivotCache/pivotCacheRecords1.xml"))
        source = definition.find(".//{*}worksheetSource")
        self.assertEqual((source.get("sheet"), source.get("ref")), ("Source", "B5:J561"))
        fields = definition.findall(".//{*}cacheField")
        self.assertEqual(len(fields), len(FIELDS))
        self.assertEqual(len(records), len(rows))
        cells = {c.get("r"): c.findtext("{*}v") for c in sheet.iterfind(".//{*}c")}
        for i, (row, record) in enumerate(zip(rows, records), 6):
            self.assertEqual(len(record), 9)
            for j, key in enumerate(FIELDS):
                address = f"{'BCDEFGHIJ'[j]}{i}"
                cached = record[j].get("v")
                if record[j].tag.endswith("}x"):
                    cached = fields[j].find("{*}sharedItems")[int(cached)].get("v")
                for origin, value in (("sheet", cells[address]), ("pivot", cached)):
                    message = f"{origin} {address} {key}"
                    if j < 2:
                        self.assertEqual(value, row[key], message)
                    else:
                        expected = row[key] or ("0" if key in ("paid", "stars") else None)
                        self.assertIsNotNone(expected, message)
                        self.assertAlmostEqual(float(value), float(expected), delta=1e-6, msg=message)
