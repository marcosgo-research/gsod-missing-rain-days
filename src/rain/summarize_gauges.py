"""Step 2A summary: station-level verdict of the independent gauges (called by summarize_step2.py)."""
import collections, csv, json, os, statistics
from common import OUT, ROOT

PROC = os.path.join(ROOT, "data", "processed", "rain", "step2")
OUT2 = os.path.join(ROOT, "results", "rain", "step2")
THRESH = 0.30
CONTRA = 0.20        # below this share of gauge wet days missed, the gauge contradicts a METAR-based loss
GAUGE_MIN_DAYS, GAUGE_MIN_WET = 250, 15
RATIO = 0.75         # GSOD total / gauge total on the same days


def gauge_kind(r, s):
    """'same_station': the national record of the station itself (it tests the path from the station to GSOD, not
    the station's gauge). 'separate': another gauge within 10 km (it tests both)."""
    src = r["source"]
    if r.get("own_ghcn_record") or src == "dmc":
        return "same_station"
    if src == "eccc":
        own = s["ghcn_id"][-7:] == r["gauge_id"] if s["ghcn_id"] else r["dist_km"] <= 0.5
        return "same_station" if own else "separate"
    if src in ("smn", "ecad", "ghcn:E") and r["dist_km"] <= 1.5:
        return "same_station"
    return "separate"


def verdict(p, amounts=True):
    """confirms: the gauge's wet days are missing from GSOD AND so is the water (GSOD total on the same days under
    RATIO of the gauge total). contradicts: neither. With amounts=False only the wet days are used."""
    x = p["gsod_missed_share_best_offset"]
    if not amounts:
        return "confirms" if x >= THRESH else ("contradicts" if x < CONTRA else "inconclusive")
    q = p["gsod_mm_on_gauge_days"] / p["gauge_mm"] if p["gauge_mm"] else 1.0
    if x >= THRESH and q < RATIO:
        return "confirms"
    if x < CONTRA and q >= RATIO:
        return "contradicts"
    return "inconclusive"


