"""Birds of Puerto Rico for the PR Data Observatory: what birdwatchers report, counted by municipio and by month, from the eBird Observation Dataset
as GBIF publishes it, and the list of sensitive species that no published file may place. HANDOFF decision 130, step 1; docs/birds.md. The data of
the Knowledge Area page birds.html.

    python birds.py --refresh   # read GBIF's counts (facets, no records) and USFWS ECOS's list into cache/birds/, then build
    python birds.py             # build site/data/birds.json from the cache (no network)
    python birds.py --check     # the privacy rules on the published file (no network, nothing written; the tests run it), then, when the cache is
                                # here, rebuild from it and exit 1 when the published file is not what it gives

What is read (no key, no account):
  GBIF occurrence search API (api.gbif.org/v1/occurrence/search), with limit=0 and facets only: counts, never a record or a point. The dataset is
  the eBird Observation Dataset (EOD, Cornell Lab of Ornithology; datasetKey 4fa7b334-ce0d-4e88-aaae-2e0c138d049e; CC BY 4.0), which GBIF
  republishes once a year. In it, stateProvince is the municipio, eventID the checklist and locality the eBird location: the location and the
  observers are never read into a published file.
  GBIF dataset API: the edition's date, title, DOI and licence. GBIF species/match: the species key of each listed taxon.
  USFWS ECOS pullreports (ecos.fws.gov): every species or population the Endangered Species Act lists with a range in Puerto Rico. US Government
  work, public domain.
What is published (birds.json):
  For the last five full years of the edition: records, species and checklists for Puerto Rico and each of its 78 municipios; records, checklists
  and species by calendar month; records by year since 2000; the licences of every bird record GBIF holds for Puerto Rico in those years; the
  listed birds with their status and the checklists that report them in Puerto Rico as a whole; and the sensitive list (every listed taxon of Puerto Rico, with its
  GBIF species key) that birds.py --check and later layers use.
The rule (the proposal of 2026-12-09, decision 130): no published file carries a point, an eBird location or checklist id, an observer, or where
a sensitive species was seen at any level finer than Puerto Rico as a whole (step 4 adds the tourism regions).
"""

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "birds"
OUT = DATA / "birds.json"
GEO = DATA / "municipios.geojson"
EBIRD = "4fa7b334-ce0d-4e88-aaae-2e0c138d049e"
AVES = 212   # GBIF's key of the class Aves
API = "https://api.gbif.org/v1"
ECOS = ("https://ecos.fws.gov/ecp/pullreports/catalog/species/report/species/export?format=json&columns="
        + urllib.parse.quote("/species@cn,sn,status,desc,listing_date,gn") + "&filter=" + urllib.parse.quote("/species/range_state@abbrev = 'PR'"))
LISTED = ("Endangered", "Threatened", "Proposed Endangered", "Proposed Threatened")
UA = {"User-Agent": "Mozilla/5.0 (pr-data-observatory open-data build)"}
FIRST_YEAR_SHOWN = 2000
SOURCES = {
    "gbif_ebird": {"name": "eBird Observation Dataset (Cornell Lab of Ornithology), through GBIF.org", "url": "https://doi.org/10.15468/aomfnb",
                   "license": "CC BY 4.0; cite the eBird Observation Dataset and GBIF.org",
                   "note": "Counts by municipio, month and year from GBIF's occurrence search (facets); no record, point, location or observer is published."},
    "gbif": {"name": "GBIF.org occurrence search API", "url": "https://www.gbif.org/developer/occurrence", "license": "Each record keeps its own licence: CC0 1.0, CC BY 4.0 or CC BY-NC 4.0",
             "note": "The licences of every bird record GBIF holds for Puerto Rico in the same years."},
    "usfws_ecos": {"name": "US Fish and Wildlife Service, ECOS: species listed under the Endangered Species Act with a range in Puerto Rico",
                   "url": "https://ecos.fws.gov/ecp/report/species", "license": "US Government work (no US copyright)",
                   "note": "The sensitive list: every endangered, threatened or proposed taxon of Puerto Rico."},
}


