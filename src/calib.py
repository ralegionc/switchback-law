"""Invert the round 2 calibration grid: observed median climb -> calibrated preferred gradient."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(path=ROOT / "results" / "r2_calibration.csv"):
    c = pd.read_csv(path)
    return c.groupby(["imposed", "fix_every"], as_index=False).agg(g_obs=("g_obs", "mean"), ppf=("path_per_fix", "mean"))


def curve_at(cal, ppf):
    """Observed gradient for each imposed gradient, interpolated in log path-per-fix."""
    gs, obs = [], []
    for g, d in cal.groupby("imposed"):
        d = d.sort_values("ppf")
        x = np.log(d["ppf"].to_numpy())
        y = d["g_obs"].to_numpy()
        gs.append(g)
        obs.append(np.interp(np.log(ppf), x, y))     # clamps outside the grid
    return np.array(gs), np.array(obs)


def calibrate(g_observed, ppf, cal=None):
    """Calibrated gradient; nan if the observed value lies outside the calibrated range."""
    cal = load() if cal is None else cal
    gs, obs = curve_at(cal, ppf)
    order = np.argsort(obs)
    obs, gs = obs[order], gs[order]
    if not np.all(np.diff(obs) > 0):
        # keep the monotone envelope
        keep = np.r_[True, np.diff(np.maximum.accumulate(obs)) > 0]
        obs, gs = obs[keep], gs[keep]
    g_observed = np.atleast_1d(np.asarray(g_observed, float))
    out = np.interp(g_observed, obs, gs, left=np.nan, right=np.nan)
    return out if out.size > 1 else float(out[0])
