"""Offline OCR of selected regions in a saved video, sampled at a fixed interval.

Writes results.json, results.csv and an HTML audit page with the crops.
"""

import argparse, csv, html, json, time, base64
from pathlib import Path
import cv2
import numpy as np
from presence_ocr import archive_crop
from dual_archive import DualArchiveOCR
from local_ocr import OCR, valid_label, detect
from oval_ocr import detect_color


def normal_read(ocr, bgr):
    start = time.perf_counter()
    found = [r for r, _ in detect_color(ocr, bgr, detect) if valid_label(r.get("value"))]
    vals = {r["value"] for r in found}
    result = max(found, key=lambda r: r["similarity"]) if found else {}
    return dict(
        value=next(iter(vals)) if len(vals) == 1 else None,
        candidate=result.get("candidate"),
        similarity=result.get("similarity", 0),
        margin=result.get("margin"),
        ms=round((time.perf_counter() - start) * 1000, 3),
    )


def check_roi(roi, w, h):
    if len(roi) != 4:
        raise ValueError("Servono quattro coordinate.")
    x, y, x1, y1 = map(int, roi)
    if not (0 <= x < x1 <= w and 0 <= y < y1 <= h and x1 - x >= 7 and y1 - y >= 5):
        raise ValueError("Ritaglio non valido o troppo piccolo.")
    return x, y, x1, y1


def encode(a):
    ok, b = cv2.imencode(".png", a)
    if not ok:
        raise RuntimeError("Immagine non salvabile.")
    return base64.b64encode(b).decode()


def analyze(video, regions, out, interval=1, progress=lambda a, b: None):
    video = Path(video)
    out = Path(out)
    if not video.is_file():
        raise ValueError("Video locale non trovato.")
    if interval < 0.2 or not np.isfinite(interval):
        raise ValueError("Intervallo minimo 0,2 secondi.")
    if not regions:
        raise ValueError("Seleziona almeno una regione.")
    if any(r["mode"] not in ("dark", "normal") for r in regions):
        raise ValueError("Tipo regione non valido.")
    cap = cv2.VideoCapture(str(video))
    rows = []
    started = time.perf_counter()
    try:
        if not cap.isOpened():
            raise ValueError("Video non leggibile.")
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w = int(cap.get(3))
        h = int(cap.get(4))
        if not np.isfinite(fps) or fps <= 0 or n < 1:
            raise ValueError("Video senza durata valida.")
        regions = [{**r, "roi": check_roi(r["roi"], w, h)} for r in regions]
        dark = DualArchiveOCR()
        legacy = OCR() if any(r["mode"] == "normal" for r in regions) else None
        step = max(1, round(fps * interval))
        targets = range(0, n, step)
        for i, k in enumerate(targets):
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, im = cap.read()
            if not ok:
                raise RuntimeError(f"Fotogramma {k} non leggibile; analisi interrotta.")
            for r in regions:
                x, y, x1, y1 = r["roi"]
                a = (
                    archive_crop(im, r["roi"])
                    if r["mode"] == "dark"
                    else cv2.cvtColor(im[y:y1, x:x1], cv2.COLOR_BGR2GRAY)
                )
                result = (
                    dark.read(a) if r["mode"] == "dark" else normal_read(legacy, im[y:y1, x:x1])
                )
                result.setdefault("presence", None)
                result.setdefault("method", "legacy_other_indicator")
                if not valid_label(result["value"]):
                    result["value"] = None
                rows.append(
                    dict(
                        frame=k,
                        time_s=round(k / fps, 3),
                        region=r["name"],
                        mode=r["mode"],
                        **result,
                        image=encode(a),
                    )
                )
            progress(i + 1, len(targets))
    finally:
        cap.release()
    summary = dict(
        frames=len(targets),
        regions=regions,
        rows=len(rows),
        proposals=sum(r["value"] is not None for r in rows),
        uncertain=sum(r["value"] is None for r in rows),
        median_ms=round(float(np.median([r["ms"] for r in rows])), 3),
        elapsed_s=round(time.perf_counter() - started, 3),
        api_requests=0,
        scope="offline_unverified",
    )
    out.mkdir(parents=True, exist_ok=True)
    data = [{k: v for k, v in r.items() if k != "image"} for r in rows]
    (out / "results.json").write_text(
        json.dumps({"summary": summary, "results": data}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    with (out / "results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in data for k in row)))
        writer.writeheader()
        writer.writerows(data)
    body = []
    for r in rows:
        body.append(
            f'<tr><td>{r["time_s"]:.2f}</td><td>{html.escape(r["region"])}</td><td><img src="data:image/png;base64,{r["image"]}"></td><td>{html.escape(r["value"] or "—")}</td><td>{html.escape(r["candidate"] or "—")}</td><td>{r["similarity"]:.3f}</td></tr>'
        )
    (out / "audit.html").write_text(
        """<!doctype html><html lang="it"><meta charset="utf-8"><title>Zero Teoria / Archivio</title><style>body{font:15px system-ui;background:#f3f1eb;color:#171717;max-width:980px;margin:32px auto;padding:16px}h1{background:#141414;color:white;border-left:5px solid #c50000;padding:16px}table{border-collapse:collapse;width:100%;background:white}th,td{text-align:left;padding:9px;border-bottom:1px solid #ddd}img{width:105px;height:40px;object-fit:contain;image-rendering:pixelated}pre{white-space:pre-wrap}</style><h1>ZERO TEORIA / ARCHIVIO</h1><p>Trascrizioni automatiche non verificate da un video chiuso. Una lettura assente non prova che l'indicatore sia assente. Nessuna decisione di gioco. Le similarità non sono probabilità.</p>"""
        + f"<pre>{html.escape(json.dumps(summary,ensure_ascii=False,indent=2))}</pre><table><thead><tr><th>Secondi</th><th>Regione</th><th>Ritaglio</th><th>Valore</th><th>Candidato</th><th>Similarità</th></tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></html>",
        encoding="utf-8",
    )
    return summary, data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video")
    p.add_argument("--regions", required=True, type=Path)
    p.add_argument("--out", required=True)
    p.add_argument("--interval", type=float, default=1)
    args = p.parse_args()
    print(
        analyze(
            args.video,
            json.loads(args.regions.read_text(encoding="utf-8")),
            args.out,
            args.interval,
        )[0]
    )
