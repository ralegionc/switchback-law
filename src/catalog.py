"""List candidate Movebank Data Repository studies and their file sizes, without downloading data."""
import glob
import json
import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "data" / "raw" / "catalog"
API = "https://datarepository.movebank.org/server/api"

# Studies in or near steep terrain, chosen from the repository title list.
PATTERNS = [
    r"Bighorn sheep and mule deer in Wyoming",
    r"ungulates in Utah",
    r"cougars in Utah",
    r"Olympic Cougar",
    r"Bobcat spatial ecology study in the Olympic",
    r"bobcats and coyotes in northern Washington",
    r"Ya Ha Tinda elk",
    r"Hebblewhite Alberta-BC Wolves",
    r"Wolves, Stahler, Yellowstone",
    r"Snowy Range Moose",
    r"Wyoming Bighorn Mountain Moose",
    r"Jackson Moose",
    r"Andean Bears",
    r"Andean Fox",
    r"feral goats in a tropical island montane",
    r"Feral horse",
    r"Repatriating leopards",
    r"Leopards, vervets, and baboons",
    r"Reindeer movement in East Iceland",
    r"South Peace Northern Caribou",
    r"Galápagos giant tortoises navigating",
    r"Allometric and temporal scaling of movement characteristics in Galapagos",
    r"livestock guarding dogs in a shared landscape in Romania",
    r"Maremma sheepdogs",
    r"micro-GPS receivers for tracking small-bodied",
    r"pet cats \[New Zealand\]",
    r"Wyoming Sublette Mule Deer",
    r"Collective movement in wild baboons",
    r"Bobcat habitat connectivity study in central California",
    r"forage maturation hypothesis",
    r"Human selection of elk",
    r"visual perception on movement decisions by an ungulate",
    r"Carnivore movements near Black Rock Forest",
]


def items():
    out = []
    for f in glob.glob(str(CAT / "page*.json")):
        d = json.load(open(f, encoding="utf8"))
        for o in d["_embedded"]["searchResult"]["_embedded"]["objects"]:
            it = o["_embedded"]["indexableObject"]
            out.append(it)
    return out


def bitstreams(uuid):
    r = requests.get(f"{API}/core/items/{uuid}/bundles", timeout=60)
    r.raise_for_status()
    files = []
    for b in r.json()["_embedded"]["bundles"]:
        if b["name"] != "ORIGINAL":
            continue
        rb = requests.get(b["_links"]["bitstreams"]["href"], params={"size": 100}, timeout=60)
        for s in rb.json()["_embedded"]["bitstreams"]:
            files.append({"name": s["name"], "bytes": s["sizeBytes"], "uuid": s["uuid"]})
    return files


def main():
    rows = []
    for it in items():
        name = it.get("name") or ""
        if not any(re.search(p, name) for p in PATTERNS):
            continue
        meta = it.get("metadata", {})
        doi = [m["value"] for m in meta.get("dc.identifier.uri", []) + meta.get("dc.identifier", []) if "doi" in m["value"]]
        try:
            files = bitstreams(it["uuid"])
        except Exception as e:  # noqa: BLE001
            print("fail", name, e, file=sys.stderr)
            continue
        rows.append({"name": name, "uuid": it["uuid"], "handle": it["handle"], "doi": doi[:1], "files": files})
        tot = sum(f["bytes"] for f in files) / 1e6
        print(f"{tot:9.1f} MB | {name[:100]}")
        for f in files:
            print(f"           {f['bytes']/1e6:9.1f} MB  {f['name']}")
    json.dump(rows, open(CAT / "candidates.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
