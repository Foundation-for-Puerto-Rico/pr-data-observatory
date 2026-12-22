"""Beach water sampling points — site/data/beach_water.geojson.

Puerto Rico's beach monitoring program (Programa de Monitoría de Playas y Notificación Pública, begun by the
Junta de Calidad Ambiental and now at the Department of Natural and Environmental Resources, DRNA) samples
the water of bathing beaches for enterococci, the bacteria the program uses to judge the water. It reports
the results to EPA's Water Quality Exchange, and the Water Quality Portal (USGS and EPA) serves them, with no
key and no login, as organization PR_BEACH_WQX:

  https://www.waterqualitydata.us/data/Station/search?organization=PR_BEACH_WQX&mimeType=csv&zip=no
  https://www.waterqualitydata.us/data/Result/search?organization=PR_BEACH_WQX&characteristicName=Enterococcus&mimeType=csv&zip=no&dataProfile=narrowResult

One point for each sampling point that has a result in the period: the last two calendar years that the
portal holds. For each: how many results, the first and the last sample date, the last result, the highest,
and how many were above the program's Beach Action Value, 70 colonies per 100 mL
(https://www.estadisticas.pr.gov/en-us/productos/monitoria-de-playas-y-notificacion-publica).

What this file is not (docs/beach-water.md):

- It is not a notice. The program's notices are DRNA's; this file is a record of past samples. A point with
  few results above the value, or with none, is not a beach that is safe today: water changes within hours,
  above all after rain, and the newest sample here can be months old. ``vintage`` is the date of the newest
  sample in the file and every point carries its own ``last``.
- A sampling point with no result in the period is left out and counted in ``notes.left_out``; nothing is
  carried forward from older years.
- A result with no number (reported only as below or above what the laboratory can count) is counted in
  ``unquantified`` and never as below the value.

Each point also carries ``by_year``: the same counts for each calendar year since 2020 in which the point has
a result. 2020 is the first year in which every result of the source has a number; from 2008 to 2019 more
than 3,000 do not, and those years are not read. The history adds no point: a point with no result in the
period stays out, whatever it has in earlier years.

    python beach_water.py            build from the cache (downloads when missing)
    python beach_water.py --refresh  download again
    python beach_water.py --check    compare the published file with the cache; writes nothing
"""
import csv
import io
import json
import sys
from datetime import date

import facilities as fac
import housing_series as hs

ROOT = hs.OUT.parent.parent
CACHE = ROOT / "cache" / "beachwater"
OUT = hs.OUT / "beach_water.geojson"
WQP = "https://www.waterqualitydata.us/data/{what}/search"
ORG = "PR_BEACH_WQX"
PAGE = "https://www.waterqualitydata.us/"
BAV = 70          # colonies per 100 mL: the program's Beach Action Value for enterococci
BAV_URL = "https://www.estadisticas.pr.gov/en-us/productos/monitoria-de-playas-y-notificacion-publica"
YEARS_KEPT = 2    # calendar years, counted back from the year of the newest sample
HISTORY_FROM = 2020   # by_year starts here: the first year in which every result of the source has a number
EARLIER_FROM = 2008   # 'earlier' starts here: the first year of the source. Before HISTORY_FROM a result can have no number, only a laboratory limit
FLOOR = 20        # 35 sampling points had a result in 2024-2025
UNITS = {"cfu/100mL", "#/100mL", "MPN/100mL"}   # all are counts per 100 mL
log = hs.log


def fetch(what, **params):
    r = fac.get(WQP.format(what=what), params={"organization": ORG, "mimeType": "csv", "zip": "no", **params})
    text = r.content.decode("utf-8-sig", errors="replace")
    if "MonitoringLocationIdentifier" not in text.split("\n", 1)[0]:
        raise SystemExit(f"beach_water: the Water Quality Portal did not return a table for {what}")
    return text


def cached(name, get, refresh, check):
    path = CACHE / name
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    if check:
        raise FileNotFoundError(name)
    text = get()
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")
    return text


def number(s):
    """A result as a number, or None when the laboratory reported no number."""
    s = (s or "").replace(",", "").strip()
    try:
        return float(s) if s else None
    except ValueError:
        return None


def yearly(year, values):
    """One calendar year of a point. A count that is zero because nothing was counted is left out."""
    nums = [v for v in values if v is not None]
    row = {"year": year, "results": len(values), "above": sum(1 for v in nums if v > BAV)}
    if nums:
        row["highest"] = max(nums)
    else:
        del row["above"]      # no result of the year has a number: how many were above is not known
    if len(nums) < len(values):
        row["unquantified"] = len(values) - len(nums)
    return row