def gauge_summary(S):
    path = os.path.join(PROC, "gauge_pairs.jsonl")
    if not os.path.exists(path):
        return []
    sample = {}
    for r in csv.DictReader(open(os.path.join(OUT, "sample.csv"), encoding="utf8")):
        if r["station"] not in sample or r["group"].startswith("positive"):
            sample[r["station"]] = r
    pairs = {}
    for line in open(path, encoding="utf8"):
        j = json.loads(line)
        # ECA&D series whose provider is "GSOD" are GSOD itself, not a national record
        pairs[j["station"]] = [r for r in j["rows"] if not (r["source"] == "ecad" and r["gauge_name"].endswith("(GSOD)"))]
    for st in pairs:   # the IDEAM catalogue lists some gauges twice
        seen = set()
        pairs[st] = [r for r in pairs[st] if (r["source"], r["gauge_id"], r["year"]) not in seen
                     and not seen.add((r["source"], r["gauge_id"], r["year"]))]
    for st, rs in pairs.items():
        for r in rs:
            r["gauge_kind"] = gauge_kind(r, sample[st])
            r.pop("own_ghcn_record", None)
    s1 = {r["station"]: r for r in csv.DictReader(open(os.path.join(OUT, "station_year.csv"), encoding="utf8")) if r["year"] == "2023"}
    conf = {r["station"] for r in csv.DictReader(open(os.path.join(OUT, "confirmed_stations.csv"), encoding="utf8"))}
    allrows = [r for rs in pairs.values() for r in rs]
    cols = []
    for r in allrows:
        for c in r:
            if c not in cols:
                cols.append(c)
    with open(os.path.join(OUT2, "gauge_pairs.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="")
        w.writeheader()
        w.writerows(allrows)
    table = []
    for st, s in sorted(sample.items()):
        rs = pairs.get(st, [])
        y23 = [r for r in rs if r["year"] == 2023]
        usable = [r for r in y23 if r["gauge_days"] >= GAUGE_MIN_DAYS and r["gauge_wet_days"] >= GAUGE_MIN_WET]
        grp = "positive_barranquilla" if st == "80028099999" else s["group"]
        row = {"station": st, "name": s["name"], "cc": s["cc"], "lat": s["lat"], "lon": s["lon"], "group": grp,
               "metar_confirmed_step1": int(st in conf or grp.startswith("positive")),
               "metar_share_lost_2023": (s1.get(st) or {}).get("robust_gsod_notwet_tol_share", ""),
               "gauges_found_2023": len(y23), "gauges_usable_2023": len(usable)}
        best = {}
        for kind in ("separate", "same_station"):
            g = [r for r in usable if r["gauge_kind"] == kind]
            if g:
                best[kind] = min(g, key=lambda r: (r["dist_km"], -r["gauge_days"]))
                row["verdict_" + kind] = verdict(best[kind])
                row["missed_" + kind] = best[kind]["gsod_missed_share_best_offset"]
            else:
                row["verdict_" + kind] = row["missed_" + kind] = ""
        sep = [r for r in usable if r["gauge_kind"] == "separate"]
        row["separate_gauges_usable"] = len(sep)
        row["separate_gauges_ge30"] = sum(r["gsod_missed_share_best_offset"] >= THRESH for r in sep)
        p = best.get("separate") or best.get("same_station")
        row["verdict"] = verdict(p) if p else "no_usable_gauge"
        row["verdict_wet_days_only"] = verdict(p, False) if p else "no_usable_gauge"
        row["verdict_from"] = p["gauge_kind"] if p else ""
        if p:
            row.update({"gauge_source": p["source"], "gauge_id": p["gauge_id"], "gauge_name": p["gauge_name"], "dist_km": p["dist_km"],
                        "gauge_days": p["gauge_days"], "gauge_wet_days": p["gauge_wet_days"],
                        "gsod_missed_share": p["gsod_missed_share_best_offset"], "gsod_missed_share_3day_window": p["gsod_missed_share"],
                        "ghcn_missed_share": p["ghcn_missed_share_best_offset"], "ghcn_missed_share_3day_window": p["ghcn_missed_share"],
                        "gauge_mm": p["gauge_mm"], "gsod_mm_same_days": p["gsod_mm_on_gauge_days"],
                        "ghcn_mm_same_days": p["ghcn_mm_on_gauge_days"] if p["ghcn_days_on_gauge_days"] else "",
                        "gsod_total_ratio": round(p["gsod_mm_on_gauge_days"] / p["gauge_mm"], 3) if p["gauge_mm"] else "",
                        "gsod_wet_days_ge1mm_same_days": p["gsod_wet_days_ge1mm_on_gauge_days"],
                        "gsod_wet_day_ratio": round(p["gsod_wet_days_ge1mm_on_gauge_days"] / p["gauge_wet_days"], 3),
                        "metar_robust_days_with_gauge": p.get("metar_robust_days_with_gauge", ""),
                        "metar_robust_gauge_ge0.1_window": p.get("metar_robust_gauge_ge0.1_window", ""),
                        "gauge_wet_days_with_metar_rain_window": p.get("wet_metar_rain_window", "")})
            hist = {r["year"]: r for r in rs if r["gauge_id"] == p["gauge_id"] and r["source"] == p["source"]
                    and r["gauge_wet_days"] >= GAUGE_MIN_WET and r["gauge_days"] >= 200}
            for y in range(2016, 2025):
                row["missed_%d" % y] = hist[y]["gsod_missed_share_best_offset"] if y in hist else ""
            onset = ""
            if hist[2023]["gsod_missed_share_best_offset"] >= THRESH:
                y = 2023
                while y - 1 in hist and hist[y - 1]["gsod_missed_share_best_offset"] >= THRESH:
                    y -= 1
                onset = str(y) if y - 1 in hist else "<=%d" % y
            row["loss_onset_year"] = onset
        table.append(row)
    cols = []
    for r in table:
        for c in r:
            if c not in cols:
                cols.append(c)
    with open(os.path.join(OUT2, "gauge_validation.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=cols, restval="")
        w.writeheader()
        w.writerows(table)
    G = S["gauges"] = {"rule": "2023; usable gauge = >= %d days and >= %d days with >= 1 mm; confirms = >= 30 %% of gauge wet days with no wet "
                               "GSOD value at the best single day offset and GSOD total under %d %% of the gauge total on the same days; "
                               "contradicts = under %d %% of wet days missed and total at or above %d %%; verdict from the nearest separate "
                               "gauge, else from the same-station national record"
                               % (GAUGE_MIN_DAYS, GAUGE_MIN_WET, RATIO * 100, CONTRA * 100, RATIO * 100)}

    def tally(rows, key="verdict"):
        c = collections.Counter(r[key] or "no_usable_gauge" for r in rows)
        return dict({"stations": len(rows)}, **{k: c.get(k, 0) for k in ("confirms", "inconclusive", "contradicts", "no_usable_gauge")})
    groups = {"metar_confirmed": [r for r in table if r["metar_confirmed_step1"] and not r["group"].startswith("positive")],
              "positive_barranquilla": [r for r in table if r["group"].startswith("positive")],
              "not_confirmed_flagged_or_control": [r for r in table if not r["metar_confirmed_step1"] and r["group"] in ("flagged", "control")],
              "negative_us_asos": [r for r in table if r["group"] == "negative_us_asos"]}
    G["decisive_table"] = {k: tally(v) for k, v in groups.items()}
    G["sensitivity_wet_days_only"] = {k: tally(v, "verdict_wet_days_only") for k, v in groups.items()}
    G["by_separate_gauge_only"] = {k: tally(v, "verdict_separate") for k, v in groups.items()}
    G["by_same_station_record_only"] = {k: tally(v, "verdict_same_station") for k, v in groups.items()}
    mc = groups["metar_confirmed"]
    bycc = {}
    for r in mc:
        bycc.setdefault(r["cc"], collections.Counter())[r["verdict"]] += 1
    G["metar_confirmed_by_country"] = {k: dict(v) for k, v in sorted(bycc.items(), key=lambda kv: -sum(kv[1].values()))}
    G["metar_confirmed_disagreeing_evidence"] = [
        {"station": r["station"], "name": r["name"], "separate": r["verdict_separate"], "missed_separate": r["missed_separate"],
         "same_station": r["verdict_same_station"], "missed_same_station": r["missed_same_station"]}
        for r in mc if r["verdict_separate"] and r["verdict_same_station"] and r["verdict_separate"] != r["verdict_same_station"]]
    G["metar_confirmed_contradicted"] = [
        {"station": r["station"], "name": r["name"], "gauge": "%s %s %s" % (r["gauge_source"], r["gauge_id"], r["gauge_name"]),
         "kind": r["verdict_from"], "dist_km": r["dist_km"], "metar_share_lost": r["metar_share_lost_2023"],
         "gauge_wet_days": r["gauge_wet_days"], "gsod_missed_share": r["gsod_missed_share"], "gsod_total_ratio": r["gsod_total_ratio"],
         "metar_robust_days": r["metar_robust_days_with_gauge"], "of_those_gauge_ge0.1mm": r["metar_robust_gauge_ge0.1_window"]}
        for r in mc if r["verdict"] == "contradicts"]
    G["metar_confirmed_inconclusive"] = [
        {"station": r["station"], "name": r["name"], "gauge": "%s %s" % (r["gauge_source"], r["gauge_id"]), "kind": r["verdict_from"],
         "dist_km": r["dist_km"], "gsod_missed_share": r["gsod_missed_share"], "gsod_total_ratio": r["gsod_total_ratio"],
         "same_station_record": r["verdict_same_station"]} for r in mc if r["verdict"] == "inconclusive"]
    G["not_confirmed_but_gauge_confirms"] = [
        {"station": r["station"], "name": r["name"], "gauge": "%s %s" % (r["gauge_source"], r["gauge_id"]), "kind": r["verdict_from"],
         "dist_km": r["dist_km"], "metar_share_lost": r["metar_share_lost_2023"], "metar_robust_days": r["metar_robust_days_with_gauge"],
         "gsod_missed_share": r["gsod_missed_share"], "gsod_total_ratio": r["gsod_total_ratio"]}
        for r in groups["not_confirmed_flagged_or_control"] + groups["negative_us_asos"] if r["verdict"] == "confirms"]
    cf = [r for r in mc if r["verdict"] == "confirms"]
    med = lambda v: round(statistics.median(v), 3) if v else ""
    G["confirmed_by_gauge"] = {
        "stations": len(cf), "median_gsod_missed_share": med([r["gsod_missed_share"] for r in cf]),
        "median_ghcn_missed_share": med([r["ghcn_missed_share"] for r in cf if r["ghcn_missed_share"] != ""]),
        "with_ghcn_values": sum(r["ghcn_missed_share"] != "" for r in cf),
        "ghcn_also_ge30": sum(r["ghcn_missed_share"] != "" and r["ghcn_missed_share"] >= THRESH for r in cf),
        "median_gsod_total_ratio": med([r["gsod_total_ratio"] for r in cf if r["gsod_total_ratio"] != ""]),
        "median_gsod_wet_day_ratio": med([r["gsod_wet_day_ratio"] for r in cf]),
        "onset_years": dict(sorted(collections.Counter(r["loss_onset_year"] for r in cf).items()))}
    for k in ("negative_us_asos", "not_confirmed_flagged_or_control"):
        v = [r for r in groups[k] if r["verdict"] != "no_usable_gauge"]
        G[k + "_reference"] = {"stations_with_gauge": len(v), "median_gsod_missed_share": med([r["gsod_missed_share"] for r in v]),
                               "max_gsod_missed_share": max([r["gsod_missed_share"] for r in v], default=""),
                               "median_gsod_total_ratio": med([r["gsod_total_ratio"] for r in v if r["gsod_total_ratio"] != ""]),
                               "median_gsod_wet_day_ratio": med([r["gsod_wet_day_ratio"] for r in v])}
    # every usable gauge at the negative controls: how often do distance and day boundaries alone give >= 30 %?
    neg = [r for st, rs in pairs.items() if sample[st]["group"] == "negative_us_asos" for r in rs
           if r["year"] == 2023 and r["gauge_days"] >= GAUGE_MIN_DAYS and r["gauge_wet_days"] >= GAUGE_MIN_WET]
    for kind in ("separate", "same_station"):
        g = [r["gsod_missed_share_best_offset"] for r in neg if r["gauge_kind"] == kind]
        G["negative_control_all_pairs_" + kind] = {"pairs": len(g), "ge30": sum(x >= THRESH for x in g), "ge20": sum(x >= CONTRA for x in g),
                                                   "median": med(g), "max": max(g, default="")}
    return table
