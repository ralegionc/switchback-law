"""Round 2 known-answer checks 1 and 2 (PREREGISTRATION_ROUND2.md).

Climbers with a preferred gradient of 0.15, 0.30 and 0.50 must come back within 20%;
straight-up climbers must show no interior peak, or one at or above the 95th
percentile of available uphill climb. Olympic Mountains, two seeds each.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from r2 import add_alternatives, bout_steps, fit_clogit, g_pref, steps_ordered  # noqa: E402
from synthetic_r2 import climbers  # noqa: E402

LAT_C, LON_C = 47.80, -123.55


def run_case(g, seed, gps_sd=10.0):
    fx = climbers(LAT_C, LON_C, g, seed=seed, gps_sd=gps_sd)
    parts = []
    for ind, grp in fx.groupby("individual"):
        st = steps_ordered(grp)
        if st is not None:
            st["individual"] = ind
            parts.append(st)
    st = pd.concat(parts, ignore_index=True)
    st["group"] = "synthetic"
    st = bout_steps(st)
    b = st[st["in_bout"]].reset_index(drop=True)
    alt = add_alternatives(b, np.random.default_rng(seed))
    coef, se, n = fit_clogit(b["climb"].to_numpy(), alt)
    gp = g_pref(coef)
    up_alt = alt[alt > 0]
    q95 = float(np.quantile(up_alt, 0.95))
    return {"imposed": g, "seed": seed, "gps_sd": gps_sd, "bout_steps": n, "bouts": int(b["bout_id"].nunique()),
            "b1": coef[0], "b2": coef[1], "b2_z": coef[1] / se[1], "g_pref": gp, "alt_q95": q95}


def main():
    rows = []
    for g in [0.15, 0.30, 0.50, np.inf]:
        for seed in (1, 2):
            r = run_case(g, seed)
            if np.isfinite(g):
                r["pass"] = bool(np.isfinite(r["g_pref"]) and r["b2_z"] < -1.96 and abs(r["g_pref"] - g) / g <= 0.20)
            else:
                r["pass"] = bool(not np.isfinite(r["g_pref"]) or r["b2_z"] > -1.96 or r["g_pref"] >= r["alt_q95"])
            rows.append(r)
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "r2_synthetic_check.csv", index=False)
    print(f"passed {df['pass'].sum()} of {len(df)}")


if __name__ == "__main__":
    main()
