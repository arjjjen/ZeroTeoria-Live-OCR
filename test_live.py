import unittest, time, tempfile, threading
from pathlib import Path
from PIL import Image
import cv2, numpy as np
from live import Reader, LiveWorker, display_values
from core import Recorder
from archive import analyze

REG = [
    dict(name="Zona 1", mode="dark", roi=(0, 0, 21, 15)),
    dict(name="Zona 2", mode="normal", roi=(25, 0, 65, 35)),
]


class Tests(unittest.TestCase):
    def test_blank(self):
        rows = Reader(REG).read(Image.new("RGB", (80, 60)))
        self.assertEqual([x["value"] for x in rows], [None, None])

    def test_stale(self):
        r = {"error": None, "stamp": 10, "rows": [{"value": "10"}, {"value": "20"}]}
        self.assertEqual(display_values(r, 10.5), ("10", "20"))
        self.assertEqual(display_values(r, 12), ("—", "—"))
        r["rows"][1]["value"] = None
        self.assertEqual(display_values(r, 10.5), ("10", "—"))
        r["error"] = "bad"
        self.assertEqual(display_values(r, 10.5), ("—", "—"))

    def test_worker(self):
        w = LiveWorker(Reader(REG))
        w.start()
        w.submit(Image.new("RGB", (80, 60)), 0)
        try:
            end = time.monotonic() + 3
            r = None
            while r is None and time.monotonic() < end:
                r = w.latest()
                time.sleep(0.02)
            self.assertIsNotNone(r)
            self.assertEqual(display_values(r), ("—", "—"))
            self.assertEqual(w.errors, 0)
        finally:
            w.stop()
            w.thread.join(3)

    def test_record(self):
        with tempfile.TemporaryDirectory() as d:
            w = LiveWorker(Reader(REG))
            w.start()
            r = Recorder(
                lambda: (0, 0, 80, 60),
                d,
                grab=lambda box: Image.new("RGB", (80, 60)),
                frame_callback=w.submit,
            )
            r.start()
            self.assertTrue(r.ready.wait(4))
            time.sleep(0.65)
            r.stop()
            r.thread.join(10)
            w.stop()
            w.thread.join(3)
            self.assertFalse(r.error, r.error)
            self.assertTrue(r.path.is_file())
            self.assertGreater(w.processed, 0)
            s, _ = analyze(r.path, REG, Path(d) / "audit")
            self.assertEqual(s["proposals"], 0)
            self.assertTrue((Path(d) / "audit/audit.html").is_file())


if __name__ == "__main__":
    unittest.main()
