"""External check for Colombia: IDEAM automatic rain gauges (datos.gov.co dataset s54a-sgyg, 'Precipitación',
sensor 0240, raw 10-minute telemetry, not validated by IDEAM) against GSOD, GHCN-Daily and METAR rain days.

Gauges were chosen from the IDEAM station catalogue (datos.gov.co hp9r-jxuu) as the automatic station at the
airport, or the nearest automatic gauge when the airport has none in the telemetry dataset.
Timestamps are taken as Colombian local time (UTC-5) and moved to UTC days so they line up with GSOD.
Usage: python ideam.py [year]
"""
import csv, datetime, gzip, json, os, sys, time, urllib.parse, urllib.request
from common import DAYS, OUT, RAW, UA

API = "https://www.datos.gov.co/resource/s54a-sgyg.json"
PAIRS = [  # GSOD station, airport, IDEAM code, IDEAM name, distance note
    ("80028099999", "Barranquilla Ernesto Cortissoz", "0029045190", "AEROPUERTO ERNESTO CORTISSOZ - AUT", "same airport (about 3 km in catalogue coordinates)"),
    ("80110099999", "Medellin Olaya Herrera", "2701500603", "BOMBEROS GUAYABAL - AUT", "about 0.7 km from the airport reference point"),
    ("80139099999", "Puerto Carreno", "0038015030", "AEROPUERTO PUERTO CARRENO - AUT", "same airport"),
    ("80210099999", "Pereira Matecana", "0026125710", "AEROPUERTO MATECANA - AUT", "same airport"),
    ("80370099999", "Ipiales San Luis", "0052055230", "AEROPUERTO SAN LUIS - AUT", "same airport"),
]
SPIKE_MM = 40.0   # a single 10-minute value above this is treated as a sensor error (raw telemetry)
MIN_OBS = 100     # of 144 ten-minute slots, to call the IDEAM day observed
WET_MM = 1.0


def download(code, year):
    dest = os.path.join(RAW, "ideam", "%s_%d.json.gz" % (code, year))
    if os.path.exists(dest):
        return json.load(gzip.open(dest, "rt", encoding="utf8"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    rows, off = [], 0
    while True:
        q = {"$select": "fechaobservacion,valorobservado",
             "$where": "codigoestacion='%s' and codigosensor='0240' and fechaobservacion between '%d-12-31T00:00:00' and '%d-01-02T00:00:00'" % (code, year - 1, year + 1),
             "$order": "fechaobservacion", "$limit": "50000", "$offset": str(off)}
        req = urllib.request.Request(API + "?" + urllib.parse.urlencode(q), headers={"User-Agent": UA})
        for k in range(4):
            try:
                part = json.load(urllib.request.urlopen(req, timeout=170))
                break
            except Exception as e:
                err = e
                time.sleep(10 * (k + 1))
        else:
            raise RuntimeError(repr(err))
        rows += part
        off += len(part)
        if len(part) < 50000:
            break
        time.sleep(1)
    with gzip.open(dest, "wt", encoding="utf8") as f:
        json.dump(rows, f)
    return rows


def utc_days(rows, year):
    seen, days = set(), {}
    for r in rows:
        ts = r["fechaobservacion"][:16]
        if ts in seen:
            continue
        seen.add(ts)
        try:
            v = float(r["valorobservado"])
        except (KeyError, ValueError):
            continue
        t = datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M") + datetime.timedelta(hours=5)
        d = days.setdefault(t.strftime("%Y-%m-%d"), [0, 0.0, 0])
        d[0] += 1
        if 0 <= v <= SPIKE_MM:
            d[1] += v
        else:
            d[2] += 1
    return {k: v for k, v in days.items() if k[:4] == str(year)}


def main():
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2023
    out = []
    for st, airport, code, iname, note in PAIRS:
        ide = utc_days(download(code, year), year)
        jd = {r["date"]: r for r in csv.DictReader(open(os.path.join(DAYS, "%s_%d.csv" % (st, year)), encoding="utf8"))}
        dates = sorted(jd)
        nxt = {a: b for a, b in zip(dates, dates[1:])}
        obs = [d for d in dates if d in ide and ide[d][0] >= MIN_OBS]
        wet = [d for d in obs if ide[d][1] >= WET_MM]
        dry = [d for d in obs if ide[d][1] == 0]
        c = lambda ds, f: sum(1 for d in ds if f(d))
        tol = lambda d, col: jd[d][col] == "wet" or (d in nxt and jd[nxt[d]][col] == "wet")
        metar_rain = [d for d in obs if int(jd[d]["rain_hours"]) >= 1]
        row = {"station": st, "airport": airport, "ideam_code": code, "ideam_name": iname, "distance": note, "year": year,
               "ideam_days_observed": len(obs), "ideam_mm_observed_days": round(sum(ide[d][1] for d in obs), 1),
               "ideam_spike_values_dropped": sum(ide[d][2] for d in obs),
               "ideam_wet_days_ge1mm": len(wet), "ideam_dry_days_0mm": len(dry),
               "wet_metar_rain": c(wet, lambda d: int(jd[d]["rain_hours"]) >= 1),
               "wet_gsod_wet": c(wet, lambda d: jd[d]["gsod"] == "wet"), "wet_gsod_wet_tol": c(wet, lambda d: tol(d, "gsod")),
               "wet_gsod_zero": c(wet, lambda d: jd[d]["gsod"] == "zero"),
               "wet_gsod_zero_G": c(wet, lambda d: jd[d]["gsod"] == "zero" and jd[d]["gsod_flag"] == "G"),
               "wet_gsod_missing": c(wet, lambda d: jd[d]["gsod"] in ("miss", "norec")),
               "wet_ghcn_wet_tol": c(wet, lambda d: tol(d, "ghcn")), "wet_ghcn_zero": c(wet, lambda d: jd[d]["ghcn"] == "zero"),
               "wet_ghcn_missing": c(wet, lambda d: jd[d]["ghcn"] in ("norec", "qc")),
               "dry_metar_rain": c(dry, lambda d: int(jd[d]["rain_hours"]) >= 1),
               "dry_gsod_wet": c(dry, lambda d: jd[d]["gsod"] == "wet"),
               "metar_rain_days_on_observed": len(metar_rain),
               "metar_rain_ideam_ge0.1mm": c(metar_rain, lambda d: ide[d][1] >= 0.1),
               "metar_rain_ideam_ge1mm": c(metar_rain, lambda d: ide[d][1] >= WET_MM),
               "gsod_mm_on_observed_days": round(sum(float(jd[d]["gsod_mm"]) for d in obs), 1)}
        n = len(wet)
        row["share_ideam_wet_days_not_wet_in_gsod_tol"] = round(1 - row["wet_gsod_wet_tol"] / n, 3) if n else ""
        row["share_ideam_wet_days_not_wet_in_ghcn_tol"] = round(1 - row["wet_ghcn_wet_tol"] / n, 3) if n else ""
        row["share_ideam_wet_days_with_metar_rain"] = round(row["wet_metar_rain"] / n, 3) if n else ""
        out.append(row)
        print(json.dumps(row), flush=True)
    with open(os.path.join(OUT, "ideam_colombia_%d.csv" % year), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
