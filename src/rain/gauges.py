"""Step 2A: independent daily gauge records near the step-1 stations.

Each fetcher returns a list of gauge series: {"source", "gauge_id", "name", "lat", "lon", "days": {date: mm}}
for 2016-2024, where a date is present only when the gauge record has a value for that day.

Sources (all public, no key):
  ghcn   GHCN-Daily stations within RADIUS_KM whose PRCP values do NOT come from source S (GSOD) or W (the
         WBAN/ASOS summary built from the same hourly reports): US COOP and CoCoRaHS gauges, ECA&D (E), etc.
         https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/<id>.csv.gz
  eccc   Environment and Climate Change Canada daily climate data (same data as the climate.weather.gc.ca
         bulk CSV), through https://api.weather.gc.ca/collections/climate-daily
  dmc    Direccion Meteorologica de Chile, "Informe Anual de Agua Caida Diaria":
         https://climatologia.meteochile.gob.cl/application/anual/aguaCaidaAnual/<code>/<year>
  smn    SMN/CONAGUA national climatological database (CLICOM), one text file per station:
         https://smn.conagua.gob.mx/tools/RESOURCES/Normales_Climatologicas/Diarios/<state>/dia<id>.txt
  ideam  IDEAM automatic gauges, datos.gov.co s54a-sgyg (raw 10-minute telemetry), 2023 only
  ecad   ECA&D non-blended daily precipitation (ECA_nonblend_rr.zip), stations not already in GHCN-Daily
"""
import csv, datetime, gzip, html, io, json, math, os, re, time, urllib.parse, urllib.request, zipfile
from common import RAW, UA, fetch, ghcn_path, ghcn_stations_path

RADIUS_KM = 10.0
Y0, Y1 = 2016, 2024
GDIR = os.path.join(RAW, "gauges")
BROWSER_UA = "Mozilla/5.0 (rain-audit-research)"


def km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2 - lat1) * p / 2) ** 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def _get(url, dest, ua=BROWSER_UA, tries=4, timeout=180):
    """Cached GET (gzip on disk). Returns bytes or None on 404."""
    if os.path.exists(dest):
        return gzip.open(dest, "rb").read()
    if os.path.exists(dest + ".404"):
        return None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    err = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=timeout) as r:
                data = r.read()
            with gzip.open(dest, "wb") as f:
                f.write(data)
            time.sleep(0.3)
            return data
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 500):
                open(dest + ".404", "w").close()
                return None
            err = e
        except Exception as e:
            err = e
        time.sleep(4 * (k + 1))
    raise RuntimeError("download failed %s: %r" % (url, err))


# ---------------------------------------------------------------- GHCN-Daily neighbours
_ghcn_st = None


def ghcn_station_list():
    global _ghcn_st
    if _ghcn_st is None:
        last = {}
        inv = os.path.join(RAW, "ghcnd-inventory.txt")
        if not os.path.exists(inv):
            urllib.request.urlretrieve("https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-inventory.txt", inv)
        for line in open(inv, encoding="utf8", errors="replace"):
            if line[31:35] == "PRCP":
                last[line[:11]] = int(line[41:45])
        _ghcn_st = []
        with gzip.open(ghcn_stations_path(), "rt", encoding="utf8", errors="replace") as f:
            for line in f:
                gid = line[:11]
                if last.get(gid, 0) >= 2023:
                    _ghcn_st.append((gid, float(line[12:20]), float(line[21:30]), line[41:71].strip()))
    return _ghcn_st


