"""Score a drawing against the real line.

precision = how close the drawing stays to the line
coverage  = how much of the line was drawn
score     = harmonic mean of the two
"""

import numpy as np

STEP_M = 30  # m
SIGMA_M = 450  # m, lower = harder
CHUNK = 400


def densify(points, step=STEP_M):
    """Return an (n, 2) array with a point at least every `step` metres."""
    pts = np.array(points, dtype=float)
    if len(pts) < 2:
        return pts
    result = [pts[:1]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        t = np.linspace(0, 1, n + 1)[1:].reshape(-1, 1)
        result.append(a + (b - a) * t)
    return np.vstack(result)


def nearest_distances(a, b):
    """For every point of a (n, 2), the distance to the closest point of b (m, 2)."""
    out = np.empty(len(a))
    for start in range(0, len(a), CHUNK):
        block = a[start:start + CHUNK]
        diff = block[:, None, :] - b[None, :, :]
        dist = np.sqrt((diff ** 2).sum(axis=2))
        out[start:start + CHUNK] = dist.min(axis=1)
    return out


def soft_mark(distances, sigma=SIGMA_M):
    return np.exp(-0.5 * (distances / sigma) ** 2)


def clip_to_box(points, box):
    """Keep only the points inside box = (xmin, xmax, ymin, ymax): numpy masking."""
    xmin, xmax, ymin, ymax = box
    inside = ((points[:, 0] >= xmin) & (points[:, 0] <= xmax) &
              (points[:, 1] >= ymin) & (points[:, 1] <= ymax))
    return points[inside]


def score_drawing(strokes, branches, sigma=SIGMA_M, clip_box=None):
    """Score a drawing."""
    target = np.vstack([densify(b) for b in branches])
    if clip_box is not None:
        visible = clip_to_box(target, clip_box)
        if len(visible) >= 2:
            target = visible
    drawn_parts = [densify(s) for s in strokes if len(s) >= 2]
    if not drawn_parts:
        return {"score": 0.0, "precision": 0.0, "coverage": 0.0, "deviation_m": None}
    drawn = np.vstack(drawn_parts)

    d_drawn = nearest_distances(drawn, target)    # drawing -> real line
    d_target = nearest_distances(target, drawn)   # real line -> drawing

    precision = soft_mark(d_drawn, sigma).mean()
    coverage = soft_mark(d_target, sigma).mean()
    if precision + coverage == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * coverage / (precision + coverage)

    return {
        "score": round(100 * float(f1), 1),
        "precision": round(100 * float(precision), 1),
        "coverage": round(100 * float(coverage), 1),
        "deviation_m": round(float(d_drawn.mean())),
    }


def verdict(score):
    """A short comment for a score between 0 and 100."""
    levels = [(90, "Excellent! A true Parisian."),
              (75, "Very good!"),
              (50, "Not bad, some parts drift away."),
              (25, "Hmm... time to study the map."),
              (0, "Are you sure you live in Paris?")]
    for threshold, text in levels:
        if score >= threshold:
            return text
    return levels[-1][1]


if __name__ == "__main__":
    line = [[(0, 0), (0, 5000)]]
    for offset in (0, 150, 400, 1000):
        drawing = [[(offset, 0), (offset, 5000)]]
        print(f"offset {offset:>5} m ->", score_drawing(drawing, line))
    print("half line  ->", score_drawing([[(0, 0), (0, 2500)]], line))
