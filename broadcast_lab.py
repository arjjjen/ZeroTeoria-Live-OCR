"""Strategy Lab window: steps through the fixed synthetic hands in strategy_lab.FIXTURES."""

import tkinter as tk
from broadcast import Broadcast, PAPER, INK, RED
from strategy_lab import Demo, ITALIAN, info, FIXTURES


class BroadcastLab:
    def __init__(self, parent, on_close=lambda: None):
        self.on_close = on_close
        self.demo = Demo()
        self.timer = None
        self.running = False
        w = self.window = tk.Toplevel(parent)
        w.title("ZERO TEORIA / SIMULATORE")
        w.configure(bg=PAPER)
        w.geometry("640x330+120+120")
        w.minsize(520, 300)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        bar = tk.Frame(w, bg=INK)
        bar.pack(fill="x")
        title = tk.Label(
            bar,
            text="ZERO TEORIA / STRATEGY LAB",
            bg=INK,
            fg="white",
            font=("Segoe UI", 12, "bold"),
            padx=10,
            pady=7,
        )
        title.pack(side="left")
        tk.Button(bar, text="×", bg=INK, fg="white", bd=0, command=self.close).pack(side="right")

        def press(e):
            self.offset = (e.x_root - w.winfo_x(), e.y_root - w.winfo_y())

        def move(e):
            w.geometry(f"+{e.x_root-self.offset[0]}+{e.y_root-self.offset[1]}")

        title.bind("<Button-1>", press)
        title.bind("<B1-Motion>", move)
        self.detail = tk.StringVar(
            value="Mani simulate · nessuna puntata · nessuna acquisizione schermo"
        )
        tk.Label(
            w, textvariable=self.detail, bg=PAPER, fg=INK, font=("Segoe UI", 10), wraplength=600
        ).pack(fill="x", pady=8)
        self.panel = Broadcast(w, simulation=True, height=180)
        self.panel.pack(fill="both", expand=True)
        row = tk.Frame(w, bg=PAPER)
        row.pack(fill="x", padx=12, pady=8)
        self.play = tk.Button(
            row,
            text="AVVIA DEMO",
            bg=RED,
            fg="white",
            font=("Segoe UI", 10, "bold"),
            command=self.toggle,
        )
        self.play.pack(side="left", fill="x", expand=True)
        tk.Button(row, text="Prossima mano", command=self.single).pack(side="left", padx=6)
        tk.Button(row, text="Ricomincia", command=self.reset).pack(side="left")
        w.bind("<Escape>", lambda e: self.close())
        w.protocol("WM_DELETE_WINDOW", self.close)
        self.panel.update_display("PRONTO", context="Vediamo se funziona davvero.")

    def pause(self):
        self.running = False
        if self.timer is not None:
            self.window.after_cancel(self.timer)
            self.timer = None
        self.play.configure(text="AVVIA DEMO")

    def step(self):
        self.timer = None
        r = self.demo.step()
        if r is None:
            self.pause()
            return
        total, soft, pair = info(r["cards"])
        hand = f"{total-10}/{total}" if soft else str(total)
        self.panel.update_display(
            ITALIAN[r["actual"]],
            r["dealer"],
            hand,
            context=f"Caso simulato {r['case']}/{len(FIXTURES)} · S17",
        )
        self.detail.set(
            f"Carte generate: {' + '.join(r['cards'])}   |   Banco: {r['dealer']}   |   Caso {r['case']}/{len(FIXTURES)}"
        )
        if self.demo.index >= len(FIXTURES):
            self.pause()
        elif self.running:
            self.timer = self.window.after(1800, self.step)

    def toggle(self):
        if self.running:
            self.pause()
            return
        if self.demo.index >= len(FIXTURES):
            self.reset()
        self.running = True
        self.play.configure(text="PAUSA")
        self.step()

    def single(self):
        self.pause()
        self.step()

    def reset(self):
        self.pause()
        self.demo = Demo()
        self.panel.update_display("PRONTO", context="Vediamo se funziona davvero.")
        self.detail.set("Mani simulate · nessuna puntata · nessuna acquisizione schermo")

    def close(self):
        self.pause()
        self.window.destroy()
        self.on_close()
