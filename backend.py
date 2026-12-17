"""Scores and player profiles. LocalBackend keeps everything in local files."""

from dataclasses import dataclass
from pathlib import Path

import stats
from players import PlayerStore, PLAYERS_FILE


@dataclass
class GameReport:
    """What the game-over screen needs to know after saving a game."""
    points: int
    rank: int  # 1 = best
    total_games: int
    high_score: bool
    personal_best: bool
    saved: bool = True
    error: str = ""


class Backend:
    """Blueprint of a back end: every method must be written by a subclass."""

    def top_games(self, city, n=5):
        raise NotImplementedError

    def high_score(self, city):
        raise NotImplementedError

    def player_summary(self, name, city):
        raise NotImplementedError

    def record_game(self, session):
        raise NotImplementedError


class LocalBackend(Backend):
    """Back end stored in two files: scores.csv (every round) and players.json (profiles)."""

    def __init__(self, scores_path=stats.SCORES_FILE, players_path=PLAYERS_FILE):
        self.scores_path = Path(scores_path)
        self.players = PlayerStore(players_path)

    def top_games(self, city, n=5):
        return stats.top_games(n, self.scores_path, city=city)

    def high_score(self, city):
        best = self.top_games(city, 1)
        return best[0][1] if best else 0

    def player_summary(self, name, city):
        """Small dict for the start screen; None for an unknown player."""
        if not self.players.exists(name):
            return None
        rec = self.players.get(name).record(city)
        weakest = sorted(rec.best_by_line.items(), key=lambda item: item[1])[:3]
        return {"games": rec.games, "best": rec.best_points,
                "average": rec.average_points(), "weakest": weakest}

    def record_game(self, session):
        """Save a finished game; return its rank and records."""
        points = session.total_points()
        previous_high = self.high_score(session.city)
        try:
            stats.save_session(session, self.scores_path)
            personal_best = self.players.get(session.player).add_game(session)
            self.players.save()
        except OSError as err:
            return GameReport(points, 0, 0, False, False, saved=False, error=str(err))

        games = self._all_points(session.city)
        rank = 1 + sum(1 for p in games if p > points)
        return GameReport(points, rank, len(games), points > previous_high, personal_best)

    def _all_points(self, city):
        try:
            df = stats.load_scores(self.scores_path, city=city)
        except ImportError:
            return []
        return [] if df is None else list(stats.games_table(df)["points"])