def earlier_year(year, items):
    """One calendar year before HISTORY_FROM at a point. items: (number or None, condition, limit or None).

    A result with a number is counted as in the later years. A result with no number is read from the laboratory's limit, and only when
    the limit settles it: 'below' a limit that is not over the action value is not above it, and 'above' a limit that is not under the
    action value is above it. Anything else is 'untold' and is counted on neither side."""
    nums = [v for v, _, _ in items if v is not None]
    below = sum(1 for v, c, lim in items if v is None and c == BELOW and lim is not None and lim <= BAV)
    over = sum(1 for v, c, lim in items if v is None and c == ABOVE and lim is not None and lim >= BAV)
    untold = len(items) - len(nums) - below - over
    row = {"year": year, "results": len(items), "above": sum(1 for v in nums if v > BAV) + over}
    if nums:
        row["highest"] = max(nums)
    if below:
        row["below_limit"] = below
    if over:
        row["above_limit"] = over       # counted in 'above'; each was higher than the laboratory could count, so 'highest' is not the highest
    if untold:
        row["untold"] = untold
    return row


BELOW, ABOVE = "Present Below Quantification Limit", "Present Above Quantification Limit"


def earlier(before, keep):
    """{sampling point: [a row for each year from EARLIER_FROM to the year before HISTORY_FROM]} for the points in keep, from the fuller
    profile of the portal (resultPhysChem), which gives the laboratory's limit of a result that has no number."""
    by = {}
    for r in csv.DictReader(io.StringIO(before)):
        k = r["MonitoringLocationIdentifier"]
        if r["CharacteristicName"] != "Enterococcus" or not r["ActivityStartDate"] or k not in keep:
            continue
        year = int(r["ActivityStartDate"][:4])
        if not EARLIER_FROM <= year < HISTORY_FROM:
            continue
        v, lim = number(r["ResultMeasureValue"]), number(r["DetectionQuantitationLimitMeasure/MeasureValue"])
        for n, unit in ((v, r["ResultMeasure/MeasureUnitCode"]), (lim, r["DetectionQuantitationLimitMeasure/MeasureUnitCode"])):
            if n is not None and unit not in UNITS:
                raise SystemExit(f"beach_water: a result or a limit before {HISTORY_FROM} in a unit the build does not know: {unit!r}")
        by.setdefault(k, {}).setdefault(year, []).append((v, r["ResultDetectionConditionText"], lim))
    return {k: [earlier_year(y, items) for y, items in sorted(ys.items())] for k, ys in by.items()}


def earlier_notes(points):
    """The earlier years of the points of the file, added up, with the years that have no result at all."""
    years = {}
    for x in points:
        for r in x.get("earlier") or []:
            t = years.setdefault(r["year"], {"year": r["year"], "points": 0, "results": 0, "above": 0})
            t["points"] += 1
            for f in ("results", "above", "below_limit", "above_limit", "untold"):
                if r.get(f):
                    t[f] = t.get(f, 0) + r[f]
    have = sorted(years)
    return {"from": EARLIER_FROM, "to": HISTORY_FROM - 1, "years": [years[y] for y in have],
            "no_result_in": [y for y in range(EARLIER_FROM, HISTORY_FROM) if y not in years],
            "note": "Counts of the points in this file only. Before 2020 the laboratory reported some results with no number, only as below or above what it could count. "
                    "'below_limit' counts those below a limit of 70 or less: they were not above 70. 'above_limit' counts those above a limit of 70 or more: they are in 'above'. "
                    "'untold' counts the results the limit does not settle; they are on neither side. 70 is the program's value today; this file does not say what value the program used in each year. "
                    "The ceiling of what the laboratory could count changed (240 in some years, 24,196 in others), so do not compare 'highest' across these years."}


