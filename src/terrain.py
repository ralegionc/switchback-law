"""Copernicus GLO-30 terrain gradients, read tile by tile straight from the public AWS bucket.

Nothing is written to disk: each 1-degree tile is read into memory, smoothed to the
step scale, differentiated in metres, sampled at the requested points and dropped.
"""
import math
from functools import lru_cache

import numpy as np
import rasterio
from scipy.ndimage import gaussian_filter, map_coordinates

BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"
M_PER_DEG = 111_320.0
SIGMA_M = 50.0


def tile_name(lat0, lon0):
    ns = "N" if lat0 >= 0 else "S"
    ew = "E" if lon0 >= 0 else "W"
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat0):02d}_00_{ew}{abs(lon0):03d}_00_DEM"


@lru_cache(maxsize=4)
def load_tile(lat0, lon0, sigma_m=SIGMA_M):
    """Return (gx_east, gy_north, transform) for the tile whose SW corner is (lat0, lon0).

    gx and gy are dz/dx and dz/dy in metres per metre after Gaussian smoothing with
    standard deviation sigma_m. Returns None where the tile does not exist (open ocean).
    """
    name = tile_name(lat0, lon0)
    try:
        with rasterio.open(f"/vsicurl/{BUCKET}/{name}/{name}.tif") as r:
            z = r.read(1).astype(np.float64)
            tr = r.transform
    except rasterio.errors.RasterioIOError:
        return None
    res_x, res_y = tr.a, -tr.e
    lat_c = lat0 + 0.5
    dy = res_y * M_PER_DEG
    rows = np.arange(z.shape[0])
    lat_rows = tr.f - (rows + 0.5) * res_y
    dx_rows = res_x * M_PER_DEG * np.cos(np.radians(lat_rows))
    dx_mean = res_x * M_PER_DEG * math.cos(math.radians(lat_c))
    zs = gaussian_filter(z, sigma=(sigma_m / dy, sigma_m / dx_mean), mode="nearest")
    d_row, d_col = np.gradient(zs)
    gy = (-d_row / dy).astype(np.float32)            # rows run north to south
    gx = (d_col / dx_rows[:, None]).astype(np.float32)
    return gx, gy, tr


def sample_gradient(lat, lon, sigma_m=SIGMA_M):
    """Bilinear dz/dx (east) and dz/dy (north) at each point. NaN where no DEM."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    gx = np.full(lat.shape, np.nan)
    gy = np.full(lat.shape, np.nan)
    lat0 = np.floor(lat).astype(int)
    lon0 = np.floor(lon).astype(int)
    keys = np.unique(np.stack([lat0, lon0], axis=1), axis=0)
    for la, lo in keys:
        t = load_tile(int(la), int(lo), sigma_m)
        if t is None:
            continue
        tgx, tgy, tr = t
        m = (lat0 == la) & (lon0 == lo)
        col = (lon[m] - tr.c) / tr.a - 0.5
        row = (lat[m] - tr.f) / tr.e - 0.5
        gx[m] = map_coordinates(tgx, [row, col], order=1, mode="nearest")
        gy[m] = map_coordinates(tgy, [row, col], order=1, mode="nearest")
    return gx, gy


@lru_cache(maxsize=4)
def load_raw(lat0, lon0):
    """Unsmoothed elevation for one tile, with its transform. None where no tile."""
    name = tile_name(lat0, lon0)
    try:
        with rasterio.open(f"/vsicurl/{BUCKET}/{name}/{name}.tif") as r:
            return r.read(1).astype(np.float32), r.transform
    except rasterio.errors.RasterioIOError:
        return None


def sample_z(lat, lon):
    """Bilinear raw elevation at each point. NaN where no DEM."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    z = np.full(lat.shape, np.nan)
    lat0 = np.floor(lat).astype(int)
    lon0 = np.floor(lon).astype(int)
    for la, lo in np.unique(np.stack([lat0.ravel(), lon0.ravel()], 1), axis=0):
        t = load_raw(int(la), int(lo))
        if t is None:
            continue
        zz, tr = t
        m = (lat0 == la) & (lon0 == lo)
        z[m] = map_coordinates(zz, [(lat[m] - tr.f) / tr.e - 0.5, (lon[m] - tr.c) / tr.a - 0.5], order=1, mode="nearest")
    return z
