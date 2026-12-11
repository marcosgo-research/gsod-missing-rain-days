"""Step 2A: compare GSOD and GHCN-Daily with independent daily gauges for every step-1 sample station.

Usage: python validate_gauges.py [station ...]   (downloads what is missing; cached and resumable)
Writes data/processed/rain/step2/gauge_pairs.jsonl (station x gauge x year); summarize_step2.py turns it into
results/rain/step2/gauge_pairs.csv and gauge_validation.csv.

A gauge wet day is a day with >= WET_MM in the gauge record. It counts as captured when GSOD (or GHCN-Daily)
has a wet value on the day before, the day or the day after: national records use local or morning-to-morning
days, GSOD uses UTC days, so a one-day shift either way is normal.
"""
import csv, datetime, json, os, sys
from common import DAYS, OUT, ROOT, gsod_path
from gauges import Y0, Y1, all_gauges
from stationyear import read_ghcn, read_gsod

OUT2 = os.path.join(ROOT, "results", "rain", "step2")
WET_MM = 1.0


def shift(d, k):
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=k)).isoformat()


def compare(g, gs, gh, metar, year):
    days = {d: v for d, v in g["days"].items() if d[:4] == str(year)}
    if not days:
        return None
    wet = [d for d in days if days[d] >= WET_MM]
    win = lambda tab, d: any((tab.get(x) or ("norec",))[0] == "wet" for x in (shift(d, -1), d, shift(d, 1)))
    st = lambda tab, d: (tab.get(d) or ("norec",))[0]
    r = {"year": year, "gauge_days": len(days), "gauge_mm": round(sum(days.values()), 1), "gauge_wet_days": len(wet),
         "gauge_days_ge0.1": sum(v >= 0.1 for v in days.values()),
         "wet_gsod_captured": sum(win(gs, d) for d in wet), "wet_ghcn_captured": sum(win(gh, d) for d in wet),
         "wet_gsod_wet_sameday": sum(st(gs, d) == "wet" for d in wet), "wet_gsod_zero_sameday": sum(st(gs, d) == "zero" for d in wet),
         "wet_gsod_missing_sameday": sum(st(gs, d) in ("miss", "norec") for d in wet),
         "wet_ghcn_zero_sameday": sum(st(gh, d) == "zero" for d in wet),
         "gsod_days_on_gauge_days": sum(st(gs, d) != "norec" for d in days),
         "gsod_mm_on_gauge_days": round(sum(gs[d][2] for d in days if st(gs, d) == "wet"), 1),
         "gsod_wet_days_ge1mm_on_gauge_days": sum(st(gs, d) == "wet" and gs[d][2] >= WET_MM for d in days),
         "ghcn_days_on_gauge_days": sum(st(gh, d) in ("wet", "zero") for d in days),
         "ghcn_mm_on_gauge_days": round(sum(gh[d][1] for d in days if st(gh, d) == "wet"), 1),
         "ghcn_wet_days_ge1mm_on_gauge_days": sum(st(gh, d) == "wet" and gh[d][1] >= WET_MM for d in days),
         # the other direction: GSOD wet (>= 1 mm) where the gauge has nothing within a day either side
         "gsod_wet_ge1mm_gauge_dry_window": sum(st(gs, d) == "wet" and gs[d][2] >= WET_MM and
                                                 all(days.get(x, 0.0) < 0.1 for x in (shift(d, -1), d, shift(d, 1))) for d in days)}
    # one fixed day offset per station-year (the best of -1, 0, +1) instead of a three-day window, which
    # captures by chance where it rains on most days
    for src, tab in (("gsod", gs), ("ghcn", gh)):
        offs = {k: sum(st(tab, shift(d, k)) == "wet" for d in wet) for k in (-1, 0, 1)}
        best = max(offs, key=lambda k: (offs[k], -abs(k)))
        r["%s_best_offset" % src] = best
        r["wet_%s_captured_best_offset" % src] = offs[best]
    n = len(wet)
    r["gsod_missed_share_best_offset"] = round(1 - r["wet_gsod_captured_best_offset"] / n, 4) if n else ""
    r["ghcn_missed_share_best_offset"] = round(1 - r["wet_ghcn_captured_best_offset"] / n, 4) if n and r["ghcn_days_on_gauge_days"] else ""
    r["gsod_missed_share"] = round(1 - r["wet_gsod_captured"] / n, 4) if n else ""
    r["ghcn_missed_share"] = round(1 - r["wet_ghcn_captured"] / n, 4) if n and r["ghcn_days_on_gauge_days"] else ""
    if metar and year == 2023:
        rob = [d for d in metar if metar[d]["robust"] == "1" and all(x in days for x in (shift(d, -1), d, shift(d, 1)))]
        r["metar_robust_days_with_gauge"] = len(rob)
        r["metar_robust_gauge_ge0.1_window"] = sum(any(days[x] >= 0.1 for x in (shift(d, -1), d, shift(d, 1))) for d in rob)
        r["wet_metar_rain_window"] = sum(any(x in metar and int(metar[x]["rain_hours"]) >= 1 for x in (shift(d, -1), d, shift(d, 1))) for d in wet)
    return r


def main():
    os.makedirs(OUT2, exist_ok=True)
    sample = {}
    for r in csv.DictReader(open(os.path.join(OUT, "sample.csv"), encoding="utf8")):
        sample.setdefault(r["station"], r)
    only = set(sys.argv[1:])
    rows = []
    cache = os.path.join(ROOT, "data", "processed", "rain", "step2", "gauge_pairs.jsonl")
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    done = {}
    if os.path.exists(cache):
        for line in open(cache, encoding="utf8"):
            j = json.loads(line)
            done[j["station"]] = j["rows"]
    with open(cache, "a", encoding="utf8") as cf:
        for k, (st, s) in enumerate(sorted(sample.items()), 1):
            if only and st not in only:
                continue
            if st in done and not only:
                rows += done[st]
                continue
            lat, lon = float(s["lat"]), float(s["lon"])
            gauges = all_gauges(st, s["cc"], lat, lon)
            mine = []
            if gauges:
                gs = {}
                for y in range(Y0, Y1 + 1):
                    gs.update(read_gsod(gsod_path(st, y)))
                gh = read_ghcn(s["ghcn_id"])
                mp = os.path.join(DAYS, "%s_2023.csv" % st)
                metar = {r["date"]: r for r in csv.DictReader(open(mp, encoding="utf8"))} if os.path.exists(mp) else {}
                for g in gauges:
                    if g["gauge_id"] == s["ghcn_id"] and g["source"].startswith("ghcn"):
                        g["own_ghcn_record"] = True
                    for y in range(Y0, Y1 + 1):
                        r = compare(g, gs, gh, metar, y)
                        if r:
                            r = dict({"station": st, "name": s["name"], "cc": s["cc"], "group": s["group"], "source": g["source"],
                                      "gauge_id": g["gauge_id"], "gauge_name": g["name"], "dist_km": g["dist_km"],
                                      "own_ghcn_record": int(bool(g.get("own_ghcn_record")))}, **r)
                            mine.append(r)
            cf.write(json.dumps({"station": st, "rows": mine}) + "\n"); cf.flush()
            rows += mine
            print("%d/%d %s %s gauges=%d %s" % (k, len(sample), st, s["name"][:28], len(gauges),
                                               " ".join("%s:%s@%.1fkm" % (g["source"], g["gauge_id"], g["dist_km"]) for g in gauges)[:150]), flush=True)
    print("pairs", len(rows), "stations with a gauge", len({r["station"] for r in rows}))


if __name__ == "__main__":
    main()
