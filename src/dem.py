"""Raw elevation at many points, from the best open DEM that covers them.

USGS 3DEP 1/3 arc-second (about 10 m) inside the United States, Copernicus GLO-30
elsewhere. All points for a call are grouped by 1-degree tile; each tile is opened
once, and only the window around its points is read. Nothing is written to disk.
"""
from functools import lru_cache

import numpy as np
import rasterio
from rasterio.windows import Window
from scipy.ndimage import map_coordinates

from terrain import BUCKET, tile_name

TDEP = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current"


def tdep_url(lat0, lon0):
    """3DEP tiles are named by their north-west corner: n44w111 covers 43-44 N, 111-110 W."""
    n = lat0 + 1
    w = -lon0
    if lat0 < 0 or lon0 >= 0:
        return None
    return f"{TDEP}/n{n:02d}w{w:03d}/USGS_13_n{n:02d}w{w:03d}.tif"


@lru_cache(maxsize=None)
def source_for(lat0, lon0, prefer="3dep"):
    """URL of the DEM tile used for this 1-degree cell, or None."""
    if prefer == "3dep":
        u = tdep_url(lat0, lon0)
        if u:
            try:
                with rasterio.open("/vsicurl/" + u):
                    return u, "3DEP 10 m"
            except rasterio.errors.RasterioIOError:
                pass
    name = tile_name(lat0, lon0)
    u = f"{BUCKET}/{name}/{name}.tif"
    try:
        with rasterio.open("/vsicurl/" + u):
            return u, "GLO-30"
    except rasterio.errors.RasterioIOError:
        return None, None


def elevation(lat, lon, prefer="3dep", return_source=False):
    """Bilinear elevation (m) at each point. NaN where no tile."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    z = np.full(lat.shape, np.nan)
    src = np.full(lat.shape, "", dtype=object)
    lat0 = np.floor(lat).astype(int)
    lon0 = np.floor(lon).astype(int)
    keys = np.unique(np.stack([lat0.ravel(), lon0.ravel()], 1), axis=0)
    for la, lo in keys:
        url, name = source_for(int(la), int(lo), prefer)
        if url is None:
            continue
        m = (lat0 == la) & (lon0 == lo)
        with rasterio.open("/vsicurl/" + url) as r:
            tr = r.transform
            col = (lon[m] - tr.c) / tr.a
            row = (lat[m] - tr.f) / tr.e
            c0 = max(int(np.floor(col.min())) - 2, 0)
            r0 = max(int(np.floor(row.min())) - 2, 0)
            c1 = min(int(np.ceil(col.max())) + 3, r.width)
            r1 = min(int(np.ceil(row.max())) + 3, r.height)
            a = r.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)).astype(np.float32)
            nod = r.nodata
        if nod is not None:
            a[a == nod] = np.nan
        z[m] = map_coordinates(a, [row - r0 - 0.5, col - c0 - 0.5], order=1, mode="nearest")
        src[m] = name
    return (z, src) if return_source else z
