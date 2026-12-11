"""Shared paths and a polite cached downloader for the rain false-zero audit (standard library only)."""
import gzip, os, threading, time, urllib.error, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "rain")
DAYS = os.path.join(ROOT, "data", "processed", "rain", "days")
OUT = os.path.join(ROOT, "results", "rain", "step1")
UA = "rain-audit-research/0.1 (python-urllib)"

GSOD_URL = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/{year}/{station}.csv"
# https://www.ncei.noaa.gov/data/global-hourly/access/ now redirects (301) to this public bucket.
ISD_URL = "https://noaa-global-hourly-pds.s3.amazonaws.com/{year}/{station}.csv"
GHCN_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/{gid}.csv.gz"
GHCN_STATIONS_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt"

_host_lock = {}
_guard = threading.Lock()


def _throttle(url, gap=0.25):
    host = url.split("/")[2]
    with _guard:
        lock = _host_lock.setdefault(host, [threading.Lock(), 0.0])
    with lock[0]:
        wait = lock[1] + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        lock[1] = time.time()


def fetch(url, dest, tries=4, timeout=180):
    """Download url to dest (gzip-compressed on disk unless it already is). Returns dest or None on 404.

    A '<dest>.404' marker avoids asking again for files the server does not have.
    """
    if os.path.exists(dest):
        return dest
    if os.path.exists(dest + ".404"):
        return None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    for k in range(tries):
        _throttle(url)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            if not url.endswith(".gz") and dest.endswith(".gz"):
                data = gzip.compress(data, 6)
            tmp = dest + ".part%d" % threading.get_ident()
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, dest)
            return dest
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                open(dest + ".404", "w").close()
                return None
            err = e
        except Exception as e:  # network hiccup: back off and retry
            err = e
        time.sleep(3 * (k + 1))
    raise RuntimeError("download failed %s: %r" % (url, err))


def gsod_path(station, year):
    return fetch(GSOD_URL.format(year=year, station=station), os.path.join(RAW, "gsod", str(year), station + ".csv.gz"))


def isd_path(station, year):
    return fetch(ISD_URL.format(year=year, station=station), os.path.join(RAW, "isd", str(year), station + ".csv.gz"))


def ghcn_path(gid):
    return fetch(GHCN_URL.format(gid=gid), os.path.join(RAW, "ghcn", gid + ".csv.gz"))


def ghcn_stations_path():
    return fetch(GHCN_STATIONS_URL, os.path.join(RAW, "ghcnd-stations.txt.gz"))
