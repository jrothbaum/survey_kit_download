from __future__ import annotations

from pathlib import Path
import unittest

from survey_kit_download.extract import csv_dir_for_raw_path, slug, text_dir_for_raw_path


class ExtractTest(unittest.TestCase):
    def test_slug(self) -> None:
        self.assertEqual(slug("TANF Caseload FY2025"), "tanf_caseload_fy2025")

    def test_csv_dir_for_raw_path(self) -> None:
        self.assertEqual(
            csv_dir_for_raw_path(Path("data/hhs/tanf/2025/fy2025-tanf-caseload.xlsx")),
            Path("csv/hhs/tanf/2025/fy2025-tanf-caseload"),
        )

    def test_text_dir_for_raw_path(self) -> None:
        self.assertEqual(
            text_dir_for_raw_path(Path("data/hhs/tanf/characteristics/2008/characteristics2008.pdf")),
            Path("text/hhs/tanf/characteristics/2008"),
        )


if __name__ == "__main__":
    unittest.main()
