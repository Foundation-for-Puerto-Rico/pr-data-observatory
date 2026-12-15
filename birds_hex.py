"""Birds by hexagon of 1 km² for the 2D map: what birdwatchers report, 2021-2025, from the eBird Observation Dataset through GBIF (CC BY 4.0).
HANDOFF decision 130, step 2; docs/birds.md.

    python birds_hex.py --refresh   # read every eBird record of the five years from GBIF's occurrence search (about 3,400 pages of 300; partitioned by
                                    # year and month, each under GBIF's offset limit of 100,000), keep five fields of each, cache them, then build
    python birds_hex.py             # build site/data/birds_hex.geojson from the cache (no network)
    python birds_hex.py --check     # the privacy rule on the published file; with the cache, also rebuild and compare (exit 1 on a problem)

What each hexagon holds: sp, the species reported there (named to species, the listed species left out); cl, the checklists that reported at least one bird
there; and sites, how many eBird locations they come from, kept only as the class of the rule below ("3-4", "5-9", "10+"), never the codes.

The privacy rule (the proposal's "Especies sensibles: la regla"):
  1. A hexagon is published only when its records come from at least three different eBird locations. An eBird location can be a home's yard; with three or
     more, no one location can be read off the hexagon.
  2. A species the Endangered Species Act lists in Puerto Rico (birds.py's sensitive list, from USFWS ECOS) is never counted in a hexagon: not in sp, not in
     any field. Its checklists still count in cl, since a checklist says nothing about which birds it holds.
  3. No point, eBird location, checklist id or observer is published. birds_privacy_problems() fails the file on any of them.
The cells are the observatory's grid (hexgrid.py, the same projection and ids as site/js/core/hexbin.js): every cell is 1 km², so a count per cell is a
count per km².
"""

import gzip
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import birds
import hexgrid
import header

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "birds_hex.geojson"
CACHE = birds.CACHE / "points"
MIN_SITES = 3
PAGE = 300
FIELDS = ("speciesKey", "decimalLatitude", "decimalLongitude", "locality", "eventID")
SITE_CLASSES = ((10, "10+"), (5, "5-9"), (3, "3-4"))
log = birds.log


def years_of(doc=None):
    """The five years of birds.json (step 1), so the map and the page show the same period."""
    doc = doc or json.loads((DATA / "birds.json").read_text(encoding="utf-8"))
    y0, y1 = doc["period"]
    return list(range(y0, y1 + 1))


def fetch(url, tries=6):
    """One page, compressed (a page of 300 eBird records is about 1.5 MB as JSON, about a tenth gzipped), with a short timeout: GBIF sometimes leaves a
    connection trickling, and a fresh request is faster than waiting on it."""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={**birds.UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return json.loads(gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw)
        except Exception as e:
            if k == tries - 1:
                raise
            log(f"  retry {k + 1} ({type(e).__name__}): {url[-60:]}")
            time.sleep(2 * (k + 1))


def month_file(y, m):
    return CACHE / f"{y}-{m:02d}.json.gz"


def pull_month(y, m):
    """Every eBird record of one month: [speciesKey or 0, lat, lon, location code, checklist code]. The codes stay in the cache, never in site/data."""
    f = month_file(y, m)
    if f.exists():
        return y, m, len(json.loads(gzip.decompress(f.read_bytes())))
    rows, off = [], 0
    while True:
        q = [("datasetKey", birds.EBIRD), ("country", "PR"), ("occurrenceStatus", "PRESENT"), ("hasCoordinate", "true"),
             ("year", y), ("month", m), ("limit", PAGE), ("offset", off)]
        d = fetch(f"{birds.API}/occurrence/search?" + urllib.parse.urlencode(q))
        for r in d["results"]:
            rows.append([r.get("speciesKey") or 0, r.get("decimalLatitude"), r.get("decimalLongitude"), r.get("locality") or "", r.get("eventID") or ""])
        off += PAGE
        if off % 6000 == 0:
            log(f"    {y}-{m:02d}: {off:,} of {d['count']:,}")
        if d.get("endOfRecords") or not d["results"]:
            break
        if off >= 100000:
            raise SystemExit(f"birds_hex: {y}-{m:02d} has more than 100,000 records; split the month before going on")
    if len(rows) != d["count"]:
        log(f"  {y}-{m:02d}: read {len(rows)} of {d['count']} (GBIF's count moved while paging)")
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode()))
    tmp.replace(f)
    return y, m, len(rows)


