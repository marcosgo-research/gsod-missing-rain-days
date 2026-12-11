"""Step 3 tables from data/processed/rain/step3/{stations,scan_<year>}.jsonl -> results/rain/step3/.

  station_month_census.csv   the step-1 stations, every month 2016-2024: records by class, amount groups, losses
                             (z24c_*: contradicted 24-h zero groups; days_z24_psub: days with at least one)
  onset_changes.csv          the step-1 confirmed stations: what changed in the raw records in the onset year
  scan_station_year_fields.csv   every scanned station-year: record classes, amounts, loss, cause of lost days
  cause_by_year.csv          lost rain days by cause, affected stations by main cause, per year
  bufr_dose_response.csv     share of stations affected by how much of their SYNOP arrives as BUFR-derived records
  became_affected.csv        2019 -> 2023/2024: stations whose alphanumeric SYNOP was replaced, against the rest
  country_blocks.csv         per country and year: record classes, loss, main cause
  onset_months.csv           per station: first month of sustained loss; onset_month_counts.csv: how they cluster
  summary.json               the numbers quoted in the README
"""
import collections, csv, json, os, statistics
from common import OUT, ROOT
from fields import CAUSES

PROC = os.path.join(ROOT, "data", "processed", "rain", "step3")
OUT3 = os.path.join(ROOT, "results", "rain", "step3")
STEP2 = os.path.join(ROOT, "results", "rain", "step2")
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
MIN_ROBUST = 20


def S(j, k):
    return sum(j["monthly"].get(k, ()))


