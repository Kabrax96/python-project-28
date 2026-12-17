"""Player profiles (players.json)."""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

PLAYERS_FILE = Path(__file__).parent / "players.json"


@dataclass
class CityRecord:
    games: int = 0
    best_points: int = 0
    total_points: int = 0
    best_by_line: dict = field(default_factory=dict)

    def average_points(self):
        return round(self.total_points / self.games) if self.games else 0


@dataclass
class Player:
    name: str
    created: str = ""
    last_played: str = ""
    cities: dict = field(default_factory=dict)

    def record(self, city):
        """The CityRecord of this city (created the first time)."""
        if city not in self.cities:
            self.cities[city] = CityRecord()
        return self.cities[city]

    def add_game(self, session):
        """Update the profile with a finished game. Returns True if it is a personal best."""
        rec = self.record(session.city)
        points = session.total_points()
        personal_best = points > rec.best_points
        rec.games += 1
        rec.total_points += points
        rec.best_points = max(rec.best_points, points)
        for r in session.results:
            rec.best_by_line[r.line_id] = max(rec.best_by_line.get(r.line_id, 0), r.score)
        self.last_played = datetime.now().strftime("%Y-%m-%d %H:%M")
        return personal_best

    def to_dict(self):
        return {"name": self.name, "created": self.created, "last_played": self.last_played,
                "cities": {city: vars(rec) for city, rec in self.cities.items()}}

    @classmethod
    def from_dict(cls, data):
        cities = {city: CityRecord(**rec) for city, rec in data.get("cities", {}).items()}
        return cls(data["name"], data.get("created", ""), data.get("last_played", ""), cities)


class PlayerStore:
    """All the profiles, loaded from and saved to a JSON file."""

    def __init__(self, path=PLAYERS_FILE):
        self.path = Path(path)
        self.players = self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                raw = json.load(f)
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError:
            # broken file: keep a copy and start over
            os.replace(self.path, self.path.with_suffix(".broken.json"))
            return {}
        return {name: Player.from_dict(data) for name, data in raw.items()}

    def save(self):
        temp = self.path.with_suffix(".tmp")
        with open(temp, "w", encoding="utf-8") as f:
            json.dump({name: p.to_dict() for name, p in self.players.items()}, f, indent=1)
        os.replace(temp, self.path)

    def get(self, name):
        """The profile of this player, created if new."""
        if name not in self.players:
            self.players[name] = Player(name, created=datetime.now().strftime("%Y-%m-%d %H:%M"))
        return self.players[name]

    def exists(self, name):
        return name in self.players
