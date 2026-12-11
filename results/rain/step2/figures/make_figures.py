"""Step-2 figures from the committed CSVs. Run: python results/rain/step2/figures/make_figures.py

prevalence_by_year: share of tested GSOD stations that lose >= 30 % of their robust METAR rain days, per
scanned year, with 95 % Wilson intervals (prevalence.csv).
map_affected_2023: tested stations in 2023 and the affected ones coloured by the share lost
(scan_station_year.csv).
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import orx_figstyle as fs

fs.use_style()
STEP2 = os.path.dirname(HERE)


def prevalence_by_year():
    rows = [r for r in csv.DictReader(open(os.path.join(STEP2, "prevalence.csv"), encoding="utf8")) if r["kind"] == "group"]
    series = [("non_us", "Outside the US", fs.PALETTE["red"], "o"), ("all", "All tested stations", fs.PALETTE["blue"], "s"),
              ("us_asos_type", "US automatic-gauge control", fs.BASELINE, "D")]
    fig, ax = fs.figure(fs.COLUMN, 0.75)
    for k, (key, label, color, mk) in enumerate(series):
        g = sorted((r for r in rows if r["group"] == key), key=lambda r: int(r["year"]))
        x = [int(r["year"]) + 0.12 * (k - 1) for r in g]   # side by side; no line: the years between were not scanned
        y = [float(r["pct_ge30"]) for r in g]
        lo = [float(r["pct_ge30"]) - float(r["lo_ge30"]) for r in g]
        hi = [float(r["hi_ge30"]) - float(r["pct_ge30"]) for r in g]
        ax.errorbar(x, y, yerr=[lo, hi], color=color, marker=mk, markersize=3.5, linestyle="none", elinewidth=1.0, capsize=2, label=label)
    years = sorted({int(r["year"]) for r in rows})
    ax.set_xticks(years)
    ax.set_xlim(min(years) - 0.5, max(years) + 0.5)
    ax.set_ylim(0, None)
    ax.set_xlabel("Year")
    ax.set_ylabel("Stations losing ≥ 30 % of rain days (%)")
    ax.legend(frameon=False, loc="upper left")
    fs.save(fig, os.path.join(HERE, "prevalence_by_year"), formats=("svg", "png", "pdf"))


def map_affected(year=2023):
    rows = [r for r in csv.DictReader(open(os.path.join(STEP2, "scan_station_year.csv"), encoding="utf8"))
            if r["year"] == str(year) and r["has_record"] == "1" and r["testable"] == "1"]
    ok = [r for r in rows if r["affected"] != "1"]
    aff = sorted((r for r in rows if r["affected"] == "1"), key=lambda r: float(r["share_lost"]))
    fig, ax = fs.figure(fs.WIDE, 0.5)
    ax.scatter([float(r["lon"]) for r in ok], [float(r["lat"]) for r in ok], s=1.2, color=fs.MUTED, linewidths=0,
               label="Tested, below 30 %% (n = %d)" % len(ok), rasterized=True)
    sc = ax.scatter([float(r["lon"]) for r in aff], [float(r["lat"]) for r in aff], s=9, c=[100 * float(r["share_lost"]) for r in aff],
                    cmap=fs.SEQUENTIAL + "_r", vmin=30, vmax=100, linewidths=0.2, edgecolors="black",
                    label="Rain days lost ≥ 30 %% (n = %d)" % len(aff))
    cb = fig.colorbar(sc, ax=ax, pad=0.01, fraction=0.03)
    cb.set_label("Robust rain days with no wet value in GSOD (%)")
    ax.set_xlim(-180, 180)
    ax.set_ylim(-60, 85)
    ax.set_xticks(range(-180, 181, 60))
    ax.set_yticks(range(-60, 91, 30))
    ax.set_xlabel("Longitude (degrees east)")
    ax.set_ylabel("Latitude (degrees north)")
    ax.set_aspect(1.3)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.36, 0.0), markerscale=1.5)
    fs.save(fig, os.path.join(HERE, "map_affected_%d" % year), formats=("svg", "png", "pdf"))


def chile_totals():
    """GSOD annual total as a share of the national (DMC) gauge total on the same days, ten Chilean airports."""
    import statistics
    rows = [r for r in csv.DictReader(open(os.path.join(STEP2, "gauge_pairs.csv"), encoding="utf8"))
            if r["source"] == "dmc" and float(r["gauge_mm"]) >= 50 and int(r["gauge_days"]) >= 300]
    by = {}
    for r in rows:
        by.setdefault(r["station"], {})[int(r["year"])] = 100 * float(r["gsod_mm_on_gauge_days"]) / float(r["gauge_mm"])
    fig, ax = fs.figure(fs.COLUMN, 0.75)
    for k, (st, d) in enumerate(sorted(by.items())):
        ys = sorted(d)
        ax.plot(ys, [d[y] for y in ys], color=fs.MUTED, linewidth=0.8, marker="o", markersize=1.8,
                label="One airport (n = %d)" % len(by) if k == 0 else None)
    years = sorted({y for d in by.values() for y in d})
    med = [statistics.median(d[y] for d in by.values() if y in d) for y in years]
    ax.plot(years, med, color=fs.PALETTE["red"], linewidth=1.6, marker="o", markersize=3.5, label="Median")
    ax.axhline(100, color=fs.BASELINE, linewidth=0.6, linestyle="--")
    ax.set_xticks(years)
    ax.set_xticklabels([str(y)[2:] for y in years])
    ax.set_ylim(0, 135)
    ax.set_xlabel("Year (20xx)")
    ax.set_ylabel("GSOD total / national gauge total (%)")
    ax.legend(frameon=False, loc="upper right")
    fs.save(fig, os.path.join(HERE, "chile_gsod_vs_dmc_totals"), formats=("svg", "png", "pdf"))


if __name__ == "__main__":
    prevalence_by_year()
    map_affected()
    chile_totals()
