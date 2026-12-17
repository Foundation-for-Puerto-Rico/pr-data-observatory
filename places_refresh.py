"""Rebuild only the tourism places from an Overture release (the refresh unit `places`, about 10 minutes).

A new Overture release changes the places and nothing else, so this runs the place steps of build.py and writes only what they feed:

  places.json           the places (places_privacy.py decides what is drawn; the withheld rows are masked)
  place_access.json     the transit columns of each place, in the order of places.json
  municipalities.json   the place fields of each municipio (counts, flood and protected land, transit access, land use); every other field is kept
  barrios.geojson       the place counts of each barrio; the outlines and every other property are kept
  meta.json             the place counts, the access summary, the Overture release and the day of its download (`places`); the label and the date
                        of the last full build stay, as with every other refresh unit
  tourism_supply.json, tourism_places.json   the Knowledge Area page "Tourism supply" (tourism_supply.py)
  tourism_change.json   the release's counts by municipio and type, added to those of the earlier releases (tourism_change.py)

Every other file stays as the last build or its own refresh wrote it. The stops, the operators and the roads are read from site/data as published
(the nightly transit refresh keeps them current), the flood zones, protected areas, outlines, barrios and land-use plan from cache/ (downloaded when
missing, as in build.py).

    python places_refresh.py                 # from cache/overture_pr_places.geojson
    python places_refresh.py --download      # first download the newest Overture release into the cache (overturemaps, as build.py --refresh)
    python places_refresh.py --source FILE   # from another copy of the download (an earlier release, kept for comparison)
    python places_refresh.py --dry           # count and compare with the published files, write nothing

Licences: Overture's Places theme is CDLA-Permissive-2.0, Apache 2.0 (Foursquare) and CC0 1.0 (AllThePlaces), record by record. The run stops when a
record carries a licence that is not on that list (docs/overture-licences.md), so a change of terms never reaches the site unread.
"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import place_codes

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
OUT = ROOT / "site" / "data"
SOURCE = CACHE / "overture_pr_places.geojson"

# the licences Overture lists for the Places theme (https://docs.overturemaps.org/attribution/, read 2026-12-11); site/licenses/ holds their texts
LICENCES = {"CDLA-Permissive-2.0", "Apache-2.0", "CC0-1.0"}
LICENCE_NAMES = {"CDLA-Permissive-2.0": "Community Data License Agreement - Permissive - Version 2.0", "Apache-2.0": "Apache License, Version 2.0",
                 "CC0-1.0": "CC0 1.0 Universal (public domain dedication)"}
LICENCE_NAMES_ES = {**LICENCE_NAMES, "CC0-1.0": "CC0 1.0 Universal (dedicación al dominio público)"}
# the names of the contributors as Overture's attribution page writes them; `source` in places.json holds the key
SOURCE_NAMES = {"meta": "Meta", "Microsoft": "Microsoft", "Foursquare": "Foursquare", "AllThePlaces": "AllThePlaces", "DAC": "DAC", "PinMeTo": "PinMeTo",
                "Uberall": "Uberall", "OpenTravel": "OpenTravel Alliance", "Krick": "Krick", "RenderSEO": "RenderSEO", "BrightQuery": "BrightQuery", "Birdeye": "Birdeye"}
LICENCE_DIR = ROOT / "site" / "licenses"
NOTICE = "OVERTURE-PLACES-NOTICE.txt"
# the official texts, by SHA-256 of the file with LF line ends (the notices are FPR's and Foursquare's own text: not pinned here)
LICENCE_TEXTS = {"CDLA-Permissive-2.0.txt": "4531a67d443284d93ffed0803df5b10634aff21c3d77e381f2d48af01d875868", "Apache-2.0.txt": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30", "CC0-1.0.txt": "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499", "FOURSQUARE-NOTICE.txt": None}
# what municipality_stats(), access.municipality_fields() and build_landuse() write: the place fields of a municipio
BARRIO_COUNTS = ("assets", "sfha", "transit", "lodging", "acc_cur400", "acc_freq400", "acc_walk400", "acc_wfreq400", "assets_per_km2")


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def dump(name, data):
    data = place_codes.apply(name, data)   # the Census code beside each municipio name (place_codes.FILES)
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {name}")


def release_of(source):
    """(release, day of the download) from the state file the overturemaps tool leaves beside its download, or (None, None)."""
    state = Path(str(source) + ".state")
    if not state.exists():
        return None, None
    s = json.loads(state.read_text(encoding="utf-8"))
    return s.get("last_release"), (s.get("last_run") or "")[:10] or None


def licence_census(raw):
    """Records by the dataset and licence of their first source, and every licence any source entry names."""
    first, every = Counter(), Counter()
    for ft in raw["features"]:
        src = ft["properties"].get("sources") or []
        first[(src[0].get("dataset"), src[0].get("license")) if src else (None, None)] += 1
        for s in src:
            every[s.get("license")] += 1
    return first, every


def licence_problems(raw):
    first, every = licence_census(raw)
    return [f"{n:,} source entries carry the licence {lic!r}, which is not on the list of docs/overture-licences.md: read its terms before publishing"
            for lic, n in sorted(every.items(), key=str) if lic not in LICENCES]


def published_sources(places):
    """The published listings by the dataset Overture names first and its licence, most first: [dataset, licence, listings] (meta.json and the notice)."""
    c = Counter((p.get("source"), p.get("source_license")) for p in places)
    return [[k[0], k[1], n] for k, n in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0])))]


def notice(doc):
    """The text of site/licenses/OVERTURE-PLACES-NOTICE.txt from meta.json's `places` block: who the records come from, under which licence, what FPR
    changed and what someone who copies the list has to do. English, then Spanish."""
    rows = doc["by_source"]
    total = sum(r[2] for r in rows)
    w = max(len(SOURCE_NAMES.get(r[0], str(r[0]))) for r in rows)

    def table(names):
        return "\n".join(f"  {SOURCE_NAMES.get(r[0], str(r[0])).ljust(w)}  {r[2]:>7,}  {names.get(r[1], str(r[1]))}" for r in rows)

    en = f"""Places from the Overture Maps Foundation in the PR Data Observatory
