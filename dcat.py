"""The catalog of the published data files in a format that other catalogs read: site/data/dcat.jsonld (docs/data-standards.md, "The catalog";
decision 134, step 5).

The format is DCAT version 3, the W3C Recommendation of 22 August 2024 (https://www.w3.org/TR/vocab-dcat-3/), written as JSON-LD. Every name below
was read in that text, in PROV-O (prov:wasDerivedFrom), in the vCard ontology (vcard:fn, vcard:hasURL), in the Dublin Core frequency vocabulary
(http://purl.org/cld/freq/) and in RFC 7946 (the media type of GeoJSON) on 2026-12-13.

The file is the inventory (site/data/registry.json) said in other words, so registry.py writes it with the inventory and `registry.py --check`
fails when it is not current. It holds nothing that the registers do not hold: one dataset for each published file of figures or map layers (kind
"data" in the ledger), with the title of its contract record in English and Spanish, its domains, the years it covers, the dates it was first
published and last updated, its version, how often it is updated, where to download it, and the sources it was made from with the license each
source states. The files that describe the site itself (the dictionary, the inventory, the results of the checks) are not datasets and are left out.

What it does not say, and why:
  - A license for the file. Each source's license applies to its data, and FPR has not stated a license for its own work (docs/governance.md,
    section 7). The distribution carries a rights statement that says so, and each source carries what its publisher states.
  - An e-mail address. The contact point is the public link for reporting a wrong figure. DCAT-US 3.0, the profile of United States federal agencies,
    requires a monitored e-mail address on every dataset, so this file follows DCAT 3 and is not a DCAT-US file. Which address to give is FPR's decision.
  - schema.org terms in the pages. That is what dataset search engines read; it waits for the project lead's word (docs/data-standards-plan-2026-12.md,
    decision (c)).

  python dcat.py            print what the catalog holds
  python registry.py        writes the catalog with the inventory
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "site" / "data"
SRC = ROOT / "dictionary_src"
NAME = "dcat.jsonld"
OUT = DATA / NAME
BASE = "https://observatory.foundationpr.org/"
SELF = BASE + "data/" + NAME
REPORT = "https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/issues/new?template=wrong-figure.yml"   # REPORT_URL of site/js/common.js
STANDARD = "https://www.w3.org/TR/vocab-dcat-3/"
MEDIA = "http://www.iana.org/assignments/media-types/"      # the form DCAT 3 uses in its examples
MEDIA_TYPES = {"json": "application/json", "geojson": "application/geo+json", "png": "image/png"}   # .bin and .pmtiles: no type stated
FREQ = "http://purl.org/cld/freq/"
FREQUENCY = {"daily": "daily", "weekly": "weekly", "monthly": "monthly", "annual": "annual", "as-needed": "irregular"}   # snapshot, static: none
LANGUAGES = ["http://id.loc.gov/vocabulary/iso639-1/en", "http://id.loc.gov/vocabulary/iso639-1/es"]

CONTEXT = {
    "dcat": "http://www.w3.org/ns/dcat#",
    "dcterms": "http://purl.org/dc/terms/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "foaf": "http://xmlns.com/foaf/0.1/",
    "prov": "http://www.w3.org/ns/prov#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "vcard": "http://www.w3.org/2006/vcard/ns#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "title": {"@id": "dcterms:title", "@container": "@language"},
    "description": {"@id": "dcterms:description", "@container": "@language"},
    "label": {"@id": "rdfs:label", "@container": "@language"},
    "keyword": {"@id": "dcat:keyword", "@container": "@language"},
    "identifier": "dcterms:identifier",
    "issued": {"@id": "dcterms:issued", "@type": "xsd:date"},
    "modified": {"@id": "dcterms:modified", "@type": "xsd:date"},
    "version": "dcat:version",
    "dataset": "dcat:dataset",
    "distribution": "dcat:distribution",
    "downloadURL": {"@id": "dcat:downloadURL", "@type": "@id"},
    "mediaType": {"@id": "dcat:mediaType", "@type": "@id"},
    "byteSize": {"@id": "dcat:byteSize", "@type": "xsd:nonNegativeInteger"},
    "landingPage": {"@id": "dcat:landingPage", "@type": "@id"},
    "contactPoint": {"@id": "dcat:contactPoint", "@type": "@id"},
    "publisher": {"@id": "dcterms:publisher", "@type": "@id"},
    "publisherName": "dc:publisher",
    "rights": {"@id": "dcterms:rights", "@type": "@id"},
    "accrualPeriodicity": {"@id": "dcterms:accrualPeriodicity", "@type": "@id"},
    "spatial": {"@id": "dcterms:spatial", "@type": "@id"},
    "temporal": "dcterms:temporal",
    "startDate": {"@id": "dcat:startDate", "@type": "xsd:gYear"},
    "endDate": {"@id": "dcat:endDate", "@type": "xsd:gYear"},
    "language": {"@id": "dcterms:language", "@type": "@id"},
    "conformsTo": {"@id": "dcterms:conformsTo", "@type": "@id"},
    "wasDerivedFrom": {"@id": "prov:wasDerivedFrom", "@type": "@id"},
    "provenance": "dcterms:provenance",
    "homepage": {"@id": "foaf:homepage", "@type": "@id"},
    "page": {"@id": "foaf:page", "@type": "@id"},
    "fn": "vcard:fn",
    "hasURL": {"@id": "vcard:hasURL", "@type": "@id"},
}

# The catalog's own words. Everything else in the file comes from the registers.
TITLE = {"en": "PR Data Observatory: catalog of published data files", "es": "Observatorio de Datos de PR: catálogo de los archivos de datos publicados"}
ABOUT = {"en": "The files of figures and map layers that the PR Data Observatory of Foundation for Puerto Rico publishes, each with the sources it was "
               "made from. Generated from the Observatory's inventory of published files, its data contract and its register of sources.",
         "es": "Los archivos de cifras y capas de mapa que publica el Observatorio de Datos de PR de Foundation for Puerto Rico, cada uno con las fuentes "
               "de las que se hizo. Se genera a partir del inventario de archivos publicados del Observatorio, su contrato de datos y su registro de fuentes."}
RIGHTS = {"en": "This file holds data from the sources named as its origins. The license or terms that each source states apply to its data. "
                "Foundation for Puerto Rico has not stated a license for its own figures and text.",
          "es": "Este archivo tiene datos de las fuentes que se nombran como su origen. A los datos de cada fuente les aplican la licencia o los términos "
                "que esa fuente indica. Foundation for Puerto Rico no ha indicado una licencia para sus propias cifras y textos."}
CONTACT = "PR Data Observatory, Foundation for Puerto Rico"
PUBLISHER = "Foundation for Puerto Rico"
COUNTS = {"en": "{records} records and {fields} fields.", "es": "{records} registros y {fields} campos."}


def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _node(name):
    return f"{SELF}#{name}"


def source_id(sid):
    return f"{BASE}dictionary.html#src-{sid}"


def _resolve(sid, sources):
    """The id of a source's record: a contract record may name a source by its other id (sources.json, "_aliases")."""
    return sid if sid in sources else (sources.get("_aliases") or {}).get(sid, sid)


