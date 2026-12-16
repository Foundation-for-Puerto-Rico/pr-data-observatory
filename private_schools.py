"""Private schools in the federal E-Rate program for the PR Data Observatory, as a map layer (decision 136, D3).

    python private_schools.py            # build from cache/private_schools/ (reads USAC, and cache/overture_pr_places.geojson, when a cached file is missing)
    python private_schools.py --refresh  # read USAC again, and the Overture places of the cache (places_refresh.py --download brings a new release)
    python private_schools.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)
    python private_schools.py --review   # list the schools with no pin and the nearest names among Overture's places, for SAME

Which schools: USAC's open data (no key; Public Domain, as each dataset states).
  E-Rate Supplemental Entity Information   every active entity of type School in Puerto Rico that USAC marks as a private school
  E-Rate Recipient Details And Commitments the schools that each yearly request for discounts (FCC Form 471) names as recipients of the service
A registration stays active for years after a school stops taking part, so a school is in the layer only when a request of one of the two newest funding
years names it. Whether a request was funded, pending, denied or cancelled does not matter here, and no amount is read. A school that USAC also marks as a
charter school is left out: it is public.

Where they are: Overture Maps places, not USAC. USAC derives a school's coordinates from its address, and in Puerto Rico they are often wrong: against the
places of the same name, half were more than 900 m away (2026-12-15), while Overture's points and OpenStreetMap's agree within about 50 m. So a school is
drawn at the Overture place of the same name in the municipio of its address, and only there:
  same name    the same words once accents, punctuation, "Inc.", articles and the municipio's name at the end are set aside; or a pair read by a person (SAME)
  one place    places of that name more than 500 m apart are told apart by USAC's point (the one within 500 m of it); otherwise the school has no pin
A school with no pin is counted in its municipio. The pop-up and the note give both counts, so a place with few pins does not look like one with few schools.

Not drawn and not named, only counted: schools that USAC marks as juvenile justice or detention centers, names that places_privacy.py treats as sensitive
(homes for children, care and rehabilitation), and schools that report fewer than 10 students, which can be in a private home.

The queries never ask for contacts, telephones, e-mails, web pages or street addresses.

Writes site/data/private_schools.geojson: name (USAC's), municipio, geoid, students (as the school reported them), prek, year (the newest funding year of a
request), id (USAC's entity number) and by and lic (the contributor of the Overture place whose point it is, and its license). docs/private-schools.md.
"""
import json
import math
import re
import sys
from collections import Counter
from datetime import date
from difflib import SequenceMatcher

import essentials as es
import facilities as fa
import housing_series as hs
import places_privacy as pp
import places_refresh as pr

OUT_LAYER = hs.OUT / "private_schools.geojson"
CACHE = pr.CACHE / "private_schools"
ENTITIES = "https://opendata.usac.org/resource/7i5i-83qf.json"
REQUESTS = "https://opendata.usac.org/resource/avi8-svp9.json"
KEEP = ["entity_number", "entity_name", "status", "physical_city", "physical_county", "physical_state", "latitude", "longitude", "private_school", "charter_school", "pre_k",
        "juvenile_justice", "detention_center", "number_of_full_time_students"]