def log(*a):
    print(*a, flush=True)


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception as e:   # GBIF answers a burst with a 429 or a reset now and then
            if k == tries - 1:
                raise
            log(f"  retry {k + 1} ({e}): {url[:120]}")
            time.sleep(3 * (k + 1))


def search(**q):
    """One occurrence search with limit=0; q values may be lists (repeated parameters)."""
    pairs = [("limit", 0), ("country", "PR"), ("occurrenceStatus", "PRESENT")]
    for k, v in q.items():
        pairs += [(k, x) for x in (v if isinstance(v, (list, tuple)) else [v])]
    return get(f"{API}/occurrence/search?" + urllib.parse.urlencode(pairs))


def facet(name, limit=1000, **q):
    """Every value of a facet and its count, paging past the first 1000 (GBIF stops at an offset of 10,000)."""
    out, off = {}, 0
    while True:
        d = search(facet=name, facetLimit=limit, facetOffset=off, **q)
        counts = d["facets"][0]["counts"] if d.get("facets") else []
        out.update({c["name"]: c["count"] for c in counts})
        if len(counts) < limit:
            return out
        off += limit
        if off >= 10000:
            raise SystemExit(f"birds: facet {name} of {q} has more than 10,000 values; split the query before going on")


def ecos_list():
    d = get(ECOS)
    cols = [c["id"] for c in d["meta"]["columns"]]
    rows = []
    for r in d["data"]:
        x = dict(zip(cols, r))
        sn = x["sn"]["value"] if isinstance(x["sn"], dict) else x["sn"]
        url = x["sn"].get("url") if isinstance(x["sn"], dict) else None
        rows.append({"en": x["cn"], "sci": sn, "status": x["status"], "entity": x["desc"], "listed": x["listing_date"], "group": x["gn"], "ecos": url})
    return rows


def species_key(sci):
    """The GBIF key of the species (a subspecies or variety is matched to its species, as eBird records it)."""
    m = get(f"{API}/species/match?" + urllib.parse.urlencode({"name": sci, "strict": "false"}))
    return m.get("speciesKey"), m.get("species"), m.get("matchType")


def refresh():
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = get(f"{API}/dataset/{EBIRD}")
    years = facet("year", limit=300, datasetKey=EBIRD)
    last = max(int(y) for y in years)
    if last >= date.today().year:   # a partial year in an edition: the five years end with the last full one
        last = date.today().year - 1
    y0 = last - 4
    per = f"{y0},{last}"
    ebird = dict(datasetKey=EBIRD, year=per)
    log(f"birds: edition of {meta.get('pubDate', '')[:10]}, years {min(years)} to {max(years)}; the page's years {y0} to {last}")
    munis = facet("stateProvince", limit=200, **ebird)
    total = search(**ebird)["count"]
    species_all = facet("speciesKey", **ebird)
    months = facet("month", limit=20, **ebird)
    jobs = {}
    with ThreadPoolExecutor(6) as ex:
        for m in munis:
            jobs[("sp", m)] = ex.submit(facet, "speciesKey", stateProvince=m, **ebird)
            for y in range(y0, last + 1):   # one year at a time keeps a municipio's checklists under GBIF's 10,000
                jobs[("ck", m, y)] = ex.submit(facet, "eventID", datasetKey=EBIRD, year=y, stateProvince=m)
        for mo in range(1, 13):
            jobs[("msp", mo)] = ex.submit(facet, "speciesKey", datasetKey=EBIRD, year=per, month=mo)
            for y in range(y0, last + 1):
                jobs[("mck", mo, y)] = ex.submit(facet, "eventID", datasetKey=EBIRD, year=y, month=mo)
        res = {k: f.result() for k, f in jobs.items()}
    lic_birds = facet("license", limit=20, taxonKey=AVES, year=per)
    ds_birds = search(taxonKey=AVES, year=per, datasetKey=EBIRD)["count"]
    ecos = ecos_list()
    for r in ecos:
        r["key"], r["species"], r["match"] = species_key(r["sci"]) if r["status"] in LISTED else (None, None, None)
    listed_birds = [r for r in ecos if r["group"] == "Birds" and r["status"] in LISTED]
    for r in listed_birds:
        r["records"] = search(taxonKey=r["key"], **ebird)["count"] if r["key"] else 0
        r["checklists"] = sum(len(facet("eventID", datasetKey=EBIRD, year=y, taxonKey=r["key"])) for y in range(y0, last + 1)) if r["key"] else 0
    cache = {
        "read": date.today().isoformat(), "period": [y0, last],
        "edition": {"key": EBIRD, "title": meta.get("title"), "published": (meta.get("pubDate") or "")[:10], "doi": meta.get("doi"), "license": meta.get("license")},
        "years": years, "total": total, "species": sorted(species_all), "months": months,
        "municipios": {m: {"records": n, "species": len(res[("sp", m)]), "checklists": sum(len(res[("ck", m, y)]) for y in range(y0, last + 1))} for m, n in munis.items()},
        "month_species": {str(mo): len(res[("msp", mo)]) for mo in range(1, 13)},
        "month_checklists": {str(mo): sum(len(res[("mck", mo, y)]) for y in range(y0, last + 1)) for mo in range(1, 13)},
        "licences_birds": lic_birds, "birds_from_ebird": ds_birds,
        "ecos": ecos, "listed_birds": [{k: r[k] for k in ("en", "sci", "status", "listed", "key", "records", "checklists")} for r in listed_birds],
    }
    (CACHE / "gbif.json").write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    log(f"  {total:,} records, {len(species_all)} species, {sum(v['checklists'] for v in cache['municipios'].values()):,} checklists, {len(munis)} municipios")


