"""Archive GUI: select regions on a saved video and run the offline OCR report."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
from pathlib import Path
from datetime import datetime
import cv2, threading, queue, webbrowser
from archive import analyze, check_roi
from core import output_root

BG = "#f3f1eb"
INK = "#141414"
RED = "#c50000"


class App:
    def __init__(self, root):
        self.root = root
        root.title("ZERO TEORIA / ARCHIVIO 1.3")
        root.configure(bg=BG)
        root.geometry("1050x780")
        root.minsize(720, 550)
        self.video = None
        self.cap = None
        self.frame = None
        self.regions = []
        self.busy = False
        self.messages = queue.Queue()
        self.drag = None
        self.scale = 1.0
        self.offset = (0, 0)
        bar = tk.Frame(root, bg=INK)
        bar.pack(fill="x")
        tk.Label(
            bar,
            text="ZERO TEORIA / ARCHIVIO 1.3",
            font=("Segoe UI", 13, "bold"),
            bg=INK,
            fg="white",
            padx=14,
            pady=9,
        ).pack(side="left")
        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=16, pady=8)
        tk.Label(head, text="ZERO", fg=INK, bg=BG, font=("Segoe UI", 26, "bold")).pack(side="left")
        tk.Label(head, text="TEORIA", fg=RED, bg=BG, font=("Segoe UI", 26, "bold")).pack(
            side="left"
        )
        tk.Label(head, text="Vediamo se funziona davvero.", bg=BG, fg="#555").pack(side="right")
        controls = tk.Frame(root, bg=BG)
        controls.pack(fill="x", padx=16)
        self.open_btn = tk.Button(
            controls,
            text="APRI VIDEO",
            command=self.open_video,
            bg=INK,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=12,
            pady=7,
        )
        self.open_btn.pack(side="left")
        self.run_btn = tk.Button(
            controls,
            text="ANALIZZA",
            command=self.start,
            bg=RED,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=7,
            state="disabled",
        )
        self.run_btn.pack(side="right")
        self.clear_btn = tk.Button(controls, text="Azzera zone", command=self.clear, relief="flat")
        self.clear_btn.pack(side="right", padx=8)
        self.kind = tk.StringVar(value="dark")
        ttk.Combobox(
            controls, textvariable=self.kind, values=["dark", "normal"], state="readonly", width=9
        ).pack(side="left", padx=8)
        tk.Label(controls, text="dark = indicatore scuro; normal = altri", bg=BG, fg="#555").pack(
            side="left"
        )
        self.help = tk.Label(
            root,
            text="Apri un MP4 registrato. Spostati su un fotogramma leggibile; clicca sul numero per ingrandirlo. Dark: centra il riquadro sul numero (il programma usa un margine automatico); normal: indicatore completo e margine. Massimo due zone.",
            bg=BG,
            fg=INK,
            wraplength=950,
            justify="left",
        )
        self.help.pack(fill="x", padx=16, pady=8)
        self.canvas = tk.Canvas(root, bg=INK, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=16)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.slider = tk.Scale(
            root,
            from_=0,
            to=0,
            orient="horizontal",
            resolution=0.1,
            command=self.seek,
            bg=BG,
            highlightthickness=0,
            label="Posizione nel video (secondi)",
        )
        self.slider.pack(fill="x", padx=16)
        self.status = tk.StringVar(value="In attesa di un video chiuso.")
        tk.Label(
            root,
            textvariable=self.status,
            bg=BG,
            fg=INK,
            anchor="w",
            wraplength=950,
            justify="left",
        ).pack(fill="x", padx=16, pady=4)
        self.progress = ttk.Progressbar(root)
        self.progress.pack(fill="x", padx=16, pady=(0, 12))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)

    def open_video(self):
        if self.busy:
            return
        p = filedialog.askopenfilename(
            filetypes=[("Video MP4", "*.mp4"), ("Video", "*.avi *.mov *.mkv")]
        )
        if p:
            try:
                self.load_video(p)
            except Exception as e:
                messagebox.showerror("Video", str(e))

    def load_video(self, p):
        cap = cv2.VideoCapture(str(p))
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or fps <= 0 or n < 1:
            cap.release()
            raise ValueError("Video non leggibile.")
        if self.cap:
            self.cap.release()
        self.cap = cap
        self.video = Path(p)
        self.regions = []
        self.slider.configure(to=max(0, (n - 1) / fps))
        self.slider.set(0)
        self.seek(0)
        self.status.set(self.video.name + " · seleziona le zone.")
        self.update_buttons()

    def seek(self, s):
        if self.busy or not self.cap:
            return
        self.cap.set(cv2.CAP_PROP_POS_MSEC, float(s) * 1000)
        ok, f = self.cap.read()
        if ok:
            self.frame = f
            self.draw()

    def draw(self):
        if self.frame is None:
            return
        h, w = self.frame.shape[:2]
        cw = max(1, self.canvas.winfo_width())
        ch = max(1, self.canvas.winfo_height())
        self.scale = min(cw / w, ch / h)
        iw = max(1, round(w * self.scale))
        ih = max(1, round(h * self.scale))
        self.offset = ((cw - iw) // 2, (ch - ih) // 2)
        img = Image.fromarray(cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)).resize(
            (iw, ih), Image.Resampling.BILINEAR
        )
        self.photo = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        ox, oy = self.offset
        self.canvas.create_image(ox, oy, anchor="nw", image=self.photo)
        for r in self.regions:
            x, y, x1, y1 = r["roi"]
            self.canvas.create_rectangle(
                ox + x * self.scale,
                oy + y * self.scale,
                ox + x1 * self.scale,
                oy + y1 * self.scale,
                outline=RED,
                width=2,
            )
            self.canvas.create_text(
                ox + x * self.scale,
                oy + y * self.scale - 4,
                text=r["name"],
                fill="white",
                anchor="sw",
            )

    def press(self, e):
        if self.busy or self.frame is None or len(self.regions) >= 2:
            return
        self.drag = (e.x, e.y)

    def move(self, e):
        if self.drag is None:
            return
        self.canvas.delete("drag")
        self.canvas.create_rectangle(*self.drag, e.x, e.y, outline=RED, width=2, tags="drag")

    def release(self, e):
        if self.drag is None:
            return
        x, y = self.drag
        self.drag = None
        ox, oy = self.offset
        h, w = self.frame.shape[:2]
        if abs(x - e.x) < 4 and abs(y - e.y) < 4:
            self.magnify(round((x - ox) / self.scale), round((y - oy) / self.scale))
            return
        roi = (
            max(0, round((min(x, e.x) - ox) / self.scale)),
            max(0, round((min(y, e.y) - oy) / self.scale)),
            min(w, round((max(x, e.x) - ox) / self.scale)),
            min(h, round((max(y, e.y) - oy) / self.scale)),
        )
        try:
            roi = check_roi(roi, w, h)
        except ValueError as ex:
            self.status.set(str(ex))
            self.draw()
            return
        self.add_region(roi)

    def add_region(self, roi):
        self.regions.append(dict(name=f"Zona {len(self.regions)+1}", mode=self.kind.get(), roi=roi))
        self.status.set(f"{len(self.regions)} zone selezionate.")
        self.draw()
        self.update_buttons()

    def magnify(self, cx, cy):
        h, w = self.frame.shape[:2]
        x = max(0, cx - 45)
        y = max(0, cy - 35)
        x1 = min(w, cx + 46)
        y1 = min(h, cy + 36)
        if x1 <= x or y1 <= y:
            return
        d = tk.Toplevel(self.root)
        d.title("Calibrazione · ritaglio originale ingrandito")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=BG)
        tk.Label(
            d,
            text=(
                "Centra il riquadro sul numero: il bordo verrà incluso automaticamente."
                if self.kind.get() == "dark"
                else "Seleziona tutto il bollino e un piccolo margine."
            ),
            bg=BG,
            padx=12,
            pady=10,
        ).pack()
        z = 6
        a = Image.fromarray(cv2.cvtColor(self.frame[y:y1, x:x1], cv2.COLOR_BGR2RGB))
        photo = ImageTk.PhotoImage(a.resize((a.width * z, a.height * z), Image.Resampling.NEAREST))
        c = tk.Canvas(d, width=a.width * z, height=a.height * z, highlightthickness=0)
        c.pack(padx=12, pady=4)
        c.create_image(0, 0, image=photo, anchor="nw")
        c.photo = photo
        start = []
        selected = []

        def press(e):
            start[:] = [e.x, e.y]
            selected.clear()

        def move(e):
            if start:
                c.delete("sel")
                c.create_rectangle(*start, e.x, e.y, outline=RED, width=2, tags="sel")

        def release(e):
            if not start:
                return
            xx, yy = start
            start.clear()
            r = (
                max(x, x + round(min(xx, e.x) / z)),
                max(y, y + round(min(yy, e.y) / z)),
                min(x1, x + round(max(xx, e.x) / z)),
                min(y1, y + round(max(yy, e.y) / z)),
            )
            try:
                selected[:] = check_roi(r, w, h)
                confirm.configure(state="normal")
            except ValueError:
                confirm.configure(state="disabled")

        def accept():
            if selected:
                self.add_region(tuple(selected))
                d.destroy()

        c.bind("<ButtonPress-1>", press)
        c.bind("<B1-Motion>", move)
        c.bind("<ButtonRelease-1>", release)
        confirm = tk.Button(
            d, text="SALVA ZONA", bg=RED, fg="white", state="disabled", command=accept
        )
        confirm.pack(pady=10)

    def clear(self):
        if not self.busy:
            self.regions = []
            self.draw()
            self.update_buttons()

    def update_buttons(self):
        self.run_btn.configure(
            state="normal" if self.video and self.regions and not self.busy else "disabled"
        )
        self.open_btn.configure(state="disabled" if self.busy else "normal")
        self.clear_btn.configure(state="disabled" if self.busy else "normal")

    def start(self):
        if self.busy or not self.regions:
            return
        out = output_root() / "Archivio" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.busy = True
        self.update_buttons()
        self.status.set("Analisi del file archiviato in corso…")
        self.progress.configure(value=0)
        video = self.video
        regions = [dict(r) for r in self.regions]

        def worker():
            try:
                summary, _ = analyze(
                    video, regions, out, progress=lambda i, n: self.messages.put(("progress", i, n))
                )
                self.messages.put(("done", summary, out))
            except Exception as e:
                self.messages.put(("error", str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        try:
            while True:
                m = self.messages.get_nowait()
                if m[0] == "progress":
                    self.progress.configure(maximum=m[2], value=m[1])
                    self.status.set(f"Fotogrammi {m[1]}/{m[2]}")
                else:
                    self.busy = False
                    self.update_buttons()
                    if m[0] == "done":
                        self.status.set("Report salvato: " + str(m[2]))
                        webbrowser.open((m[2] / "audit.html").resolve().as_uri())
                    else:
                        self.status.set("Errore: " + m[1])
                        messagebox.showerror("Analisi", m[1])
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def close(self):
        if self.busy:
            messagebox.showinfo("Archivio", "Analisi in corso.")
            return
        if self.cap:
            self.cap.release()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
