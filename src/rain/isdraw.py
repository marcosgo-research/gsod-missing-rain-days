"""Reader for the compact fixed-width ISD files (noaa-isd-pds.s3.amazonaws.com/data/<year>/<usaf>-<wban>-<year>.gz).

Same content as the global-hourly CSV files read by stationyear.read_isd, about ten times smaller on the wire,
which is what makes the all-station scan of step 2 feasible on a laptop. Returns the same (days, info)
structures; `python isdraw.py check` compares both readers on the station-years cached by step 1.
"""
import collections, datetime, gzip, re
from stationyear import MW_RAIN, MW_RECENT, MW_SOLID, MW_STRONG, AW_RAIN, AW_RECENT, AW_SOLID, SKIP_REPORTS

ISD_RAW_URL = "https://noaa-isd-pds.s3.amazonaws.com/data/{year}/{usaf}-{wban}-{year}.gz"
_MW = re.compile(r"MW[1-7](\d\d)(.)")
_AW = re.compile(r"AW[1-4](\d\d)(.)")
_AU = re.compile(r"AU[1-9](\d)(\d)(\d\d)\d\d\d.")
_AA = re.compile(r"AA[1-4](\d\d)(\d{4})(.)(.)")


def read_isd_raw(data):
    """data: decompressed bytes of one station-year file."""
    days = collections.defaultdict(lambda: {"reports": 0, "hours": set(), "rain_hours": set(), "recent": 0, "solid": 0,
                                           "strong": 0, "amt_pos": 0, "amt_zero": 0, "amt_mm": collections.Counter()})
    seen = set()
    info = {"report_types": collections.Counter(), "aa_periods": collections.Counter(), "aa_pos_periods": collections.Counter()}
    for line in data.decode("latin-1").split("\n"):
        if len(line) < 60:
            continue
        rt = line[41:46].strip()
        if rt.startswith(SKIP_REPORTS):
            continue
        day = "%s-%s-%s" % (line[15:19], line[19:21], line[21:23])
        hour = line[23:25]
        d = days[day]
        d["reports"] += 1
        d["hours"].add(hour)
        info["report_types"][rt] += 1
        if line[105:108] != "ADD":
            continue
        end = len(line)
        for tag in ("REM", "EQD", "QNN"):
            k = line.find(tag, 108)
            if 0 < k < end:
                end = k
        add = line[108:end]
        rain = recent = solid = strong = False
        if "MW" in add:
            for c, q in _MW.findall(add):
                if q not in "37":
                    c = int(c)
                    rain |= c in MW_RAIN; recent |= c in MW_RECENT; solid |= c in MW_SOLID; strong |= c in MW_STRONG
        if "AW" in add:
            for c, q in _AW.findall(add):
                if q not in "37":
                    c = int(c)
                    rain |= c in AW_RAIN; recent |= c in AW_RECENT; solid |= c in AW_SOLID
        if "AU" in add:
            for inten, _desc, pc in _AU.findall(add):
                if inten != "4":
                    if pc in ("01", "02"):
                        rain = True; strong |= inten == "3"
                    elif pc in ("03", "04", "05", "06", "07", "08"):
                        solid = True
        if rain:
            d["rain_hours"].add(hour)
        d["recent"] += recent; d["solid"] += solid; d["strong"] += strong
        if "AA" in add:
            for per, depth, _cond, q in _AA.findall(add):
                if q in ("3", "7") or depth == "9999":
                    continue
                per, depth = int(per), int(depth) / 10.0
                tr = datetime.datetime(int(line[15:19]), int(line[19:21]), int(line[21:23]), int(hour), int(line[25:27])) + datetime.timedelta(minutes=30)
                key = (tr.strftime("%Y%m%d%H"), per)
                if key in seen:
                    continue
                seen.add(key)
                info["aa_periods"][per] += 1
                if depth > 0:
                    info["aa_pos_periods"][per] += 1
                if per == 1 and rt != "FM-15":
                    continue
                if 1 <= per <= 24:
                    t = tr - datetime.timedelta(hours=per / 2.0)
                    dd = days[t.strftime("%Y-%m-%d")]
                    dd["amt_mm"][per] += depth
                    if per <= 6:
                        if depth > 0:
                            dd["amt_pos"] += 1
                        else:
                            dd["amt_zero"] += 1
    return days, info


def _check():
    import csv, os, urllib.request
    from common import OUT, RAW, UA
    from stationyear import read_isd
    rows = list(csv.DictReader(open(os.path.join(OUT, "sample.csv"), encoding="utf8")))[::6]
    nd = bad = 0
    for r in rows:
        st = r["station"]
        p = os.path.join(RAW, "isd", "2023", st + ".csv.gz")
        if not os.path.exists(p):
            continue
        a, _ = read_isd(p)
        url = ISD_RAW_URL.format(year=2023, usaf=st[:6], wban=st[6:])
        b, _ = read_isd_raw(gzip.decompress(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120).read()))
        diff = 0
        for day in set(a) | set(b):
            x, y = a.get(day), b.get(day)
            kx = (len(x["rain_hours"]), bool(x["strong"]), bool(x["amt_pos"]), len(x["hours"]), bool(x["solid"])) if x else None
            ky = (len(y["rain_hours"]), bool(y["strong"]), bool(y["amt_pos"]), len(y["hours"]), bool(y["solid"])) if y else None
            nd += 1
            if kx != ky:
                diff += 1
                if diff <= 2:
                    print("  diff", st, day, kx, ky)
        bad += diff
        print(st, "days", len(a), len(b), "different", diff, flush=True)
    print("TOTAL days", nd, "different", bad)


if __name__ == "__main__":
    _check()
