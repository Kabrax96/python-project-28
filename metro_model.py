"""Stations, lines and network, loaded from data/cities/*.json."""

import json
import math
from pathlib import Path

# one json file per city (only Paris for now)
CITIES_DIR = Path(__file__).parent / "data" / "cities"
CITIES = {"paris": CITIES_DIR / "paris.json"}
DATA_FILE = CITIES["paris"]

EARTH_RADIUS_M = 6_371_000
REFERENCE_LAT = 48.86

LINE_ORDER = ["1", "2", "3", "3bis", "4", "5", "6", "7", "7bis",
              "8", "9", "10", "11", "12", "13", "14"]


def to_metres(lat, lon):
    """Convert (lat, lon) in degrees to (x, y) in metres on a flat local map."""
    x = math.radians(lon) * EARTH_RADIUS_M * math.cos(math.radians(REFERENCE_LAT))
    y = math.radians(lat) * EARTH_RADIUS_M
    return x, y


def to_latlon(x, y):
    """Inverse of to_metres: (x, y) in metres -> (lat, lon) in degrees."""
    lat = math.degrees(y / EARTH_RADIUS_M)
    lon = math.degrees(x / (EARTH_RADIUS_M * math.cos(math.radians(REFERENCE_LAT))))
    return lat, lon


class MetroDataError(Exception):
    """Raised when the data file is missing or malformed."""


class Station:
    """A metro station, with geographic and metric coordinates."""

    def __init__(self, name, lat, lon):
        self.name = name
        self.lat = lat
        self.lon = lon
        self.x, self.y = to_metres(lat, lon)

    def __str__(self):
        return f"{self.name} ({self.lat:.4f}, {self.lon:.4f})"

    def __repr__(self):
        return f"Station({self.name!r})"


class MetroLine:
    """A metro line made of one or more branches (ordered lists of stations)."""

    def __init__(self, line_id, color, branches, termini=None):
        self.line_id = line_id
        self.color = color
        self.branches = branches
        self._termini = termini

    @property
    def stations(self):
        """Every station of the line, once, in order of first appearance."""
        seen = set()
        result = []
        for branch in self.branches:
            for station in branch:
                if station.name not in seen:
                    seen.add(station.name)
                    result.append(station)
        return result

    @property
    def termini(self):
        """End stations of the line."""
        if self._termini:
            return self._termini
        interior = {s.name for branch in self.branches for s in branch[1:-1]}
        ends = []
        for branch in self.branches:
            for station in (branch[0], branch[-1]):
                if station.name not in interior and station not in ends:
                    ends.append(station)
        return ends

    def branch_points(self):
        """Branches as lists of (x, y) tuples in metres."""
        return [[(s.x, s.y) for s in branch] for branch in self.branches]

    def length_km(self):
        total = 0.0
        for branch in self.branches:
            for a, b in zip(branch[:-1], branch[1:]):
                total += math.hypot(b.x - a.x, b.y - a.y)
        return total / 1000

    def __len__(self):
        return len(self.stations)

    def __str__(self):
        names = " / ".join(s.name for s in self.termini)
        return f"Line {self.line_id}: {names} ({len(self)} stations, {self.length_km():.1f} km)"


class MetroNetwork:
    """All metro lines plus the background shapes (Seine, périphérique...)."""

    def __init__(self, lines, background, city=None, line_order=None):
        self.lines = lines
        self.background = background
        city = city or {}
        self.city_name = city.get("name", "PARIS")
        self.map_center = tuple(city.get("map_center", (48.8587, 2.3478)))
        self.line_order = line_order or LINE_ORDER

    @classmethod
    def from_json(cls, path=DATA_FILE):
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
        except FileNotFoundError:
            raise MetroDataError(f"Data file not found: {path}")
        except json.JSONDecodeError as err:
            raise MetroDataError(f"Data file is not valid JSON ({err})")

        try:
            stations = {name: Station(name, lat, lon)
                        for name, (lat, lon) in raw["stations"].items()}
            lines = {}
            for line_id, info in raw["lines"].items():
                branches = [[stations[name] for name in branch]
                            for branch in info["branches"]]
                termini = [stations[name] for name in info.get("termini", [])]
                lines[line_id] = MetroLine(line_id, info["color"], branches, termini)
        except KeyError as err:
            raise MetroDataError(f"Unknown key or station in data file: {err}")

        return cls(lines, raw.get("background", {}), raw.get("city"), raw.get("line_order"))

    def line_ids(self):
        """Line ids sorted in the usual order."""
        return [lid for lid in self.line_order if lid in self.lines]

    def get(self, line_id):
        if line_id not in self.lines:
            raise ValueError(f"There is no line {line_id!r}")
        return self.lines[line_id]

    def validate(self):
        """Check the data; return a list of problems (empty list = all good)."""
        problems = []
        lat0, lon0 = self.map_center
        for line_id in self.line_order:
            if line_id not in self.lines:
                problems.append(f"line {line_id} is in line_order but has no data")
        for line in self.lines.values():
            if not (len(line.color) == 7 and line.color.startswith("#")):
                problems.append(f"line {line.line_id}: colour {line.color!r} is not #RRGGBB")
            for i, branch in enumerate(line.branches):
                if len(branch) < 2:
                    problems.append(f"line {line.line_id} branch {i}: fewer than 2 stations")
                for a, b in zip(branch[:-1], branch[1:]):
                    gap = math.hypot(b.x - a.x, b.y - a.y)
                    if gap > 4000:
                        problems.append(f"line {line.line_id}: {a.name} -> {b.name} is {gap / 1000:.1f} km")
            for s in line.stations:
                if abs(s.lat - lat0) > 0.5 or abs(s.lon - lon0) > 0.7:
                    problems.append(f"{s.name}: ({s.lat}, {s.lon}) is far from the city")
        return problems

    def all_points(self):
        """Every station as (x, y): used to frame the map."""
        return [(s.x, s.y) for line in self.lines.values() for s in line.stations]


if __name__ == "__main__":
    network = MetroNetwork.from_json()
    for lid in network.line_ids():
        print(network.get(lid))
