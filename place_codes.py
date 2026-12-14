"""The Census code beside the name: the published files that name municipios also carry their GEOID (data standards plan, rule 1, step 5).

Every script that writes one of these files calls apply(name, data) just before it writes: the build's and the refreshes' dump(), and the
builders that write their own file. The name stays where it was, so no page changes; the code goes right beside it, as text:
  records   a list of records with a name field          the code in a new field right after the name ("geoid")
  features  the features of a GeoJSON file                the code as the last of each feature's properties (the Workflows page
                                                          previews the first five properties of a map file)
  keys      an object keyed by municipio name             the code inside each value ("geoid")
  list      a list of municipio names                     a list of their codes beside it, in the same order
  rows      rows as lists, with the name in one column    the code as a new last column (the rows keep their width before it)
A name that is not one municipio (the island, a null, a name the crosswalk does not know) gets null. apply() is idempotent.

  python place_codes.py           add the codes to the published files in site/data (no network; only files whose content changes)
  python place_codes.py --check   exit 1 if a published file lacks a code that apply() would add
"""
import json
import sys
from pathlib import Path

from muni_names import municipio_id

DATA = Path(__file__).resolve().parent / "site" / "data"

# file: [(kind, path to the part, name field or column, where the code goes)]; the path is dotted keys from the top of the file ("" = the file)
FILES = {
    "places.json": [("records", "", "municipality", "geoid")],
    "municipalities.json": [("keys", "", None, "geoid")],
    "transport.json": [("records", "", "municipality", "geoid")],
    "operators.json": [("records", "operators", "municipality", "geoid"), ("keys", "coverage", None, "geoid")],
    "housing.json": [("records", "lihtc", "municipality", "geoid")],
    "landuse.geojson": [("features", "", "municipio", "geoid")],
    "landuse_summary.json": [("list", "names", None, "geoids")],   # municipios is keyed by the same names, and its values are tables of classes: the codes stay in geoids
    "wcrp.geojson": [("features", "", "municipio", "geoid")],
    "wcrp_poligonos.geojson": [("features", "", "municipio", "geoid")],
    "comunidades.geojson": [("features", "", "municipio", "geoid")],
    "earthquakes.geojson": [("features", "", "mu", "g")],
    "air_travel.json": [("records", "airports", "municipio", "geoid")],
    "landslides_maria.json": [("list", "east.municipios", None, "geoids")],
    "energy.json": [("rows", "exposure.plants_sfha_list", 1, 4)],
    "reach15.json": [("rows", "systems", 0, 3), ("list", "area.municipios", None, "geoids")],
}


def _beside(rec, name, code, last=False):
    """The record with code right after name, or last (the order of the other fields kept)."""
    g = municipio_id(rec.get(name)) if rec.get(name) is not None else None
    if last:
        return {**{k: v for k, v in rec.items() if k != code}, code: g}
    out = {}
    for k, v in rec.items():
        if k == code:
            continue
        out[k] = v
        if k == name:
            out[code] = g
    return out


def _get(doc, path):
    """(parent, key) of a dotted path, or (None, None) when the file does not have it."""
    if not path:
        return None, None
    keys, cur = path.split("."), doc
    for k in keys[:-1]:
        if not isinstance(cur, dict) or k not in cur:
            return None, None
        cur = cur[k]
    return (cur, keys[-1]) if isinstance(cur, dict) and keys[-1] in cur else (None, None)


def _part(doc, kind, path, name, code):
    parent, key = _get(doc, path)
    part = doc if not path else (parent[key] if parent is not None else None)
    if part is None:
        return doc
    if kind == "records":
        new = [_beside(r, name, code) if isinstance(r, dict) else r for r in part]
    elif kind == "features":
        new = dict(part, features=[dict(f, properties=_beside(f["properties"], name, code, last=True)) if isinstance(f.get("properties"), dict) else f for f in part["features"]])
    elif kind == "keys":
        new = {k: (dict({kk: vv for kk, vv in v.items() if kk != code}, **{code: municipio_id(k)}) if isinstance(v, dict) else v) for k, v in part.items()}
    elif kind == "list":                                           # the names stay; their codes go beside them, in the same object
        parent[code] = [municipio_id(n) if n is not None else None for n in part]
        return doc
    elif kind == "rows":
        width = code
        new = [list(r[:width]) + [municipio_id(r[name]) if r[name] is not None else None] if isinstance(r, list) else r for r in part]
    else:
        raise ValueError(kind)
    if not path:
        return new
    parent[key] = new
    return doc


def apply(name, data):
    """The data of the published file `name` with the codes beside the names (unchanged for a file not in FILES)."""
    for kind, path, field, code in FILES.get(Path(name).name, []):
        data = _part(data, kind, path, field, code)
    return data


def _write(path, data, raw):
    """Write as the file is written now: compact when it has no new lines, else indent 1."""
    if "\n" in raw.strip():
        text = json.dumps(data, ensure_ascii=False, indent=1) + ("\n" if raw.endswith("\n") else "")
    else:
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ("\n" if raw.endswith("\n") else "")
    path.write_text(text, encoding="utf-8", newline="\n")


def main(argv):
    check, changed = "--check" in argv, []
    for f in FILES:
        p = DATA / f
        raw = p.read_text(encoding="utf-8")
        doc = json.loads(raw)
        new = apply(f, json.loads(raw))
        if new != doc or list(_walk_keys(new)) != list(_walk_keys(doc)):
            changed.append(f)
            if not check:
                _write(p, new, raw)
    if check and changed:
        print(f"place_codes: {len(changed)} files lack the code beside the name: {', '.join(changed)} (python place_codes.py)")
        return 1
    print(f"place_codes: {len(FILES)} files" + (f", {len(changed)} written: {', '.join(changed)}" if changed and not check else ", all carry their codes"))
    return 0


def _walk_keys(o):
    """The keys of a document in order, so a field moved beside the name counts as a change."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(o, list):
        for v in o[:50]:
            yield from _walk_keys(v)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
