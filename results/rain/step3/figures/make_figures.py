"""Step-3 figure from the committed CSV. Run: python results/rain/step3/figures/make_figures.py

onset_examples: three stations, monthly 2016-2024 (station_month_census.csv). Top row: SYNOP records per month
in the ISD file, alphanumeric (with the report text) and BUFR-derived (remark 'SYN004BUFR'). Middle row: days per
month on which a 24-hour precipitation group of zero is contradicted by a positive 1-12 hour group inside the
same 24 hours. Bottom row: share of robust rain days with no wet value in GSOD, pooled by quarter (quarters with
fewer than 5 such days are not drawn).
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import orx_figstyle as fs

fs.use_style()
STEP3 = os.path.dirname(HERE)
STATIONS = [("01241099999", "Ørland, Norway"), ("02520099999", "Såtenäs, Sweden"), ("85934099999", "Punta Arenas, Chile")]


def onset_examples():
    rows = list(csv.DictReader(open(os.path.join(STEP3, "station_month_census.csv"), encoding="utf8")))
    fig, axes = fs.figure_grid(3, 3, width=fs.WIDE, ratio=0.6, sharex=True, sharey="row")
    for c, (st, name) in enumerate(STATIONS):
        r = sorted((x for x in rows if x["station"] == st), key=lambda x: (int(x["year"]), int(x["month"])))
        t = [int(x["year"]) + (int(x["month"]) - 0.5) / 12 for x in r]
        ax = axes[0][c]
        ax.plot(t, [int(x["tac"]) for x in r], color=fs.PALETTE["blue"], lw=1.0, label="Alphanumeric SYNOP records")
        ax.plot(t, [int(x["bufr"]) for x in r], color=fs.PALETTE["orange"], lw=1.0, label="BUFR-derived SYNOP records")
        ax = axes[1][c]
        ax.bar(t, [int(x["days_z24_psub"]) for x in r], width=1 / 12, color=fs.PALETTE["purple"], linewidth=0,
               label="Days with a 24-h zero group contradicted by 1–12 h amounts")
        ax = axes[2][c]
        qx, qy = [], []
        for k in range(0, len(r), 3):
            rob = sum(int(x["robust"]) for x in r[k:k + 3]); lost = sum(int(x["lost"]) for x in r[k:k + 3])
            if rob >= 5:
                qx.append(sum(t[k:k + 3]) / len(t[k:k + 3])); qy.append(100.0 * lost / rob)
        ax.plot(qx, qy, color=fs.PALETTE["red"], lw=1.0, marker="o", markersize=2.2, label="Rain days with no wet value in GSOD")
        ax.set_ylim(0, 105)
        ax.set_xlim(2016, 2025)
        ax.set_xticks([2016, 2018, 2020, 2022, 2024])
        ax.set_xlabel("Year")
    axes[0][0].set_ylabel("Records per month")
    axes[1][0].set_ylabel("Days per month")
    axes[2][0].set_ylabel("Rain days lost (%)")
    hs, ls = [], []
    for ax in (axes[0][0], axes[1][0], axes[2][0]):
        h, l = ax.get_legend_handles_labels()
        hs += h; ls += l
    fig.legend(hs, ls, loc="outside lower center", ncol=2, frameon=False)
    flat = [a for row in axes for a in row]
    fs.panel_labels(flat, ["(%s) %s" % (chr(97 + i), STATIONS[i][1]) if i < 3 else "(%s)" % chr(97 + i) for i in range(9)])
    fs.save(fig, os.path.join(HERE, "onset_examples"), formats=("svg", "png", "pdf"))


if __name__ == "__main__":
    onset_examples()