def describe(title, row, lang):
    """The description of a dataset: what its contract record says it holds and, where the inventory counts them, its records and fields."""
    text = str(title or "").strip()
    if isinstance(row.get("records"), int) and isinstance(row.get("fields"), int) and row["records"] > 0:
        text = f"{text.rstrip('.')}. " + COUNTS[lang].format(records=f"{row['records']:,}", fields=f"{row['fields']:,}")
    return text


def dataset(row, rec, sources, domain_names):
    """One published file as a dcat:Dataset with one dcat:Distribution. `row` is its row of the inventory, `rec` its contract record."""
    name = row["file"]
    d = {"@id": _node(rec["id"]), "@type": "dcat:Dataset", "identifier": rec["id"],
         "title": {"en": row.get("title"), "es": row.get("title_es") or row.get("title")},
         "description": {"en": describe(row.get("title"), row, "en"), "es": describe(row.get("title_es") or row.get("title"), row, "es")}}
    names = [domain_names[x] for x in row.get("domains") or [] if x in domain_names]
    if names:
        d["keyword"] = {"en": [n["en"] for n in names], "es": [n["es"] for n in names]}
    if row.get("first_published"):
        d["issued"] = row["first_published"]
    if row.get("last_updated"):
        d["modified"] = row["last_updated"]
    if row.get("versions"):
        d["version"] = str(row["versions"])
    if rec.get("cadence") in FREQUENCY:
        d["accrualPeriodicity"] = FREQ + FREQUENCY[rec["cadence"]]
    years = row.get("years")
    if isinstance(years, list) and len(years) == 2 and all(isinstance(y, int) for y in years):
        d["temporal"] = {"@type": "dcterms:PeriodOfTime", "startDate": str(years[0]), "endDate": str(years[1])}
    d["landingPage"] = BASE + "data-management.html"
    d["contactPoint"] = _node("contact")
    d["publisher"] = _node("publisher")
    made = []
    for sid in rec.get("sources") or []:
        k = _resolve(sid, sources)
        if isinstance(sources.get(k), dict) and source_id(k) not in made:
            made.append(source_id(k))
    if made:
        d["wasDerivedFrom"] = made
    dist = {"@type": "dcat:Distribution", "downloadURL": BASE + "data/" + name}
    kind = MEDIA_TYPES.get(name.rsplit(".", 1)[-1])
    if kind:
        dist["mediaType"] = MEDIA + kind
    if isinstance(row.get("bytes"), int):
        dist["byteSize"] = row["bytes"]
    dist["rights"] = _node("rights")
    d["distribution"] = [dist]
    return d


