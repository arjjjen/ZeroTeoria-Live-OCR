import unittest
import numpy as np
from presence_ocr import ArchivedBadgeOCR, archive_crop
from test_data import load, decode, tally


class PresenceTest(unittest.TestCase):
    def test_padding(self):
        a = np.zeros((80, 80, 3), np.uint8)
        for roi in [(0, 0, 8, 8), (72, 72, 80, 80), (20, 20, 40, 40)]:
            self.assertEqual(archive_crop(a, roi).shape, (45, 61))

    def test_blank(self):
        self.assertIsNone(ArchivedBadgeOCR().read(np.zeros((45, 61), np.uint8))["value"])

    def test_synthetic_samples(self):
        ocr = ArchivedBadgeOCR()
        rows = [r for r in load("synthetic_dark.json") if r["kind"] != "offset"]
        counts = tally((r["expected"], ocr.read(decode(r["image"]))["value"]) for r in rows)
        # (correct, empty, missing, wrong)
        self.assertEqual(counts, (57, 30, 3, 0))


if __name__ == "__main__":
    unittest.main()
