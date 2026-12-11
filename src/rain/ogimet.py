"""Step 3: what did the station send? SYNOP reports as archived by Ogimet (a second, independent GTS archive
that also decodes BUFR SYNOP into the alphanumeric layout), compared per UTC day with ISD and GSOD.

Usage: python ogimet.py            runs the station-months in CASES (cached under data/raw/rain/ogimet/)
Output: results/rain/step3/ogimet_days.csv (one row per station-day) and ogimet_summary.csv (one per case).
Ogimet asks for slow access: one request every 40 s.
"""
import calendar, collections, csv, datetime, gzip, os, sys, time, urllib.request
from common import RAW, ROOT, gsod_path
from fields import day_features
from stationyear import read_gsod

OUT3 = os.path.join(ROOT, "results", "rain", "step3")
URL = "https://www.ogimet.com/cgi-bin/getsynop?block={wmo}&begin={b}&end={e}"
# (station, name, year, month, role)
CASES = [
    ("01241099999", "Orland, Norway", 2019, 10, "before"), ("01241099999", "Orland, Norway", 2021, 10, "after"),
    ("02520099999", "Satenas, Sweden", 2022, 10, "before"), ("02520099999", "Satenas, Sweden", 2023, 10, "after"),
    ("87860099999", "Comodoro Rivadavia, Argentina", 2023, 8, "before"), ("87860099999", "Comodoro Rivadavia, Argentina", 2024, 8, "after"),
    ("85934099999", "Punta Arenas, Chile", 2021, 5, "before"), ("85934099999", "Punta Arenas, Chile", 2023, 5, "after"),
    ("80210099999", "Pereira Matecana, Colombia", 2019, 3, "before"), ("80210099999", "Pereira Matecana, Colombia", 2023, 3, "after"),
    ("02942099999", "Kankaanpaa Niinisalo, Finland", 2018, 7, "before"), ("02942099999", "Kankaanpaa Niinisalo, Finland", 2024, 7, "after"),
    ("26406099999", "Liepaja, Latvia", 2022, 8, "no record"), ("26406099999", "Liepaja, Latvia", 2023, 8, "record"),
    ("02974099999", "Helsinki-Vantaa, Finland", 2024, 7, "before"), ("02974099999", "Helsinki-Vantaa, Finland", 2024, 10, "after"),
]


def fetch(wmo, year, month):
    dest = os.path.join(RAW, "ogimet", "%s_%d%02d.txt.gz" % (wmo, year, month))
    if os.path.exists(dest):
        return gzip.open(dest, "rt", encoding="latin-1").read()
    last = calendar.monthrange(year, month)[1]
    nx = datetime.date(year, month, last) + datetime.timedelta(days=1)
    url = URL.format(wmo=wmo, b="%d%02d010000" % (year, month), e="%d%02d%02d0600" % (nx.year, nx.month, nx.day))
    for k in range(6):
        time.sleep(40)
        try:
            txt = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"}), timeout=180).read().decode("latin-1")
        except Exception as e:
            txt = "ERR " + repr(e)
        if txt.startswith(wmo[:5] + ","):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            gzip.open(dest, "wt", encoding="latin-1").write(txt)
            return txt
        print("  retry", wmo, year, month, txt[:80].replace("\n", " "), flush=True)
        time.sleep(120)
    return ""


def rrr(s):
    """RRR of 6RRRt -> mm, None if missing. 990 = trace, 991-999 = 0.1-0.9 mm."""
    if not s.isdigit():
        return None
    v = int(s)
    return 0.0 if v == 990 else (v - 990) / 10.0 if v > 990 else float(v)


def parse(txt):
    """[(datetime, kind, hours, mm, weather)] kind '6' (section 1 or 3) or '7' (24-h, section 3); weather = ww."""
    out = []
    for line in txt.split("\n"):
        p = line.split(",", 6)
        if len(p) < 7 or not p[6].startswith("AAXX"):
            continue
        try:
            t = datetime.datetime(int(p[1]), int(p[2]), int(p[3]), int(p[4]), int(p[5]))
        except ValueError:
            continue
        tok = p[6].replace("=", " ").split()
        if len(tok) < 5 or tok[4].startswith("NIL") or "NIL" in tok[:5]:
            continue
        body = tok[5:]  # after AAXX YYGGi IIiii iRixhVV Nddff
        sec, ww, groups = 1, None, []
        for g in body:
            if g in ("333", "444", "555", "222"):
                sec = {"333": 3, "444": 4, "555": 5, "222": 2}[g]
                continue
            if len(g) != 5:
                continue
            if sec == 1 and g[0] == "6":
                v = rrr(g[1:4])
                hrs = {"1": 6, "2": 12, "3": 18, "4": 24, "5": 1, "6": 2, "7": 3, "8": 9, "9": 15}.get(g[4])
                groups.append(("6", hrs, v))
            elif sec == 1 and g[0] == "7" and g[1:3].isdigit():
                ww = int(g[1:3])
            elif sec == 3 and g[0] == "7":
                v = None if not g[1:].isdigit() else (0.0 if g[1:] == "9999" else int(g[1:]) / 10.0)
                groups.append(("7", 24, v))
        out.append((t, groups, ww, tok[3][0]))
    return out


