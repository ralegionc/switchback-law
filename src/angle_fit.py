"""Noise-aware ceiling fit in angle space.

For each slope bin, take the 10th percentile of the angle between uphill steps and
straight uphill (the same statistic as the 90th percentile of climbing gradient,
written as an angle). Under a ceiling g on slope s, no step points closer to straight
up than arccos(g/s). GPS error rotates steps by a roughly constant angle whatever the
slope, which pulls the percentile down by a constant delta. So fit

    theta10(s) = max(theta0, arccos(min(1, g/s)) - delta)

with theta0 the floor on gentle ground. delta is fitted per dataset, so GPS quality
does not leak into g.
"""
import numpy as np
from scipy.optimize import least_squares

BIN_W = 0.05
MIN_BIN = 30
QA = 0.10
DELTA_MAX = 0.35   # 20 degrees: heading noise from ~19 m GPS error on 100 m steps


def binned_angle(s, e, q=QA, bin_w=BIN_W, min_n=MIN_BIN, s_min=0.05):
    ok = np.isfinite(s) & np.isfinite(e) & (s >= s_min) & (e > 0)
    s, e = s[ok], e[ok]
    phi = np.arccos(np.clip(e / s, -1, 1))
    edges = np.arange(s_min, s.max() + bin_w, bin_w)
    idx = np.digitize(s, edges) - 1
    c, v, n = [], [], []
    for i in range(len(edges) - 1):
        m = idx == i
        if m.sum() >= min_n:
            c.append(np.median(s[m]))
            v.append(np.quantile(phi[m], q))
            n.append(m.sum())
    return np.array(c), np.array(v), np.array(n)


def model(p, c):
    g, delta, theta0 = p
    return np.maximum(theta0, np.arccos(np.clip(g / c, -1, 1)) - delta)


def fit(c, v, n):
    """Return dict with g, delta, theta0, knee, plateau flag."""
    if len(c) < 4:
        return {"g": np.nan, "delta": np.nan, "theta0": np.nan, "knee": np.nan, "plateau": False, "nbins": len(c)}
    w = np.sqrt(n)
    best = None
    for g0 in np.geomspace(0.03, 3.0, 25):
        for d0 in (0.0, 0.15, 0.3):
            d0 = min(d0, DELTA_MAX)
            r = least_squares(lambda p: w * (model(p, c) - v), x0=[g0, d0, min(v[:3].mean(), 0.7)],
                              bounds=([0.01, 0.0, 0.0], [5.0, DELTA_MAX, 1.0]))
            if best is None or r.cost < best.cost:
                best = r
    g, delta, theta0 = best.x
    # knee: where the ceiling branch rises above the floor
    knee = g / np.cos(min(theta0 + delta, np.pi / 2 - 1e-6))
    plateau = bool(np.sum(c > knee) >= 3)
    return {"g": g, "delta": delta, "theta0": theta0, "knee": knee, "plateau": plateau, "nbins": len(c)}
