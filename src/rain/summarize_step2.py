"""Step 2 summary: global prevalence (scan) and independent-gauge validation. Writes results/rain/step2/.

Usage: python summarize_step2.py
Reads data/processed/rain/step2/scan_<year>.jsonl (run_step2_scan.py) and gauge_pairs.jsonl (validate_gauges.py).
"""
import collections, csv, glob, json, math, os, re, statistics
from common import OUT, ROOT
from summarize_gauges import gauge_summary

PROC = os.path.join(ROOT, "data", "processed", "rain", "step2")
OUT2 = os.path.join(ROOT, "results", "rain", "step2")
THRESH = 0.30
MIN_ROBUST = 20      # robust METAR rain days needed to test a station-year (as in step 1)
MIN_VALID = 100      # GSOD days with a wet value or a zero flagged A-G: "the station has a precipitation record"
ASOS_1H = 7000       # hourly precipitation groups in the year: US station with an automatic gauge reporting every hour
BANDS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 91)]


def wilson(k, n, z=1.96):
    if not n:
        return ("", "")
    p = k / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    d = 1 + z * z / n
    return (round(100 * (c - h) / d, 2), round(100 * (c + h) / d, 2))


def cc_of(name):
    tail = name.rsplit(",", 1)[-1].strip() if "," in name else ""
    return tail.split()[-1] if tail else "??"


def load_scan():
    rows = []
    log = open(os.path.join(PROC, "scan.log"), encoding="utf8").read() if os.path.exists(os.path.join(PROC, "scan.log")) else ""
    for path in sorted(glob.glob(os.path.join(PROC, "scan_*.jsonl"))):
        year = os.path.basename(path)[5:9]
        if not re.search(r"^%s  (\d+)/\1  " % year, log, flags=re.M):
            print("skipping unfinished scan year", year)
            continue
        seen = {}
        for line in open(path, encoding="utf8"):
            r = json.loads(line)
            seen[r["station"]] = r
        for r in seen.values():
            if "error" in r:
                rows.append({"station": r["station"], "year": r["year"], "error": r["error"], "name": r.get("name", ""),
                             "lat": r.get("lat"), "lon": r.get("lon")})
                continue
            g = lambda k: r.get(k, 0)
            rob = g("robust_days")
            m = re.search(r"(?:^| )1h:(\d+)/(\d+)", r.get("isd_aa_periods", ""))
            o = {"station": r["station"], "year": r["year"], "name": r["name"], "cc": cc_of(r["name"]), "lat": r["lat"], "lon": r["lon"],
                 "ghcn_id": r["ghcn_id"], "gsod_days": g("days") - g("gsod_norec"), "gsod_wet_days": g("gsod_wet"),
                 "gsod_zero_days": g("gsod_zero"), "gsod_zero_G": g("gsod_zero_G"), "gsod_zero_AF": g("gsod_zero_AF"),
                 "gsod_zero_H": g("gsod_zero_H"), "gsod_zero_I": g("gsod_zero_I"), "gsod_missing_days": g("gsod_miss"),
                 "gsod_valid_days": g("gsod_wet") + g("gsod_zero_G") + g("gsod_zero_AF"), "gsod_mm": g("gsod_mm"),
                 "metar_rain_days": g("rain_days"), "metar_robust_days": rob, "isd_amount_days": g("amt_days"),
                 "robust_gsod_wet_tol": g("robust_gsod_wet_tol"), "robust_gsod_zero": g("robust_gsod_zero"),
                 "robust_gsod_missing": g("robust_gsod_miss") + g("robust_gsod_norec"),
                 "amt_gsod_wet_tol": g("amt_gsod_wet_tol"), "hourly_1h_groups": int(m.group(2)) if m else 0,
                 "ghcn_days": g("ghcn_wet") + g("ghcn_zero"), "ghcn_wet_days": g("ghcn_wet"), "ghcn_mm": g("ghcn_mm"),
                 "robust_ghcn_wet_tol3": g("robust_ghcn_wet_tol3"), "ghcn_sflags": r.get("ghcn_sflags", "")}
            o["has_record"] = int(o["gsod_valid_days"] >= MIN_VALID)
            o["testable"] = int(rob >= MIN_ROBUST)
            o["share_lost"] = round(1 - o["robust_gsod_wet_tol"] / rob, 4) if rob >= MIN_ROBUST else ""
            o["share_lost_ghcn"] = round(1 - o["robust_ghcn_wet_tol3"] / rob, 4) if rob >= MIN_ROBUST and o["ghcn_days"] >= MIN_VALID else ""
            o["affected"] = int(o["has_record"] and o["testable"] and o["share_lost"] >= THRESH) if o["testable"] else 0
            lost = rob - g("robust_gsod_wet")
            o["lost_mostly"] = ("zero" if o["robust_gsod_zero"] * 2 >= lost else "missing") if lost else ""
            o["us_asos_type"] = int(o["cc"] == "US" and r["station"][6:] != "99999" and o["hourly_1h_groups"] >= ASOS_1H)
            rows.append(o)
    return rows


