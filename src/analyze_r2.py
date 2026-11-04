"""Round 2 analysis (PREREGISTRATION_ROUND2.md with amendment 1): H0 to H4.

For each group (species, hiker grade, tortoise): bouts, the observed median climb of
bout steps that had a steep option (g_obs), its calibration to a preferred gradient
(g_cal) at the group's fix spacing, and bootstrap CIs over individuals. The quadratic
step-selection peak (g_pref) is reported as a secondary number.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calib import calibrate, load as load_cal  # noqa: E402
from r2 import N_ALT, fit_clogit, g_obs, g_pref  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived"
N_BOOT = 200
MIN_BOUTS, MIN_IND, MIN_STEPS = 20, 3, 1000
CAL = load_cal()


def load(name):
    b = pd.read_parquet(DER / f"r2_{name}.parquet")
    sp = pd.read_csv(ROOT / "results" / f"r2_fixspacing_{name}.csv")
    ppf = dict(zip(sp["individual"].astype(str), sp["path_per_fix"]))
    b["ppf"] = b["individual"].astype(str).map(ppf)
    return b


def sex_map():
    """'study prefix|animal id' -> sex, from each study's Movebank reference file."""
    import re
    refs = {}
    for f in (ROOT / "data" / "raw" / "catalog" / "reference").glob("*.csv"):
        r = pd.read_csv(f, low_memory=False)
        if "animal-sex" in r:
            refs[f.stem] = dict(zip(r["animal-id"].astype(str), r["animal-sex"].astype(str).str.strip()))
    out = {}
    for f in (DER / "tracks").glob("*.parquet"):
        study = pd.read_parquet(f, columns=["study"])["study"].iloc[0]
        stem = re.sub(r"[^a-z0-9]+", "-", study.lower()).strip("-")[:60]
        if stem in refs:
            for aid, s in refs[stem].items():
                out[f"{study[:30]}|{aid}"] = s
    return out


def alts(d):
    return d[[f"a{j}" for j in range(N_ALT)]].to_numpy()


def estimate(d):
    go, n = g_obs(d["climb"].to_numpy(), alts(d))
    ppf = float(np.nanmedian(d.groupby("individual")["ppf"].first()))
    gc = calibrate(go, ppf, CAL) if np.isfinite(go) else np.nan
    return go, gc, ppf, n


def summarise(d, label, rng, ssf=True):
    inds = d["individual"].unique()
    r = {"group": label, "n_ind": len(inds), "n_bouts": int(d["bout_id"].nunique()), "n_steps": len(d)}
    r["eligible"] = r["n_bouts"] >= MIN_BOUTS and r["n_ind"] >= MIN_IND and r["n_steps"] >= MIN_STEPS
    go, gc, ppf, n = estimate(d)
    r.update(g_obs=go, g_cal=gc, path_per_fix=ppf, n_steep_option=n)
    if ssf:
        coef, se, _ = fit_clogit(d["climb"].to_numpy(), alts(d))
        r.update(b_up=coef[0], b_up2=coef[1], b_up2_z=coef[1] / se[1], g_pref=g_pref(coef))
    if r["eligible"]:
        groups = {k: v for k, v in d.groupby("individual")}
        bo, bc = [], []
        for _ in range(N_BOOT):
            pick = rng.choice(inds, len(inds), replace=True)
            bd = pd.concat([groups[k] for k in pick], ignore_index=True)
            x, y, _, _ = estimate(bd)
            bo.append(x)
            bc.append(y)
        bo, bc = np.array(bo), np.array(bc)
        r["g_obs_lo"], r["g_obs_hi"] = np.nanquantile(bo, [0.025, 0.975])
        # a resample whose g_obs lies above the calibrated range counts as "no interior preference" (0.6+)
        bc = np.where(np.isfinite(bc), bc, 0.6)
        r["g_cal_lo"], r["g_cal_hi"] = np.quantile(bc, [0.025, 0.975])
        r["interior"] = bool(np.isfinite(gc) and gc < 0.6 and r["g_cal_hi"] < 0.6)
        r["_boot"] = bc
    return r


