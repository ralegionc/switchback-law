"""EXPLORATORY (not pre-registered): climb measured as raw elevation difference along each step.

For every step, the climb is (z_end - z_start) / step length on the unsmoothed DEM,
with endpoints placed 50 m either side of the midpoint along the step's direction.
The null pivots the step about the same midpoint to N_NULL random directions, so
location and terrain are identical and only direction changes. Steps are binned by
the smoothed slope at the midpoint, as in the main analysis.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from terrain import M_PER_DEG, sample_z  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
N_NULL = 12
MAX_STEPS = 150_000
HALF = 50.0


def climbs(d, rng):
    """Process steps tile by tile so each DEM tile is read once."""
    tile = (np.floor(d["mlat"]).astype(int).astype(str) + "_" + np.floor(d["mlon"]).astype(int).astype(str)).to_numpy()
    used = np.full(len(d), np.nan)
    nul = np.full((len(d), N_NULL), np.nan)
    for t in pd.unique(tile):
        m = tile == t
        used[m], nul[m] = _climbs(d[m], rng)
    return used, nul


def _climbs(d, rng):
    kx = M_PER_DEG * np.cos(np.radians(d["mlat"].to_numpy()))
    lat, lon = d["mlat"].to_numpy(), d["mlon"].to_numpy()

    def along(ux, uy):
        z1 = sample_z(lat + uy * HALF / M_PER_DEG, lon + ux * HALF / kx)
        z0 = sample_z(lat - uy * HALF / M_PER_DEG, lon - ux * HALF / kx)
        return (z1 - z0) / (2 * HALF)

    used = along(d["dir_x"].to_numpy(), d["dir_y"].to_numpy()) * d["straight"].to_numpy()
    nul = []
    for _ in range(N_NULL):
        th = rng.uniform(0, 2 * np.pi, len(d))
        nul.append(along(np.cos(th), np.sin(th)) * d["straight"].to_numpy())
    return used, np.stack(nul, 1)


def main(tag="100m"):
    st = pd.read_parquet(ROOT / "data" / "derived" / f"steps_{tag}.parquet")
    sys.path.insert(0, str(ROOT / "src"))
    from analyze import load  # noqa: E402
    st = load(int(tag[:-1]))
    rng = np.random.default_rng(7)
    rows, curves = [], {}
    for sp, d in st.groupby("species"):
        if ((d["e_dir"] > 0) & (d["s"] > 0.3)).sum() < 300:
            continue
        d = d.sample(min(len(d), MAX_STEPS), random_state=0).sort_values(["mlat", "mlon"])
        u, n = climbs(d, rng)
        s = d["s"].to_numpy()
        cur = []
        for lo in np.arange(0.05, 1.2, 0.05):
            m = (s >= lo) & (s < lo + 0.05)
            uu = u[m][u[m] > 0]
            nn = n[m].ravel()
            nn = nn[nn > 0]
            if len(uu) >= 30:
                cur.append((lo + 0.025, np.quantile(uu, 0.9), np.quantile(nn, 0.9), np.quantile(uu, 0.5), np.quantile(nn, 0.5), len(uu)))
        cur = np.array(cur)
        steep = cur[:, 0] >= 0.3
        r = {"species": sp, "mass_kg": d["mass_kg"].iloc[0],
             "ratio_q90_steep": float(np.average(cur[steep, 1] / cur[steep, 2], weights=cur[steep, 5])) if steep.any() else np.nan,
             "ratio_q50_steep": float(np.average(cur[steep, 3] / cur[steep, 4], weights=cur[steep, 5])) if steep.any() else np.nan,
             "n_steep_climb": int(cur[steep, 5].sum()) if steep.any() else 0}
        rows.append(r)
        curves[sp] = cur.tolist()
        print(r, flush=True)
    pd.DataFrame(rows).sort_values("mass_kg").to_csv(ROOT / "results" / f"exploratory_raw_{tag}.csv", index=False)
    import json
    json.dump(curves, open(ROOT / "results" / f"exploratory_raw_curves_{tag}.json", "w"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "100m")