Licences, credits and how to reuse the data

WHAT THIS NOTICE COVERS

The PR Data Observatory (Foundation for Puerto Rico) publishes a list of
tourism places of Puerto Rico in two files: data/places.json and
data/tourism_places.json. The records come from the Places theme of the
Overture Maps Foundation (overturemaps.org), release {doc["release"]},
downloaded on {doc["accessed"]}.

WHO THE RECORDS COME FROM, AND UNDER WHICH LICENCE

Overture joins records from several contributors. Each record keeps its own
licence. Of the {total:,} listings published:

{table(LICENCE_NAMES)}

In data/places.json the field "source" names the contributor of each record.
The full texts are in this folder: CDLA-Permissive-2.0.txt, Apache-2.0.txt and
CC0-1.0.txt. Foursquare's notice is in FOURSQUARE-NOTICE.txt.

Two more files, data/private_schools.geojson and data/libraries.geojson, take
from these records only the point of each private school and each public
library. Their fields "by" and "lic" name the contributor and the licence of
the record.

WHAT FOUNDATION FOR PUERTO RICO CHANGED

- It kept only the records inside a box around Puerto Rico that fit its four
  tourism categories, and folded duplicate listings into one.
- It gave each record a category and a type, and added the municipio, the
  barrio, the flood zone, the protected area, the land-use class and the
  distance to public transit of its point.
- It removed websites, telephone numbers, e-mail addresses and social-media
  links, and kept only whether a record had one.
- It removed the name and the location of private homes, holiday rentals and
  sensitive sites.

IF YOU COPY OR SHARE THE LIST OF PLACES

1. Give credit: "Overture Maps Foundation, overturemaps.org", with the release
   or the date, and "PR Data Observatory, Foundation for Puerto Rico". For
   Foursquare records, keep "(c) Foursquare Labs, Inc." and its notice.
2. Pass on this folder with the data, or a link to it: the three licence
   texts and Foursquare's notice.
3. Say what you changed.

The data come as they are, with no warranty of any kind.

IF YOU USE ONLY COUNTS, CHARTS OR MAPS MADE FROM THE LIST

The CDLA-Permissive-2.0 sets no conditions on the results of an analysis
(its section 3). Please still credit the PR Data Observatory and the Overture
Maps Foundation.

