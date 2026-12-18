"""Live control window: calibration, screen recording, live OCR panel and post-recording report."""

import tkinter as tk
from tkinter import messagebox, ttk
from PIL import ImageGrab, Image, ImageTk
import cv2, numpy as np, time, threading, queue, sys, ctypes, webbrowser
from pathlib import Path
from datetime import datetime
from calibration import Calibration, BG, INK, RED
from archive import analyze
from live import Reader, LiveWorker, display_values
from core import Recorder, output_root
from broadcast import Broadcast
from broadcast_lab import BroadcastLab
from conditional_strategy import hint


def transcription_state(values):
    count = sum(v != "—" for v in values)
    return ("IN ATTESA", "LETTURA PARZIALE", "TRASCRIZIONE")[count]


class LiveApp:
    def __init__(self, root, grab=None, folder=None):
        self.root = root
        self.grab = grab or (lambda: ImageGrab.grab())
        self.folder = Path(folder or output_root() / "Live")
        self.rec = None
        self.worker = None
        self.result = None
        self.running = False
        self.finishing = False
        self.events = queue.Queue()
        self.win = None
        self.rect = None
        self.cal = None
        self.lab = None
        root.title("ZERO TEORIA / CONTROL")
        root.configure(bg=BG)
        root.geometry("350x292+20+20")
        root.resizable(False, False)
        root.attributes("-topmost", True)
        root.overrideredirect(True)
        bar = tk.Frame(root, bg=INK)
        bar.pack(fill="x")
        title = tk.Label(
            bar,
            text="ZERO TEORIA / LIVE OCR 1.6",
            bg=INK,
            fg="white",
            font=("Segoe UI", 12, "bold"),
            padx=12,
            pady=8,
        )
        title.pack(side="left")
        tk.Button(bar, text="×", bg=INK, fg="white", bd=0, command=self.close).pack(side="right")

        def press(e):
            self.root_offset = (e.x_root - root.winfo_x(), e.y_root - root.winfo_y())

        def drag(e):
            root.geometry(f"+{e.x_root-self.root_offset[0]}+{e.y_root-self.root_offset[1]}")

        title.bind("<Button-1>", press)
        title.bind("<B1-Motion>", drag)
        with Image.open(Path(__file__).with_name("logo.png")) as im:
            im.thumbnail((140, 75))
            self.logo = ImageTk.PhotoImage(im, master=root)
        tk.Label(root, image=self.logo, bg=BG).pack(anchor="w", padx=12, pady=4)
        tk.Label(root, text="Vediamo se funziona davvero.", bg=BG, fg="#555").pack(
            anchor="w", padx=12
        )
        row = tk.Frame(root, bg=BG)
        row.pack(fill="x", padx=12, pady=10)
        self.start_btn = tk.Button(
            row, text="AVVIA", bg=RED, fg="white", font=("Segoe UI", 12, "bold"), command=self.begin
        )
        self.start_btn.pack(side="left", fill="x", expand=True)
        self.stop_btn = tk.Button(
            row, text="STOP", command=self.stop, state="disabled", font=("Segoe UI", 12, "bold")
        )
        self.stop_btn.pack(side="right", padx=(8, 0))
        self.status = tk.StringVar(value="Pronto · OCR e riferimento S17")
        tk.Label(
            root, textvariable=self.status, bg=BG, fg=INK, wraplength=325, justify="left"
        ).pack(anchor="w", padx=12)
        self.lab_btn = tk.Button(
            root,
            text="STRATEGY LAB · SIMULAZIONE",
            command=self.open_lab,
            font=("Segoe UI", 10, "bold"),
        )
        self.lab_btn.pack(fill="x", padx=12, pady=6)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.poll)

    def open_lab(self):
        if self.running or self.finishing or self.cal or self.lab:
            return
        self.start_btn.configure(state="disabled")
        self.lab_btn.configure(state="disabled")
        self.lab = BroadcastLab(self.root, self.lab_closed)

    def lab_closed(self):
        self.lab = None
        self.start_btn.configure(state="normal")
        self.lab_btn.configure(state="normal")

    def begin(self):
        if self.running or self.finishing or self.cal or self.lab:
            return
        self.lab_btn.configure(state="disabled")
        self.root.withdraw()
        self.root.after(350, self.snapshot)

    def snapshot(self):
        try:
            im = self.grab().convert("RGB")
            w, h = im.size
            self.rect = (0, 0, w, h)
            d = tk.Toplevel(self.root)
            self.cal = d
            Calibration(d, cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR), self.start_session)
            d.protocol("WM_DELETE_WINDOW", lambda: self.cancel_cal(d))
            d.lift()
        except Exception as e:
            self.cal = None
            self.root.deiconify()
            self.lab_btn.configure(state="normal")
            messagebox.showerror("Acquisizione", str(e))

    def cancel_cal(self, d):
        self.cal = None
        d.destroy()
        self.root.deiconify()
        self.lab_btn.configure(state="normal")

    def start_session(self, regions):
        self.cal = None
        self.regions = regions
        self.root.deiconify()
        self.result = None
        try:
            self.worker = LiveWorker(Reader(regions))
            self.worker.start()
            self.rec = Recorder(
                lambda: self.rect,
                self.folder,
                grab=self.capture_frame,
                frame_callback=self.worker.submit,
            )
            self.rec.start()
            self.running = True
            self.start_btn.configure(state="disabled")
            self.lab_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
            self.make_preview()
        except Exception as e:
            if self.worker:
                self.worker.stop()
            if self.rec:
                self.rec.stop()
            self.running = False
            self.start_btn.configure(state="normal")
            self.lab_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")
            messagebox.showerror("Avvio", str(e))

    def capture_frame(self, box):
        im = self.grab().convert("RGB")
        if im.size != (box[2] - box[0], box[3] - box[1]):
            raise RuntimeError("Risoluzione cambiata: ripeti la calibrazione.")
        return im

    def make_preview(self):
        if self.win:
            self.win.destroy()
        d = tk.Toplevel(self.root)
        self.win = d
        d.overrideredirect(True)
        d.attributes("-topmost", True)
        d.geometry("550x210+20+320")
        d.configure(bg=BG)
        bar = tk.Frame(d, bg=INK)
        bar.pack(fill="x")
        lab = tk.Label(
            bar,
            text="ZERO TEORIA / BROADCAST",
            bg=INK,
            fg="white",
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=6,
        )
        lab.pack(side="left")
        tk.Button(bar, text="×", bg=INK, fg="white", bd=0, command=d.withdraw).pack(side="right")

        def press(e):
            self.move = (e.x_root - d.winfo_x(), e.y_root - d.winfo_y())

        def drag(e):
            d.geometry(f"+{e.x_root-self.move[0]}+{e.y_root-self.move[1]}")

        lab.bind("<Button-1>", press)
        lab.bind("<B1-Motion>", drag)
        self.panel = Broadcast(d, simulation=False, conditional=True)
        self.panel.pack(fill="both", expand=True)
        self.panel.update_display("IN ATTESA", context="Vediamo se funziona davvero.")

    def stop(self):
        if not self.running:
            return
        self.running = False
        self.finishing = True
        self.stop_btn.configure(state="disabled")
        self.status.set("Salvataggio MP4…")
        self.worker.stop()
        self.rec.stop()
        if self.win:
            self.win.destroy()
            self.win = None
        rec = self.rec
        worker = self.worker
        regions = self.regions

        def finish():
            rec.thread.join()
            worker.thread.join()
            p = rec.path
            try:
                if rec.error or p is None:
                    raise RuntimeError(rec.error or "MP4 non generato.")
                out = p.parent / (p.stem + "-audit")
                analyze(p, regions, out)
                self.events.put(("done", p, out))
            except Exception as e:
                self.events.put(("error", str(e), p))

        threading.Thread(target=finish, daemon=True).start()

    def poll(self):
        if self.running:
            r = self.worker.latest()
            if r is not None:
                self.result = r
            vals = display_values(self.result)
            if self.win:
                ref = hint(*vals)
                self.panel.update_display(ref.action, *vals, context=ref.context)
            self.status.set(f"REC {int(self.rec.elapsed)} s · {self.rec.frames} frame · locale")
            if self.rec.thread and not self.rec.thread.is_alive():
                self.stop()
        try:
            m = self.events.get_nowait()
            self.finishing = False
            self.start_btn.configure(state="normal")
            self.lab_btn.configure(state="normal")
            if m[0] == "done":
                self.status.set("MP4 e report salvati.")
                webbrowser.open((m[2] / "audit.html").resolve().as_uri())
            else:
                self.status.set("Errore: " + m[1])
                messagebox.showerror(
                    "Registrazione", m[1] + ("\nMP4: " + str(m[2]) if m[2] else "")
                )
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def close(self):
        if self.running:
            self.stop()
            return
        if self.finishing:
            return
        self.root.destroy()


if __name__ == "__main__":
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass
    root = tk.Tk()
    LiveApp(root)
    root.mainloop()
