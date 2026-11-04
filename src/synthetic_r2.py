"""Synthetic climbers for round 2's known-answer checks.

Walkers alternate between a wandering phase (correlated random walk) and a climbing
phase. While climbing, a walker heads straight uphill where the slope is gentler than
its preferred gradient g, and otherwise holds the heading that climbs at exactly g,
switching sides every leg (a switchback). With g = inf it heads straight up the fall
line. Walkers steer on the same 10 m 3DEP surface the pipeline measures them on,
lightly smoothed (sigma 10 m) so a 10 m sub-step sees a stable gradient.
"""
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter, map_coordinates

from dem import source_for
from terrain import M_PER_DEG


class Grid:
    """Gradient of the DEM tile window around a box, in metres per metre."""

    def __init__(self, lat_c, lon_c, half_m, sigma_m=10.0):
        kx = M_PER_DEG * np.cos(np.radians(lat_c))
        b = (lon_c - half_m / kx, lat_c - half_m / M_PER_DEG, lon_c + half_m / kx, lat_c + half_m / M_PER_DEG)
        url, _ = source_for(int(np.floor(lat_c)), int(np.floor(lon_c)))
        with rasterio.open("/vsicurl/" + url) as r:
            w = from_bounds(*b, r.transform).round_offsets().round_lengths()
            z = r.read(1, window=w).astype(np.float64)
            self.tr = r.window_transform(w)
        dy = -self.tr.e * M_PER_DEG
        dx = self.tr.a * kx
        zs = gaussian_filter(z, (sigma_m / dy, sigma_m / dx), mode="nearest")
        d_row, d_col = np.gradient(zs)
        self.gy, self.gx = -d_row / dy, d_col / dx

    def __call__(self, lat, lon):
        row = (lat - self.tr.f) / self.tr.e - 0.5
        col = (lon - self.tr.c) / self.tr.a - 0.5
        return (map_coordinates(self.gx, [row, col], order=1, mode="nearest"),
                map_coordinates(self.gy, [row, col], order=1, mode="nearest"))

SUB_M = 10.0


def climbers(lat_c, lon_c, g, n_walkers=60, n_sub=5000, fix_every=10, gps_sd=10.0,
             head_sd=0.25, climb_len=(40, 120), wander_len=(20, 80), leg_len=(4, 15),
             box_m=14_000, seed=0):
    rng = np.random.default_rng(seed)
    kx = M_PER_DEG * np.cos(np.radians(lat_c))
    x = rng.uniform(-box_m / 2, box_m / 2, n_walkers)
    y = rng.uniform(-box_m / 2, box_m / 2, n_walkers)
    h = rng.uniform(0, 2 * np.pi, n_walkers)
    climbing = rng.random(n_walkers) < 0.5
    phase_left = rng.integers(*wander_len, n_walkers)
    side = rng.choice([-1.0, 1.0], n_walkers)
    leg_left = rng.integers(*leg_len, n_walkers)
    t0 = pd.Timestamp("2020-01-01", tz="UTC")
    fixes = []
    grid = Grid(lat_c, lon_c, box_m / 2 + 500)
    for i in range(n_sub):
        gx, gy = grid(lat_c + y / M_PER_DEG, lon_c + x / kx)
        gx, gy = np.nan_to_num(gx), np.nan_to_num(gy)
        s = np.hypot(gx, gy)
        up = np.arctan2(gy, gx)
        if np.isfinite(g):
            rel = np.where(s > g, side * np.arccos(np.clip(g / np.maximum(s, 1e-9), -1, 1)), 0.0)
        else:
            rel = np.zeros(n_walkers)
        h_climb = up + rel + rng.normal(0, head_sd, n_walkers)
        h_wander = h + rng.normal(0, 0.35, n_walkers)
        h = np.where(climbing, h_climb, h_wander)
        x = x + SUB_M * np.cos(h)
        y = y + SUB_M * np.sin(h)
        out_x, out_y = np.abs(x) > box_m / 2, np.abs(y) > box_m / 2
        h = np.where(out_x, np.pi - h, h)
        h = np.where(out_y, -h, h)
        x = np.clip(x, -box_m / 2, box_m / 2)
        y = np.clip(y, -box_m / 2, box_m / 2)
        leg_left -= 1
        flip = leg_left <= 0
        side = np.where(flip, -side, side)
        leg_left = np.where(flip, rng.integers(*leg_len, n_walkers), leg_left)
        phase_left -= 1
        sw = phase_left <= 0
        climbing = np.where(sw, ~climbing, climbing)
        phase_left = np.where(sw, np.where(climbing, rng.integers(*climb_len, n_walkers),
                                           rng.integers(*wander_len, n_walkers)), phase_left)
        if i % fix_every == 0:
            ex, ey = rng.normal(0, gps_sd, (2, n_walkers))
            fixes.append(pd.DataFrame({
                "individual": np.arange(n_walkers),
                "timestamp": t0 + pd.Timedelta(minutes=5 * i // fix_every),
                "lat": lat_c + (y + ey) / M_PER_DEG,
                "lon": lon_c + (x + ex) / kx,
            }))
    return pd.concat(fixes, ignore_index=True)
