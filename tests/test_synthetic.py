"""Known-answer checks 1 and 2 (PREREGISTRATION.md, amendment 2), on real Olympic Mountains terrain.

Grid: ceilings 0.15, 0.30, 0.60 and none; GPS error 5 and 15 m; turning noise 0.15
and 0.7 rad per 10 m; two seeds. A capped walker passes if a ceiling is found within
20% of the imposed value; a free walker passes if no ceiling is found.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from estimate import estimate  # noqa: E402
from explore_estimator import steps_for  # noqa: E402


def main():
    rows = []
    for gps_sd in [5.0, 15.0]:
        for turn_sd in [0.15, 0.7]:
            for ceil in [0.15, 0.30, 0.60, np.inf]:
                for seed in (1, 2):
                    st = steps_for(ceil, turn_sd, seed=seed * 1000 + int(min(ceil, 9) * 100 + turn_sd * 10 + gps_sd), gps_sd=gps_sd)
                    f = estimate(st["s"].to_numpy(), st["e"].to_numpy(), st["straight"].to_numpy(), seed=seed)
                    ok = (f["ceiling"] and abs(f["g"] - ceil) / ceil <= 0.20) if np.isfinite(ceil) else (not f["ceiling"])
                    rows.append({"gps_sd": gps_sd, "turn_sd": turn_sd, "imposed": ceil, "seed": seed,
                                 "g": round(f["g"], 3), "delta_deg": round(np.degrees(f["delta"]), 1),
                                 "ratio_beyond": round(f["ratio_beyond"], 3) if np.isfinite(f["ratio_beyond"]) else None,
                                 "ceiling": f["ceiling"], "pass": bool(ok)})
                    print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "synthetic_check.csv", index=False)
    print(f"passed {df['pass'].sum()} of {len(df)}")
    fails = df[~df["pass"]]
    if len(fails):
        print(fails.to_string())
    return df


if __name__ == "__main__":
    main()
