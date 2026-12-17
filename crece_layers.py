"""CRECE test results by municipio as a map layer for the PR Data Observatory: the share of public school students at the level 'proficient'
or above in each of the four subjects, joined to the municipios' outlines so that a switch of the "Map layers" list can shade them
(HANDOFF decision 136, item D6 as read on 2026-12-17; docs/crece-layer.md).

    python crece_layers.py            # build site/data/crece_munis.geojson from the files already in site/data
    python crece_layers.py --check    # rebuild and exit 1 when the published file is not what the inputs give (no network, nothing written)

No download: every input is one of the observatory's own files.
  - site/data/economy_series.json (economy_series.py --crece, from crece_results.py): crece_spanish_pct, crece_math_pct, crece_english_pct and
    crece_science_pct, the Department of Education's Perfil Escolar shares by municipio and for Puerto Rico.
  - site/data/municipios.geojson: the municipios' outlines (for drawing only).

Writes site/data/crece_munis.geojson, one polygon per municipio: g (GEOID), m (municipio) and, for each subject of SUBJECTS, the percent of
students at proficient or above, to one decimal (sp Spanish, ma math, en English, sc science). Only the newest school year the series holds
for CRECE is drawn (on 2026-12-17, 2024-25, stored as 2025). The notes give, for each subject, the share for Puerto Rico and how many
municipios are above it.
"""
import json
import sys
from datetime import date

import header
import housing_series as hs

OUT = hs.OUT
OUT_LAYER = OUT / "crece_munis.geojson"
log = hs.log
SUBJECTS = {"sp": "crece_spanish_pct", "ma": "crece_math_pct", "en": "crece_english_pct", "sc": "crece_science_pct"}
FLOOR = 78
ISLAND = "72"


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def ring(r):
    out = []
    for x, y in r:
        p = [round(x, 4), round(y, 4)]
        if not out or out[-1] != p:
            out.append(p)
    return out


def geom(g):
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    polys = [[rr for rr in (ring(r) for r in p) if len(rr) >= 4] for p in polys]
    polys = [p for p in polys if p]
    return {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}


def shares(econ):
    """(year, {field: [percent by place, in the order of econ['geo']['ids']]}) for the newest year all four subjects have."""
    vs = {v["key"]: v for v in econ["vars"]}
    missing = [k for k in SUBJECTS.values() if k not in vs]
    if missing:
        raise SystemExit(f"crece_layers: economy_series.json has no {', '.join(missing)}: run python economy_series.py --crece")
    years = set.intersection(*(set(vs[k]["years"]) for k in SUBJECTS.values()))
    if not years:
        raise SystemExit("crece_layers: the four CRECE subjects share no year")
    y = max(years, key=int)
    return int(y), {f: vs[k]["years"][y] for f, k in SUBJECTS.items()}


def assemble(econ=None, outlines=None):
    econ = econ or load("economy_series.json")
    outlines_given = outlines is not None
    outlines = outlines or load("municipios.geojson")
    ids = econ["geo"]["ids"]
    if ISLAND not in ids:
        raise SystemExit("crece_layers: economy_series.json has no row for Puerto Rico")
    year, s = shares(econ)
    shape = {f["properties"]["GEOID"]: f for f in outlines["features"]}
    feats = []
    for i, g in enumerate(ids):
        if g == ISLAND:
            continue
        if g not in shape:
            raise SystemExit(f"crece_layers: municipio {g} has no outline")
        p = {"g": g, "m": shape[g]["properties"]["municipality"]}
        for f in SUBJECTS:
            v = s[f][i]
            p[f] = None if v is None else round(float(v), 1)
        feats.append({"type": "Feature", "geometry": geom(shape[g]["geometry"]), "properties": p})
    if len(feats) < (1 if outlines_given else FLOOR):
        raise SystemExit(f"crece_layers: only {len(feats)} municipios")
    feats.sort(key=lambda f: f["properties"]["g"])
    isl = {f: s[f][ids.index(ISLAND)] for f in SUBJECTS}
    notes = {"municipios": len(feats), "school_year": f"{year - 1}-{str(year)[2:]}", "year_stored_as": year,
             "island_pct": isl,
             "with_value": {f: sum(1 for x in feats if x["properties"][f] is not None) for f in SUBJECTS},
             "above_island": {f: sum(1 for x in feats if x["properties"][f] is not None and isl[f] is not None and x["properties"][f] > isl[f]) for f in SUBJECTS},
             "input_built": {"economy_series.json": econ.get("built")},
             "source": "crece_layers.py: economy_series.json (Departamento de Educación de Puerto Rico, Perfil Escolar, Pruebas estandarizadas, CRECE); "
                       "outlines of municipios.geojson"}
    return {"type": "FeatureCollection", "vintage": str(year), "as_of": str(year), "notes": notes, "features": feats}


def build(check=False):
    layer = assemble()
    n = layer["notes"]
    log(f"crece_layers: {n['municipios']} municipios, school year {n['school_year']}; Puerto Rico "
        + ", ".join(f"{k} {v}%" for k, v in n["island_pct"].items()))
    fresh = {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}
    old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
    same = old is not None and {**header.bare(old), "built": None} == fresh
    if check:
        if not same:
            print(f"{OUT_LAYER.name} is not what the inputs give: run python crece_layers.py")
            return 1
        print(f"{OUT_LAYER.name} matches its inputs")
        return 0
    layer["built"] = old["built"] if same and old.get("built") else date.today().isoformat()
    OUT_LAYER.write_text(json.dumps(layer, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv))
