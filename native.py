"""Template matcher for dark numeric badges (legacy reader used as a fallback)."""

from pathlib import Path
import time
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent


def feature(a):
    a = np.clip((a.astype(np.float32) - 0.18) / 0.82, 0, 1)
    ys, xs = np.where(a > 0.42)
    if not len(xs):
        return None
    b = a[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    w = min(100, max(1, round(b.shape[1] / b.shape[0] * 24)))
    b = cv2.resize(b, (w, 24), interpolation=cv2.INTER_LINEAR)
    out = np.zeros((24, 100), np.float32)
    out[:, (100 - w) // 2 : (100 - w) // 2 + w] = b
    return out.ravel() / max(np.linalg.norm(out), 1e-8)


class DarkOCR:
    def __init__(self):
        with np.load(ROOT / "native_templates.npz", allow_pickle=False) as d:
            self.X = d["features"]
            self.Y = d["labels"]

    def read(self, gray):
        start = time.perf_counter()
        a = np.asarray(gray)
        h, w = a.shape
        hh = h // 2
        hw = w // 2
        best = None
        score = margin = 0.0
        value = None
        for width in dict.fromkeys((hw, min(hw, max(4, round(hh * 1.25))))):
            g = a[: 2 * hh + 1, hw - width : hw + width + 1].astype(float)
            if min(g.shape) < 3:
                continue
            yy, xx = np.indices(g.shape)
            mask = ((xx - width) / (width + 0.5)) ** 2 + ((yy - hh) / (hh + 1)) ** 2 <= 1
            peak = np.percentile(g[mask], 95)
            bg = np.percentile(g[mask], 15)
            if bg > 70 or peak - bg < 30:
                continue
            f = feature(np.where(mask, np.clip((g - bg) / (peak - bg), 0, 1), 0))
            if f is None:
                continue
            sims = np.einsum("ij,j->i", self.X, f)
            j = int(sims.argmax())
            label = str(self.Y[j])
            s = float(sims[j])
            m = s - float(sims[self.Y != label].max())
            if best is None or s > score:
                best, score, margin = label, s, m
            if s >= 0.84 and m >= 0.02:
                value, best, score, margin = label, label, s, m
                break
        return dict(
            value=value,
            candidate=best,
            similarity=round(score, 4),
            margin=round(margin, 4),
            ms=round((time.perf_counter() - start) * 1000, 3),
        )
