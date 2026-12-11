"""Step 3: which records carry precipitation, per station-month, and why each lost rain day is lost.

Usage:
  python run_step3.py stations 2016-2024 [list.csv]   the step-1 stations followed over time (compact files cached)
  python run_step3.py scan 2023 2024 ... [--list f]   GSOD stations with >= 300 days (all, or those in f; files not kept)
Output: data/processed/rain/step3/{stations,scan_<year>}.jsonl, one line per station-year (resumable):
  annual counts of every feature in fields.day_features, monthly arrays for the keys in MONTHLY, and the cause
  of each lost robust rain day (fields.lost_day_cause) per month.
"""
import concurrent.futures as cf, collections, csv, gzip, json, os, sys, time, urllib.error, urllib.request
from common import OUT, RAW, ROOT, UA
from fields import CAUSES, day_features, lost_day_cause, next_day

PROC = os.path.join(ROOT, "data", "processed", "rain", "step3")
MONTHLY = ("tac", "bufr", "fm12x", "metar", "other", "tac_main", "bufr_main", "tac_aavalid", "bufr_aavalid", "metar_aavalid",
           "tac_pw", "bufr_pw", "metar_pw", "tac_aa6_pos", "tac_aa6_zero", "tac_aa24_pos", "tac_aa24_zero", "tac_aa24_trace",
           "bufr_aa99_pos", "bufr_aa99_miss", "bufr_aa24_miss", "bufr_aa24_pos", "bufr_aa24_zero", "bufr_aa6_pos", "bufr_aa6_zero",
           "days", "days_bufr", "days_tac", "days_z24_psub", "days_z24", "days_psub", "z24_tac", "z24_bufr", "z24c_tac", "z24c_bufr", "psub_tac", "psub_bufr", "psub99", "p24", "robust", "lost", "amt_days", "amt_lost",
           "gsod_wet", "gsod_zero", "gsod_miss", "gsod_zero_G", "lost_zero_G") + tuple("lost_" + c for c in CAUSES) + ("sub_mm10", "gsod_mm10")


def get_raw(station, year, keep):
    from isdraw import ISD_RAW_URL
    dest = os.path.join(RAW, "isdraw", str(year), station + ".gz")
    if keep and os.path.exists(dest):
        return gzip.decompress(open(dest, "rb").read()), None
    url = ISD_RAW_URL.format(year=year, usaf=station[:6], wban=station[6:])
    err = None
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                blob = r.read()
            if keep:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest + ".part%d" % os.getpid(), "wb") as f:
                    f.write(blob)
                os.replace(dest + ".part%d" % os.getpid(), dest)
            return gzip.decompress(blob), None
        except urllib.error.HTTPError as e:
            err = "http%d" % e.code
            if e.code in (403, 404):
                break
        except Exception as e:
            err = "net " + repr(e)[:120]
        time.sleep(2 * (k + 1))
    return None, err


