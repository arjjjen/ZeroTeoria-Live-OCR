import unittest
import cv2, numpy as np
from live import Reader
from dual_archive import DualArchiveOCR
from test_data import load, decode


class Parity(unittest.TestCase):
    def test_archived_and_live_dark_same(self):
        reader = Reader(
            [
                dict(name="A", mode="dark", roi=(10, 10, 71, 55)),
                dict(name="B", mode="normal", roi=(75, 10, 115, 45)),
            ]
        )
        archived = DualArchiveOCR()
        for row in load("synthetic_dark.json")[::5]:
            a = decode(row["image"])
            canvas = np.zeros((80, 120, 3), np.uint8)
            canvas[10:55, 10:71] = cv2.cvtColor(a, cv2.COLOR_GRAY2RGB)
            self.assertEqual(reader.read(canvas)[0]["value"], archived.read(a)["value"])


if __name__ == "__main__":
    unittest.main()
