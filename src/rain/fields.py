"""Step 3: census of the precipitation-bearing fields in the raw ISD hourly records, by kind of report.

Reads the compact ISD files (same source as isdraw.py). Every record is put in one class:
  tac    FM-12 whose remark section holds the alphanumeric SYNOP text (REM SYNnnn<text>)
  bufr   FM-12 whose remark section is the literal 'SYN004BUFR' (decoded by NOAA from a BUFR message; no text)
  fm12x  FM-12 with neither
  metar  FM-15 / FM-16
  other  anything else that is not a summary record
and its liquid-precipitation groups (AA1-AA4: period, depth, condition, quality) are counted by period and
state (pos, zero, trace = condition 2 or depth 0 with condition 2, miss = depth 9999).

day_features(data) -> {date: Counter}, used by run_step3.py for the monthly census, the cause of each lost
rain day and the all-station scan. Standard library only.
"""
import bisect, collections, datetime, re

_EPOCH = datetime.datetime(2000, 1, 1)

_AA = re.compile(r"AA[1-4](\d\d)(\d{4})(.)(.)")
SKIP = ("SOD", "SOM", "PCP", "COOP", "CRN", "CRB", "NSRDB", "WBO", "SHEF", "BOGUS")
MAIN = ("00", "06", "12", "18")
CLASSES = ("tac", "bufr", "fm12x", "metar", "other")
# additional-data sections counted per class (presence in the record)
SECTIONS = {"pw": ("MW1", "AW1", "AU1"), "pastw": ("AY1", "AZ1"), "cloud": ("GA1", "GD1", "GF1"), "snow": ("AJ1",),
            "tx": ("KA1",), "aa": ("AA1",)}


def classify(line):
    rt = line[41:46].strip()
    if rt.startswith(SKIP):
        return None
    if rt == "FM-12":
        k = line.find("REMSYN", 105)
        if k < 0:
            return "fm12x"
        return "bufr" if line.startswith("004BUFR", k + 6) else "tac"
    if rt in ("FM-15", "FM-16"):
        return "metar"
    return "other"


def add_section(line):
    if line[105:108] != "ADD":
        return ""
    end = len(line)
    for tag in ("REM", "EQD", "QNN"):
        k = line.find(tag, 108)
        if 0 < k < end:
            end = k
    return line[108:end]


def aa_groups(add):
    """[(period_hours, state, mm)] with state in pos/zero/trace/miss; period 99 = period not known."""
    out = []
    if "AA" in add:
        for per, depth, cond, q in _AA.findall(add):
            if depth == "9999":
                st = "miss"
            elif q in ("3", "7"):
                st = "bad"
            elif cond == "2":
                st = "trace"
            elif depth == "0000":
                st = "zero"
            else:
                st = "pos"
            out.append((int(per), st, 0.0 if st in ("miss", "bad") else int(depth) / 10.0))
    return out


def day_features(data):
    """data: decompressed bytes of one compact ISD station-year file. Returns {date: Counter}, plus totals."""
    days = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    z24s, subs = [], []   # (end time, day) of zero/trace 24-h groups; (end time, period) of positive 1-12 h groups
    for line in data.decode("latin-1").split("\n"):
        if len(line) < 60:
            continue
        cls = classify(line)
        if cls is None:
            continue
        day = "%s-%s-%s" % (line[15:19], line[19:21], line[21:23])
        hour = line[23:25]
        d = days[day]
        d[cls] += 1
        tot["src_%s_%s" % (cls, line[27])] += 1
        tot["qc_%s_%s" % (cls, line[56:60].strip())] += 1
        if hour in MAIN and line[25:27] == "00":
            d[cls + "_main"] += 1
        add = add_section(line)
        for name, tags in SECTIONS.items():
            if any(t in add for t in tags):
                d["%s_%s" % (cls, name)] += 1
        for per, st, mm in aa_groups(add):
            p = per if per in (1, 3, 6, 12, 24, 99) else 0
            d["%s_aa%d_%s" % (cls, p, st)] += 1
            if st != "miss" and st != "bad":
                d["%s_aavalid" % cls] += 1
                # for the lost-day diagnosis: what the day's groups say
                if st in ("zero", "trace"):
                    d["zero_" + cls] += 1
                if p == 24:
                    d["z24" if st in ("zero", "trace") else "p24"] += 1
                    if st in ("zero", "trace"):
                        z24s.append((_t(line), day, cls))
                        d["z24_" + cls] += 1
                else:
                    d["zsub" if st in ("zero", "trace") else "psub"] += 1
                    if st == "pos":
                        d["psub_" + cls] += 1
                        if p == 99:
                            d["psub99"] += 1
                    if st == "pos" and 1 <= p <= 12:
                        subs.append((_t(line), p))
                    if st == "pos" and p in (6, 12) and hour in MAIN:
                        d["sub_mm10"] += int(round(mm * 10))
    # a 24-h group of zero is contradicted when a positive 1-12 h group lies wholly inside its 24 hours
    subs.sort()
    ends = [x[0] for x in subs]
    for t, day, cls in z24s:
        k = bisect.bisect_right(ends, t) - 1
        while k >= 0 and ends[k] > t - 24:
            if ends[k] - subs[k][1] >= t - 24:
                days[day]["z24c"] += 1
                days[day]["z24c_" + cls] += 1
                break
            k -= 1
    return days, tot


def _t(line):
    """Observation time in hours since 2000-01-01, rounded to the nearest hour."""
    dt = datetime.datetime(int(line[15:19]), int(line[19:21]), int(line[21:23]), int(line[23:25]), int(line[25:27]))
    return round((dt - _EPOCH).total_seconds() / 3600.0)


def lost_day_cause(d0, d1):
    """Why a rain day has no wet value in GSOD, from the amount groups of the day and the next (GSOD may credit
    the total to either). d0, d1: Counters from day_features (d1 may be empty)."""
    g = lambda k: d0.get(k, 0) + d1.get(k, 0)
    z24, p24, psub, zsub = g("z24"), g("p24"), g("psub"), g("zsub")
    if g("z24c"):
        return "zero24_vs_subdaily_pos"       # a 24-h group of zero/trace whose 24 hours hold a positive 1-12 h group
    if p24 or psub:
        if not p24 and psub == g("psub_bufr"):
            return "amount_only_in_bufr_records"  # positive amounts only in BUFR-derived records (period often unknown)
        return "amount_present_unused"        # positive amounts in ISD (no contradicted 24-h zero), GSOD still not wet
    if z24 or zsub:
        if z24 + zsub == g("zero_bufr"):
            return "all_groups_zero_bufr"     # the only amounts are zeros in BUFR-derived records
        return "all_groups_zero"              # the alphanumeric reports carry only zeros while reporting rain
    fm12 = g("tac") + g("bufr") + g("fm12x")
    if fm12 == 0:
        return "no_synop_metar_only"
    if g("bufr") >= g("tac") + g("fm12x"):
        return "bufr_synop_no_amount"         # synops are BUFR-derived and none carries a usable amount
    return "tac_synop_no_amount"


CAUSES = ("zero24_vs_subdaily_pos", "amount_only_in_bufr_records", "amount_present_unused", "all_groups_zero", "all_groups_zero_bufr", "bufr_synop_no_amount",
          "tac_synop_no_amount", "no_synop_metar_only")


def next_day(d):
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=1)).isoformat()
