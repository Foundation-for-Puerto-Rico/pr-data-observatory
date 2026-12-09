"""Protected areas of Puerto Rico: the DRNA's 2024 inventory joined with USGS PAD-US 4.1 (build.py writes protected.geojson from it).

Why two sources. PAD-US carries Puerto Rico's Commonwealth, municipal and private conservation lands from the inventory of the
Protected Areas Conservation Action Team (PACAT) as of December 2018, and the state marine reserves from NOAA's Marine Protected
Areas inventory of 2021. The Departamento de Recursos Naturales y Ambientales (DRNA) published the same inventory brought up to
September 2024 ("Áreas Naturales Protegidas 2024": the areas the DRNA manages are updated; the others are as PACAT left them in
2018). So the newer file replaces those PAD-US rows, and PAD-US keeps what the DRNA file takes from elsewhere:

  - from PAD-US 4.1: every row except the PACAT 2018 rows (Agg_Src names PACAT2018) and the NOAA marine rows managed by the
    Commonwealth, an NGO or jointly (Mang_Name SDC, NGO or JNT): federal land comes from the federal agencies themselves
    (USFWS, USDA Forest Service, NPS, DOD), local parks from the Trust for Public Land;
  - from the DRNA 2024 file: every row except rows with no name and no attributes, and the federal refuges and forests (managed
    by USFWS or the USDA Forest Service) that PAD-US already has from those agencies (half or more of the outline inside a row PAD-US
    keeps; on 2026-12-09 all nine were: the Forest Service's Manatí and Guayama research areas lie inside El Yunque National Forest);
    a federal area PAD-US lacked would stay.

Fields. The DRNA file has its own words (Name, MGMT, LOC_DESIG); PAD-US has codes. A DRNA row keeps its name, manager and
designation (Loc_Ds, in Spanish) and takes PAD-US's designation code (Des_Tp), GAP status and public access from the PAD-US row
it replaces: the row with the same name, or else the row that holds at least 90% of its area. A row with no such match (a new
reserve, a marine extension, a buffer zone) has no GAP status or public access: they are USGS codes, not guessed here.
GIS_Acres of a DRNA row is measured from its outline (NAD83 / Puerto Rico & Virgin Is., EPSG:32161). Src says which source
a row comes from.

Buffer zones (Zona de Amortiguamiento) are drawn but, like proclamation boundaries (Des_Tp PROC), do not count a place or a
census block as inside a protected area (counts(), used by build.py, exposure.py and upstream.py).
"""
import re
import unicodedata

DRNA_URL = "https://services5.arcgis.com/ac7YlntBcZYnwsSX/arcgis/rest/services/ANP_DRNA_2024/FeatureServer/0"
DRNA_ITEM = "https://www.arcgis.com/home/item.html?id=e365c2a327844d29ad51a794b767961f"
DRNA_FIELDS = "Name,OWNERSHIP,MGMT,LOC_DESIG"
PADUS_FIELDS = "Unit_Nm,Loc_Nm,Mang_Name,Des_Tp,GAP_Sts,Category,Pub_Access,GIS_Acres,Agg_Src"
KEEP = ["Unit_Nm", "Mang_Name", "Des_Tp", "Loc_Ds", "GAP_Sts", "Pub_Access", "GIS_Acres", "Buffer", "Src"]   # protected.geojson
SRC_DRNA, SRC_PADUS = "DRNA 2024", "PAD-US 4.1"
FEDERAL_SHARE = 0.5   # a federal DRNA row with at least this share of its outline inside a PAD-US row kept is left to PAD-US
FEDERAL = ("fish and wildlife service", "usfws", "forest service")
REPLACED_MARINE = ("SDC", "NGO", "JNT")
MATCH_SHARE = 0.9   # share of a DRNA outline that must lie inside a PAD-US row to take its codes when the names differ
SQM_PER_ACRE = 4046.8564224


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def blank(v):
    return v is None or not str(v).strip() or str(v).strip() == "-"


def replaced_by_drna(pr):
    """A PAD-US row the DRNA 2024 inventory replaces."""
    src = pr.get("Agg_Src") or ""
    return "PACAT2018" in src or ("NOAA" in src and "MPA" in src and pr.get("Mang_Name") in REPLACED_MARINE)


def empty(pr):
    return all(blank(pr.get(k)) for k in ("Name", "MGMT", "OWNERSHIP", "LOC_DESIG"))


def federal(pr):
    return any(w in str(pr.get("MGMT") or "").lower() for w in FEDERAL)


