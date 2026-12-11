"""Step 3, alternative (a): did the station switch from manned to automatic observing in the onset year?

Proxy from the raw ISD records of the step-1 stations (compact files cached by run_step3.py): share of SYNOP
records whose present weather is coded with the automatic-station table (AW, WMO 4680) instead of the manual
one (MW, WMO 4677), and share of METAR records marked AUTO, the year before onset and the onset year.
Output: results/rain/step3/automation_at_onset.csv
"""
import csv, gzip, os
from common import OUT, RAW, ROOT
from fields import add_section, classify


def shares(st, year):
    p = os.path.join(RAW, "isdraw", str(year), st + ".gz")
    if not os.path.exists(p):
        return None
    mw = aw = met = auto = 0
    for line in gzip.decompress(open(p, "rb").read()).decode("latin-1").split("\n"):
        if len(line) < 60:
            continue
        c = classify(line)
        if c in ("tac", "bufr", "fm12x"):
            add = add_section(line)
            mw += "MW1" in add
            aw += "AW1" in add
        elif c == "metar":
            met += 1
            k = line.find("REMMET")
            auto += k > 0 and " AUTO " in line[k:k + 60]
    return mw, aw, met, auto


def main():
    rows = []
    for o in csv.DictReader(open(os.path.join(OUT, "station_onset.csv"), encoding="utf8")):
        try:
            oy = int(o["onset_year"])
        except ValueError:
            continue
        if oy <= 2016:
            continue
        b, a = shares(o["station"], oy - 1), shares(o["station"], oy)
        if not b or not a:
            continue
        sh = lambda x, y: round(x / y, 3) if y else ""
        sb, sa = sh(b[1], b[0] + b[1]), sh(a[1], a[0] + a[1])
        mb, ma = sh(b[3], b[2]), sh(a[3], a[2])
        switch = (sb != "" and sa != "" and sa - sb >= 0.5) or (mb != "" and ma != "" and ma - mb >= 0.5)
        rows.append([o["station"], o["name"], o["cc"], oy, b[0] + b[1], sb, a[0] + a[1], sa, b[2], mb, a[2], ma, int(switch)])
    with open(os.path.join(ROOT, "results", "rain", "step3", "automation_at_onset.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("station name cc onset_year synop_pw_records_before auto_code_share_before synop_pw_records_onset auto_code_share_onset metar_before metar_auto_share_before metar_onset metar_auto_share_onset switched_to_automatic".split())
        w.writerows(rows)
    print(len(rows), "stations;", sum(r[-1] for r in rows), "switched to automatic in the onset year")
    for r in rows:
        if r[-1]:
            print(r)


if __name__ == "__main__":
    main()
