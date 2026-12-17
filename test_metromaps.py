"""Tests. Run: python test_metromaps.py"""

import csv
import tempfile
import traceback
from pathlib import Path

from backend import LocalBackend
from game import GameSession
from metro_model import MetroNetwork
from players import PlayerStore
from scoring import score_drawing
import stats

NETWORK = MetroNetwork.from_json()


def play_perfect_game(player, quality=1.0):
    """A finished 16-line session where the player traces each line (offset by `quality`)."""
    session = GameSession(NETWORK, player)
    shift = (1 - quality) * 2000
    for _ in range(session.total_rounds):
        strokes = [[(x + shift, y) for x, y in branch] for branch in session.current_line.branch_points()]
        session.submit(strokes)
        session.next_round()
    return session


def test_data_is_valid():
    assert NETWORK.validate() == []


def test_sixteen_lines():
    assert len(NETWORK.line_ids()) == 16
    assert NETWORK.city_name == "PARIS"


def test_termini_of_branching_lines():
    names = [s.name for s in NETWORK.get("7").termini]
    assert "Maison Blanche" not in names
    assert "Mairie d'Ivry" in names and "Villejuif–Louis Aragon" in names


def test_exact_drawing_scores_100():
    line = [[(0, 0), (0, 5000)]]
    assert score_drawing(line, line)["score"] == 100.0


def test_score_drops_with_distance():
    line = [[(0, 0), (0, 5000)]]
    near = score_drawing([[(150, 0), (150, 5000)]], line)["score"]
    far = score_drawing([[(1000, 0), (1000, 5000)]], line)["score"]
    assert 90 < near < 100 and far < 15


def test_half_line_is_penalised():
    line = [[(0, 0), (0, 5000)]]
    result = score_drawing([[(0, 0), (0, 2500)]], line)
    assert result["precision"] > 99 and result["coverage"] < 70


def test_empty_drawing_scores_zero():
    assert score_drawing([], [[(0, 0), (0, 1000)]])["score"] == 0.0


def test_clip_box_keeps_visible_part_only():
    line = [[(0, 0), (0, 10000)]]
    drawing = [[(0, 0), (0, 5000)]]
    result = score_drawing(drawing, line, clip_box=(-1000, 1000, -1000, 5000))
    assert result["score"] > 95


def test_session_has_16_random_rounds():
    session = GameSession(NETWORK, "tester")
    assert session.total_rounds == 16 and sorted(session.line_ids) == sorted(NETWORK.line_ids())
    assert session.player == "TESTER"


def test_cannot_submit_twice():
    session = GameSession(NETWORK, "x")
    strokes = session.current_line.branch_points()
    first = session.submit(strokes)
    second = session.submit([[(0, 0), (1, 1)]])
    assert first is second and len(session.results) == 1


def test_backend_records_rank_and_profile():
    with tempfile.TemporaryDirectory() as tmp:
        backend = LocalBackend(Path(tmp) / "scores.csv", Path(tmp) / "players.json")
        r1 = backend.record_game(play_perfect_game("ana", 0.9))
        r2 = backend.record_game(play_perfect_game("ana", 1.0))
        r3 = backend.record_game(play_perfect_game("leo", 0.6))
        assert r1.rank == 1 and r1.high_score
        assert r2.rank == 1 and r2.high_score and r2.personal_best
        assert r3.rank == 3 and not r3.high_score and r3.personal_best
        assert [name for name, _ in backend.top_games("PARIS")] == ["ANA", "ANA", "LEO"]
        summary = backend.player_summary("ANA", "PARIS")
        assert summary["games"] == 2 and summary["best"] == r2.points
        again = PlayerStore(Path(tmp) / "players.json")
        assert again.get("ANA").record("PARIS").games == 2


def test_old_scores_file_is_migrated():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scores.csv"
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "player", "mode", "line", "score", "precision", "coverage", "deviation_m"])
            writer.writerow(["2026-10-30 20:00:00", "ZAZIE", "random5", "1", 90, 90, 90, 100])
        assert stats.top_games(5, path, city="PARIS") == [("ZAZIE", 900)]
        with open(path, newline="") as f:
            assert "city" in next(csv.reader(f))


def test_empty_scores_file_does_not_crash():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scores.csv"
        path.write_text("", encoding="utf-8")
        assert stats.top_games(5, path, city="PARIS") == []
        backend = LocalBackend(path, Path(tmp) / "players.json")
        report = backend.record_game(play_perfect_game("zoe"))
        assert report.saved and report.rank == 1
        assert backend.top_games("PARIS")[0][0] == "ZOE"


def test_damaged_players_file_does_not_crash():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "players.json"
        path.write_text("{ not json", encoding="utf-8")
        store = PlayerStore(path)
        assert store.players == {}
        assert (Path(tmp) / "players.broken.json").exists()


if __name__ == "__main__":
    tests = [(name, f) for name, f in sorted(globals().items()) if name.startswith("test_") and callable(f)]
    failed = 0
    for name, test in tests:
        try:
            test()
            print(f"PASS  {name}")
        except Exception:
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} tests passed")
    raise SystemExit(1 if failed else 0)