def refresh(years):
    jobs = [(y, m) for y in years for m in range(1, 13)]
    with ThreadPoolExecutor(4) as ex:
        for fut in as_completed([ex.submit(pull_month, y, m) for y, m in jobs]):
            y, m, n = fut.result()
            log(f"  {y}-{m:02d}: {n:,} records")


def sensitive_keys():
    doc = json.loads((DATA / "birds.json").read_text(encoding="utf-8"))
    return {int(t["key"]) for t in doc["sensitive"]["taxa"] if t.get("key")}


def assemble(years=None):
    years = years or years_of()
    skip = sensitive_keys()
    s = hexgrid.size()
    sp, cl, sites = defaultdict(set), defaultdict(set), defaultdict(set)
    n_rec = n_skip = 0
    for y in years:
        for m in range(1, 13):
            f = month_file(y, m)
            if not f.exists():
                raise SystemExit(f"birds_hex: no cache for {y}-{m:02d}; run python birds_hex.py --refresh")
            rows = json.loads(gzip.decompress(f.read_bytes()))
            lat = [r[1] for r in rows]
            lng = [r[2] for r in rows]
            q, r = hexgrid.ids_of(lat, lng, s)
            for row, qq, rr in zip(rows, q.tolist(), r.tolist()):
                cid = f"{qq},{rr}"
                n_rec += 1
                sites[cid].add(row[3])
                cl[cid].add(row[4])
                if row[0] in skip:
                    n_skip += 1
                elif row[0]:
                    sp[cid].add(row[0])
    feats, kept_cl, all_cl = [], 0, set()
    for cid in sites:
        all_cl |= cl[cid]
    published = [c for c in sites if len(sites[c]) >= MIN_SITES]
    pub_cl = set()
    for cid in sorted(published, key=lambda c: tuple(int(v) for v in c.split(","))):
        qq, rr = (int(v) for v in cid.split(","))
        ring = [list(c) for c in hexgrid.corners(qq, rr, s)]   # closed, to 5 decimals, as hexgrid.py writes the grid
        n = len(sites[cid])
        cls = next(lbl for lo, lbl in SITE_CLASSES if n >= lo)
        pub_cl |= cl[cid]
        feats.append({"type": "Feature", "properties": {"id": cid, "sp": len(sp[cid]), "cl": len(cl[cid]), "sites": cls},
                      "geometry": {"type": "Polygon", "coordinates": [ring]}})
    notes = {"years": [years[0], years[-1]], "km2": 1.0, "min_sites": MIN_SITES, "records": n_rec, "cells_with_records": len(sites),
             "cells": len(feats), "checklists": len(all_cl), "checklists_in_cells": len(pub_cl),
             "species": len(set().union(*sp.values())) if sp else 0, "listed_records_left_out": n_skip, "edition": birds_edition()}
    return {"type": "FeatureCollection", "as_of": date.today().isoformat(), "notes": notes, "features": feats}


def birds_edition():
    return json.loads((DATA / "birds.json").read_text(encoding="utf-8"))["edition"]["published"]


POINT_KEYS = {"lat", "lon", "lng", "latitude", "longitude", "coordinates_point", "locality", "location", "locationid", "eventid", "checklist", "checklists_ids",
              "recordedby", "observer", "observers", "sites_n", "species_list", "species_keys", "keys"}


