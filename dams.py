"""Dams of Puerto Rico for the PR Data Observatory, from the US Army Corps of Engineers' National Inventory of Dams (NID).

    python dams.py            # read the NID if cache/dams/ is empty, then build site/data/dams.geojson
    python dams.py --refresh  # read the NID again
    python dams.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): the NID's national CSV, https://nid.sec.usace.army.mil/api/nation/csv (about 70 MB; its first
line gives the date the inventory was last updated). The build keeps the rows whose State is Puerto Rico (36 on 2026-12-10).

Writes site/data/dams.geojson, one point per dam: name, nid (NID ID), municipio (the municipio whose 2020 Census outline holds the point) and geoid (its
5-digit Census code), river, year
(completed), h (NID height, feet), s (NID storage, acre-feet), purpose (primary) and purposes, owner (the primary owner type, not the owner's name), c (condition
assessment: S satisfactory, F fair, P poor, U unsatisfactory, N not rated), cd (date of that assessment), insp (last inspection), eap (an Emergency Action
Plan: Yes, No or blank), hz (hazard potential: High, Significant, Low, Undetermined).

Hazard potential is what a failure would cost, not how likely it is: a High dam is one whose failure would probably cost lives. The condition assessment is
the state or federal agency's rating of the dam's safety at its last assessment. Owner names are left out (a few dams are privately owned).
docs/dams.md has the details.
"""
import codecs
import csv
import io
import json
import re
import sys
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "dams"
OUT = hs.OUT
OUT_LAYER = OUT / "dams.geojson"
log = hs.log

CSV_URL = "https://nid.sec.usace.army.mil/api/nation/csv"
LANDING = "https://nid.sec.usace.army.mil/"
FLOOR = 30   # fewer Puerto Rico dams than this means the file changed: stop
CONDITION = {"Satisfactory": "S", "Fair": "F", "Poor": "P", "Unsatisfactory": "U", "Not Rated": "N", "": "N"}


def _mixed(err):
    """A decoding fallback: a byte that is not UTF-8 is read as Windows-1252 (the NID file mixes the two)."""
    return err.object[err.start:err.end].decode("cp1252", errors="replace"), err.end


codecs.register_error("nid_mixed", _mixed)


def fetch(refresh=False):
    """{'updated': the NID's last update, 'read': date read, 'rows': the Puerto Rico rows}, cached in cache/dams/nid_pr.json."""
    p = CACHE / "nid_pr.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    log("  NID national CSV ...")
    r = requests.get(CSV_URL, timeout=900)
    r.raise_for_status()
    text = r.content.decode("utf-8", errors="nid_mixed").lstrip("﻿")   # UTF-8, with some Windows-1252 bytes (accents) inside
    first, rest = text.split("\n", 1)
    if not first.startswith("Data Last Updated"):
        raise SystemExit(f"dams: the NID file does not start with its update date: {first[:80]!r}")
    y, m, d = first.split(",", 1)[1].strip().split("-")
    rows = [x for x in csv.DictReader(io.StringIO(rest)) if x.get("State") == "Puerto Rico"]
    out = {"updated": f"{int(y):04d}-{int(m):02d}-{int(d):02d}", "read": date.today().isoformat(), "url": CSV_URL, "rows": rows}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def mdy(s):
    """'09/03/2020' -> '2020-09-03'; '' -> ''."""
    s = (s or "").strip()
    if not s:
        return ""
    m, d, y = s.split("/")
    return f"{y}-{int(m):02d}-{int(d):02d}"


def tidy(s):
    """A name as the NID writes it, without its non-breaking spaces and the stray characters left around some of them."""
    s = re.sub("[âÂ]+ ", " ", s or "")   # the remains of a broken UTF-8 sequence before a non-breaking space ('Ana Mariaâ Ii')
    s = s.replace(" ", " ").replace("�", "")
    s = re.sub(r"\b(?:Ii|Iii|Iv|Vi|Vii|Viii|Ix)\b", lambda m: m.group(0).upper(), s)   # the NID's title case writes 'Comerio Ii Dam': Roman numerals stay upper case
    return " ".join(s.split())


def num(s):
    s = (s or "").replace(",", "").strip()
    if not s:
        return None
    v = float(s)
    return int(v) if v == int(v) else v


def assemble(nid):
    rows = nid["rows"]
    if len(rows) < FLOOR:
        raise SystemExit(f"dams: only {len(rows)} Puerto Rico dams in the NID file: the file changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}   # the 5-digit Census code (data standard: places)
    tree = STRtree([g for _, g in mun])
    feats, county_differs, unknown_condition = [], 0, set()
    for x in sorted(rows, key=lambda r: r["NID ID"]):
        lon, lat = float(x["Longitude"]), float(x["Latitude"])
        pt = Point(lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:   # a point just off the generalized coast: the nearest outline
            hit = [mun[int(tree.nearest(pt))][0]]
        muni = hit[0]
        if hs.norm(muni) != hs.norm(tidy(x.get("County"))):
            county_differs += 1
        cond = (x.get("Condition Assessment") or "").strip()
        if cond not in CONDITION:
            unknown_condition.add(cond)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                      "properties": {"name": tidy(x["Dam Name"]), "nid": x["NID ID"], "municipio": muni, "geoid": geoid[muni], "river": tidy(x.get("River or Stream Name")),
                                     "year": num(x.get("Year Completed")), "h": num(x.get("NID Height (Ft)")), "s": num(x.get("NID Storage (Acre-Ft)")),
                                     "purpose": x.get("Primary Purpose") or "", "purposes": x.get("Purposes") or "", "owner": x.get("Primary Owner Type") or "",
                                     "c": CONDITION.get(cond, "N"), "cd": mdy(x.get("Condition Assessment Date")), "insp": mdy(x.get("Last Inspection Date")),
                                     "eap": x.get("EAP Prepared") or "", "hz": x.get("Hazard Potential Classification") or ""}})
    if unknown_condition:
        raise SystemExit(f"dams: condition assessments the build does not know: {sorted(unknown_condition)}")
    cnt = lambda k, v: sum(1 for f in feats if f["properties"][k] == v)
    notes = {"dams": len(feats), "nid_updated": nid["updated"], "read": nid["read"],
             "high_hazard": cnt("hz", "High"), "significant_hazard": cnt("hz", "Significant"), "low_hazard": cnt("hz", "Low"),
             "satisfactory": cnt("c", "S"), "fair": cnt("c", "F"), "poor": cnt("c", "P"), "unsatisfactory": cnt("c", "U"), "not_rated": cnt("c", "N"),
             "with_eap": cnt("eap", "Yes"), "municipio_differs_from_nid_county": county_differs,
             "source": "dams.py: US Army Corps of Engineers, National Inventory of Dams (national CSV), Puerto Rico rows"}
    return {"type": "FeatureCollection", "vintage": nid["updated"], "as_of": nid["updated"], "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "nid_pr.json").exists():
        print("dams: nothing cached in cache/dams/: run python dams.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"dams: {n['dams']} dams (NID updated {n['nid_updated']}): {n['high_hazard']} high hazard potential; condition {n['satisfactory']} satisfactory, "
        f"{n['fair']} fair, {n['poor']} poor, {n['unsatisfactory']} unsatisfactory, {n['not_rated']} not rated")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python dams.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({"built": date.today().isoformat(), **layer}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
