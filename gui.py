"""Tkinter interface (first version)."""

import tkinter as tk

from game import GameSession
from metro_model import to_metres
from scoring import verdict
import stats

CANVAS_W, CANVAS_H = 760, 640
FONT = "Courier"

BG = "#05050f"
PANEL = "#10103a"
TEXT = "#f2f2ff"
DIM = "#7c7cc4"
CYAN = "#00e5ff"
YELLOW = "#ffe600"
CITY = "#11113a"
ARR = "#33507f"
RIVER = "#1f6fd0"

# lat_min, lat_max, lon_min, lon_max
MAP_BOUNDS = (48.718, 48.958, 2.105, 2.605)


class MapView:
    """metres <-> pixels"""

    def __init__(self, bounds, width, height, margin=10):
        lat0, lat1, lon0, lon1 = bounds
        x0, y0 = to_metres(lat0, lon0)
        x1, y1 = to_metres(lat1, lon1)
        self.scale = min((width - 2 * margin) / (x1 - x0), (height - 2 * margin) / (y1 - y0))
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.width, self.height = width, height

    def to_px(self, x, y):
        return (self.width / 2 + (x - self.cx) * self.scale,
                self.height / 2 - (y - self.cy) * self.scale)

    def to_metres(self, px, py):
        return (self.cx + (px - self.width / 2) / self.scale,
                self.cy - (py - self.height / 2) / self.scale)

    def flat(self, points):
        coords = []
        for x, y in points:
            coords.extend(self.to_px(x, y))
        return coords

    def flat_latlon(self, latlon_list):
        return self.flat([to_metres(lat, lon) for lat, lon in latlon_list])


class StartScreen(tk.Frame):

    def __init__(self, app):
        super().__init__(app.root, bg=BG)
        self.app = app

        tk.Label(self, text="METROMAPS", font=(FONT, 48, "bold"), bg=BG, fg=YELLOW).pack(pady=(50, 5))
        tk.Label(self, text="PARIS", font=(FONT, 18, "bold"), bg=BG, fg=CYAN).pack(pady=(0, 30))

        tk.Label(self, text="Name:", font=(FONT, 14), bg=BG, fg=TEXT).pack()
        self.name = tk.Entry(self, font=(FONT, 16), width=14)
        self.name.pack(pady=5)
        self.name.focus_set()
        tk.Button(self, text="START", font=(FONT, 14, "bold"), width=12, command=self.start).pack(pady=15)

        tk.Label(self, text="HIGH SCORES", font=(FONT, 14, "bold"), bg=BG, fg=CYAN).pack(pady=(20, 5))
        top = stats.top_games(5)
        if not top:
            tk.Label(self, text="no games yet", font=(FONT, 12), bg=BG, fg=DIM).pack()
        for rank, (name, pts) in enumerate(top, start=1):
            tk.Label(self, text=f"{rank}. {name:<10} {pts:06d}", font=(FONT, 13), bg=BG, fg=TEXT).pack()

    def start(self):
        self.app.start_game(GameSession(self.app.network, self.name.get()))


