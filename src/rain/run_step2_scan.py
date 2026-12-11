"""Step 2B: score every GSOD station with >= MIN_DAYS daily records in a year against its own hourly reports.

Usage: python run_step2_scan.py 2023 [2019 2024 ...] [--limit N]
Inputs (cached under data/raw/rain, not committed):
  gsod_tar/<year>.tar.gz   https://www.ncei.noaa.gov/data/global-summary-of-the-day/archive/<year>.tar.gz
  ghcn_year/<year>.csv.gz  https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/<year>.csv.gz
  ISD hourly reports are streamed from noaa-isd-pds (compact format, see isdraw.py) and not kept.
Output: data/processed/rain/step2/scan_<year>.jsonl, one line of counts per station-year (resumable).
"""
import concurrent.futures as cf, csv, gzip, io, json, os, pickle, sys, tarfile, time, urllib.error, urllib.request
from common import RAW, ROOT, UA, fetch
from stationyear import INCH, score

PROC = os.path.join(ROOT, "data", "processed", "rain", "step2")
MIN_DAYS = 300
GSOD_TAR = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/archive/{y}.tar.gz"
GHCN_YEAR = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_year/{y}.csv.gz"


def load_gsod_year(year):
    """station -> (meta, {date: (status, flag, mm, frshtt_rain)}) for stations with >= MIN_DAYS records."""
    pk = os.path.join(PROC, "gsod_%d.pkl" % year)
    if os.path.exists(pk):
        return pickle.load(open(pk, "rb"))
    path = fetch(GSOD_TAR.format(y=year), os.path.join(RAW, "gsod_tar", "%d.tar.gz" % year), timeout=3000)
    out = {}
    with tarfile.open(path, "r:gz") as tf:
        for mem in tf:
            if not mem.name.endswith(".csv"):
                continue
            rows = list(csv.DictReader(io.TextIOWrapper(tf.extractfile(mem), encoding="utf8", errors="replace", newline="")))
            if len(rows) < MIN_DAYS:
                continue
            days = {}
            for r in rows:
                try:
                    p = float(r["PRCP"])
                except (KeyError, ValueError):
                    continue
                fl = (r.get("PRCP_ATTRIBUTES") or "").strip()
                fr = (r.get("FRSHTT") or "").strip().zfill(6)
                st = "miss" if p > 99 else ("wet" if p > 0 else "zero")
                days[r["DATE"][:10]] = (st, fl, 0.0 if st == "miss" else p * INCH, fr[1] == "1")
            r = rows[0]
            try:
                lat, lon = float(r["LATITUDE"]), float(r["LONGITUDE"])
            except ValueError:
                lat = lon = float("nan")
            out[r["STATION"]] = ({"name": r["NAME"], "lat": lat, "lon": lon, "elev": r.get("ELEVATION", "")}, days)
    os.makedirs(PROC, exist_ok=True)
    pickle.dump(out, open(pk, "wb"), 4)
    return out


def load_ghcn_year(year, wanted):
    """gid -> {date: (status, mm, mflag, qflag, sflag)} for PRCP of the wanted ids."""
    pk = os.path.join(PROC, "ghcn_%d.pkl" % year)
    if os.path.exists(pk):
        return pickle.load(open(pk, "rb"))
    path = fetch(GHCN_YEAR.format(y=year), os.path.join(RAW, "ghcn_year", "%d.csv.gz" % year), timeout=3000)
    out = {}
    with gzip.open(path, "rt", encoding="utf8", errors="replace") as f:
        for line in f:
            if line[21:25] != "PRCP" or line[:11] not in wanted:
                continue
            p = line.rstrip("\n").split(",")
            try:
                v = int(p[3])
            except ValueError:
                continue
            d = p[1]
            st = "qc" if p[5].strip() else ("wet" if v > 0 else "zero")
            out.setdefault(p[0], {})["%s-%s-%s" % (d[:4], d[4:6], d[6:8])] = (st, v / 10.0, p[4].strip(), p[5].strip(), p[6].strip())
    pickle.dump(out, open(pk, "wb"), 4)
    return out


def ghcn_ids(gs):
    from sample import ghcn_id, ghcn_index
    by_wmo, ids = ghcn_index()
    out = {}
    for st, (meta, _) in gs.items():
        if meta["lat"] == meta["lat"]:
            out[st] = ghcn_id({"station": st, "lat": meta["lat"], "lon": meta["lon"]}, by_wmo, ids)
    return out


def work(job):
    from isdraw import ISD_RAW_URL, read_isd_raw
    st, year, gid, days, gh = job
    rec = {"station": st, "year": year, "ghcn_id": gid}
    url = ISD_RAW_URL.format(year=year, usaf=st[:6], wban=st[6:])
    data, err = None, None
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                data = gzip.decompress(r.read())
            break
        except urllib.error.HTTPError as e:
            err = "http%d" % e.code
            if e.code in (403, 404):
                break
        except Exception as e:
            err = "net " + repr(e)[:120]
        time.sleep(2 * (k + 1))
    if data is None:
        rec["error"] = err
        return rec
    try:
        isd, info = read_isd_raw(data)
        m = score(st, year, days, gh, isd, info, False)
    except Exception as e:
        rec["error"] = "score " + repr(e)[:160]
        return rec
    rec.update({k: v for k, v in m.items() if not k.startswith("dry_") and "_on_gsod_" not in k})
    rec["isd_bytes"] = len(data)
    return rec


def main():
    args = sys.argv[1:]
    limit = None
    if "--limit" in args:
        k = args.index("--limit")
        limit = int(args[k + 1])
        args = args[:k] + args[k + 2:]
    os.makedirs(PROC, exist_ok=True)
    for year in map(int, args):
        t0 = time.time()
        gs = load_gsod_year(year)
        gids = ghcn_ids(gs)
        gh = load_ghcn_year(year, set(gids.values()) - {""})
        print("%d: %d stations with >= %d GSOD days, %d with a GHCN id, %d with GHCN PRCP; loaded in %.0fs" %
              (year, len(gs), MIN_DAYS, sum(bool(v) for v in gids.values()), len(gh), time.time() - t0), flush=True)
        outp = os.path.join(PROC, "scan_%d.jsonl" % year)
        done = set()
        if os.path.exists(outp):
            for line in open(outp, encoding="utf8"):
                j = json.loads(line)
                if not str(j.get("error", "")).startswith("net "):
                    done.add(j["station"])
        todo = sorted(s for s in gs if s not in done)[:limit]
        jobs = ((s, year, gids.get(s, ""), gs[s][1], gh.get(gids.get(s, ""), {})) for s in todo)
        t0 = time.time(); nerr = 0
        with cf.ProcessPoolExecutor(10) as ex, open(outp, "a", encoding="utf8") as out:
            for k, rec in enumerate(ex.map(work, jobs, chunksize=4), 1):
                meta = gs[rec["station"]][0]
                rec.update(name=meta["name"], lat=meta["lat"], lon=meta["lon"])
                nerr += "error" in rec
                out.write(json.dumps(rec) + "\n")
                if k % 250 == 0 or k == len(todo):
                    out.flush()
                    el = time.time() - t0
                    print("%d  %d/%d  %.0fs  eta %.0f min  errors %d" % (year, k, len(todo), el, el / k * (len(todo) - k) / 60, nerr), flush=True)


if __name__ == "__main__":
    main()
