import unittest
import cv2, numpy as np
from dual_archive import DualArchiveOCR
from live import Reader
from test_data import load, decode, tally


class RecenterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = DualArchiveOCR()
        cls.rows = [r for r in load("synthetic_dark.json") if r["kind"] == "offset"]

    def test_offset_badges(self):
        results = [self.model.read(decode(r["image"])) for r in self.rows]
        counts = tally((r["expected"], res["value"]) for r, res in zip(self.rows, results))
        # (correct, empty, missing, wrong); regression snapshot on synthetic data.
        self.assertEqual(counts, (11, 0, 1, 2))
        recentered = [res for res in results if res["method"].startswith("recenter_")]
        self.assertTrue(recentered)
        for res in recentered:
            self.assertGreater(abs(res["shift_x"]) + abs(res["shift_y"]), 3)

    def test_reader_parity(self):
        reader = Reader(
            [
                dict(name="A", mode="dark", roi=(10, 10, 71, 55)),
                dict(name="B", mode="normal", roi=(75, 10, 115, 45)),
            ]
        )
        for r in self.rows:
            crop = decode(r["image"])
            a = np.zeros((80, 120, 3), np.uint8)
            a[10:55, 10:71] = cv2.cvtColor(crop, cv2.COLOR_GRAY2RGB)
            self.assertEqual(reader.read(a)[0]["value"], self.model.read(crop)["value"])


if __name__ == "__main__":
    unittest.main()
