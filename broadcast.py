"""Tk canvas widget that renders the current action, dealer and player values."""

from pathlib import Path
import tkinter as tk
import tkinter.font as tkfont
from PIL import Image, ImageTk

ASSETS = Path(__file__).resolve().parent / "broadcast_icons"
PAPER = "#f3f1eb"
INK = "#141414"
RED = "#c50000"
WHITE = "#f3f1eb"
MUTED = "#b7b7b7"
ACTIONS = {
    "PESCA": ("hit", "HIT"),
    "STAI": ("stand", "STAND"),
    "RADDOPPIA": ("double", "DOUBLE"),
    "DIVIDI": ("split", "SPLIT"),
    "RESA": ("surrender", "SURRENDER"),
    "IN ATTESA": ("waiting", "ATTENDO I DATI"),
    "LETTURA IN CORSO": ("waiting", "LETTURE IN VERIFICA"),
    "NON DETERMINABILE": ("unknown", "CONTESTO NON UNIVOCO"),
    "DA CONFERMARE": ("unknown", "LETTURA NON VERIFICATA"),
    "PRONTO": ("waiting", "STRATEGY LAB"),
    "TRASCRIZIONE": ("waiting", "OCR LOCALE · NUMERI VISIBILI"),
    "SBALLATO": ("unknown", "TOTALE OLTRE 21"),
    "21": ("stand", "TOTALE LETTO"),
    "LETTURA PARZIALE": ("unknown", "UN INDICATORE NON VERIFICATO"),
}


class Broadcast(tk.Canvas):
    def __init__(self, parent, simulation=False, conditional=False, **kwargs):
        super().__init__(parent, bg=PAPER, highlightthickness=0, bd=0, **kwargs)
        self.simulation = simulation
        self.conditional = conditional
        self._data = ("IN ATTESA", "—", "—", "")
        self._size = None
        self._source = {}
        self._photos = {}
        self._fonts = []
        self.bind("<Configure>", self._resize)

    @property
    def action(self):
        return self._data[0]

    def update_display(self, action, bank=None, player=None, context=""):
        state = (str(action), str(bank or "—"), str(player or "—"), str(context))
        if state != self._data:
            self._data = state
            self._draw()

    def _resize(self, event):
        size = (event.width, event.height)
        if self._size != size:
            self._size = size
            self._draw()

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 50 or h < 50:
            return
        self.delete("all")
        self._fonts = []
        s = min(w / 550, h / 180)

        def px(n):
            return max(1, round(n * s))

        def txt(x, y, label, size, color, bold=False, anchor="w", maxw=None, tag=""):
            f = tkfont.Font(
                self, family="Segoe UI", size=-px(size), weight="bold" if bold else "normal"
            )
            if maxw is not None:
                while f.measure(label) > maxw and abs(f.cget("size")) > 6:
                    f.configure(size=f.cget("size") + 1)
            self._fonts.append(f)
            return self.create_text(
                x, y, text=label, font=f, fill=color, anchor=anchor, tags=(tag,) if tag else ()
            )

        action, bank, player, context = self._data
        icon, subtitle = ACTIONS.get(action, ("unknown", "STATO NON RICONOSCIUTO"))
        pad = px(12)
        top = px(38)
        bottom = h - px(38)
        txt(pad, px(18), "ZERO", 21, INK, True, tag="brand")
        brand_width = self.bbox("brand")[2]
        txt(brand_width + px(3), px(18), "TEORIA", 21, RED, True)
        txt(
            w - pad,
            px(18),
            (
                "STRATEGY LAB"
                if self.simulation
                else ("IPOTESI S17" if self.conditional else "LIVE OCR")
            ),
            10,
            "#555555",
            True,
            "e",
            maxw=w * 0.43,
        )
        self.create_rectangle(pad, top, w - pad, bottom, fill=INK, outline="")
        self.create_rectangle(pad, top, pad + px(5), bottom, fill=RED, outline="")
        split = round(w * 0.72)
        self.create_line(split, top + px(12), split, bottom - px(12), fill="#484848", width=px(1))
        icon_size = px(58)
        center = (top + bottom) / 2
        if icon not in self._source:
            with Image.open(ASSETS / (icon + ".png")) as im:
                self._source[icon] = im.convert("RGBA")
        key = (icon, icon_size)
        if key not in self._photos:
            if len(self._photos) > 64:
                self._photos.clear()
            self._photos[key] = ImageTk.PhotoImage(
                self._source[icon].resize((icon_size, icon_size), Image.Resampling.LANCZOS),
                master=self,
            )
        self.create_image(
            pad + px(14) + icon_size / 2, center, image=self._photos[key], tags=("action_icon",)
        )
        left = pad + px(24) + icon_size
        available = max(20, split - left - px(10))
        txt(left, center - px(7), action, 39, WHITE, True, maxw=available, tag="action")
        txt(left, center + px(25), subtitle, 11, MUTED, True, maxw=available)
        right = split + px(12)
        score_width = w - pad - right - px(7)
        half = (bottom - top) / 2
        for i, (label, value) in enumerate((("DEALER", bank), ("TU", player))):
            y = top + half * (i + 0.5)
            txt(right, y - px(10), label, 10, MUTED, True, maxw=score_width)
            txt(
                right,
                y + px(10),
                value,
                24,
                WHITE,
                True,
                maxw=score_width,
                tag="bank" if i == 0 else "player",
            )
        txt(
            pad,
            bottom + px(12),
            context or "Vediamo se funziona davvero.",
            10,
            "#555555",
            maxw=w - 2 * pad,
        )
        note = (
            "SIMULAZIONE · MANI GENERATE"
            if self.simulation
            else (
                "OCR, TURNO, POSTO E REGOLE NON VERIFICATI"
                if self.conditional
                else "TRASCRIZIONI NON VERIFICATE · NESSUNA MOSSA LIVE"
            )
        )
        txt(pad, h - px(11), note, 10, "#555555", True, maxw=w - 2 * pad, tag="disclaimer")
