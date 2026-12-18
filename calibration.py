"""Manual placement of the DEALER and TU regions on a screenshot.

The DEALER box has a fixed size (61x45) to match the dark-badge classifier input.
"""

from dataclasses import dataclass
import tkinter as tk
from PIL import Image, ImageTk
import cv2

BG = "#f3f1eb"
INK = "#141414"
RED = "#c50000"
BLUE = "#2866bd"


@dataclass
class Region:
    name: str
    mode: str
    width: int
    height: int
    min_w: int
    min_h: int
    color: str
    center: tuple | None = None

    def bounds(self, w, h):
        if self.center is None:
            return None
        rw = min(self.width, w)
        rh = min(self.height, h)
        x = max(0, min(w - rw, round(self.center[0] - rw / 2)))
        y = max(0, min(h - rh, round(self.center[1] - rh / 2)))
        return x, y, x + rw, y + rh

    def resize(self, delta, w, h):
        # Width and height change by the same step, clamped to the minimum size.
        if self.mode == "dark":
            return
        self.width = max(self.min_w, min(w, self.width + delta * 2))
        self.height = max(self.min_h, min(h, self.height + delta * 2))

    def data(self, w, h):
        r = self.bounds(w, h)
        if r is None or r[2] - r[0] < self.min_w or r[3] - r[1] < self.min_h:
            raise ValueError("Posiziona entrambi i riquadri su un numero leggibile.")
        return dict(name=self.name, mode=self.mode, roi=r)


class Placement:
    def __init__(self, w, h):
        if w < 61 or h < 48:
            raise ValueError("Immagine troppo piccola per la calibrazione.")
        self.w = w
        self.h = h
        self.active = 0
        self.reset()

    def reset(self):
        self.regions = [
            Region("DEALER", "dark", 61, 45, 61, 45, RED),
            Region("TU", "normal", 48, 36, 30, 24, BLUE),
        ]
        self.active = 0

    def place(self, x, y):
        self.regions[self.active].center = (min(self.w - 1, max(0, x)), min(self.h - 1, max(0, y)))

    def ready(self):
        try:
            self.data()
            return True
        except ValueError:
            return False

    def data(self):
        r = [v.data(self.w, self.h) for v in self.regions]
        a, b = [v["roi"] for v in r]
        if max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3]):
            raise ValueError("I due riquadri non devono sovrapporsi.")
        return r


