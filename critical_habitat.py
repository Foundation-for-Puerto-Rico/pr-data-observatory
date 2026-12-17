"""Critical habitat in Puerto Rico for the PR Data Observatory: the areas the US Fish and Wildlife Service designated, under the Endangered Species Act, as
essential to the conservation of a threatened or endangered species (the Llanero coquí, the Mona boa and iguana and nine more), and how much land of each
municipio and barrio they cover.

    python critical_habitat.py            # read the service if cache/critical_habitat/ is empty, then build the three files below
    python critical_habitat.py --refresh  # read the service again
    python critical_habitat.py --check    # rebuild from the cache and exit 1 when a published file is not what it gives (no network, nothing written)

Writes:
  site/data/critical_habitat.geojson         the designations, one feature per species (2D map, 3D view and any map that reads Core.facilities, layer habitat)
  site/data/critical_habitat_series.json     by municipio and for Puerto Rico: land in critical habitat (km² and % of land) and the species that have it there
  site/data/critical_habitat_barrio.json     the same for the 901 barrios

The source (US Government work, public domain; no key): USFWS, "USFWS Critical Habitat" feature service on ArcGIS Online (the account that publishes the
ECOS critical habitat mapper), layer 0, Final Critical Habitat Features; layer 2, Proposed, is read to count proposals. A feature is kept when it intersects
the box from Isla de Mona to Culebra (-68.1, 17.8, -65.2, 18.6), which leaves out the US Virgin Islands. On 2026-12-10 the service held 12 final designations
in Puerto Rico and 4 proposed ones (Puerto Rican skink, Culebra skink, West Indian manatee, green sea turtle), counted but not drawn.

How each figure is made (docs/critical-habitat.md):
  - Land in critical habitat: the union of every final designation (the Mona boa's and the Mona iguana's are the same outline), cut by each barrio's outline
    (site/data/barrios.geojson, 2020 Census, land only) and measured in NAD83 / Puerto Rico & Virgin Is. (EPSG:32161). A municipio is the sum of its barrios,
    Puerto Rico the sum of the municipios. Designations at sea (the hawksbill turtle's waters around Mona and Monito) count only where they cover land.
  - Share of land: that area over the area of the same barrio outlines.
  - Species with critical habitat: the species whose designation covers at least 1 hectare (0.01 km²) of the area's land, so a boundary that only grazes an
    area does not count it. Puerto Rico's figure is the number of species, not the sum of the municipios.
The map layer draws each designation simplified to about 15 m. Critical habitat is a federal designation: it does not make land a reserve, and it limits
only actions that need a federal permit or federal money. The legal boundary is the one in the Federal Register rule, not this drawing.
"""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import requests
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
import shapely
import pyproj

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "critical_habitat"
OUT = hs.OUT
OUT_LAYER = OUT / "critical_habitat.geojson"
OUT_SERIES = OUT / "critical_habitat_series.json"
OUT_BARRIO = OUT / "critical_habitat_barrio.json"
log = hs.log

UA = {"User-Agent": "pr-digital-twin/1.0 (Foundation for Puerto Rico; open-data build)"}
SERVICE = "https://services.arcgis.com/QVENGdaPbd4LUkLV/arcgis/rest/services/USFWS_Critical_Habitat/FeatureServer"
MAPPER = "https://ecos.fws.gov/ecp/report/table/critical-habitat.html"
BOX = "-68.1,17.8,-65.2,18.6"   # Isla de Mona to Culebra; the US Virgin Islands start east of -65.1
FIELDS = "comname,sciname,spcode,status,listing_status,pubdate,fedreg,entity_id"
MIN_KM2 = 0.01   # a species counts in an area when its designation covers at least 1 ha of the area's land
SIMPLIFY_M = 15
FLOOR = 10   # fewer final designations than this in Puerto Rico means the service changed: stop

# the kind of species, from the first letter of ECOS's species code (D amphibians, C reptiles, B birds, I insects, Q flowering plants); sea turtles apart
KINDS = {1: "Amphibians", 2: "Reptiles", 3: "Sea turtles", 4: "Birds", 5: "Insects", 6: "Plants"}
CODE_KIND = {"D": 1, "C": 2, "B": 4, "I": 5, "Q": 6}
SEA_TURTLES = {"Eretmochelys imbricata", "Chelonia mydas", "Dermochelys coriacea", "Caretta caretta"}
# Spanish common names in use in Puerto Rico; species with no common name keep their scientific name only
SPANISH = {
    "Eleutherodactylus juanariveroi": "coquí llanero", "Eleutherodactylus cooki": "coquí guajón", "Eleutherodactylus jasperi": "coquí dorado",
    "Epicrates monensis monensis": "boa de Mona", "Cyclura stejnegeri": "iguana de Mona", "Anolis roosevelti": "lagartijo gigante de Culebra",
    "Eretmochelys imbricata": "tortuga carey", "Agelaius xanthomus": "mariquita de Puerto Rico", "Setophaga angelae": "reinita de bosque enano",
    "Atlantea tulita": "mariposa arlequín de Puerto Rico",
}
NO_NAME = {"no common name", ""}


