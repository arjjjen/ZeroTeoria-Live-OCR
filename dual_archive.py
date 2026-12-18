"""Dark-badge reader combining the low-resolution template matcher with a ridge classifier.

If the two disagree the value is discarded.
"""

from pathlib import Path
import time
import numpy as np
import cv2
from presence_ocr import ArchivedBadgeOCR, ring, feat


class DualArchiveOCR:
    def __init__(self):
        self.old = ArchivedBadgeOCR()
        with np.load(Path(__file__).with_name("ridge_offline.npz"), allow_pickle=False) as d:
            self.coef = d["coef"]
            self.intercept = d["intercept"]
            self.labels = d["labels"]
            self.threshold = float(d["threshold"])

    def _read_centered(self, gray):
        start = time.perf_counter()
        old = self.old.read(gray)
        p, g, _ = ring(gray)
        candidate = None
        gap = 0.0
        new = None
        if p >= 0.78:
            f = feat(g)
            if f is not None:
                x = f.reshape(12, 2, 50, 2).mean((1, 3)).ravel()
                scores = self.coef @ x + self.intercept
                ids = np.argsort(scores)
                candidate = str(self.labels[ids[-1]])
                gap = float(scores[ids[-1]] - scores[ids[-2]])
                if gap >= self.threshold:
                    new = candidate
        previous = old["value"]
        v = None if previous and new and previous != new else previous or new
        method = (
            "conflict"
            if previous and new and previous != new
            else "dual_agree" if previous and new else "ridge_only" if new else old["method"]
        )
        return {
            **old,
            "value": v,
            "method": method,
            "ridge_candidate": candidate,
            "ridge_margin": round(gap, 6),
            "legacy_value": previous,
            "ms": round((time.perf_counter() - start) * 1000, 3),
        }

    def read(self, gray):
        start = time.perf_counter()
        base = self._read_centered(gray)
        if base["method"] == "no_reliable_outline":
            # Badge off-center: if exactly one bright oval is found, shift it to the
            # crop center and retry with the same thresholds.
            contours, _ = cv2.findContours(
                (gray >= 100).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            shifts = []
            for c in contours:
                x, y, w, h = cv2.boundingRect(c)
                area = cv2.contourArea(c)
                if not (
                    10 <= w <= 46
                    and 10 <= h <= 37
                    and 0.8 <= w / h <= 2.1
                    and 0.57 <= area / (w * h) <= 0.88
                ):
                    continue
                if x < 1 or y < 1 or x + w >= gray.shape[1] or y + h >= gray.shape[0]:
                    continue
                dx = 30 - round(x + (w - 1) / 2)
                dy = 22 - round(y + (h - 1) / 2)
                if abs(dx) <= 3 and abs(dy) <= 3:
                    continue
                shifts.append((dx, dy))
            if len(shifts) == 1:
                dx, dy = shifts[0]
                centered = cv2.warpAffine(
                    gray, np.float32([[1, 0, dx], [0, 1, dy]]), (61, 45), flags=cv2.INTER_NEAREST
                )
                candidate = self._read_centered(centered)
                if candidate["value"] is not None:
                    base = {
                        **candidate,
                        "method": "recenter_" + candidate["method"],
                        "shift_x": dx,
                        "shift_y": dy,
                    }
        base["ms"] = round((time.perf_counter() - start) * 1000, 3)
        return base
