"""Legislative districts of Puerto Rico for the PR Data Observatory: the 40 representative districts of the House (distritos representativos) and the 8
senatorial districts of the Senate (distritos senatoriales), who represents each one, and what each district holds (HANDOFF decision 127, docs/legislative-districts.md).

    python legislative_districts.py            # build from the cache (downloads what is missing)
    python legislative_districts.py --refresh  # read the boundaries and both chambers' member pages again
    python legislative_districts.py --check    # rebuild from the cache and exit 1 when the published file differs (no network, nothing written)

Writes site/data/legislative_districts.geojson: one feature per representative district (outline for drawing; n, its number; s, the senatorial district
that holds it; p and hu, its 2020 Census residents and housing units), and beside the features:
  senate     the 8 senatorial districts: number, name, residents, housing units, the 5 representative districts each holds
  districts  for each representative district: its municipios and barrios with the residents and housing units of each that fall in it, and the share of
             the municipio's residents that live in it
  members    the legislators as each chamber lists them on its own website: chamber, district (null: at large, "por acumulación"), name, official e-mail,
             official telephone and the page of each one. Party is never kept (as for the election figures, decision 119).
The 2D map and the 3D view draw it (core/facilities.js, layer districts) and filter by district with it (core/districtfilter.js).

The sources (no key):
  - Census Bureau, TIGER/Line 2024 state legislative districts, lower and upper chamber, Puerto Rico (tl_2024_72_sldl, tl_2024_72_sldu): the districts of
    the plan adopted in 2022 by the Junta Constitucional de Revisión de Distritos Electorales, which the State Elections Commission (CEE) used in the
    general election of 2024. Used to place each census block. US Government work, public domain.
  - Census Bureau, cartographic boundary file 2024, lower chamber, 1:500,000 (cb_2024_72_sldl_500k): the outlines drawn (clipped to the shoreline).
  - The 2020 Census blocks the observatory already holds (network.py, geo.py): each block, with its residents and housing units, is placed in a district
    by its internal point, as geo.py places blocks in barrios. The Census Bureau draws the districts on whole blocks, so this is exact, not an estimate.
  - Cámara de Representantes, https://www.camara.pr.gov/representante/ and Senado, https://senado.pr.gov/api/senators and each senator's page: names,
    districts, official e-mail and telephone. Official government pages; no licence is stated.
Checks that stop the build: 40 representative and 8 senatorial districts; every block in one of each; every representative district inside one senatorial
district, five to each, in order; the namesake city of each senatorial district inside it; residents add up to the island; each chamber's page lists one
representative for most districts and two senators for most senatorial districts (a vacancy is recorded, not filled in).
"""
import html as htmlmod
import io
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "legislative_districts.geojson"
CACHE = ROOT / "cache" / "legdist"
UA = {"User-Agent": "pr-digital-twin/1.0 (Foundation for Puerto Rico)"}
TIGER = "https://www2.census.gov/geo/tiger/TIGER2024/"
FILES = {"sldl": TIGER + "SLDL/tl_2024_72_sldl.zip", "sldu": TIGER + "SLDU/tl_2024_72_sldu.zip", "cb": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_72_sldl_500k.zip"}
HOUSE_URL = "https://www.camara.pr.gov/representante/"
SENATE_API = "https://senado.pr.gov/api/senators"
SENATE_PAGE = "https://senado.pr.gov/"
# The senatorial districts by number, with the names the Senate uses (Constitution of Puerto Rico, art. III, sec. 3; Ley 4 of 1977): each holds five
# representative districts, 5(n-1)+1 to 5n. The first city of each name must be inside its district (checked).
SENATE = {1: "San Juan", 2: "Bayamón", 3: "Arecibo", 4: "Mayagüez-Aguadilla", 5: "Ponce", 6: "Guayama", 7: "Humacao", 8: "Carolina"}
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}


def log(*a):
    print(*a, flush=True)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def get(url, tries=4):
    for attempt in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=120)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def cached(name, url, refresh, offline, binary=True):
    path = CACHE / name
    if path.exists() and not refresh:
        return path.read_bytes() if binary else path.read_text(encoding="utf-8")
    if offline:
        raise SystemExit(f"legislative_districts --check: {path} is not in the cache")
    r = get(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return r.content if binary else r.content.decode("utf-8", "replace")


def read_shapes(blob):
    import shapefile   # pyshp
    z = zipfile.ZipFile(io.BytesIO(blob))
    base = next(n for n in z.namelist() if n.endswith(".shp"))[:-4]
    sf = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), shx=io.BytesIO(z.read(base + ".shx")), dbf=io.BytesIO(z.read(base + ".dbf")))
    names = [f[0] for f in sf.fields[1:]]
    out = {}
    for sr in sf.shapeRecords():
        rec = dict(zip(names, sr.record))
        code = str(rec.get("SLDLST") or rec.get("SLDUST"))
        if code.isdigit():   # ZZZ: water, no district
            out[int(code)] = sr.shape.__geo_interface__
    return out


