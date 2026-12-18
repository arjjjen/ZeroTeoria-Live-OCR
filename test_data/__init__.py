"""Helpers for the data-driven tests.

The JSON files in this folder are synthetic (see tools/make_synthetic_samples.py).
"""

import base64, json
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent


def load(name, folder=HERE):
    return json.loads((Path(folder) / name).read_text(encoding="utf-8"))


def decode(image):
    """Decode a base64 PNG, with or without a data: URL prefix, as grayscale."""
    return cv2.imdecode(np.frombuffer(base64.b64decode(image.split(",")[-1]), np.uint8), 0)


def tally(pairs):
    """Count (expected, value) pairs as (correct, empty, missing, wrong)."""
    counts = [0, 0, 0, 0]
    for expected, value in pairs:
        if expected is None and value is None:
            counts[1] += 1
        elif value == expected:
            counts[0] += 1
        elif value is None:
            counts[2] += 1
        else:
            counts[3] += 1
    return tuple(counts)
