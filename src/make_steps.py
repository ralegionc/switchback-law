"""Score every eligible real track: equal-distance steps, terrain slope and climbing gradient.

Writes data/derived/steps_<scale>m.parquet with one row per step. Individuals whose
median fix interval exceeds 30 minutes are dropped (PREREGISTRATION.md).
Steps are processed grouped by DEM tile so each tile is read from the bucket once.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steps as stp  # noqa: E402
from terrain import sample_gradient  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ROOT / "data" / "derived" / "tracks"
MAX_FIX_S = 30 * 60


def build(step_m):
    out_rows = []
    log = []
    for f in sorted(TRACKS.glob("*.parquet")):
        df = pd.read_parquet(f)
        study = df["study"].iloc[0]
        for (ind, taxon), g in df.groupby(["individual", "taxon"], dropna=False):
            g = g.dropna(subset=["timestamp"]).sort_values("timestamp")
            if len(g) < 20:
                continue
            fix_s = np.median(np.diff(g["timestamp"].astype("int64").to_numpy()) / 1e9)
            entry = {"study": study, "taxon": taxon, "individual": ind, "fixes": len(g), "fix_min": fix_s / 60}
            if not (0 < fix_s <= MAX_FIX_S):
                entry["used"] = False
                log.append(entry)
                continue
            st = stp.track_steps(g[["timestamp", "lat", "lon"]], step=step_m)
            entry["used"] = st is not None
            log.append(entry)
            if st is None:
                continue
            st = st[["mlat", "mlon", "ux", "uy", "straight"]].copy()
            st["study"], st["taxon"], st["individual"] = study, taxon, str(ind)
            out_rows.append(st)
    steps_df = pd.concat(out_rows, ignore_index=True)
    # sample terrain tile by tile (sample_gradient groups points by tile internally)
    t0 = time.time()
    order = np.lexsort((np.floor(steps_df["mlon"]), np.floor(steps_df["mlat"])))
    steps_df = steps_df.iloc[order].reset_index(drop=True)
    gx = np.empty(len(steps_df))
    gy = np.empty(len(steps_df))
    tiles = (np.floor(steps_df["mlat"]).astype(int).astype(str) + "_" + np.floor(steps_df["mlon"]).astype(int).astype(str)).to_numpy()
    uniq = pd.unique(tiles)
    for k, t in enumerate(uniq):
        m = tiles == t
        gx[m], gy[m] = sample_gradient(steps_df["mlat"].to_numpy()[m], steps_df["mlon"].to_numpy()[m])
        print(f"   tile {k + 1}/{len(uniq)} {t}: {m.sum():,} steps ({time.time() - t0:.0f}s)", flush=True)
    steps_df["s"] = np.hypot(gx, gy)
    steps_df["e_dir"] = gx * steps_df["ux"] + gy * steps_df["uy"]
    steps_df["e"] = steps_df["e_dir"] * steps_df["straight"]
    steps_df = steps_df.rename(columns={"ux": "dir_x", "uy": "dir_y"}).dropna(subset=["s"])
    steps_df[["dir_x", "dir_y", "straight", "s", "e_dir", "e"]] = steps_df[["dir_x", "dir_y", "straight", "s", "e_dir", "e"]].astype("float32")
    steps_df.to_parquet(ROOT / "data" / "derived" / f"steps_{int(step_m)}m.parquet", index=False)
    pd.DataFrame(log).to_csv(ROOT / "results" / f"individuals_{int(step_m)}m.csv", index=False)
    return steps_df


if __name__ == "__main__":
    for sc in [float(a) for a in sys.argv[1:]] or [100.0]:
        d = build(sc)
        print(sc, len(d), d.groupby("taxon").size().to_dict())