def place(blocks, polygons):
    """{block index: district} by the block's internal point; a point on an edge or just off the shoreline goes to the nearest district."""
    ids = list(polygons)
    shapes = [shape(polygons[i]) for i in ids]
    tree = STRtree(shapes)
    pts = [Point(r[4], r[5]) for r in blocks]
    hit_i, hit_t = tree.query(pts, predicate="within")
    owner = defaultdict(list)
    for i, t in zip(hit_i.tolist(), hit_t.tolist()):
        owner[i].append(t)
    out, loose = [], 0
    for i, p in enumerate(pts):
        c = owner.get(i, [])
        if len(c) == 1:
            out.append(ids[c[0]])
        else:
            loose += blocks[i][1] > 0
            pool = c or [int(j) for j in tree.query(p.buffer(0.01))] or list(range(len(ids)))
            out.append(ids[min(pool, key=lambda j: shapes[j].distance(p))])
    return out, loose


def round_geometry(g, nd=5):
    def r(c):
        return [round(c[0], nd), round(c[1], nd)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


# ── The members, from each chamber's own pages ───────────────────────────────

EMAIL = {"h": re.compile(r"\b[a-z0-9._-]+@camara\.pr\.gov\b", re.I), "s": re.compile(r"\b[a-z0-9._-]+@senado\.pr\.gov\b", re.I)}
PHONE = re.compile(r"\(?787\)?[\s.-]*\d{3}[\s.-]*\d{4}")


def texts(fragment):
    """The visible strings of an HTML fragment, in order."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", fragment, flags=re.S)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n") if x.strip()]


def phone(s):
    m = PHONE.search(s or "")
    if not m:
        return None
    d = re.sub(r"\D", "", m.group(0))
    return f"787-{d[3:6]}-{d[6:]}" if len(d) == 10 else None


def house_members(page):
    """The representatives on the House's listing: one card per member, linked to /team/<slug>/, with the name (h2), "Distrito:", the district, e-mail, telephone."""
    out = []
    starts = [m.start() for m in re.finditer(r'<a [^>]*href="https://www\.camara\.pr\.gov/team/[^"]+/"', page)]
    for i, a in enumerate(starts):
        chunk = page[a:starts[i + 1] if i + 1 < len(starts) else len(page)]
        url = re.search(r'href="(https://www\.camara\.pr\.gov/team/[^"]+/)"', chunk).group(1)
        name = re.search(r"<h2[^>]*>(.*?)</h2>", chunk, re.S)
        if not name:
            continue
        lines = texts(chunk)
        try:
            k = next(j for j, x in enumerate(lines) if x.rstrip(": ").lower() == "distrito")
        except StopIteration:
            continue
        where = lines[k + 1] if k + 1 < len(lines) else ""
        m = re.match(r"(\d{1,2})\s*[-–—]\s*(.*)", where)
        dist = int(m.group(1)) if m else None
        if dist is None and "acumulaci" not in norm(where).replace(" ", ""):
            continue
        rest = " ".join(lines[k + 2:])
        em = EMAIL["h"].search(rest)
        out.append({"c": "h", "d": dist, "name": re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", name.group(1)))).strip(),
                    "email": em.group(0).lower() if em else None, "tel": phone(rest), "url": url, "listed": m.group(2).strip() if m else None})
    return out


def senate_district(lines):
    """The district on a senator's page: a number of SENATE, None for at large ("por Acumulación"), or "?" when the page says neither."""
    for x in lines:
        n = norm(x)
        if len(n) > 80 or not n.startswith("senador"):
            continue
        if "acumulacion" in n:
            return None
        if "distrito" in n:
            for k, name in SENATE.items():
                if norm(name.split("-")[0]) in n:
                    return k
    return "?"


def senate_members(api, pages):
    out = []
    for key in sorted(api, key=lambda k: int(k)):
        s = api[key]
        lines = texts(pages[s["slug"]])
        body = " ".join(lines)
        em = EMAIL["s"].search(body)
        out.append({"c": "s", "d": senate_district(lines), "name": re.sub(r"^Hon\.\s*", "", s["nombre"]).strip(), "email": em.group(0).lower() if em else None,
                    "tel": phone(body), "url": SENATE_PAGE + urllib.parse.quote(s["slug"])})
    return out


def members(refresh, offline):
    house = house_members(cached("camara_representante.html", HOUSE_URL, refresh, offline, binary=False))
    api = json.loads(cached("senado_api_senators.json", SENATE_API, refresh, offline, binary=False))
    pages = {}
    for k, s in api.items():
        name = "senado_" + re.sub(r"[^a-z0-9-]+", "_", norm(s["slug"]).replace(" ", "-")) + ".html"
        pages[s["slug"]] = cached(name, SENATE_PAGE + urllib.parse.quote(s["slug"]), refresh, offline, binary=False)
        if refresh:
            time.sleep(0.5)
    return house, senate_members(api, pages)


# ── Build ────────────────────────────────────────────────────────────────────

def assemble(refresh=False, offline=False):
    import geo
    import network
    sldl = read_shapes(cached("tl_2024_72_sldl.zip", FILES["sldl"], refresh, offline))
    sldu = read_shapes(cached("tl_2024_72_sldu.zip", FILES["sldu"], refresh, offline))
    draw = read_shapes(cached("cb_2024_72_sldl_500k.zip", FILES["cb"], refresh, offline))
    if sorted(sldl) != list(range(1, 41)) or sorted(sldu) != list(range(1, 9)) or sorted(draw) != list(range(1, 41)):
        raise SystemExit(f"legislative_districts: expected 40 representative and 8 senatorial districts, got {sorted(sldl)} and {sorted(sldu)}")
    table = network.load_block_table(ROOT / "cache" / "network", False)
    blocks = table["rows"]   # [geoid, pop, hu, land_m2, lon, lat]
    barrio_of = geo.block_barrios(table)
    house, loose_h = place(blocks, sldl)
    senate, loose_s = place(blocks, sldu)
    muni_fc = json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))
    muni_name = {str(f["properties"]["GEOID"]): f["properties"]["municipality"] for f in muni_fc["features"]}
    barrio_name = {f["properties"]["geoid"]: f["properties"]["barrio"] for f in json.loads((DATA / "barrios.geojson").read_text(encoding="utf-8"))["features"]}

    tot = defaultdict(lambda: [0, 0])
    nest = defaultdict(lambda: defaultdict(int))
    by_muni = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    by_barrio = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    muni_pop = defaultdict(int)
    for r, h, s, b in zip(blocks, house, senate, barrio_of):
        pop, hu = r[1], r[2]
        tot[h][0] += pop
        tot[h][1] += hu
        nest[h][s] += 1
        by_muni[h][r[0][:5]][0] += pop
        by_muni[h][r[0][:5]][1] += hu
        by_barrio[h][b][0] += pop
        by_barrio[h][b][1] += hu
        muni_pop[r[0][:5]] += pop
    for h in range(1, 41):
        holds = [s for s, n in nest[h].items() if n]
        if holds != [(h - 1) // 5 + 1]:
            raise SystemExit(f"legislative_districts: representative district {h} is not inside senatorial district {(h - 1) // 5 + 1} alone: {dict(nest[h])}")
    island = sum(r[1] for r in blocks)
    if sum(t[0] for t in tot.values()) != island:
        raise SystemExit("legislative_districts: the districts' residents do not add up to the island's")
    for s, name in SENATE.items():
        city = norm(name.split("-")[0])
        geoid = next(g for g, n in muni_name.items() if norm(n) == city)
        if not any(by_muni[h].get(geoid, [0])[0] for h in range(5 * s - 4, 5 * s + 1)):
            raise SystemExit(f"legislative_districts: {name} has no residents in senatorial district {s}")

    house_m, senate_m = members(refresh, offline)
    problems = []
    seats_h = defaultdict(list)
    for m in house_m:
        seats_h[m["d"]].append(m)
    filled_h = [d for d in range(1, 41) if len(seats_h.get(d, [])) == 1]
    if len(filled_h) < 36 or len(seats_h.get(None, [])) < 8:
        raise SystemExit(f"legislative_districts: the House page gave {len(filled_h)} districts with one representative and {len(seats_h.get(None, []))} at large; its layout may have changed")
    for d in range(1, 41):
        if len(seats_h.get(d, [])) != 1:
            problems.append(f"House district {d}: {len(seats_h.get(d, []))} representatives listed")
        for m in seats_h.get(d, []):   # the municipios the House names for the district must have residents in it
            named = [x for x in re.split(r",| y | and ", m.pop("listed") or "") if x.strip()]
            have = {norm(muni_name[g]) for g, v in by_muni[d].items() if v[0]}
            miss = [x.strip() for x in named if norm(x) not in have]
            if miss:
                problems.append(f"House district {d}: the House names {', '.join(miss)}, which has no residents in it")
    for m in house_m:
        m.pop("listed", None)
    seats_s = defaultdict(list)
    for m in senate_m:
        seats_s[m["d"]].append(m)
    if "?" in seats_s:
        problems.append(f"Senate: no district found on the page of {', '.join(m['name'] for m in seats_s['?'])}")
    if sum(1 for s in SENATE if len(seats_s.get(s, [])) == 2) < 6 or len(seats_s.get(None, [])) < 8:
        raise SystemExit(f"legislative_districts: the Senate pages gave {[len(seats_s.get(s, [])) for s in SENATE]} senators by district; their layout may have changed")
    for s in SENATE:
        if len(seats_s.get(s, [])) != 2:
            problems.append(f"Senate district {s}: {len(seats_s.get(s, []))} senators listed")
    for m in house_m + senate_m:
        if not m["email"]:
            problems.append(f"{m['name']}: no valid official e-mail on the chamber's page")
    if len(problems) > 6:
        raise SystemExit("legislative_districts: too many differences with the chambers' pages:\n  " + "\n  ".join(problems))

    feats = []
    for h in range(1, 41):
        feats.append({"type": "Feature", "geometry": round_geometry(draw[h], 4), "properties": {"n": h, "s": (h - 1) // 5 + 1, "p": tot[h][0], "hu": tot[h][1]}})
    districts = {}
    for h in range(1, 41):
        ms = sorted(((g, v) for g, v in by_muni[h].items() if v[0] or v[1]), key=lambda x: -x[1][0])
        bs = sorted(((g, v) for g, v in by_barrio[h].items() if v[0] or v[1]), key=lambda x: (x[0][:5], -x[1][0]))
        districts[str(h)] = {"m": [[g, muni_name[g], v[0], v[1], round(100 * v[0] / muni_pop[g], 1) if muni_pop[g] else 0] for g, v in ms],
                             "b": [[g, barrio_name.get(g, g), v[0], v[1]] for g, v in bs]}
    split_b = defaultdict(int)
    for h in districts.values():
        for g, *_ in h["b"]:
            split_b[g] += 1
    senate_rows = [{"n": s, "roman": ROMAN[s], "name": name, "house": list(range(5 * s - 4, 5 * s + 1)),
                    "p": sum(tot[h][0] for h in range(5 * s - 4, 5 * s + 1)), "hu": sum(tot[h][1] for h in range(5 * s - 4, 5 * s + 1))} for s, name in SENATE.items()]
    key = lambda m: (m["c"], 99 if m["d"] is None else m["d"], norm(m["name"]))
    notes = {"plan": 2022, "boundaries": "TIGER/Line 2024", "residents": island, "blocks_on_edge": max(loose_h, loose_s),
             "municipios_split": sum(1 for g in muni_pop if sum(1 for h in districts.values() for r in h["m"] if r[0] == g) > 1),
             "barrios_split": sum(1 for v in split_b.values() if v > 1), "house_members": len(house_m), "senate_members": len(senate_m),
             "differences": problems}
    return {"type": "FeatureCollection", "source": "census_tiger_sld", "notes": notes, "senate": senate_rows, "districts": districts,
            "members": sorted(house_m + [m for m in senate_m if m["d"] != "?"], key=key), "features": feats}


def dump(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def build(refresh=False, check=False):
    """Write site/data/legislative_districts.geojson. Without --refresh it reads only the cache (cache/legdist) and builds nothing when the cache is missing,
    so a build without the downloads keeps the published file; the dates stay as they were when nothing else changed."""
    if not refresh and not (CACHE / "camara_representante.html").exists():
        log("legislative_districts: cache/legdist is missing (python legislative_districts.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(refresh=refresh, offline=not refresh)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    dates = {k: old.pop(k, None) for k in ("built", "members_read")}
    same = bool(old) and dump(old) == dump(doc)
    if check:
        print("legislative_districts --check:", "same" if same else "DIFFERENT")
        return 0 if same else 1
    today = date.today().isoformat()
    read = today if refresh or not dates["members_read"] else dates["members_read"]
    built = dates["built"] if same and dates["built"] else today
    if same and read == dates["members_read"]:
        log("legislative_districts: unchanged")
        return 0
    head = {k: v for k, v in doc.items() if k != "features"}
    OUT.write_text(dump({**head, "built": built, "members_read": read, "features": doc["features"]}), encoding="utf-8", newline="\n")
    n = doc["notes"]
    log(f"legislative_districts: 40 representative and 8 senatorial districts, {n['residents']:,} residents; {n['municipios_split']} municipios and "
        f"{n['barrios_split']} barrios split between districts; {n['house_members']} representatives and {n['senate_members']} senators; "
        f"{len(n['differences'])} differences with the chambers' pages; {OUT.stat().st_size / 1024:,.0f} KB")
    for p in n["differences"]:
        log("  " + p)
    return 0


if __name__ == "__main__":
    sys.exit(build(refresh="--refresh" in sys.argv, check="--check" in sys.argv))
