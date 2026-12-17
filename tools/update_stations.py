"""Update station coordinates from the IDFM dataset "Emplacement des gares IDF".

Usage:
    python tools/update_stations.py emplacement-des-gares-idf.csv           (report)
    python tools/update_stations.py emplacement-des-gares-idf.csv --write   (update paris.json)
"""

import csv
import json
import os
import sys
import unicodedata
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
CITY_FILE = PROJECT / "data" / "cities" / "paris.json"

NAME_COLUMNS = ("nom_gares", "nom_long", "nom_gare", "nom", "nom_iv", "name")
LINE_COLUMNS = ("indice_lig", "res_com", "ligne", "line", "route_short_name")
MODE_COLUMNS = ("mode", "mode_", "reseau", "network")
LATLON_COLUMNS = ("geo_point_2d", "geo_point", "coordinates")
LAT_COLUMNS = ("lat", "latitude", "y", "stop_lat")
LON_COLUMNS = ("lon", "lng", "longitude", "x", "stop_lon")


def normalize(name):
    """'Charles de Gaulle – Étoile' -> 'charles de gaulle etoile'."""
    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    for ch in "-–—'’.,()/":
        text = text.replace(ch, " ")
    return " ".join(text.split())


def pick(row, candidates):
    """Value of the first column of `row` whose name is in candidates (any case)."""
    lowered = {key.lower().strip(): value for key, value in row.items() if key}
    for name in candidates:
        if name in lowered and lowered[name] not in (None, ""):
            return lowered[name]
    return None


def coordinates(row):
    both = pick(row, LATLON_COLUMNS)
    if both:
        if isinstance(both, (list, tuple)):
            return float(both[0]), float(both[1])
        if isinstance(both, dict):
            return float(both["lat"]), float(both["lon"])
        lat, lon = str(both).replace(";", ",").split(",")[:2]
        return float(lat), float(lon)
    lat, lon = pick(row, LAT_COLUMNS), pick(row, LON_COLUMNS)
    if lat is None or lon is None:
        return None
    return float(lat), float(lon)


def read_rows(path):
    """Rows of a CSV (comma or semicolon) or GeoJSON file, as dictionaries."""
    path = Path(path)
    if path.suffix.lower() in (".json", ".geojson"):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows = []
        for feature in data.get("features", []):
            row = dict(feature.get("properties", {}))
            geometry = feature.get("geometry") or {}
            if geometry.get("type") == "Point":
                lon, lat = geometry["coordinates"][:2]
                row["lat"], row["lon"] = lat, lon
            rows.append(row)
        return rows
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
        return list(csv.DictReader(f, delimiter=delimiter))


def is_metro(row):
    mode = str(pick(row, MODE_COLUMNS) or "").upper()
    return "METRO" in mode or "MÉTRO" in mode


def official_positions(rows):
    """normalized name -> list of (lat, lon), metro rows only."""
    positions = {}
    for row in rows:
        if not is_metro(row):
            continue
        name, point = pick(row, NAME_COLUMNS), coordinates(row)
        if name and point:
            positions.setdefault(normalize(name), []).append(point)
    return positions


def distance_m(a, b):
    """Approximate distance in metres between two (lat, lon) points near Paris."""
    dlat = (a[0] - b[0]) * 111_200
    dlon = (a[1] - b[1]) * 73_200
    return (dlat ** 2 + dlon ** 2) ** 0.5


def main(args):
    if not args:
        print(__doc__)
        return 1
    source, write = args[0], "--write" in args
    try:
        rows = read_rows(source)
    except (OSError, ValueError, json.JSONDecodeError) as err:
        print(f"Cannot read {source}: {err}")
        return 1
    official = official_positions(rows)
    print(f"{len(rows)} rows read, {len(official)} metro station names found")
    if not official:
        print("No metro rows recognised: check the file (mode / name / coordinates columns).")
        return 1

    with open(CITY_FILE, encoding="utf-8") as f:
        city = json.load(f)

    moved, missing = [], []
    for name, (lat, lon) in city["stations"].items():
        points = official.get(normalize(name))
        if not points:
            missing.append(name)
            continue
        new = (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
        gap = distance_m((lat, lon), new)
        city["stations"][name] = [round(new[0], 6), round(new[1], 6)]
        if gap > 50:
            moved.append((gap, name))

    print(f"Matched {len(city['stations']) - len(missing)} of {len(city['stations'])} stations")
    for gap, name in sorted(moved, reverse=True)[:15]:
        print(f"  {name:<40} moved {gap:6.0f} m")
    if missing:
        print(f"Not found ({len(missing)}): {', '.join(missing[:20])}{' ...' if len(missing) > 20 else ''}")

    if write:
        backup = CITY_FILE.with_suffix(".json.bak")
        os.replace(CITY_FILE, backup)
        with open(CITY_FILE, "w", encoding="utf-8") as f:
            json.dump(city, f, ensure_ascii=False, separators=(",", ":"))
        print(f"Saved {CITY_FILE.name} (previous version kept as {backup.name})")
    else:
        print("Report only: add --write to update the city file.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
