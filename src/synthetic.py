"""Known-answer check: walkers with an imposed climbing ceiling on real terrain.

Each walker does a correlated random walk in 10 m sub-steps. If the next sub-step
would climb steeper than the ceiling, the heading turns toward the contour by the
smallest angle that brings the climb down to the ceiling. Fixes are recorded every
`fix_every` sub-steps with Gaussian GPS error, then the real pipeline runs on them.
"""
import numpy as np
import pandas as pd

from terrain import M_PER_DEG, sample_gradient

SUB_M = 10.0


def walk(lat_c, lon_c, ceiling, n_walkers=60, n_sub=6000, fix_every=10, gps_sd=10.0,
         turn_sd=0.35, box_m=15_000, seed=0):
    rng = np.random.default_rng(seed)
    kx = M_PER_DEG * np.cos(np.radians(lat_c))
    x = rng.uniform(-box_m / 2, box_m / 2, n_walkers)
    y = rng.uniform(-box_m / 2, box_m / 2, n_walkers)
    h = rng.uniform(0, 2 * np.pi, n_walkers)
    fixes = []
    t0 = pd.Timestamp("2020-01-01", tz="UTC")
    for i in range(n_sub):
        h = h + rng.normal(0, turn_sd, n_walkers)
        gx, gy = sample_gradient(lat_c + y / M_PER_DEG, lon_c + x / kx)
        gx, gy = np.nan_to_num(gx), np.nan_to_num(gy)
        if np.isfinite(ceiling):
            s = np.hypot(gx, gy)
            up = np.arctan2(gy, gx)
            rel = np.angle(np.exp(1j * (h - up)))          # heading relative to uphill, in (-pi, pi]
            too_steep = s * np.cos(rel) > ceiling
            # smallest |rel| allowed: cos(rel) = ceiling / s
            lim = np.arccos(np.clip(ceiling / np.maximum(s, 1e-9), -1, 1))
            rel = np.where(too_steep, np.sign(rel + 1e-12) * lim, rel)
            h = up + rel
        x = x + SUB_M * np.cos(h)
        y = y + SUB_M * np.sin(h)
        # reflect at the box edge so walkers stay on the tile
        out_x = np.abs(x) > box_m / 2
        out_y = np.abs(y) > box_m / 2
        h = np.where(out_x, np.pi - h, h)
        h = np.where(out_y, -h, h)
        x = np.clip(x, -box_m / 2, box_m / 2)
        y = np.clip(y, -box_m / 2, box_m / 2)
        if i % fix_every == 0:
            ex, ey = rng.normal(0, gps_sd, (2, n_walkers))
            fixes.append(pd.DataFrame({
                "individual": np.arange(n_walkers),
                "timestamp": t0 + pd.Timedelta(minutes=5 * i // fix_every),
                "lat": lat_c + (y + ey) / M_PER_DEG,
                "lon": lon_c + (x + ex) / kx,
            }))
    return pd.concat(fixes, ignore_index=True)
