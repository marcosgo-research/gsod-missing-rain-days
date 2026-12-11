"""Turn station_year_counts.jsonl into station_year.csv and summary.json (verdict against the continue rule)."""
import collections, csv, json, os
from common import DAYS, OUT
from stationyear import derive

MIN_RAIN_DAYS = 20      # METAR rain days needed before a share is reported for a station-year
THRESH = 0.30           # continue rule: >= 30 % of METAR rain days recorded as 0 or missing
SHARES = ("rain_gsod_zero_share", "rain_gsod_missing_share", "rain_gsod_notwet_share", "rain_gsod_notwet_tol_share",
          "robust_gsod_notwet_share", "robust_gsod_notwet_tol_share", "amt_gsod_notwet_tol_share",
          "rain_ghcn_zero_share", "rain_ghcn_missing_share", "rain_ghcn_notwet_share", "rain_ghcn_notwet_tol_share",
          "robust_ghcn_notwet_tol_share", "robust_ghcn_zero_share", "amt_ghcn_notwet_tol_share", "rain_ghcn_notwet_tol3_share", "robust_ghcn_notwet_tol3_share",
          "rain_gsod_notwet_tol3_share", "robust_gsod_notwet_tol3_share",
          "dry_gsod_zero_share", "dry_gsod_missing_share", "dry_gsod_notwet_share", "dry_ghcn_zero_share", "dry_ghcn_missing_share",
          "gsod_best_offset", "ghcn_best_offset", "gsod_wetday_ratio", "ghcn_wetday_ratio")


def q(xs, p):
    xs = sorted(xs)
    return round(xs[int(p * (len(xs) - 1))], 4) if xs else None


def load_sample():
    sample = {}
    for r in csv.DictReader(open(os.path.join(OUT, "sample.csv"), encoding="utf8")):
        if r["station"] in sample and r["group"] != "positive_barranquilla":
            continue
        sample[r["station"]] = r   # Barranquilla is both flagged and the positive control: keep it as positive
    return sample


def build_rows(sample):
    recs = {}
    for line in open(os.path.join(OUT, "station_year_counts.jsonl"), encoding="utf8"):
        j = json.loads(line)
        recs[(j["station"], j["year"])] = j
    rows = []
    for (s, y), m in sorted(recs.items()):
        info = sample[s]
        d = derive(m)
        g = lambda k: m.get(k, 0)
        row = {"station": s, "year": y, "name": info["name"], "cc": info["cc"], "lat": info["lat"], "lon": info["lon"],
               "group": info["group"], "ghcn_id": info["ghcn_id"],
               "isd_observed_days": g("isd_observed_days"), "metar_rain_days": g("rain_days"),
               "metar_robust_rain_days": g("robust_days"), "metar_dry_days": g("dry_days"), "isd_amount_days": g("amt_days"),
               "gsod_days": g("gsod_wet") + g("gsod_zero") + g("gsod_miss"),
               "gsod_wet_days": g("gsod_wet"), "gsod_zero_G": g("gsod_zero_G"), "gsod_zero_H": g("gsod_zero_H"),
               "gsod_zero_I": g("gsod_zero_I"), "gsod_zero_AF": g("gsod_zero_AF"), "gsod_missing_9999": g("gsod_miss"),
               "gsod_frshtt_rain_days": g("gsod_frshtt_rain_days"),
               "ghcn_wet_days": g("ghcn_wet"), "ghcn_zero_days": g("ghcn_zero"), "ghcn_qc_days": g("ghcn_qc"),
               "ghcn_absent_days": g("ghcn_norec"), "ghcn_sflags": m.get("ghcn_sflags", ""),
               "rain_gsod_wet": g("rain_gsod_wet"), "rain_gsod_zero_G": g("rain_gsod_zero_G"),
               "rain_gsod_zero_H": g("rain_gsod_zero_H"), "rain_gsod_zero_I": g("rain_gsod_zero_I"),
               "rain_gsod_zero_AF": g("rain_gsod_zero_AF"),
               "rain_gsod_missing": g("rain_gsod_miss") + g("rain_gsod_norec"),
               "rain_ghcn_wet": g("rain_ghcn_wet"), "rain_ghcn_zero": g("rain_ghcn_zero"),
               "rain_ghcn_missing": g("rain_ghcn_norec") + g("rain_ghcn_qc")}
        for k in SHARES:
            row[k] = d[k]
        row.update({"gsod_mm": g("gsod_mm"), "ghcn_mm": g("ghcn_mm"),
                    "isd_mm_best_period": g("isd_mm_best_period"), "isd_best_period_h": g("isd_best_period_h"),
                    "isd_aa_periods_pos_over_n": m.get("isd_aa_periods", ""), "isd_report_types": m.get("isd_report_types", "")})
        if not info["ghcn_id"]:
            for k in list(row):
                if "ghcn" in k and k != "ghcn_id":
                    row[k] = ""
        rows.append(row)
    return rows, recs


