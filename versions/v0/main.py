"""METROMAPS V0: draw a random metro line, get a score."""

import random
import tkinter as tk

from metro import load_lines, to_metres
from scoring import score

W, H = 700, 600
LAT0, LAT1, LON0, LON1 = 48.80, 48.92, 2.22, 2.48

lines, background = load_lines()
x0, y0 = to_metres(LAT0, LON0)
x1, y1 = to_metres(LAT1, LON1)
scale = min(W / (x1 - x0), H / (y1 - y0))


def to_px(x, y):
    return (x - x0) * scale, H - (y - y0) * scale


def to_m(px, py):
    return px / scale + x0, (H - py) / scale + y0


root = tk.Tk()
root.title("METROMAPS v0")
canvas = tk.Canvas(root, width=W, height=H, bg="white")
canvas.pack(side="left")
panel = tk.Frame(root, padx=10)
panel.pack(side="left", fill="y")
title = tk.Label(panel, font=("Courier", 18, "bold"))
title.pack(pady=10)
result = tk.Label(panel, font=("Courier", 14))
result.pack(pady=10)

state = {"line": None, "strokes": [], "current": None}


def draw_map():
    canvas.delete("all")
    for arr in background["arrondissements"]:
        for ring in arr["rings"]:
            pts = []
            for lat, lon in ring:
                pts.extend(to_px(*to_metres(lat, lon)))
            canvas.create_polygon(pts, fill="", outline="grey")


def new_line():
    state["line"] = random.choice(list(lines))
    state["strokes"] = []
    title.config(text=f"Draw line {state['line']}")
    result.config(text="")
    draw_map()


def press(event):
    state["current"] = [to_m(event.x, event.y)]


def drag(event):
    if state["current"] is None:
        return
    px, py = to_px(*state["current"][-1])
    canvas.create_line(px, py, event.x, event.y, width=3)
    state["current"].append(to_m(event.x, event.y))


def release(event):
    if state["current"] and len(state["current"]) > 1:
        state["strokes"].append(state["current"])
    state["current"] = None


def check():
    if not state["strokes"]:
        return
    line = lines[state["line"]]
    for branch in line["branches"]:
        pts = []
        for x, y in branch:
            pts.extend(to_px(x, y))
        canvas.create_line(pts, fill=line["color"], width=4)
    result.config(text=f"{score(state['strokes'], line['branches']):.1f} %")


canvas.bind("<ButtonPress-1>", press)
canvas.bind("<B1-Motion>", drag)
canvas.bind("<ButtonRelease-1>", release)
tk.Button(panel, text="Check", width=12, command=check).pack(pady=5)
tk.Button(panel, text="Next line", width=12, command=new_line).pack(pady=5)

new_line()
root.mainloop()
