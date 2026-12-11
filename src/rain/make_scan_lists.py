"""Step 3: station-year lists for run_step3.py scan, from the step-2 scan table.

scan_list.csv           2019, 2023, 2024: stations step 2 tested outside the US, plus 300 US automatic-gauge
                        controls (tested in all three years, drawn with seed 3). 2020-2022: stations tested in
                        any of the three years in the countries with >= 5 affected station-years.
scan_list_norecord.csv  stations outside the US tested in 2019 that have no precipitation record in 2023 or 2024.
"""
import collections, csv, os, random
from common import ROOT

PROC = os.path.join(ROOT, "data", "processed", "rain", "step3")


def main():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "results", "rain", "step2", "scan_station_year.csv"), encoding="utf8")))
    aff = collections.Counter(); test = collections.defaultdict(set); ctl = collections.defaultdict(list); cc = {}
    by = collections.defaultdict(dict)
    for r in rows:
        cc[r["station"]] = r["cc"]
        by[r["station"]][int(r["year"])] = r
        if r["testable"] == "1" and r["has_record"] == "1":
            test[int(r["year"])].add(r["station"])
            if r["affected"] == "1" and r["cc"] != "US":
                aff[r["cc"]] += 1
            if r["us_asos_type"] == "1":
                ctl[int(r["year"])].append(r["station"])
    block = {c for c, n in aff.items() if n >= 5}
    random.seed(3)
    usc = set(random.sample(sorted(set(ctl[2019]) & set(ctl[2023]) & set(ctl[2024])), 300))
    anytest = set().union(*test.values())
    out = []
    for y in (2023, 2024, 2019):
        out += [(x, y) for x in sorted({x for x in test[y] if cc[x] != "US"} | usc)]
    for y in (2022, 2021, 2020):
        out += [(x, y) for x in sorted(x for x in anytest if cc[x] in block)]
    os.makedirs(PROC, exist_ok=True)
    with open(os.path.join(PROC, "scan_list.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["station", "year"]); w.writerows(out)
    nr = set()
    for st, d in by.items():
        b = d.get(2019)
        if not b or b["cc"] == "US" or b["has_record"] != "1" or b["testable"] != "1":
            continue
        for y in (2023, 2024):
            if y in d and d[y]["has_record"] != "1":
                nr.add((st, y)); nr.add((st, 2019))
    with open(os.path.join(PROC, "scan_list_norecord.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["station", "year"]); w.writerows(sorted(nr))
    print(len(out), "station-years;", len(nr), "for the lost-record scan; block countries:", " ".join(sorted(block)))


if __name__ == "__main__":
    main()