class GameScreen(tk.Frame):

    def __init__(self, app, session):
        super().__init__(app.root, bg=BG)
        self.app = app
        self.session = session
        self.network = app.network
        self.view = MapView(MAP_BOUNDS, CANVAS_W, CANVAS_H)
        self.strokes = []
        self.current = None
        self.current_item = None

        self.canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H, bg="#08080d", highlightthickness=0)
        self.canvas.grid(row=0, column=0, padx=10, pady=10)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        p = tk.Frame(self, bg=PANEL, padx=12, pady=12)
        p.grid(row=0, column=1, sticky="n", padx=(0, 10), pady=10)
        self.stage = tk.Label(p, font=(FONT, 12, "bold"), bg=PANEL, fg=CYAN)
        self.stage.pack(anchor="w")
        self.prompt = tk.Label(p, font=(FONT, 20, "bold"), bg=PANEL, fg=TEXT)
        self.prompt.pack(anchor="w", pady=5)
        self.hint = tk.Label(p, font=(FONT, 10), bg=PANEL, fg=DIM, justify="left", wraplength=260)
        self.hint.pack(anchor="w")

        tk.Button(p, text="Clear", width=20, command=self.clear).pack(pady=(15, 3))
        self.next_btn = tk.Button(p, text="Check", width=20, command=self.enter_pressed)
        self.next_btn.pack(pady=3)

        self.score_label = tk.Label(p, font=(FONT, 28, "bold"), bg=PANEL, fg=TEXT)
        self.score_label.pack(anchor="w", pady=(15, 0))
        self.result_label = tk.Label(p, font=(FONT, 10), bg=PANEL, fg=DIM, justify="left")
        self.result_label.pack(anchor="w")
        self.total_label = tk.Label(p, font=(FONT, 12, "bold"), bg=PANEL, fg=YELLOW)
        self.total_label.pack(anchor="w", pady=(10, 0))
        self.again_btn = tk.Button(p, text="Play again", width=20, command=app.show_start)

        self.start_round()

    def start_round(self):
        line = self.session.current_line
        self.strokes = []
        self.stage.config(text=f"STAGE {self.session.round_number}/{self.session.total_rounds}")
        self.prompt.config(text=f"Draw line {line.line_id}", fg=line.color)
        ends = [s.name for s in line.termini]
        self.hint.config(text=f"{ends[0]} - {' / '.join(ends[1:])}")
        self.score_label.config(text="")
        self.result_label.config(text="")
        self.next_btn.config(text="Check")
        self.redraw()

    def enter_pressed(self):
        if self.session.is_over():
            return
        if self.session.round_submitted():
            if self.session.index < self.session.total_rounds - 1:
                self.session.next_round()
                self.start_round()
        else:
            self.submit()

    def submit(self):
        if not self.strokes:
            return
        r = self.session.submit(self.strokes)
        self.score_label.config(text=f"{r.score:.1f}%")
        self.result_label.config(text=f"{verdict(r.score)}\nprecision {r.precision}%\n"
                                      f"coverage {r.coverage}%\ndeviation {r.deviation_m} m")
        self.total_label.config(text=f"TOTAL {self.session.total_points()}")
        self.next_btn.config(text="Next line")
        if self.session.index == self.session.total_rounds - 1:
            stats.save_session(self.session)
            self.total_label.config(text=f"GAME OVER\nTOTAL {self.session.total_points()}")
            self.next_btn.pack_forget()
            self.again_btn.pack(pady=10)
        self.redraw()

    def on_press(self, event):
        if self.session.round_submitted():
            return
        self.current = [self.view.to_metres(event.x, event.y)]
        color = self.session.current_line.color
        self.current_item = self.canvas.create_line(event.x, event.y, event.x, event.y, fill=color, width=4)

    def on_drag(self, event):
        if self.current is None:
            return
        self.current.append(self.view.to_metres(event.x, event.y))
        self.canvas.coords(self.current_item, *self.view.flat(self.current))

    def on_release(self, _event):
        if self.current and len(self.current) > 2:
            self.strokes.append(self.current)
        self.current = None

    def clear(self):
        if not self.session.round_submitted():
            self.strokes = []
            self.redraw()

    def redraw(self):
        c = self.canvas
        c.delete("all")
        bg = self.network.background
        for arr in bg["arrondissements"]:
            for ring in arr["rings"]:
                c.create_polygon(*self.view.flat_latlon(ring), fill=CITY, outline=ARR)
        for part in bg["seine"] + bg["marne"]:
            c.create_line(*self.view.flat_latlon(part), fill=RIVER, width=4)
        for arr in bg["arrondissements"]:
            px, py = self.view.to_px(*to_metres(*arr["label"]))
            c.create_text(px, py, text=str(arr["num"]), fill=DIM, font=(FONT, 9))

        line = self.session.current_line
        for stroke in self.strokes:
            c.create_line(*self.view.flat(stroke), fill=line.color, width=4)
        if self.session.round_submitted():
            for branch in line.branch_points():
                c.create_line(*self.view.flat(branch), fill=TEXT, width=2, dash=(4, 2))
            for s in line.stations:
                px, py = self.view.to_px(s.x, s.y)
                c.create_oval(px - 3, py - 3, px + 3, py + 3, fill=TEXT, outline="")


class MetroApp:

    def __init__(self, network):
        self.network = network
        self.root = tk.Tk()
        self.root.title("METROMAPS")
        self.root.configure(bg=BG)
        self.screen = None
        self.root.bind("<Return>", self.on_enter)
        self.show_start()

    def on_enter(self, _event):
        if isinstance(self.screen, StartScreen):
            self.screen.start()
        else:
            self.screen.enter_pressed()

    def _switch(self, screen):
        if self.screen is not None:
            self.screen.destroy()
        self.screen = screen
        self.screen.pack(fill="both", expand=True)

    def show_start(self):
        self._switch(StartScreen(self))

    def start_game(self, session):
        self._switch(GameScreen(self, session))

    def run(self):
        self.root.mainloop()
