"""Figures: the ceiling curves, the body-mass test, the mechanism, and the hero track map."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LightSource, LinearSegmentedColormap
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
RES = ROOT / "results"

BG = "#0b0f17"
INK = "#e8e6df"
DIM = "#8a8f99"
GLOW = "#ffb347"
COOL = "#5ec8ff"
plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": DIM, "ytick.color": DIM,
    "axes.edgecolor": "#2a2f3a", "font.family": "DejaVu Sans", "font.size": 10,
})
CLIMB = LinearSegmentedColormap.from_list("climb", ["#2b3a67", COOL, "#f4f1de", GLOW, "#ff5e5b"])


def minetti(i):
    return 280.5 * i**5 - 58.7 * i**4 - 76.8 * i**3 + 51.9 * i**2 + 19.6 * i + 2.5


def c_level(m):
    return 10.7 * m ** -0.316


def g_star(m):
    return minimize_scalar(lambda g: (c_level(m) + minetti(g) - minetti(0)) / g,
                           bounds=(0.02, 0.6), method="bounded").x


def mechanism():
    g = np.linspace(0.03, 0.8, 300)
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    for m, col in [(4, COOL), (40, "#f4f1de"), (400, GLOW)]:
        cost = (c_level(m) + minetti(g) - minetti(0)) / g
        ax.plot(g * 100, cost, color=col, lw=2.2, label=f"{m} kg")
        gs = g_star(m)
        ax.scatter([gs * 100], [(c_level(m) + minetti(gs) - minetti(0)) / gs], color=col, s=40, zorder=5)
    ax.set_ylim(0, 120)
    ax.set_xlabel("gradient of the path climbed (%)")
    ax.set_ylabel("energy per metre of height gained (J/kg)")
    ax.set_title("Why big animals should zigzag sooner", loc="left", fontsize=13)
    ax.text(0.99, 0.97, "Flat-ground cost from Taylor et al. 1982 (10.7 M^-0.316 J/kg/m);\n"
            "extra cost of incline from Minetti et al. 2002 (humans), assumed the same per kg.\n"
            "Dots: the cheapest gradient. Steeper terrain than this is cheaper to cross at an angle.",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.5, color=DIM)
    ax.legend(frameon=False, loc="center right")
    fig.tight_layout()
    fig.savefig(FIG / "mechanism.png", dpi=200)
    plt.close(fig)


def ceiling_curves(tag="100m"):
    sp = pd.read_csv(RES / f"species_{tag}.csv")
    curves = json.load(open(RES / f"curves_{tag}.json"))
    sp = sp[sp["n_steep_climb"] >= 100].sort_values("mass_kg")
    n = len(sp)
    cols = 4
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(3.1 * cols, 2.7 * rows), sharex=True, sharey=True)
    axes = np.atleast_2d(axes)
    for ax, (_, r) in zip(axes.ravel(), sp.iterrows()):
        cr = np.array(curves[r["species"]]["ratio"])
        if len(cr) == 0:
            continue
        s, qu, qn = cr[:, 0], cr[:, 1], cr[:, 2]
        ax.plot(s * 100, qn * 100, color=DIM, lw=1.2, ls="--")
        ax.plot(s * 100, qu * 100, color=GLOW if r["ceiling"] else COOL, lw=2)
        if r["ceiling"]:
            ax.axhline(r["g"] * 100, color=GLOW, lw=0.8, alpha=0.5)
        ax.set_title(f"{r['species']}  {r['mass_kg']:.0f} kg", fontsize=9, loc="left")
        lab = (f"g* = {r['g']*100:.0f}%" if r["ceiling"] else "no ceiling") + f"\n{int(r['n_ind'])} animals"
        ax.text(0.04, 0.95, lab, transform=ax.transAxes, va="top", fontsize=8, color=INK)
        ax.set_xlim(0, 120)
        ax.set_ylim(0, 120)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.supxlabel("terrain slope (%)", color=INK)
    fig.supylabel("90th percentile of climbing gradient (%)", color=INK)
    fig.suptitle("Where each species stops climbing straight up   (dashed: same steps, random headings)",
                 x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(FIG / f"ceiling_curves_{tag}.png", dpi=180)
    plt.close(fig)


def mass_test(tag="100m"):
    sp = pd.read_csv(RES / f"species_{tag}.csv")
    h2 = json.load(open(RES / f"h2_{tag}.json"))
    fit = sp[sp["eligible"] & sp["ceiling"]]
    fig, ax = plt.subplots(figsize=(7.5, 5))
    m = np.geomspace(2, 600, 100)
    ax.plot(m, [g_star(x) * 100 for x in m], color=DIM, lw=1.5, ls="--", label="physics sketch (Taylor + Minetti)")
    for _, r in fit.iterrows():
        lo, hi = r.get("g_lo", np.nan), r.get("g_hi", np.nan)
        if np.isfinite(lo):
            ax.plot([r["mass_kg"]] * 2, [lo * 100, hi * 100], color=GLOW, alpha=0.5, lw=2)
        ax.scatter(r["mass_kg"], r["g"] * 100, color=GLOW, s=50, zorder=5)
        ax.annotate(r["species"], (r["mass_kg"], r["g"] * 100), xytext=(5, 4), textcoords="offset points", fontsize=8)
    noc = sp[sp["eligible"] & ~sp["ceiling"]].sort_values("mass_kg")
    if len(noc):
        names = [f"{s} ({m:.0f} kg)" for s, m in zip(noc["species"], noc["mass_kg"])]
        half = (len(names) + 1) // 2
        ax.text(0.02, 0.10, "No ceiling found: " + ", ".join(names[:half]) + ",\n" + ", ".join(names[half:]),
                transform=ax.transAxes, fontsize=7.5, color=COOL)
    if "slope" in h2:
        x = np.log10(fit["mass_kg"])
        xx = np.linspace(x.min(), x.max(), 10)
        ax.plot(10**xx, 10 ** (h2["intercept"] + h2["slope"] * xx) * 100, color=GLOW, lw=1)
        ax.text(0.02, 0.04, f"fitted slope {h2['slope']:+.2f}  (95% CI {h2['slope_lo']:+.2f} to {h2['slope_hi']:+.2f});"
                f"  pre-registered prediction about -0.15", transform=ax.transAxes, fontsize=8.5, color=INK)
    elif "note" in h2:
        ax.text(0.02, 0.04, "H2 not testable: " + h2["note"], transform=ax.transAxes, fontsize=8.5, color=INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(6, 70)
    ax.set_yticks([10, 20, 30, 50])
    ax.set_yticklabels(["10", "20", "30", "50"])
    ax.set_xlabel("body mass (kg)")
    ax.set_ylabel("climbing ceiling g* (%)")
    ax.set_title("Does the climbing ceiling fall with body size?", loc="left", fontsize=13)
    ax.legend(frameon=False, loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / f"mass_test_{tag}.png", dpi=200)
    plt.close(fig)


def steep_ratio(curve, s_min=0.30):
    cr = np.array(curve)
    if len(cr) == 0:
        return np.nan
    m = cr[:, 0] >= s_min
    return float(np.average(cr[m, 3], weights=cr[m, 4])) if m.any() else np.nan


def avoidance(tag="100m"):
    """Every eligible species: steep-climb shortfall against random headings, by body mass.

    Left: the pre-registered measure (terrain gradient at the step midpoint).
    Right, if present: the exploratory raw-elevation measure.
    """
    sp = pd.read_csv(RES / f"species_{tag}.csv")
    curves = json.load(open(RES / f"curves_{tag}.json"))
    sp = sp[sp["eligible"]].copy()
    sp["ratio"] = [steep_ratio(curves[s]["ratio"]) for s in sp["species"]]
    raw_path = RES / f"exploratory_raw_{tag}.csv"
    panels = [("pre-registered: midpoint terrain gradient", sp, "ratio")]
    if raw_path.exists():
        raw = pd.read_csv(raw_path)
        raw = raw[raw["species"].isin(sp["species"])]
        panels.append(("exploratory: raw elevation change, 90th percentile", raw, "ratio_q90_steep"))
        panels.append(("exploratory: raw elevation change, median", raw, "ratio_q50_steep"))
    fig, axes = plt.subplots(1, len(panels), figsize=(5.4 * len(panels), 4.8), sharey=True)
    for ax, (title, d, col) in zip(np.atleast_1d(axes), panels):
        ax.axhline(1.0, color=DIM, lw=1, ls="--")
        ax.axhline(0.9, color=DIM, lw=0.6, ls=":")
        ax.text(2.2, 1.005, "random headings", color=DIM, fontsize=7.5, va="bottom")
        ax.text(2.2, 0.895, "pre-registered gate", color=DIM, fontsize=7.5, va="top")
        for _, r in d.iterrows():
            ceil = bool(sp.loc[sp["species"] == r["species"], "ceiling"].iloc[0])
            ax.scatter(r["mass_kg"], r[col], s=60, color=GLOW if ceil else COOL, zorder=5)
            ax.annotate(r["species"], (r["mass_kg"], r[col]), xytext=(6, -3), textcoords="offset points", fontsize=8)
        x = np.log10(d["mass_kg"].to_numpy())
        y = d[col].to_numpy()
        ok = np.isfinite(y)
        if ok.sum() >= 3:
            b, a = np.polyfit(x[ok], y[ok], 1)
            rho = pd.Series(x[ok]).corr(pd.Series(y[ok]), method="spearman")
            xx = np.linspace(x[ok].min(), x[ok].max(), 10)
            ax.plot(10**xx, a + b * xx, color=INK, lw=0.8, alpha=0.6)
            ax.text(0.02, 0.03, f"Spearman rho {rho:+.2f}, n = {ok.sum()} species", transform=ax.transAxes, fontsize=8.5, color=DIM)
        ax.set_xscale("log")
        ax.set_xlabel("body mass (kg)")
        ax.set_title(title, loc="left", fontsize=10)
    np.atleast_1d(axes)[0].set_ylabel("uphill steps on slopes of 30% and up:\nclimb used / climb under random headings")
    np.atleast_1d(axes)[0].set_ylim(0.5, 1.1)
    fig.suptitle("How hard each species avoids climbing straight up, by body size", x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG / f"avoidance_by_mass_{tag}.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    mechanism()
    tag = sys.argv[1] if len(sys.argv) > 1 else "100m"
    if (RES / f"species_{tag}.csv").exists():
        ceiling_curves(tag)
        mass_test(tag)
        avoidance(tag)


def round2():
    """Round 2: hikers by route grade (the check with a known ordering) and animals by mass."""
    hk = pd.read_csv(RES / "r2_hikers.csv")
    sp = pd.read_csv(RES / "r2_species.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1, 1.25]})
    grades = ["T1", "T2", "T3", "T4", "T5", "T6"]
    d = hk.set_index("group")
    x = np.arange(len(grades))
    y = [d.loc[f"hikers {g}", "g_obs"] * 100 for g in grades]
    lo = [d.loc[f"hikers {g}", "g_obs_lo"] * 100 for g in grades]
    hi = [d.loc[f"hikers {g}", "g_obs_hi"] * 100 for g in grades]
    n = [int(d.loc[f"hikers {g}", "n_ind"]) for g in grades]
    a1.vlines(x, lo, hi, color=GLOW, lw=3, alpha=0.6)
    a1.scatter(x, y, s=70, color=GLOW, zorder=5)
    for xi, yi, ni in zip(x, y, n):
        a1.annotate(f"{yi:.0f}%\n{ni:,} hikers", (xi, yi), xytext=(8, -4), textcoords="offset points", fontsize=7.5, color=DIM)
    a1.set_xticks(x)
    a1.set_xticklabels(["T1\nhiking", "T2\nmountain", "T3\ndifficult", "T4\nalpine", "T5\ndemanding", "T6\ndifficult\nalpine"], fontsize=8)
    a1.set_ylabel("median climb of in-bout steps that had a steeper option (%)")
    a1.set_ylim(5, 30)
    a1.set_title("Hikers: climb rises with route grade", loc="left", fontsize=11)
    a1.text(0.02, 0.97, "9,435 hikr.org hikes, Alps. Graded trails switchback;\npathless alpine routes go more directly up.",
            transform=a1.transAxes, va="top", fontsize=8, color=DIM)
    e = sp[sp["eligible"] & sp["g_obs"].notna()]
    sc = a2.scatter(e["mass_kg"], e["g_obs"] * 100, c=np.log10(e["path_per_fix"]), cmap="cool", s=80, zorder=5, vmin=1.4, vmax=2.8)
    for _, r in e.iterrows():
        a2.vlines(r["mass_kg"], r["g_obs_lo"] * 100, r["g_obs_hi"] * 100, color=DIM, lw=1.5, alpha=0.6)
        a2.annotate(f"{r['species'] if 'species' in r else r['group']}", (r["mass_kg"], r["g_obs"] * 100), xytext=(6, 3), textcoords="offset points", fontsize=8)
    t13 = d.loc["hikers T1-T3"]
    a2.scatter([80], [t13["g_obs"] * 100], marker="*", s=180, color=GLOW, zorder=6)
    a2.annotate("hikers on graded trails", (80, t13["g_obs"] * 100), xytext=(6, -12), textcoords="offset points", fontsize=8, color=GLOW)
    cb = fig.colorbar(sc, ax=a2, pad=0.01)
    cb.set_label("path per fix (m)", color=INK)
    cb.set_ticks([1.5, 2, 2.5])
    cb.set_ticklabels(["32", "100", "316"])
    cb.ax.tick_params(colors=DIM)
    a2.set_xscale("log")
    a2.set_xlim(2, 1500)
    a2.set_ylim(5, 65)
    a2.set_xlabel("body mass (kg)")
    a2.set_title("Animals: same measure, uncalibrated", loc="left", fontsize=11)
    a2.text(0.02, 0.97, "In simulation, sparser fixes inflate this measure, so species\nneed a calibration before they can be compared; the calibration\nfailed its real-world check (H0), so none is applied here.",
            transform=a2.transAxes, va="top", fontsize=8, color=DIM)
    fig.suptitle("Round 2: climbing bouts only", x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG / "round2.png", dpi=200)
    plt.close(fig)