YEARS = 2            # the newest funding years whose requests count
FLOOR = 250          # fewer schools than this means a field or a code changed (2026-12-15: 363)
SMALL = 10           # a school that reports fewer students is counted, not drawn
MOST = 5000          # more students than this in one school is a slip of the form (one entry holds a whole program's enrollment): the figure is left out
ONE_PLACE_KM = 0.5
NEXT_DOOR_KM = 6.0   # a pair of SAME can stand in the neighboring municipio: postal towns do not follow the municipio lines
MIN_CONF = 0.5       # as essentials.py
LEGAL = set("inc corp llc co de la el los las del of y e en and the at pr puerto rico".split())
SHORT = {"ntra": "nuestra", "nstra": "nuestra", "sra": "senora", "sta": "santa", "sto": "santo", "dr": "doctor", "rev": "reverendo", "st": "saint"}
EDU = re.compile(r"school|educat|day_care|preschool|montessori|college|univers|learning|tutor")
NOT_EDU = re.compile(r"cloth|supply|supplies|driving|flight|cosmet|music_|cooking|team")
EDU_NAME = re.compile(r"colegio|academ|school|escuela|montessori|college|centro educ|learning|instituto")
# USAC entity -> the names of its Overture place, for pairs whose names differ: read one by one on 2026-12-15 (docs/private-schools.md)
SAME = {
    "157730": ("Academia Adventista Cuca Otero de Sabana LLana -Página Oficial",),
    "157734": ("Escuela Camino al Éxito",),
    "159166": ("Colegio y Noviciado Santa Maria del Camino",),
    "16057986": ("Colegio Rosa de Sarón",),
    "16060715": ("Young Ambassadors Academy and Preschool", "Young Ambassadors Academy & Preschool",),
    "16067362": ("Colegio Roque Díaz Tizol",),
    "16075413": ("Centro Sor Isolina Ferré",),
    "16076376": ("Today's Kids Bilingual Academy",),
    "16077600": ("SVC Ponce",),
    "16081209": ("Little Harvard Bilingual School",),
    "16081281": ("Christian Military Academy",),
    "17002244": ("Colegio Pasito A Paso",),
    "17007107": ("Rincón Christian Academy & Day Care",),
    "17014157": ("Colegio Cristiano Isabela, CCI", "Colegio Cristiano de Isabela",),
    "17014176": ("MDC Bilingual Academy",),
    "17021130": ("Tesoritos Day Care & Bilingual Academy",),
    "17021164": ("Academia CEIP Sanos",),
    "17021183": ("Lurgrea Central College Inc",),
    "17022762": ("MASIS School",),
    "17027648": ("Alondra Learning Academy",),
    "17029627": ("Radians School",),
    "17031404": ("Academia Pentecostal",),
    "17031580": ("Escuela Liceo Ponceño",),
    "17034172": ("Hl Christian Academy / Hl Day Care And School", "HL Christian Academy / HL Day Care and School",),
    "17034328": ("Innovation Learning",),
    "17037021": ("Big Steps Learning Center",),
    "17037193": ("We Are The Light Christian Academy",),
    "17037215": ("Colegio Cristiano Maranatha",),
    "17048417": ("Escuela Aurora Waldorf",),
    "185017": ("Academia Adventista Ponce Dr. Dennis Soto",),
    "199863": ("Thomas Alva Edison School",),
    "199871": ("Colegio Villas de Loíza",),
    "199878": ("Colegio Sagrado Corazon",),
    "200008": ("Academia Santa Teresita Naranjito, Página Oficial",),
    "200051": ("Colegio La Merced",),
    "200293": ("Colegio De La Inmaculada Santurce",),
    "200410": ("Colegio Nuestra Senora de la Providencia",),
    "200461": ("Colegio San Gabriel",),
    "200621": ("Academia Discipulos de Cristo",),
    "200704": ("Colegio Rosa-Bell",),
    "217319": ("Castillo Bilingual School",),
    "218973": ("Colegio Madelcar Recinto 2",),
    "224039": ("Colegio San Juan Apostol",),
    "232796": ("Academia Catolica San Joaquin Adjuntas",),
}
log = hs.log


def words(s):
    s = re.sub(r"\([^)]*\)", " ", str(s or ""))
    return [SHORT.get(w, w) for w in re.sub(r"[^a-z0-9 ]", " ", fa.norm(re.sub(r"['’`.]", "", s))).split()]


def key(s, municipio=""):
    """The words of a name that tell it apart, in order: without articles, legal forms and the municipio's name at the end."""
    w = [x for x in words(s) if x not in LEGAL]
    m = [x for x in words(municipio) if x not in LEGAL]
    if m and w[-len(m):] == m and len(w) > len(m) + 1:
        w = w[:-len(m)]
    return " ".join(w)


def km(a, b):
    return math.hypot((a[0] - b[0]) * 105.6, (a[1] - b[1]) * 110.7)


# ── Sources ──────────────────────────────────────────────────────────────────