This notice is a summary in plain language. It is not legal advice. The
licence texts govern.
"""
    es = f"""Lugares de Overture Maps Foundation en el Observatorio de Datos de PR
Licencias, créditos y cómo reutilizar los datos

QUÉ CUBRE ESTE AVISO

El Observatorio de Datos de PR (Foundation for Puerto Rico) publica una lista
de lugares turísticos de Puerto Rico en dos archivos: data/places.json y
data/tourism_places.json. Los registros vienen del tema Places de Overture
Maps Foundation (overturemaps.org), versión {doc["release"]}, descargada el
{doc["accessed"]}.

DE QUIÉN VIENEN LOS REGISTROS Y BAJO QUÉ LICENCIA

Overture une registros de varios contribuyentes. Cada registro conserva su
propia licencia. De los {total:,} listados publicados:

{table(LICENCE_NAMES_ES)}

En data/places.json, el campo "source" nombra al contribuyente de cada
registro. Los textos completos están en esta carpeta, en inglés, su idioma
oficial: CDLA-Permissive-2.0.txt, Apache-2.0.txt y CC0-1.0.txt. El aviso de
Foursquare está en FOURSQUARE-NOTICE.txt.

Otros dos archivos, data/private_schools.geojson y data/libraries.geojson,
toman de estos registros solo el punto de cada escuela privada y de cada
biblioteca pública. Sus campos "by" y "lic" nombran al contribuyente y la
licencia del registro.

QUÉ CAMBIÓ FOUNDATION FOR PUERTO RICO

- Conservó solo los registros dentro de un recuadro alrededor de Puerto Rico
  que caen en sus cuatro categorías turísticas, y unió los listados
  duplicados en uno.
- Dio a cada registro una categoría y un tipo, y añadió el municipio, el
  barrio, la zona de inundación, el área protegida, la clase de uso de suelo
  y la distancia al transporte público de su punto.
- Quitó sitios web, números de teléfono, correos electrónicos y enlaces a
  redes sociales, y conservó solo si el registro tenía alguno.
- Quitó el nombre y la ubicación de hogares privados, alquileres vacacionales
  y lugares sensibles.

SI USTED COPIA O COMPARTE LA LISTA DE LUGARES

1. Dé crédito: "Overture Maps Foundation, overturemaps.org", con la versión o
   la fecha, y "Observatorio de Datos de PR, Foundation for Puerto Rico". En
   los registros de Foursquare, conserve "(c) Foursquare Labs, Inc." y su
   aviso.
2. Entregue esta carpeta junto con los datos, o un enlace a ella: los tres
   textos de licencia y el aviso de Foursquare.
3. Indique qué cambió.

Los datos se ofrecen tal como están, sin garantía de ningún tipo.

SI USTED USA SOLO CONTEOS, GRÁFICAS O MAPAS HECHOS CON LA LISTA

La CDLA-Permissive-2.0 no pone condiciones a los resultados de un análisis
(su sección 3). Aun así, dé crédito al Observatorio de Datos de PR y a
Overture Maps Foundation.

