import unittest, tempfile
from pathlib import Path
import numpy as np
from native import DarkOCR
from archive import analyze, check_roi
from local_ocr import OCR
from test_data import load, decode, tally


class ArchiveTests(unittest.TestCase):
    def test_bad_roi(self):
        for roi in [(0, 0, 2, 2), (-1, 0, 10, 10), (0, 0, 100, 100)]:
            with self.assertRaises(ValueError):
                check_roi(roi, 40, 40)

    def test_empty(self):
        self.assertIsNone(DarkOCR().read(np.zeros((15, 21), dtype=np.uint8))["value"])

    def test_legacy_load(self):
        self.assertIsNone(OCR().read(np.zeros((15, 21), dtype=np.uint8))["value"])

    def test_native_synthetic(self):
        ocr = DarkOCR()
        pairs = []
        for r in load("synthetic_native.json"):
            a = decode(r["image"])
            hh, hw = r["half"]
            pairs.append(
                (r["expected"], ocr.read(a[25 - hh : 25 + hh + 1, 40 - hw : 40 + hw + 1])["value"])
            )
        # (correct, empty, missing, wrong)
        self.assertEqual(tally(pairs), (40, 20, 0, 0))

    def test_missing_video(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                analyze(Path(d) / "missing.mp4", [], d)


if __name__ == "__main__":
    unittest.main()