def is_buffer(pr):
    return norm(pr.get("Loc_Ds") or pr.get("LOC_DESIG")).startswith("zonadeamortiguamiento")


def counts(pr):
    """Does this row count a place or a block as inside a protected area? Proclamation boundaries and buffer zones are drawn only."""
    return pr.get("Des_Tp") != "PROC" and not pr.get("Buffer")


def _acres(geom, to_pr):
    from shapely.ops import transform
    return round(transform(to_pr, geom).area / SQM_PER_ACRE, 1)


def merge(padus_fc, drna_fc):
    """(the joined FeatureCollection, a summary of what was taken and matched)."""
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.strtree import STRtree
    to_pr = Transformer.from_crs(4326, 32161, always_xy=True).transform

    kept, old, kept_geoms = [], [], []
    for ft in padus_fc["features"]:
        if not ft.get("geometry"):
            continue
        pr = dict(ft["properties"])
        if replaced_by_drna(pr):
            old.append((pr, shape(ft["geometry"]).buffer(0)))
            continue
        pr.pop("Agg_Src", None); pr.pop("Loc_Nm", None); pr.pop("Category", None)
        pr["Src"] = SRC_PADUS
        if pr.get("Des_Tp") != "PROC":
            kept_geoms.append(shape(ft["geometry"]).buffer(0))
        kept.append({"type": "Feature", "properties": pr, "geometry": ft["geometry"]})

    by_name = {}
    for i, (pr, _g) in enumerate(old):
        for k in ("Unit_Nm", "Loc_Nm"):
            if not blank(pr.get(k)):
                by_name.setdefault(norm(pr[k]), []).append(i)
    tree = STRtree([g for _p, g in old]) if old else None
    kept_tree = STRtree(kept_geoms) if kept_geoms else None

    stats = {"padus_kept": len(kept), "padus_replaced": len(old), "drna_read": len(drna_fc["features"]), "drna_dropped_federal": 0,
             "drna_dropped_empty": 0, "drna_kept": 0, "matched_by_name": 0, "matched_by_area": 0, "unmatched": 0, "buffer_zones": 0}
    new = []
    for ft in drna_fc["features"]:
        src = ft["properties"]
        if not ft.get("geometry") or empty(src):
            stats["drna_dropped_empty"] += 1
            continue
        g = shape(ft["geometry"]).buffer(0)
        if federal(src) and kept_tree is not None and g.area > 0:
            from shapely.ops import unary_union
            near = [kept_geoms[i] for i in kept_tree.query(g)]
            if near and g.intersection(unary_union(near)).area / g.area >= FEDERAL_SHARE:
                stats["drna_dropped_federal"] += 1
                continue
        name = None if blank(src.get("Name")) else str(src["Name"]).strip()
        pr = {"Unit_Nm": re.sub(r"\s+", " ", name or str(src.get("LOC_DESIG") or "").strip()),
              "Mang_Name": None if blank(src.get("MGMT")) else str(src["MGMT"]).strip(),
              "Des_Tp": None, "Loc_Ds": None if blank(src.get("LOC_DESIG")) else str(src["LOC_DESIG"]).strip(),
              "GAP_Sts": None, "Pub_Access": None, "GIS_Acres": _acres(g, to_pr), "Src": SRC_DRNA}
        if is_buffer(pr):
            pr["Buffer"] = True
            stats["buffer_zones"] += 1
        else:
            match, how = None, None
            if name and norm(name) in by_name:
                cands = by_name[norm(name)]
                match = max(cands, key=lambda i: g.intersection(old[i][1]).area) if len(cands) > 1 else cands[0]
                how = "matched_by_name"
            elif tree is not None and g.area > 0:
                best, share = None, 0.0
                for i in tree.query(g):
                    s = g.intersection(old[i][1]).area / g.area
                    if s > share:
                        best, share = int(i), s
                if share >= MATCH_SHARE:
                    match, how = best, "matched_by_area"
            if match is not None:
                m = old[match][0]
                pr.update({"Des_Tp": m.get("Des_Tp"), "GAP_Sts": m.get("GAP_Sts"), "Pub_Access": m.get("Pub_Access")})
                stats[how] += 1
            else:
                stats["unmatched"] += 1
        stats["drna_kept"] += 1
        new.append({"type": "Feature", "properties": pr, "geometry": ft["geometry"]})
    return {"type": "FeatureCollection", "features": new + kept}, stats
