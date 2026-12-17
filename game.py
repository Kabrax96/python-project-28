"""Game logic: a session is the 16 lines in random order."""

import random
from dataclasses import dataclass
from datetime import datetime

from scoring import score_drawing, SIGMA_M

MODE = "random16"


@dataclass
class RoundResult:
    line_id: str
    score: float
    precision: float
    coverage: float
    deviation_m: object


class GameSession:
    """A sequence of rounds. One round = draw one line."""

    def __init__(self, network, player, sigma=SIGMA_M):
        self.network = network
        self.player = (player.strip() or "PLAYER").upper()[:12]
        self.mode = MODE
        self.city = getattr(network, "city_name", "PARIS")
        self.sigma = sigma
        self.started_at = datetime.now()
        self.results = []
        self.index = 0
        self.line_ids = network.line_ids()
        random.shuffle(self.line_ids)

    @property
    def current_line(self):
        return self.network.get(self.line_ids[self.index])

    @property
    def round_number(self):
        return self.index + 1

    @property
    def total_rounds(self):
        return len(self.line_ids)

    def round_submitted(self):
        return len(self.results) > self.index

    def is_over(self):
        return self.index >= len(self.line_ids)

    def total_points(self):
        """Arcade points: each round is worth up to 1000 points (100 % = 1000)."""
        return sum(int(round(r.score * 10)) for r in self.results)

    def average_score(self):
        if not self.results:
            return 0.0
        return round(sum(r.score for r in self.results) / len(self.results), 1)

    def submit(self, strokes, clip_box=None):
        """Score the strokes for the current line and store the result."""
        if self.round_submitted():
            return self.results[-1]
        marks = score_drawing(strokes, self.current_line.branch_points(), self.sigma, clip_box)
        result = RoundResult(self.current_line.line_id, **marks)
        self.results.append(result)
        return result

    def next_round(self):
        if self.round_submitted():
            self.index += 1
