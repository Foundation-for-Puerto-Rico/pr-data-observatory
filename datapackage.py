"""The published data files as a Data Package: site/data/datapackage.json, with a schema for each (docs/data-standards.md, section 12; decision 135, step 9).

The format is the Data Package standard, version 2 (https://datapackage.org/standard/data-package/, data-resource/, table-schema/ and table-dialect/, read
on 2026-12-15). One descriptor lists every published file of figures or map layers as a resource: its path, title, format, size and sources, and the
columns of its records with their type, name, meaning and unit. Programs that read Data Packages load a table with the right types from it.

Nothing is written by hand here. The names, meanings and units are those of the published data dictionary, the titles and keys those of the data
contract, the sources those of the register, and the type of a column is read from the values the file holds.

  A file that is a table (a list of records, or a member of the file that is one) is a tabular resource: `type` "table", `dialect.property` for
  the member, and `schema`, a Table Schema. A file with several such members gives one resource for each, with the same path and the member in its name.
  Other files are not tables in the sense of the standard. GeoJSON features, series by area and year, and records keyed by place have the same column
  descriptions in `observatory:records`, an extra property (the standard allows them), which also says where in the file the records are.
  A file of another shape has only `observatory:entries`, the addresses of its dictionary entries, or none when the dictionary has no entry for it.

A key is stated only when the values are there and unique. A link to the municipios or barrios (`observatory:joins`) is stated only when every value is one
of theirs; it is not a `foreignKeys` of the standard because those outlines are GeoJSON, which is not a table there. The descriptor states no license, for the reason dcat.py gives: each source's license applies to its data, and `sources` links to each one's record.

  python datapackage.py     print what the descriptor holds
  python registry.py        writes it with the inventory; `registry.py --check` fails when it is not current
"""
import json
import re
import sys

import dcat

NAME = "datapackage.json"
OUT = dcat.DATA / NAME
PROFILE = "https://datapackage.org/profiles/2.0/datapackage.json"
SCHEMA = "https://datapackage.org/profiles/2.0/tableschema.json"
DIALECT = "https://datapackage.org/profiles/2.0/tabledialect.json"
MEDIA = {"json": "application/json", "geojson": "application/geo+json", "png": "image/png"}
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WHERE = {
    "features": "The properties of each feature in features.",
    "keyed": "One record for each top-level key, which is the name of the municipio.",
    "series": "One column for each item of vars, found by its key; the item holds one list of values for each year or window, in the order of geo.ids.",
}
AREAS = {"municipio": ("municipios", "municipios.geojson"), "barrio": ("barrios", "barrios.geojson")}   # level: (resource, file); joined by the Census code


def kind_of(values):
    """The Table Schema type of a column from its values (a blank says nothing). Values of several kinds: any."""
    kinds = set()
    for v in values:
        if v is None or v == "":
            continue
        kinds.add("boolean" if isinstance(v, bool) else "integer" if isinstance(v, int) else "number" if isinstance(v, float) else
                  "array" if isinstance(v, list) else "object" if isinstance(v, dict) else "date" if DAY.match(v) else "string")
    if kinds <= {"integer", "number"} and kinds:
        return "number" if "number" in kinds else "integer"
    if kinds <= {"date", "string"} and kinds:
        return "string" if "string" in kinds else "date"
    return kinds.pop() if len(kinds) == 1 else "any"


def columns(rows):
    """{column: its values}, in the order the columns first appear."""
    out = {}
    for r in rows:
        for k, v in r.items():
            out.setdefault(k, []).append(v)
    return out


def address(entry_id):
    return f"{dcat.BASE}dictionary.html#{entry_id}"


def field(name, type_, entry):
    f = {"name": name, "type": type_}
    if entry:
        f["title"], f["description"] = entry["name"], entry["plain"]
        if entry.get("name_es"):
            f["observatory:titleEs"] = entry["name_es"]
        if entry.get("unit"):
            f["observatory:unit"] = entry["unit"]
        f["observatory:entry"] = address(entry["id"])
    return f


