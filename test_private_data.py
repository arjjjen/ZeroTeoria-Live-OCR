"""Regression checks on real recordings, kept outside the repository.

Set ZEROTEORIA_PRIVATE_DATA to a folder with regression.json, validation_samples.json,
evaluation_new.json and recenter_regression.json to run them; otherwise they are skipped.
"""

import os, unittest
from pathlib import Path
from native import DarkOCR
from presence_ocr import ArchivedBadgeOCR
from dual_archive import DualArchiveOCR
from test_data import load, decode, tally

FOLDER = os.environ.get("ZEROTEORIA_PRIVATE_DATA")


@unittest.skipUnless(FOLDER and Path(FOLDER).is_dir(), "ZEROTEORIA_PRIVATE_DATA not set")
class PrivateDataTests(unittest.TestCase):
    # Expected values: (correct, empty, missing, wrong)

    def test_native(self):
        ocr = DarkOCR()
        pairs = []
        for r in load("regression.json", FOLDER):
            a = decode(r["image"])
            hh, hw = r["half"]
            pairs.append(
                (r["expected"], ocr.read(a[25 - hh : 25 + hh + 1, 40 - hw : 40 + hw + 1])["value"])
            )
        correct, empty, missing, wrong = tally(pairs)
        self.assertGreaterEqual(correct, 31)
        self.assertEqual((empty, wrong), (45, 0))

    def test_presence(self):
        ocr = ArchivedBadgeOCR()
        rows = load("validation_samples.json", FOLDER)
        counts = tally((r["expected"], ocr.read(decode(r["image"]))["value"]) for r in rows)
        self.assertEqual(counts, (68, 86, 5, 0))

    def test_dual(self):
        model = DualArchiveOCR()
        for name, rows, expected in [
            ("validation_samples.json", load("validation_samples.json", FOLDER), (68, 86, 5, 0)),
            ("evaluation_new.json", load("evaluation_new.json", FOLDER)["rows"], (14, 20, 2, 0)),
            ("recenter_regression.json", load("recenter_regression.json", FOLDER), (35, 37, 4, 0)),
        ]:
            with self.subTest(name):
                counts = tally(
                    (r["expected"], model.read(decode(r["image"]))["value"]) for r in rows
                )
                self.assertEqual(counts, expected)


if __name__ == "__main__":
    unittest.main()
