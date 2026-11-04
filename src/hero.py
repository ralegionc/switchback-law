"""Hero figure: real tracks on shaded relief, one panel per species from small to large.

For each species, the panel is a 4 km square centred on the steepest busy ground in
its data (the 4 km cell with the most steps on slopes over 40%). Steps are drawn as
segments coloured by height gained per metre walked; downhill steps are faint.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.collections import LineCollection
from matplotlib.colors import LightSource, Normalize
from rasterio.merge import merge

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figures import BG, CLIMB, DIM, INK  # noqa: E402
from terrain import BUCKET, M_PER_DEG, tile_name  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HALF_M = 2000
MAX_PANEL = 2500


def busiest_cell(d):
    steep = d[d["s"] > 0.40]
    if len(steep) < 50:
        steep = d
    lat0 = steep["mlat"].median()
    ky = M_PER_DEG
    kx = M_PER_DEG * np.cos(np.radians(lat0))
    cx = np.floor(steep["mlon"] * kx / (2 * HALF_M))
    cy = np.floor(steep["mlat"] * ky / (2 * HALF_M))
    key = cx.astype(int).astype(str) + "_" + cy.astype(int).astype(str)
    top = key.value_counts().index[0]
    sel = steep[key == top]
    return sel["mlat"].median(), sel["mlon"].median()


def dem_window(lat, lon):
    kx = M_PER_DEG * np.cos(np.radians(lat))
    dlat, dlon = HALF_M / M_PER_DEG, HALF_M / kx
    bounds = (lon - dlon, lat - dlat, lon + dlon, lat + dlat)
    srcs = []
    for la in range(int(np.floor(bounds[1])), int(np.floor(bounds[3])) + 1):
        for lo in range(int(np.floor(bounds[0])), int(np.floor(bounds[2])) + 1):
            name = tile_name(la, lo)
            srcs.append(rasterio.open(f"/vsicurl/{BUCKET}/{name}/{name}.tif"))
    z, _ = merge(srcs, bounds=bounds, nodata=np.nan)
    for r in srcs:
        r.close()
    return z[0], (bounds[0], bounds[2], bounds[1], bounds[3]), kx


def panel(ax, d, species, mass, fixes_note):
    lat, lon = busiest_cell(d)
    z, ext, kx = dem_window(lat, lon)
    ls = LightSource(azdeg=315, altdeg=35)
    dx = (ext[1] - ext[0]) * kx / z.shape[1]
    hs = ls.hillshade(np.nan_to_num(z, nan=np.nanmean(z)), vert_exag=1.5, dx=dx, dy=dx)
    ax.imshow(hs, extent=ext, cmap="gray", vmin=-0.2, vmax=1.6, origin="upper", aspect=1 / np.cos(np.radians(lat)))
    w = d[(d["mlon"].between(ext[0], ext[1])) & (d["mlat"].between(ext[2], ext[3]))]
    w = w.sample(min(len(w), MAX_PANEL), random_state=1)
    # segments: each step is drawn around its midpoint along its own direction
    ux = np.cos(np.arctan2(w["dir_y"], w["dir_x"]))
    uy = np.sin(np.arctan2(w["dir_y"], w["dir_x"]))
    half = 50.0
    x0 = w["mlon"] - ux * half / kx
    x1 = w["mlon"] + ux * half / kx
    y0 = w["mlat"] - uy * half / M_PER_DEG
    y1 = w["mlat"] + uy * half / M_PER_DEG
    segs = np.stack([np.stack([x0, y0], 1), np.stack([x1, y1], 1)], 1)
    up = (w["e"] > 0).to_numpy()
    norm = Normalize(0, 0.8)
    lc_dn = LineCollection(segs[~up], colors=[(0.55, 0.6, 0.7, 0.18)], linewidths=0.6)
    lc_up = LineCollection(segs[up], cmap=CLIMB, norm=norm, linewidths=1.1, alpha=0.9)
    lc_up.set_array(w["e"].to_numpy()[up])
    ax.add_collection(lc_dn)
    ax.add_collection(lc_up)
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(f"{species}", loc="left", fontsize=11, color=INK, pad=4)
    ax.text(0.0, -0.04, f"{mass:.0f} kg  ·  {fixes_note}", transform=ax.transAxes, fontsize=7.5, color=DIM, va="top")
    return lc_up


def main(species_order, tag="100m"):
    st = pd.read_parquet(ROOT / "data" / "derived" / f"steps_{tag}.parquet")
    mass = pd.read_csv(ROOT / "data" / "body_mass.csv")
    dogs = st["study"].str.contains("livestock guard|Maremma", case=False) & (st["taxon"] == "Canis lupus")
    st.loc[dogs, "taxon"] = "Canis familiaris"
    st = st.merge(mass[["taxon", "species", "mass_kg"]], on="taxon")
    # direction of the chord recovered from e_dir is lossy, so steps carry it explicitly
    if "dir_x" not in st:
        raise SystemExit("steps file lacks dir_x/dir_y; rebuild with make_steps.py")
    n = len(species_order)
    fig, axes = plt.subplots(1, n, figsize=(3.6 * n, 4.4))
    lc = None
    for ax, sp in zip(np.atleast_1d(axes), species_order):
        d = st[st["species"] == sp].copy()
        d["ind_n"] = d["individual"].nunique()
        lc = panel(ax, d, sp, d["mass_kg"].iloc[0], f"{d['ind_n'].iloc[0]} animals tracked")
    cax = fig.add_axes([0.35, 0.10, 0.3, 0.02])
    cb = fig.colorbar(lc, cax=cax, orientation="horizontal")
    cb.set_label("height gained per metre walked (uphill steps)", color=INK, fontsize=8)
    cb.ax.tick_params(colors=DIM, labelsize=7)
    cb.set_ticks([0, 0.2, 0.4, 0.6, 0.8])
    cb.set_ticklabels(["0", "20%", "40%", "60%", "80%"])
    fig.suptitle("Switchback Law  ·  each panel is 4 km across, on the steepest busy ground in that species' tracks",
                 x=0.01, ha="left", fontsize=12, color=INK)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.22, wspace=0.05)
    fig.savefig(ROOT / "figures" / "hero_tracks.png", dpi=200, facecolor=BG)


if __name__ == "__main__":
    main(sys.argv[1:])
