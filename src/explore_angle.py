"""Synthetic grid for the angle-space fit: GPS noise x tortuosity x ceiling, two seeds each."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from angle_fit import binned_angle, fit  # noqa: E402
from explore_estimator import steps_for  # noqa: E402


def main():
    rows = []
    for gps_sd in [5.0, 15.0]:
        for turn_sd in [0.15, 0.7]:
            for ceil in [0.15, 0.30, 0.60, np.inf]:
                for seed in (1, 2):
                    st = steps_for(ceil, turn_sd, seed=seed * 1000 + int(min(ceil, 9) * 100 + turn_sd * 10 + gps_sd), gps_sd=gps_sd)
                    c, v, n = binned_angle(st["s"].to_numpy(), st["e"].to_numpy())
                    f = fit(c, v, n)
                    ok = (f["plateau"] and abs(f["g"] - ceil) / ceil <= 0.20) if np.isfinite(ceil) else (not f["plateau"])
                    r = {"gps_sd": gps_sd, "turn_sd": turn_sd, "imposed": ceil, "seed": seed,
                         "g": round(f["g"], 3), "delta_deg": round(np.degrees(f["delta"]), 1),
                         "plateau": f["plateau"], "pass": ok}
                    rows.append(r)
                    print(r, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(Path(__file__).resolve().parents[1] / "results" / "estimator_angle_explore.csv", index=False)
    print("passed", df["pass"].sum(), "of", len(df))


if __name__ == "__main__":
    main()