def onset(rows, rkey):
    """Per station with several years: the share by year and the first year of the unbroken run that reaches 2023."""
    by = collections.defaultdict(dict)
    for r in rows:
        by[r["station"]][r["year"]] = r
    years = sorted({r["year"] for r in rows})
    if len(years) < 2:
        return {}
    stats = {"note": "flagged stations confirmed in 2023 (robust rain days, tolerant window), followed over %d-%d; "
                     "Barranquilla excluded from the counts" % (years[0], years[-1]),
             "stations": 0, "onset_year": collections.Counter(), "by_year": {}}
    per_year = collections.defaultdict(list)
    with open(os.path.join(OUT, "station_onset.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["station", "name", "cc", "onset_year", "years_ge_30"] + ["share_%d" % y for y in years] +
                   ["robust_days_%d" % y for y in years] + ["gsod_mm_%d" % y for y in years])
        for s, ys in sorted(by.items()):
            if len(ys) < 5:
                continue
            def val(y):
                r = ys.get(y)
                if not r or r["metar_robust_rain_days"] < 10 or r[rkey] == "":
                    return None
                return r[rkey]
            on = ""
            for y in range(2023, years[0] - 1, -1):   # walk back from 2023 while the share stays >= 30 %
                v = val(y)
                if v is None or v < THRESH:
                    break
                on = y
            if on == years[0]:
                on = "<=%d" % years[0]
            any_r = next(iter(ys.values()))
            if any_r["group"] != "positive_barranquilla":
                stats["stations"] += 1
                stats["onset_year"][str(on)] += 1
                for y in years:
                    if val(y) is not None:
                        per_year[y].append(val(y))
            w.writerow([s, any_r["name"], any_r["cc"], on, sum(1 for y in years if (val(y) or 0) >= THRESH)] +
                       ["" if val(y) is None else val(y) for y in years] +
                       [ys[y]["metar_robust_rain_days"] if y in ys else "" for y in years] +
                       [ys[y]["gsod_mm"] if y in ys else "" for y in years])
    stats["onset_year"] = dict(sorted(stats["onset_year"].items()))
    for y in years:
        v = per_year[y]
        stats["by_year"][y] = {"stations_with_value": len(v), "median": q(v, .5), "n_ge_30": sum(x >= THRESH for x in v),
                               "n_ge_50": sum(x >= .5 for x in v), "n_ge_80": sum(x >= .8 for x in v)}
    return stats


def main():
    sample = load_sample()
    rows, recs = build_rows(sample)
    with open(os.path.join(OUT, "station_year.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    r23 = [r for r in rows if r["year"] == 2023]
    S = {"definitions": {
        "metar_rain_day": "UTC day with at least one ISD report whose present weather is liquid precipitation at the station (WMO 4677 codes 50-69, 80-84, 91, 92, 95-97, 99; WMO 4680 equivalents; METAR DZ/RA not 'in the vicinity')",
        "robust_rain_day": "rain reported in >= 2 different clock hours, or a moderate/heavy code",
        "notwet": "GSOD (or GHCN) has 0, missing, or no record on that UTC day",
        "notwet_tol": "no wet value on that UTC day nor on the next one (tolerant to the 24-h total being credited to the next day)",
        "min_rain_days_for_share": MIN_RAIN_DAYS, "threshold": THRESH}, "groups_2023": {}}
    for grp in ("positive_barranquilla", "flagged", "control", "negative_us_asos"):
        G = [r for r in r23 if r["group"] == grp]
        E = [r for r in G if r["metar_rain_days"] >= MIN_RAIN_DAYS]
        o = {"stations": len(G), "stations_with_enough_metar_rain_days": len(E),
             "stations_with_ghcn_id": sum(bool(r["ghcn_id"]) for r in E)}
        for src in ("gsod", "ghcn"):
            for key in ("rain_%s_notwet_share", "rain_%s_notwet_tol_share", "robust_%s_notwet_tol_share", "robust_%s_notwet_tol3_share",
                        "amt_%s_notwet_tol_share", "rain_%s_zero_share", "rain_%s_missing_share", "dry_%s_zero_share", "%s_wetday_ratio"):
                k = key % src
                xs = [r[k] for r in E if r[k] != ""]
                o[k] = {"n": len(xs), "p10": q(xs, .1), "median": q(xs, .5), "p90": q(xs, .9), "max": q(xs, 1)}
            for key in ("rain_%s_notwet_share", "rain_%s_notwet_tol_share", "robust_%s_notwet_tol_share", "robust_%s_notwet_tol3_share"):
                k = key % src
                xs = [r[k] for r in E if r[k] != ""]
                for th in (0.3, 0.5, 0.8):
                    o["n_stations_%s_ge_%d" % (k, th * 100)] = sum(x >= th for x in xs)
        tot = sum(r["metar_rain_days"] for r in E)
        o["pooled_rain_days"] = tot
        for k in ("rain_gsod_wet", "rain_gsod_zero_G", "rain_gsod_zero_H", "rain_gsod_zero_I", "rain_gsod_zero_AF", "rain_gsod_missing"):
            o["pooled_share_" + k] = round(sum(r[k] for r in E) / tot, 4) if tot else None
        Eh = [r for r in E if r["ghcn_id"]]
        toth = sum(r["metar_rain_days"] for r in Eh)
        o["pooled_rain_days_with_ghcn"] = toth
        for k in ("rain_ghcn_wet", "rain_ghcn_zero", "rain_ghcn_missing"):
            o["pooled_share_" + k] = round(sum(r[k] for r in Eh) / toth, 4) if toth else None
        S["groups_2023"][grp] = o
    # What GHCN-Daily holds on each kind of GSOD day, only for stations whose 2023 GHCN values all come from
    # source S (GSOD); read from the per-day join files.
    xt = collections.Counter()
    n_s = 0
    for r in r23:
        if not r["ghcn_id"] or not r["ghcn_sflags"].startswith("S:") or " " in r["ghcn_sflags"]:
            continue
        path = os.path.join(DAYS, "%s_%d.csv" % (r["station"], 2023))
        if not os.path.exists(path):
            continue
        n_s += 1
        for d in csv.DictReader(open(path, encoding="utf8")):
            gs = d["gsod"] if d["gsod"] != "zero" else "zero_" + (d["gsod_flag"] or "blank")
            xt["gsod_%s -> ghcn_%s" % (gs, {"norec": "absent", "qc": "qc_flagged"}.get(d["ghcn"], d["ghcn"]))] += 1
    S["ghcn_outcome_by_gsod_value_2023_source_S_stations"] = {"stations": n_s, "days": dict(sorted(xt.items()))}
    key = "rain_gsod_notwet_tol_share"       # all METAR rain days, wet value accepted on d or d+1
    rkey = "robust_gsod_notwet_tol_share"    # same, rain days with >= 2 rain hours or a moderate/heavy code
    hkey = "robust_ghcn_notwet_tol3_share"   # GHCN-Daily, wet value accepted on d-1, d or d+1
    ok = lambda r: r["metar_rain_days"] >= MIN_RAIN_DAYS and r[key] != ""
    okr = lambda r: r["metar_robust_rain_days"] >= MIN_RAIN_DAYS and r[rkey] != ""
    cand = [r for r in r23 if r["group"] in ("flagged", "control")]
    conf = [r for r in cand if ok(r) and r[key] >= THRESH]
    rob = [r for r in cand if okr(r) and r[rkey] >= THRESH]
    neg = [r for r in r23 if r["group"] == "negative_us_asos" and ok(r)]

    def block(L, k):
        return {"stations": len(L), "flagged": sum(r["group"] == "flagged" for r in L), "control": sum(r["group"] == "control" for r in L),
                "non_us": sum(r["cc"] != "US" for r in L), "ge_50": sum(r[k] >= 0.5 for r in L), "ge_80": sum(r[k] >= 0.8 for r in L),
                "with_ghcn_id": sum(bool(r["ghcn_id"]) for r in L),
                "also_ge_30_in_ghcn": sum(r[hkey] != "" and r[hkey] >= THRESH for r in L),
                "by_country": dict(collections.Counter(r["cc"] for r in L).most_common())}
    S["verdict"] = {
        "rule": ">= 30 % of METAR rain days recorded as 0 or missing in at least ~20 stations outside Barranquilla, negative control clean",
        "all_rain_days_tolerant": dict(block(conf, key), metric=key,
                                       negative_control={"stations": len(neg), "median": q([r[key] for r in neg], .5),
                                                         "max": max((r[key] for r in neg), default=None),
                                                         "n_ge_30": sum(r[key] >= THRESH for r in neg)}),
        "robust_rain_days_tolerant": dict(block(rob, rkey), metric=rkey,
                                          negative_control={"stations": len(neg), "median": q([r[rkey] for r in neg], .5),
                                                            "max": max((r[rkey] for r in neg), default=None),
                                                            "n_ge_30": sum(r[rkey] >= THRESH for r in neg)}),
        "strict_same_day_negative_control": {"metric": "rain_gsod_notwet_share", "median": q([r["rain_gsod_notwet_share"] for r in neg], .5),
                                             "max": max((r["rain_gsod_notwet_share"] for r in neg), default=None),
                                             "n_ge_30": sum(r["rain_gsod_notwet_share"] >= THRESH for r in neg)},
        "ghcn_negative_control": {"metric": hkey, "median": q([r[hkey] for r in neg], .5), "max": max((r[hkey] for r in neg), default=None)}}
    conf = rob
    key = rkey
    json.dump(S, open(os.path.join(OUT, "summary.json"), "w", encoding="utf8"), indent=1)
    for r in conf:
        zeros = r["rain_gsod_zero_G"] + r["rain_gsod_zero_H"] + r["rain_gsod_zero_I"] + r["rain_gsod_zero_AF"]
        r["main_form"] = "zero" if zeros >= r["rain_gsod_missing"] else "missing"
        a = r["amt_gsod_notwet_tol_share"]
        r["amounts_in_isd"] = ("none_reported" if r["isd_amount_days"] < 10 else
                               "reported_and_dropped" if a != "" and a >= THRESH else "reported_mostly_kept")
    S["verdict"]["confirmed_robust_by_form"] = dict(collections.Counter(r["main_form"] + "/" + r["amounts_in_isd"] for r in conf))
    S["verdict"]["confirmed_robust_ghcn_sources"] = dict(collections.Counter((r["ghcn_sflags"].split(":")[0] or "no_ghcn_values") if r["ghcn_id"] else "no_ghcn_id" for r in conf))
    json.dump(S, open(os.path.join(OUT, "summary.json"), "w", encoding="utf8"), indent=1)
    with open(os.path.join(OUT, "confirmed_stations.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        cols = ["station", "name", "cc", "lat", "group", "ghcn_id", "metar_rain_days", "metar_robust_rain_days", key,
                "rain_gsod_notwet_tol_share", hkey, "isd_amount_days", "amt_gsod_notwet_tol_share", "rain_gsod_zero_G", "rain_gsod_zero_H", "rain_gsod_zero_I", "rain_gsod_zero_AF",
                "rain_gsod_missing", "gsod_wet_days", "gsod_mm", "ghcn_mm", "isd_mm_best_period", "isd_best_period_h", "ghcn_sflags", "main_form", "amounts_in_isd"]
        w.writerow(cols)
        for r in sorted(conf, key=lambda r: -r[key]):
            w.writerow([r[c] for c in cols])
    S["persistence_2016_2024"] = onset(rows, rkey)
    json.dump(S, open(os.path.join(OUT, "summary.json"), "w", encoding="utf8"), indent=1)
    print(json.dumps(S["verdict"], indent=1))
    print(json.dumps(S["ghcn_outcome_by_gsod_value_2023_source_S_stations"], indent=1))
    for grp, o in S["groups_2023"].items():
        print(grp, o["stations"], o["stations_with_enough_metar_rain_days"],
              {k: o[k] for k in o if k.startswith(("robust_gsod_notwet_tol_", "robust_ghcn_notwet_tol3", "amt_gsod", "n_stations_robust_gsod"))})


if __name__ == "__main__":
    main()
