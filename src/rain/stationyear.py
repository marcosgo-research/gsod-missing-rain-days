"""Join GSOD, GHCN-Daily and ISD hourly reports for one station-year and compute false-zero metrics.

All days are UTC days: GSOD summarises 0000Z-2359Z and GHCN-Daily source 'S' keeps the GSOD date. Because the
GSOD total "may include latter part of previous day", every metric is given strictly (same UTC day) and with
a tolerant window (a wet value on day d or d+1 counts as capturing rain seen on day d); offsets -1/0/+1 are
also scored so the best alignment is visible per station.
"""
import collections, csv, datetime, gzip, io, os
from common import DAYS, ghcn_path, gsod_path, isd_path

csv.field_size_limit(10 ** 8)

# WMO code table 4677 (manual present weather, ISD field MW*): liquid precipitation AT the station AT the time
# of observation. Excluded on purpose: 13-17 and 29 (lightning, precipitation in sight / in the vicinity,
# thunderstorm without precipitation), 70-79 and 85-90 (solid), 98 (thunderstorm with dust storm).
MW_RAIN = set(range(50, 70)) | set(range(80, 85)) | {91, 92, 95, 96, 97, 99}
MW_RECENT = {20, 21, 23, 24, 25}            # liquid precipitation during the past hour, not at the time
MW_SOLID = set(range(70, 80)) | set(range(85, 91)) | {22, 26, 27, 93, 94}
MW_STRONG = {63, 64, 65, 81, 82, 92, 97, 99}  # moderate/heavy rain, moderate/violent showers, heavy thunderstorm
# WMO code table 4680 (automatic present weather, ISD field AW*).
AW_RAIN = set(range(40, 45)) | {47, 48} | set(range(50, 59)) | set(range(60, 69)) | set(range(80, 85)) | {92, 93, 95, 96}
AW_RECENT = {21, 22, 23, 25}
AW_SOLID = {45, 46} | set(range(70, 79)) | {85, 86, 87, 89, 24}
SKIP_REPORTS = ("SOD", "SOM", "PCP", "COOP", "CRN", "CRB", "NSRDB", "WBO", "SHEF", "BOGUS")
INCH = 25.4


def _open(path):
    return io.TextIOWrapper(gzip.open(path, "rb"), encoding="utf8", errors="replace", newline="")


def read_gsod(path):
    """date -> (status, flag, mm, frshtt_rain) with status in wet/zero/miss."""
    out = {}
    if not path:
        return out
    for r in csv.DictReader(_open(path)):
        try:
            p = float(r["PRCP"])
        except (KeyError, ValueError):
            continue
        fl = (r.get("PRCP_ATTRIBUTES") or "").strip()
        fr = (r.get("FRSHTT") or "").strip().zfill(6)
        st = "miss" if p > 99 else ("wet" if p > 0 else "zero")
        out[r["DATE"][:10]] = (st, fl, 0.0 if st == "miss" else p * INCH, fr[1] == "1")
    return out


_ghcn_cache = {}


def read_ghcn(gid):
    """date -> (status, mm, mflag, qflag, sflag) for PRCP; status in wet/zero/qc (quality-flagged)."""
    if not gid:
        return {}
    if gid in _ghcn_cache:
        return _ghcn_cache[gid]
    out = {}
    path = ghcn_path(gid)
    if path:
        with gzip.open(path, "rt", encoding="utf8", errors="replace") as f:
            for line in f:
                p = line.rstrip("\n").split(",")
                if len(p) < 7 or p[2] != "PRCP":
                    continue
                d = p[1]
                try:
                    v = int(p[3])
                except ValueError:
                    continue
                st = "qc" if p[5].strip() else ("wet" if v > 0 else "zero")
                out["%s-%s-%s" % (d[:4], d[4:6], d[6:8])] = (st, v / 10.0, p[4].strip(), p[5].strip(), p[6].strip())
    _ghcn_cache.clear()  # keep one station in memory at a time per thread-ish; small files
    _ghcn_cache[gid] = out
    return out


