"""Why the pre-registered q75 estimator misses the imposed ceiling, and what recovers it.

Runs synthetic walkers over a grid of tortuosity and ceilings and reports what
several candidate estimators return. Synthetic data only; no real tracks are read.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ceiling import binned_q, hinge_fit  # noqa: E402
from steps import score, track_steps  # noqa: E402
from synthetic import walk  # noqa: E402

LAT_C, LON_C = 47.80, -123.55


def steps_for(ceiling, turn_sd, seed, gps_sd=10.0, fix_every=10):
    fx = walk(LAT_C, LON_C, ceiling, turn_sd=turn_sd, seed=seed, gps_sd=gps_sd, fix_every=fix_every, n_sub=4000)
    parts = [score(st, n_null=1) for _, g in fx.groupby("individual")
             if (st := track_steps(g)) is not None]
    return pd.concat(parts, ignore_index=True)


def main():
    rows = []
    for turn_sd in [0.15, 0.35, 0.7]:
        for ceil in [0.15, 0.30, 0.60]:
            st = steps_for(ceil, turn_sd, seed=int(ceil * 100 + turn_sd * 10))
            s, e = st["s"].to_numpy(), st["e"].to_numpy()
            r = {"turn_sd": turn_sd, "imposed": ceil}
            for q in [0.75, 0.9, 0.95, 0.99]:
                c, v, n = binned_q(s, e, q=q)
                r[f"hinge_q{int(q*100)}"] = round(hinge_fit(c, v, n)[1], 3)
            steep = (s > 1.5 * ceil) & (e > 0)
            for q in [0.9, 0.95]:
                r[f"steep_q{int(q*100)}"] = round(np.quantile(e[steep], q), 3) if steep.sum() > 50 else np.nan
            rows.append(r)
            print(r, flush=True)
    pd.DataFrame(rows).to_csv(Path(__file__).resolve().parents[1] / "results" / "estimator_explore.csv", index=False)


if __name__ == "__main__":
    main()