def schema(rows, name, docs, rec, codes):
    """The Table Schema of a list of records: its columns, its key and its link to the municipios or barrios, the last two as the values allow."""
    cols = columns(rows)
    s = {"$schema": SCHEMA, "fields": [field(k, kind_of(v), docs.get(f"{name}:{k}")) for k, v in cols.items()]}
    if any(len(v) != len(rows) for v in cols.values()):
        s["fieldsMatch"] = "subset"   # a record may lack a column that has no value
    g = rec.get("geography") or {}
    key = str(g.get("key") or "")
    key = key[6:] if key.startswith("field:") else None
    if key in cols and len(cols[key]) == len(rows):
        vals = cols[key]
        whole = all(isinstance(v, (str, int)) and v != "" for v in vals)
        if whole and len(set(vals)) == len(vals):
            s["primaryKey"] = [key]
        for level in (g.get("level"), g.get("joins_to")):
            target, file = AREAS.get(level, (None, None))
            if target and file != name and whole and codes.get(level) and set(vals) <= codes[level][1]:
                s["observatory:joins"] = [{"fields": [key], "resource": target, "on": [codes[level][0]]}]
    return s


def tables(doc):
    """[(member or None, rows)]: the parts of a JSON file that are lists of records."""
    ok = lambda x: isinstance(x, list) and len(x) > 0 and all(isinstance(r, dict) for r in x)
    if isinstance(doc, list):
        return [(None, doc)] if ok(doc) else []
    return [(k, v) for k, v in doc.items() if ok(v) and k not in ("sources", "features")]


def resource_name(s):
    return re.sub(r"[^a-z0-9._-]+", "-", s.lower())


def resources(row, rec, docs, whole, sources, codes):
    """The resource or resources of one published file. `row` is its row of the inventory, `rec` its contract record."""
    name, ext = row["file"], row["file"].rsplit(".", 1)[-1]
    base = {"name": resource_name(rec["id"]), "path": name, "title": row["title"], "format": ext}
    if ext in MEDIA:
        base["mediatype"] = MEDIA[ext]
    if ext in ("json", "geojson"):
        base["encoding"] = "utf-8"
    base["bytes"] = row["bytes"]
    made = []
    for sid in rec.get("sources") or []:
        k = dcat._resolve(sid, sources)
        if isinstance(sources.get(k), dict) and not any(s["path"] == dcat.source_id(k) for s in made):
            made.append({"title": sources[k].get("name") or k, "path": dcat.source_id(k)})
    if made:
        base["sources"] = made
    if row.get("title_es"):
        base["observatory:titleEs"] = row["title_es"]
    if whole.get(name):
        base["observatory:entries"] = [address(i) for i in whole[name]]
    if ext not in ("json", "geojson"):
        return [base]
    doc = dcat._load(dcat.DATA / name)
    records = None
    if ext == "geojson":
        s = schema([f.get("properties") or {} for f in doc["features"]], name, docs, rec, codes)
        records = {"where": WHERE["features"], **{k: v for k, v in s.items() if k != "$schema"}}
    elif isinstance(doc, dict) and isinstance(doc.get("vars"), list) and "geo" in doc:
        cols = [(v["key"], [x for y in (v.get("years") or {}).values() for x in (y if isinstance(y, list) else [])]) for v in doc["vars"] if isinstance(v, dict) and v.get("key") and v.get("years")]
        records = {"where": WHERE["series"], "fields": [field(k, kind_of(v), docs.get(f"{name}:{k}")) for k, v in cols]}
    elif name == "municipalities.json":
        s = schema(list(doc.values()), name, docs, rec, codes)
        records = {"where": WHERE["keyed"], **{k: v for k, v in s.items() if k != "$schema"}}
    if records:
        return [{**base, "observatory:records": records}]
    parts = tables(doc)
    if not parts:
        return [base]
    out = []
    for member, rows in parts:
        r = dict(base)
        if member:
            r["name"], r["title"] = resource_name(f"{rec['id']}.{member}"), f"{row['title']} ({member})"
            if row.get("title_es"):
                r["observatory:titleEs"] = f"{row['title_es']} ({member})"
        r["type"] = "table"
        r["dialect"] = {"$schema": DIALECT, **({"property": member} if member else {}), "itemType": "object"}
        r["schema"] = schema(rows, name, docs, rec, codes)
        out.append(r)
    return out


