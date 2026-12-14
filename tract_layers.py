"""Census tracts as a map layer for the PR Data Observatory: measures the observatory already publishes by tract, joined to the tracts' outlines so that a
switch of the "Map layers" list can shade them (HANDOFF decision 136, items H2 and the ones that follow it).

    python tract_layers.py            # build site/data/tract_layers.geojson from the files already in site/data
    python tract_layers.py --check    # rebuild and exit 1 when the published file is not what the inputs give (no network, nothing written)

No download: both inputs are the observatory's own files.
  - site/data/acs_tract.json (acs_small.py): the American Community Survey 5-year estimates by 2020 census tract, with their margins of error (90%).
  - site/data/geo/tracts.geojson (geo.py): the display outlines of the 2020 census tracts (Census cartographic boundary file; for drawing only).

Writes site/data/tract_layers.geojson, one polygon per tract with land: g (GEOID), m (municipio), hh (households), and for each measure of MEASURES its value
in the newest window, its margin of error (<name>_m) and 1 in <name>_u when the value is less reliable by the observatory's rule (reliability.js: a margin
above 30% of the estimate, or an estimate of zero with any margin). A tract with no households has no values. docs/tract-layers.md has the details.

Overcrowded homes (overcrowded_pct) are left out on purpose: in 2020-2024 the value is less reliable in every one of the 920 tracts that have one.

To give another published tract measure a switch: add it to MEASURES, run this file, and add the switch (docs/layers.md, "Adding a layer").
"""
import json
import sys
from datetime import date
from pathlib import Path

import housing_series as hs

ROOT = Path(__file__).resolve().parent
OUT = hs.OUT
OUT_LAYER = OUT / "tract_layers.geojson"
log = hs.log

# property name in the layer -> (key in acs_tract.json, decimals)
MEASURES = {
    "hs": ("avg_household_size", 2),     # persons per household (ACS B25010)
    "la": ("acs_living_alone_pct", 1),   # households of one person, % of households
}
UNRELIABLE = 0.30   # a margin of error above this share of the estimate: "less reliable" (site/js/core/reliability.js)
FLOOR = 900         # fewer tracts with an outline than this means an input changed: stop


def assemble():
    acs = json.loads((OUT / "acs_tract.json").read_text(encoding="utf-8"))
    if acs.get("level") != "tract":
        raise SystemExit("tract_layers: acs_tract.json is not the tract file")
    window = str(max(acs["windows"]))
    label = acs["notes"]["windows"][acs["windows"].index(int(window))]
    geo = acs["geo"]["ids"]
    var = {v["key"]: v for v in acs["vars"]}
    for key, _ in list(MEASURES.values()) + [("households", 0)]:
        if key not in var or window not in var[key]["years"]:
            raise SystemExit(f"tract_layers: acs_tract.json has no {key} for {window}")
    row = {g: i for i, g in enumerate(geo)}
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    muni = {f["properties"]["GEOID"]: f["properties"]["municipality"] for f in mfc["features"]}
    tfc = json.loads((OUT / "geo" / "tracts.geojson").read_text(encoding="utf-8"))
    out, no_row = [], []
    for f in sorted(tfc["features"], key=lambda f: f["properties"]["GEOID"]):
        g = f["properties"]["GEOID"]
        if g not in row or g[:5] not in muni:
            no_row.append(g)
            continue
        i = row[g]
        p = {"g": g, "m": muni[g[:5]], "hh": var["households"]["years"][window][i]}
        for name, (key, dec) in MEASURES.items():
            v, m = var[key]["years"][window][i], (var[key].get("moe") or {}).get(window, [None] * len(geo))[i]
            p[name] = None if v is None else round(v, dec)
            p[name + "_m"] = None if v is None or m is None else round(m, dec)
            if v is not None and m is not None and m > 0 and (v == 0 or m / abs(v) > UNRELIABLE):   # reliability.js isUnreliable: an estimate of zero with any margin counts
                p[name + "_u"] = 1
        out.append({"type": "Feature", "geometry": f["geometry"], "properties": p})
    if no_row:
        raise SystemExit(f"tract_layers: {len(no_row)} outlines with no row in acs_tract.json or no municipio: {no_row[:5]}")
    if len(out) < FLOOR:
        raise SystemExit(f"tract_layers: only {len(out)} tracts with an outline: an input changed")
    notes = {"tracts": len(out), "window": label, "acs_built": acs.get("built"),
             "with_value": {n: sum(1 for f in out if f["properties"][n] is not None) for n in MEASURES},
             "less_reliable": {n: sum(1 for f in out if f["properties"].get(n + "_u")) for n in MEASURES},
             "unreliable_above": UNRELIABLE,
             "source": "tract_layers.py: US Census Bureau, American Community Survey 5-year estimates by 2020 census tract (acs_tract.json, acs_small.py); "
                       "outlines of the 2020 census tracts (Census cartographic boundary file, geo/tracts.geojson)"}
    return {"type": "FeatureCollection", "vintage": label[-4:], "as_of": label[-4:],   # a window is labeled by its last year (docs/data-standards.md); notes.window has both years
            "notes": notes, "features": out}


def build(check=False):
    layer = assemble()
    n = layer["notes"]
    log(f"tract_layers: {n['tracts']} tracts, ACS {n['window']}; with a value {n['with_value']}; less reliable {n['less_reliable']}")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the inputs give: run python tract_layers.py")
            return 1
        print(f"{OUT_LAYER.name} matches its inputs")
        return 0
    OUT_LAYER.write_text(json.dumps({"built": date.today().isoformat(), **layer}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--check" in sys.argv))
