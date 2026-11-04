"""Turn GPS fixes into equal-distance steps scored against the terrain gradient."""
import numpy as np
import pandas as pd

from terrain import M_PER_DEG, sample_gradient

STEP_M = 100.0
THIN_M = 30.0        # drop fixes closer than this to the last kept fix (GPS jitter while resting)
GAP_FACTOR = 3.0     # a time gap over this times the median fix interval breaks the track
N_NULL = 20


def thin(x, y, min_d):
    keep = [0]
    lx, ly = x[0], y[0]
    for i in range(1, len(x)):
        if (x[i] - lx) ** 2 + (y[i] - ly) ** 2 >= min_d ** 2:
            keep.append(i)
            lx, ly = x[i], y[i]
    return np.asarray(keep)


def resample(x, y, step):
    """Points every `step` metres of path length along the polyline."""
    d = np.hypot(np.diff(x), np.diff(y))
    s = np.concatenate([[0], np.cumsum(d)])
    if s[-1] < 2 * step:
        return None
    t = np.arange(0, s[-1], step)
    return np.interp(t, s, x), np.interp(t, s, y)


def track_steps(df, step=STEP_M, rng=None):
    """Equal-distance steps for one individual. df has timestamp, lat, lon (sorted)."""
    df = df.dropna(subset=["timestamp"]).sort_values("timestamp").drop_duplicates("timestamp")
    if len(df) < 10:
        return None
    lat0 = df["lat"].median()
    lon0 = df["lon"].median()
    kx = M_PER_DEG * np.cos(np.radians(lat0))
    x = ((df["lon"] - lon0) * kx).to_numpy()
    y = ((df["lat"] - lat0) * M_PER_DEG).to_numpy()
    t = df["timestamp"].astype("int64").to_numpy() / 1e9
    fix_s = np.median(np.diff(t))
    k = thin(x, y, THIN_M)
    x, y, t = x[k], y[k], t[k]
    # A thinned-out rest is fine, so break on gaps between consecutive raw fixes only.
    brk = np.where(np.diff(df["timestamp"].astype("int64").to_numpy() / 1e9) > GAP_FACTOR * fix_s)[0]
    brk_times = df["timestamp"].astype("int64").to_numpy()[brk + 1] / 1e9
    seg_id = np.searchsorted(brk_times, t, side="right")
    out = []
    for sid in np.unique(seg_id):
        m = seg_id == sid
        if m.sum() < 3:
            continue
        r = resample(x[m], y[m], step)
        if r is None:
            continue
        px, py = r
        dx, dy = np.diff(px), np.diff(py)
        chord = np.hypot(dx, dy)
        ok = chord > 1.0
        # Unit direction of the chord: the climbing gradient is defined by direction alone.
        ux, uy = dx[ok] / chord[ok], dy[ok] / chord[ok]
        mx, my = ((px[:-1] + px[1:]) / 2)[ok], ((py[:-1] + py[1:]) / 2)[ok]
        out.append(pd.DataFrame({"seg": sid, "x0": px[:-1][ok], "y0": py[:-1][ok], "mx": mx, "my": my,
                                 "ux": ux, "uy": uy, "straight": chord[ok] / step}))
    if not out:
        return None
    st = pd.concat(out, ignore_index=True)
    st["mlat"] = lat0 + st["my"] / M_PER_DEG
    st["mlon"] = lon0 + st["mx"] / kx
    st.attrs.update(lat0=lat0, lon0=lon0, kx=kx, fix_s=fix_s)
    return st


def score(st, step=STEP_M, n_null=N_NULL, rng=None):
    """Add terrain slope s, climbing gradient e, and null climbing gradients."""
    rng = rng or np.random.default_rng(0)
    gx, gy = sample_gradient(st["mlat"].to_numpy(), st["mlon"].to_numpy())
    st["s"] = np.hypot(gx, gy)
    st["e"] = gx * st["ux"] + gy * st["uy"]
    if n_null == 0:
        return st
    lat0, lon0, kx = st.attrs["lat0"], st.attrs["lon0"], st.attrs["kx"]
    th = rng.uniform(0, 2 * np.pi, size=(len(st), n_null))
    cx, sy = np.cos(th), np.sin(th)
    nmx = st["x0"].to_numpy()[:, None] + 0.5 * step * cx
    nmy = st["y0"].to_numpy()[:, None] + 0.5 * step * sy
    ngx, ngy = sample_gradient((lat0 + nmy / M_PER_DEG).ravel(), (lon0 + nmx / kx).ravel())
    ne = (ngx.reshape(th.shape) * cx + ngy.reshape(th.shape) * sy)
    ns = np.hypot(ngx, ngy).reshape(th.shape)
    st["e_null"] = list(ne.astype(np.float32))
    st["s_null"] = list(ns.astype(np.float32))
    return st
