"""Where the public libraries of USAC's E-Rate list stand: the points of site/data/libraries.geojson. Used by facilities.py (the layer `libraries`); docs/library-points.md.

    python facilities.py --only usac     # read USAC again and rebuild only the libraries layer and its count, with the Overture places of cache/
    python library_points.py --review    # list the libraries with no point and the nearest names among Overture's places, for SAME

USAC says which libraries there are, Overture Maps says where they stand, as with the private schools (private_schools.py). USAC derives a library's
coordinates from its address, and in Puerto Rico they are often wrong: half were more than 500 m from the place of the same name (2026-12-16), and 216 of the
1,099 points once drawn shared their coordinates with another library. So a library is drawn at the Overture place of the same name in the municipio of its
address, and only there:
  same name    the same words once accents, punctuation, "Inc.", articles and the municipio's name at the end are set aside (private_schools.key), when the name
               says what the place is (FACILITY: a library, museum, club, campus...; "La Montaña" or "El Dorado" alone could be anything); or a pair read by a person (SAME)
  one place    places of that name more than 500 m apart are told apart by USAC's point (the one within 500 m of it); otherwise the library has no point
A library with no sure place is counted in its municipio and not drawn, and so is one whose name places_privacy.py treats as sensitive. A pair of SAME can stand
up to 6 km over a municipio line, because postal towns do not follow the lines.

The refresh in GitHub Actions has no Overture download: it keeps the point each library was published with (by USAC's entity number) and counts a new library
as one with no point until a person runs the build with the download.
"""
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

import essentials as es
import facilities as fa
import places_privacy as pp
import places_refresh as pr
import private_schools as ps

CACHE = Path(__file__).resolve().parent / "cache" / "facilities" / "library_places.json"
FACILITY = re.compile(r"\b(bibliotecas?|biblioteka|library|archivo|museo|museum|centro|club|instituto|university|universidad|college|colegio|escuela|parque|plaza|estadio|teatro|alcaldia)\b")
# The Overture places kept in the cache: those whose name says they are one of these, or whose category is a library
PLACE = re.compile(FACILITY.pattern + r"|\b(ideas|mavi|fundacion|fundation|seminario|salvation|casa|clubs?|boys|house|school|multiusos)\b")
# USAC entity -> the names of its Overture place, for pairs whose names differ: read one by one on 2026-12-16 (docs/library-points.md)
SAME = {
    "16051521": ("Casa Historica De La Musica",),
    "16051527": ("Biblioteca Elecronica Carrizales",),
    "16051530": ("Centro Multiusos Manuel Reyes Báez",),
    "16051898": ("Bibioteca Municipal de Manati Bo Campo Alegre",),
    "16062171": ("Biblioteca Electronica Municipal Eduardo Negron Benitez",),
    "16068090": ("IDEAS Guayama",),
    "16075899": ("Biblioteca Electronica de Country Club",),
    "16076006": ("Boys and Girls Club of Puerto Rico Ernesto Ramos Antonini",),
    "16076044": ("Boys & Girls Loiza",),
    "16076045": ("Boys And Girls Clubs Isabela",),
    "16081299": ("Instituto de Musica Juan Morell Campos", "Instituto de Música Juan Morel Campos Ponce"),
    "17005982": ("Club Puertorriqueño, Ensenada",),
    "17007248": ("The Salvation Army of Caguas",),
    "17007849": ("Casa Dominicana Puerto Rico",),
    "17008067": ("Biblioteca Municipal Aurea M. Pérez",),
    "17008109": ("Fundacion Sila M. Calderon",),
    "17008174": ("Biblioteca Municipal",),
    "17008912": ("Biblioteca Electronica Dr. Carlos Hernandez",),
    "17009099": ("Biblioteca Publica Municipal",),
    "17009227": ("Museo del Deporte",),
    "17009677": ("Biblioteca Municipal Luis Enrique Catala Mattei",),
    "17009751": ("Biblioteca Municipal de Rincon",),
    "17009768": ("Biblioteca Publica Clemencia Philemon Vda. de Godreau",),
    "17009772": ("Biblioteca Municipal Blanca E. Colberg Rodriguez",),
    "17009884": ("Biblioteca Municipal De Arecibo",),
    "17010120": ("Centro Cultural Luis Manuel Santana Gastón, Patillas",),
    "17010181": ("Biblioteca Publica Municipal de Ceiba",),
    "17010224": ("Biblioteca José M. Gallardo",),
    "17010393": ("Jose Robles Otero Elementary School",),
    "17010657": ("Biblioteca Municipal Francisco Alvarez Marrero",),
    "17010837": ("Casa Alcaldía de Luquillo",),
    "17011165": ("Biblioteca Rafael Marcano Blanco",),
    "17011195": ("Centro de Servicios a la Juventud, Inc.",),
    "17011326": ("Biblioteca Municipal de Corozal",),
    "17011343": ("Biblioteca San Isidro",),
    "17013804": ("Biblioteca Municipal de Yabucoa",),
    "17014192": ("Escuela José de Diego",),
    "17014412": ("Biblioteca Electrónica Raúl Castellón",),
    "17014414": ("Biblioteca Electrónica Brisas del Turabo I & II",),
    "17021122": ("Seminario Evangelico de Puerto Rico",),
    "17028317": ("Jesus T. Pinero House",),
    "17028321": ("Casa Museo Luis Munoz Rivera",),
    "17028460": ("Biblioteca Municipal de Barranquitas",),
    "17047861": ("University of Puerto Rico-Arecibo", "Universidad de Puerto Rico en Arecibo"),
    "17050536": ("Centro de Recepciones y Bellas Artes de Barranquitas",),
    "17051508": ("MAVI Región Norte",),
    "199627": ("Biblioteca Electronica Ricardo S. Belaval",),
    "199635": ("Guayanilla Public Library Biblioteca Publica de Guayanilla",),
}