def build(reg, records=None, sources=None, dictionary=None):
    """The descriptor from the inventory `reg` (registry.build), the contract records, the register of sources and the data dictionary."""
    records = {r["file"]: r for r in dcat._load(dcat.SRC / "datasets.json")["datasets"]} if records is None else records
    sources = dcat._load(dcat.SRC / "sources.json") if sources is None else sources
    dictionary = dcat._load(dcat.DATA / "dictionary.json") if dictionary is None else dictionary
    docs, whole, parts = {}, {}, {}   # the entry of each column; the entries of each file as a whole, and of its parts
    for e in dictionary["entries"]:
        for ref in (e.get("where") or {}).get("files") or []:
            f, _, col = ref.partition(":")
            if col != "*":
                docs.setdefault(ref, e)
            if e["id"] not in (parts if col != "*" else whole).setdefault(f, []):
                (parts if col != "*" else whole)[f].append(e["id"])
    codes = {}
    for level, (_, file) in AREAS.items():
        p = dcat.DATA / file
        key = str((records.get(file, {}).get("geography") or {}).get("key") or "")
        if p.exists() and key.startswith("field:"):
            codes[level] = (key[6:], {(f.get("properties") or {}).get(key[6:]) for f in dcat._load(p)["features"]})
    out = []
    for row in reg.get("files", []):
        if row.get("kind") == "data" and row["file"] in records:
            got = resources(row, records[row["file"]], docs, whole, sources, codes)
            if len(got) == 1 and not ({"schema", "observatory:records", "observatory:entries"} & set(got[0])) and parts.get(row["file"]):
                got[0]["observatory:entries"] = [address(i) for i in parts[row["file"]]]   # no list of columns: the entries of its parts
            out += got
    days = sorted(r["last_updated"] for r in reg.get("files", []) if r.get("kind") == "data" and r.get("last_updated"))
    return {"$schema": PROFILE, "name": "pr-data-observatory", "title": dcat.TITLE["en"], "description": dcat.ABOUT["en"], "homepage": dcat.BASE,
            **({"created": days[-1] + "T00:00:00-04:00"} if days else {}),   # the day a data file last changed (Puerto Rico time)
            "contributors": [{"title": dcat.PUBLISHER, "roles": ["publisher"]}],
            "observatory:titleEs": dcat.TITLE["es"], "observatory:rights": dcat.RIGHTS["en"], "resources": out}


def text(doc):
    """One line for each resource, so that a change in one file changes one line."""
    head = json.dumps({k: v for k, v in doc.items() if k != "resources"}, ensure_ascii=False, indent=1)
    lines = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in doc["resources"])
    return head[:-2] + ',\n "resources": [\n' + lines + "\n ]\n}\n"


def current(reg):
    try:
        return OUT.read_text(encoding="utf-8") == text(build(reg))
    except OSError:
        return False


def write(reg):
    """Write the descriptor when it differs. Returns True when the file was written."""
    new = text(build(reg))
    if OUT.exists() and OUT.read_text(encoding="utf-8") == new:
        return False
    OUT.write_text(new, encoding="utf-8", newline="\n")
    return True


def summary(doc):
    cols = [f for r in doc["resources"] for f in (r.get("schema") or r.get("observatory:records") or {}).get("fields", [])]
    return {"files": len({r["path"] for r in doc["resources"]}), "resources": len(doc["resources"]), "tables": sum(r.get("type") == "table" for r in doc["resources"]),
            "with_columns": len({r["path"] for r in doc["resources"] if "schema" in r or "observatory:records" in r}),
            "columns": len(cols), "described": sum("description" in f for f in cols)}


def main():
    s = summary(dcat._load(OUT))
    print(f"{NAME}: {s['files']} files in {s['resources']} resources, {s['tables']} of them tables; {s['with_columns']} files with their columns, "
          f"{s['described']:,} of {s['columns']:,} columns described; {OUT.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
