"""Round 2 (PREREGISTRATION_ROUND2.md): climbing bouts and a step-selection fit.

steps_ordered  equal-distance steps in track order, with start and end coordinates
bout_steps     elevation profile -> climbing bouts -> steps inside bouts
add_alternatives  20 random-direction steps from each bout step's start, with climbs
fit_clogit     conditional logit on [c+, c+^2, c-, c-^2]; g_pref = -b1 / (2 b2)
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from dem import elevation
from steps import GAP_FACTOR, THIN_M, resample, thin
from terrain import M_PER_DEG

N_ALT = 20
MIN_GAIN = 50.0
MIN_DIP = 15.0


def steps_ordered(g, step=100.0):
    """g: one individual's fixes with timestamp, lat, lon. Returns steps in order or None."""
    g = g.dropna(subset=["timestamp", "lat", "lon"]).sort_values("timestamp").drop_duplicates("timestamp")
    if len(g) < 10:
        return None
    lat0, lon0 = g["lat"].median(), g["lon"].median()
    kx = M_PER_DEG * np.cos(np.radians(lat0))
    x = ((g["lon"] - lon0) * kx).to_numpy()
    y = ((g["lat"] - lat0) * M_PER_DEG).to_numpy()
    t = g["timestamp"].astype("int64").to_numpy() / 1e9
    fix_s = np.median(np.diff(t))
    brk_times = t[1:][np.diff(t) > GAP_FACTOR * fix_s]
    k = thin(x, y, THIN_M)
    x, y, t = x[k], y[k], t[k]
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
        chord = np.hypot(np.diff(px), np.diff(py))
        out.append(pd.DataFrame({
            "seg": sid, "k": np.arange(len(px) - 1),
            "slat": lat0 + py[:-1] / M_PER_DEG, "slon": lon0 + px[:-1] / kx,
            "elat": lat0 + py[1:] / M_PER_DEG, "elon": lon0 + px[1:] / kx,
            "straight": chord / step,
        }))
    return pd.concat(out, ignore_index=True) if out else None


def zigzag_upturns(z, min_dip=MIN_DIP):
    """Pivots of a profile: alternating lows and highs, ignoring reversals smaller than min_dip."""
    if len(z) < 2:
        return []
    i_hi = i_lo = 0
    trend = 0
    piv = []
    ext = 0
    for i in range(1, len(z)):
        if trend == 0:
            if z[i] > z[i_hi]:
                i_hi = i
            if z[i] < z[i_lo]:
                i_lo = i
            if z[i_hi] - z[i_lo] >= min_dip:
                if i_lo < i_hi:
                    trend, piv, ext = 1, [i_lo], i_hi
                else:
                    trend, piv, ext = -1, [i_hi], i_lo
        elif trend == 1:
            if z[i] >= z[ext]:
                ext = i
            elif z[ext] - z[i] >= min_dip:
                piv.append(ext)
                trend, ext = -1, i
        else:
            if z[i] <= z[ext]:
                ext = i
            elif z[i] - z[ext] >= min_dip:
                piv.append(ext)
                trend, ext = 1, i
    if trend != 0:
        piv.append(ext)
    return piv


def running_median3(z):
    if len(z) < 3:
        return z.copy()
    zz = z.copy()
    zz[1:-1] = np.median(np.stack([z[:-2], z[1:-1], z[2:]]), axis=0)
    return zz


def bout_flags(z_nodes, min_gain=MIN_GAIN, min_dip=MIN_DIP):
    """z_nodes: elevation at the n+1 nodes of n steps. Returns bool per step: inside a climbing bout."""
    n = len(z_nodes) - 1
    flag = np.zeros(n, bool)
    if n < 2 or not np.isfinite(z_nodes).all():
        return flag
    zs = running_median3(z_nodes)
    tp = zigzag_upturns(zs, min_dip)
    for a, b in zip(tp[:-1], tp[1:]):
        if zs[b] - zs[a] >= min_gain:
            flag[a:b] = True
    return flag


def bout_steps(st, step=100.0):
    """st: ordered steps for many tracks with columns group, individual, seg, k, slat, slon, elat, elon.

    Adds z_start, z_end, climb and in_bout. One elevation call for all nodes."""
    st = st.sort_values(["group", "individual", "seg", "k"]).reset_index(drop=True)
    zs = elevation(st["slat"].to_numpy(), st["slon"].to_numpy())
    ze = elevation(st["elat"].to_numpy(), st["elon"].to_numpy())
    st["z_start"], st["z_end"] = zs, ze
    st["climb"] = (ze - zs) / step
    flags = np.zeros(len(st), bool)
    keys = (st["group"].astype(str) + "|" + st["individual"].astype(str) + "|" + st["seg"].astype(str)).to_numpy()
    starts = np.r_[0, np.where(keys[1:] != keys[:-1])[0] + 1, len(st)]
    for a, b in zip(starts[:-1], starts[1:]):
        nodes = np.r_[zs[a:b], ze[b - 1]]
        flags[a:b] = bout_flags(nodes)
    st["in_bout"] = flags
    # bout id, for counting bouts
    edge = np.r_[True, (flags[1:] != flags[:-1]) | (keys[1:] != keys[:-1])]
    st["bout_id"] = np.where(flags, np.cumsum(edge), -1)
    return st