def prevalence(pool, label):
    n = len(pool)
    out = {"group": label, "stations": n}
    for th in (0.3, 0.5, 0.8):
        k = sum(r["share_lost"] >= th for r in pool)
        lo, hi = wilson(k, n)
        out.update({"n_ge%d" % (th * 100): k, "pct_ge%d" % (th * 100): round(100 * k / n, 2) if n else "",
                    "lo_ge%d" % (th * 100): lo, "hi_ge%d" % (th * 100): hi})
    out["median_share_lost_pct"] = round(100 * statistics.median(r["share_lost"] for r in pool), 1) if n else ""
    return out


def band(lat):
    a = abs(lat)
    for lo, hi in BANDS:
        if lo <= a < hi:
            return "%d-%d" % (lo, min(hi, 90))
    return "?"


def scan_summary(rows, S):
    ok = [r for r in rows if "error" not in r]
    cols = [c for c in ok[0] if c not in ("name",)] + ["name"]
    with open(os.path.join(OUT2, "scan_station_year.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(ok, key=lambda r: (r["year"], r["station"])))
    years = sorted({r["year"] for r in ok})
    prev, S["scan"] = [], {"years": years, "by_year": {}}
    for y in years:
        Y = [r for r in rows if r["year"] == y]
        A = [r for r in Y if "error" not in r]
        rec = [r for r in A if r["has_record"]]
        pool = [r for r in rec if r["testable"]]
        asos = [r for r in pool if r["us_asos_type"]]
        aff = [r for r in pool if r["affected"]]
        S["scan"]["by_year"][y] = {
            "gsod_stations_ge300_days": len(Y), "no_isd_file_or_error": len(Y) - len(A),
            "no_precipitation_record": len(A) - len(rec), "record_but_under_%d_robust_rain_days" % MIN_ROBUST: len(rec) - len(pool),
            "tested": len(pool), "affected": len(aff),
            "no_record_but_testable": sum(1 for r in A if not r["has_record"] and r["testable"]),
            "no_record_but_testable_days": {k: sum(r[k] for r in A if not r["has_record"] and r["testable"])
                                            for k in ("gsod_zero_I", "gsod_zero_H", "gsod_missing_days", "gsod_zero_G", "gsod_zero_AF", "gsod_wet_days")},
            "affected_lost_mostly_as_zero": sum(r["lost_mostly"] == "zero" for r in aff),
            "affected_lost_mostly_as_missing": sum(r["lost_mostly"] == "missing" for r in aff),
            "us_asos_type": prevalence(asos, "us_asos_type"),
            "us_asos_type_percentiles_share_lost_pct": {p: round(100 * sorted(r["share_lost"] for r in asos)[min(len(asos) - 1, int(p / 100 * len(asos)))], 1)
                                                        for p in (50, 90, 95, 99)} if asos else {},
        }
        groups = [("all", pool), ("us_asos_type", asos), ("us_other", [r for r in pool if r["cc"] == "US" and not r["us_asos_type"]]),
                  ("non_us", [r for r in pool if r["cc"] != "US"]), ("tropics_abs_lat_lt_23.5", [r for r in pool if abs(r["lat"]) < 23.5]),
                  ("extratropics", [r for r in pool if abs(r["lat"]) >= 23.5])]
        groups += [("lat_" + b, [r for r in pool if band(r["lat"]) == b]) for b in ["%d-%d" % (lo, min(hi, 90)) for lo, hi in BANDS]]
        for label, g in groups:
            prev.append(dict({"year": y, "kind": "group"}, **prevalence(g, label)))
        by_cc = collections.defaultdict(list)
        for r in pool:
            by_cc[r["cc"]].append(r)
        for c, g in sorted(by_cc.items(), key=lambda kv: -len(kv[1])):
            if len(g) >= 5:
                prev.append(dict({"year": y, "kind": "country"}, **prevalence(g, c)))
        # sensitivity of the headline to what counts as "has a record"
        S["scan"]["by_year"][y]["sensitivity_valid_days"] = {
            str(v): prevalence([r for r in A if r["gsod_valid_days"] >= v and r["testable"]], "valid>=%d" % v) for v in (100, 200, 300)}
        # GHCN-Daily inheritance
        g_aff = [r for r in aff if r["share_lost_ghcn"] != ""]
        by_src = collections.defaultdict(lambda: [0, 0])
        for r in g_aff:
            src = (r["ghcn_sflags"].split(":")[0] or "?")
            src = src if src in ("S", "W") else "national_or_other"
            by_src[src][0] += 1
            by_src[src][1] += r["share_lost_ghcn"] >= THRESH
        S["scan"]["by_year"][y]["ghcn"] = {
            "affected_with_ghcn_id": sum(bool(r["ghcn_id"]) for r in aff), "affected_with_ghcn_values": len(g_aff),
            "of_those_ghcn_also_ge30": sum(r["share_lost_ghcn"] >= THRESH for r in g_aff),
            "by_main_source": {k: {"stations": v[0], "ghcn_also_ge30": v[1]} for k, v in by_src.items()}}
        # downstream, cross-sectional: GSOD wet days against METAR rain days
        ratio = lambda g: round(statistics.median(r["gsod_wet_days"] / r["metar_rain_days"] for r in g if r["metar_rain_days"]), 3) if g else ""
        S["scan"]["by_year"][y]["wet_days_per_metar_rain_day_median"] = {
            "affected": ratio(aff), "not_affected": ratio([r for r in pool if not r["affected"]]), "us_asos_type": ratio(asos)}
    pcols = list(prev[0])
    with open(os.path.join(OUT2, "prevalence.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=pcols)
        w.writeheader()
        w.writerows(prev)
    # affected station list for the reference year
    ref = 2023 if 2023 in years else years[-1]
    aff = sorted((r for r in ok if r["year"] == ref and r["affected"]), key=lambda r: -r["share_lost"])
    with open(os.path.join(OUT2, "affected_stations_%d.csv" % ref), "w", newline="", encoding="utf8") as f:
        keep = ["station", "name", "cc", "lat", "lon", "ghcn_id", "ghcn_sflags", "metar_robust_days", "share_lost", "share_lost_ghcn",
                "lost_mostly", "gsod_wet_days", "gsod_zero_G", "gsod_missing_days", "gsod_mm", "ghcn_mm", "us_asos_type"]
        w = csv.DictWriter(f, fieldnames=keep, extrasaction="ignore")
        w.writeheader()
        w.writerows(aff)
    # downstream, within station: affected years against the same station's clean years
    if len(years) >= 3:
        by_st = collections.defaultdict(list)
        for r in ok:
            if r["has_record"] and r["testable"]:
                by_st[r["station"]].append(r)
        dn = []
        for st, rs in by_st.items():
            clean = [r for r in rs if r["share_lost"] < 0.15]
            bad = [r for r in rs if r["affected"]]
            if len(clean) >= 2 and bad:
                cm, cw = statistics.median(r["gsod_mm"] for r in clean), statistics.median(r["gsod_wet_days"] for r in clean)
                cr = statistics.median(r["metar_robust_days"] for r in clean)
                for r in bad:
                    if cm > 0 and cw > 0:
                        dn.append({"station": st, "name": r["name"], "cc": r["cc"], "year": r["year"], "share_lost": r["share_lost"],
                                   "gsod_mm": r["gsod_mm"], "clean_years": len(clean), "clean_median_mm": round(cm, 1),
                                   "total_ratio": round(r["gsod_mm"] / cm, 3), "gsod_wet_days": r["gsod_wet_days"],
                                   "clean_median_wet_days": cw, "wet_day_ratio": round(r["gsod_wet_days"] / cw, 3),
                                   "metar_robust_days": r["metar_robust_days"], "clean_median_robust_days": cr,
                                   "robust_day_ratio": round(r["metar_robust_days"] / cr, 3) if cr else ""})
        if dn:
            with open(os.path.join(OUT2, "downstream_within_station.csv"), "w", newline="", encoding="utf8") as f:
                w = csv.DictWriter(f, fieldnames=list(dn[0]))
                w.writeheader()
                w.writerows(dn)
            q = lambda v: [round(x, 3) for x in (statistics.quantiles(v, n=4)[0], statistics.median(v), statistics.quantiles(v, n=4)[2])]
            S["scan"]["downstream_within_station"] = {
                "note": "affected station-years against the median of the same station's years with < 15 % lost (at least two); [q25, median, q75]",
                "station_years": len(dn), "stations": len({d["station"] for d in dn}),
                "annual_total_ratio": q([d["total_ratio"] for d in dn]), "wet_day_count_ratio": q([d["wet_day_ratio"] for d in dn]),
                "metar_robust_rain_day_ratio": q([d["robust_day_ratio"] for d in dn if d["robust_day_ratio"] != ""]),
                "by_severity": {lab: {"station_years": len(g), "annual_total_ratio": q([d["total_ratio"] for d in g]),
                                      "wet_day_count_ratio": q([d["wet_day_ratio"] for d in g])}
                                for lab, g in (("30-50", [d for d in dn if d["share_lost"] < 0.5]),
                                               ("50-80", [d for d in dn if 0.5 <= d["share_lost"] < 0.8]),
                                               (">=80", [d for d in dn if d["share_lost"] >= 0.8])) if len(g) >= 4}}
        # persistence
        per = collections.Counter()
        for st, rs in by_st.items():
            k = sum(r["affected"] for r in rs)
            if k:
                per[(k, len(rs))] += 1
        S["scan"]["stations_ever_affected"] = sum(per.values())
        S["scan"]["stations_tested_any_year"] = len(by_st)
        S["scan"]["affected_years_per_station"] = dict(sorted(collections.Counter(k for (k, _), v in per.items() for _ in range(v)).items()))
    return ok


def main():
    os.makedirs(OUT2, exist_ok=True)
    S = {}
    rows = load_scan()
    ok = scan_summary(rows, S) if rows else []
    table = gauge_summary(S)
    json.dump(S, open(os.path.join(OUT2, "summary.json"), "w", encoding="utf8"), indent=1)
    return S, table


if __name__ == "__main__":
    S, table = main()
    print(json.dumps(S.get("gauges", {}), indent=1)[:9000])
