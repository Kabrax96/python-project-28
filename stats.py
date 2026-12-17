"""Save the scores in scores.csv and read the best games."""

import csv
from pathlib import Path

SCORES_FILE = Path(__file__).parent / "scores.csv"
FIELDS = ["date", "player", "line", "score", "precision", "coverage", "deviation_m"]


def save_session(session, path=SCORES_FILE):
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        for r in session.results:
            writer.writerow({
                "date": session.started_at.strftime("%Y-%m-%d %H:%M:%S"),
                "player": session.player,
                "line": r.line_id,
                "score": r.score,
                "precision": r.precision,
                "coverage": r.coverage,
                "deviation_m": r.deviation_m,
            })


def top_games(n=5, path=SCORES_FILE):
    """[(player, points), ...] best games first."""
    if not path.exists():
        return []
    games = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["date"], row["player"])
            games[key] = games.get(key, 0) + float(row["score"]) * 10
    best = sorted(games.items(), key=lambda item: item[1], reverse=True)[:n]
    return [(player, int(round(points))) for (_date, player), points in best]


if __name__ == "__main__":
    for rank, (player, pts) in enumerate(top_games(10), start=1):
        print(rank, player, pts)