def privacy_problems(doc):
    """The rule of the module docstring, on the published file. A list of problems (empty when the file keeps it)."""
    out = []
    feats = doc.get("features") or []
    if not feats:
        out.append("no hexagons")
    s = hexgrid.size()
    for f in feats:
        p = f.get("properties") or {}
        extra = set(p) - {"id", "sp", "cl", "sites"}
        if extra:
            out.append(f"hexagon {p.get('id')}: fields beyond id, sp, cl and sites: {sorted(extra)}")
        if p.get("sites") not in {lbl for _, lbl in SITE_CLASSES}:
            out.append(f"hexagon {p.get('id')}: sites is {p.get('sites')!r}, not a class of three or more eBird locations")
        for k in ("sp", "cl"):
            if not isinstance(p.get(k), int) or p.get(k) < 0:
                out.append(f"hexagon {p.get('id')}: {k} is not a whole count")
        g = f.get("geometry") or {}
        if g.get("type") != "Polygon":
            out.append(f"hexagon {p.get('id')}: geometry is {g.get('type')}, not a hexagon")
            continue
        ring = g["coordinates"][0]
        try:
            qq, rr = (int(v) for v in str(p.get("id")).split(","))
            want = [list(c) for c in hexgrid.corners(qq, rr, s)]
        except ValueError:
            out.append(f"hexagon {p.get('id')!r}: not a grid id")
            continue
        if len(ring) != len(want) or any(abs(a[0] - b[0]) > 1e-5 or abs(a[1] - b[1]) > 1e-5 for a, b in zip(ring, want)):
            out.append(f"hexagon {p.get('id')}: its outline is not the grid cell's (a shape could carry a point)")
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if k.lower() in POINT_KEYS:
                    out.append(f"{path}.{k}: a point, location, checklist or observer field")
                if path != "" or k != "features":
                    walk(v, f"{path}.{k}")
        elif isinstance(o, list) and path.endswith("coordinates") is False:
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, str) and birds.EBIRD_IDS.match(o):
            out.append(f"{path}: {o!r} looks like an eBird location, checklist or observer code")
    walk({k: v for k, v in doc.items() if k != "features"}, "")
    for f in feats:
        walk(f.get("properties") or {}, f"hexagon {(f.get('properties') or {}).get('id')}")
    return out


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh(years_of())
    if check:
        doc = json.loads(OUT.read_text(encoding="utf-8"))
        probs = privacy_problems(doc)
        for p in probs:
            log(f"birds_hex: {p}")
        if not probs and all(month_file(y, m).exists() for y in years_of() for m in range(1, 13)):
            new = assemble()
            new["as_of"] = doc["as_of"]
            if not header.same_text(OUT.read_text(encoding="utf-8"), dump(new)):
                probs.append("site/data/birds_hex.geojson is not what the cache gives; run python birds_hex.py")
                log("birds_hex: the published file differs from a rebuild")
        log("birds_hex: " + ("problems" if probs else "the privacy rule holds"))
        return 1 if probs else 0
    if not all(month_file(y, m).exists() for y in years_of() for m in range(1, 13)):
        log("birds_hex: no cache of eBird records; keeping birds_hex.geojson (python birds_hex.py --refresh reads it)")
        return 0
    doc = assemble()
    probs = privacy_problems(doc)
    if probs:
        for p in probs:
            log(f"birds_hex: {p}")
        raise SystemExit("birds_hex: the file breaks the privacy rule; nothing written")
    if OUT.exists():
        old = json.loads(OUT.read_text(encoding="utf-8"))
        if {k: v for k, v in header.bare(old, like=doc).items() if k != "as_of"} == {k: v for k, v in doc.items() if k != "as_of"}:
            log("birds_hex.geojson is current")
            return 0
    OUT.write_text(dump(doc), encoding="utf-8", newline="\n")
    n = doc["notes"]
    log(f"birds_hex: {n['cells']:,} of {n['cells_with_records']:,} hexagons published (at least {MIN_SITES} eBird locations); "
        f"{n['checklists_in_cells']:,} of {n['checklists']:,} checklists; {n['species']} species; {n['listed_records_left_out']:,} records of listed species left out")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    return build(do_refresh="--refresh" in argv, check="--check" in argv)


if __name__ == "__main__":
    sys.exit(main())
