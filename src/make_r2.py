"""Round 2 data: ordered steps, climbing bouts and alternatives for animals, tortoises and hikers.

Writes data/derived/r2_<set>.parquet (bout steps with climb and 20 alternative climbs)
and results/r2_fixspacing_<set>.csv (path length per fix for each group, for calibration).
"""
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r2 import N_ALT, add_alternatives, bout_steps, path_per_fix, steps_ordered  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DER = ROOT / "data" / "derived"
MAX_FIX_S = 30 * 60


def animals():
    mass = pd.read_csv(ROOT / "data" / "body_mass.csv")
    out = []
    for f in sorted((DER / "tracks").glob("*.parquet")):
        df = pd.read_parquet(f)
        study = df["study"].iloc[0]
        if "forage maturation hypothesis" in study or "tortoises" in study.lower() or "Galapagos" in study:
            continue
        dogs = study.lower().count("livestock guard") or "Maremma" in study
        if dogs:
            df.loc[df["taxon"].isin(["Canis lupus", "Canis"]), "taxon"] = "Canis familiaris"
        for (ind, taxon), g in df.groupby(["individual", "taxon"]):
            if taxon not in set(mass["taxon"]):
                continue
            t = g["timestamp"].dropna().sort_values().astype("int64").to_numpy() / 1e9
            if len(t) < 20 or not (0 < np.median(np.diff(t)) <= MAX_FIX_S):
                continue
            sp = mass.loc[mass["taxon"] == taxon, "species"].iloc[0]
            out.append((sp, f"{study[:30]}|{ind}", g[["timestamp", "lat", "lon"]]))
    return out


def tortoises():
    ref = pd.read_csv(ROOT / "data" / "raw" / "catalog" / "reference" / "data-from-allometric-and-temporal-scaling-of-movement-charac.csv")
    ref["cl_cm"] = ref["animal-comments"].str.extract(r"length ([\d.]+) cm").astype(float)
    cl = dict(zip(ref["animal-id"].astype(str), ref["cl_cm"]))
    f = [p for p in (DER / "tracks").glob("*.parquet") if "galapagos-tortoises" in p.name][0]
    df = pd.read_parquet(f)
    out = []
    for ind, g in df.groupby("individual"):
        out.append(("Galapagos tortoise", str(ind), g[["timestamp", "lat", "lon"]], cl.get(str(ind), np.nan)))
    return out


def hikers(max_hikes=None):
    d = pd.read_csv(ROOT / "data" / "raw" / "hikr" / "gpx-tracks-from-hikr.org.csv",
                    usecols=["_id", "user", "difficulty", "gpx"], nrows=max_hikes)
    pat = re.compile(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)">\s*(?:<ele>[^<]*</ele>\s*)?<time>([^<]+)</time>')
    out = []
    users = {u: f"hiker{i:05d}" for i, u in enumerate(d["user"].unique())}   # no names in outputs
    for _, r in d.iterrows():
        pts = pat.findall(r["gpx"] or "")
        if len(pts) < 50:
            continue
        a = np.array(pts)
        g = pd.DataFrame({"lat": a[:, 0].astype(float), "lon": a[:, 1].astype(float),
                          "timestamp": pd.to_datetime(a[:, 2], utc=True, errors="coerce")})
        grade = str(r["difficulty"])[:2]
        out.append((grade, f"{users[r['user']]}|{r['_id']}", g))
    return out


def build(name, tracks, step):
    t0 = time.time()
    parts, spacing = [], []
    for item in tracks:
        grp, ind, g = item[0], item[1], item[2]
        st = steps_ordered(g, step)
        if st is None:
            continue
        st["group"], st["individual"] = grp, ind
        if len(item) > 3:
            st["cl_cm"] = item[3]
        parts.append(st)
        fx = g.assign(individual=ind)
        spacing.append((grp, ind, path_per_fix(fx)))
    st = pd.concat(parts, ignore_index=True)
    print(f"{name}: {len(st):,} steps from {st['individual'].nunique()} tracks ({time.time() - t0:.0f}s)", flush=True)
    st = bout_steps(st, step)
    print(f"   elevation done, {st['in_bout'].sum():,} bout steps ({time.time() - t0:.0f}s)", flush=True)
    b = st[st["in_bout"]].reset_index(drop=True)
    alt = add_alternatives(b, np.random.default_rng(11), step)
    for j in range(N_ALT):
        b[f"a{j}"] = alt[:, j]
    b.to_parquet(DER / f"r2_{name}.parquet", index=False)
    st.drop(columns=[c for c in st.columns if c.startswith("a")], errors="ignore")[
        ["group", "individual", "seg", "k", "climb", "in_bout", "straight"]].to_parquet(DER / f"r2_{name}_allsteps.parquet", index=False)
    sp = pd.DataFrame(spacing, columns=["group", "individual", "path_per_fix"])
    sp.to_csv(ROOT / "results" / f"r2_fixspacing_{name}.csv", index=False)
    print(f"   done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    which = sys.argv[1:] or ["animals", "tortoises", "hikers"]
    if "animals" in which:
        build("animals", animals(), 100.0)
    if "tortoises" in which:
        build("tortoises", tortoises(), 50.0)
    if "hikers" in which:
        build("hikers", hikers(), 100.0)
