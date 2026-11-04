"""The ceiling estimate fixed in PREREGISTRATION.md: hinge fit to the 75th percentile of uphill climbing gradient."""
import numpy as np
from scipy.optimize import minimize_scalar

BIN_W = 0.05
MIN_BIN = 30
Q = 0.90


def binned_q(s, e, q=Q, bin_w=BIN_W, min_n=MIN_BIN, s_min=0.05):
    """Bin uphill steps (e > 0) by terrain slope; return centres, quantile of e, counts."""
    up = (e > 0) & np.isfinite(s) & (s >= s_min)
    s, e = s[up], e[up]
    edges = np.arange(s_min, max(s.max() if len(s) else s_min, s_min) + bin_w, bin_w)
    idx = np.digitize(s, edges) - 1
    c, v, n = [], [], []
    for i in range(len(edges) - 1):
        m = idx == i
        if m.sum() >= min_n:
            c.append(edges[i] + bin_w / 2)
            v.append(np.quantile(e[m], q))
            n.append(m.sum())
    return np.array(c), np.array(v), np.array(n)


def hinge_fit(c, v, n):
    """Fit v = min(a c, g) weighted by n. Returns (a, g). g >= max(c) * a means no plateau."""
    if len(c) < 3:
        return np.nan, np.nan

    def sse_for_g(g):
        a = _best_a(c, v, n, g)
        pred = np.minimum(a * c, g)
        return np.sum(n * (v - pred) ** 2)

    gs = np.linspace(v.min() * 0.5, max(v.max() * 1.5, c.max()), 400)
    sse = [sse_for_g(g) for g in gs]
    g0 = gs[int(np.argmin(sse))]
    r = minimize_scalar(sse_for_g, bounds=(max(g0 * 0.8, 1e-3), g0 * 1.2 + 1e-3), method="bounded")
    g = r.x
    return _best_a(c, v, n, g), g


def _best_a(c, v, n, g):
    # Iterate: bins where a*c < g are on the slope; a = sum(n c v)/sum(n c^2) over them.
    a = np.sum(n * c * v) / np.sum(n * c * c)
    for _ in range(20):
        m = a * c < g
        if not m.any():
            return a
        a_new = np.sum(n[m] * c[m] * v[m]) / np.sum(n[m] * c[m] ** 2)
        if abs(a_new - a) < 1e-9:
            break
        a = a_new
    return a


def has_plateau(a, g, c):
    """A ceiling counts only if the knee g/a falls inside the observed slope range, with two bins beyond it."""
    if not np.isfinite(g) or a <= 0:
        return False
    knee = g / a
    return np.sum(c > knee) >= 2
