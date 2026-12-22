"""Sargassum inundation risk on the coast, by municipio, for the PR Data Observatory: how often NOAA's daily map puts a municipio's coast at medium or
high risk of sargassum arriving, and how much of its coast it marks so on the latest day. Method in docs/sargassum.md.

    python sargassum.py             # build site/data/sargassum_series.json from cache/sargassum/ (downloads the days that are missing)
    python sargassum.py --refresh   # download the last 14 days again, then build
    python sargassum.py --check     # rebuild from the cache and exit 1 when the published file is not what the cache gives (no network, nothing written)

The source. NOAA's Sargassum Inundation Risk (SIR, version 1.5), an experimental daily product of NOAA/AOML, NOAA CoastWatch and the University of South
Florida. Each day it draws the coastline of the Caribbean and the Gulf as short lines, each coloured by the risk that sargassum seen by satellite near
it (MODIS, VIIRS and OLCI, about 7 days) reaches that shore: low, warning, medium or high. It is not a forecast. One file a day, no key:
https://cwcgom.aoml.noaa.gov/SIR/KMZ/sargassum_risk_YYYYMMDD.kmz (a KML of LineStrings, each with an integer `risk` and its `date`). The archive starts
2025-07-01. Licence: CC0 (public domain); credit "Data courtesy of NOAA/AOML, NOAA CoastWatch, and USF". No NOAA endorsement is implied.

Risk codes (from the colours of the KML, as the SIR legend gives them): 0 low, 1 warning, 2 medium, 3 high. Days at high risk are the main figure;
medium or high is on most days on most of the coast, so it tells the municipios apart less.

How it is made (docs/sargassum.md):
  - Only the lines inside the Puerto Rico box (-67.95, 17.85, -65.2, 18.55) are kept: Puerto Rico, Vieques, Culebra, Mona and the cays.
  - Each line is cut at its points; each piece belongs to the municipio of the barrio that holds its middle, or the nearest barrio within about 3 km
    (NOAA's coastline is coarse and often a little out at sea). Pieces farther than that are left out.
  - A day counts for a municipio when at least one of its pieces is high (or, for the second count, medium or high). Days are the days NOAA published a map.
  - Municipios with no coast have no value (the reason is in the file).
  - A map with less than 800 km of coastline in the box covers only part of the coast (2025-10-26 and 2025-10-27): it is left out, like a day with no map.
  - Checks that stop the build: no map has more than 1,600 km of coastline in the box, at most 2% of the maps cover only part of it, at least 40 coastal
    municipios are reached, and at least 90% of the days since the archive began have a map.
The map is a risk, not an observation of sargassum on the beach. Lines are not published; the file holds figures by municipio.
"""

import io
import json
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "sargassum"
OUT = hs.OUT
OUT_SERIES = OUT / "sargassum_series.json"
log = hs.log

URL = "https://cwcgom.aoml.noaa.gov/SIR/KMZ/sargassum_risk_{d}.kmz"
FIRST_DAY = date(2025, 7, 1)          # the first day of the archive (2025-06-15 and before answer 404)
BOX = (-67.95, 17.85, -65.2, 18.55)
NEAR_DEG = 0.03                       # about 3 km: a piece of NOAA's coastline goes to the nearest barrio within this
RISK = {0: "low", 1: "warning", 2: "medium", 3: "high"}
MEDHIGH = 2
HIGH = 3
RECENT = 14                           # days downloaded again with --refresh (and a missing recent day is asked again)
MIN_KM, MAX_KM = 800, 1600            # length of NOAA's coastline in the box (about 1,150 km on 2026-12-20)
MIN_MUNIS = 40
MAX_PARTIAL = 0.02                    # at most 2% of the maps may cover only part of the coast
MIN_DAY_SHARE = 0.9
NO_COAST = "No coast: the municipio does not touch the sea"
UA = {"User-Agent": "PR-Data-Observatory/1.0 (Foundation for Puerto Rico)"}
PLACEMARK = re.compile(r"<Placemark[^>]*>(.*?)</Placemark>", re.S)
RISK_RE = re.compile(r'name="risk">\s*(-?\d+)')
COORDS = re.compile(r"<coordinates>(.*?)</coordinates>", re.S)


def get(url, tries=4):
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=90)
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(str(r.status_code))
            return r
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def lines_in_box(kml):
    """[(risk, [(lon, lat), ...]), ...] of the KML's lines that lie inside BOX."""
    out = []
    x0, y0, x1, y1 = BOX
    for pm in PLACEMARK.findall(kml):
        r, c = RISK_RE.search(pm), COORDS.search(pm)
        if not r or not c:
            continue
        pts = []
        for tok in c.group(1).split():
            v = tok.split(",")
            pts.append((float(v[0]), float(v[1])))
        if pts and all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in pts):
            out.append((int(r.group(1)), pts))
    return out