def read_isd(path):
    """Per UTC day: counts of reports and of hours with rain evidence, plus precipitation-amount evidence."""
    days = collections.defaultdict(lambda: {"reports": 0, "hours": set(), "rain_hours": set(), "recent": 0, "solid": 0,
                                           "strong": 0, "amt_pos": 0, "amt_zero": 0, "amt_mm": collections.Counter()})
    seen = set()
    info = {"report_types": collections.Counter(), "aa_periods": collections.Counter(), "aa_pos_periods": collections.Counter()}
    if not path:
        return days, info
    rd = csv.reader(_open(path))
    head = next(rd, None)
    if not head:
        return days, info
    ix = {k: i for i, k in enumerate(head)}
    mw = [ix[k] for k in head if k[:2] == "MW" and k[2:].isdigit()]
    aw = [ix[k] for k in head if k[:2] == "AW" and k[2:].isdigit()]
    au = [ix[k] for k in head if k[:2] == "AU" and k[2:].isdigit()]
    aa = [ix[k] for k in head if k[:2] == "AA" and k[2:].isdigit()]
    idate, irt = ix["DATE"], ix["REPORT_TYPE"]
    for row in rd:
        if len(row) <= irt:
            continue
        rt = row[irt].strip()
        if rt.startswith(SKIP_REPORTS):
            continue
        ts = row[idate]
        day, hour = ts[:10], ts[11:13]
        d = days[day]
        d["reports"] += 1
        d["hours"].add(hour)
        info["report_types"][rt] += 1
        rain = recent = solid = strong = False
        for i in mw:
            v = row[i] if i < len(row) else ""
            if v and v[-1:] not in "37":
                try:
                    c = int(v[:2])
                except ValueError:
                    continue
                rain |= c in MW_RAIN; recent |= c in MW_RECENT; solid |= c in MW_SOLID; strong |= c in MW_STRONG
        for i in aw:
            v = row[i] if i < len(row) else ""
            if v and v[-1:] not in "37":
                try:
                    c = int(v[:2])
                except ValueError:
                    continue
                rain |= c in AW_RAIN; recent |= c in AW_RECENT; solid |= c in AW_SOLID
        for i in au:  # METAR-style: intensity/proximity, descriptor, precipitation code, ...
            v = row[i] if i < len(row) else ""
            p = v.split(",")
            if len(p) >= 3 and p[0] != "4":  # 4 = in the vicinity
                if p[2] in ("01", "02"):
                    rain = True; strong |= p[0] == "3"
                elif p[2] in ("03", "04", "05", "06", "07", "08"):
                    solid = True
        if rain:
            d["rain_hours"].add(hour)
        d["recent"] += recent; d["solid"] += solid; d["strong"] += strong
        for i in aa:  # liquid precipitation: period hours, depth (tenths of mm), condition, quality
            v = row[i] if i < len(row) else ""
            p = v.split(",")
            if len(p) < 4 or p[3] in ("3", "7") or p[1] in ("9999", ""):
                continue
            try:
                per, depth = int(p[0]), int(p[1]) / 10.0
            except ValueError:
                continue
            tr = datetime.datetime.strptime(ts[:16], "%Y-%m-%dT%H:%M") + datetime.timedelta(minutes=30)
            key = (tr.strftime("%Y%m%d%H"), per)  # the same group arrives as METAR (hh:53) and SYNOP (hh+1:00)
            if key in seen:
                continue
            seen.add(key)
            info["aa_periods"][per] += 1
            if depth > 0:
                info["aa_pos_periods"][per] += 1
            if per == 1 and rt != "FM-15":  # specials repeat the running hourly amount
                continue
            if 1 <= per <= 24:
                # put the amount on the day that holds the middle of its accumulation period
                t = tr - datetime.timedelta(hours=per / 2.0)
                dd = days[t.strftime("%Y-%m-%d")]
                dd["amt_mm"][per] += depth
                if per <= 6:
                    if depth > 0:
                        dd["amt_pos"] += 1
                    else:
                        dd["amt_zero"] += 1
    return days, info


def station_year(station, year, gid, write_days=True):
    gs = read_gsod(gsod_path(station, year))
    gh_all = read_ghcn(gid)
    isd, info = read_isd(isd_path(station, year))
    return score(station, year, gs, gh_all, isd, info, write_days)


