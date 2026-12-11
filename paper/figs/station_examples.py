"""F1: annual GSOD precipitation totals at four stations, 2016-2024, against an independent record where one exists.

Run from anywhere: python paper/figs/station_examples.py
Data: results/rain/step1/station_onset.csv (GSOD annual totals, Barranquilla and Samos) and
results/rain/step2/gauge_pairs.csv (GSOD and gauge totals on the gauge's days: Orland, ECA&D series NOE00109604 of the
same station; Llano, COOP gauge USC00415272 at 4.6 km).
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import orx_figstyle as fs

ROOT = os.path.dirname(os.path.dirname(HERE))
YEARS = list(range(2016, 2025))
fs.use_style()


def onset(st):
    r = next(x for x in csv.DictReader(open(os.path.join(ROOT, "results/rain/step1/station_onset.csv"), encoding="utf8")) if x["station"] == st)
    return [float(r["gsod_mm_%d" % y]) for y in YEARS], [float(r["share_%d" % y]) for y in YEARS]


def pairs(st, source, gid):
    rows = {int(x["year"]): x for x in csv.DictReader(open(os.path.join(ROOT, "results/rain/step2/gauge_pairs.csv"), encoding="utf8"))
            if x["station"] == st and x["source"] == source and x["gauge_id"] == gid}
    return [float(rows[y]["gsod_mm_on_gauge_days"]) if y in rows else None for y in YEARS], \
           [float(rows[y]["gauge_mm"]) if y in rows else None for y in YEARS]


def main():
    fig, axes = fs.figure_grid(2, 2, width=fs.TEXT, ratio=0.62, sharex=True)
    panels = [
        ("Barranquilla, Colombia", onset("80028099999")[0], None, None),
        ("Samos, Greece", onset("16723099999")[0], None, None),
        ("Ørland, Norway", *pairs("01241099999", "ghcn:E", "NOE00109604"), "MET Norway record (ECA&D)"),
        ("Llano, Texas", *pairs("72011053983", "ghcn:7", "USC00415272"), "COOP gauge, 4.6 km"),
    ]
    flat = [a for row in axes for a in row]
    for ax, (name, gsod, ref, reflab) in zip(flat, panels):
        if ref is not None:
            ax.plot(YEARS, ref, color=fs.PALETTE["blue"], lw=1.2, marker="s", markersize=2.5, label=reflab)
        ax.plot(YEARS, gsod, color=fs.PALETTE["red"], lw=1.2, marker="o", markersize=2.5, label="GSOD")
        ax.set_ylim(0, None)
        ax.set_xticks([2016, 2018, 2020, 2022, 2024])
        ax.legend(loc="lower left", frameon=False, fontsize=6)
    for ax in flat:
        ax.set_ylabel("Annual total (mm)")
    axes[1][0].set_xlabel("Year")
    axes[1][1].set_xlabel("Year")
    fs.panel_labels(flat, ["(%s) %s" % (chr(97 + i), p[0]) for i, p in enumerate(panels)])
    fs.save(fig, os.path.join(HERE, "station_examples"), formats=("pdf", "svg", "png"))


if __name__ == "__main__":
    main()
