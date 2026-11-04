"""Round 2 check 3: how much does 10 m terrain change the measured climb of a step?

On round 1 steps inside the United States, climb between step ends is read from GLO-30
and from 3DEP, and compared with each other and with the round 1 prediction (smoothed
GLO-30 gradient at the midpoint times the step direction).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import load  # noqa: E402
from dem import elevation  # noqa: E402
from terrain import M_PER_DEG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    st = load(100)
    us = st[(st["mlat"] > 24) & (st["mlat"] < 50) & (st["mlon"] < -66) & (st["mlon"] > -125)]
    rows = []
    for sp, d in us.groupby("species"):
        d = d[d["s"] > 0.2]
        if len(d) < 500:
            continue
        d = d.sample(min(len(d), 20000), random_state=0)
        kx = M_PER_DEG * np.cos(np.radians(d["mlat"].to_numpy()))
        half = 50 * d["straight"].to_numpy()
        ends = []
        for sgn in (1, -1):
            la = d["mlat"].to_numpy() + sgn * d["dir_y"].to_numpy() * half / M_PER_DEG
            lo = d["mlon"].to_numpy() + sgn * d["dir_x"].to_numpy() * half / kx
            ends.append((la, lo))
        c = {}
        for src in ("3dep", "glo"):
            z1 = elevation(*ends[0], prefer=src)
            z0 = elevation(*ends[1], prefer=src)
            c[src] = (z1 - z0) / 100
        pred = d["e"].to_numpy()
        ok = np.isfinite(c["3dep"]) & np.isfinite(c["glo"])
        r = {"species": sp, "n": int(ok.sum()),
             "r_glo_3dep": np.corrcoef(c["glo"][ok], c["3dep"][ok])[0, 1],
             "r_pred_glo": np.corrcoef(pred[ok], c["glo"][ok])[0, 1],
             "r_pred_3dep": np.corrcoef(pred[ok], c["3dep"][ok])[0, 1],
             "rmse_glo_vs_3dep": float(np.sqrt(np.mean((c["glo"][ok] - c["3dep"][ok]) ** 2)))}
        rows.append(r)
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "results" / "r2_terrain_check.csv", index=False)