def score(station, year, gs, gh_all, isd, info, write_days=False):
    """Metrics for one station-year from already loaded GSOD, GHCN-Daily and ISD day tables (used by step 2)."""
    d0 = datetime.date(year, 1, 1)
    dates = [(d0 + datetime.timedelta(days=k)).isoformat() for k in range((datetime.date(year + 1, 1, 1) - d0).days)]
    nxt = {d: (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).isoformat() for d in dates}
    prv = {d: (datetime.date.fromisoformat(d) - datetime.timedelta(days=1)).isoformat() for d in dates}

    def g(d):
        return gs.get(d) or ("norec", "", 0.0, False)

    def h(d):
        return gh_all.get(d) or ("norec", 0.0, "", "", "")

    rows = []
    m = collections.Counter()
    for d in dates:
        i = isd.get(d)
        nrep = i["reports"] if i else 0
        nh = len(i["hours"]) if i else 0
        rh = len(i["rain_hours"]) if i else 0
        observed = nh >= 4  # same minimum GSOD asks for
        rain = rh >= 1
        robust = rh >= 2 or bool(i and i["strong"])
        amt = bool(i and i["amt_pos"])
        dry = observed and not rain and not amt and not (i["recent"] or i["solid"])
        gst, gfl, gmm, gfr = g(d)
        hst, hmm, hmf, hqf, hsf = h(d)
        rows.append([d, nrep, nh, rh, int(robust), int(bool(i and i["solid"])), int(amt), gst, gfl, round(gmm, 2), int(gfr), hst, hmm, hmf, hqf, hsf])
        m["days"] += 1; m["isd_observed_days"] += observed
        m["gsod_" + gst] += 1; m["ghcn_" + hst] += 1
        if gst == "zero":
            m["gsod_zero_" + (gfl if gfl in ("G", "H", "I") else "AF" if gfl in tuple("ABCDEF") else "other")] += 1
        m["gsod_frshtt_rain_days"] += gfr
        m["gsod_mm"] += gmm
        m["ghcn_mm"] += hmm if hst == "wet" else 0.0
        if gst == "zero":  # what GHCN does with each kind of GSOD zero
            m["ghcn_%s_on_gsod_zero_%s" % (hst, gfl or "blank")] += 1
        if gst == "wet":
            m["ghcn_%s_on_gsod_wet" % hst] += 1
        if amt:
            m["isd_amount_days"] += 1
        for tag, cond in (("rain", rain), ("robust", robust), ("dry", dry), ("amt", amt)):
            if not cond:
                continue
            m[tag + "_days"] += 1
            m["%s_gsod_%s" % (tag, gst)] += 1
            if gst == "zero":
                m["%s_gsod_zero_%s" % (tag, gfl if gfl in ("G", "H", "I") else "AF" if gfl in tuple("ABCDEF") else "other")] += 1
            m["%s_ghcn_%s" % (tag, hst)] += 1
            # tolerant: any wet value on d or d+1 counts as captured
            m["%s_gsod_wet_tol" % tag] += g(d)[0] == "wet" or g(nxt[d])[0] == "wet"
            m["%s_ghcn_wet_tol" % tag] += h(d)[0] == "wet" or h(nxt[d])[0] == "wet"
            # 3-day window: also d-1 (GHCN sources that use the local observation day)
            m["%s_gsod_wet_tol3" % tag] += any(g(x)[0] == "wet" for x in (prv[d], d, nxt[d]))
            m["%s_ghcn_wet_tol3" % tag] += any(h(x)[0] == "wet" for x in (prv[d], d, nxt[d]))
            for off, dd in ((-1, prv[d]), (1, nxt[d])):
                m["%s_gsod_wet_off%+d" % (tag, off)] += g(dd)[0] == "wet"
                m["%s_ghcn_wet_off%+d" % (tag, off)] += h(dd)[0] == "wet"
    if write_days:
        os.makedirs(DAYS, exist_ok=True)
        with open(os.path.join(DAYS, "%s_%d.csv" % (station, year)), "w", newline="", encoding="utf8") as f:
            w = csv.writer(f)
            w.writerow("date isd_reports isd_hours rain_hours robust solid amt_pos gsod gsod_flag gsod_mm gsod_frshtt_rain ghcn ghcn_mm ghcn_mflag ghcn_qflag ghcn_sflag".split())
            w.writerows(rows)
    # approximate ISD annual total: the single accumulation period whose amounts add up to the most
    per_sum = collections.Counter()
    for d in dates:
        if d in isd:
            for per, v in isd[d]["amt_mm"].items():
                per_sum[per] += v
    best = max(per_sum.items(), key=lambda kv: kv[1]) if per_sum else (0, 0.0)
    m["isd_mm_best_period"] = round(best[1], 1); m["isd_best_period_h"] = best[0]
    m["gsod_mm"] = round(m["gsod_mm"], 1); m["ghcn_mm"] = round(m["ghcn_mm"], 1)
    m["isd_report_types"] = " ".join("%s:%d" % kv for kv in info["report_types"].most_common(4))
    m["isd_aa_periods"] = " ".join("%dh:%d/%d" % (p, info["aa_pos_periods"][p], n) for p, n in sorted(info["aa_periods"].items()))
    sf = collections.Counter(h(d)[4] for d in dates if h(d)[0] != "norec")
    m["ghcn_sflags"] = " ".join("%s:%d" % kv for kv in sf.most_common(3))
    return dict(m)


def derive(m):
    """Shares used in the report. 'fz' = METAR rain day recorded as 0 or missing (no wet value)."""
    o = {}

    def sh(a, b):
        return round(a / b, 4) if b else ""
    for tag in ("rain", "robust", "dry", "amt"):
        n = m.get(tag + "_days", 0)
        for src in ("gsod", "ghcn"):
            wet = m.get("%s_%s_wet" % (tag, src), 0)
            zero = m.get("%s_%s_zero" % (tag, src), 0)
            o["%s_%s_zero_share" % (tag, src)] = sh(zero, n)
            o["%s_%s_missing_share" % (tag, src)] = sh(n - wet - zero, n)
            o["%s_%s_notwet_share" % (tag, src)] = sh(n - wet, n)
            o["%s_%s_notwet_tol_share" % (tag, src)] = sh(n - m.get("%s_%s_wet_tol" % (tag, src), 0), n)
            o["%s_%s_notwet_tol3_share" % (tag, src)] = sh(n - m.get("%s_%s_wet_tol3" % (tag, src), 0), n)
    r = m.get("rain_days", 0)
    for src in ("gsod", "ghcn"):
        offs = {-1: m.get("rain_%s_wet_off-1" % src, 0), 0: m.get("rain_%s_wet" % src, 0), 1: m.get("rain_%s_wet_off+1" % src, 0)}
        o["%s_best_offset" % src] = max(offs, key=lambda k: (offs[k], -abs(k))) if any(offs.values()) else ""
        o["%s_wet_days" % src] = m.get(src + "_wet", 0)
        o["%s_wetday_ratio" % src] = sh(m.get(src + "_wet", 0), r)
    return o
