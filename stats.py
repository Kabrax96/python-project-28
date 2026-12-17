"""scores.csv + stats (pandas / matplotlib). `python stats.py` prints a summary."""

import csv
import os
from pathlib import Path

from metro_model import LINE_ORDER

SCORES_FILE = Path(__file__).parent / "scores.csv"
CHART_FILE = Path(__file__).parent / "stats.png"
FIELDS = ["date", "player", "city", "mode", "line", "score", "precision", "coverage", "deviation_m"]
DEFAULT_CITY = "PARIS"


def is_empty(path):
    """True if the file does not exist or has 0 bytes."""
    return not path.exists() or path.stat().st_size == 0


def migrate_scores_file(path=SCORES_FILE):
    """Older files had no 'city' column: rewrite them once with city = PARIS."""
    if is_empty(path):
        return
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or "city" in reader.fieldnames:
            return
        rows = list(reader)
    temp = path.with_suffix(".tmp")
    with open(temp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            row["city"] = DEFAULT_CITY
            writer.writerow({key: row.get(key, "") for key in FIELDS})
    os.replace(temp, path)


def save_session(session, path=SCORES_FILE):
    """Append every round of a finished session to the CSV file."""
    migrate_scores_file(path)
    is_new = is_empty(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        for r in session.results:
            writer.writerow({
                "date": session.started_at.isoformat(sep=" ", timespec="milliseconds"),
                "player": session.player,
                "city": session.city,
                "mode": session.mode,
                "line": r.line_id,
                "score": r.score,
                "precision": r.precision,
                "coverage": r.coverage,
                "deviation_m": "" if r.deviation_m is None else r.deviation_m,
            })


def load_scores(path=SCORES_FILE, city=None, player=None):
    """Scores as a pandas DataFrame, optionally filtered. None if there are none."""
    import pandas as pd
    if is_empty(path):
        return None
    migrate_scores_file(path)
    try:
        df = pd.read_csv(path, dtype={"line": str, "player": str, "city": str})
    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return None
    if city is not None:
        df = df[df["city"] == city]
    if player is not None:
        df = df[df["player"] == player]
    return df if len(df) else None


def games_table(df):
    """One row per game: date, player, city, points (sum of scores x 10), rounds."""
    games = df.groupby(["date", "player", "city"]).agg(points=("score", "sum"), rounds=("line", "count"))
    games["points"] = (games["points"] * 10).round().astype(int)
    return games.reset_index().sort_values("points", ascending=False)


def top_games(n=5, path=SCORES_FILE, city=None):
    """Best games for the HIGH SCORES table: list of (player, points)."""
    try:
        df = load_scores(path, city=city)
    except ImportError:
        return []
    if df is None:
        return []
    games = games_table(df).head(n)
    return [(row.player, int(row.points)) for row in games.itertuples()]


def summary_by_line(df, line_order=LINE_ORDER):
    """Average and best score per line, in the usual line order."""
    table = df.groupby("line")["score"].agg(["mean", "max", "count"]).round(1)
    order = [lid for lid in line_order if lid in table.index]
    return table.loc[order]


def weakest_lines(df, n=3):
    """The n lines with the lowest average score (what to practice)."""
    table = df.groupby("line")["score"].mean().round(1).sort_values()
    return list(table.head(n).items())


def build_chart(colors, path=CHART_FILE, scores_path=SCORES_FILE, dark=True, city=None):
    """Draw a PNG with two charts. Returns the PNG path, or None if no data."""
    import matplotlib
    matplotlib.use("Agg")  # no window, the gui shows the png
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    df = load_scores(scores_path, city=city)
    if df is None:
        return None

    table = summary_by_line(df, list(colors))
    sessions = df.groupby("date")["score"].mean()

    if dark:
        neon = {"bg": "#05050f", "grid": "#2a2a66", "text": "#f2f2ff", "cyan": "#00e5ff", "magenta": "#ff2bd6"}
    else:
        neon = {"bg": "#ffffff", "grid": "#d8d8e8", "text": "#141428", "cyan": "#0089a8", "magenta": "#c4008f"}
    with plt.style.context("dark_background" if dark else "default"):
        plt.rcParams["font.family"] = "monospace"
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4), gridspec_kw={"width_ratios": [3, 2]})
        fig.patch.set_facecolor(neon["bg"])
        for ax in (ax1, ax2):
            ax.set_facecolor(neon["bg"])
            ax.grid(axis="y", color=neon["grid"], linewidth=0.8)
            ax.set_ylim(0, 100)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)

        bar_colors = [colors.get(lid, "#888888") for lid in table.index]
        ax1.bar(table.index, table["mean"], color=bar_colors, edgecolor=neon["text"], linewidth=0.8)
        ax1.set_title("AVERAGE SCORE PER LINE", color=neon["cyan"], fontweight="bold")
        ax1.set_xlabel("LINE")
        ax1.set_ylabel("SCORE (%)")

        ax2.plot(range(1, len(sessions) + 1), sessions.values, marker="s", color=neon["magenta"], linewidth=2)
        ax2.set_title("AVERAGE SCORE PER GAME", color=neon["magenta"], fontweight="bold")
        ax2.set_xlabel("GAME")
        ax2.xaxis.set_major_locator(MaxNLocator(integer=True))

        fig.tight_layout()
        fig.savefig(path, dpi=90, facecolor=neon["bg"])
        plt.close(fig)
    return path


if __name__ == "__main__":
    data = load_scores()
    if data is None:
        print("No scores yet: play a game first.")
    else:
        print(f"{len(data)} rounds played by {data['player'].nunique()} player(s)\n")
        print(summary_by_line(data))
        print("\nHigh scores:")
        for rank, (player, pts) in enumerate(top_games(10), start=1):
            print(f"{rank:>2}. {player:<12} {pts:06d}")
        print("\nLines to practice:", ", ".join(f"{lid} ({avg}%)" for lid, avg in weakest_lines(data)))

        from metro_model import MetroNetwork
        network = MetroNetwork.from_json()
        colors = {lid: network.get(lid).color for lid in network.line_ids()}
        print("\nChart saved to", build_chart(colors))