def assemble():
    c = json.loads((CACHE / "gbif.json").read_text(encoding="utf-8"))
    geo = json.loads(GEO.read_text(encoding="utf-8"))
    feats = sorted(geo["features"], key=lambda f: f["properties"]["municipality"])
    ids = [f["properties"]["GEOID"] for f in feats]
    names = [f["properties"]["municipality"] for f in feats]
    M = c["municipios"]
    missing = sorted(set(M) - set(names))
    if missing:
        raise SystemExit(f"birds: GBIF's municipios {missing} are not in municipios.geojson; read them before publishing")
    zero = {"records": 0, "species": 0, "checklists": 0}
    y0, y1 = c["period"]
    yrs = list(range(FIRST_YEAR_SHOWN, y1 + 1))
    sensitive = sorted(({"sci": r["sci"], "group": r["group"], "status": r["status"], "key": r["key"]} for r in c["ecos"] if r["status"] in LISTED),
                       key=lambda r: (r["group"], r["sci"]))
    lic = c["licences_birds"]
    doc = {
        "as_of": c["read"], "edition": c["edition"], "period": c["period"],
        "pr": {"records": c["total"], "species": len(c["species"]), "checklists": sum(v["checklists"] for v in M.values())},
        "months": {"records": [c["months"].get(str(m), 0) for m in range(1, 13)], "checklists": [c["month_checklists"][str(m)] for m in range(1, 13)],
                   "species": [c["month_species"][str(m)] for m in range(1, 13)]},
        "years": {"first": yrs[0], "records": [c["years"].get(str(y), 0) for y in yrs]},
        "municipios": {"ids": ids, "names": names, **{k: [M.get(n, zero)[k] for n in names] for k in ("records", "species", "checklists")}},
        "licences": {"birds": {k: lic.get(k, 0) for k in ("CC0_1_0", "CC_BY_4_0", "CC_BY_NC_4_0")}, "ebird": c["birds_from_ebird"]},
        "listed": [{"en": r["en"], "sci": r["sci"], "status": r["status"], "since": r["listed"], "checklists": r["checklists"]}   # a species is one record a checklist
                   for r in sorted(c["listed_birds"], key=lambda r: (-r["checklists"], r["sci"]))],
        "sensitive": {"rule": "never placed finer than Puerto Rico as a whole", "taxa": sensitive},
        "sources": SOURCES,
    }
    return doc


# --- the privacy rules --------------------------------------------------------------------------------------------------------------------------------
POINT_KEYS = {"lat", "lon", "lng", "latitude", "longitude", "decimallatitude", "decimallongitude", "coordinates", "geometry", "x", "y", "point", "locality",
              "locationid", "eventid", "recordedby", "observer", "observers", "checklist_id"}
