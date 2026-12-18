"""Template matching of complete soft-total badges (e.g. 1/11) against reference crops.

Scores are normalized cross-correlation values, not probabilities.
"""

from pathlib import Path
import time
import cv2
import numpy as np

SAMPLES = Path(__file__).with_name("samples")
REFERENCES = (
    ("1/11", "badge-1-11-dark.png"),
    ("1/11", "badge-1-11-light.png"),
    ("10/20", "badge-10-20-light.png"),
    ("1/11", "badge-1-11-dark-large.png"),
)
SCALES = (0.8, 0.9, 1.0, 1.1, 1.2, 1.35)
THRESHOLD = 0.91


def load_refs():
    refs = []
    for label, name in REFERENCES:
        a = cv2.imread(str(SAMPLES / name), cv2.IMREAD_GRAYSCALE)
        if a is None:
            raise FileNotFoundError(name)
        for scale in SCALES:
            b = cv2.resize(
                a,
                (round(a.shape[1] * scale), round(a.shape[0] * scale)),
                interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC,
            )
            refs.append((label, b))
    return refs


class BadgeOCR:
    def __init__(self):
        self.refs = load_refs()

    def detect(self, gray):
        start = time.perf_counter()
        found = []
        for label, ref in self.refs:
            h, w = ref.shape
            if gray.shape[0] < h or gray.shape[1] < w:
                continue
            sim = cv2.matchTemplate(gray, ref, cv2.TM_CCOEFF_NORMED)
            for _ in range(8):
                _, s, _, (x, y) = cv2.minMaxLoc(sim)
                if s < THRESHOLD:
                    break
                found.append((float(s), label, x, y, w, h))
                sim[max(0, y - h // 2) : y + h // 2 + 1, max(0, x - w // 2) : x + w // 2 + 1] = -1
        kept = []
        for s, label, x, y, w, h in sorted(found, reverse=True):
            cx = x + w // 2
            cy = y + h // 2
            if any(
                abs(cx - r["x"]) <= max(w, r["radius"] * 2) // 2
                and abs(cy - r["y"]) <= max(h, r["radius"])
                for r, _ in kept
            ):
                continue
            r = {
                "value": label,
                "candidate": label,
                "similarity": round(s, 4),
                "margin": None,
                "ms": round((time.perf_counter() - start) * 1000, 3),
                "x": cx,
                "y": cy,
                "radius": max(w, h) // 2,
                "detector": "full_badge",
            }
            kept.append((r, gray[y : y + h, x : x + w]))
        return kept
