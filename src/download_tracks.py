"""Download GPS tracks from the Movebank Data Repository one file at a time.

Each raw CSV is reduced to the few columns the analysis needs, written as
parquet, and deleted, so the disk never holds more than one raw file.
Accelerometer files and PDFs are skipped.
"""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "data" / "raw" / "catalog"
TMP = ROOT / "data" / "raw" / "tmp"
OUT = ROOT / "data" / "derived" / "tracks"
API = "https://datarepository.movebank.org/server/api"

# Studies dropped up front: flat terrain, too coarse, or not GPS.
SKIP = [
    r"Collective movement in wild baboons",   # Kenya savanna, 1 Hz, 600 MB zipped
    r"micro-GPS receivers",                    # accuracy test, not free movement
    r"Repatriating leopards",                  # daily satellite fixes
    r"White-tailed Deer Movement Florida",     # Florida is flat
    r"visual perception on movement decisions",
]
KEEP_COLS = {
    "timestamp": "timestamp",
    "location-long": "lon",
    "location-lat": "lat",
    "individual-local-identifier": "individual",
    "individual-taxon-canonical-name": "taxon",
    "sensor-type": "sensor",
}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def fetch(uuid, dest, tries=12, size=None):
    """Download with resume: a broken transfer continues from the bytes already on disk."""
    dest = Path(dest)
    if dest.exists():
        dest.unlink()
    for k in range(tries):
        have = dest.stat().st_size if dest.exists() else 0
        if size and have >= size:
            return
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            with requests.get(f"{API}/core/bitstreams/{uuid}/content", stream=True, timeout=120, headers=headers) as r:
                r.raise_for_status()
                mode = "ab" if (have and r.status_code == 206) else "wb"
                with open(dest, mode) as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            if not size or dest.stat().st_size >= size:
                return
        except (requests.exceptions.RequestException, OSError) as e:
            print(f"   retry {k + 1} at {dest.stat().st_size if dest.exists() else 0:,} bytes: {e}", flush=True)
    raise RuntimeError(f"could not fetch {uuid}")


def reduce_csv(path_or_buf, study):
    head = pd.read_csv(path_or_buf, nrows=0) if isinstance(path_or_buf, (str, Path)) else None
    cols = [c for c in KEEP_COLS if head is None or c in head.columns]
    frames = []
    for chunk in pd.read_csv(path_or_buf, usecols=cols, chunksize=500_000, low_memory=False):
        chunk = chunk.rename(columns=KEEP_COLS)
        if "sensor" in chunk:
            chunk = chunk[chunk["sensor"].astype(str).str.contains("gps", case=False, na=False)]
        chunk = chunk.dropna(subset=["lon", "lat"])
        frames.append(chunk)
    df = pd.concat(frames, ignore_index=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["study"] = study
    return df.drop(columns=[c for c in ["sensor"] if c in df])


def main(only=None):
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = json.load(open(CAT / "candidates.json", encoding="utf8"))
    for row in rows:
        name = row["name"]
        if any(re.search(p, name) for p in SKIP):
            continue
        if only and not re.search(only, name):
            continue
        for f in row["files"]:
            fn = f["name"]
            low = fn.lower()
            if "reference-data" in low:
                ref = CAT / "reference" / f"{slug(name)}.csv"
                ref.parent.mkdir(exist_ok=True)
                if not ref.exists():
                    fetch(f["uuid"], ref)
                continue
            if not (low.endswith(".csv") or low.endswith(".csv.zip")):
                continue
            if "acc" in low.split("-")[-1] or "radio-transmitter" in low or "stattests" in low:
                continue
            if fn in {"Movement data.csv", "STTest_Veg.csv", "ConsistencyCheckLocations.csv", "FSR_animaltests.csv"}:
                continue
            out = OUT / f"{slug(name)}__{slug(fn)}.parquet"
            if out.exists():
                continue
            raw = TMP / fn
            print(f"get {f['bytes']/1e6:7.1f} MB  {fn}", flush=True)
            try:
                fetch(f["uuid"], raw, size=f["bytes"])
            except RuntimeError as e:
                print(f"   FAILED {e}", flush=True)
                continue
            if low.endswith(".zip"):
                with zipfile.ZipFile(raw) as z:
                    inner = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
                    with z.open(inner) as fh:
                        df = reduce_csv(fh, name)
            else:
                df = reduce_csv(raw, name)
            df.to_parquet(out, index=False)
            raw.unlink()
            print(f"   -> {len(df):,} fixes, {df['individual'].nunique()} animals, "
                  f"{sorted(df['taxon'].dropna().unique().tolist())}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
