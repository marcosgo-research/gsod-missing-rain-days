"""Build the step-1 sample from the 2023 GSOD station scan (gsod_2023_station_summary.csv).

Groups: flagged (>= 300 days, rain reported on >= 30 days, >= 100 valid-looking days, wet days < half of
rain-reported days), matched control (unflagged, same country, nearest latitude), negative control (20 large
US ASOS airports), positive control (Barranquilla). Also resolves the GHCN-Daily id of each station.
"""
import csv, gzip, math, os, sys
from common import OUT, ghcn_stations_path

# Built by gsod_scan_2023.py from the GSOD 2023 yearly archive (downloaded 8 December 2026); kept in the repository
# so the sample can be rebuilt.
DEFAULT_SUMMARY = os.path.join(OUT, "gsod_2023_station_summary.csv")
NEG = ["ATLANTA HARTSFIELD", "CHICAGO OHARE", "DAL FTW WSCMO", "DENVER INTERNATIONAL", "LOS ANGELES INTERNATIONAL",
       "SEATTLE TACOMA", "MIAMI INTERNATIONAL", "BOSTON", "PHOENIX SKY HARBOR", "MINNEAPOLIS ST. PAUL", "HOUSTON INTERCONTINENTAL",
       "NEW ORLEANS INTERNATIONAL", "ST LOUIS LAMBERT", "SALT LAKE CITY INTERNATIONAL", "PORTLAND INTERNATIONAL",
       "NASHVILLE INTERNATIONAL", "KANSAS CITY INTERNATIONAL", "TAMPA INTERNATIONAL", "HONOLULU INTERNATIONAL",
       "SAN JUAN L M MARIN", "JOHN F KENNEDY", "WASHINGTON REAGAN", "CHARLOTTE DOUGLAS", "DETROIT METRO", "ORLANDO INTERNATIONAL"]
BARRANQUILLA = "80028099999"


def load(path):
    rows = []
    for r in csv.DictReader(open(path, encoding="utf8")):
        for k in r:
            if k not in ("station", "name"):
                try:
                    r[k] = float(r[k])
                except ValueError:
                    r[k] = float("nan")
        tail = r["name"].rsplit(",", 1)[-1].strip() if "," in r["name"] else ""
        r["cc"] = tail.split()[-1] if tail else "??"
        rows.append(r)
    return rows


def ghcn_index():
    by_wmo, ids = {}, {}
    with gzip.open(ghcn_stations_path(), "rt", encoding="utf8", errors="replace") as f:
        for line in f:
            gid, lat, lon, wmo = line[:11], float(line[12:20]), float(line[21:30]), line[80:85].strip()
            ids[gid] = (lat, lon)
            if wmo:
                by_wmo.setdefault(wmo, []).append((gid, lat, lon))
    return by_wmo, ids


def ghcn_id(r, by_wmo, ids):
    usaf, wban = r["station"][:6], r["station"][6:]
    cands = []
    if wban != "99999":
        for pre in ("USW000", "RQW000", "GQW000", "VQW000", "CQW000", "AQW000"):
            if pre + wban in ids:
                cands.append((pre + wban,) + ids[pre + wban])
    cands += by_wmo.get(usaf[:5], []) if usaf.endswith("0") else []
    best = None
    for gid, lat, lon in cands:
        d = math.hypot(lat - r["lat"], (lon - r["lon"]) * math.cos(math.radians(r["lat"])))
        if d < 0.25 and (best is None or d < best[1]):
            best = (gid, d)
    return best[0] if best else ""


def main():
    rows = load(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SUMMARY)
    pool = [r for r in rows if r["n"] >= 300 and r["rain_days"] >= 30 and r["zeroG"] + r["wet"] >= 100 and not math.isnan(r["lat"])]
    for r in pool:
        r["ratio"] = r["wet"] / r["rain_days"]
    flagged = sorted((r for r in pool if r["ratio"] < 0.5), key=lambda r: r["station"])
    used = {r["station"] for r in flagged} | {BARRANQUILLA}
    neg = []
    for key in NEG:
        hit = [r for r in pool if r["cc"] == "US" and r["name"].upper().startswith(key) and r["station"][6:] != "99999"
               and r["station"] not in used and r["n"] >= 360]
        if hit and len(neg) < 20:
            neg.append(hit[0]); used.add(hit[0]["station"])
    unfl = [r for r in pool if r["ratio"] >= 0.5 and r["station"] not in used]
    control = []
    for f in flagged:
        same = [r for r in unfl if r["cc"] == f["cc"] and r["station"] not in used]
        how = "same_country"
        if not same:
            same = [r for r in unfl if r["station"] not in used and int(abs(r["lat"]) // 10) == int(abs(f["lat"]) // 10)
                    and (r["cc"] == "US") == (f["cc"] == "US")]
            how = "same_lat_band"
        c = min(same, key=lambda r: (abs(r["lat"] - f["lat"]), abs(r["lon"] - f["lon"])))
        used.add(c["station"]); control.append((c, f["station"], how))
    by_wmo, ids = ghcn_index()
    pos = [r for r in rows if r["station"] == BARRANQUILLA]
    out = [(r, "flagged", "", "") for r in flagged] + [(c, "control", m, h) for c, m, h in control] + \
          [(r, "negative_us_asos", "", "") for r in neg] + [(r, "positive_barranquilla", "", "") for r in pos]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "sample.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("station name cc lat lon group matched_to match_rule ghcn_id scan_n scan_zeroG scan_zeroH scan_zeroI scan_miss scan_wet scan_rain_days scan_ratio".split())
        for r, g, m, h in out:
            ratio = r["wet"] / r["rain_days"] if r["rain_days"] else float("nan")
            w.writerow([r["station"], r["name"], r["cc"], r["lat"], r["lon"], g, m, h, ghcn_id(r, by_wmo, ids)] +
                       [int(r[k]) for k in ("n", "zeroG", "zeroH", "zeroI", "miss", "wet", "rain_days")] + [round(ratio, 3)])
    import collections
    print("pool", len(pool), "sample", collections.Counter(g for _, g, _, _ in out))
    print("control match rule", collections.Counter(h for _, _, h in control))
    print("with GHCN id", collections.Counter((g, bool(ghcn_id(r, by_wmo, ids))) for r, g, _, _ in out))
    print("negative:", [r["name"] for r in neg])


if __name__ == "__main__":
    main()