Este aviso es un resumen en lenguaje sencillo. No es asesoría legal. Rigen
los textos de las licencias.
"""
    return en + "\n" + "=" * 70 + "\n\n" + es


def problems(data_dir=OUT, licence_dir=LICENCE_DIR):
    """What keeps FPR or a reader from following the licences: a licence text that is missing or changed, a notice that no longer says what the
    data hold, a source with a licence that is not on the list, or counts that do not follow places.json."""
    import hashlib
    out = []
    for name, sha in LICENCE_TEXTS.items():
        f = Path(licence_dir) / name
        if not f.exists():
            out.append(f"site/licenses/{name} is missing")
        elif sha and hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != sha:
            out.append(f"site/licenses/{name} is not the official text (its SHA-256 changed)")
    meta = json.loads((Path(data_dir) / "meta.json").read_text(encoding="utf-8"))
    doc = meta.get("places")
    if not doc:
        return out + ["meta.json has no `places` block (the Overture release, the day of the download and the listings by source)"]
    if not doc.get("release") or not doc.get("accessed"):
        out.append("meta.json: the Overture release or the day of the download is missing")
    places = json.loads((Path(data_dir) / "places.json").read_text(encoding="utf-8"))
    have = Counter(p.get("source") for p in places)
    said = {r[0]: r[2] for r in doc["by_source"]}
    if dict(have) != said:
        out.append(f"meta.json: the listings by source ({said}) are not those of places.json ({dict(have)})")
    for src, lic, _ in doc["by_source"]:
        if lic not in LICENCES:
            out.append(f"meta.json: source {src!r} carries the licence {lic!r}, which is not on the list of docs/overture-licences.md")
        if src not in SOURCE_NAMES:
            out.append(f"source {src!r} has no name in places_refresh.SOURCE_NAMES (the notice would show the raw key)")
    f = Path(licence_dir) / NOTICE
    if not f.exists():
        out.append(f"site/licenses/{NOTICE} is missing")
    elif f.read_text(encoding="utf-8").replace("\r\n", "\n") != notice(doc):
        out.append(f"site/licenses/{NOTICE} no longer says what meta.json holds: run python places_refresh.py --notice")
    return out


def build(source=SOURCE, write=True, release=None, accessed=None):
    import access
    import build as B
    import landuse
    import places_privacy
    import tourism_supply
    import walknet

    source = Path(source)
    print(f"Overture places: {source}")
    raw = json.loads(source.read_text(encoding="utf-8"))
    bad = licence_problems(raw)
    if bad:
        raise SystemExit("places_refresh: " + "; ".join(bad))
    rel, day = release_of(source)
    release, accessed = release or rel, accessed or day
    places, dropped = B.parse_places(raw)
    print(f"  {len(raw['features']):,} places in bbox -> {len(places):,} tourism-relevant listings")
    places, dup_count = B.dedup(places)
    rv = places_privacy.load_review()
    places_privacy.classify(places, rv)
    not_tourism = Counter(p["withheld"] for p in places if places_privacy.not_tourism(p, rv))
    places = [p for p in places if not places_privacy.not_tourism(p, rv)]
    withheld = Counter(p["withheld"] for p in places if p["withheld"])
    print(f"  duplicates folded {dup_count:,}; not tourism {sum(not_tourism.values()):,}; {len(places):,} places; counted but not drawn {sum(withheld.values()):,} "
          f"({', '.join(f'{k} {v:,}' for k, v in withheld.most_common())})")

    flood, protected = B.step_flood(False), B.step_protected(False)
    census, shore = B.step_census(False), B.step_census_shoreline(False)
    locate = B.make_muni_locator(shore)
    for p in places:
        m = locate(p["lat"], p["lng"])
        p["municipality"], p["region"] = m, B.REGION_BY_MUNI.get(m, "")
    B.point_flags(places, flood, protected)
    place_stats, _ = B.municipality_stats(places, census)
    stats = load("municipalities.json")
    for n, s in place_stats.items():
        stats[n].update(s)

    print("Transit access (the published stops, operators and roads)")
    stops, ops = load("transport.json"), load("operators.json")
    as_of = date.fromisoformat(ops["built"])
    res = access.compute(places, stops, ops["operators"], as_of, net=walknet.load())
    access.legacy_fields(places, res)
    access.municipality_fields(stats, places, res, stops, as_of)
    for i, p in enumerate(places):
        if p["withheld"] and res.hub400[i]:
            p["hub_400m"] = True

    print("Land use and barrios")
    _, landuse_meta = landuse.build_landuse(CACHE, False, places, stats, lambda n: B.MUNI_BY_NORM.get(B.norm(n)))
    geoid_by_name = {}
    for ft in census["features"]:
        n = B.MUNI_BY_NORM.get(B.norm(re.sub(r"\s+Municipio$", "", ft["properties"].get("NAME", ""))))
        if n:
            geoid_by_name[n] = ft["properties"].get("GEOID")
    fips_to_muni = {g[:5]: n for n, g in geoid_by_name.items()}
    barrios_new, _ = landuse.build_barrios(CACHE, False, places, fips_to_muni.get, res)
    counts = {ft["properties"]["geoid"]: ft["properties"] for ft in barrios_new["features"]}
    barrios = load("barrios.geojson")
    missing = [ft["properties"]["geoid"] for ft in barrios["features"] if ft["properties"]["geoid"] not in counts]
    if missing or len(counts) != len(barrios["features"]):
        raise SystemExit(f"places_refresh: the barrios of the cache and of barrios.geojson differ ({len(counts)} against {len(barrios['features'])}; missing {missing[:5]})")
    for ft in barrios["features"]:
        new = counts[ft["properties"]["geoid"]]
        for k in BARRIO_COUNTS:
            if k in new:
                ft["properties"][k] = new[k]

    meta = load("meta.json")
    core = [p for p in places if p["type"] != "Places of Worship" and p["confidence"] >= B.MIN_CONF]
    meta["counts"].update({
        "overture_places_in_bbox": len(raw["features"]), "tourism_places": len(core),
        "tourism_places_all_confidence": sum(1 for p in places if p["type"] != "Places of Worship"),
        "listings_total": len(places), "duplicates_folded": dup_count, "not_tourism_dropped": sum(not_tourism.values()),
        "worship_places": sum(1 for p in places if p["type"] == "Places of Worship")})
    meta["places"] = {"release": release, "accessed": accessed, "built": date.today().isoformat(), "by_source": published_sources(places), "licence_texts": "licenses/", "notice": f"licenses/{NOTICE}"}
    meta["sources"]["overture"] = B.SOURCES["overture"]
    meta["landuse"]["places_on_protected_land"] = landuse_meta["places_on_protected_land"]
    meta["transport"]["places_near_transit"] = sum(1 for p in core if p.get("transit_400m"))
    meta["taxonomy_dropped_top"] = dropped.most_common(25)
    meta["access"] = access.island_summary(places, res, ops["operators"], as_of)

    rows = [places_privacy.public_row(p) for p in places]
    order = places_privacy.publish_order(rows)
    rows = [rows[i] for i in order]
    cols = places_privacy.permute_columns(places_privacy.coarsen_columns(access.columns_doc(res, meta["generated_at"]), places), order)

    old = load("places.json")
    old_core = sum(1 for p in old if p.get("type") != "Places of Worship" and (p.get("confidence") or 0) >= B.MIN_CONF)
    old_ids, new_ids = {p["oid"] for p in old if p.get("oid")}, {p["oid"] for p in rows if p.get("oid")}
    print(f"Compared with the published places: {len(old):,} -> {len(rows):,} listings; counted {old_core:,} -> {len(core):,}; "
          f"drawn ids kept {len(old_ids & new_ids):,}, new {len(new_ids - old_ids):,}, gone {len(old_ids - new_ids):,}")
    print(f"  release {release}, downloaded {accessed}; published listings by first source: {', '.join(f'{k} {n:,} ({lic})' for k, lic, n in published_sources(places))}")
    if not write:
        return {"places": rows, "stats": stats, "barrios": barrios, "meta": meta, "access": cols}
    print("Writing site/data")
    dump("places.json", rows)
    dump("place_access.json", cols)
    dump("municipalities.json", stats)
    dump("barrios.geojson", barrios)
    dump("meta.json", meta)
    write_notice(meta["places"])
    tourism_supply.build()
    import tourism_change
    tourism_change.record(release, accessed, len(raw["features"]), places)   # the dated count of this release, beside the earlier ones (decision 131, step 7)
    return {"places": rows, "stats": stats, "barrios": barrios, "meta": meta, "access": cols}


def write_notice(doc):
    (LICENCE_DIR / NOTICE).write_text(notice(doc), encoding="utf-8", newline="\n")
    print(f"  wrote site/licenses/{NOTICE}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--download", action="store_true", help="download the newest Overture release into the cache first")
    ap.add_argument("--source", default=None, help="another copy of the download")
    ap.add_argument("--dry", action="store_true", help="count and compare, write nothing")
    ap.add_argument("--check", action="store_true", help="exit 1 when a licence text or the notice is missing or stale, or the counts by source do not follow places.json")
    ap.add_argument("--notice", action="store_true", help="only rewrite the notice of site/licenses/ from meta.json")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if args.check:
        bad = problems()
        print("\n".join(bad) if bad else "places_refresh: the licence texts, the notice and the counts by source are in order")
        return 1 if bad else 0
    if args.notice:
        write_notice(load("meta.json")["places"])
        return 0
    if args.download:
        import build as B
        B.step_overture(True)
    build(args.source or SOURCE, write=not args.dry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