class Calibration:
    def __init__(self, root, frame, on_ready):
        self.root = root
        self.frame = frame
        self.on_ready = on_ready
        self.h, self.w = frame.shape[:2]
        self.model = Placement(self.w, self.h)
        self.image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        self.scale = 1.0
        self.offset = (0, 0)
        self.drawn_size = (0, 0)
        self.dragging = False
        root.title("ZERO TEORIA / CALIBRAZIONE")
        root.configure(bg=BG)
        # Fit common 1080p and smaller desktop displays.
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{min(1120,sw-50)}x{min(800,sh-85)}")
        root.minsize(min(760, sw - 50), min(540, sh - 85))
        bar = tk.Frame(root, bg=INK)
        bar.pack(fill="x")
        tk.Label(
            bar,
            text="ZERO TEORIA / CALIBRAZIONE",
            bg=INK,
            fg="white",
            font=("Segoe UI", 13, "bold"),
            padx=14,
            pady=8,
        ).pack(side="left")
        controls = tk.Frame(root, bg=BG)
        controls.pack(fill="x", padx=14, pady=7)
        self.buttons = []
        for i, label in enumerate(("1  DEALER", "2  TU")):
            b = tk.Button(
                controls,
                text=label,
                font=("Segoe UI", 11, "bold"),
                relief="flat",
                padx=14,
                pady=7,
                command=lambda i=i: self.select(i),
            )
            b.pack(side="left", padx=(0, 6))
            self.buttons.append(b)
        tk.Button(controls, text="Azzera", command=self.reset, relief="flat", padx=10).pack(
            side="left", padx=5
        )
        self.confirm = tk.Button(
            controls,
            text="CONFERMA ZONE",
            bg=RED,
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=14,
            pady=7,
            command=self.start,
            state="disabled",
        )
        self.confirm.pack(side="right")
        self.help = tk.StringVar()
        tk.Label(
            root, textvariable=self.help, bg=BG, fg=INK, anchor="w", justify="left", wraplength=1000
        ).pack(fill="x", padx=14, pady=(0, 7))
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=14)
        self.canvas = tk.Canvas(body, bg=INK, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(side="left", fill="both", expand=True)
        sidebar = tk.Frame(body, bg=BG, width=260)
        sidebar.pack(side="right", fill="y", padx=(12, 0))
        sidebar.pack_propagate(False)
        tk.Label(
            sidebar, text="ANTEPRIMA DEL RITAGLIO", bg=BG, fg=INK, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", pady=(0, 5))
        self.zoom = tk.Canvas(sidebar, width=250, height=170, bg=INK, highlightthickness=0)
        self.zoom.pack()
        self.details = tk.StringVar()
        tk.Label(
            sidebar, textvariable=self.details, bg=BG, fg=INK, wraplength=245, justify="left"
        ).pack(anchor="w", pady=8)
        r = tk.Frame(sidebar, bg=BG)
        r.pack(fill="x")
        tk.Button(
            r, text="−", font=("Segoe UI", 15), command=lambda: self.resize(-1), width=4
        ).pack(side="left")
        tk.Button(r, text="+", font=("Segoe UI", 15), command=lambda: self.resize(1), width=4).pack(
            side="right"
        )
        tk.Label(
            sidebar,
            text="Il rosso ha dimensione fissa. Regola il blu con + / − o rotellina. Frecce: sposta di un pixel.",
            bg=BG,
            fg="#555",
            justify="left",
            wraplength=245,
        ).pack(anchor="w", pady=8)
        tk.Label(
            sidebar,
            text="I nomi indicano le zone che scegli tu, non un’identificazione automatica.",
            bg=BG,
            fg="#555",
            justify="left",
            wraplength=245,
        ).pack(anchor="w", pady=5)
        self.status = tk.StringVar()
        tk.Label(root, textvariable=self.status, bg=BG, fg=INK, anchor="w", wraplength=1000).pack(
            fill="x", padx=14, pady=8
        )
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.move)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.canvas.bind("<MouseWheel>", lambda e: self.resize(1 if e.delta > 0 else -1))
        self.canvas.bind("<Button-4>", lambda e: self.resize(1))
        self.canvas.bind("<Button-5>", lambda e: self.resize(-1))
        for key, dx, dy in [("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)]:
            root.bind("<" + key + ">", lambda e, dx=dx, dy=dy: self.nudge(dx, dy))
        self.select(0)

    def select(self, i):
        self.model.active = i
        self.update()
        self.draw_boxes()

    def reset(self):
        self.model.reset()
        self.select(0)

    def draw(self):
        cw = max(1, self.canvas.winfo_width())
        ch = max(1, self.canvas.winfo_height())
        self.scale = min(cw / self.w, ch / self.h)
        iw = max(1, round(self.w * self.scale))
        ih = max(1, round(self.h * self.scale))
        self.drawn_size = (iw, ih)
        self.offset = ((cw - iw) // 2, (ch - ih) // 2)
        self.photo = ImageTk.PhotoImage(
            self.image.resize((iw, ih), Image.Resampling.BILINEAR), master=self.root
        )
        self.canvas.delete("all")
        self.canvas.create_image(*self.offset, image=self.photo, anchor="nw")
        self.draw_boxes()

    def to_native(self, x, y):
        ox, oy = self.offset
        iw, ih = self.drawn_size
        if not (ox <= x < ox + iw and oy <= y < oy + ih):
            return None
        return (round((x - ox) / self.scale), round((y - oy) / self.scale))

    def press(self, e):
        p = self.to_native(e.x, e.y)
        if p is None:
            return
        self.canvas.focus_set()
        self.dragging = True
        self.model.place(*p)
        self.update()
        self.draw_boxes()

    def move(self, e):
        if self.dragging:
            p = self.to_native(e.x, e.y)
            if p is not None:
                self.model.place(*p)
                self.update()
                self.draw_boxes()

    def release(self, e):
        if not self.dragging:
            return
        self.move(e)
        self.dragging = False

    def resize(self, d):
        self.model.regions[self.model.active].resize(d, self.w, self.h)
        self.update()
        self.draw_boxes()

    def nudge(self, dx, dy):
        r = self.model.regions[self.model.active]
        if r.center is not None:
            self.model.place(r.center[0] + dx, r.center[1] + dy)
            self.update()
            self.draw_boxes()

    def draw_boxes(self):
        self.canvas.delete("boxes")
        ox, oy = self.offset
        s = self.scale
        for i, r in enumerate(self.model.regions):
            b = r.bounds(self.w, self.h)
            if b is None:
                continue
            x, y, x1, y1 = b
            x, y, x1, y1 = ox + x * s, oy + y * s, ox + x1 * s, oy + y1 * s
            self.canvas.create_rectangle(
                x,
                y,
                x1,
                y1,
                outline=r.color,
                width=3 if i == self.model.active else 2,
                tags="boxes",
            )
            self.canvas.create_text(
                (x + x1) / 2,
                y - 9,
                text=r.name,
                fill=r.color,
                anchor="s",
                font=("Segoe UI", 10, "bold"),
                tags="boxes",
            )

    def update(self):
        r = self.model.regions[self.model.active]
        for i, b in enumerate(self.buttons):
            x = self.model.regions[i]
            active = i == self.model.active
            b.configure(
                bg=x.color if active else "#ffffff",
                fg="white" if active else INK,
                text=f"{i+1}  {x.name}" + ("  ✓" if x.center is not None else ""),
            )
        self.help.set(
            "1. Clicca al centro del testo bianco. Il riquadro rosso ha dimensione fissa e deve contenere l’indicatore intero."
            if self.model.active == 0
            else "2. Clicca al centro del secondo indicatore. Il riquadro blu deve includere tutto il bollino."
        )
        self.zoom.delete("all")
        b = r.bounds(self.w, self.h)
        if b:
            a = self.image.crop(b)
            z = min(8, 244 / a.width, 164 / a.height)
            self.zoom_photo = ImageTk.PhotoImage(
                a.resize(
                    (max(1, round(a.width * z)), max(1, round(a.height * z))),
                    Image.Resampling.NEAREST,
                ),
                master=self.root,
            )
            self.zoom.create_image(125, 85, image=self.zoom_photo)
        else:
            self.zoom.create_text(125, 85, text="Clicca sul numero", fill="#aaa")
        self.details.set(
            f"{r.name} · {r.width} × {r.height} pixel originali.\n"
            + (
                "Controlla che l’indicatore sia intero e al centro."
                if r.mode == "dark"
                else "Controlla che il bollino sia intero."
            )
        )
        self.confirm.configure(state="normal" if self.model.ready() else "disabled")
        n = sum(x.center is not None for x in self.model.regions)
        self.status.set(
            "Due zone pronte. Verifica le anteprime e conferma."
            if self.model.ready()
            else (
                "I riquadri si sovrappongono."
                if n == 2
                else f"{n}/2 zone posizionate. Seleziona il pulsante dell’altra zona dopo il primo clic."
            )
        )

    def start(self):
        if not self.model.ready():
            return
        data = self.model.data()
        self.root.destroy()
        self.on_ready(data)
