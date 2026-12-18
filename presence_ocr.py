"""Dark-badge reader on a 61x45 crop: locate the elliptical outline, then match templates.

Scores are similarities, not probabilities.
"""

import functools, time
from pathlib import Path
import cv2, numpy as np
from native import DarkOCR, feature


@functools.lru_cache(None)
def coords():
    angles = np.arange(40) * 2 * np.pi / 40
    # Candidate ellipses (center, radii) near the center of a 61x45 crop.
    params = np.array(
        [
            (x, y, rx, ry)
            for x in range(27, 34)
            for y in range(19, 26)
            for ry in range(6, 19)
            for rx in range(6, 23)
            if 0.8 <= rx / ry <= 2.1
        ],
        np.float32,
    )
    x, y, rx, ry = params.T

    def xy(s):
        return (
            (x[:, None] + s * rx[:, None] * np.cos(angles)).astype(np.float32),
            (y[:, None] + s * ry[:, None] * np.sin(angles)).astype(np.float32),
        )

    return params, [xy(s) for s in [0.62, 0.78, 0.92, 1.0, 1.08]]


def ring(a):
    if a.shape != (45, 61):
        raise ValueError("Il ritaglio deve misurare 61 × 45 pixel.")
    p, xy = coords()
    vals = [cv2.remap(a.astype(np.float32), x, y, cv2.INTER_LINEAR) for x, y in xy]
    inside = np.minimum(vals[0], vals[1])
    outer = np.maximum.reduce(vals[2:])
    delta = outer - inside
    # Bright outline and dark interior must be present in most directions.
    valid = (outer >= 75) & (inside < 85) & (delta >= 25)
    score = valid.mean(1) * 0.7 + np.clip(delta / 110, 0, 1).mean(1) * 0.3
    idx = int(score.argmax())
    s = float(score[idx])
    x, y, rx, ry = p[idx]
    x, y, rx, ry = map(int, (x, y, rx, ry))
    g = a[
        y - round(ry * 0.63) : y + round(ry * 0.63) + 1,
        x - round(rx * 0.75) : x + round(rx * 0.75) + 1,
    ]
    return s, g, (x, y, rx, ry)


def feat(g):
    h, w = g.shape
    yy, xx = np.indices(g.shape)
    m = ((xx - (w - 1) / 2) / (w * 0.48)) ** 2 + ((yy - (h - 1) / 2) / (h * 0.45)) ** 2 <= 1
    a = g.astype(np.float32)
    bg = np.percentile(a[m], 15)
    pk = np.percentile(a[m], 95)
    if pk - bg < 25:
        return None
    return feature(np.where(m, np.clip((a - bg) / (pk - bg), 0, 1), 0))


class ArchivedBadgeOCR:
    def __init__(self):
        self.legacy = DarkOCR()
        with np.load(Path(__file__).with_name("lowres.npz"), allow_pickle=False) as d:
            self.X = d["features"]
            self.Y = d["labels"]

    def read(self, gray):
        start = time.perf_counter()
        presence, g, geom = ring(gray)
        v = candidate = None
        sim = margin = 0.0
        method = "no_reliable_outline"
        if presence >= 0.78:
            f = feat(g)
            if f is not None:
                sims = np.einsum("ij,j->i", self.X, f)
                j = int(sims.argmax())
                candidate = str(self.Y[j])
                sim = float(sims[j])
                margin = sim - float(sims[self.Y != candidate].max())
                method = "low_resolution"
                if sim >= 0.85 and margin >= 0.015:
                    v = candidate
                elif "/" in candidate:
                    old = self.legacy.read(g)
                    if old["value"] == candidate:
                        v = candidate
                        method = "agree_legacy"
                        sim = old["similarity"]
                        margin = old["margin"]
        return dict(
            value=v,
            candidate=candidate,
            similarity=round(sim, 4),
            margin=round(margin, 4),
            ms=round((time.perf_counter() - start) * 1000, 3),
            presence=round(presence, 4),
            method=method,
        )


def archive_crop(frame, roi):
    """Return a 61x45 grayscale crop centered on the ROI, zero-padded at frame edges."""
    x, y, x1, y1 = roi
    cx = (x + x1) // 2
    cy = (y + y1) // 2
    h, w = frame.shape[:2]
    left = cx - 30
    top = cy - 22
    right = cx + 31
    bottom = cy + 23
    a = frame[max(0, top) : min(h, bottom), max(0, left) : min(w, right)]
    a = cv2.copyMakeBorder(
        a,
        max(0, -top),
        max(0, bottom - h),
        max(0, -left),
        max(0, right - w),
        cv2.BORDER_CONSTANT,
        value=(0, 0, 0),
    )
    return cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
