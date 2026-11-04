"""Calibration grid for round 2 (amendment 1): imposed preferred gradient -> observed g_obs,
for each path length per fix. Olympic Mountains 3DEP, 10 m GPS error.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r2 import g_obs, path_per_fix, run_fixes  # noqa: E402
from synthetic_r2 import climbers  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LAT_C, LON_C = 47.80, -123.55
G_GRID = [0.10, 0.15, 0.20, 0.30, 0.40, 0.50, 0.60]
FIX_SUBSTEPS = [1, 3, 10, 30]          # 10, 30, 100, 300 m of path per fix


def one(g, fix_every, seed, **kw):
    n_sub = 5000 if fix_every >= 10 else 2500
    fx = climbers(LAT_C, LON_C, g, seed=seed, fix_every=fix_every, n_sub=n_sub, **kw)
    b, alt = run_fixes(fx, seed=seed)
    go, n = g_obs(b["climb"].to_numpy(), alt)
    return {"imposed": g, "fix_every": fix_every, "path_per_fix": path_per_fix(fx), "seed": seed,
            "g_obs": go, "n_steep": n, **{k: (str(v) if isinstance(v, tuple) else v) for k, v in kw.items()}}


def main():
    rows = []
    t0 = time.time()
    for fe in FIX_SUBSTEPS:
        for g in G_GRID:
            r = one(g, fe, seed=100 + int(g * 100) + fe)
            rows.append(r)
            print(f"{time.time() - t0:6.0f}s  fix {fe * 10:4d} m  g {g:.2f} -> obs {r['g_obs']:.3f}  (path/fix {r['path_per_fix']:.0f} m, n {r['n_steep']})", flush=True)
            pd.DataFrame(rows).to_csv(ROOT / "results" / "r2_calibration.csv", index=False)


if __name__ == "__main__":
    main()
