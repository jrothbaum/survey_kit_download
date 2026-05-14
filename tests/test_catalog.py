from __future__ import annotations

from pathlib import Path
import unittest

from survey_kit_download.catalog import load_catalog


class CatalogTest(unittest.TestCase):
    def test_hhs_tanf_catalog_has_three_caseload_files_per_year_2006_2025(self) -> None:
        records = [
            record
            for record in load_catalog(Path("catalog/hhs_tanf.json"))
            if record.get("dataset", "caseload") == "caseload"
        ]
        by_year: dict[int, list[dict]] = {}
        for record in records:
            by_year.setdefault(int(record["year"]), []).append(record)

        self.assertEqual(sorted(by_year), list(range(2006, 2026)))
        self.assertTrue(all(len(records) == 3 for records in by_year.values()))

    def test_hhs_tanf_catalog_includes_financial_and_characteristics_records(self) -> None:
        records = load_catalog(Path("catalog/hhs_tanf.json"))
        financial_years = sorted(
            int(record["year"])
            for record in records
            if record.get("dataset") == "financial"
        )
        characteristics_years = sorted(
            int(record["year"])
            for record in records
            if record.get("dataset") == "characteristics"
        )

        self.assertEqual(financial_years, list(range(2010, 2025)))
        self.assertEqual(characteristics_years, list(range(2006, 2010)))

    def test_catalog_paths_are_under_data(self) -> None:
        records = load_catalog(Path("catalog/hhs_tanf.json"))

        self.assertTrue(all(record["path"].startswith("data/") for record in records))
        self.assertTrue(all(record["source_url"].startswith("https://acf.gov/") for record in records))


if __name__ == "__main__":
    unittest.main()
