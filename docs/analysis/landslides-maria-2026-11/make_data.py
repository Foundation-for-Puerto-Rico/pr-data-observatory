"""Writes site/data/landslides_maria.json, the data of the Knowledge Area page "Hurricane María landslides" (site/landslides-maria.html).

  python docs/analysis/landslides-maria-2026-11/make_data.py

Reads only the files of this folder and two published files of the observatory:
  barrios.csv                   one row per barrio: María landslides (count and per km² of mapped land), mean slope, mean yearly rain and peak
                                river flow of the nearest gauge, and the share of the land in each soil order and permeability class
  tabla_interpretacion_log.csv  the log model's change in % for one standard deviation more of each measure, with its 95% interval
  tabla_robustez_log.csv        the four checks of each measure (HC3, errors clustered by rain gauge, without influential barrios, lmrob)
  diagnostico_log.csv           each barrio's fitted value and residual (diagnostico_log.R, the same model)
  site/data/barrios.geojson     the 901 barrios (the page draws them; this script reads them only for the Eastern Region outline)
  site/data/geo/regions.json    the municipios of the Eastern Region (ERSV)

The model, the measures it keeps and the text that interprets them are the analyst's; this script copies her numbers and adds none.
Prepared with Claude (AI) for FPR, 2026-12-02.
"""
import csv
import json
import statistics
import sys
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "site" / "data"
sys.path.insert(0, str(ROOT))
import place_codes  # noqa: E402
OUT = DATA / "landslides_maria.json"

# The four measures that held in every check (the analyst's choice, 2026-11-24)
KEPT = ["pendiente_promedio_pct", "pct_permeabilidad_baja", "pct_orden_alfisols", "pct_orden_ultisols"]


def num(v):
    return None if v in ("", "NA", None) else float(v)


def rnd(v, d):
    return None if v is None else round(v, d)


def main():
    rows = list(csv.DictReader(open(HERE / "barrios.csv", encoding="utf-8")))
    diag = {r["geoid_barrio"]: r for r in csv.DictReader(open(HERE / "diagnostico_log.csv", encoding="utf-8"))}
    orders = [c for c in rows[0] if c.startswith("pct_orden_")]
    B = {}
    for r in rows:
        share = {c[10:]: num(r[c]) for c in orders}
        dom = max(share, key=lambda k: share[k] or -1) if any(v for v in share.values() if v) else None
        d = diag.get(r["geoid_barrio"])
        B[r["geoid_barrio"]] = {
            "b": r["barrio"], "m": r["municipio"],
            "y": rnd(num(r["deslizamientos_maria_por_km2"]), 3), "n": num(r["deslizamientos_maria"]),
            "slope": rnd(num(r["pendiente_promedio_pct"]), 2), "rain": rnd(num(r["lluvia_anual_promedio_mm"]), 1),
            "susc": rnd(num(r["pct_desliz_alta_o_mas"]), 2), "km2": rnd(num(r["km2_mapeado_deslizamientos"]), 4), "dom": dom,
            "fit": rnd(num(d["ajustado"]), 5) if d else None, "res": rnd(num(d["residuo"]), 5) if d else None,
        }
    # The dominant soil order of each barrio in the model: landslides per km² of the group (no model)
    groups = {}
    for v in B.values():
        if v["fit"] is not None and v["dom"]:
            g = groups.setdefault(v["dom"], [0, 0.0, 0.0])
            g[0] += 1
            g[1] += v["n"]
            g[2] += v["km2"]
    by_order = sorted(([k, a, round(b), round(c, 1), round(b / c, 2)] for k, (a, b, c) in groups.items()), key=lambda t: -t[4])
    # The four kept measures: change in % for one standard deviation more, its interval, and that standard deviation in real units
    coef = {r["variable"]: r for r in csv.DictReader(open(HERE / "tabla_interpretacion_log.csv", encoding="utf-8"))}
    in_model = [r for r in rows if r["geoid_barrio"] in diag]
    kept = [{"variable": v, "pct": round(float(coef[v]["cambio_pct"]), 2), "low": round(float(coef[v]["cambio_pct_inf"]), 2),
             "high": round(float(coef[v]["cambio_pct_sup"]), 2), "sd": round(statistics.stdev([num(r[v]) for r in in_model]), 2)} for v in KEPT]
    # The Eastern Region: its municipios and its outline (the union of its barrios)
    region = next(r for r in json.load(open(DATA / "geo" / "regions.json", encoding="utf-8"))["regions"] if r["id"] == "ersv")
    feats = json.load(open(DATA / "barrios.geojson", encoding="utf-8"))["features"]
    union = unary_union([shape(f["geometry"]).buffer(0.0002) for f in feats
                         if B.get(f["properties"]["geoid"], {}).get("m") in region["names"]]).buffer(-0.0002).simplify(0.0003)
    missing = sorted(set(region["names"]) - {v["m"] for v in B.values()})
    if missing:
        raise SystemExit(f"municipios of the region with no barrio: {missing}")
    outline = json.loads(json.dumps(mapping(union.boundary)), parse_float=lambda x: round(float(x), 4))
    out = {
        "about": "Hurricane María landslides by barrio (Knowledge Area page landslides-maria.html; docs/analysis/landslides-maria-2026-11/make_data.py).",
        "n_model": sum(1 for v in B.values() if v["fit"] is not None),
        "ids": list(B), "kept": kept, "by_order": by_order, "barrios": B,
        "east": {"municipios": region["names"], "bounds": [round(x, 4) for x in union.bounds], "outline": {"type": "Feature", "properties": {}, "geometry": outline}},
    }
    out = place_codes.apply(OUT.name, out)   # the Census code beside each municipio name (place_codes.py)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print(f"{OUT.name}: {len(B)} barrios, {out['n_model']} in the model, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