def ghcn_neighbours(lat, lon, max_n=8):
    out = []
    box = RADIUS_KM / 111.0
    cands = [(km(lat, lon, la, lo), gid, la, lo, name) for gid, la, lo, name in ghcn_station_list()
             if abs(la - lat) <= box and abs(lo - lon) <= box / max(0.05, math.cos(math.radians(lat)))]
    for d, gid, la, lo, name in sorted(c for c in cands if c[0] <= RADIUS_KM)[:max_n]:
        if gid[:2] in ("CA", "MX"):   # read from the national archive directly (eccc, smn)
            continue
        path = ghcn_path(gid)
        if not path:
            continue
        days, flags = {}, {}
        with gzip.open(path, "rt", encoding="utf8", errors="replace") as f:
            for line in f:
                p = line.rstrip("\n").split(",")
                if len(p) < 7 or p[2] != "PRCP" or not (str(Y0) <= p[1][:4] <= str(Y1)):
                    continue
                sf = p[6].strip()
                if sf in ("S", "W") or p[5].strip():
                    continue
                try:
                    v = int(p[3])
                except ValueError:
                    continue
                dd = "%s-%s-%s" % (p[1][:4], p[1][4:6], p[1][6:8])
                days[dd] = v / 10.0
                flags[sf] = flags.get(sf, 0) + 1
        if days:
            top = max(flags, key=flags.get)
            out.append({"source": "ghcn:" + top, "gauge_id": gid, "name": name, "lat": la, "lon": lo, "days": days})
    return out


# ---------------------------------------------------------------- Canada (ECCC)
def eccc(lat, lon):
    box = RADIUS_KM / 111.0
    bx = box / max(0.05, math.cos(math.radians(lat)))
    st = {}
    off = 0
    while True:
        q = {"f": "json", "limit": "10000", "offset": str(off),
             "bbox": "%.4f,%.4f,%.4f,%.4f" % (lon - bx, lat - box, lon + bx, lat + box),
             "datetime": "%d-01-01 00:00:00/%d-12-31 00:00:00" % (Y0, Y1),
             "properties": "CLIMATE_IDENTIFIER,STATION_NAME,LOCAL_DATE,TOTAL_PRECIPITATION,TOTAL_PRECIPITATION_FLAG"}
        url = "https://api.weather.gc.ca/collections/climate-daily/items?" + urllib.parse.urlencode(q)
        data = _get(url, os.path.join(GDIR, "eccc", "%.3f_%.3f_%d.json.gz" % (lat, lon, off)))
        feats = json.loads(data)["features"] if data else []
        for f in feats:
            p = f["properties"]
            lo, la = f["geometry"]["coordinates"]
            s = st.setdefault(p["CLIMATE_IDENTIFIER"], {"source": "eccc", "gauge_id": p["CLIMATE_IDENTIFIER"], "name": p["STATION_NAME"],
                                                        "lat": la, "lon": lo, "days": {}})
            if p["TOTAL_PRECIPITATION"] is not None and (p.get("TOTAL_PRECIPITATION_FLAG") or "") != "M":
                s["days"][p["LOCAL_DATE"][:10]] = float(p["TOTAL_PRECIPITATION"])
        off += len(feats)
        if len(feats) < 10000:
            break
    return [s for s in st.values() if s["days"] and km(lat, lon, s["lat"], s["lon"]) <= RADIUS_KM]


# ---------------------------------------------------------------- Chile (DMC)
DMC = {  # GSOD station -> DMC national code (station name checked on the page)
    "85488099999": "290004", "85574099999": "330021", "85682099999": "360019", "85864099999": "450004",
    "85874099999": "450005", "85934099999": "520006", "85585099999": "330031", "85586099999": "330030",
    "85672099999": "360011", "85968099999": "550001",
}


def dmc(station, lat, lon):
    code = DMC.get(station)
    if not code:
        return []
    days, name = {}, ""
    for year in range(Y0, Y1 + 1):
        url = "https://climatologia.meteochile.gob.cl/application/anual/aguaCaidaAnual/%s/%d" % (code, year)
        data = _get(url, os.path.join(GDIR, "dmc", "%s_%d.html.gz" % (code, year)))
        if not data:
            continue
        s = data.decode("utf8", "replace")
        m = re.search(r"en mm\.\s*Estaci\S{1,3}n\s+(.+?)\s*\((\d{6})\)", html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))))
        if m and m.group(2) == code:
            name = m.group(1).strip()
        tables = re.findall(r"<table.*?</table>", s, flags=re.S)
        if not tables:
            continue
        for row in re.findall(r"<tr.*?</tr>", tables[0], flags=re.S):
            cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S)]
            if len(cells) != 13 or not cells[0].isdigit():
                continue
            for mth, c in enumerate(cells[1:], 1):
                try:
                    dd = datetime.date(year, mth, int(cells[0])).isoformat()
                except ValueError:
                    continue
                if c.lower() == "s/p":
                    days[dd] = 0.0
                else:
                    try:
                        days[dd] = float(c.replace(",", ""))
                    except ValueError:
                        pass  # blank, '.', or another marker: no value
    if not days or not name:
        return []
    return [{"source": "dmc", "gauge_id": code, "name": name, "lat": lat, "lon": lon, "days": days}]