def work(job):
    from isdraw import read_isd_raw
    st, year, gs, keep = job
    rec = {"station": st, "year": year}
    if gs is None:  # stations mode: per-station GSOD file
        from common import gsod_path
        from stationyear import read_gsod
        try:
            gs = read_gsod(gsod_path(st, year))
        except Exception as e:
            rec["error"] = "gsod " + repr(e)[:100]
            return rec
    data, err = get_raw(st, year, keep)
    if data is None:
        rec["error"] = err
        return rec
    try:
        feats, tot = day_features(data)
        isd, _ = read_isd_raw(data)
    except Exception as e:
        rec["error"] = "parse " + repr(e)[:160]
        return rec
    ann = collections.Counter(tot)
    mon = {k: [0] * 12 for k in MONTHLY}
    first_bufr = ""
    for d in sorted(feats):
        if d[:4] != str(year):
            continue
        f = feats[d]
        m = int(d[5:7]) - 1
        ann.update(f)
        for k in MONTHLY:
            v = f.get(k)
            if v:
                mon[k][m] += v
        mon["days"][m] += 1
        if f.get("bufr"):
            mon["days_bufr"][m] += 1
            first_bufr = first_bufr or d
        mon["days_tac"][m] += bool(f.get("tac"))
        mon["days_psub"][m] += bool(f.get("psub"))
        mon["days_z24_psub"][m] += bool(f.get("z24c"))
        mon["days_z24"][m] += bool(f.get("z24"))
    for d, g in gs.items():
        if d[:4] != str(year):
            continue
        m = int(d[5:7]) - 1
        mon["gsod_" + g[0]][m] += 1
        mon["gsod_zero_G"][m] += g[0] == "zero" and g[1] == "G"
        mon["gsod_mm10"][m] += int(round(g[2] * 10))
    for d, i in isd.items():
        if d[:4] != str(year):
            continue
        m = int(d[5:7]) - 1
        robust = len(i["rain_hours"]) >= 2 or bool(i["strong"])
        amt = bool(i["amt_pos"])
        if not (robust or amt):
            continue
        n = next_day(d)
        g0, g1 = gs.get(d), gs.get(n)
        wet = bool((g0 and g0[0] == "wet") or (g1 and g1[0] == "wet"))
        if amt:
            mon["amt_days"][m] += 1
            mon["amt_lost"][m] += not wet
        if robust:
            mon["robust"][m] += 1
            if not wet:
                mon["lost"][m] += 1
                mon["lost_zero_G"][m] += bool(g0 and g0[0] == "zero" and g0[1] == "G")
                mon["lost_" + lost_day_cause(feats.get(d, {}), feats.get(n, {}))][m] += 1
    rec["annual"] = dict(ann)
    rec["monthly"] = mon
    rec["first_bufr"] = first_bufr
    return rec


def run(jobs, outp, label):
    os.makedirs(PROC, exist_ok=True)
    done = set()
    if os.path.exists(outp):
        for line in open(outp, encoding="utf8"):
            j = json.loads(line)
            if not str(j.get("error", "")).startswith("net "):
                done.add((j["station"], j["year"]))
    jobs = [j for j in jobs if (j[0], j[1]) not in done]
    t0 = time.time(); nerr = 0
    with cf.ProcessPoolExecutor(10) as ex, open(outp, "a", encoding="utf8") as out:
        for k, rec in enumerate(ex.map(work, jobs, chunksize=4), 1):
            nerr += "error" in rec
            out.write(json.dumps(rec, separators=(",", ":")) + "\n")
            if k % 250 == 0 or k == len(jobs):
                out.flush()
                el = time.time() - t0
                print("%s  %d/%d  %.0fs  eta %.0f min  errors %d" % (label, k, len(jobs), el, el / k * (len(jobs) - k) / 60, nerr), flush=True)


def main():
    a = sys.argv[1:]
    if a[0] == "stations":
        y0, y1 = (int(x) for x in a[1].split("-"))
        lst = a[2] if len(a) > 2 else os.path.join(OUT, "extend_list.csv")
        sts = [r["station"] for r in csv.DictReader(open(lst, encoding="utf8"))]
        run([(s, y, None, True) for s in sts for y in range(y0, y1 + 1)], os.path.join(PROC, "stations.jsonl"), "stations")
    else:
        from run_step2_scan import load_gsod_year
        want = None
        if "--list" in a:  # csv with station,year: scan only those
            want = {(r["station"], int(r["year"])) for r in csv.DictReader(open(a[a.index("--list") + 1], encoding="utf8"))}
        for year in (int(x) for x in a[1:] if x.isdigit()):
            gs = load_gsod_year(year)
            sts = sorted(s for s in gs if want is None or (s, year) in want)
            print("%d: %d stations" % (year, len(sts)), flush=True)
            run([(s, year, gs[s][1], False) for s in sts], os.path.join(PROC, "scan_%d.jsonl" % year), str(year))


if __name__ == "__main__":
    main()
