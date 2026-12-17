"""Compare the drawing with the real line."""

import numpy as np

STEP_M = 30
SIGMA_M = 450


def densify(points, step=STEP_M):
    pts = np.array(points, dtype=float)
    out = [pts[:1]]
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        t = np.linspace(0, 1, n + 1)[1:].reshape(-1, 1)
        out.append(a + (b - a) * t)
    return np.vstack(out)


def nearest(a, b):
    diff = a[:, None, :] - b[None, :, :]
    return np.sqrt((diff ** 2).sum(axis=2)).min(axis=1)


def score(strokes, branches):
    target = np.vstack([densify(b) for b in branches])
    drawn = np.vstack([densify(s) for s in strokes])
    precision = np.exp(-0.5 * (nearest(drawn, target) / SIGMA_M) ** 2).mean()
    coverage = np.exp(-0.5 * (nearest(target, drawn) / SIGMA_M) ** 2).mean()
    return 100 * 2 * precision * coverage / (precision + coverage)
