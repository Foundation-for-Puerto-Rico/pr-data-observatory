"""Air travel to and from Puerto Rico for the PR Data Observatory: passengers, seats, flights and cargo on every non-stop flight that lands in or leaves
Puerto Rico, by airport and month since 1990, and by route and year. HANDOFF decision 120; docs/air-travel.md. The data of the Knowledge Area page
air-travel.html.

    python air_travel.py --refresh   # download BTS's T-100 Segment (All Carriers) rows of Puerto Rico, one zip a year, into cache/air_travel/, then build
    python air_travel.py             # build site/data/air_travel.json, air_routes.json and air_airports.json from the cache (no network)
    python air_travel.py --check     # rebuild from the cache and exit 1 when the published files are not what it gives (nothing written)

What is read (no key; US federal data, public domain):
  BTS TranStats, T-100 Segment (All Carriers), table FMG of the database Air Carrier Statistics (Form 41 Traffic) - All Carriers: the monthly reports of
  U.S. and foreign airlines on each non-stop segment (one take-off and one landing), domestic and international, by aircraft and service class. The
  download page is a form: one post a year, with the filter Geography = Puerto Rico, returns a zip of the rows whose origin or destination is in Puerto Rico.
  Flights between two foreign airports are not in the table. The combined table leaves out the last 3 months that U.S. airlines report for domestic
  flights, so every month of it covers U.S. and foreign airlines alike.
What is published:
  air_travel.json  for Puerto Rico as a whole and for each of its airports, by month: passengers arriving from outside Puerto Rico and leaving for outside
                   it, seats and flights both ways, freight and mail both ways, and the passengers of flights within Puerto Rico.
  air_airports.json  for each airport with passengers in the last 12 months, by FAA code: passengers arriving, leaving and within Puerto Rico in those
                   12 months and in the 12 before (the pop-up of the map's airports layer).
  air_routes.json  for each route (a Puerto Rico airport and an airport outside Puerto Rico) and each year: passengers both ways, seats both ways, flights
                   both ways and the number of airlines that carried passengers. No airline is named (decision 120).
Passengers are counted on each segment: someone who changes planes in Puerto Rico is counted arriving and leaving, and a round trip counts twice. These
are counts of seats filled on flights, not of people: the floor of 10 for rows about people does not apply.
"""

import argparse
import csv
import html
import io
import json
import re
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import place_codes

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "air_travel"
OUT = DATA / "air_travel.json"
OUT_ROUTES = DATA / "air_routes.json"
OUT_POP = DATA / "air_airports.json"
FAA = {"JRV": "RVR"}   # BTS code -> FAA code, where they differ (the map's airports layer is keyed by the FAA code)
URL = "https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FMG&QO_fu146_anzr=Nv4%20Pn44vr45"
UA = {"User-Agent": "Mozilla/5.0 (pr-data-observatory open-data build)"}
FIRST_YEAR = 1990
FIELDS = ["DEPARTURES_PERFORMED", "SEATS", "PASSENGERS", "FREIGHT", "MAIL", "UNIQUE_CARRIER", "ORIGIN", "ORIGIN_CITY_NAME", "ORIGIN_STATE_ABR",
          "ORIGIN_COUNTRY", "ORIGIN_COUNTRY_NAME", "DEST", "DEST_CITY_NAME", "DEST_STATE_ABR", "DEST_COUNTRY", "DEST_COUNTRY_NAME", "YEAR", "MONTH", "CLASS"]
# where the other end of a route is: the US mainland (and Alaska and Hawaii), the US Virgin Islands, the rest of the Caribbean, Latin America, Europe, other
CARIBBEAN = {"AG", "AI", "AW", "BB", "BL", "BQ", "BS", "CU", "CW", "DM", "DO", "GD", "GP", "HT", "JM", "KN", "KY", "LC", "MF", "MQ", "MS", "SX", "TC", "TT",
             "VC", "VG", "AN"}
LATIN = {"MX", "GT", "BZ", "SV", "HN", "NI", "CR", "PA", "CO", "VE", "GY", "SR", "GF", "EC", "PE", "BO", "BR", "PY", "UY", "AR", "CL"}
EUROPE = {"ES", "DE", "GB", "FR", "IT", "PT", "NL", "BE", "IE", "CH", "AT", "SE", "NO", "DK", "FI", "IS", "PL", "CZ", "GR", "LU"}
REGIONS = ["mainland", "usvi", "caribbean", "latin", "canada", "europe", "other"]
SOURCES = {
    "bts_t100_segment": {"name": "US Bureau of Transportation Statistics, T-100 Segment (All Carriers), Air Carrier Statistics (Form 41 Traffic), 1990 to present",
                         "url": "https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FMG", "license": "US Government work (no US copyright); cite BTS",
                         "note": "Monthly reports of U.S. and foreign airlines on each non-stop segment. Rows with an origin or destination in Puerto Rico."},
}


