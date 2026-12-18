import unittest
from dual_archive import DualArchiveOCR
from test_data import load, decode, tally


class DualTests(unittest.TestCase):
    def test_synthetic_samples(self):
        model = DualArchiveOCR()
        rows = [r for r in load("synthetic_dark.json") if r["kind"] != "offset"]
        counts = tally((r["expected"], model.read(decode(r["image"]))["value"]) for r in rows)
        # (correct, empty, missing, wrong). The two wrong values come from the ridge
        # classifier on synthetic glyphs; this is a regression snapshot, not an accuracy target.
        self.assertEqual(counts, (57, 30, 1, 2))

    def test_empty_crops_stay_empty(self):
        model = DualArchiveOCR()
        for r in load("synthetic_dark.json"):
            if r["kind"] == "empty":
                self.assertIsNone(model.read(decode(r["image"]))["value"])


if __name__ == "__main__":
    unittest.main()
