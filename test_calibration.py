import unittest
from calibration import Placement


class PlacementTests(unittest.TestCase):
    def test_initial(self):
        p = Placement(1920, 1080)
        self.assertFalse(p.ready())
        self.assertEqual([(r.width, r.height) for r in p.regions], [(61, 45), (48, 36)])

    def test_two_manual_regions(self):
        p = Placement(1920, 1080)
        p.place(250, 300)
        p.active = 1
        p.place(600, 800)
        self.assertTrue(p.ready())
        r = p.data()
        self.assertEqual([x["name"] for x in r], ["DEALER", "TU"])
        self.assertEqual([x["mode"] for x in r], ["dark", "normal"])
        self.assertEqual(r[1]["roi"], (576, 782, 624, 818))

    def test_minimum_and_edges(self):
        p = Placement(100, 80)
        p.active = 1
        for _ in range(50):
            p.regions[1].resize(-1, p.w, p.h)
        p.place(99, 79)
        r = p.regions[1].bounds(p.w, p.h)
        self.assertEqual(r, (70, 56, 100, 80))

    def test_no_overlap(self):
        p = Placement(1920, 1080)
        p.place(100, 100)
        p.active = 1
        p.place(100, 100)
        self.assertFalse(p.ready())
        p.place(200, 200)
        self.assertTrue(p.ready())
        p.reset()
        self.assertFalse(p.ready())

    def test_fixed_dark(self):
        p = Placement(1920, 1080)
        r = p.regions[0]
        r.resize(5, p.w, p.h)
        r.resize(-5, p.w, p.h)
        self.assertEqual((r.width, r.height), (61, 45))

    def test_move_retains_size(self):
        p = Placement(1920, 1080)
        p.place(10, 10)
        p.place(300, 300)
        self.assertEqual((p.regions[0].width, p.regions[0].height), (61, 45))


if __name__ == "__main__":
    unittest.main()
