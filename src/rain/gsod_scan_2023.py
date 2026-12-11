"""Per-station counts from one GSOD yearly archive; produced results/rain/step1/gsod_2023_station_summary.csv,
the input from which sample.py draws the step-1 sample (flagged stations and matched controls).

Usage: python gsod_scan_2023.py <gsod 2023.tar.gz> <out.csv>
The archive is https://www.ncei.noaa.gov/data/global-summary-of-the-day/archive/2023.tar.gz (read on 8 December 2026).
Columns: days by PRCP state and flag (zeroG, zeroH, zeroI, other zeros, missing, wet), and the same restricted to days
whose FRSHTT rain indicator is set (rain_days, *_rain). Standard library only.
"""
import tarfile, csv, io, sys, collections
src, out = sys.argv[1], sys.argv[2]
tf = tarfile.open(src, "r:gz")
w = csv.writer(open(out, "w", newline="", encoding="utf8"))
w.writerow("station name lat lon n zeroG zeroG_rain zeroH zeroI zeroOther miss miss_rain wet wet_rain rain_days thunder_days zeroG_thunder".split())
k = 0
for m in tf:
    if not m.isfile() or not m.name.endswith(".csv"): continue
    f = io.TextIOWrapper(tf.extractfile(m), encoding="utf8", errors="replace")
    c = collections.Counter(); name = lat = lon = ""
    for r in csv.DictReader(f):
        name, lat, lon = r.get("NAME", ""), r.get("LATITUDE", ""), r.get("LONGITUDE", "")
        try: p = float(r["PRCP"])
        except Exception: continue
        fl = (r.get("PRCP_ATTRIBUTES") or "").strip()
        fr = (r.get("FRSHTT") or "000000").strip().zfill(6)
        rain = fr[1] == "1"; th = fr[4] == "1"
        c["n"] += 1; c["rain_days"] += rain; c["thunder_days"] += th
        if p > 99: c["miss"] += 1; c["miss_rain"] += rain
        elif p > 0: c["wet"] += 1; c["wet_rain"] += rain
        else:
            if fl == "G": c["zeroG"] += 1; c["zeroG_rain"] += rain; c["zeroG_thunder"] += th
            elif fl == "H": c["zeroH"] += 1
            elif fl == "I": c["zeroI"] += 1
            else: c["zeroOther"] += 1
    w.writerow([m.name.split("/")[-1][:-4], name, lat, lon] + [c[x] for x in "n zeroG zeroG_rain zeroH zeroI zeroOther miss miss_rain wet wet_rain rain_days thunder_days zeroG_thunder".split()])
    k += 1
print("stations", k)