def fetch(layer, refresh, geometry=True):
    """The GeoJSON of the designations of one layer that intersect Puerto Rico (cached); without geometry for the proposed ones, which are only counted
    (a proposed designation at sea can be hundreds of megabytes)."""
    p = CACHE / f"layer{layer}.geojson"
    if refresh or not p.exists():
        params = {"where": "1=1", "geometry": BOX, "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects",
                  "outFields": FIELDS, "outSR": "4326", "returnGeometry": "true" if geometry else "false", "f": "geojson"}
        for i in range(4):
            try:
                r = requests.get(f"{SERVICE}/{layer}/query", params=params, headers=UA, timeout=300)
                r.raise_for_status()
                fc = r.json()
                if "features" not in fc:
                    raise requests.RequestException(str(fc)[:200])
                break
            except (requests.RequestException, ValueError) as e:
                if i == 3:
                    raise SystemExit(f"critical habitat: layer {layer} failed ({e})")
                log(f"  retry layer {layer} ({e})")
        CACHE.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"read": date.today().isoformat(), **fc}, ensure_ascii=False), encoding="utf-8")
        log(f"  read layer {layer}: {len(fc['features'])} features ({p.stat().st_size / 1024:,.0f} KB)")
    return json.loads(p.read_text(encoding="utf-8"))


def ymd(s):
    s = str(s or "")
    return f"{s[:4]}-{s[4:6]}-{s[6:8]}" if len(s) == 8 and s.isdigit() else None


def kind(p):
    if p["sciname"] in SEA_TURTLES:
        return 3
    k = CODE_KIND.get(str(p.get("spcode") or "")[:1])
    if k is None:
        raise SystemExit(f"critical habitat: no kind for {p['sciname']} (species code {p.get('spcode')}); add its first letter to CODE_KIND")
    return k


def r1(x, d=2):
    return round(x, d)


