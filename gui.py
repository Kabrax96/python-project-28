"""Tkinter interface of METROMAPS."""

import json
import math
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import messagebox

from backend import LocalBackend
from game import GameSession
from metro_model import to_metres, to_latlon

TITLE = "METROMAPS"
CANVAS_W, CANVAS_H = 840, 580
PANEL_W = 300
SETTINGS_FILE = Path(__file__).parent / "settings.json"


# colour themes
THEMES = {
    "dark": {
        "bg": "#05050f", "panel": "#10103a", "screen": "#05050f", "edge": "#3a3aff",
        "text": "#f2f2ff", "dim": "#7c7cc4", "faint": "#2a2a66",
        "cyan": "#00e5ff", "magenta": "#ff2bd6", "gold": "#ffe600", "green": "#3dff6e",
        "orange": "#ff9f1a", "red": "#ff3355", "button_text": "#05050f",
        "scan": "#0d0d1c", "outside": "#08080d", "city": "#11113a", "arr": "#33507f",
        "river": "#1f6fd0", "city_edge": "#4f74b0", "drawn": "#ffe600", "other": "#3a3a90",
        "halo": "#05050f", "station": "#f2f2ff", "history": "#3dff6e",
        "title": ("#ff2bd6", "#00e5ff", "#ffe600"),
    },
    "light": {
        "bg": "#f4f4f8", "panel": "#ffffff", "screen": "#f1f1f7", "edge": "#2b2bb8",
        "text": "#141428", "dim": "#5f5f8a", "faint": "#d8d8e8",
        "cyan": "#0089a8", "magenta": "#c4008f", "gold": "#b88a00", "green": "#119a45",
        "orange": "#d06a00", "red": "#d1103a", "button_text": "#141428",
        "scan": None, "outside": "#e8e9ed", "city": "#ffffff", "arr": "#b3a796",
        "river": "#9cc7e6", "city_edge": "#6e5b44", "drawn": "#141428", "other": "#c9c9dd",
        "halo": "#ffffff", "station": "#ffffff", "history": "#119a45",
        "title": ("#ffd500", "#00b8d9", "#c4008f"),
    },
}
# (dark, light)
BUTTON_COLORS = {"cyan": ("#00e5ff", "#5fd8ef"), "green": ("#3dff6e", "#5fe08e"),
                 "gold": ("#ffe600", "#ffd84d"), "magenta": ("#ff2bd6", "#ff7ae3")}
T = dict(THEMES["dark"])
THEME_NAME = "dark"

# the central ones are too small for a label
MAX_ZOOM_LEVEL = 3  # x8

NAMED_ARRONDISSEMENTS = {7, 12, 13, 14, 15, 16, 17, 18, 19, 20}

GRADES = [(95, "S", "PERFECT!", "gold"),
          (85, "A", "GREAT!", "green"),
          (70, "B", "GOOD", "cyan"),
          (50, "C", "NOT BAD", "orange"),
          (0, "D", "MISS...", "red")]

# set in init_fonts()
FONT = "Courier"
BODY_FONT = "Courier"
FONT_SCALE = 1.0
PIXEL_FONTS = ("Press Start 2P", "VT323", "Fixedsys", "Monaco", "Consolas", "Courier New", "Courier")


def set_theme(name):
    global THEME_NAME
    THEME_NAME = name if name in THEMES else "dark"
    T.clear()
    T.update(THEMES[THEME_NAME])


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f)
    except OSError:
        pass


def init_fonts():
    """Pick the most 'arcade' fonts installed on this computer."""
    global FONT, BODY_FONT, FONT_SCALE
    families = set(tkfont.families())
    available = [name for name in PIXEL_FONTS if name in families]
    if available:
        FONT = available[0]
        # Press Start 2P has no line spacing
        body = [name for name in available if name != "Press Start 2P"]
        BODY_FONT = body[0] if body else "Courier"
    FONT_SCALE = 0.62 if FONT == "Press Start 2P" else 1.0


def metres_per_pixel(lat, zoom=12):
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** zoom


def font(size, bold=True, body=False):
    if body:
        return (BODY_FONT, size, "bold" if bold else "normal")
    return (FONT, max(7, int(size * FONT_SCALE)), "bold" if bold else "normal")


def grade(score):
    for minimum, letter, comment, key in GRADES:
        if score >= minimum:
            return letter, comment, T[key]
    return GRADES[-1][1], GRADES[-1][2], T[GRADES[-1][3]]


def points(score):
    """Arcade points for one round: 100 % = 1000 points."""
    return int(round(score * 10))


