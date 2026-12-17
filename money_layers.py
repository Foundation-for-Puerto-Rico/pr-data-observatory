"""Public money per resident as a map layer for the PR Data Observatory: four sums the observatory already publishes by municipio, divided by the residents
and joined to the municipios' outlines so that a switch of the "Map layers" list can shade them (HANDOFF decision 136, item P4).

    python money_layers.py            # build site/data/money_munis.geojson from the files already in site/data
    python money_layers.py --check    # rebuild and exit 1 when the published file is not what the inputs give (no network, nothing written)

No download: every input is one of the observatory's own files.
  - site/data/spending_pica.json (pica.py): the Planning Board's four-year capital program, project lines placed in a municipio, by fiscal year.
  - site/data/spending_cdbgdr.json (spending_cdbgdr.py): subawards of the Department of Housing's CDBG-DR and CDBG-MIT grants, by municipio and fiscal year.
  - site/data/spending_cdbg.json: the yearly CDBG grants (entitlement grants and state program subawards), by municipio and fiscal year.
  - site/data/public_money_need.json (public_money_need.py): FEMA Public Assistance, federal share obligated, summed by municipio.
  - site/data/municipios.geojson: the municipios' outlines (for drawing only).

Writes site/data/money_munis.geojson, one polygon per municipio: g (GEOID), m (municipio), pop (residents), and for each measure of MEASURES the dollars
placed in the municipio (<name>_usd) and the dollars per resident (<name>, to the dollar). Every measure uses one count of residents, the Census Bureau's
estimate the spending files carry. Only money a source places in one municipio is in the file: the notes give, for each measure, the dollars placed and
the dollars of the whole of Puerto Rico. docs/money-layers.md has the details.
"""
import json
import sys
from datetime import date
from pathlib import Path

import housing_series as hs
import header

OUT = hs.OUT
OUT_LAYER = OUT / "money_munis.geojson"
log = hs.log
MEASURES = ("cp", "dr", "pa", "cd")   # capital plan; disaster recovery grants (CDBG-DR and CDBG-MIT); FEMA Public Assistance; yearly CDBG
FLOOR = 78


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def by_year_sum(rows, n):
    return [sum(int(y[i] or 0) for y in rows) for i in range(n)]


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


def sums(pica, dr, cdbg, need):
    """{measure: {usd: [dollars by municipio], total, first, last, basis}} from the four files, in the order of their municipios."""
    ids = pica["geo"]["ids"]
    for name, d in (("spending_cdbgdr.json", dr), ("spending_cdbg.json", cdbg), ("public_money_need.json", need)):
        if d["geo"]["ids"] != ids:
            raise SystemExit(f"money_layers: {name} lists the municipios in another order than spending_pica.json")
    n = len(ids)
    cd = [a + b for a, b in zip(by_year_sum(cdbg["entitlement"], n), by_year_sum(cdbg["state_by_muni"], n))]
    if cd != need["money"]["cdbg"]:
        raise SystemExit("money_layers: the yearly CDBG sums of spending_cdbg.json and public_money_need.json differ: rebuild public_money_need.json")
    drs = by_year_sum(dr["by_muni"], n)
    if drs != need["money"]["cdbg_dr"]:
        raise SystemExit("money_layers: the CDBG-DR sums of spending_cdbgdr.json and public_money_need.json differ: rebuild public_money_need.json")
    isl = need["island"]
    return {
        "cp": {"usd": by_year_sum(pica["by_muni"], n), "total": int(pica["total_usd"]), "first": min(pica["years"]), "last": max(pica["years"]), "basis": pica["fiscal_year_basis"]},
        "dr": {"usd": drs, "total": int(isl["cdbg_dr"]["total"]), "first": min(dr["years"]), "last": max(dr["years"]), "basis": dr["fiscal_year_basis"]},
        "pa": {"usd": [int(v or 0) for v in need["money"]["pa"]], "total": int(isl["pa"]["total"]), "first": need["money_years"]["pa"][0], "last": need["money_years"]["pa"][1], "basis": "calendar"},
        "cd": {"usd": cd, "total": int(isl["cdbg"]["total"]), "first": min(cdbg["years"]), "last": max(cdbg["years"]), "basis": cdbg["fiscal_year_basis"]},
    }


def assemble(pica=None, dr=None, cdbg=None, need=None, outlines=None):
    pica, dr, cdbg, need = pica or load("spending_pica.json"), dr or load("spending_cdbgdr.json"), cdbg or load("spending_cdbg.json"), need or load("public_money_need.json")
    outlines_given = outlines is not None
    outlines = outlines or load("municipios.geojson")
    ids, pop = pica["geo"]["ids"], pica["population"]
    if cdbg.get("population") != pop or dr.get("population") != pop:
        raise SystemExit("money_layers: the spending files carry different counts of residents")
    s = sums(pica, dr, cdbg, need)
    shape = {f["properties"]["GEOID"]: f for f in outlines["features"]}
    feats = []
    for i, g in enumerate(ids):
        if g not in shape or not pop[i]:
            raise SystemExit(f"money_layers: municipio {g} has no outline or no residents")
        p = {"g": g, "m": shape[g]["properties"]["municipality"], "pop": int(pop[i])}
        for k in MEASURES:
            p[k + "_usd"] = s[k]["usd"][i]
            p[k] = round(s[k]["usd"][i] / pop[i])
        feats.append({"type": "Feature", "geometry": geom(shape[g]["geometry"]), "properties": p})
    if len(feats) < (FLOOR if outlines_given is False else 1):
        raise SystemExit(f"money_layers: only {len(feats)} municipios")
    feats.sort(key=lambda f: f["properties"]["g"])
    notes = {"municipios": len(feats), "residents": sum(pop), "population_basis": pica["population_basis"],
             "measures": {k: {"placed_usd": sum(s[k]["usd"]), "total_usd": s[k]["total"], "first": s[k]["first"], "last": s[k]["last"], "years": s[k]["basis"],
                              "municipios_with_money": sum(1 for v in s[k]["usd"] if v)} for k in MEASURES},
             "capital_plan": pica["program"], "capital_plan_stage": pica["stage"],
             "inputs_built": {"spending_pica.json": pica.get("built"), "spending_cdbgdr.json": dr.get("built"), "spending_cdbg.json": cdbg.get("built"), "public_money_need.json": need.get("built")},
             "source": "money_layers.py: spending_pica.json (Puerto Rico Planning Board, PICA), spending_cdbgdr.json and spending_cdbg.json (USAspending), "
                       "public_money_need.json (OpenFEMA, Public Assistance); residents: " + pica["population_basis"] + "; outlines of municipios.geojson"}
    last = str(max(m["last"] for m in notes["measures"].values() if m["years"] != "pr_jul_jun"))
    return {"type": "FeatureCollection", "vintage": last, "as_of": last, "notes": notes, "features": feats}


def build(check=False):
    layer = assemble()
    n = layer["notes"]
    log("money_layers: " + "; ".join(f"{k} ${m['placed_usd']:,} placed of ${m['total_usd']:,}" for k, m in n["measures"].items()))
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the inputs give: run python money_layers.py")
            return 1
        print(f"{OUT_LAYER.name} matches its inputs")
        return 0
    old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else {}
    same = {**header.bare(old), "built": None} == {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}
    layer["built"] = old["built"] if same and old.get("built") else date.today().isoformat()
    OUT_LAYER.write_text(json.dumps(layer, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv))