def assemble(final, proposed):
    to_m = pyproj.Transformer.from_crs(4326, 32161, always_xy=True)
    to_deg = pyproj.Transformer.from_crs(32161, 4326, always_xy=True)
    proj = lambda g, t: shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], c[:, 1])))

    feats = [f for f in final["features"] if f.get("geometry")]
    if len(feats) < FLOOR:
        raise SystemExit(f"critical habitat: only {len(feats)} final designations in Puerto Rico (expected {FLOOR} or more); the service changed")
    sp = []
    for f in feats:
        p = f["properties"]
        g = proj(shape(f["geometry"]).buffer(0), to_m)
        sp.append({"sci": p["sciname"].strip(), "en": "" if str(p.get("comname") or "").strip().lower() in NO_NAME else p["comname"].strip(),
                   "status": p.get("listing_status") or "", "pub": ymd(p.get("pubdate")), "fr": (p.get("fedreg") or "").strip(), "kind": kind(p), "g": g})
    sp.sort(key=lambda s: (s["kind"], s["sci"]))
    if len({s["sci"] for s in sp}) != len(sp):
        raise SystemExit("critical habitat: a species has two final features; join them before counting")

    # the barrios, land only, in meters; a municipio is the sum of its barrios
    bfc = json.loads((OUT / "barrios.geojson").read_text(encoding="utf-8"))
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    muni_name = {f["properties"]["GEOID"]: f["properties"]["municipality"] for f in mfc["features"]}
    mids = sorted(muni_name)
    bar = sorted(((f["properties"]["geoid"], f["properties"]["barrio"], proj(shape(f["geometry"]).buffer(0), to_m)) for f in bfc["features"]), key=lambda b: b[0])
    any_ch = unary_union([s["g"] for s in sp])
    tree = shapely.STRtree([b[2] for b in bar])
    b_land = {b[0]: b[2].area / 1e6 for b in bar}
    b_ch = {b[0]: 0.0 for b in bar}
    b_sp = {b[0]: set() for b in bar}
    sp_munis = {s["sci"]: {} for s in sp}
    for i in tree.query(any_ch):
        gid, _, bg = bar[i]
        b_ch[gid] = bg.intersection(any_ch).area / 1e6
    for s in sp:
        for i in tree.query(s["g"]):
            gid, _, bg = bar[i]
            a = bg.intersection(s["g"]).area / 1e6
            if a >= MIN_KM2:
                b_sp[gid].add(s["sci"])
                sp_munis[s["sci"]][gid[:5]] = sp_munis[s["sci"]].get(gid[:5], 0) + a
    m_land = {m: 0.0 for m in mids}
    m_ch = {m: 0.0 for m in mids}
    m_sp = {m: set() for m in mids}
    for gid in b_land:
        m = gid[:5]
        m_land[m] += b_land[gid]
        m_ch[m] += b_ch[gid]
    for s in sp:
        for m, a in sp_munis[s["sci"]].items():
            if a >= MIN_KM2:
                m_sp[m].add(s["sci"])
    pr_land, pr_ch = sum(m_land.values()), sum(m_ch.values())
    pr_sp = {s["sci"] for s in sp if sp_munis[s["sci"]]}
    check_land = any_ch.intersection(unary_union([b[2] for b in bar])).area / 1e6
    if abs(check_land - pr_ch) > max(0.5, pr_ch * 0.001):   # the barrio outlines overlap by slivers
        raise SystemExit(f"critical habitat: the barrios add up to {pr_ch:.2f} km² of land in critical habitat, the union over the island gives {check_land:.2f}")

    def pct(a, b):
        return round(a / b * 100, 2) if b else None
    built_as_of = final.get("read")
    ids = mids + ["72"]
    names = [muni_name[m] for m in mids] + ["Puerto Rico"]
    srcs = ["usfws_critical_habitat", "census_tiger"]
    ref = "US Fish and Wildlife Service, final critical habitat (USFWS Critical Habitat feature service, layer 0), read " + str(built_as_of)
    common = {"group": "Environment · Critical habitat (USFWS)", "sources": srcs, "ref": ref, "family": "environment", "counted": False, "barrioFile": OUT_BARRIO.name}
    defs = {
        "ch_land_km2": {"label": "Land in critical habitat (USFWS), km²", "unit": "km²", "d": 2, "type": "count", "noPerHU": True,
                        "definition": "The land the US Fish and Wildlife Service designated as critical habitat for a threatened or endangered species under the Endangered Species Act: areas essential to the species' conservation, which may need special management. Land covered by two designations counts once. Measured on the 2020 Census outlines of the barrios (land only); a municipio is the sum of its barrios. Designations at sea count only where they cover land. Critical habitat does not make land a reserve: it limits only actions that need a federal permit or federal money."},
        "ch_land_pct": {"label": "Land in critical habitat (USFWS), % of land", "unit": "%", "d": 1, "type": "rate",
                        "definition": "The share of the area's land that the US Fish and Wildlife Service designated as critical habitat for a threatened or endangered species (the same land as the area in km², over the area of the 2020 Census outlines of its barrios)."},
        "ch_species": {"label": "Species with critical habitat in the area (USFWS)", "unit": "", "d": 0, "type": "count", "noPerHU": True, "notAdditive": True,
                       "definition": "How many threatened or endangered species have critical habitat that covers at least 1 hectare of the area's land. Puerto Rico's figure is the number of species with critical habitat on its land, not the sum of the municipios, since a species can have habitat in several."},
    }
    vals = {
        "ch_land_km2": [r1(m_ch[m]) for m in mids] + [r1(pr_ch)],
        "ch_land_pct": [pct(m_ch[m], m_land[m]) for m in mids] + [pct(pr_ch, pr_land)],
        "ch_species": [len(m_sp[m]) for m in mids] + [len(pr_sp)],
    }
    year = int(str(built_as_of)[:4])
    series = {"as_of": built_as_of, "years": [year], "geo": {"ids": ids, "names": names},
              "vars": [{"key": k, **common, **{x: y for x, y in v.items() if x != "notAdditive"}, "years": {str(year): vals[k]}} for k, v in defs.items()],
              "sources": {"usfws_critical_habitat": {"name": "US Fish and Wildlife Service — Critical habitat for threatened and endangered species (final designations)",
                                                     "url": MAPPER, "license": "US Government work (no US copyright)",
                                                     "note": "Feature service USFWS_Critical_Habitat, layer 0, on ArcGIS Online; the legal boundary of each designation is in its Federal Register rule."},
                          "census_tiger": {"name": "US Census Bureau: 2020 barrios and municipios (TIGER/Line, land)", "url": "https://tigerweb.geo.census.gov/",
                                           "license": "US Government work; cite the Census Bureau as the source", "note": "The outlines the land is measured on (site/data/barrios.geojson)."}},
              "notes": {"source": "critical_habitat.py: USFWS final critical habitat cut by the 2020 Census barrios (docs/critical-habitat.md)",
                        "service": SERVICE, "box": BOX, "final_designations": len(sp), "proposed_designations": len(proposed.get("features", [])),
                        "min_km2_for_a_species": MIN_KM2, "land_km2": r1(pr_land, 1), "habitat_land_km2": r1(pr_ch),
                        "union_land_km2_check": r1(check_land),
                        "municipios_with_habitat": sum(1 for m in mids if m_ch[m] >= MIN_KM2)}}
    bids = [b[0] for b in bar]
    barrio = {"level": "barrio", "geo": {"ids": bids, "names": [b[1] for b in bar]},
              "vars": [{"key": "ch_land_km2", "years": {str(year): [r1(b_ch[g]) for g in bids]}},
                       {"key": "ch_land_pct", "years": {str(year): [pct(b_ch[g], b_land[g]) for g in bids]}},
                       {"key": "ch_species", "years": {str(year): [len(b_sp[g]) for g in bids]}}],
              "notes": {"areas": len(bids), "source": "critical_habitat.py; the municipio values and the method are in critical_habitat_series.json",
                        "barrios_with_habitat": sum(1 for g in bids if b_ch[g] >= MIN_KM2)}}

    # the map layer: one feature per species, simplified, in degrees
    lf = []
    for s in sp:
        g = proj(s["g"].simplify(SIMPLIFY_M, preserve_topology=True), to_deg)
        g = shapely.set_precision(g, 0.00001)
        top = sorted(sp_munis[s["sci"]].items(), key=lambda kv: -kv[1])
        lf.append({"type": "Feature", "geometry": mapping(g),
                   "properties": {"s": s["sci"], "en": s["en"], "es": SPANISH.get(s["sci"], ""), "c": s["kind"], "st": s["status"], "pub": s["pub"], "fr": s["fr"],
                                  "km2": r1(s["g"].area / 1e6), "land_km2": r1(sum(a for _, a in top)),
                                  "m": ", ".join(muni_name[m] for m, _ in top[:4]), "nm": len(top)}})
    for f in lf:   # GeoJSON wants lists, not tuples
        f["geometry"] = json.loads(json.dumps(f["geometry"]))
    layer = {"type": "FeatureCollection", "vintage": built_as_of, "as_of": built_as_of,
             "notes": {"species": len(sp), "kinds": {KINDS[k]: sum(1 for s in sp if s["kind"] == k) for k in KINDS},
                       "habitat_land_km2": r1(pr_ch), "habitat_land_pct": pct(pr_ch, pr_land), "habitat_km2": r1(any_ch.area / 1e6),
                       "habitat_water_km2": r1(any_ch.area / 1e6 - pr_ch), "simplified_m": SIMPLIFY_M,
                       "source": "critical_habitat.py: US Fish and Wildlife Service, final critical habitat (USFWS Critical Habitat feature service, layer 0), read " + str(built_as_of)},
             "features": lf}
    return layer, series, barrio


