"""Download and score station-years. Usage:
  python run_step1.py sample 2023                 # every station in results/rain/step1/sample.csv
  python run_step1.py extend 2016-2024 [list.csv] # stations listed in confirmed_stations.csv (or given file)
Appends to results/rain/step1/station_year.csv (resumable: finished station-years are skipped).
"""
import concurrent.futures as cf, csv, json, os, sys, time, traceback
from common import OUT, ghcn_path, gsod_path, isd_path
from stationyear import derive, station_year

RAWJSON = os.path.join(OUT, "station_year_counts.jsonl")


def prefetch(job):
    st, year, gid = job
    try:
        gsod_path(st, year); isd_path(st, year)
        if gid:
            ghcn_path(gid)
        return job, None
    except Exception as e:
        return job, repr(e)


def main():
    mode, yrs = sys.argv[1], sys.argv[2]
    years = list(range(int(yrs.split("-")[0]), int(yrs.split("-")[-1]) + 1))
    src = os.path.join(OUT, "sample.csv")
    stations = {r["station"]: r for r in csv.DictReader(open(src, encoding="utf8"))}
    if mode == "extend":
        lst = sys.argv[3] if len(sys.argv) > 3 else os.path.join(OUT, "confirmed_stations.csv")
        keep = [r["station"] for r in csv.DictReader(open(lst, encoding="utf8"))]
        stations = {s: stations[s] for s in keep}
    done = set()
    if os.path.exists(RAWJSON):
        for line in open(RAWJSON, encoding="utf8"):
            j = json.loads(line); done.add((j["station"], j["year"]))
    jobs = [(s, y, r["ghcn_id"]) for s, r in stations.items() for y in years if (s, y) not in done]
    print("jobs", len(jobs), "already done", len(done), flush=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(4) as ex, open(RAWJSON, "a", encoding="utf8") as out:
        for k, (job, err) in enumerate(ex.map(prefetch, jobs), 1):
            st, year, gid = job
            rec = {"station": st, "year": year, "ghcn_id": gid}
            if err:
                rec["error"] = err
            else:
                try:
                    rec.update(station_year(st, year, gid))
                except Exception:
                    rec["error"] = traceback.format_exc()[-400:]
            if "error" not in rec:
                out.write(json.dumps(rec) + "\n"); out.flush()
            else:
                print("ERROR", st, year, rec["error"], flush=True)
            if k % 10 == 0 or k == len(jobs):
                print("%d/%d  %.0fs  last=%s %d rain_days=%s" % (k, len(jobs), time.time() - t0, st, year, rec.get("rain_days")), flush=True)


if __name__ == "__main__":
    main()
