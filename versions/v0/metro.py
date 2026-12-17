"""Load the metro lines from data/cities/paris.json."""

import json
import math
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data" / "cities" / "paris.json"
EARTH_RADIUS_M = 6_371_000
REFERENCE_LAT = 48.86


def to_metres(lat, lon):
    x = math.radians(lon) * EARTH_RADIUS_M * math.cos(math.radians(REFERENCE_LAT))
    y = math.radians(lat) * EARTH_RADIUS_M
    return x, y


def load_lines(path=DATA_FILE):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    stations = {name: to_metres(lat, lon) for name, (lat, lon) in raw["stations"].items()}
    lines = {}
    for line_id, info in raw["lines"].items():
        branches = [[stations[name] for name in branch] for branch in info["branches"]]
        lines[line_id] = {"color": info["color"], "branches": branches}
    return lines, raw["background"]