EBIRD_IDS = re.compile(r"^(L\d{4,}|S\d{6,}|obsr\d+)$")
PLACE_SECTIONS = {"municipios", "regions", "hexagons", "places"}


def privacy_problems(doc):
    """What breaks the rule in a birds file: a list of sentences (empty when the file keeps it)."""
    bad = []
    sens = {t["key"] for t in (doc.get("sensitive") or {}).get("taxa", []) if t.get("key")}
    if len(sens) < 10:
        bad.append(f"the sensitive list has {len(sens)} species keys; ECOS lists more than 50 taxa in Puerto Rico")
    listed_names = {r["sci"] for r in doc.get("listed", [])}
    if any(t["group"] == "Birds" for t in (doc.get("sensitive") or {}).get("taxa", [])) and not listed_names:
        bad.append("the listed birds are missing")
    for r in doc.get("listed", []):   # the listed birds: Puerto Rico as a whole only
        extra = set(r) - {"en", "sci", "status", "since", "checklists"}
        if extra:
            bad.append(f"listed {r.get('sci')}: fields {sorted(extra)} beyond Puerto Rico's totals")

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if str(k).lower() in POINT_KEYS:
                    bad.append(f"{path}.{k}: a point, location, checklist or observer field")
                if EBIRD_IDS.match(str(k)):
                    bad.append(f"{path}.{k}: an eBird location, checklist or observer id as a key")
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            if len(x) == 2 and all(isinstance(v, (int, float)) for v in x) and any(17 < v < 19 for v in x) and any(-68 < v < -65 for v in x):
                bad.append(f"{path}: a pair of numbers in Puerto Rico's latitude and longitude")
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
        elif isinstance(x, str) and EBIRD_IDS.match(x):
            bad.append(f"{path}: an eBird location, checklist or observer id")

    walk(doc, "birds")
    for sec in PLACE_SECTIONS & set(doc):   # a section by place carries totals only, never which species (a later step that adds species by place extends this)
        extra = set(doc[sec]) - {"ids", "names", "records", "species", "checklists"} if isinstance(doc[sec], dict) else {"(not a table of totals)"}
        if extra:
            bad.append(f"{sec}: fields {sorted(extra)} beyond the totals by place")
        elif any(not isinstance(v, int) for k in ("records", "species", "checklists") for v in doc[sec].get(k, [])):
            bad.append(f"{sec}: a total that is not a whole number")
    return bad


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"))


def build(do_refresh=False, check=False):
    if check:
        bad = privacy_problems(json.loads(OUT.read_text(encoding="utf-8"))) if OUT.exists() else ["site/data/birds.json is missing"]
        for b in bad:
            log("  PRIVACY: " + b)
        if not (CACHE / "gbif.json").exists():
            log(f"birds: privacy rules {'broken' if bad else 'kept'}; cache/birds is missing, so the rebuild is not compared")
            return 1 if bad else 0
        same = {**json.loads(OUT.read_text(encoding="utf-8")), "built": None} == {**json.loads(dump(assemble())), "built": None}
        log(f"  birds.json: {'matches' if same else 'DIFFERS'}")
        return 1 if bad or not same else 0
    if do_refresh:
        refresh()
    if not (CACHE / "gbif.json").exists():
        log("birds: cache/birds is missing (python birds.py --refresh); nothing built")
        return 0
    doc = assemble()
    bad = privacy_problems(doc)
    if bad:
        raise SystemExit("birds: the file would break the privacy rule: " + "; ".join(bad))
    OUT.write_text(dump({"built": date.today().isoformat(), **doc}), encoding="utf-8", newline="\n")
    p = doc["pr"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {doc['period'][0]}-{doc['period'][1]}, {p['records']:,} records, {p['species']} species, "
        f"{p['checklists']:,} checklists; {len(doc['listed'])} listed birds; {len(doc['sensitive']['taxa'])} sensitive taxa")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="read GBIF's counts and ECOS's list first")
    ap.add_argument("--check", action="store_true", help="check the privacy rules and compare a rebuild with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
