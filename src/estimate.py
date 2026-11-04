"""Final ceiling estimator (PREREGISTRATION.md, amendments 1 and 2).

Climbing gradient is height gained per metre walked (chord direction times chord
straightness), so switchbacks finer than a step still count.

1. Angle-space fit of the 10th-percentile angle from straight uphill, with a GPS noise
   offset bounded at 20 degrees (angle_fit.py).
2. H1 gate: a ceiling counts only if, in the bins beyond the knee, the 90th percentile
   of used climbing gradient is below 0.9 of the same percentile under the null. The
   null keeps each step's own midpoint, slope and straightness and draws a uniform
   random heading, so wandering that ignores slope cancels out.
"""
import numpy as np

from angle_fit import binned_angle, fit

N_NULL = 50
GATE = 0.9
BIN_W = 0.05
MIN_BIN = 30


def null_ratio(s, e, straight, rng, bin_w=BIN_W, min_n=MIN_BIN, s_min=0.05):
    """Per slope bin: q90 of used uphill e, q90 of null uphill e, and their ratio.

    e is height gained per metre walked. The null keeps each step's slope and
    straightness (chord / path length) and draws a random direction.
    """
    ok = np.isfinite(s) & np.isfinite(e)
    s, e, straight = s[ok], e[ok], straight[ok]
    th = rng.uniform(0, 2 * np.pi, (len(s), N_NULL))
    en = (s * straight)[:, None] * np.cos(th)
    edges = np.arange(s_min, s.max() + bin_w, bin_w)
    idx = np.digitize(s, edges) - 1
    out = []
    for i in range(len(edges) - 1):
        m = idx == i
        u = e[m][e[m] > 0]
        if len(u) < min_n:
            continue
        nn = en[m].ravel()
        nn = nn[nn > 0]
        qu, qn = np.quantile(u, 0.9), np.quantile(nn, 0.9)
        out.append((np.median(s[m]), qu, qn, qu / qn, len(u)))
    return np.array(out).reshape(-1, 5)


def estimate(s, e_dir, straight, seed=0):
    """s: terrain slope; e_dir: slope x cos(angle to uphill) of the chord; straight: chord / path length."""
    rng = np.random.default_rng(seed)
    e = e_dir * straight          # height gained per metre walked
    c, v, n = binned_angle(s, e)
    f = fit(c, v, n)
    nr = null_ratio(s, e, straight, rng)
    beyond = nr[:, 0] > f["knee"] if np.isfinite(f["knee"]) else np.zeros(len(nr), bool)
    ratio_beyond = float(np.average(nr[beyond, 3], weights=nr[beyond, 4])) if beyond.sum() else np.nan
    f["ratio_beyond"] = ratio_beyond
    f["ceiling"] = bool(f["plateau"] and np.isfinite(ratio_beyond) and ratio_beyond < GATE)
    f["n_uphill"] = int(np.sum((e > 0) & np.isfinite(s)))
    f["n_steep_uphill"] = int(np.sum((e > 0) & (s > 0.30)))
    f["curve_angle"] = (c, v, n)
    f["curve_ratio"] = nr
    return f