def text_on(hex_color):
    """Black or white text, whichever reads better on a line colour."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#05050f" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


class Command:
    """Callable object storing a function and its arguments."""

    def __init__(self, function, *args):
        self.function = function
        self.args = args

    def __call__(self, *_ignored):
        return self.function(*self.args)


class ArcadeButton(tk.Label):
    """A chunky arcade button. Built on a Label so colours work on every OS."""

    def __init__(self, parent, text, command, color="cyan", size=12, width=None):
        dark_color, light_color = BUTTON_COLORS[color]
        self.color = dark_color if THEME_NAME == "dark" else light_color
        super().__init__(parent, text=text, font=font(size), fg=T["button_text"], bg=self.color,
                         padx=10, pady=6, relief="raised", bd=4, cursor="hand2", width=width)
        self.command = command
        self.enabled = True
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Enter>", lambda _e: self.enabled and self.config(bg=T["text"], fg=T["bg"]))
        self.bind("<Leave>", lambda _e: self.enabled and self.config(bg=self.color, fg=T["button_text"],
                                                                     relief="raised"))

    def _press(self, _event):
        if self.enabled:
            self.config(relief="sunken")

    def _release(self, _event):
        if self.enabled:
            self.config(relief="raised", bg=self.color, fg=T["button_text"])
            self.command()  # may destroy the button, keep it last

    def set_enabled(self, enabled):
        self.enabled = enabled
        if enabled:
            self.config(bg=self.color, fg=T["button_text"], relief="raised", cursor="hand2")
        else:
            self.config(bg=T["faint"], fg=T["dim"], relief="flat", cursor="arrow")


class ArcadeToggle(tk.Label):
    """A [X] / [ ] check box drawn with text."""

    def __init__(self, parent, text, variable, command=None):
        super().__init__(parent, font=font(10), bg=T["panel"], fg=T["cyan"], anchor="w", cursor="hand2")
        self.text = text
        self.variable = variable
        self.command = command
        self.bind("<Button-1>", self.toggle)
        self.refresh()

    def toggle(self, _event=None):
        self.variable.set(not self.variable.get())
        self.refresh()
        if self.command:
            self.command()

    def refresh(self):
        mark = "X" if self.variable.get() else " "
        self.config(text=f"[{mark}] {self.text}")


class MapView:
    """Converts metres <-> canvas pixels around a centre point."""

    def __init__(self, center, metres_per_pixel, width, height):
        self.cx, self.cy = to_metres(*center)
        self.scale = 1 / metres_per_pixel
        self.width, self.height = width, height

    def to_px(self, x, y):
        return (self.width / 2 + (x - self.cx) * self.scale,
                self.height / 2 - (y - self.cy) * self.scale)

    def to_metres(self, px, py):
        return (self.cx + (px - self.width / 2) / self.scale,
                self.cy - (py - self.height / 2) / self.scale)

    def latlon_to_px(self, lat, lon):
        return self.to_px(*to_metres(lat, lon))

    def flat(self, points_m):
        """[(x, y), ...] in metres -> [px0, py0, px1, py1, ...] for the Canvas."""
        coords = []
        for x, y in points_m:
            coords.extend(self.to_px(x, y))
        return coords

    def flat_latlon(self, latlon_list):
        return self.flat([to_metres(lat, lon) for lat, lon in latlon_list])

    def visible_box(self):
        """(xmin, xmax, ymin, ymax) in metres of what is on screen."""
        x0, y1 = self.to_metres(0, 0)
        x1, y0 = self.to_metres(self.width, self.height)
        return x0, x1, y0, y1

    def visible_latlon(self):
        """(lat_min, lat_max, lon_min, lon_max) of what is on screen."""
        x0, x1, y0, y1 = self.visible_box()
        lat0, lon0 = to_latlon(x0, y0)
        lat1, lon1 = to_latlon(x1, y1)
        return lat0, lat1, lon0, lon1

    def is_visible(self, x, y, margin=0):
        px, py = self.to_px(x, y)
        return margin <= px <= self.width - margin and margin <= py <= self.height - margin


def shadow_text(canvas, x, y, text, size, colors, step=3, anchor="center"):
    """Draw text several times with an offset: the classic 90s title look."""
    n = len(colors)
    for i, color in enumerate(colors):
        offset = (n - 1 - i) * step
        canvas.create_text(x + offset, y + offset, text=text, fill=color, font=font(size), anchor=anchor)


def draw_logo(canvas, x, city):
    """METROMAPS in the pixel font with the neon shadow, the city name below."""
    shadow_text(canvas, x, 78, TITLE, 64, T["title"], step=4)
    canvas.create_text(x, 158, text=" ".join(city), fill=T["cyan"], font=font(20))


def draw_scanlines(canvas, width, height, gap=4):
    if T["scan"]:
        for y in range(0, height, gap):
            canvas.create_line(0, y, width, y, fill=T["scan"])


class StartScreen(tk.Frame):
    """Title, player name, screen colour and high-score table."""

    BOX_W = 380

    def __init__(self, app, name=""):
        super().__init__(app.root, bg=T["bg"])
        self.app = app
        self._blink_job = None

        title = tk.Canvas(self, width=1080, height=190, bg=T["bg"], highlightthickness=0)
        title.pack(pady=(24, 4))
        draw_scanlines(title, 1080, 190)
        draw_logo(title, 540, app.network.city_name)

        middle = tk.Frame(self, bg=T["bg"])
        middle.pack(pady=10)
        for column in (0, 1):
            middle.columnconfigure(column, uniform="boxes", minsize=self.BOX_W)
        self._build_setup(middle, name).grid(row=0, column=0, padx=14, sticky="nsew")
        self._build_high_scores(middle).grid(row=0, column=1, padx=14, sticky="nsew")

        self.press = tk.Label(self, text="PRESS ENTER TO START", font=font(18), bg=T["bg"], fg=T["gold"])
        self.press.pack(pady=(22, 8))
        ArcadeButton(self, "START", self.start, color="green", size=16, width=12).pack(pady=(4, 28))

        self.blink()

    def _box(self, parent, heading):
        """Both boxes share this look: same size, border and heading."""
        box = tk.Frame(parent, bg=T["panel"], padx=22, pady=16,
                       highlightthickness=3, highlightbackground=T["cyan"], highlightcolor=T["cyan"])
        tk.Label(box, text=heading, font=font(14), bg=T["panel"], fg=T["cyan"]).pack(anchor="w", pady=(0, 14))
        return box

    def _build_setup(self, parent, name):
        box = self._box(parent, "PLAYER SETUP")
        tk.Label(box, text="NAME", font=font(11), bg=T["panel"], fg=T["dim"]).pack(anchor="w")
        self.name = tk.Entry(box, font=font(16), width=14, bg=T["screen"], fg=T["gold"],
                             insertbackground=T["gold"], relief="flat", highlightthickness=2,
                             highlightcolor=T["gold"], highlightbackground=T["faint"])
        self.name.insert(0, name)
        self.name.pack(anchor="w", pady=(4, 4), ipady=5)
        self.name.focus_set()
        self.name.bind("<KeyRelease>", lambda _e: self.update_profile())
        self.profile = tk.Label(box, font=font(10, body=True), bg=T["panel"], fg=T["green"])
        self.profile.pack(anchor="w", pady=(0, 8))
        self.update_profile()

        row = tk.Frame(box, bg=T["panel"])
        row.pack(anchor="w", pady=(0, 12))
        tk.Label(row, text="SCREEN", font=font(11), bg=T["panel"], fg=T["dim"]).pack(side="left", padx=(0, 10))
        for theme in ("dark", "light"):
            selected = theme == THEME_NAME
            lbl = tk.Label(row, text=f"[{theme.upper()}]" if selected else f" {theme.upper()} ",
                           font=font(11), bg=T["panel"], fg=T["gold"] if selected else T["dim"], cursor="hand2")
            lbl.bind("<Button-1>", Command(self.app.set_theme, theme))
            lbl.pack(side="left", padx=4)

        for line, color in (("16 LINES · RANDOM ORDER", T["text"]),
                            ("DRAW EACH LINE ON THE MAP", T["dim"]),
                            ("UP TO 1000 PTS PER LINE", T["dim"])):
            tk.Label(box, text=line, font=font(11), bg=T["panel"], fg=color).pack(anchor="w", pady=3)
        return box

    def _build_high_scores(self, parent):
        box = self._box(parent, "HIGH SCORES")
        top = self.app.backend.top_games(self.app.network.city_name, 5)
        colors = [T["gold"], T["text"], T["text"], T["dim"], T["dim"]]
        for rank in range(5):
            name, pts = top[rank] if rank < len(top) else ("---", 0)
            row = f"{rank + 1}.  {name[:8]:<8}  {pts:06d}"
            tk.Label(box, text=row, font=font(13), bg=T["panel"], fg=colors[rank]).pack(anchor="w", pady=5)
        return box

    def update_profile(self):
        """Show the saved profile of the name being typed."""
        name = self.name.get().strip().upper()[:12]
        summary = self.app.backend.player_summary(name, self.app.network.city_name) if name else None
        if summary is None:
            self.profile.config(text="NEW PLAYER" if name else "", fg=T["dim"])
        else:
            practice = " ".join(f"L{lid}" for lid, _score in summary["weakest"])
            games = f"{summary['games']} GAME" + ("S" if summary["games"] != 1 else "")
            self.profile.config(text=f"BEST {summary['best']:06d} · {games} · PRACTICE {practice}",
                                fg=T["green"])

    def blink(self):
        current = self.press.cget("fg")
        self.press.config(fg=T["bg"] if current == T["gold"] else T["gold"])
        self._blink_job = self.after(520, self.blink)

    def destroy(self):
        if self._blink_job:
            self.after_cancel(self._blink_job)
        super().destroy()

    def start(self):
        self.app.start_game(GameSession(self.app.network, self.name.get()))


class GameScreen(tk.Frame):
    """HUD, the map, the drawing tools and the result panel."""

    def __init__(self, app, session, strokes=None, view_state=None):
        super().__init__(app.root, bg=T["bg"])
        self.app = app
        self.session = session
        self.network = app.network
        self.strokes = strokes or []  # lists of (x, y) in metres
        self.current = None
        self.current_item = None
        center = self.network.map_center
        self.base_mpp = metres_per_pixel(center[0])
        self.base_view = MapView(center, self.base_mpp, CANVAS_W, CANVAS_H)  # full view, used for the score
        self.view = self.base_view
        self.zoom_level = 0
        self.pan_start = None
        self.last_wheel = 0
        if view_state:  # keep the zoom after a theme switch
            self.zoom_level, cx, cy = view_state
            if self.zoom_level:
                self.view = MapView(center, self.base_mpp / 2 ** self.zoom_level, CANVAS_W, CANVAS_H)
                self.view.cx, self.view.cy = cx, cy
        self.game_over = False
        self.jobs = []
        self.high_score = app.backend.high_score(session.city)

        self.show_hint = app.options["hint"]
        self.show_names = app.options["names"]
        self.show_others = app.options["others"]

        self.hud = tk.Canvas(self, width=CANVAS_W + PANEL_W + 30, height=40, bg=T["bg"], highlightthickness=0)
        self.hud.grid(row=0, column=0, columnspan=2, padx=12, pady=(10, 0))
        self._build_canvas()
        self._build_panel()
        self.start_round(keep_strokes=True)
        self._restore_history()

    def _build_canvas(self):
        self.canvas = tk.Canvas(self, width=CANVAS_W, height=CANVAS_H, bg=T["outside"],
                                highlightthickness=3, highlightbackground=T["edge"], cursor="crosshair")
        self.canvas.grid(row=1, column=0, padx=(12, 6), pady=8, sticky="n")
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        # wheel = zoom, right drag = move
        self.canvas.bind("<MouseWheel>", self.on_wheel)
        self.canvas.bind("<Button-4>", self.on_wheel)  # linux
        self.canvas.bind("<Button-5>", self.on_wheel)
        for button in (2, 3):
            self.canvas.bind(f"<ButtonPress-{button}>", self.on_pan_start)
            self.canvas.bind(f"<B{button}-Motion>", self.on_pan)
            self.canvas.bind(f"<ButtonRelease-{button}>", self.on_pan_end)

    def _build_panel(self):
        p = tk.Frame(self, bg=T["panel"], width=PANEL_W, height=CANVAS_H, padx=14, pady=12,
                     highlightthickness=3, highlightbackground=T["edge"])
        p.grid(row=1, column=1, sticky="n", padx=(6, 12), pady=8)
        p.pack_propagate(False)

        self.stage_label = tk.Label(p, font=font(12), bg=T["panel"], fg=T["magenta"])
        self.stage_label.pack(anchor="w")

        title = tk.Frame(p, bg=T["panel"])
        title.pack(anchor="w", pady=(8, 4))
        self.badge = tk.Canvas(title, width=50, height=50, bg=T["panel"], highlightthickness=0)
        self.badge.pack(side="left")
        self.prompt = tk.Label(title, font=font(17), bg=T["panel"], fg=T["text"], justify="left")
        self.prompt.pack(side="left", padx=8)

        self.hint = tk.Label(p, font=font(10, body=True), bg=T["panel"], fg=T["cyan"],
                             wraplength=PANEL_W - 34, justify="left")
        self.hint.pack(anchor="w")
        self.facts = tk.Label(p, font=font(10, body=True), bg=T["panel"], fg=T["dim"], justify="left",
                              wraplength=PANEL_W - 34)
        self.facts.pack(anchor="w", pady=(2, 8))

        self.clear_btn = ArcadeButton(p, "CLEAR [C]", self.clear, color="cyan", size=12)
        self.clear_btn.pack(fill="x", pady=2)
        self.next_btn = ArcadeButton(p, "NEXT LINE [ENTER]", self.enter_pressed, color="gold", size=12)
        self.next_btn.pack(fill="x", pady=(4, 2))

        tk.Label(p, text="HELP", font=font(10), bg=T["panel"], fg=T["dim"]).pack(anchor="w", pady=(10, 2))
        for text, var, command in (("SHOW TERMINI", self.show_hint, self.redraw),
                                   ("PLACE NAMES", self.show_names, self.redraw),
                                   ("OTHER LINES (EASY)", self.show_others, self.redraw)):
            ArcadeToggle(p, text, var, command=command).pack(fill="x")
        zoom_row = tk.Frame(p, bg=T["panel"])
        zoom_row.pack(anchor="w", pady=(6, 0))
        tk.Label(zoom_row, text="ZOOM", font=font(10), bg=T["panel"], fg=T["cyan"]).pack(side="left", padx=(0, 8))
        ArcadeButton(zoom_row, "-", Command(self.zoom_at, -1), color="cyan", size=10).pack(side="left", padx=2)
        ArcadeButton(zoom_row, "+", Command(self.zoom_at, +1), color="cyan", size=10).pack(side="left", padx=2)
        ArcadeButton(zoom_row, "RESET", Command(self.zoom_at, -MAX_ZOOM_LEVEL), color="cyan", size=10).pack(side="left", padx=2)

        result = tk.Frame(p, bg=T["screen"], padx=10, pady=4, highlightthickness=2, highlightbackground=T["faint"])
        result.pack(fill="x", pady=(10, 0))
        top = tk.Frame(result, bg=T["screen"])
        top.pack(fill="x")
        self.grade_label = tk.Label(top, font=font(32), bg=T["screen"], fg=T["dim"], width=2)
        self.grade_label.pack(side="left")
        right = tk.Frame(top, bg=T["screen"])
        right.pack(side="left", padx=6)
        self.score_label = tk.Label(right, font=font(22), bg=T["screen"], fg=T["dim"])
        self.score_label.pack(anchor="w")
        self.comment_label = tk.Label(right, font=font(11), bg=T["screen"], fg=T["dim"])
        self.comment_label.pack(anchor="w")
        self.detail_label = tk.Label(result, font=font(10, body=True), bg=T["screen"], fg=T["dim"], justify="left")
        self.detail_label.pack(anchor="w", pady=(2, 0))

        self.history = tk.Listbox(p, height=3, font=font(11, body=True), bg=T["screen"], fg=T["history"],
                                  bd=0, highlightthickness=0, selectbackground=T["screen"],
                                  selectforeground=T["history"], activestyle="none")
        self.history.pack(fill="x", pady=(6, 0))

        self.end_buttons = tk.Frame(p, bg=T["panel"])
        ArcadeButton(self.end_buttons, "PLAY AGAIN", self.play_again, color="green", size=12).pack(fill="x", pady=2)
        ArcadeButton(self.end_buttons, "BACK", self.app.show_start, color="cyan", size=12).pack(fill="x", pady=(4, 2))

        tk.Label(self, text="DRAG TO DRAW  ·  SCROLL ZOOM  ·  RIGHT-DRAG MOVE  ·  Z UNDO  ·  ENTER CHECK / NEXT  ·  T LIGHT/DARK",
                 bg=T["bg"], fg=T["dim"], font=font(9)).grid(row=2, column=0, columnspan=2, pady=(0, 6))

    def draw_hud(self):
        h = self.hud
        h.delete("all")
        total = self.session.total_points()
        hi = max(self.high_score, total)
        width = int(h.cget("width"))
        h.create_text(4, 20, anchor="w", text=f"1UP {self.session.player[:8]}", fill=T["cyan"], font=font(14))
        h.create_text(width / 2, 20, text=f"SCORE {total:06d}", fill=T["text"], font=font(14))
        h.create_text(width - 4, 20, anchor="e", text=f"HI {hi:06d}", fill=T["gold"], font=font(14))

    def start_round(self, keep_strokes=False):
        line = self.session.current_line
        if not keep_strokes:
            self.strokes = []
        self.stage_label.config(text=f"STAGE {self.session.round_number:02d}/{self.session.total_rounds:02d}")
        self.prompt.config(text=f"DRAW LINE {line.line_id}")
        self.badge.delete("all")
        self.badge.create_rectangle(3, 3, 47, 47, fill=line.color, outline=T["text"], width=2)
        self.badge.create_text(25, 25, text=line.line_id, fill=text_on(line.color),
                               font=font(16 if len(line.line_id) < 3 else 10))
        facts = f"{len(line)} STATIONS · {line.length_km():.1f} KM"
        if any(not self.base_view.is_visible(s.x, s.y) for s in line.stations):
            facts += "\nONLY THE PART ON THE MAP COUNTS"
        self.facts.config(text=facts)
        self.grade_label.config(text="?", fg=T["faint"])
        self.score_label.config(text="---", fg=T["dim"])
        self.comment_label.config(text="READY?", fg=T["dim"])
        self.detail_label.config(text="DRAW THE LINE, THEN\nPRESS NEXT LINE TO CHECK IT.")
        if self.session.round_submitted():
            self.show_result(self.session.results[-1], animate=False)
        self.draw_hud()
        self.update_buttons()
        self.redraw()

    def _restore_history(self):
        for r in self.session.results:
            letter = grade(r.score)[0]
            self.history.insert("end", f"L{r.line_id:<5}{letter}  {points(r.score):>5} PTS")
        self.history.see("end")
        if self.session.round_submitted() and self.session.index == self.session.total_rounds - 1:
            self.game_over = True
            self.show_end_buttons()
            self.blink_game_over(True)
            self.update_buttons()
            self.redraw()

    def update_hint(self):
        line = self.session.current_line
        if self.show_hint.get():
            ends = [s.name.upper() for s in line.termini]
            self.hint.config(text=f"FROM {ends[0]}\nTO {' / '.join(ends[1:])}")
        else:
            self.hint.config(text="TERMINI HIDDEN")

    def enter_pressed(self):
        """NEXT LINE: the first press checks the drawing, the second one moves on."""
        if self.game_over:
            return
        if self.session.round_submitted():
            self.next_round()
        else:
            self.submit()

    def submit(self):
        if self.session.round_submitted() or not self.strokes:
            return
        result = self.session.submit(self.strokes, clip_box=self.base_view.visible_box())
        letter = grade(result.score)[0]
        self.history.insert("end", f"L{result.line_id:<5}{letter}  {points(result.score):>5} PTS")
        self.history.see("end")
        self.show_result(result, animate=True)
        if self.session.index == self.session.total_rounds - 1:
            self.finish()
        self.draw_hud()
        self.update_buttons()
        self.redraw()

    def show_result(self, result, animate):
        letter, comment, color = grade(result.score)
        self.detail_label.config(text=f"PRECISION {result.precision:5.1f}%\n"
                                      f"COVERAGE  {result.coverage:5.1f}%\n"
                                      f"DEVIATION {result.deviation_m} M · +{points(result.score)} PTS")
        start = 0.0 if animate else result.score
        self.animate_score(start, result.score, letter, comment, color)

    def animate_score(self, value, target, letter, comment, color):
        """Count the percentage up like an arcade bonus counter."""
        value = min(target, value + max(1.5, target / 22))
        self.score_label.config(text=f"{value:5.1f}%", fg=T["text"])
        if value < target:
            self.jobs.append(self.after(28, self.animate_score, value, target, letter, comment, color))
        else:
            self.grade_label.config(text=letter, fg=color)
            self.score_label.config(fg=color)
            self.comment_label.config(text=comment, fg=color)

    def show_end_buttons(self):
        """Game over: PLAY AGAIN / BACK take the place of CLEAR / NEXT LINE."""
        self.clear_btn.pack_forget()
        self.next_btn.pack_forget()
        self.end_buttons.pack(fill="x", after=self.facts)

    def play_again(self):
        self.app.start_game(GameSession(self.network, self.session.player))

    def next_round(self):
        if not self.session.round_submitted() or self.session.index >= self.session.total_rounds - 1:
            return
        self.session.next_round()
        self.start_round()

    def finish(self):
        self.game_over = True
        report = self.app.backend.record_game(self.session)
        self.session.report = report
        if not report.saved:
            messagebox.showwarning(TITLE, f"Could not save the score ({report.error}).")
        self.show_end_buttons()
        self.blink_game_over(True)

    def blink_game_over(self, visible):
        self.canvas.itemconfigure("blink", state="normal" if visible else "hidden")
        self.jobs.append(self.after(500, self.blink_game_over, not visible))

    def destroy(self):
        for job in self.jobs:
            self.after_cancel(job)
        super().destroy()

    def update_buttons(self):
        done = self.session.round_submitted()
        self.clear_btn.set_enabled(not done and bool(self.strokes))
        self.next_btn.set_enabled(not self.game_over and (done or bool(self.strokes)))
        self.canvas.config(cursor="arrow" if done else "crosshair")

    def on_press(self, event):
        if self.session.round_submitted():
            return
        self.current = [self.view.to_metres(event.x, event.y)]
        self.current_item = self._stroke_items([event.x, event.y, event.x, event.y])

    def on_drag(self, event):
        if self.current is None:
            return
        self.current.append(self.view.to_metres(event.x, event.y))
        coords = self.view.flat(self.current)
        for item in self.current_item:
            self.canvas.coords(item, *coords)

    def on_release(self, _event):
        if self.current is None:
            return
        if len(self.current) >= 3:
            self.strokes.append(self.current)
        else:
            for item in self.current_item:
                self.canvas.delete(item)
        self.current, self.current_item = None, None
        self.update_buttons()

    def _stroke_items(self, coords):
        """A drawn stroke in the colour of the line, with a thin contrasting edge."""
        color = self.session.current_line.color
        edge = self.canvas.create_line(*coords, fill=T["text"], width=6, capstyle="round",
                                       joinstyle="round", smooth=True)
        core = self.canvas.create_line(*coords, fill=color, width=4, capstyle="round",
                                       joinstyle="round", smooth=True)
        return edge, core

    def undo(self):
        if self.strokes and not self.session.round_submitted():
            self.strokes.pop()
            self.update_buttons()
            self.redraw()

    def clear(self):
        if not self.session.round_submitted():
            self.strokes = []
            self.update_buttons()
            self.redraw()

    def zoom_at(self, step, px=CANVAS_W / 2, py=CANVAS_H / 2):
        """Zoom in (step > 0) or out, keeping the point under (px, py) in place."""
        level = min(max(self.zoom_level + step, 0), MAX_ZOOM_LEVEL)
        if level == self.zoom_level:
            return
        mx, my = self.view.to_metres(px, py)
        self.zoom_level = level
        view = MapView(self.network.map_center, self.base_mpp / 2 ** level, CANVAS_W, CANVAS_H)
        view.cx = mx - (px - CANVAS_W / 2) / view.scale
        view.cy = my + (py - CANVAS_H / 2) / view.scale
        self.view = view if level else self.base_view
        self._keep_inside()
        self.map_moved()

    def _keep_inside(self):
        """The centre of the screen must stay over the whole-Paris map."""
        x0, x1, y0, y1 = self.base_view.visible_box()
        self.view.cx = min(max(self.view.cx, x0), x1)
        self.view.cy = min(max(self.view.cy, y0), y1)

    def map_moved(self):
        self.redraw()

    def on_wheel(self, event):
        if event.time - self.last_wheel < 250:  # trackpads send a lot of events
            return
        self.last_wheel = event.time
        up = event.num == 4 or getattr(event, "delta", 0) > 0
        self.zoom_at(1 if up else -1, event.x, event.y)

    def on_pan_start(self, event):
        self.pan_start = (event.x, event.y, self.view.cx, self.view.cy)

    def on_pan(self, event):
        if self.pan_start is None or self.zoom_level == 0:
            return
        x0, y0, cx, cy = self.pan_start
        self.view.cx = cx - (event.x - x0) / self.view.scale
        self.view.cy = cy + (event.y - y0) / self.view.scale
        self._keep_inside()
        self.redraw()

    def on_pan_end(self, _event):
        self.pan_start = None

    def redraw(self):
        c = self.canvas
        c.delete("all")
        self.update_hint()
        draw_scanlines(c, CANVAS_W, CANVAS_H)
        self._draw_map()
        if self.show_others.get():
            for lid in self.network.line_ids():
                if lid != self.session.current_line.line_id:
                    for branch in self.network.get(lid).branch_points():
                        c.create_line(*self.view.flat(branch), fill=T["other"], width=2)
        if self.session.round_submitted():
            self._draw_real_line()
            for stroke in self.strokes:
                c.create_line(*self.view.flat(stroke), fill=T["text"], width=2, dash=(6, 4),
                              capstyle="round", joinstyle="round", smooth=True)
        else:
            for stroke in self.strokes:
                self._stroke_items(self.view.flat(stroke))
        self._draw_status()
        if self.game_over:
            self._draw_game_over()

    def _draw_map(self):
        """Paris and its 20 arrondissements. The suburbs stay plain."""
        c, bg, v = self.canvas, self.network.background, self.view
        for arr in bg.get("arrondissements", []):
            for ring in arr["rings"]:
                c.create_polygon(*v.flat_latlon(ring), fill=T["city"], outline="")
        for river, width in (("seine", 7), ("marne", 5)):
            for part in bg.get(river, []):
                c.create_line(*v.flat_latlon(part), fill=T["river"], width=width,
                              capstyle="round", joinstyle="round", smooth=True)
        for arr in bg.get("arrondissements", []):
            for ring in arr["rings"]:
                c.create_line(*v.flat_latlon(ring), fill=T["arr"], width=1)
        for ring in bg.get("paris_outline", []):
            c.create_polygon(*v.flat_latlon(ring), fill="", outline=T["city_edge"], width=2)

        names = self.show_names.get() and not self.session.round_submitted()
        for arr in bg.get("arrondissements", []):
            px, py = v.latlon_to_px(*arr["label"])
            c.create_text(px, py, text=str(arr["num"]), fill=T["dim"], font=font(12))
            if names and arr["num"] in NAMED_ARRONDISSEMENTS:
                c.create_text(px, py + 13, text=arr["name"], fill=T["dim"], font=font(8, body=True))
        if names:
            for name, lat, lon in bg.get("places", []):
                px, py = v.latlon_to_px(lat, lon)
                if 40 < px < CANVAS_W - 40 and 10 < py < CANVAS_H - 10:
                    c.create_text(px, py, text=name, fill=T["dim"], font=font(8, body=True))

    def _draw_real_line(self):
        c, line = self.canvas, self.session.current_line
        for branch in line.branch_points():
            coords = self.view.flat(branch)
            c.create_line(*coords, fill=T["halo"], width=10, capstyle="round", joinstyle="round")
            c.create_line(*coords, fill=line.color, width=5, capstyle="round", joinstyle="round")
        ends = line.termini
        for s in line.stations:
            px, py = self.view.to_px(s.x, s.y)
            r = 4 if s in ends else 3
            c.create_rectangle(px - r, py - r, px + r, py + r, fill=T["station"], outline=line.color, width=2)
        for s in ends:
            px, py = self.view.to_px(s.x, s.y)
            label = s.name.upper()
            if not self.view.is_visible(s.x, s.y, margin=6):
                px = min(max(px, 8), CANVAS_W - 8)
                py = min(max(py, 12), CANVAS_H - 12)
                label = f"> {label}"
            anchor = "e" if px > CANVAS_W - 200 else "w"
            dx = -9 if anchor == "e" else 9
            c.create_text(px + dx + 1, py + 1, text=label, anchor=anchor, fill=T["halo"], font=font(9))
            c.create_text(px + dx, py, text=label, anchor=anchor, fill=T["text"], font=font(9))

    def _draw_status(self):
        c = self.canvas
        if self.zoom_level:
            c.create_text(10, 10, anchor="nw", text=f"ZOOM x{2 ** self.zoom_level}  ·  RIGHT-DRAG TO MOVE",
                          fill=T["dim"], font=font(9))
    def _draw_game_over(self):
        c = self.canvas
        x0, y0, x1, y1 = CANVAS_W / 2 - 230, 18, CANVAS_W / 2 + 230, 162
        c.create_rectangle(x0, y0, x1, y1, fill=T["screen"], outline=T["red"], width=3)
        shadow_text(c, CANVAS_W / 2, 60, "GAME OVER", 34, (T["magenta"], T["red"]), step=3)
        total = self.session.total_points()
        c.create_text(CANVAS_W / 2, 100, text=f"FINAL SCORE {total:06d}", fill=T["text"], font=font(16))
        report = getattr(self.session, "report", None)
        if report is None or not report.saved:
            line2, color = f"AVERAGE {self.session.average_score():.1f}%", T["cyan"]
        elif report.high_score:
            line2, color = "NEW HIGH SCORE!", T["gold"]
        elif report.personal_best:
            line2, color = "NEW PERSONAL BEST!", T["green"]
        else:
            line2, color = f"AVERAGE {self.session.average_score():.1f}%", T["cyan"]
        c.create_text(CANVAS_W / 2, 128, text=line2, fill=color, font=font(14), tags="blink")
        if report is not None and report.saved:
            c.create_text(CANVAS_W / 2, 150, text=f"RANK #{report.rank} OF {report.total_games} GAMES",
                          fill=T["dim"], font=font(10))


class MetroApp:
    """Owns the window, the settings and switches between the screens."""

    def __init__(self, network, backend=None):
        self.network = network
        self.backend = backend or LocalBackend()
        self.settings = load_settings()
        set_theme(self.settings.get("theme", "dark"))
        self.root = tk.Tk()
        init_fonts()
        self.root.title(TITLE)
        self.root.resizable(False, False)
        self.screen = None
        saved = self.settings.get("help", {})
        self.options = {key: tk.BooleanVar(value=saved.get(key, default))
                        for key, default in (("hint", True), ("names", True),
                                             ("others", False))}

        # shortcuts (only during a game)
        def in_game(action):
            def handler(_event):
                if isinstance(self.screen, GameScreen):
                    action()
            return handler

        shortcuts = {"z": lambda: self.screen.undo(),
                     "c": lambda: self.screen.clear(),
                     "n": lambda: self.screen.enter_pressed(),
                     "t": lambda: self.set_theme("light" if THEME_NAME == "dark" else "dark"),
                     "<plus>": lambda: self.screen.zoom_at(+1),
                     "<equal>": lambda: self.screen.zoom_at(+1),
                     "<minus>": lambda: self.screen.zoom_at(-1),
                     "0": lambda: self.screen.zoom_at(-MAX_ZOOM_LEVEL)}
        for key, action in shortcuts.items():
            self.root.bind(key, in_game(action))
        self.root.bind("<Return>", self.on_enter)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.show_start()

    def on_enter(self, _event):
        if isinstance(self.screen, StartScreen):
            self.screen.start()
        elif isinstance(self.screen, GameScreen):
            self.screen.enter_pressed()

    def set_theme(self, name):
        """Switch light/dark and rebuild the current screen with the same state."""
        set_theme(name)
        self.settings["theme"] = THEME_NAME
        save_settings(self.settings)
        if isinstance(self.screen, GameScreen):
            old = self.screen
            state = (old.zoom_level, old.view.cx, old.view.cy)
            self._switch(GameScreen(self, old.session, old.strokes, view_state=state))
        else:
            name_typed = self.screen.name.get() if isinstance(self.screen, StartScreen) else ""
            self._switch(StartScreen(self, name_typed))

    def _switch(self, screen):
        if self.screen is not None:
            self.screen.destroy()
        self.root.configure(bg=T["bg"])
        self.screen = screen
        self.screen.pack(fill="both", expand=True)

    def show_start(self):
        self._switch(StartScreen(self))

    def start_game(self, session):
        self._switch(GameScreen(self, session))

    def quit(self):
        self.settings["help"] = {key: var.get() for key, var in self.options.items()}
        save_settings(self.settings)
        self.root.destroy()

    def run(self):
        self.root.mainloop()