def main():
    rng = np.random.default_rng(2026)
    mass = pd.read_csv(ROOT / "data" / "body_mass.csv").drop_duplicates("species").set_index("species")["mass_kg"]
    out = {}

    # H0 and H3: hikers
    h = load("hikers")
    h["grade"] = h["group"].astype(str)
    hik = []
    for label, grades in [("T1-T3", ["T1", "T2", "T3"]), ("T4", ["T4"]), ("T5-T6", ["T5", "T6"])] + [(g, [g]) for g in ["T1", "T2", "T3", "T5", "T6"]]:
        d = h[h["grade"].isin(grades)]
        if len(d):
            hik.append(summarise(d, f"hikers {label}", rng))
            print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in hik[-1].items() if k != "_boot"}, flush=True)
    hk = pd.DataFrame(hik)
    t13 = hk[hk["group"] == "hikers T1-T3"].iloc[0]
    out["H0"] = {"g_cal": t13["g_cal"], "ci": [t13.get("g_cal_lo"), t13.get("g_cal_hi")],
                 "pass": bool(t13["eligible"] and np.isfinite(t13["g_cal"]) and 0.10 <= t13["g_cal"] <= 0.40 and t13["g_cal_hi"] < 0.6)}
    t56 = hk[hk["group"] == "hikers T5-T6"]
    if not np.isfinite(t13["g_cal"]):
        out["H3"] = {"note": "g_cal is undefined for T1-T3 hikers (observed climb below the calibrated range); not testable as registered"}
    elif len(t56) and t56.iloc[0]["eligible"]:
        t56 = t56.iloc[0]
        diff = np.array(t56["_boot"]) - np.array(t13["_boot"])
        out["H3"] = {"g_cal_T5T6": t56["g_cal"], "g_cal_T1T3": t13["g_cal"],
                     "diff_ci": np.quantile(diff, [0.025, 0.975]).tolist(),
                     "supported": bool(np.quantile(diff, 0.025) > 0 or not t56["interior"])}

    # H1 and H2: animal species
    a = load("animals")
    sp_rows = []
    for sp, d in a.groupby("group"):
        r = summarise(d, sp, rng)
        r["mass_kg"] = float(mass.get(sp, np.nan))
        sp_rows.append(r)
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "_boot"}, flush=True)
    sp = pd.DataFrame(sp_rows)
    fit = sp[sp["eligible"] & sp["interior"].fillna(False).astype(bool)]
    out["H1"] = {"eligible": sp.loc[sp["eligible"], "group"].tolist(), "interior": fit["group"].tolist()}
    if len(fit) >= 3:
        x = np.log10(fit["mass_kg"].to_numpy())
        y = np.log10(fit["g_cal"].to_numpy())
        slope = np.polyfit(x, y, 1)[0]
        sl = []
        boots = list(fit["_boot"])
        for _ in range(2000):
            pick = rng.integers(0, len(fit), len(fit))
            if len(np.unique(x[pick])) < 3:
                continue
            yb = [np.log10(rng.choice(boots[i])) for i in pick]
            sl.append(np.polyfit(x[pick], yb, 1)[0])
        out["H2"] = {"n_species": len(fit), "slope": slope, "ci": np.quantile(sl, [0.025, 0.975]).tolist(),
                     "supported": bool(np.quantile(sl, 0.975) < 0)}
    else:
        out["H2"] = {"n_species": int(len(fit)), "note": "fewer than 3 species with an interior preferred gradient"}

    # H4: tortoises, individual level, log g_obs on log carapace length with path-per-fix as covariate
    t = load("tortoises")
    ind = []
    for i, d in t.groupby("individual"):
        go, n = g_obs(d["climb"].to_numpy(), alts(d), steep_option=0.3)
        ind.append({"individual": i, "cl_cm": d["cl_cm"].iloc[0], "g_obs": go, "n": n, "ppf": d["ppf"].iloc[0],
                    "n_bouts": d["bout_id"].nunique()})
    ti = pd.DataFrame(ind)
    ti.to_csv(ROOT / "results" / "r2_tortoises_individual.csv", index=False)
    tt = ti.dropna(subset=["g_obs", "cl_cm", "ppf"])
    tt = tt[tt["g_obs"] > 0]
    if len(tt) >= 8:
        X = np.c_[np.ones(len(tt)), np.log(tt["cl_cm"]), np.log(tt["ppf"])]
        y = np.log(tt["g_obs"].to_numpy())
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        bs = []
        for _ in range(2000):
            p = rng.integers(0, len(tt), len(tt))
            bs.append(np.linalg.lstsq(X[p], y[p], rcond=None)[0][1])
        out["H4"] = {"n_tortoises": len(tt), "slope_log_cl": beta[1], "ci": np.quantile(bs, [0.025, 0.975]).tolist(),
                     "supported": bool(np.quantile(bs, 0.975) < 0)}
    else:
        out["H4"] = {"n_tortoises": int(len(tt)), "note": "too few tortoises with steep-option bout steps"}

    # secondary: sexes within species
    sexes = sex_map()
    a["sex"] = [sexes.get(k, "") for k in a["individual"].astype(str)]
    sx = {}
    for spn in ["Bobcat", "Livestock guardian dog", "Domestic cat"]:
        d = a[a["group"] == spn]
        res = {}
        for s_ in ["f", "m"]:
            ds = d[d["sex"] == s_]
            if ds["individual"].nunique() >= 3:
                res[s_] = summarise(ds, f"{spn} {s_}", rng, ssf=False)
        if len(res) == 2 and "_boot" in res["f"] and "_boot" in res["m"]:
            diff = np.array(res["m"]["_boot"]) - np.array(res["f"]["_boot"])
            sx[spn] = {"female": res["f"]["g_cal"], "male": res["m"]["g_cal"],
                       "n_f": res["f"]["n_ind"], "n_m": res["m"]["n_ind"],
                       "male_minus_female_ci": np.quantile(diff, [0.025, 0.975]).tolist()}
        else:
            sx[spn] = {k: {"g_cal": v["g_cal"], "n_ind": v["n_ind"], "eligible": v["eligible"]} for k, v in res.items()}
    out["sex"] = sx

    for df_, nm in [(hk, "hikers"), (sp, "species")]:
        df_.drop(columns=["_boot"], errors="ignore").to_csv(ROOT / "results" / f"r2_{nm}.csv", index=False)
    json.dump(out, open(ROOT / "results" / "r2_hypotheses.json", "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