def day_file(d, today, refresh=False, offline=False):
    """The cached lines of day d ({"date", "lines"} or {"date", "missing": true}); None offline when not cached."""
    p = CACHE / f"{d:%Y%m%d}.json"
    recent = (today - d).days <= RECENT
    if p.exists() and not (refresh and recent):
        got = json.loads(p.read_text(encoding="utf-8"))
        if not (got.get("missing") and recent and not offline):
            return got
    if offline:
        return None
    r = get(URL.format(d=f"{d:%Y%m%d}"))
    if r.status_code == 404:
        got = {"date": d.isoformat(), "missing": True}
    else:
        r.raise_for_status()
        try:
            z = zipfile.ZipFile(io.BytesIO(r.content))
        except zipfile.BadZipFile:
            raise SystemExit(f"sargassum: the file for {d} is not a KMZ (starts {r.content[:40]!r})")
        kml = next((n for n in z.namelist() if n.lower().endswith(".kml")), None)
        if kml is None:
            raise SystemExit(f"sargassum: the KMZ for {d} holds no KML ({z.namelist()})")
        got = {"date": d.isoformat(), "lines": lines_in_box(z.read(kml).decode("utf-8", "replace"))}
    CACHE.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(got, separators=(",", ":")), encoding="utf-8")
    return got


def all_days(today, refresh=False, offline=False):
    days = [FIRST_DAY + timedelta(days=i) for i in range((today - FIRST_DAY).days)]
    with ThreadPoolExecutor(max_workers=4) as ex:
        got = list(ex.map(lambda d: day_file(d, today, refresh, offline), days))
    return [g for g in got if g is not None]


def place(B, lon, lat):
    """Barrio index of each point, or -1 (buildings.place with a reach of about 3 km for NOAA's coarse coastline)."""
    import buildings
    old = buildings.NEAR_DEG
    buildings.NEAR_DEG = NEAR_DEG
    try:
        return buildings.place(B, lon, lat)
    finally:
        buildings.NEAR_DEG = old


def km(a, b):
    import math
    lat = math.radians((a[1] + b[1]) / 2)
    return math.hypot((b[0] - a[0]) * 111.32 * math.cos(lat), (b[1] - a[1]) * 110.57)


def pieces(B, lines):
    """[(municipio id or None, risk, km)] for every piece of the day's lines."""
    import numpy as np
    seg = [(r, a, b) for r, pts in lines for a, b in zip(pts, pts[1:])]
    if not seg:
        return []
    lon = np.array([(a[0] + b[0]) / 2 for _, a, b in seg])
    lat = np.array([(a[1] + b[1]) / 2 for _, a, b in seg])
    bi = place(B, lon, lat)
    return [(B.ids[i][:5] if i >= 0 else None, r, km(a, b)) for (r, a, b), i in zip(seg, bi)]