def read_overture():
    """The Overture places a library can be matched to: [name, lon, lat, contributor, license, confidence]. Stops at a license docs/overture-licences.md does not list."""
    release, accessed = pr.release_of(pr.SOURCE)
    named = {n for names in SAME.values() for n in names}
    out = []
    for f in json.loads(pr.SOURCE.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        name = (es._lit(p.get("names")) or {}).get("primary") or ""
        cat = (es._lit(p.get("taxonomy")) or {}).get("primary") or (es._lit(p.get("categories")) or {}).get("primary") or ""
        if float(p.get("confidence") or 0) < ps.MIN_CONF or not (name in named or cat == "library" or PLACE.search(fa.norm(name))):
            continue
        src = es._lit(p.get("sources")) or [{}]
        lic = src[0].get("license")
        if lic not in pr.LICENCES:
            raise SystemExit(f"library_points: an Overture record carries the license {lic!r}: read it first (docs/overture-licences.md)")
        out.append([name, round(f["geometry"]["coordinates"][0], 5), round(f["geometry"]["coordinates"][1], 5), src[0].get("dataset"), lic, round(float(p["confidence"]), 3)])
    return {"release": release, "accessed": accessed, "places": sorted(out)}


def places(refresh=False, offline=False):
    """The Overture places from the cache or the download of the `places` unit; the published points when neither is here (GitHub Actions)."""
    if CACHE.exists() and not refresh:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    if not pr.SOURCE.exists() or offline:
        if offline:
            raise SystemExit(f"facilities --check: {CACHE.name} is not in the cache (python facilities.py --only usac makes it; --check never downloads)")
        return published()
    d = read_overture()
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return d


def published():
    """The points as last published, by USAC's entity number, with the Overture release they came from."""
    fc = json.loads((fa.OUT / fa.FILES["usac"]).read_text(encoding="utf-8"))
    n = fc["notes"]
    if "overture_release" not in n:
        raise SystemExit("library_points: the published libraries carry no Overture point, and the Overture download is not in cache/ (python places_refresh.py --download)")
    return {"release": n["overture_release"], "accessed": n["overture_accessed"],
            "points": {f["properties"]["id"]: [*f["geometry"]["coordinates"], f["properties"]["by"], f["properties"]["lic"]] for f in fc["features"]}}


def index(ov, M):
    """What locate() needs: the places, the municipio outlines, and the keys of the places near each municipio (made once, when its first library is located)."""
    return {"ov": ov, "keys": {}, "M": M}


def candidates(ix, geoid):
    """{key: [places]} of the Overture places in or about 2 km around a municipio."""
    if geoid not in ix["keys"]:
        M, (x0, y0, x1, y1), d = ix["M"], ix["M"].geom_of[geoid].bounds, {}
        for p in ix["ov"]["places"]:
            if x0 - .02 <= p[1] <= x1 + .02 and y0 - .02 <= p[2] <= y1 + .02:
                d.setdefault(ps.key(p[0], M.name_of[geoid]), []).append(p)
        ix["keys"][geoid] = d
    return ix["keys"][geoid]


def locate(r, geoid, ix):
    """([lon, lat, contributor, license] or None, why not) for one USAC library."""
    n = pp.norm(r.get("entity_name") or "")
    if pp.SENSITIVE.search(n) or pp.CARE_HOME_FIRST.search(n):
        return None, "sensitive"
    if "points" in ix["ov"]:
        p = ix["ov"]["points"].get(r["entity_number"])
        return (p, None) if p else (None, "no_sure_place")
    M, k = ix["M"], SAME.get(r["entity_number"])
    if k:
        hit = [p for p in ix["ov"]["places"] if p[0] in k and M.near(geoid, p[1], p[2], ps.NEXT_DOOR_KM)]
    elif FACILITY.search(fa.norm(r.get("entity_name"))):
        hit = [p for p in candidates(ix, geoid).get(ps.key(r["entity_name"], M.name_of[geoid]), []) if M.near(geoid, p[1], p[2], fa.NEAR_KM)]
    else:
        hit = []
    hit.sort(key=lambda p: (-p[5], p[1], p[2]))
    if hit and max(ps.km(p[1:3], q[1:3]) for p in hit for q in hit) > ps.ONE_PLACE_KM:
        u = ps.point_of(r)
        hit = [p for p in hit if u and ps.km(p[1:3], u) <= ps.ONE_PLACE_KM]
    if not hit:
        return None, "no_sure_place"
    p = hit[0]
    return [p[1], p[2], pr.SOURCE_NAMES.get(p[3], p[3]), p[4]], None


def review():
    M = fa.Munis()
    ix = index(places(), M)
    for r in json.loads((fa.CACHE / "usac.json").read_text(encoding="utf-8"))["rows"]:
        g = M.named(r.get("physical_city"), r.get("physical_county"))
        if r.get("status") != "Active" or r.get("public_library") != "Yes" or g is None or locate(r, g, ix)[1] != "no_sure_place":
            continue
        k = ps.key(r["entity_name"], M.name_of[g])
        c = sorted(((SequenceMatcher(None, k, o).ratio(), p[0]) for o, ps_ in candidates(ix, g).items() for p in ps_), reverse=True)
        print(r["entity_number"], "|", r["entity_name"], "|", M.name_of[g], "|", "; ".join(f"{n} ({s:.2f})" for s, n in list(dict.fromkeys((round(s, 2), n) for s, n in c))[:4] if s >= .6))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--review" not in sys.argv:
        raise SystemExit("library_points.py: use --review, or python facilities.py --only usac to build the layer")
    review()
