"""Template-based OCR for light numeric badges, plus a benchmark/gallery CLI."""

import argparse, csv, html, json, os, time, base64
from pathlib import Path
import cv2
import numpy as np
from oval_ocr import detect_color
from badge_ocr import BadgeOCR
from core import output_root

ROOT = Path(__file__).resolve().parent
H, W = 24, 84


def feature(a):
    a = a.astype(np.float32)
    if a.ndim != 2 or min(a.shape) < 3:
        return None
    lo, hi = np.percentile(a, [8, 92])
    if hi - lo < 15:
        return None
    a = np.clip((a - lo) / (hi - lo), 0, 1)
    edge = np.r_[a[0], a[-1], a[:, 0], a[:, -1]]
    if np.median(edge) > 0.5:
        a = 1 - a
    a = cv2.resize(a, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC).clip(0, 1)
    m = (a > 0.50).astype("uint8")
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return None
    good = [i for i in range(1, n) if st[i, 4] >= max(5, st[1:, 4].max() * 0.10)]
    yy, xx = np.where(np.isin(l, good))
    if not len(xx):
        return None
    b = a[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
    b = np.where(b > 0.13, b, 0)
    width = min(W, max(1, round(b.shape[1] / b.shape[0] * H)))
    b = cv2.resize(b, (width, H), interpolation=cv2.INTER_AREA)
    out = np.zeros((H, W), np.float32)
    out[:, (W - width) // 2 : (W - width) // 2 + width] = b
    return out.ravel() / max(np.linalg.norm(out), 1e-5)


class OCR:
    def __init__(self):
        with np.load(ROOT / "templates.npz", allow_pickle=False) as d:
            self.X = d["features"]
            self.Y = d["labels"]
        self.badges = BadgeOCR()

    def read(self, im):
        t0 = time.perf_counter()
        v = feature(im)
        if v is None:
            return {
                "value": None,
                "candidate": None,
                "similarity": 0,
                "margin": 0,
                "ms": (time.perf_counter() - t0) * 1000,
            }
        # Cosine similarity against normalized templates; not a probability.
        sims = np.einsum("ij,j->i", self.X, v, optimize=False)
        i = int(np.argmax(sims))
        s = float(sims[i])
        label = str(self.Y[i])
        other = float(np.max(sims[self.Y != label]))
        margin = s - other
        return {
            "value": label if s >= 0.88 and margin >= 0.006 else None,
            "candidate": label,
            "similarity": round(s, 4),
            "margin": round(margin, 4),
            "ms": round((time.perf_counter() - t0) * 1000, 3),
        }


def load(p):
    a = cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    if a is None:
        raise ValueError(f"Immagine non leggibile: {p}")
    return a


def picture(a):
    a = cv2.resize(a, None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST)
    ok, b = cv2.imencode(".png", a)
    return "data:image/png;base64," + base64.b64encode(b.tobytes()).decode() if ok else ""


def report(out, rows, title, summary):
    out.mkdir(parents=True, exist_ok=True)
    data = [{k: v for k, v in r.items() if k != "image"} for r in rows]
    (out / "results.json").write_text(
        json.dumps({"summary": summary, "results": data}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    with (out / "results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = list(dict.fromkeys(k for r in data for k in r)) or ["file"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    body = []
    for r in rows:
        if "expected" not in r and r["value"] is None:
            continue
        body.append(
            "<tr><td>"
            + html.escape(str(r["file"]))
            + '</td><td><img src="'
            + r["image"]
            + '"></td><td>'
            + html.escape(str(r.get("expected", "—")))
            + "</td><td>"
            + html.escape(str(r["value"] or "INCERTO"))
            + "</td><td>"
            + html.escape(str(r["candidate"] or "—"))
            + "</td><td>"
            + str(r["similarity"])
            + "</td><td>"
            + str(r["ms"])
            + "</td></tr>"
        )
    page = """<!doctype html><meta charset="utf-8"><title>Zero Teoria / OCR locale</title><style>body{font:16px system-ui;background:#f5f3ee;color:#111;max-width:1100px;margin:32px auto;padding:16px}h1{border-left:6px solid #c50000;padding-left:14px}table{border-collapse:collapse;background:white;width:100%}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}img{max-width:200px;image-rendering:pixelated}pre{white-space:pre-wrap}</style>"""
    page += (
        "<h1>"
        + html.escape(title)
        + "</h1><p>Solo immagini archiviate. Le similarità non sono probabilità. I candidati automatici possono essere elementi grafici non numerici. Nessuna lettura è certificata. Il riepilogo HTML mostra solo le proposte accettate dal filtro; JSON e CSV conservano tutti i candidati.</p><pre>"
        + html.escape(json.dumps(summary, ensure_ascii=False, indent=2))
        + "</pre><table><thead><tr><th>File</th><th>Ritaglio</th><th>Riferimento</th><th>Lettura</th><th>Candidato grezzo</th><th>Similarità</th><th>ms</th></tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table>"
    )
    (out / "audit.html").write_text(page, encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Report:", out / "audit.html")


def benchmark(ocr, out):
    meta = json.loads((ROOT / "samples" / "labels.json").read_text(encoding="utf-8"))
    rows = []
    for m in meta:
        a = load(ROOT / "samples" / m["file"])
        r = ocr.read(a)
        rows.append({"file": m["file"], "expected": m["expected"], **r, "image": picture(a)})
    correct = sum(r["value"] == r["expected"] for r in rows)
    uncertain = sum(r["value"] is None for r in rows)
    summary = {
        "samples": len(rows),
        "correct": correct,
        "incorrect": len(rows) - correct - uncertain,
        "uncertain": uncertain,
        "raw_correct": sum(r["candidate"] == r["expected"] for r in rows),
        "median_ms_per_crop": round(float(np.median([r["ms"] for r in rows])), 3),
        "note": "Ritagli manuali da tre immagini, due molto simili. Soglie esplorative, non validazione indipendente.",
    }
    report(out, rows, "ZERO TEORIA / TEST OCR LOCALE", summary)


def valid_label(value):
    """Reject implausible scoreboard proposals without changing raw classifier output."""
    if not isinstance(value, str):
        return False
    try:
        parts = [int(v) for v in value.split("/")]
    except ValueError:
        return False
    if len(parts) == 1:
        return 1 <= parts[0] <= 31
    return len(parts) == 2 and 1 <= parts[0] <= 11 and parts[1] - parts[0] == 10


def ring_centers(a):
    """Find closed, nearly round outlines, independent of overall crop height."""
    for threshold in (75, 100, 150):
        _, mask = cv2.threshold(a, threshold, 255, cv2.THRESH_BINARY)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        if hierarchy is None:
            continue
        for i, c in enumerate(contours):
            child = hierarchy[0, i, 2]
            if child < 0:
                continue
            x, y, w, h = cv2.boundingRect(c)
            if not (9 <= w <= 52 and 9 <= h <= 52 and 0.8 <= w / h <= 1.25):
                continue
            area = cv2.contourArea(c)
            inside = cv2.contourArea(contours[child])
            if area < 0.59 * w * h or not 0.52 <= inside / max(area, 1) <= 0.98:
                continue
            yield (x + w // 2, y + h // 2, round((w + h) / 4))


def detect(ocr, a):
    """Numeric proposals with independent outline fallback and conservative crop votes."""
    hi = max(10, round(min(a.shape) * 0.045))
    lo = max(5, round(min(a.shape) * 0.013))
    circles = cv2.HoughCircles(
        cv2.medianBlur(a, 3),
        cv2.HOUGH_GRADIENT,
        1,
        max(10, lo * 2),
        param1=90,
        param2=15,
        minRadius=lo,
        maxRadius=hi,
    )
    centers = []
    # Prefer the center of closed outlines to approximate Hough centers.
    for x, y, r in ring_centers(a):
        if not any(
            (x - u) ** 2 + (y - v) ** 2 <= max(3, min(r, q) * 0.55) ** 2 for u, v, q in centers
        ):
            centers.append((x, y, r))
    ring_count = len(centers)
    if circles is not None:
        for x, y, r in circles[0].round().astype(int)[:100]:
            if not any(
                (x - u) ** 2 + (y - v) ** 2 <= max(3, min(r, q) * 0.65) ** 2 for u, v, q in centers
            ):
                centers.append((int(x), int(y), int(r)))
    for idx, (x, y, r) in enumerate(centers[:120]):

        def read_crop(wx, hy):
            if x - wx < 0 or y - hy < 0 or x + wx >= a.shape[1] or y + hy >= a.shape[0]:
                return None
            patch = a[y - hy : y + hy + 1, x - wx : x + wx + 1]
            return ocr.read(patch), patch

        first = read_crop(max(3, round(0.78 * r)), max(3, round(0.63 * r)))
        if first is None:
            continue
        result, patch = first
        if result["value"] is not None and not valid_label(result["value"]):
            result = {**result, "value": None, "rejected_reason": "out_of_range"}
        elif result["value"] is None and (
            idx < ring_count or (valid_label(result["candidate"]) and result["similarity"] >= 0.74)
        ):
            # Retry with several inner crops; accept only if at least 3 agree.
            from collections import Counter

            variants = {
                (max(3, round(r * wx)), max(3, round(r * hy)))
                for wx in (0.48, 0.60, 0.72)
                for hy in (0.52, 0.65, 0.78, 0.90)
            }
            votes = []
            for wx, hy in sorted(variants):
                item = read_crop(wx, hy)
                if item and valid_label(item[0]["value"]):
                    votes.append(item)
            counts = Counter(v["value"] for v, _ in votes)
            if len(counts) == 1 and counts.most_common(1)[0][1] >= 3:
                result, patch = max(votes, key=lambda t: t[0]["similarity"])
                result = {**result, "crop_votes": len(votes), "detector": "inner_crops"}
        yield {"x": int(x), "y": int(y), "radius": int(r), **result}, patch


def gallery(ocr, folder, out):
    files = sorted(
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    )[:120]
    if not files:
        raise ValueError("Nessuna immagine nella cartella.")
    rows = []
    t0 = time.perf_counter()
    for p in files:
        a = cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_COLOR)
        if a is None:
            raise ValueError(f"Immagine non leggibile: {p}")
        for v, patch in detect_color(ocr, a, detect):
            rows.append({"file": p.name, **v, "image": picture(patch)})
    summary = {
        "images": len(files),
        "candidates": len(rows),
        "numeric_candidates": sum(r["value"] is not None for r in rows),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "note": "Proposte non verificate, inclusi possibili falsi positivi. Nessun punteggio o postazione assegnati automaticamente.",
    }
    report(out, rows, "ZERO TEORIA / CANDIDATI OCR OFFLINE", summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, help="Cartella di immagini archiviate")
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Ultima cartella di fotogrammi nella cartella di output di ZeroTeoria",
    )
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    folder = args.folder
    if args.latest:
        folders = [
            p
            for p in output_root().glob("ZeroTeoria-Report-*")
            if p.is_dir() and any(p.glob("frame-*.png"))
        ]
        if not folders:
            parser.error("Nessuna cartella di frame trovata. Usa --folder.")
        folder = max(folders, key=lambda p: p.stat().st_mtime)
    ocr = OCR()
    if folder:
        print("Cartella:", folder)
        gallery(ocr, folder, args.out / "candidati")
    else:
        benchmark(ocr, args.out / "benchmark")


if __name__ == "__main__":
    main()