RAIN_WW = set(range(50, 70)) | set(range(80, 85)) | {91, 92, 95, 96, 97, 99}


def run():
    os.makedirs(OUT3, exist_ok=True)
    rows, summ = [], []
    for st, name, year, month, role in CASES:
        txt = fetch(st[:5], year, month)
        rep = parse(txt)
        print(name, year, month, "ogimet reports", len(rep), flush=True)
        gs = read_gsod(gsod_path(st, year))
        from run_step3 import get_raw
        data = get_raw(st, year, True)[0]   # compact ISD file, cached under data/raw/rain/isdraw/
        feats = day_features(data)[0] if data else {}
        days = collections.defaultdict(lambda: {"n": 0, "mm6": 0.0, "mm12": 0.0, "mm24": None, "pos": 0, "zero": 0, "miss": 0, "ww": 0, "ir": collections.Counter()})
        for t, groups, ww, ir in rep:
            d = days[t.date().isoformat()]
            d["n"] += 1
            d["ir"][ir] += 1
            d["ww"] += ww in RAIN_WW if ww is not None else 0
            for kind, hrs, v in groups:
                if v is not None and v > 200:   # one 286 mm report at Satenas (2022-10-10/11); not credible, dropped
                    continue
                if v is None:
                    d["miss"] += 1
                    continue
                d["pos" if v > 0 else "zero"] += 1
                # credit the amount to the day that holds the middle of its period
                dd = days[(t - datetime.timedelta(hours=(hrs or 6) / 2.0)).date().isoformat()]
                if kind == "7":
                    dd["mm24"] = max(dd["mm24"] or 0.0, v)
                elif hrs == 6 and t.hour in (0, 6, 12, 18) and t.minute == 0:
                    dd["mm6"] += v
                elif hrs == 12 and t.hour in (6, 18) and t.minute == 0:
                    dd["mm12"] += v
        s = collections.Counter()
        for dom in range(1, calendar.monthrange(year, month)[1] + 1):
            day = "%d-%02d-%02d" % (year, month, dom)
            nxt = (datetime.date(year, month, dom) + datetime.timedelta(days=1)).isoformat()
            d = days.get(day) or {"n": 0, "mm6": 0.0, "mm12": 0.0, "mm24": None, "pos": 0, "zero": 0, "miss": 0, "ww": 0}
            og = max(d["mm6"], d["mm12"], d["mm24"] or 0.0)
            g = gs.get(day) or ("norec", "", 0.0, False)
            gwet = g[0] == "wet" or (gs.get(nxt) or ("",))[0] == "wet"
            f = feats.get(day, {})
            isd_pos = f.get("psub", 0) + f.get("p24", 0)
            rows.append([st, name, role, day, d["n"], round(d["mm6"], 1), round(d["mm12"], 1), "" if d["mm24"] is None else d["mm24"], round(og, 1),
                         d["ww"], f.get("tac", 0), f.get("bufr", 0), f.get("tac_aavalid", 0), f.get("bufr_aavalid", 0), isd_pos, g[0], g[1], round(g[2], 1), int(gwet)])
            s["days"] += 1; s["og_reports"] += d["n"]; s["isd_tac"] += f.get("tac", 0); s["isd_bufr"] += f.get("bufr", 0)
            s["og_mm"] += og; s["gsod_mm"] += g[2]
            if og >= 1.0:
                s["og_wet"] += 1; s["og_wet_gsod_wet"] += gwet; s["og_wet_isd_pos"] += bool(isd_pos or feats.get(nxt, {}).get("p24", 0) or feats.get(nxt, {}).get("psub", 0))
            if d["ww"] and og == 0:
                s["og_rain_ww_zero_amount"] += 1
            s["og_rain_ww_days"] += bool(d["ww"])
        summ.append([st, name, role, year, month, s["days"], s["og_reports"], s["isd_tac"], s["isd_bufr"], round(s["og_mm"], 1), round(s["gsod_mm"], 1),
                     s["og_wet"], s["og_wet_isd_pos"], s["og_wet_gsod_wet"], s["og_rain_ww_days"], s["og_rain_ww_zero_amount"]])
        print("  ", summ[-1][5:], flush=True)
    with open(os.path.join(OUT3, "ogimet_days.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("station name role date ogimet_reports ogimet_mm_6h ogimet_mm_12h ogimet_mm_24h ogimet_mm isd_days_rain_ww_reports isd_tac isd_bufr isd_tac_amounts isd_bufr_amounts isd_positive_groups gsod gsod_flag gsod_mm gsod_wet_day_or_next".split())
        w.writerows(rows)
    with open(os.path.join(OUT3, "ogimet_summary.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow("station name role year month days ogimet_reports isd_tac_records isd_bufr_records ogimet_mm gsod_mm ogimet_days_ge1mm of_those_isd_has_positive_amount of_those_gsod_wet ogimet_days_with_rain_weather of_those_ogimet_amount_zero".split())
        w.writerows(summ)


if __name__ == "__main__":
    run()
