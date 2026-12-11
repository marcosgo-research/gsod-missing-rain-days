"""Per-station-year trust mask for GSOD (and GHCN-Daily) precipitation.

Inputs (committed results, nothing downloaded):
  results/rain/step2/scan_station_year.csv        every GSOD station with >= 300 daily records, 2019, 2023, 2024
  results/rain/step3/scan_station_year_fields.csv record classes and lost-day causes, 2019-2024 (2020-2022: 18 countries)
Output:
  results/rain/mask/station_year_mask.csv, results/rain/mask/summary.json

Run: python src/rain/build_mask.py   (standard library only)
"""
import collections, csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S2 = os.path.join(ROOT, "results", "rain", "step2", "scan_station_year.csv")
S3 = os.path.join(ROOT, "results", "rain", "step3", "scan_station_year_fields.csv")
OUT = os.path.join(ROOT, "results", "rain", "mask")
THRESH = 0.30

CAUSE_CLASS = {
    "amount_only_in_bufr_records": "bufr_records_without_usable_amount",
    "bufr_synop_no_amount": "bufr_records_without_usable_amount",
    "all_groups_zero_bufr": "bufr_records_without_usable_amount",
    "no_synop_metar_only": "no_synop_or_synop_without_amounts",
    "tac_synop_no_amount": "no_synop_or_synop_without_amounts",
    "all_groups_zero": "zeros_in_alphanumeric_reports",
    "zero24_vs_subdaily_pos": "zero24_contradicted_by_subdaily",
    "amount_present_unused": "amounts_present_not_used",
}


def ids(station):
    usaf, wban = station[:6], station[6:]
    wmo = usaf[:5] if usaf.isdigit() and usaf[5] == "0" and not usaf.startswith("99") else ""
    return usaf, wban, wmo


def fnum(x):
    return float(x) if x not in ("", None) else None


def main():
    s2 = list(csv.DictReader(open(S2, encoding="utf8")))
    s3 = {(r["station"], r["year"]): r for r in csv.DictReader(open(S3, encoding="utf8"))}
    meta = {}
    for r in s2:
        meta.setdefault(r["station"], r)
    rows, seen = [], set()
    for r in s2:
        key = (r["station"], r["year"])
        seen.add(key)
        f = s3.get(key, {})
        has_rec, testable = r["has_record"] == "1", r["testable"] == "1"
        tested = has_rec and testable
        share = fnum(r["share_lost"]) if tested else None
        flag = ("yes" if share >= THRESH else "no") if tested else "untested"
        reason = "" if tested else ("no_precipitation_record" if not has_rec else "fewer_than_20_robust_rain_days")
        cause = f.get("main_cause", "") if flag == "yes" else ""
        rows.append(dict(
            station=r["station"], name=r["name"], cc=r["cc"], lat=r["lat"], lon=r["lon"], ghcn_id=r["ghcn_id"], year=r["year"],
            scan="step2_all_stations", tested=int(tested), untested_reason=reason,
            robust_rain_days=r["metar_robust_days"], share_lost=r["share_lost"] if tested else "",
            share_lost_ghcn=r["share_lost_ghcn"] if tested else "", affected=flag,
            severity=("" if flag != "yes" else "ge80" if share >= 0.8 else "50to80" if share >= 0.5 else "30to50"),
            lost_mostly=r["lost_mostly"] if flag == "yes" else "", us_asos_type_control=r["us_asos_type"],
            bufr_share_of_synop=f.get("bufr_share", ""), cause_raw=cause, cause_class=CAUSE_CLASS.get(cause, "not_scanned" if flag == "yes" and not f else "")))
    # 2020-2022: only in the step-3 scan (18 countries); "tested" approximated there (see README)
    for key, f in sorted(s3.items()):
        if key in seen or f["year"] not in ("2020", "2021", "2022"):
            continue
        m = meta.get(f["station"], {})
        tested = f["tested"] == "1"
        share = fnum(f["share_lost"]) if tested else None
        flag = ("yes" if share >= THRESH else "no") if tested else "untested"
        cause = f["main_cause"] if flag == "yes" else ""
        rows.append(dict(
            station=f["station"], name=f["name"], cc=f["cc"], lat=m.get("lat", ""), lon=m.get("lon", ""), ghcn_id=m.get("ghcn_id", ""),
            year=f["year"], scan="step3_18_countries", tested=int(tested), untested_reason="" if tested else "approx_no_record_or_few_rain_days",
            robust_rain_days=f["robust"], share_lost=f["share_lost"] if tested else "", share_lost_ghcn="", affected=flag,
            severity=("" if flag != "yes" else "ge80" if share >= 0.8 else "50to80" if share >= 0.5 else "30to50"),
            lost_mostly="", us_asos_type_control=f["us_control"], bufr_share_of_synop=f["bufr_share"], cause_raw=cause,
            cause_class=CAUSE_CLASS.get(cause, "")))
    for r in rows:
        r["usaf"], r["wban"], r["wmo_id"] = ids(r["station"])
    cols = ["station", "usaf", "wban", "wmo_id", "ghcn_id", "name", "cc", "lat", "lon", "year", "scan", "tested", "untested_reason",
            "robust_rain_days", "share_lost", "share_lost_ghcn", "affected", "severity", "lost_mostly", "cause_class", "cause_raw",
            "bufr_share_of_synop", "us_asos_type_control"]
    rows.sort(key=lambda r: (r["station"], r["year"]))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "station_year_mask.csv"), "w", newline="", encoding="utf8") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    summ = {"rows": len(rows), "stations": len({r["station"] for r in rows}), "by_year": {}}
    for y in sorted({r["year"] for r in rows}):
        g = [r for r in rows if r["year"] == y]
        c = collections.Counter(r["affected"] for r in g)
        cc_ = collections.Counter(r["cause_class"] for r in g if r["affected"] == "yes")
        summ["by_year"][y] = {"rows": len(g), "scan": sorted({r["scan"] for r in g}), "affected_yes": c["yes"], "affected_no": c["no"],
                              "untested": c["untested"], "cause_class_of_affected": dict(cc_),
                              "affected_non_us": sum(1 for r in g if r["affected"] == "yes" and r["cc"] != "US")}
    json.dump(summ, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
