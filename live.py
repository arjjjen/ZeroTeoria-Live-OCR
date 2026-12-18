"""Live OCR: Reader for the two calibrated regions and a background worker with a 1-slot queue."""

import queue, threading, time
import cv2
import numpy as np
from presence_ocr import archive_crop
from dual_archive import DualArchiveOCR
from local_ocr import OCR, valid_label
from archive import normal_read, check_roi


class Reader:
    def __init__(self, regions):
        self.regions = [dict(r) for r in regions]
        if len(self.regions) != 2 or any(r["mode"] not in ("dark", "normal") for r in self.regions):
            raise ValueError("Servono due zone valide.")
        self.dark = DualArchiveOCR() if any(r["mode"] == "dark" for r in regions) else None
        self.normal = OCR() if any(r["mode"] == "normal" for r in regions) else None

    def read(self, rgb):
        a = np.asarray(rgb)
        h, w = a.shape[:2]
        out = []
        full_bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
        for r in self.regions:
            x, y, x1, y1 = check_roi(r["roi"], w, h)
            bgr = full_bgr[y:y1, x:x1]
            row = (
                self.dark.read(archive_crop(full_bgr, (x, y, x1, y1)))
                if r["mode"] == "dark"
                else normal_read(self.normal, bgr)
            )
            if not valid_label(row["value"]):
                row["value"] = None
            out.append(dict(region=r["name"], **row))
        return out


class LiveWorker:
    def __init__(self, reader, interval=0.2):
        self.reader = reader
        self.interval = interval
        self.inbox = queue.Queue(maxsize=1)
        self.outbox = queue.Queue(maxsize=1)
        self.stop_event = threading.Event()
        self.last = -1.0
        self.thread = None
        self.submitted = 0
        self.processed = 0
        self.dropped = 0
        self.errors = 0

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def submit(self, frame, elapsed):
        if self.stop_event.is_set() or elapsed - self.last < self.interval:
            return
        self.last = elapsed
        item = (frame.copy(), elapsed, time.monotonic())
        self.submitted += 1
        try:
            self.inbox.put_nowait(item)
        except queue.Full:
            try:
                self.inbox.get_nowait()
                self.dropped += 1
            except queue.Empty:
                pass
            try:
                self.inbox.put_nowait(item)
            except queue.Full:
                self.dropped += 1

    def _run(self):
        while not self.stop_event.is_set():
            try:
                im, t, stamp = self.inbox.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                r = {
                    "time_s": round(t, 3),
                    "stamp": stamp,
                    "rows": self.reader.read(im),
                    "error": None,
                }
                self.processed += 1
            except Exception as e:
                r = {"time_s": round(t, 3), "stamp": stamp, "rows": [], "error": str(e)}
                self.errors += 1
            try:
                self.outbox.get_nowait()
            except queue.Empty:
                pass
            try:
                self.outbox.put_nowait(r)
            except queue.Full:
                pass

    def stop(self):
        self.stop_event.set()

    def latest(self):
        try:
            return self.outbox.get_nowait()
        except queue.Empty:
            return None


def display_values(result, now=None, max_age=1.0):
    if (
        result is None
        or result["error"]
        or (time.monotonic() if now is None else now) - result["stamp"] > max_age
    ):
        return ("—", "—")
    vals = [r["value"] or "—" for r in result["rows"]]
    return tuple(vals) if len(vals) == 2 else ("—", "—")
