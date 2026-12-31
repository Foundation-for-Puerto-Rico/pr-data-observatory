"""Check a normalized CSV before review. No uploads, estimates or publication."""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "docs" / "georetina"


def check(stream, scope="salinas", annual=False):
    features = json.loads((ROOT / (scope + ".geojson")).read_bytes())["features"]
    ids = {f["properties"]["GEOID"] for f in features}
    years = range(2018, 2026) if annual else (2018, 2025)
    expected = {(k, y) for k in ids for y in years}
    reader = csv.DictReader(stream)
    required = (ROOT / "forest_template.csv").read_text().strip().split(",")
    if not reader.fieldnames or set(required) - set(reader.fieldnames):
        raise ValueError("Missing fields. Use forest_template.csv")
    seen, footprints, methods = set(), {}, set()
    for i, r in enumerate(reader, 2):
        if any(not (r[k] or "").strip() for k in required):
            raise ValueError(f"Row {i}: incomplete observation")
        key = (r["geoid"], int(r["year"]))
        if key not in expected or key in seen:
            raise ValueError(f"Row {i}: unexpected or duplicate {key}")
        seen.add(key)
        forest, observed = float(r["forest_ha"]), float(r["observed_ha"])
        if not (math.isfinite(observed) and observed > 0 and 0 <= forest <= observed):
            raise ValueError(f"Row {i}: invalid hectares")
        methods.add((r["source_version"], r["forest_definition"], r["boundary_version"]))
        footprint = (r["mask_id"], observed)
        if footprints.setdefault(key[0], footprint) != footprint:
            raise ValueError(f"Row {i}: inconsistent observation mask or area")
    if expected != seen:
        raise ValueError(f"Missing {len(expected - seen)} observations")
    if len(methods) != 1:
        raise ValueError("Mixed methods or versions")
    return len(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--scope", choices=("salinas", "piloto", "municipios"), default="salinas")
    parser.add_argument("--annual", action="store_true")
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as stream:
        print(check(stream, args.scope, args.annual), "rows ready for GIS review")
