"""Synthetic test of a mode-based ceiling estimator against the percentile hinge.

Per slope bin, the estimator is the peak of a kernel density of climbing gradient
among clearly climbing steps (e > s/4). Symmetric GPS heading noise blurs the peak
but does not move it, unlike an upper percentile. Synthetic walkers only.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ceiling import binned_q, hinge_fit  # noqa: E402
from explore_estimator import steps_for  # noqa: E402


def binned_mode(s, e, bin_w=0.05, min_n=30, s_min=0.05, frac=0.25):
    m = np.isfinite(s) & np.isfinite(e) & (s >= s_min) & (e > frac * s)
    s, e = s[m], e[m]
    edges = np.arange(s_min, s.max() + bin_w, bin_w)
    idx = np.digitize(s, edges) - 1
    c, v, n = [], [], []
    for i in range(len(edges) - 1):
        mm = idx == i
        if mm.sum() >= min_n:
            x = e[mm]
            grid = np.linspace(x.min(), x.max(), 400)
            v.append(grid[np.argmax(gaussian_kde(x)(grid))])
            c.append(edges[i] + bin_w / 2)
            n.append(mm.sum())
    return np.array(c), np.array(v), np.array(n)


def main():
    rows = []
    for gps_sd in [5.0, 15.0]:
        for turn_sd in [0.15, 0.7]:
            for ceil in [0.15, 0.30, 0.60, np.inf]:
                st = steps_for(ceil, turn_sd, seed=int(min(ceil, 9) * 100 + turn_sd * 10 + gps_sd), gps_sd=gps_sd)
                s, e = st["s"].to_numpy(), st["e"].to_numpy()
                c, v, n = binned_q(s, e, q=0.9)
                a9, g9 = hinge_fit(c, v, n)
                cm, vm, nm = binned_mode(s, e)
                am, gm = hinge_fit(cm, vm, nm)
                r = {"gps_sd": gps_sd, "turn_sd": turn_sd, "imposed": ceil,
                     "q90_g": round(g9, 3), "mode_g": round(gm, 3), "mode_knee": round(gm / am, 3),
                     "max_bin": round(cm.max(), 3)}
                rows.append(r)
                print(r, flush=True)
    pd.DataFrame(rows).to_csv(Path(__file__).resolve().parents[1] / "results" / "estimator_mode_explore.csv", index=False)


if __name__ == "__main__":
    main()
