"""Detection of green oval and round badges by color, read with the template OCR."""

from collections import Counter
import re
import cv2
import numpy as np

PAIR = re.compile(r"\d{1,2}/\d{1,2}\Z")


def detect_ovals(ocr, bgr):
    if bgr.ndim != 3 or bgr.shape[2] != 3:
        return
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (35, 120, 100), (90, 255, 255))
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    for x, y, w, h, area in stats[1:]:
        if not (10 <= w <= 100 and 6 <= h <= 50 and 1.15 <= w / h <= 3.5 and area >= 0.35 * w * h):
            continue
        # Crop the dark outline away; several neighbouring crops must agree.
        votes = []
        for dx in sorted({max(1, round(w * v)) for v in (0.08, 0.12, 0.16, 0.20)}):
            for dy in sorted({max(1, round(h * v)) for v in (0.16, 0.22, 0.28, 0.34)}):
                patch = gray[y + dy : y + h - dy, x + dx : x + w - dx]
                if min(patch.shape) < 3:
                    continue
                result = ocr.read(patch)
                if result["value"] is not None:
                    votes.append((result, patch))
        counts = Counter(r["value"] for r, _ in votes)
        if len(counts) != 1:
            continue
        label, count = counts.most_common(1)[0]
        if count < 2 or not PAIR.fullmatch(label):
            continue
        result, patch = max(votes, key=lambda t: t[0]["similarity"])
        yield {
            **result,
            "x": int(x + w // 2),
            "y": int(y + h // 2),
            "radius": int(max(w, h) // 2),
            "detector": "oval",
            "crop_votes": count,
        }, patch


def detect_round_green(ocr, bgr):
    """Detect small round green badges; requires agreement between several inner crops."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, (35, 120, 100), (90, 255, 255))
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    for x, y, w, h, area in stats[1:]:
        if not (9 <= w <= 52 and 9 <= h <= 52 and 0.8 <= w / h < 1.15 and area >= 0.5 * w * h):
            continue
        votes = []
        for dx in sorted({max(1, round(w * v)) for v in (0.04, 0.08, 0.12, 0.16, 0.20)}):
            for dy in sorted({max(1, round(h * v)) for v in (0.08, 0.12, 0.16, 0.22, 0.28, 0.34)}):
                patch = gray[y + dy : y + h - dy, x + dx : x + w - dx]
                if min(patch.shape) < 3:
                    continue
                result = ocr.read(patch)
                label = result["value"]
                if label is not None:
                    votes.append((result, patch))
        counts = Counter(r["value"] for r, _ in votes)
        if len(counts) != 1:
            continue
        label, count = counts.most_common(1)[0]
        if count < 2 or not label.isdecimal() or not 1 <= int(label) <= 31:
            continue
        result, patch = max(votes, key=lambda t: t[0]["similarity"])
        yield {
            **result,
            "x": int(x + w // 2),
            "y": int(y + h // 2),
            "radius": int(max(w, h) // 2),
            "detector": "round_green",
            "crop_votes": count,
        }, patch


def detect_color(ocr, bgr, circular):
    """Merge badge, oval, green and circle detections without reporting the same spot twice."""
    if bgr.ndim == 2:
        yield from circular(ocr, bgr)
        return
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    full = ocr.badges.detect(gray) if hasattr(ocr, "badges") else []
    ovals = full + [
        (r, p)
        for r, p in detect_ovals(ocr, bgr)
        if not any(
            (r["x"] - o["x"]) ** 2 + (r["y"] - o["y"]) ** 2 <= o["radius"] ** 2 for o, _ in full
        )
    ]
    # Skip a green detection if an accepted circle reading nearby disagrees.
    green = [
        (r, p)
        for r, p in detect_round_green(ocr, bgr)
        if not any(
            (r["x"] - o["x"]) ** 2 + (r["y"] - o["y"]) ** 2 <= o["radius"] ** 2 for o, _ in ovals
        )
    ]
    circle_rows = list(circular(ocr, gray))
    for r, p in green:
        near = [
            q
            for q, _ in circle_rows
            if (q["x"] - r["x"]) ** 2 + (q["y"] - r["y"]) ** 2 <= r["radius"] ** 2
            and q["value"] is not None
        ]
        if any(q["value"] != r["value"] for q in near):
            continue
        ovals.append((r, p))
    yield from ovals
    for r, patch in circle_rows:
        if any(
            (r["x"] - o["x"]) ** 2 + (r["y"] - o["y"]) ** 2 <= o["radius"] ** 2 for o, _ in ovals
        ):
            continue
        yield r, patch
