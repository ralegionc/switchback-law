"""Round 2 revised check 1 and robustness (PREREGISTRATION_ROUND2.md, amendment 1).

Fresh seeds at 20, 60 and 200 m of path per fix, imposed 0.15, 0.30, 0.50: the
calibrated gradient must be within 20%. Robustness runs change heading noise and
switchback leg length, which the calibration does not know about; reported, not gated.
Straight-up climbers must calibrate to nan or 0.6 and above.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from calib import calibrate, load  # noqa: E402
from calibrate_r2 import one  # noqa: E402

CASES = [(g, fe) for fe in (2, 6, 20) for g in (0.15, 0.30, 0.50)]
ROBUST = [dict(head_sd=0.15), dict(head_sd=0.40), dict(leg_len=(2, 6)), dict(leg_len=(10, 30))]


def main():
    cal = load()
    rows = []
    for g, fe in CASES:
        r = one(g, fe, seed=900 + int(g * 100) + fe)
        r["g_cal"] = calibrate(r["g_obs"], r["path_per_fix"], cal)
        r["kind"] = "check"
        r["pass"] = bool(np.isfinite(r["g_cal"]) and abs(r["g_cal"] - g) / g <= 0.20)
        rows.append(r)
        print(r["kind"], fe * 10, g, round(r["g_obs"], 3), round(r["g_cal"], 3), r["pass"], flush=True)
    for fe in (2, 20):
        r = one(np.inf, fe, seed=950 + fe)
        r["g_cal"] = calibrate(r["g_obs"], r["path_per_fix"], cal)
        r["kind"] = "straight-up"
        r["pass"] = bool(not np.isfinite(r["g_cal"]) or r["g_cal"] >= 0.6)
        rows.append(r)
        print(r["kind"], fe * 10, "inf", round(r["g_obs"], 3), r["g_cal"], r["pass"], flush=True)
    for kw in ROBUST:
        for g in (0.15, 0.30):
            r = one(g, 6, seed=990 + int(g * 100), **kw)
            r["g_cal"] = calibrate(r["g_obs"], r["path_per_fix"], cal)
            r["kind"] = "robustness " + ",".join(f"{k}={v}" for k, v in kw.items())
            r["pass"] = bool(np.isfinite(r["g_cal"]) and abs(r["g_cal"] - g) / g <= 0.20)
            rows.append(r)
            print(r["kind"], g, round(r["g_obs"], 3), round(r["g_cal"], 3), r["pass"], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "r2_calibration_check.csv", index=False)
    chk = df[df["kind"].isin(["check", "straight-up"])]
    print(f"check: passed {chk['pass'].sum()} of {len(chk)}; robustness: {df[df['kind'].str.startswith('robust')]['pass'].sum()} of {len(ROBUST) * 2}")


if __name__ == "__main__":
    main()