def log(*a):
    print(*a, flush=True)


def region(country, state):
    if country == "US":
        return "usvi" if state == "VI" else "mainland"
    if country in CARIBBEAN:
        return "caribbean"
    if country in LATIN:
        return "latin"
    if country == "CA":
        return "canada"
    if country in EUROPE:
        return "europe"
    return "other"


def latest_month(page):
    """The month BTS says the table runs to ("Latest Available Data: August 2026"), as 'YYYY-MM'."""
    m = re.search(r"Latest Available Data:\s*([A-Za-z]+)\s+(\d{4})", page)
    if not m:
        raise SystemExit("air_travel: the download page does not say its latest month; read it before going on")
    return f"{m.group(2)}-{time.strptime(m.group(1)[:3], '%b').tm_mon:02d}"


def download(year, session, page):
    """One form post: the fields of FIELDS, Geography Puerto Rico, every month of a year. Returns the CSV text."""
    form = {}
    for name in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION", "__EVENTTARGET", "__EVENTARGUMENT", "__LASTFOCUS"):
        m = re.search(r'name="%s"[^>]*value="([^"]*)"' % name, page)
        form[name] = html.unescape(m.group(1)) if m else ""
    def option(select, label):
        block = re.search(r'<select name="%s".*?</select>' % select, page, re.S).group(0)
        return next(v for v, t in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>([^<]*)', block) if t.strip() == label or (label == "All" and t.startswith("All")))
    form.update({"cboGeography": option("cboGeography", "Puerto Rico"), "cboYear": option("cboYear", str(year)), "cboPeriod": option("cboPeriod", "All"),
                 "btnDownload": "Download"})
    form.update({f: "on" for f in FIELDS})
    r = session.post(URL, data=form, headers=UA, timeout=600)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
    return z.read(name).decode("utf-8")


def refresh(years=None):
    import requests
    s = requests.Session()
    page = s.get(URL, headers=UA, timeout=120).text
    last = latest_month(page)
    CACHE.mkdir(parents=True, exist_ok=True)
    have = json.loads((CACHE / "read.json").read_text(encoding="utf-8")) if (CACHE / "read.json").exists() else {}
    for y in years or range(FIRST_YEAR, int(last[:4]) + 1):
        f = CACHE / f"t100_{y}.csv"
        # a closed year is read once; the last two years again (late reports and corrections), and any year when BTS's latest month changed
        if f.exists() and y < int(last[:4]) - 1 and have.get("latest") == last:
            continue
        text = download(y, s, page)
        head = text.split("\n", 1)[0]
        if not all(k in head for k in ("PASSENGERS", "ORIGIN", "DEST")):
            raise SystemExit(f"air_travel: the {y} file has no passenger columns ({head[:80]}); read it before publishing")
        f.write_text(text, encoding="utf-8", newline="\n")
        log(f"  {y}: {text.count(chr(10)) - 1:,} rows")
        page = s.get(URL, headers=UA, timeout=120).text   # a fresh form for the next post
    (CACHE / "read.json").write_text(json.dumps({"read": date.today().isoformat(), "latest": last}), encoding="utf-8")


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def assemble():
    meta = json.loads((CACHE / "read.json").read_text(encoding="utf-8"))
    last = meta["latest"]
    months = [f"{y}-{m:02d}" for y in range(FIRST_YEAR, int(last[:4]) + 1) for m in range(1, 13) if f"{y}-{m:02d}" <= last]
    mi = {m: k for k, m in enumerate(months)}
    years = list(range(FIRST_YEAR, int(last[:4]) + 1))
    KEYS = ("in", "out", "seats_in", "seats_out", "flights_in", "flights_out", "cargo_in", "cargo_out", "island")
    monthly = {}
    def series(ap):
        return monthly.setdefault(ap, {k: [0.0] * len(months) for k in KEYS})
    routes, places, carriers = {}, {}, {}
    for y in years:
        p = CACHE / f"t100_{y}.csv"
        if not p.exists():
            raise SystemExit(f"air_travel: cache/air_travel/t100_{y}.csv is missing (python air_travel.py --refresh)")
        for r in csv.DictReader(io.StringIO(p.read_text(encoding="utf-8"))):
            ym = f"{r['YEAR']}-{int(r['MONTH']):02d}"
            if ym not in mi:
                continue
            k = mi[ym]
            o_pr, d_pr = r["ORIGIN_STATE_ABR"] == "PR", r["DEST_STATE_ABR"] == "PR"
            pax, seats, fl, cargo = f(r["PASSENGERS"]), f(r["SEATS"]), f(r["DEPARTURES_PERFORMED"]), f(r["FREIGHT"]) + f(r["MAIL"])
            if o_pr and d_pr:   # a flight within Puerto Rico (to Vieques or Culebra, say): counted once, at its destination
                for ap in ("ALL", r["DEST"]):
                    series(ap)["island"][k] += pax
                continue
            if not (o_pr or d_pr):
                continue
            way = "in" if d_pr else "out"
            pr_ap, other = (r["DEST"], r["ORIGIN"]) if d_pr else (r["ORIGIN"], r["DEST"])
            oc, os_, ocity, ocountry = (r["ORIGIN_COUNTRY"], r["ORIGIN_STATE_ABR"], r["ORIGIN_CITY_NAME"], r["ORIGIN_COUNTRY_NAME"]) if d_pr else \
                (r["DEST_COUNTRY"], r["DEST_STATE_ABR"], r["DEST_CITY_NAME"], r["DEST_COUNTRY_NAME"])
            for ap in ("ALL", pr_ap):
                s = series(ap)
                s[way][k] += pax
                s["seats_" + way][k] += seats
                s["flights_" + way][k] += fl
                s["cargo_" + way][k] += cargo
            places[other] = [ocity.split(",")[0], os_ if oc == "US" else ocountry, region(oc, os_)]   # city, US state or country, region
            key = (pr_ap, other, int(r["YEAR"]))
            row = routes.setdefault(key, [0.0] * 6)
            i = {"in": 0, "out": 1}[way]
            row[i] += pax
            row[2 + i] += seats
            row[4 + i] += fl
            if pax > 0:
                carriers.setdefault(key, set()).add(r["UNIQUE_CARRIER"])
    # Puerto Rico's airports: those with passengers in the newest five years first, by passengers; the rest (closed or now without airline service) after
    def total(ap, since=0):
        s = monthly[ap]
        return sum(s["in"][since:]) + sum(s["out"][since:]) + sum(s["island"][since:])
    recent = max(0, len(months) - 60)
    aps = sorted((a for a in monthly if a != "ALL" and total(a) > 0), key=lambda a: (-total(a, recent), -total(a)))
    names = airport_names()
    out_m = {}
    for ap in ["ALL"] + aps:   # Puerto Rico as a whole: every series; each airport: passengers only (seats, flights and cargo are on the routes and the island)
        s = monthly[ap]
        out_m[ap] = {k: [round(v) for v in s[k]] for k in (KEYS if ap == "ALL" else ("in", "out", "island"))}
    lists = {}
    for (ap, other, y), v in routes.items():
        if v[0] + v[1] <= 0:   # cargo flights only: their freight is in the island's monthly cargo
            continue
        lists.setdefault(ap, []).append([other, years.index(y), round(v[0]), round(v[1]), round(v[2] + v[3]), round(v[4] + v[5]), len(carriers.get((ap, other, y), ()))])
    for ap in lists:
        lists[ap].sort(key=lambda x: (x[1], -(x[2] + x[3]), x[0]))
    first_with = {ap: months[next(k for k, (a, b, c) in enumerate(zip(out_m[ap]["in"], out_m[ap]["out"], out_m[ap]["island"])) if a or b or c)] for ap in aps}
    doc = {"as_of": meta["read"], "latest": last, "months": months,
           "airports": [{"code": ap, "name": names.get(ap, [ap, None])[0], "municipio": names.get(ap, [None, None])[1], "first": first_with[ap],
                         "recent": total(ap, recent) > 0} for ap in aps],
           "monthly": out_m, "sources": SOURCES,
           "notes": {"read": meta["read"], "counting": "passengers on each non-stop segment: a connection in Puerto Rico counts arriving and leaving, a round trip twice",
                     "in_out": "arriving from and leaving for airports outside Puerto Rico; flights within Puerto Rico are 'island', counted once, at their destination",
                     "cargo": "freight and mail, in pounds", "combined": "U.S. and foreign airlines; the last 3 months of U.S. airlines' domestic reports are not in the combined table until the foreign airlines' are"}}
    rdoc = {"as_of": meta["read"], "latest": last, "years": years, "regions": REGIONS,
            "places": {k: places[k] for k in sorted({x[0] for a in lists.values() for x in a})},
            "columns": ["other", "year", "in", "out", "seats", "flights", "airlines"],
            "routes": {ap: lists[ap] for ap in aps if ap in lists}, "sources": SOURCES}
    return doc, rdoc, popup(doc)


def popup(doc):
    """The last 12 months and the 12 before, for each airport that had passengers in the last 12 months, keyed by FAA code."""
    n = len(doc["months"])
    s12 = lambda a, end: sum(a[max(0, end - 12):end])
    out = {}
    for a in doc["airports"]:
        m = doc["monthly"][a["code"]]
        row = [s12(m["in"], n), s12(m["out"], n), s12(m["island"], n), s12(m["in"], n - 12), s12(m["out"], n - 12)]
        if row[0] + row[1] + row[2] > 0:
            out[FAA.get(a["code"], a["code"])] = row
    return {"latest": doc["latest"], "from": doc["months"][n - 12], "columns": ["in", "out", "island", "in_before", "out_before"], "airports": out,
            "sources": SOURCES}


# Puerto Rico's airports by BTS code: the airport's name and its municipio (BTS gives the city only). JRV is the code BTS uses for Ceiba's José Aponte de la
# Torre airport (FAA RVR); PR1 is BTS's code for a landing place in Cabo Rojo with no FAA code.
AIRPORTS = {
    "SJU": ["Luis Muñoz Marín International", "Carolina"], "BQN": ["Rafael Hernández", "Aguadilla"], "PSE": ["Mercedita", "Ponce"],
    "VQS": ["Antonio Rivera Rodríguez", "Vieques"], "CPX": ["Benjamín Rivera Noriega", "Culebra"], "JRV": ["José Aponte de la Torre", "Ceiba"],
    "SIG": ["Fernando Luis Ribas Dominicci (Isla Grande)", "San Juan"], "MAZ": ["Eugenio María de Hostos", "Mayagüez"], "PR1": ["Cabo Rojo (BTS code PR1)", "Cabo Rojo"],
    "NRR": ["Roosevelt Roads (former naval station)", "Ceiba"], "FAJ": ["Diego Jiménez Torres (closed)", "Fajardo"], "PPD": ["Palmas del Mar", "Humacao"],
}


def airport_names():
    return AIRPORTS


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"))


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not (CACHE / "read.json").exists():
        log("air_travel: cache/air_travel is missing (python air_travel.py --refresh); nothing built")
        return 1 if check else 0
    doc, rdoc, pdoc = assemble()
    doc = place_codes.apply(OUT.name, doc)   # the Census code beside each municipio name (place_codes.py)
    if check:
        bad = 0
        for out, d in ((OUT, doc), (OUT_ROUTES, rdoc), (OUT_POP, pdoc)):
            old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
            same = old is not None and {**old, "built": None} == {**json.loads(dump(d)), "built": None}
            log(f"  {out.name}: {'matches' if same else 'DIFFERS'}")
            bad += not same
        return 1 if bad else 0
    built = date.today().isoformat()
    OUT.write_text(dump({"built": built, **doc}), encoding="utf-8", newline="\n")
    OUT_ROUTES.write_text(dump({"built": built, **rdoc}), encoding="utf-8", newline="\n")
    OUT_POP.write_text(dump({"built": built, **pdoc}), encoding="utf-8", newline="\n")
    a = doc["monthly"]["ALL"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB) and {OUT_ROUTES.name} ({OUT_ROUTES.stat().st_size / 1024:.1f} KB): "
        f"{doc['months'][0]} to {doc['months'][-1]}, airports {[x['code'] for x in doc['airports']]}")
    for y in (1990, 2000, 2010, 2019, 2025):
        ks = [k for k, m in enumerate(doc["months"]) if m.startswith(str(y))]
        log(f"  {y}: in {sum(a['in'][k] for k in ks):,} out {sum(a['out'][k] for k in ks):,} island {sum(a['island'][k] for k in ks):,} "
            f"cargo in {sum(a['cargo_in'][k] for k in ks) / 1e6:.0f}M lb")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="download BTS's yearly files first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published files")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