def build(refresh=False, check=False):
    if check and not (CACHE / "layer0.geojson").exists():
        print("critical habitat: nothing cached in cache/critical_habitat/: run python critical_habitat.py first")
        return 1
    final = fetch(0, refresh and not check)
    proposed = fetch(2, refresh and not check, geometry=False)
    proposed["features"] = [f for f in proposed.get("features", []) if (f.get("properties") or {}).get("status") != "Final"]
    layer, series, barrio = assemble(final, proposed)
    n = series["notes"]
    log(f"critical habitat: {n['final_designations']} final designations ({n['proposed_designations']} proposed); {n['habitat_land_km2']} km² of land, "
        f"{series['vars'][1]['years'][str(series['years'][0])][-1]}% of Puerto Rico, in {n['municipios_with_habitat']} municipios and {barrio['notes']['barrios_with_habitat']} barrios")
    status = 0
    for path, d in ((OUT_LAYER, layer), (OUT_SERIES, series), (OUT_BARRIO, barrio)):
        if check:
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
            if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}:
                print(f"{path.name} is not what the cache gives: run python critical_habitat.py")
                status = 1
            else:
                print(f"{path.name} matches the cache")
            continue
        path.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
        log(f"wrote {path.name}: {path.stat().st_size / 1024:.1f} KB")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