def compute(stations, results, M, before=None):
    st = {r["MonitoringLocationIdentifier"]: r for r in csv.DictReader(io.StringIO(stations))}
    rows = [r for r in csv.DictReader(io.StringIO(results)) if r["CharacteristicName"] == "Enterococcus" and r["ActivityStartDate"]]
    if not rows:
        raise SystemExit("beach_water: no enterococci results")
    newest = max(r["ActivityStartDate"] for r in rows)
    first_year = int(newest[:4]) - YEARS_KEPT + 1
    start = f"{first_year}-01-01"
    by, older, hist = {}, set(), {}
    for r in rows:
        k = r["MonitoringLocationIdentifier"]
        day, year = r["ActivityStartDate"], int(r["ActivityStartDate"][:4])
        if day < start and year < HISTORY_FROM:
            older.add(k)
            continue
        unit = r["ResultMeasure/MeasureUnitCode"]
        v = number(r["ResultMeasureValue"])
        if v is not None and unit not in UNITS:
            raise SystemExit(f"beach_water: a result in a unit the build does not know: {unit!r}")
        if year >= HISTORY_FROM:
            hist.setdefault(k, {}).setdefault(year, []).append(v)
        if day < start:
            older.add(k)
            continue
        by.setdefault(k, []).append((day, v))
    feats, left_out = [], sorted(older - set(by))
    for k, rs in by.items():
        s = st.get(k)
        if s is None:
            raise SystemExit(f"beach_water: results for a sampling point that is not in the list of points: {k}")
        lon, lat = float(s["LongitudeMeasure"]), float(s["LatitudeMeasure"])
        geoid = M.at(lon, lat)
        if geoid is None:
            raise SystemExit(f"beach_water: {k} is in no municipio")
        if s["CountyCode"] and "72" + s["CountyCode"] != geoid:
            log(f"beach_water: {k} is in {geoid} by its point and in 72{s['CountyCode']} by the source's code; the point is used")
        rs.sort()
        vals = [v for _, v in rs if v is not None]
        last_day = rs[-1][0]
        last_vals = [v for d, v in rs if d == last_day and v is not None]
        name = " ".join(s["MonitoringLocationName"].split())
        feats.append(fac.feature(lon, lat, name, "Beach water sampling point", geoid, M, wqp=k, results=len(rs), first=rs[0][0], last=last_day,
                                 last_value=max(last_vals) if last_vals else None, highest=max(vals) if vals else None,
                                 above=sum(1 for v in vals if v > BAV), unquantified=len(rs) - len(vals) or None,
                                 by_year=[yearly(y, vs) for y, vs in sorted(hist.get(k, {}).items())] or None))
    feats.sort(key=lambda f: f["properties"]["wqp"])
    p = [f["properties"] for f in feats]
    if before is not None:
        old = earlier(before, {x["wqp"] for x in p})
        for x in p:
            if old.get(x["wqp"]):
                x["earlier"] = old[x["wqp"]]
    notes = {"points": len(p), "municipios": len({x["geoid"] for x in p}), "results": sum(x["results"] for x in p), "above": sum(x["above"] for x in p),
             "period": [start, newest], "years": sorted({int(start[:4]), int(newest[:4])}), "action_value": BAV, "action_value_unit": "colonies per 100 mL", "action_value_source": BAV_URL,
             "left_out": left_out, "history": history(p), **({"earlier": earlier_notes(p)} if before is not None else {}),
             "not_a_notice": "A record of past samples, not a notice about the water today. The newest sample is of the date in 'vintage'."}
    return feats, notes, newest


def history(points):
    """The yearly counts of the points of the file, added up. Not the island: only the points sampled in the period."""
    years = {}
    for x in points:
        for r in x.get("by_year") or []:
            t = years.setdefault(r["year"], {"year": r["year"], "points": 0, "results": 0, "above": None})
            t["points"] += 1
            t["results"] += r["results"]
            if r.get("above") is not None:   # a point's year with no numeric result has no "above": it is unknown, not 0 (review of PR 344)
                t["above"] = (t["above"] or 0) + r["above"]
            if r.get("unquantified"):
                t["unquantified"] = t.get("unquantified", 0) + r["unquantified"]
    return {"from": HISTORY_FROM, "years": [years[y] for y in sorted(years)],
            "note": "Counts of the points in this file only. A year with fewer results was sampled less. Fewer results above 70 in such a year do not show that the water was cleaner. A year with no numeric result has no count above 70 (null), not 0."}


def build(refresh=False, check=False):
    try:
        stations = cached("stations.csv", lambda: fetch("Station"), refresh, check)
        results = cached("enterococcus.csv", lambda: fetch("Result", characteristicName="Enterococcus", dataProfile="narrowResult"), refresh, check)
        before = cached("before2020.csv", lambda: fetch("Result", characteristicName="Enterococcus", dataProfile="resultPhysChem", startDateHi=f"12-31-{HISTORY_FROM - 1}"), refresh, check)
    except FileNotFoundError as e:
        log(f"beach_water --check: {e} is not in the cache")
        return 1
    feats, notes, newest = compute(stations, results, fac.Munis(), before)
    if len(feats) < FLOOR:
        raise SystemExit(f"beach_water: only {len(feats)} sampling points with a result (at least {FLOOR} expected); not written")
    body = {"type": "FeatureCollection", "source": "wqp_pr_beach", "vintage": newest, "as_of": newest, "notes": notes, "features": feats}
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(body, ensure_ascii=False)), "built": None}
        log(f"{OUT.name} {'is' if same else 'is NOT'} what the cache gives")
        return 0 if same else 1
    OUT.write_text(json.dumps({**body, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"wrote {OUT.name}: {notes['points']} sampling points in {notes['municipios']} municipios, {notes['results']:,} results from {notes['period'][0]} to {notes['period'][1]}, "
        f"{notes['above']} above {BAV}; left out {len(notes['left_out'])}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