def source(sid, s):
    """A source as the thing a dataset was derived from: its name, its publisher, its page, what its publisher states about reuse and, where
    the register states it, its lineage: the path the figures took and which other source reports the same thing (in English, as written)."""
    n = {"@id": source_id(sid), "@type": "prov:Entity", "title": {"en": s.get("name")}}
    if s.get("publisher"):
        n["publisherName"] = s["publisher"]
    if str(s.get("url") or "").startswith("http"):
        n["page"] = s["url"]
    if s.get("licence"):
        r = {"@type": "dcterms:RightsStatement", "label": {"en": s["licence"]}}
        if str(s.get("licence_url") or "").startswith("http"):
            r["page"] = s["licence_url"]
        n["rights"] = r
    lineage = s.get("lineage")
    if isinstance(lineage, dict) and str(lineage.get("en") or "").strip():
        n["provenance"] = {"@type": "dcterms:ProvenanceStatement", "label": {"en": lineage["en"].strip()}}
    return n


def build(reg, records=None, sources=None):
    """The catalog from the inventory `reg` (registry.build), the contract records by file and the register of sources."""
    records = {r["file"]: r for r in _load(SRC / "datasets.json")["datasets"]} if records is None else records
    sources = _load(SRC / "sources.json") if sources is None else sources
    rows = [r for r in reg.get("files", []) if r.get("kind") == "data" and r["file"] in records]
    sets = [dataset(r, records[r["file"]], sources, reg.get("domain_names") or {}) for r in rows]
    used = []
    for d in sets:
        used += [i for i in d.get("wasDerivedFrom", []) if i not in used]
    by_iri = {source_id(sid): (sid, s) for sid, s in sources.items() if isinstance(s, dict) and not sid.startswith("_")}
    cat = {"@id": SELF, "@type": "dcat:Catalog", "title": TITLE, "description": ABOUT, "publisher": _node("publisher"), "homepage": BASE,
           "language": LANGUAGES, "conformsTo": STANDARD, "spatial": _node("puerto-rico")}
    days = sorted(d["modified"] for d in sets if d.get("modified"))
    if days:
        cat["modified"] = days[-1]
    cat["dataset"] = sets
    graph = [cat,
             {"@id": _node("publisher"), "@type": "foaf:Organization", "label": {"en": PUBLISHER, "es": PUBLISHER}},
             {"@id": _node("contact"), "@type": "vcard:Kind", "fn": CONTACT, "hasURL": REPORT},
             {"@id": _node("rights"), "@type": "dcterms:RightsStatement", "label": RIGHTS, "page": BASE + "governance.html"},
             {"@id": _node("puerto-rico"), "@type": "dcterms:Location", "label": {"en": "Puerto Rico", "es": "Puerto Rico"}}]
    graph += [source(*by_iri[i]) for i in sorted(used)]
    return {"@context": CONTEXT, "@graph": graph}


def text(doc):
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def current(reg):
    """True when the published catalog is what the inventory gives."""
    try:
        return OUT.read_text(encoding="utf-8") == text(build(reg))
    except OSError:
        return False


def write(reg):
    """Write the catalog when it differs. Returns True when the file was written."""
    if current(reg):
        return False
    OUT.write_text(text(build(reg)), encoding="utf-8", newline="\n")
    return True


def summary(doc):
    cat = doc["@graph"][0]
    return {"datasets": len(cat["dataset"]), "sources": sum(1 for n in doc["@graph"] if n.get("@type") == "prov:Entity"), "modified": cat.get("modified")}


def main(argv=None):
    doc = _load(OUT)
    s = summary(doc)
    print(f"{NAME}: {s['datasets']} datasets made from {s['sources']} sources; last change of a file on {s['modified']}; {OUT.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
