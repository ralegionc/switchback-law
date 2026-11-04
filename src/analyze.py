"""Per-species ceilings (H1), the body-mass test (H2) and descent (H3).

Reads data/derived/steps_<scale>m.parquet and data/body_mass.csv.
Writes results/species_<scale>m.csv, results/h2_<scale>m.json and the per-bin curves.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estimate import estimate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
N_BOOT = 200
MIN_STEEP = 300     # uphill steps on terrain steeper than 30%
MIN_IND = 3


def load(scale):
    st = pd.read_parquet(ROOT / "data" / "derived" / f"steps_{scale}m.parquet")
    # Livestock guardian dogs are filed as Canis lupus; keep them apart from wolves.
    dogs = st["study"].str.contains("livestock guard|Maremma", case=False) & (st["taxon"] == "Canis lupus")
    st.loc[dogs, "taxon"] = "Canis familiaris"
    # The 2008 Ya Ha Tinda file is the same elk population as the 2001-2020 file.
    st = st[~st["study"].str.contains("forage maturation hypothesis")]
    mass = pd.read_csv(ROOT / "data" / "body_mass.csv")
    st = st.merge(mass[["taxon", "species", "mass_kg"]], on="taxon", how="inner")
    st["ind_key"] = st["study"].str[:40] + "|" + st["individual"].astype(str)
    return st


def fit_species(d, direction, seed=0):
    s = d["s"].to_numpy()
    e = d["e_dir"].to_numpy() * (1 if direction == "up" else -1)
    return estimate(s, e, d["straight"].to_numpy(), seed=seed)


def boot_g(d, direction, rng):
    inds = d["ind_key"].unique()
    groups = {k: g for k, g in d.groupby("ind_key")}
    gs = []
    for b in range(N_BOOT):
        pick = rng.choice(inds, size=len(inds), replace=True)
        bd = pd.concat([groups[k] for k in pick], ignore_index=True)
        f = fit_species(bd, direction, seed=b)
        gs.append(f["g"] if f["ceiling"] else np.nan)
    return np.array(gs)


def run(scale=100, direction="up"):
    st = load(scale)
    rng = np.random.default_rng(42)
    rows, curves, boots = [], {}, {}
    for sp, d in st.groupby("species"):
        e_signed = d["e_dir"] * (1 if direction == "up" else -1)
        n_steep = int(((e_signed > 0) & (d["s"] > 0.30)).sum())
        n_ind = d["ind_key"].nunique()
        f = fit_species(d, direction)
        eligible = n_steep >= MIN_STEEP and n_ind >= MIN_IND
        r = {"species": sp, "mass_kg": d["mass_kg"].iloc[0], "n_steps": len(d), "n_ind": n_ind,
             "n_steep_climb": n_steep, "eligible": eligible, "g": f["g"], "delta_deg": np.degrees(f["delta"]),
             "theta0_deg": np.degrees(f["theta0"]), "knee": f["knee"], "ratio_beyond": f["ratio_beyond"],
             "ceiling": f["ceiling"], "median_straight": d["straight"].median(),
             "p90_slope": d["s"].quantile(0.9)}
        if eligible and f["ceiling"]:
            gb = boot_g(d, direction, rng)
            boots[sp] = gb
            ok = np.isfinite(gb)
            r["g_lo"], r["g_hi"] = (np.quantile(gb[ok], [0.025, 0.975]) if ok.sum() > 20 else (np.nan, np.nan))
            r["boot_ceiling_frac"] = ok.mean()
        rows.append(r)
        c, v, n = f["curve_angle"]
        curves[sp] = {"angle": {"s": c.tolist(), "theta10": v.tolist(), "n": n.tolist()},
                      "ratio": f["curve_ratio"].tolist()}
        print(f"{sp:28s} M={r['mass_kg']:7.1f} ind={n_ind:3d} steep={n_steep:6d} g={f['g']:.3f} "
              f"ratio={f['ratio_beyond']:.2f} ceiling={f['ceiling']} eligible={eligible}", flush=True)
    res = pd.DataFrame(rows).sort_values("mass_kg")
    tag = f"{scale}m" + ("" if direction == "up" else "_down")
    res.to_csv(ROOT / "results" / f"species_{tag}.csv", index=False)
    json.dump(curves, open(ROOT / "results" / f"curves_{tag}.json", "w"))
    h2 = test_h2(res, boots, rng)
    json.dump(h2, open(ROOT / "results" / f"h2_{tag}.json", "w"), indent=1)
    print(json.dumps(h2, indent=1))
    return res, h2


def test_h2(res, boots, rng):
    fit = res[res["eligible"] & res["ceiling"]].copy()
    out = {"n_species": int(len(fit)), "species": fit["species"].tolist()}
    if len(fit) < 3:
        out["note"] = "fewer than 3 species with a fitted ceiling; H2 cannot be tested"
        return out
    x = np.log10(fit["mass_kg"].to_numpy())
    y = np.log10(fit["g"].to_numpy())
    slope, icpt = np.polyfit(x, y, 1)
    out.update(slope=slope, intercept=icpt)
    # bootstrap species, and individuals within species via the stored bootstrap g's
    sl = []
    sp = fit["species"].to_numpy()
    for b in range(2000):
        pick = rng.integers(0, len(fit), len(fit))
        if len(np.unique(x[pick])) < 3:
            continue
        yb = []
        for i in pick:
            gb = boots.get(sp[i])
            gbf = gb[np.isfinite(gb)] if gb is not None else np.array([])
            yb.append(np.log10(rng.choice(gbf)) if len(gbf) else y[i])
        sl.append(np.polyfit(x[pick], np.array(yb), 1)[0])
    sl = np.array(sl)
    out.update(slope_lo=float(np.quantile(sl, 0.025)), slope_hi=float(np.quantile(sl, 0.975)),
               p_slope_ge0=float(np.mean(sl >= 0)))
    out["h2_supported"] = bool(out["slope_hi"] < 0)
    return out


if __name__ == "__main__":
    scale = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    direction = sys.argv[2] if len(sys.argv) > 2 else "up"
    run(scale, direction)