def load(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf8"):
            j = json.loads(line)
            if "error" not in j:
                out[(j["station"], j["year"])] = j
    return out


def wcsv(name, head, rows):
    with open(os.path.join(OUT3, name), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def metrics(j):
    """Year-level numbers for one station-year record."""
    tac, bufr, fx, met = S(j, "tac"), S(j, "bufr"), S(j, "fm12x"), S(j, "metar")
    rob, lost = S(j, "robust"), S(j, "lost")
    causes = {c: S(j, "lost_" + c) for c in CAUSES}
    main = max(CAUSES, key=lambda c: causes[c]) if lost else ""
    fm12 = tac + bufr + fx
    return {"tac": tac, "bufr": bufr, "fm12x": fx, "metar": met, "other": S(j, "other"),
            "bufr_share": round(bufr / fm12, 4) if fm12 else "", "tac_main": S(j, "tac_main"), "bufr_main": S(j, "bufr_main"),
            "tac_amounts": S(j, "tac_aavalid"), "bufr_amounts": S(j, "bufr_aavalid"), "metar_amounts": S(j, "metar_aavalid"),
            "bufr_amount_period_unknown": S(j, "bufr_aa99_pos") + j["annual"].get("bufr_aa99_zero", 0) + j["annual"].get("bufr_aa99_trace", 0),
            "bufr_amount_missing": j["annual"].get("bufr_aa99_miss", 0) + j["annual"].get("bufr_aa24_miss", 0) + j["annual"].get("bufr_aa6_miss", 0) + j["annual"].get("bufr_aa12_miss", 0),
            "tac_pw": S(j, "tac_pw"), "bufr_pw": S(j, "bufr_pw"), "metar_pw": S(j, "metar_pw"),
            "days_zero24_contradicted": S(j, "days_z24_psub"), "zero24_contradicted_tac": S(j, "z24c_tac"), "zero24_contradicted_bufr": S(j, "z24c_bufr"),
            "robust": rob, "lost": lost, "share_lost": round(lost / rob, 4) if rob else "", "main_cause": main,
            "gsod_wet": S(j, "gsod_wet"), "gsod_zero": S(j, "gsod_zero"), "gsod_miss": S(j, "gsod_miss"), **{"lost_" + c: causes[c] for c in CAUSES}}


MKEYS = ("tac", "bufr", "metar", "tac_main", "bufr_main", "tac_aavalid", "bufr_aavalid", "bufr_aa99_pos", "tac_pw", "bufr_pw", "metar_pw",
         "z24_tac", "z24_bufr", "z24c_tac", "z24c_bufr", "days_z24_psub", "robust", "lost", "gsod_wet", "gsod_zero", "gsod_miss") + tuple("lost_" + c for c in CAUSES)


def stations_part(summary):
    recs = load(os.path.join(PROC, "stations.jsonl"))
    onset = {r["station"]: r for r in csv.DictReader(open(os.path.join(OUT, "station_onset.csv"), encoding="utf8"))}
    rows = []
    for (st, y), j in sorted(recs.items()):
        nm = onset.get(st, {})
        for m in range(12):
            rows.append([st, nm.get("name", ""), nm.get("cc", ""), y, m + 1] + [j["monthly"].get(k, [0] * 12)[m] for k in MKEYS])
    wcsv("station_month_census.csv", ["station", "name", "cc", "year", "month"] + list(MKEYS), rows)
    # BUFR-derived records by month: did NOAA's decoding change at a calendar date?
    pool = collections.defaultdict(lambda: [0] * 6)
    for (st, y), j in recs.items():
        m = j["monthly"]
        for i in range(12):
            q = pool[(y, i + 1)]
            q[0] += m["tac"][i]; q[1] += m["bufr"][i]; q[2] += m["bufr_aavalid"][i]; q[3] += m["bufr_aa99_pos"][i]
            q[4] += m["bufr_aa6_pos"][i] + m["bufr_aa24_pos"][i]; q[5] += m["bufr_pw"][i]
    wcsv("bufr_decoding_by_month.csv", ["year", "month", "tac_records", "bufr_records", "bufr_usable_amount_groups", "bufr_positive_amounts_period_unknown",
                                        "bufr_positive_amounts_6h_or_24h", "bufr_records_with_present_weather"], [[y, mo] + q for (y, mo), q in sorted(pool.items())])
    era = lambda y0, m0, y1, m1: [q for (y, mo), q in pool.items() if (y0, m0) <= (y, mo) <= (y1, m1)]
    for name, e in (("2016-01_to_2022-03", era(2016, 1, 2022, 3)), ("2022-05_to_2022-06", era(2022, 5, 2022, 6)), ("2022-09_to_2024-12", era(2022, 9, 2024, 12))):
        summary["bufr_decoding_" + name] = {"months": len(e), "bufr_records": sum(q[1] for q in e), "positive_amounts_period_unknown": sum(q[3] for q in e),
                                            "positive_amounts_6h_or_24h": sum(q[4] for q in e)}
    # what changed in the onset year
    rows, kinds = [], collections.Counter()
    for st, o in sorted(onset.items()):
        try:
            oy = int(o["onset_year"])
        except ValueError:
            continue
        if oy <= 2016 or (st, oy) not in recs or (st, oy - 1) not in recs:
            kinds["onset 2016 or earlier, or a year missing"] += 1
            continue
        b, a = metrics(recs[(st, oy - 1)]), metrics(recs[(st, oy)])
        ch = []
        syn_b, syn_a = b["tac"], a["tac"]
        if syn_b >= 200 and syn_a < 0.5 * syn_b:
            ch.append("alphanumeric SYNOP halved or gone" + (", BUFR-derived records take its place" if a["bufr"] - b["bufr"] >= 0.25 * syn_b else ""))
        elif a["bufr"] >= 200 and a["bufr"] >= 2 * max(b["bufr"], 50):
            ch.append("BUFR-derived records appear beside the alphanumeric SYNOP")
        if b["tac_amounts"] >= 100 and a["tac_amounts"] < 0.5 * b["tac_amounts"] and not (syn_b >= 200 and syn_a < 0.5 * syn_b):
            ch.append("alphanumeric SYNOP keeps coming with fewer amount groups")
        if a["days_zero24_contradicted"] >= 10 and b["days_zero24_contradicted"] < 0.3 * a["days_zero24_contradicted"]:
            ch.append("24-h zero groups contradicted by 6/12-h amounts appear")
        if b["metar"] >= 500 and a["metar"] < 0.5 * b["metar"]:
            ch.append("METAR halved or gone")
        if not ch:
            ch.append("no change in record classes or amount groups")
        kind = ch[0].split(",")[0]
        kinds[kind] += 1
        rows.append([st, o["name"], o["cc"], oy, b["share_lost"], a["share_lost"], b["tac"], a["tac"], b["bufr"], a["bufr"], b["metar"], a["metar"],
                     b["tac_amounts"], a["tac_amounts"], b["bufr_amounts"], a["bufr_amounts"], b["days_zero24_contradicted"], a["days_zero24_contradicted"],
                     a["main_cause"], "; ".join(ch)])
    wcsv("onset_changes.csv", "station name cc onset_year share_lost_before share_lost_onset tac_before tac_onset bufr_before bufr_onset metar_before metar_onset "
         "tac_amounts_before tac_amounts_onset bufr_amounts_before bufr_amounts_onset days_zero24_contradicted_before days_zero24_contradicted_onset "
         "main_cause_onset_year what_changed".split(), rows)
    summary["onset_changes_first_listed"] = dict(kinds)
    summary["onset_changes_main_cause"] = dict(collections.Counter(r[-2] for r in rows))
    summary["onset_changes_n"] = len(rows)
    # record-level census over all followed station-years: what each class of record carries
    tot = collections.Counter()
    for j in recs.values():
        for k, v in j["annual"].items():
            tot[k] += v
    cens = {}
    for cls in ("tac", "bufr", "metar"):
        n = tot[cls]
        cens[cls] = {"records": n, "with_amount_group": round(tot[cls + "_aa"] / n, 4), "with_usable_amount": round(tot[cls + "_aavalid"] / n, 4),
                     "with_present_weather": round(tot[cls + "_pw"] / n, 4), "with_past_weather": round(tot[cls + "_pastw"] / n, 4),
                     "with_cloud": round(tot[cls + "_cloud"] / n, 4), "with_snow_depth": round(tot[cls + "_snow"] / n, 4),
                     "with_extreme_temperature": round(tot[cls + "_tx"] / n, 4),
                     "amount_groups_by_period_state": {k[len(cls) + 3:]: v for k, v in sorted(tot.items()) if k.startswith(cls + "_aa") and k[len(cls) + 3:len(cls) + 4].isdigit()},
                     "source_flags": {k.split("_")[-1]: v for k, v in tot.items() if k.startswith("src_%s_" % cls)},
                     "qc_process": {k.split("_")[-1]: v for k, v in tot.items() if k.startswith("qc_%s_" % cls)}}
    summary["record_census_followed_stations"] = cens


def scan_part(summary):
    meta = {}
    for r in csv.DictReader(open(os.path.join(STEP2, "scan_station_year.csv"), encoding="utf8")):
        meta[(r["station"], int(r["year"]))] = r
        meta.setdefault(r["station"], r)
    recs = {}
    for y in YEARS:
        recs.update(load(os.path.join(PROC, "scan_%d.jsonl" % y)))
    if not recs:
        return
    M = {k: metrics(j) for k, j in recs.items()}
    cc = lambda st: meta[st]["cc"] if st in meta else "?"
    # tested as in step 2 (a precipitation record and >= 20 robust rain days). For 2019, 2023 and 2024 the step-2
    # flags are used; for 2020-2022, not scanned in step 2, a record means >= 100 days with a wet value or a zero
    # flagged G (zeros flagged A-F are not counted, so a few stations are left out).
    for (st, y), m in M.items():
        if y in (2019, 2023, 2024):
            r = meta.get((st, y))
            m["tested"] = int(bool(r) and r["testable"] == "1" and r["has_record"] == "1" and m["robust"] >= MIN_ROBUST)
        else:
            m["tested"] = int(m["robust"] >= MIN_ROBUST and m["gsod_wet"] + S(recs[(st, y)], "gsod_zero_G") >= 100)
    head = ["station", "name", "cc", "year", "us_control"] + list(next(iter(M.values())).keys())
    rows = []
    for (st, y), m in sorted(M.items()):
        mm = meta.get((st, y)) or meta.get(st) or {}
        rows.append([st, mm.get("name", ""), cc(st), y, mm.get("us_asos_type", "")] + list(m.values()))
    wcsv("scan_station_year_fields.csv", head, rows)
    summary["scan_station_years"] = {str(y): sum(1 for k in M if k[1] == y) for y in YEARS}

    def aff(m):
        return bool(m["tested"]) and m["share_lost"] >= 0.3

    def tested(m):
        return bool(m["tested"])

    # causes by year, outside the US
    rows = []
    for y in YEARS:
        ms = [m for (st, yy), m in M.items() if yy == y and cc(st) != "US" and tested(m)]
        a = [m for m in ms if aff(m)]
        c = [m for m in ms if m["share_lost"] < 0.15]
        for grp, g in (("affected", a), ("clean_below_15pct", c)):
            lost = sum(m["lost"] for m in g)
            row = [y, grp, len(g), sum(m["robust"] for m in g), lost]
            row += [round(sum(m["lost_" + k] for m in g) / lost, 4) if lost else "" for k in CAUSES]
            row += [sum(1 for m in g if m["main_cause"] == k) for k in CAUSES]
            rows.append(row)
    wcsv("cause_by_year.csv", ["year", "group", "stations", "robust_rain_days", "lost_days"] + ["share_lost_days_" + c for c in CAUSES] + ["stations_main_" + c for c in CAUSES], rows)
    summary["cause_by_year"] = {"%d_%s" % (r[0], r[1]): dict(zip(["stations", "robust", "lost"] + list(CAUSES), r[2:5] + r[5:5 + len(CAUSES)])) for r in rows}

    # dose-response: share affected by BUFR share of the station's SYNOP records
    bins = ((0, 0.02, "0-2 %"), (0.02, 0.25, "2-25 %"), (0.25, 0.5, "25-50 %"), (0.5, 0.75, "50-75 %"), (0.75, 0.95, "75-95 %"), (0.95, 1.01, "95-100 %"))
    rows = []
    for y in YEARS:
        ms = [m for (st, yy), m in M.items() if yy == y and cc(st) != "US" and tested(m)]
        for lo, hi, lab in bins:
            g = [m for m in ms if m["bufr_share"] != "" and lo <= m["bufr_share"] < hi]
            if g:
                rows.append([y, lab, len(g), sum(aff(m) for m in g), round(sum(aff(m) for m in g) / len(g), 4), round(statistics.median(m["share_lost"] for m in g), 4)])
        g = [m for m in ms if m["bufr_share"] == ""]
        if g:
            rows.append([y, "no SYNOP records", len(g), sum(aff(m) for m in g), round(sum(aff(m) for m in g) / len(g), 4), round(statistics.median(m["share_lost"] for m in g), 4)])
        # alphanumeric synops at the four main hours, per day
        for lo, hi, lab in ((0, 0.5, "tac main-hour reports/day < 0.5"), (0.5, 2, "0.5-2"), (2, 3.5, "2-3.5"), (3.5, 9, ">= 3.5")):
            g = [m for m in ms if lo <= m["tac_main"] / 365.0 < hi]
            if g:
                rows.append([y, lab, len(g), sum(aff(m) for m in g), round(sum(aff(m) for m in g) / len(g), 4), round(statistics.median(m["share_lost"] for m in g), 4)])
    wcsv("bufr_dose_response.csv", ["year", "bin", "stations", "affected", "share_affected", "median_share_lost"], rows)
    summary["dose_response"] = {"%d %s" % (r[0], r[1]): {"stations": r[2], "affected": r[3], "share": r[4]} for r in rows}

    # became affected: clean in 2019 (< 15 %), tested later; did the alphanumeric SYNOP go?
    rows = []
    out = {}
    for y in (2023, 2024):
        tab = collections.Counter()
        for (st, yy), m in M.items():
            if yy != y or cc(st) == "US" or (st, 2019) not in M:
                continue
            lostrec = (meta.get((st, y)) or {}).get("has_record") == "0"
            if not tested(m) and not lostrec:
                continue
            b = M[(st, 2019)]
            if not tested(b) or b["share_lost"] >= 0.15:
                continue
            if b["tac"] < 200:
                ch = "no alphanumeric SYNOP in 2019"
            elif m["tac"] < 0.5 * b["tac"]:
                ch = "alphanumeric SYNOP halved or gone"
            elif m["bufr"] >= 200 and m["bufr"] >= 2 * max(b["bufr"], 50):
                ch = "alphanumeric SYNOP kept, BUFR-derived records added"
            else:
                ch = "no change in SYNOP records"
            oc = "record_lost" if lostrec else "affected" if aff(m) else "mid" if m["share_lost"] >= 0.15 else "clean"
            tab[(ch, oc)] += 1
            rows.append([st, cc(st), y, b["share_lost"], m["share_lost"], b["tac"], m["tac"], b["bufr"], m["bufr"], b["tac_amounts"], m["tac_amounts"], ch, oc, m["main_cause"] if aff(m) else ""])
        out[y] = {}
        for ch in sorted({k[0] for k in tab}):
            n = sum(tab[(ch, s)] for s in ("affected", "mid", "clean", "record_lost"))
            bad = tab[(ch, "affected")] + tab[(ch, "record_lost")]
            out[y][ch] = {"stations": n, "affected": tab[(ch, "affected")], "record_lost": tab[(ch, "record_lost")], "between_15_and_30": tab[(ch, "mid")],
                          "clean": tab[(ch, "clean")], "share_affected_or_record_lost": round(bad / n, 4)}
    wcsv("became_affected.csv", "station cc year share_lost_2019 share_lost tac_2019 tac bufr_2019 bufr tac_amounts_2019 tac_amounts change outcome main_cause_if_affected".split(), rows)
    summary["became_affected_clean_in_2019"] = out

    # countries
    rows = []
    byc = collections.defaultdict(list)
    for (st, y), m in M.items():
        if tested(m):
            byc[(cc(st), y)].append(m)
    for (c, y), g in sorted(byc.items()):
        if len(g) < 5:
            continue
        a = [m for m in g if aff(m)]
        lost = sum(m["lost"] for m in a)
        med = lambda k: round(statistics.median(m[k] for m in g), 1)
        bs = [m["bufr_share"] for m in g if m["bufr_share"] != ""]
        rows.append([c, y, len(g), len(a), round(len(a) / len(g), 4), round(sum(m["lost"] for m in g) / sum(m["robust"] for m in g), 4),
                     round(statistics.median(bs), 4) if bs else "", med("tac"), med("bufr"), med("metar"), med("tac_main"), med("tac_amounts"), med("bufr_amounts"),
                     med("days_zero24_contradicted")] + [round(sum(m["lost_" + k] for m in a) / lost, 3) if lost else "" for k in CAUSES])
    wcsv("country_blocks.csv", ["cc", "year", "tested", "affected", "share_affected", "pooled_share_lost", "median_bufr_share", "median_tac_records", "median_bufr_records",
                                "median_metar_records", "median_tac_main_hour_records", "median_tac_amounts", "median_bufr_amounts", "median_days_zero24_contradicted"] +
         ["affected_lost_days_" + c for c in CAUSES], rows)

    # country by month (tested station-years only)
    CK = ("tac", "bufr", "tac_aavalid", "bufr_aavalid", "bufr_aa99_pos", "days_z24_psub", "robust", "lost", "gsod_wet")
    cm = collections.defaultdict(lambda: [0] * (len(CK) + 1))
    for (st, y), j in recs.items():
        if not M[(st, y)]["tested"]:
            continue
        for i in range(12):
            q = cm[(cc(st), y, i + 1)]
            q[0] += 1
            for n, k in enumerate(CK):
                q[n + 1] += j["monthly"][k][i]
    wcsv("country_month.csv", ["cc", "year", "month", "stations", "tac_records", "bufr_records", "tac_usable_amounts", "bufr_usable_amounts",
                               "bufr_positive_amounts_period_unknown", "days_zero24_contradicted", "robust_rain_days", "lost", "gsod_wet_days"],
         [list(k) + q for k, q in sorted(cm.items()) if q[0] >= 5])
    summary["finland_2024_by_month"] = {str(mo): dict(zip(("stations",) + CK, cm[("FI", 2024, mo)])) for mo in range(1, 13)}
    summary["main_cause_of_affected_non_us"] = {}
    for y in YEARS:
        g = [m for (st, yy), m in M.items() if yy == y and cc(st) != "US" and aff(m)]
        c = collections.Counter(m["main_cause"] for m in g)
        summary["main_cause_of_affected_non_us"][str(y)] = {
            "affected": len(g), "bufr_records_without_usable_amount": c["amount_only_in_bufr_records"] + c["bufr_synop_no_amount"] + c["all_groups_zero_bufr"],
            "no_synop_or_synop_without_amounts": c["no_synop_metar_only"] + c["tac_synop_no_amount"],
            "zeros_in_alphanumeric_reports": c["all_groups_zero"], "zero24_contradicted": c["zero24_vs_subdaily_pos"],
            "amounts_present_unused": c["amount_present_unused"]}
    # onset months: station series over consecutive scanned years
    series = collections.defaultdict(dict)
    for (st, y), j in recs.items():
        for m in range(12):
            series[st][(y, m + 1)] = (j["monthly"]["robust"][m], j["monthly"]["lost"][m], j["monthly"]["tac"][m], j["monthly"]["bufr"][m])
    rows, counts = [], collections.Counter()
    for st, s in series.items():
        if cc(st) == "US":
            continue
        ks = sorted(s)
        for i in range(6, len(ks) - 2):
            # months must be consecutive over the 9-month window
            win = ks[i - 6:i + 3]
            if (win[-1][0] * 12 + win[-1][1]) - (win[0][0] * 12 + win[0][1]) != 8:
                continue
            br = sum(s[k][0] for k in win[:6]); bl = sum(s[k][1] for k in win[:6])
            ar = sum(s[k][0] for k in win[6:]); al = sum(s[k][1] for k in win[6:])
            if br >= 10 and ar >= 6 and bl / br < 0.2 and al / ar >= 0.6 and s[ks[i]][0] >= 2 and s[ks[i]][1] / s[ks[i]][0] >= 0.5:
                # still lost over the following 6 months if they exist
                later = [k for k in ks[i:i + 6]]
                lr = sum(s[k][0] for k in later); ll = sum(s[k][1] for k in later)
                if lr and ll / lr < 0.5:
                    continue
                tb = sum(s[k][2] for k in win[:6]) / 6.0; ta = sum(s[k][2] for k in win[6:]) / 3.0
                bb = sum(s[k][3] for k in win[:6]) / 6.0; ba = sum(s[k][3] for k in win[6:]) / 3.0
                rows.append([st, cc(st), "%d-%02d" % ks[i], round(bl / br, 3), round(al / ar, 3), round(tb), round(ta), round(bb), round(ba),
                             "tac halved or gone" if tb >= 20 and ta < 0.5 * tb else "tac kept"])
                counts[("%d-%02d" % ks[i], cc(st))] += 1
                break
    wcsv("onset_months.csv", "station cc onset_month share_lost_6_months_before share_lost_3_months_from_onset tac_per_month_before tac_per_month_after bufr_per_month_before bufr_per_month_after tac_change".split(), sorted(rows, key=lambda r: (r[2], r[1])))
    bym = collections.defaultdict(collections.Counter)
    for (mo, c), n in counts.items():
        bym[mo][c] += n
    wcsv("onset_month_counts.csv", ["onset_month", "stations", "countries", "largest_country", "stations_in_largest_country", "by_country"],
         [[mo, sum(v.values()), len(v), v.most_common(1)[0][0], v.most_common(1)[0][1], " ".join("%s:%d" % kv for kv in v.most_common())] for mo, v in sorted(bym.items())])
    n = len(rows)
    top = sorted(counts.items(), key=lambda kv: -kv[1])
    clustered = sum(v for _, v in top if v >= 3)
    summary["onsets"] = {"stations_with_dated_onset": n, "distinct_months": len(bym), "max_stations_in_one_month": max((sum(v.values()) for v in bym.values()), default=0),
                         "in_country_month_clusters_of_3_or_more": clustered, "largest_clusters": [[k[0], k[1], v] for k, v in top[:15]],
                         "tac_halved_or_gone_at_onset": sum(1 for r in rows if r[-1] != "tac kept")}
    # month-by-month pooled loss for the US control (processing change test) and for all non-US
    rows = []
    for grp, sel in (("us_control", lambda st: cc(st) == "US"), ("non_us", lambda st: cc(st) != "US")):
        pool = collections.defaultdict(lambda: [0, 0, 0, 0])
        for st, s in series.items():
            if sel(st):
                for k, v in s.items():
                    p = pool[k]
                    p[0] += v[0]; p[1] += v[1]; p[2] += v[2]; p[3] += v[3]
        for k in sorted(pool):
            p = pool[k]
            rows.append([grp, "%d-%02d" % k, p[0], p[1], round(p[1] / p[0], 4) if p[0] else "", p[2], p[3], round(p[3] / (p[2] + p[3]), 4) if p[2] + p[3] else ""])
    wcsv("monthly_pooled.csv", ["group", "month", "robust_rain_days", "lost", "share_lost", "tac_records", "bufr_records", "bufr_share_of_synop"], rows)


def main():
    os.makedirs(OUT3, exist_ok=True)
    summary = {}
    stations_part(summary)
    scan_part(summary)
    json.dump(summary, open(os.path.join(OUT3, "summary.json"), "w", encoding="utf8"), indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "record_census_followed_stations"}, indent=1)[:6000])


if __name__ == "__main__":
    main()