def add_alternatives(b, rng, step=100.0, n_alt=N_ALT):
    """For bout steps b, climbs of n_alt random-direction steps of the same chord from the same start."""
    chord = b["straight"].to_numpy() * step
    th = rng.uniform(0, 2 * np.pi, (len(b), n_alt))
    kx = M_PER_DEG * np.cos(np.radians(b["slat"].to_numpy()))[:, None]
    alat = b["slat"].to_numpy()[:, None] + chord[:, None] * np.sin(th) / M_PER_DEG
    alon = b["slon"].to_numpy()[:, None] + chord[:, None] * np.cos(th) / kx
    za = elevation(alat.ravel(), alon.ravel()).reshape(th.shape)
    alt = (za - b["z_start"].to_numpy()[:, None]) / step
    return alt.astype(np.float32)


def features(c):
    up = np.maximum(c, 0)
    dn = np.maximum(-c, 0)
    return np.stack([up, up**2, dn, dn**2], axis=-1)


def fit_clogit(c_used, c_alt):
    """Conditional logit: one stratum per step, the used step against its alternatives.

    Returns coefficients [b_up, b_up2, b_dn, b_dn2] and their standard errors."""
    ok = np.isfinite(c_used) & np.isfinite(c_alt).all(1)
    X = features(np.concatenate([c_used[ok, None], c_alt[ok]], axis=1))   # (n, 1+k, 4)

    def nll(b):
        u = X @ b
        m = u.max(1, keepdims=True)
        lse = m[:, 0] + np.log(np.exp(u - m).sum(1))
        p = np.exp(u - lse[:, None])
        f = -(u[:, 0] - lse).sum()
        g = -(X[:, 0, :] - (p[:, :, None] * X).sum(1)).sum(0)
        return f, g

    r = minimize(nll, np.zeros(4), jac=True, method="BFGS")
    b = r.x
    # observed information for standard errors
    u = X @ b
    p = np.exp(u - u.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    mu = (p[:, :, None] * X).sum(1)
    d = X - mu[:, None, :]
    info = np.einsum("nk,nki,nkj->ij", p, d, d)
    se = np.sqrt(np.diag(np.linalg.pinv(info)))
    return b, se, int(ok.sum())


def g_pref(b):
    """Peak of exp(b1 c + b2 c^2) over uphill climbs; nan unless b2 < 0 and b1 > 0."""
    b1, b2 = b[0], b[1]
    if b2 >= 0 or b1 <= 0:
        return np.nan
    return -b1 / (2 * b2)


STEEP_OPTION = 0.6


def g_obs(climb, alt, steep_option=STEEP_OPTION):
    """Median climb of bout steps that had an alternative climbing at steep_option or more."""
    has = np.nanmax(alt, axis=1) >= steep_option
    c = climb[has & np.isfinite(climb)]
    return (float(np.median(c)) if len(c) >= 30 else np.nan), int(len(c))


def run_fixes(fx, group="synthetic", step=100.0, seed=0):
    """Fixes (individual, timestamp, lat, lon) -> bout steps with alternatives."""
    parts = []
    for ind, grp in fx.groupby("individual"):
        st = steps_ordered(grp, step)
        if st is not None:
            st["individual"] = ind
            parts.append(st)
    st = pd.concat(parts, ignore_index=True)
    st["group"] = group
    st = bout_steps(st, step)
    b = st[st["in_bout"]].reset_index(drop=True)
    alt = add_alternatives(b, np.random.default_rng(seed), step)
    return b, alt


def path_per_fix(fx):
    """75th percentile of the distance between consecutive raw fixes.

    The upper quartile mostly reflects fixes taken while moving, so an animal that
    rests half the time is not mistaken for one with dense fixes."""
    d = []
    for _, g in fx.groupby("individual"):
        g = g.sort_values("timestamp")
        kx = M_PER_DEG * np.cos(np.radians(g["lat"].median()))
        d.append(np.hypot(np.diff(g["lon"].to_numpy()) * kx, np.diff(g["lat"].to_numpy()) * M_PER_DEG))
    d = np.concatenate(d) if d else np.array([])
    return float(np.quantile(d, 0.75)) if len(d) else np.nan
