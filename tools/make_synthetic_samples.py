"""Generate the synthetic test data and benchmark crops used by the repository.

Outputs (relative to the project root):
  test_data/synthetic_dark.json   61x45 dark badges, off-center badges and empty crops
  test_data/synthetic_native.json 80x50 dark badges with inner windows for native.DarkOCR
  samples/crop-*.png, samples/labels.json  light numeric crops for `local_ocr.py`

Badges are drawn with DejaVu Sans (taken from matplotlib if --font is not given).
The font file is not part of the repository. Output is deterministic for a given
seed and font file.
"""

import argparse, base64, json, random
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SCALE = 4  # draw at 4x, then downsample, to get anti-aliased edges

SINGLES = [str(n) for n in range(2, 22)]
PAIRS = [f"{n}/{n + 10}" for n in range(1, 11)]


def default_font():
    import matplotlib

    return Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf" / "DejaVuSans.ttf"


def png64(a):
    ok, b = cv2.imencode(".png", a)
    assert ok
    return base64.b64encode(b.tobytes()).decode()


class Painter:
    def __init__(self, font_path, rng):
        self.font_path = str(font_path)
        self.rng = rng
        self.fonts = {}

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = ImageFont.truetype(self.font_path, round(size * SCALE))
        return self.fonts[size]

    def canvas(self, w, h, bg):
        im = Image.new("L", (w * SCALE, h * SCALE), bg)
        d = ImageDraw.Draw(im)
        if self.rng.random() < 0.5:
            # Faint curved table line behind the badge.
            x = self.rng.uniform(0.3, 0.6) * w * SCALE
            d.arc(
                (x - 40 * SCALE, -10 * SCALE, x + 4 * SCALE, h * SCALE * 2),
                270,
                360,
                fill=min(255, bg + 60),
                width=2 * SCALE,
            )
        return im, d

    def finish(self, im, w, h, blur):
        a = np.asarray(im.resize((w, h), Image.Resampling.LANCZOS))
        return cv2.GaussianBlur(a, (0, 0), blur) if blur else a

    def dark_badge(self, label, w, h, center, radius=None, bg=None):
        r = self.rng
        bg = r.randint(105, 130) if bg is None else bg
        im, d = self.canvas(w, h, bg)
        cx, cy = ((c + 0.5) * SCALE for c in center)
        if "/" in label:
            rx, ry, fs = r.uniform(18, 20), r.uniform(11.5, 12.5), 9
        else:
            rx = ry = radius or r.uniform(14.7, 15.3)
            fs = 13 if len(label) == 1 else 12  # DejaVu digits are wider than the real ones
        d.ellipse(
            (cx - rx * SCALE, cy - ry * SCALE, cx + rx * SCALE, cy + ry * SCALE),
            fill=r.randint(10, 25),
            outline=r.randint(200, 240),
            width=int(1.6 * SCALE),
        )
        d.text((cx, cy), label, fill=r.randint(230, 250), font=self.font(fs), anchor="mm")
        return self.finish(im, w, h, r.uniform(0.45, 0.6))

    def empty(self, w, h):
        r = self.rng
        im, d = self.canvas(w, h, r.randint(100, 140))
        if r.random() < 0.5:
            # Rounded button with text, a common non-badge element near the badges.
            y = r.randint(h // 3, h // 2) * SCALE
            d.rounded_rectangle(
                (-10 * SCALE, y, (w - 8) * SCALE, y + 14 * SCALE),
                radius=7 * SCALE,
                fill=r.randint(60, 80),
            )
            d.text((4 * SCALE, y + 7 * SCALE), "TEST", fill=200, font=self.font(9), anchor="lm")
        return self.finish(im, w, h, r.uniform(0.4, 0.8))

    def light_crop(self, label, h):
        r = self.rng
        fs = h * 0.9
        w = round(self.font(fs).getlength(label) / SCALE) + 3
        im = Image.new("L", (w * SCALE, h * SCALE), r.randint(200, 220))
        ImageDraw.Draw(im).text(
            (w * SCALE / 2, h * SCALE / 2),
            label,
            fill=r.randint(15, 35),
            font=self.font(fs),
            anchor="mm",
        )
        return self.finish(im, w, h, r.uniform(0.3, 0.5))


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument(
        "--font", type=Path, help="TrueType font (default: DejaVuSans.ttf from matplotlib)"
    )
    p.add_argument("--seed", type=int, default=2026)
    args = p.parse_args()
    paint = Painter(args.font or default_font(), random.Random(args.seed))

    dark = []
    for label in SINGLES + PAIRS:
        for _ in range(2):
            dark.append(
                dict(
                    kind="centered",
                    expected=label,
                    image=png64(paint.dark_badge(label, 61, 45, (30, 22))),
                )
            )
    for _ in range(30):
        dark.append(dict(kind="empty", expected=None, image=png64(paint.empty(61, 45))))
    rng = paint.rng
    for label in SINGLES[::2] + PAIRS[::3]:
        # Dark surroundings and a shift beyond the 3 px tolerance: the case handled
        # by the recentering step in dual_archive.py.
        dx, dy = rng.choice((-6, -5, 5, 6)), rng.choice((-4, 0, 4))
        image = paint.dark_badge(label, 61, 45, (30 + dx, 22 + dy), bg=rng.randint(10, 30))
        dark.append(dict(kind="offset", expected=label, shift=[dx, dy], image=png64(image)))

    native = []
    for label in SINGLES:
        for half in ([9, 13], [7, 10]):
            native.append(
                dict(
                    expected=label,
                    half=half,
                    image=png64(paint.dark_badge(label, 80, 50, (40, 25), radius=15)),
                )
            )
    for _ in range(20):
        native.append(
            dict(
                expected=None,
                half=rng.choice(([9, 13], [7, 10], [5, 10])),
                image=png64(paint.empty(80, 50)),
            )
        )

    out = ROOT / "test_data"
    out.mkdir(exist_ok=True)
    (out / "synthetic_dark.json").write_text(json.dumps(dark, indent=1), encoding="utf-8")
    (out / "synthetic_native.json").write_text(json.dumps(native, indent=1), encoding="utf-8")

    samples = ROOT / "samples"
    for old in samples.glob("crop-*.png"):
        old.unlink()
    labels = []
    for i, (label, h) in enumerate(
        [(l, h) for h in (14, 10) for l in ("4", "9", "13", "17", "19", "20", "8/18", "5/15")], 1
    ):
        name = f"crop-{i:02d}.png"
        cv2.imwrite(str(samples / name), paint.light_crop(label, h))
        labels.append(dict(file=name, expected=label, source="synthetic"))
    (samples / "labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
    print(f"dark: {len(dark)} native: {len(native)} light crops: {len(labels)}")


if __name__ == "__main__":
    main()