def compute(refresh=False, offline=False, today=None):
    import conditions
    today = today or date.today()
    B = conditions.Barrios()
    mids, names = B.mids, B.names
    got = all_days(today, refresh, offline)
    maps = [g for g in got if not g.get("missing")]
    if not maps:
        raise SystemExit("sargassum: no daily map (cache/sargassum/ is empty and NOAA did not answer)")
    missing = [g["date"] for g in got if g.get("missing")]
    bad, per_day, sea, partial = [], {}, 0.0, []
    for g in sorted(maps, key=lambda g: g["date"]):
        ps = pieces(B, g["lines"])
        n = sum(k for _, _, k in ps)
        if n > MAX_KM:
            bad.append(f"{g['date']}: {n:.0f} km of coastline in the Puerto Rico box (expected at most {MAX_KM})")
        if n < MIN_KM:                    # a map that covers only part of the coast (2025-10-26 and -27): left out, like a day with no map
            partial.append(g["date"])
            continue
        sea += sum(k for m, _, k in ps if m is None)
        per_day[g["date"]] = ps
    sea /= max(1, len(per_day))
    if len(partial) > MAX_PARTIAL * len(maps):
        bad.append(f"{len(partial)} of {len(maps)} maps cover less than {MIN_KM} km of coastline (expected at most {MAX_PARTIAL:.0%})")
    coast = Counter()                     # municipio -> number of days its coast is in the map
    for ps in per_day.values():
        coast.update({m for m, _, _ in ps if m})
    coastal = sorted(m for m in mids if coast[m] >= len(per_day) / 2)
    if len(coastal) < MIN_MUNIS:
        bad.append(f"only {len(coastal)} municipios reached by NOAA's coastline (expected at least {MIN_MUNIS})")
    span = (today - timedelta(days=1) - FIRST_DAY).days + 1   # up to yesterday, not the last map: a NOAA feed that stopped must fail this check
    if len(per_day) / span < MIN_DAY_SHARE:
        bad.append(f"maps for only {len(per_day)} of {span} days since {FIRST_DAY} (expected at least {MIN_DAY_SHARE:.0%})")
    if bad:
        raise SystemExit("sargassum: the maps fail their checks:\n  " + "\n  ".join(bad[:20]) + (f"\n  ... and {len(bad) - 20} more" if len(bad) > 20 else ""))

    ys = sorted({int(d[:4]) for d in per_day})
    days_y, mh_days, mh_pr, hi_days, hi_pr, risk_days = Counter(), defaultdict(Counter), Counter(), defaultdict(Counter), Counter(), defaultdict(Counter)
    for d, ps in per_day.items():
        y = int(d[:4])
        days_y[y] += 1
        hit = {m for m, r, _ in ps if m and r >= MEDHIGH}
        for m in hit:
            mh_days[y][m] += 1
        if hit:
            mh_pr[y] += 1
        hit = {m for m, r, _ in ps if m and r >= HIGH}
        for m in hit:
            hi_days[y][m] += 1
        if hit:
            hi_pr[y] += 1
        top = max((r for m, r, _ in ps if m), default=None)
        if top is not None:
            risk_days[y][RISK.get(top, str(top))] += 1
    last = max(per_day)
    km_all, km_mh = Counter(), Counter()
    for m, r, k in per_day[last]:
        if m:
            km_all[m] += k
            if r >= MEDHIGH:
                km_mh[m] += k
    gone = [m for m in coastal if not km_all[m]]   # a coastal municipio whose coast the latest map does not reach: the latest-day share would have no value and the page would say "no coast"
    if gone:
        raise SystemExit(f"sargassum: NOAA's map of {last} does not reach the coast of {len(gone)} coastal municipio(s): {', '.join(gone[:10])}. Check the map before publishing.")
    first_y = {y: min(d for d in per_day if d.startswith(str(y))) for y in ys}
    last_y = {y: max(d for d in per_day if d.startswith(str(y))) for y in ys}
    top = sorted(((hi_days[ys[-1]][m], names[i]) for i, m in enumerate(mids)), reverse=True)[:5]
    log(f"  {len(per_day)} daily maps {min(per_day)} to {last} ({len(missing)} days without a map, {len(partial)} partial left out); {len(coastal)} coastal municipios; "
        f"days at medium or high in Puerto Rico: {dict(mh_pr)}, at high: {dict(hi_pr)}; most days at high in {ys[-1]}: {top}")

    G = "Environment · Sargassum (NOAA CoastWatch)"
    CREDIT = "Data courtesy of NOAA/AOML, NOAA CoastWatch, and USF"
    REF = (f"NOAA Sargassum Inundation Risk (SIR v1.5, experimental), daily KMZ maps {min(per_day)} to {last} ({len(per_day)} maps). Credit: {CREDIT}")
    WHAT = ("NOAA's daily map colours each stretch of coastline by the risk that sargassum seen by satellite near it in about the last week reaches that shore: "
            "low, warning, medium or high. It is an experimental product and not a forecast: it says sargassum is near and could arrive, not that it is on the "
            "beach. A stretch belongs to the municipio of the barrio nearest to it (within about 3 km). Municipios with no coast have no value.")

    def per(fn):
        return [None if m not in coastal else fn(m) for m in mids]
    vs = [{"key": "sarg_days_high", "group": G, "label": "Days with high sargassum risk on the coast (NOAA)", "unit": "", "d": 0, "type": "count",
           "sources": ["noaa_sir", "census_tiger"], "ref": REF,
           "definition": "The number of days in the year on which NOAA's daily map marks at least one stretch of the area's coast at high risk of sargassum, "
                         "the highest of its four levels. For Puerto Rico, days with high risk anywhere on its coast. " + WHAT,
           "family": "sargassum", "counted": False, "noPerHU": True, "noValue": NO_COAST, "classes": "jenks",
           "years": {str(y): per(lambda m: hi_days[y][m]) + [hi_pr[y]] for y in ys}},
          {"key": "sarg_share_high", "group": G, "label": "Share of days with high sargassum risk on the coast (NOAA)", "unit": "%", "d": 0, "type": "rate",
           "sources": ["noaa_sir", "census_tiger"], "ref": REF,
           "definition": "Of the days in the year with a NOAA map, the share on which at least one stretch of the area's coast is at high risk of sargassum. "
                         "It compares years with different numbers of maps (2025 starts on July 1). " + WHAT,
           "family": "sargassum", "counted": False, "noPerHU": True, "noValue": NO_COAST,
           "years": {str(y): per(lambda m: round(hi_days[y][m] / days_y[y] * 100, 1)) + [round(hi_pr[y] / days_y[y] * 100, 1)] for y in ys}},
          {"key": "sarg_days_mh", "group": G, "label": "Days with medium or high sargassum risk on the coast (NOAA)", "unit": "", "d": 0, "type": "count",
           "sources": ["noaa_sir", "census_tiger"], "ref": REF,
           "definition": "The number of days in the year on which NOAA's daily map marks at least one stretch of the area's coast at medium or high risk of "
                         "sargassum. For Puerto Rico, days with medium or high risk anywhere on its coast. " + WHAT,
           "family": "sargassum", "counted": False, "noPerHU": True, "noValue": NO_COAST, "classes": "jenks",
           "years": {str(y): per(lambda m: mh_days[y][m]) + [mh_pr[y]] for y in ys}},
          {"key": "sarg_coast_mh_now", "group": G, "label": "Share of the coast at medium or high sargassum risk, latest map (NOAA)", "unit": "%", "d": 0,
           "type": "rate", "sources": ["noaa_sir", "census_tiger"], "ref": REF,
           "definition": f"Of the length of the area's coast in NOAA's map of {last}, the share marked at medium or high risk of sargassum. " + WHAT,
           "family": "sargassum", "counted": False, "noPerHU": True, "noValue": NO_COAST, "tag": "latest day",
           "years": {last[:4]: per(lambda m: round(km_mh[m] / km_all[m] * 100, 1) if km_all[m] else None)   # never None for a coastal municipio: the check above stops the build
                     + [round(sum(km_mh.values()) / sum(km_all.values()) * 100, 1) if km_all else None]}}]
    SOURCES = {"noaa_sir": {"name": "NOAA/AOML, NOAA CoastWatch and USF — Sargassum Inundation Risk (SIR v1.5, experimental)",
                            "url": "https://cwcgom.aoml.noaa.gov/SIR/", "license": f"CC0 (public domain); credit: {CREDIT}",
                            "note": "Daily KMZ maps of the coastline coloured by risk, public, no key. Experimental; not a forecast. No NOAA endorsement is implied."},
               "census_tiger": {"name": "US Census Bureau — municipio and barrio outlines (TIGER/Line)",
                                "url": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html", "license": "US Government work (no US copyright)",
                                "note": "Barrio outlines, to give each stretch of coastline to a municipio, from the observatory's crosswalk."}}
    notes = {"maps": len(per_day), "first": min(per_day), "last": last, "days_without_map": missing, "partial_maps_left_out": partial, "maps_per_year": {str(y): days_y[y] for y in ys},
             "year_spans": {str(y): [first_y[y], last_y[y]] for y in ys}, "coastal_municipios": len(coastal),
             "pr_days_medium_or_high": {str(y): mh_pr[y] for y in ys}, "pr_days_high": {str(y): hi_pr[y] for y in ys},
             "pr_days_by_highest_risk": {str(y): {k: risk_days[y].get(k, 0) for k in RISK.values()} for y in ys},
             "left_out_km_a_day": round(sea), "latest_km": {"coast": round(sum(km_all.values())), "medium_or_high": round(sum(km_mh.values()))},
             "risk_codes": {str(k): v for k, v in RISK.items()}, "counted": "high (3); medium (2) or high (3)", "near_deg": NEAR_DEG}
    return {"as_of": last, "years": ys, "geo": {"ids": mids + ["72"], "names": names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}


def build(refresh=False, check=False):
    series = compute(refresh, offline=check)
    if check:
        old = json.loads(OUT_SERIES.read_text(encoding="utf-8")) if OUT_SERIES.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(series, ensure_ascii=False)), "built": None}:
            print(f"{OUT_SERIES.name} is not what the cache gives: run python sargassum.py")
            return 1
        print(f"{OUT_SERIES.name} matches the cache")
        return 0
    OUT_SERIES.write_text(json.dumps({"built": date.today().isoformat(), **series}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"wrote {OUT_SERIES.name}: {len(series['vars'])} variables, {OUT_SERIES.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