def fetch_usac():
    rows = fa.get(ENTITIES, params={"$select": ",".join(KEEP), "$where": "physical_state='PR' AND entity_type='School' AND private_school='Yes' AND status='Active'",
                                    "$order": "entity_number", "$limit": 50000}).json()
    req = fa.get(REQUESTS, params={"$select": "ros_entity_number, max(funding_year) as year", "$where": "ros_physical_state='PR' AND ros_entity_type='School'",
                                   "$group": "ros_entity_number", "$order": "ros_entity_number", "$limit": 50000}).json()
    if not isinstance(rows, list) or not isinstance(req, list):
        raise SystemExit(f"private_schools: a USAC query failed: {str(rows)[:200]} {str(req)[:200]}")
    return {"read": date.today().isoformat(), "entities": [{k: r.get(k) for k in KEEP if r.get(k) not in (None, "")} for r in rows],
            "last_request": {r["ros_entity_number"]: int(r["year"]) for r in req}}


def read_overture():
    """The education places of the Overture download: [name, lon, lat, contributor, license]. Stops at a license that docs/overture-licences.md does not list."""
    if not pr.SOURCE.exists():
        raise SystemExit(f"private_schools: {pr.SOURCE} is missing (python places_refresh.py --download brings it)")
    release, accessed = pr.release_of(pr.SOURCE)
    out = []
    for f in json.loads(pr.SOURCE.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        name = (es._lit(p.get("names")) or {}).get("primary") or ""
        cat = (es._lit(p.get("taxonomy")) or {}).get("primary") or (es._lit(p.get("categories")) or {}).get("primary") or ""
        if float(p.get("confidence") or 0) < MIN_CONF or not ((EDU.search(cat) and not NOT_EDU.search(cat)) or EDU_NAME.search(fa.norm(name))):
            continue
        src = es._lit(p.get("sources")) or [{}]
        lic = src[0].get("license")
        if lic not in pr.LICENCES:
            raise SystemExit(f"private_schools: an Overture record carries the license {lic!r}: read it first (docs/overture-licences.md)")
        out.append([name, round(f["geometry"]["coordinates"][0], 5), round(f["geometry"]["coordinates"][1], 5), src[0].get("dataset"), lic, round(float(p["confidence"]), 3)])
    return {"release": release, "accessed": accessed, "places": sorted(out)}


def source(name, fetch, refresh, offline):
    path = CACHE / f"{name}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"private_schools --check: {path.name} is not in the cache (python private_schools.py makes it; --check never downloads)")
    d = fetch()
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return d


# ── Build ────────────────────────────────────────────────────────────────────

def withheld(r):
    """Why a school is counted and not drawn or named, or None."""
    n = pp.norm(r.get("entity_name") or "")
    if r.get("juvenile_justice") == "Yes" or r.get("detention_center") == "Yes" or pp.SENSITIVE.search(n) or pp.CARE_HOME_FIRST.search(n):
        return "sensitive"
    return "fewer_than_10_students" if students(r) < SMALL else None


def students(r):
    return int(float(r.get("number_of_full_time_students") or 0))


def point_of(r):
    return (float(r["longitude"]), float(r["latitude"])) if r.get("latitude") and r.get("longitude") else None


def locate(r, geoid, M, places):
    """(the Overture place of the school or None, why not)."""
    k = SAME.get(r["entity_number"])
    if k:
        hit = [p for p in places if p[0] in k and M.near(geoid, p[1], p[2], NEXT_DOOR_KM)]
    else:
        k = key(r["entity_name"], M.name_of[geoid])
        hit = [p for p in places if key(p[0], M.name_of[geoid]) == k and M.near(geoid, p[1], p[2], fa.NEAR_KM)]
    if not hit:
        return None, "no_place_of_the_name"
    hit.sort(key=lambda p: (-p[5], p[1], p[2]))
    if max(km(p[1:3], q[1:3]) for p in hit for q in hit) > ONE_PLACE_KM:
        u = point_of(r)
        hit = [p for p in hit if u and km(p[1:3], u) <= ONE_PLACE_KM]
        if not hit:
            return None, "places_of_the_name_apart"
    return hit[0], None


def assemble(usac, ov):
    M = fa.Munis()
    newest = max(usac["last_request"].values())
    feats, notes, total, drawn, missing = [], Counter(), Counter(), Counter(), []
    for r in usac["entities"]:
        if r.get("physical_state") != "PR" or r.get("status") != "Active" or r.get("private_school") != "Yes":
            raise SystemExit("private_schools: USAC returned a row that is not an active private school of Puerto Rico")
        notes["registered"] += 1
        year = usac["last_request"].get(r["entity_number"], 0)
        if year <= newest - YEARS:
            notes["no_request_in_the_newest_years"] += 1
            continue
        if r.get("charter_school") == "Yes":
            notes["charter_left_out"] += 1
            continue
        notes["schools"] += 1
        u = point_of(r)
        geoid = M.named(r.get("physical_city"), r.get("physical_county")) or (M.at(*u, tol_km=0.5) if u else None)
        if geoid is None:
            notes["no_municipio"] += 1
            continue
        why = withheld(r)
        p = None
        if not why:
            p, why = locate(r, geoid, M, ov["places"])
        if p is None:
            total[geoid] += 1
            notes["not_drawn_" + why] += 1
            if why in ("no_place_of_the_name", "places_of_the_name_apart"):
                missing.append((r, geoid, why))
            continue
        geoid = M.at(p[1], p[2]) or geoid
        total[geoid] += 1
        drawn[geoid] += 1
        n = students(r)
        feats.append(fa.feature(p[1], p[2], fa.clean_name(r["entity_name"]), "Private school", geoid, M, students=n if n <= MOST else None, prek="y" if r.get("pre_k") == "Yes" else None,
                                year=year, id=r["entity_number"], by=pr.SOURCE_NAMES.get(p[3], p[3]), lic=p[4]))
    if notes["schools"] < FLOOR:
        raise SystemExit(f"private_schools: only {notes['schools']} schools: a field or a code changed; read the source before publishing")
    notes = {**dict(sorted(notes.items())), "drawn": len(feats), "funding_years": [newest - YEARS + 1, newest], "read": usac["read"], "overture_release": ov["release"], "overture_accessed": ov["accessed"],
             "by_municipio": {M.name_of[g]: [total[g], drawn[g]] for g in sorted(total)}, "licence_texts": "licenses/", "notice": f"licenses/{pr.NOTICE}"}
    return {"type": "FeatureCollection", "source": "usac_erate", "source_ids": ["usac_erate", "usac_erate_requests", "overture", "census_tiger"], "vintage": usac["read"], "as_of": usac["read"], "notes": notes,
            "features": sorted(feats, key=lambda x: (x["properties"]["geoid"], x["properties"]["name"], x["properties"]["id"]))}, missing


def review(missing, ov):
    M = fa.Munis()
    for r, g, why in missing:
        k = key(r["entity_name"], M.name_of[g])
        c = sorted(((SequenceMatcher(None, k, key(p[0], M.name_of[g])).ratio(), p[0]) for p in ov["places"] if M.near(g, p[1], p[2], NEXT_DOOR_KM)), reverse=True)
        seen = list(dict.fromkeys(f"{n} ({s:.2f})" for s, n in c))[:4]
        print(r["entity_number"], "|", r["entity_name"], "|", M.name_of[g], "|", why, "|", "; ".join(seen))


def main(argv):
    check = "--check" in argv
    usac = source("usac", fetch_usac, "--refresh" in argv and not check, check)
    ov = source("overture", read_overture, "--refresh" in argv and not check, check)
    layer, missing = assemble(usac, ov)
    n = layer["notes"]
    log(f"private schools: {n['schools']} with a request in funding years {n['funding_years']} of {n['registered']} registered; {n['drawn']} drawn; " + ", ".join(f"{k} {v}" for k, v in n.items() if k.startswith("not_drawn")))
    if "--review" in argv:
        review(missing, ov)
        return 0
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else {}
        if {k: v for k, v in old.items() if k != "built"} != json.loads(json.dumps(layer, ensure_ascii=False)):
            print(f"{OUT_LAYER.name} is not what the cache gives: run python private_schools.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({**layer, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