# ---------------------------------------------------------------- Mexico (SMN / CONAGUA)
SMN_STATE = {1: "ags", 2: "bc", 3: "bcs", 4: "camp", 5: "coah", 6: "col", 7: "chis", 8: "chih", 9: "df", 10: "dgo", 11: "gto",
             12: "gro", 13: "hgo", 14: "jal", 15: "mex", 16: "mich", 17: "mor", 18: "nay", 19: "nl", 20: "oax", 21: "pue", 22: "qro",
             23: "qroo", 24: "slp", 25: "sin", 26: "son", 27: "tab", 28: "tamps", 29: "tlax", 30: "ver", 31: "yuc", 32: "zac"}
_mx = None


def smn(lat, lon, max_n=8):
    global _mx
    if _mx is None:
        _mx = []
        with gzip.open(ghcn_stations_path(), "rt", encoding="utf8", errors="replace") as f:
            for line in f:
                if line[:6] == "MXN000":
                    _mx.append((int(line[6:11]), float(line[12:20]), float(line[21:30])))
    out = []
    cands = sorted((km(lat, lon, la, lo), sid) for sid, la, lo in _mx if abs(la - lat) < 0.2 and abs(lo - lon) < 0.2)
    for d, sid in [c for c in cands if c[0] <= RADIUS_KM + 2][:max_n]:
        state = SMN_STATE.get(sid // 1000)
        if not state:
            continue
        url = "https://smn.conagua.gob.mx/tools/RESOURCES/Normales_Climatologicas/Diarios/%s/dia%05d.txt" % (state, sid)
        data = _get(url, os.path.join(GDIR, "smn", "dia%05d.txt.gz" % sid))
        if not data:
            continue
        txt = data.decode("latin-1")
        if "REGISTRO DIARIO" not in txt:
            continue
        g = lambda key: (re.search(key + r"[ \t]*:[ \t]*([^\r\n]*)", txt) or [None, ""])[1].strip()
        try:
            la, lo = float(g("LATITUD").split()[0]), float(g("LONGITUD").split()[0])
        except (ValueError, IndexError):
            continue
        days = {}
        for line in txt.splitlines():
            if len(line) > 12 and line[4] == "-" and str(Y0) <= line[:4] <= str(Y1):
                p = line.split()
                try:
                    days[p[0]] = float(p[1])
                except (ValueError, IndexError):
                    pass
        if days and km(lat, lon, la, lo) <= RADIUS_KM:
            out.append({"source": "smn", "gauge_id": "%05d" % sid, "name": g("NOMBRE") + (" [OMM %s]" % g("CVE-OMM") if g("CVE-OMM") not in ("", "NULO") else ""),
                        "lat": la, "lon": lo, "days": days})
    return out


# ---------------------------------------------------------------- Colombia (IDEAM telemetry, 2023)
_ideam_cat = None


def ideam(lat, lon, year=2023, max_n=4):
    import ideam as I
    global _ideam_cat
    if _ideam_cat is None:
        data = _get("https://www.datos.gov.co/resource/hp9r-jxuu.json?$limit=20000", os.path.join(GDIR, "ideam_catalogue.json.gz"), ua=UA)
        _ideam_cat = json.loads(data)
    cands = []
    for r in _ideam_cat:
        try:
            la, lo = float(r["latitud"]), float(r["longitud"])
        except (KeyError, ValueError):
            continue
        if abs(la) > 20:   # the catalogue export swaps the two columns for some rows
            la, lo = lo, la
        d = km(lat, lon, la, lo)
        if d <= RADIUS_KM and "Autom" in r.get("tecnologia", ""):
            cands.append((d, r["codigo"], r["nombre"], la, lo))
    out = []
    seen = set()
    for d, code, name, la, lo in sorted(cands):
        if code in seen or len(seen) >= max_n:
            continue
        seen.add(code)
        try:
            if not os.path.exists(os.path.join(RAW, "ideam", "%s_%d.json.gz" % (code, year))):
                # the telemetry API is slow: ask first whether the gauge has any data in the year, and give up
                # on the gauge if that single question does not come back in time
                q = {"$select": "count(*)", "$where": "codigoestacion='%s' and codigosensor='0240' and fechaobservacion between "
                     "'%d-01-01T00:00:00' and '%d-12-31T23:59:00'" % (code, year, year)}
                cnt = _get(I.API + "?" + urllib.parse.urlencode(q), os.path.join(GDIR, "ideam_count", "%s_%d.json.gz" % (code, year)),
                           ua=UA, tries=1, timeout=90)
                if not cnt or int(json.loads(cnt)[0].get("count", 0)) == 0:
                    continue
            rows = I.download(code, year)
        except Exception as e:
            print("ideam failed", code, repr(e)[:100], flush=True)
            continue
        dd = I.utc_days(rows, year)
        days = {k: round(v[1], 1) for k, v in dd.items() if v[0] >= I.MIN_OBS}
        if days:
            out.append({"source": "ideam", "gauge_id": code, "name": name, "lat": la, "lon": lo, "days": days, "utc_days": True})
    return out


# ---------------------------------------------------------------- ECA&D non-blended
_ecad = None


def _dms(s):
    sign = -1 if s.strip().startswith("-") else 1
    a = s.strip().lstrip("+-").split(":")
    return sign * (int(a[0]) + int(a[1]) / 60 + int(a[2]) / 3600)


def ecad(lat, lon, max_n=4):
    """Non-blended ECA&D series (one per SOUID, with its own coordinates) that run into 2016 or later."""
    global _ecad
    zp = os.path.join(RAW, "ecad", "ECA_nonblend_rr.zip")
    if not os.path.exists(zp):
        return []
    z = zipfile.ZipFile(zp)
    if _ecad is None:
        _ecad = []
        names = set(z.namelist())
        for line in z.read("sources.txt").decode("latin-1").splitlines():
            p = [x.strip() for x in line.split(",")]
            if p[-1] == "GSOD":   # series that ECA&D itself took from GSOD: not a national record
                continue
            if len(p) >= 11 and p[0].isdigit() and p[8][:4].isdigit() and p[8][:4] >= str(Y0) and "RR_SOUID%s.txt" % p[0] in names:
                try:
                    _ecad.append((p[0], p[1], _dms(p[3]), _dms(p[4]), p[-1]))
                except (ValueError, IndexError):
                    pass
    out = []
    near = sorted((km(lat, lon, la, lo), sou, name, la, lo, par) for sou, name, la, lo, par in _ecad if abs(la - lat) < 0.2 and abs(lo - lon) < 0.3)
    for d, sou, name, la, lo, par in [c for c in near if c[0] <= RADIUS_KM][:max_n]:
        days = {}
        for line in z.read("RR_SOUID%s.txt" % sou).decode("latin-1").splitlines():
            p = [x.strip() for x in line.split(",")]
            if len(p) >= 5 and p[2].isdigit() and str(Y0) <= p[2][:4] <= str(Y1) and p[4] == "0":
                days["%s-%s-%s" % (p[2][:4], p[2][4:6], p[2][6:8])] = int(p[3]) / 10.0
        if days:
            out.append({"source": "ecad", "gauge_id": "SOUID" + sou, "name": "%s (%s)" % (name, par), "lat": la, "lon": lo, "days": days})
    return out


def all_gauges(station, cc, lat, lon):
    out = []
    for fn in ([lambda: ghcn_neighbours(lat, lon)] +
               ([lambda: eccc(lat, lon)] if cc == "CA" else []) +
               ([lambda: dmc(station, lat, lon)] if cc == "CI" else []) +
               ([lambda: smn(lat, lon)] if cc == "MX" else []) +
               ([lambda: ideam(lat, lon)] if cc == "CO" else []) +
               [lambda: ecad(lat, lon)]):
        try:
            out += fn()
        except Exception as e:
            print("gauge source failed for", station, repr(e)[:200], flush=True)
    for g in out:
        g["dist_km"] = round(km(lat, lon, g["lat"], g["lon"]), 1)
    return out
