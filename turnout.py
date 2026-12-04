"""Election turnout by municipio for the PR Data Observatory: registered voters, ballots cast and turnout in the general elections of 2016, 2020 and 2024.
HANDOFF decision 118; docs/turnout.md.

    python turnout.py --refresh   # read the election commission's result files into cache/turnout/, then build
    python turnout.py             # build site/data/turnout_series.json from the cache (no network)
    python turnout.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read: the general canvass ("Escrutinio General") of each general election on the results sites of the Comisión Estatal de Elecciones (CEE): for the
governor's ballot, one XML file for Puerto Rico and one for each municipio (79 small files an election, no key). The sites of 2016 and 2020 are read at the
Azure addresses that their ceepur.org names point to: the certificates of those two names have expired, and the Azure names carry a valid one. No check is
switched off.
What is kept, and nothing else: the registered voters, the total ballots and the turnout the CEE states. The files also hold the votes of each party and
candidate. The build does not read them into the cache and the observatory does not publish them (decision 118: turnout and registration only).
Also read: the US Census Bureau's population aged 18 and over of each municipio on 1 July of the election year (intercensal estimates for 2016, Vintage
2025 for 2020 and 2024).
What is published, for the 78 municipios and Puerto Rico and each election year: registered voters, ballots cast for governor, turnout (ballots for each
100 registered voters) and ballots for each 100 residents aged 18 and over. The CEE's list of registered voters shrank far more than the adult
population between these elections, so the first rate moves with the list; the second does not, and is the one to compare across years.
Every count is the CEE's or the Census Bureau's. The build recomputes the CEE's rate from its two counts and stops if it is not the CEE's own.
"""

import argparse
import json
import re
import sys
import time
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "turnout"
RAW = CACHE / "cee_turnout.json"
OUT = DATA / "turnout_series.json"
GEO = DATA / "population_series.json"
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
# year: (address of the general canvass, the page a person opens)
EVENTS = {
    2016: ("https://elecciones-2016.azurewebsites.net/Escrutinio_General_77", "https://elecciones2016.ceepur.org/Escrutinio_General_77/index.html"),
    2020: ("https://elecciones-2020.azurewebsites.net/Escrutinio_General_93", "https://elecciones2020.ceepur.org/Escrutinio_General_93/index.html"),
    2024: ("https://elecciones2024.ceepur.org/Escrutinio_General_123", "https://elecciones2024.ceepur.org/Escrutinio_General_123/index.html"),
}
# population aged 18 and over on 1 July of the election year: (file, the file's YEAR code, the island's total in the file of 2026-12-04)
POP = {2016: ("cc-est2020int-agesex-72.csv", "8"), 2020: ("cc-est2025-agesex-72.csv", "2"), 2024: ("cc-est2025-agesex-72.csv", "6")}
POP_URLS = {"cc-est2020int-agesex-72.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/county/asrh/cc-est2020int-agesex-72.csv",
            "cc-est2025-agesex-72.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/puerto-rico/asrh/cc-est2025-agesex-72.csv"}
G = "Communities · Election turnout"
SOURCES = {
    "cee_results": {"name": "Comisión Estatal de Elecciones de Puerto Rico, general canvass (Escrutinio General) of the general elections of 2016, 2020 and 2024",
                    "url": "https://www.ceepur.org/", "license": "Public record of the Government of Puerto Rico; no license stated",
                    "note": "The governor's ballot, by municipio. The observatory reads the registered voters, the ballots and the turnout, and no vote of a party or candidate."},
    "census_pep": {"name": "US Census Bureau, population aged 18 and over by municipio on 1 July: intercensal estimates 2010-2020 and Vintage 2025",
                   "url": "https://www2.census.gov/programs-surveys/popest/datasets/", "license": "US Government work (no US copyright)",
                   "note": "cc-est2020int-agesex-72 (2016) and cc-est2025-agesex-72 (2020 and 2024), column AGE18PLUS_TOT."},
}
REF = "Comisión Estatal de Elecciones de Puerto Rico, Escrutinio General of each general election: governor's ballot, by municipio"


def log(*a):
    print(*a, flush=True)


def fold(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z]", "", s.lower())


def rows(xml):
    """The labelled quantities of a result file: {Spanish label: text}. Only the rows of its summary tables, never an option (a candidate or a party)."""
    out = {}
    for label, qty in re.findall(r"<rowp?><desc><es>([^<]*)</es><en>[^<]*</en></desc><qty>([^<]*)</qty>", xml):
        out.setdefault(" ".join(label.split()), qty.strip())
    return out


def figures(xml):
    """(registered voters, ballots, the CEE's turnout in percent) from a result file, or raises ValueError when one is missing."""
    r = rows(xml)
    try:
        reg = int(r["INSCRITOS EN COLEGIOS REPORTADOS"].replace(",", ""))
        bal = int(r["TOTAL DE PAPELETAS"].replace(",", ""))
        pct = float(next(v for k, v in r.items() if k.startswith("PARTICIPACI") and "ELECTORAL" not in k))
    except (KeyError, StopIteration, ValueError) as e:
        raise ValueError(f"a figure is missing ({e})")
    return reg, bal, pct


def municipio_files(xml):
    """[(file name, municipio name)] from the map file of the governor's ballot."""
    return re.findall(r"<listoption><value>(GOBERNADOR_[^<]+\.xml)</value><desc><es>([^<]*)</es>", xml)


def refresh():
    import requests
    out = {"read": date.today().isoformat(), "years": {}}
    for year, (base, _) in EVENTS.items():
        def get(name):
            r = requests.get(f"{base}/data/{name}", headers=UA, timeout=120)
            r.raise_for_status()
            return r.content.decode("latin-1")
        files = municipio_files(get("GOBERNADOR_Mapa_Municipios.xml"))
        if len(files) != 78:
            raise SystemExit(f"turnout: {year} lists {len(files)} municipios, not 78; nothing written")
        got = {"island": list(figures(get("GOBERNADOR_Resumen.xml"))), "municipios": {}}
        for name, muni in files:
            got["municipios"][muni] = list(figures(get(name)))   # only the three figures are kept: no vote of a candidate or a party enters the cache
            time.sleep(0.2)
        out["years"][str(year)] = got
        log(f"  {year}: Puerto Rico {got['island']}")
    import csv
    out["adults"] = {}
    files = {}
    for name, url in POP_URLS.items():
        r = requests.get(url, headers=UA, timeout=180)
        r.raise_for_status()
        files[name] = list(csv.DictReader(r.content.decode("latin-1").splitlines()))
    for year, (name, code) in POP.items():
        out["adults"][str(year)] = {"72" + str(x["MUNICIPIO"]).zfill(3): int(x["AGE18PLUS_TOT"]) for x in files[name] if x["YEAR"] == code}
        if len(out["adults"][str(year)]) != 78:
            raise SystemExit(f"turnout: the population file of {year} has {len(out['adults'][str(year)])} municipios, not 78; nothing written")
        log(f"  {year}: {sum(out['adults'][str(year)].values()):,} residents aged 18 and over")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


def geo():
    g = json.loads(GEO.read_text(encoding="utf-8"))["geo"]
    return g["ids"], g["names"]


def assemble(raw, ids, names):
    at = {fold(n): i for i, n in enumerate(names[:-1])}
    years = sorted(int(y) for y in raw["years"])
    reg, bal, pct, per, island = {}, {}, {}, {}, {}
    for y in years:
        got = raw["years"][str(y)]
        R, B, T = [None] * len(ids), [None] * len(ids), [None] * len(ids)
        for muni, (r, b, p) in got["municipios"].items():
            i = at.get(fold(muni))
            if i is None:
                raise SystemExit(f"turnout: {y} has a municipio the observatory does not know: {muni}")
            if not r or abs(b / r * 100 - p) > 0.011:
                raise SystemExit(f"turnout: {muni} {y}: {b} ballots of {r} registered is not the commission's {p}%; read its file before publishing")
            R[i], B[i], T[i] = r, b, round(b / r * 100, 1)
        if any(v is None for v in R[:-1]):
            raise SystemExit(f"turnout: {y} is missing a municipio")
        r, b, p = got["island"]
        R[-1], B[-1], T[-1] = r, b, round(b / r * 100, 1)
        A = raw["adults"][str(y)]
        adults = [A.get(g) for g in ids[:-1]]
        if any(v is None or v <= 0 for v in adults):
            raise SystemExit(f"turnout: {y} has a municipio with no population aged 18 and over")
        adults.append(sum(adults))
        per[str(y)] = [round(x / a * 100, 1) for x, a in zip(B, adults)]
        island[str(y)] = {"registered": r, "ballots": b, "turnout_pct": T[-1], "adults": adults[-1], "ballots_per_100_adults": per[str(y)][-1],
                          "registered_per_100_adults": round(r / adults[-1] * 100, 1), "municipios_registered": sum(R[:-1]), "municipios_ballots": sum(B[:-1])}
        reg[str(y)], bal[str(y)], pct[str(y)] = R, B, T
    span = f"{years[0]}, {years[1]} and {years[-1]}" if len(years) == 3 else ", ".join(map(str, years))
    common = (f" From the general canvass of the Comisión Estatal de Elecciones for the governor's ballot, in the general elections of {span}. The commission counts as registered the "
              "voters on its list in the voting places that reported. That list shrank far more than the adult population between these elections, so the turnout of registered "
              "voters also moves when the list changes. The observatory publishes turnout and registration only, and no vote of a party or candidate.")
    vars_ = [
        {"key": "turnout_pct", "group": G, "label": "Election turnout, governor's ballot (% of registered voters)", "unit": "%", "d": 1, "type": "rate", "sources": ["cee_results"], "ref": REF,
         "definition": "Ballots cast for governor for each 100 registered voters of the municipio, in a general election." + common +
                       " It is a share of registered voters, not of the residents old enough to vote: a place where few people register shows a high rate with few voters.",
         "family": "turnout", "counted": False, "noPerHU": True, "years": pct},
        {"key": "ballots_per_adult_pct", "group": G, "label": "Ballots cast for governor for each 100 residents aged 18 and over", "unit": "%", "d": 1, "type": "rate",
         "sources": ["cee_results", "census_pep"], "ref": REF + "; US Census Bureau, population aged 18 and over on 1 July of the election year",
         "definition": "Ballots cast for governor in a general election for each 100 residents of the municipio aged 18 and over (the Census Bureau's estimate for 1 July of the "
                       "election year). Unlike the turnout of registered voters, it does not move when the voter list changes, so it is the rate to compare one election with "
                       "another. Residents aged 18 and over include people who cannot vote, and a voter can be registered in a municipio where they no longer live, so it is not "
                       "the share of eligible people who voted." + common,
         "family": "turnout", "counted": False, "noPerHU": True, "years": per},
        {"key": "voters_registered", "group": G, "label": "Registered voters (general election)", "unit": "voters", "d": 0, "type": "count", "sources": ["cee_results"], "ref": REF,
         "definition": "Registered voters of the municipio in the voting places that reported, in a general election." + common,
         "family": "turnout", "counted": True, "noPerHU": True, "years": reg},
        {"key": "ballots_cast", "group": G, "label": "Ballots cast for governor (general election)", "unit": "ballots", "d": 0, "type": "count", "sources": ["cee_results"], "ref": REF,
         "definition": "Total ballots for governor counted in the municipio in a general election, with blank and void ballots." + common,
         "family": "turnout", "counted": True, "noPerHU": True, "years": bal},
    ]
    notes = {"read": raw["read"], "elections": years, "island": island, "pages": {str(y): EVENTS[y][1] for y in years if y in EVENTS},
             "ballot": "governor", "not_read": "votes by party and candidate (decision 118)",
             "registered": "registered voters in the voting places that reported; the commission's own note says its participation figures refer to active voters"}
    return {"as_of": raw["read"], "years": years, "geo": {"ids": list(ids), "names": list(names)}, "vars": vars_, "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("turnout: cache/turnout/cee_turnout.json is missing (python turnout.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")), *geo())
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['vars'])} series, elections {doc['years']}")
    names = doc["geo"]["names"]
    for y, i in doc["notes"]["island"].items():
        t = doc["vars"][0]["years"][y]
        m = sorted((v, n) for v, n in zip(t[:-1], names))
        log(f"  {y}: {i['ballots_per_100_adults']} ballots and {i['registered_per_100_adults']} registered per 100 adults ({i['adults']:,})")
        log(f"  {y}: Puerto Rico {i['turnout_pct']}% ({i['ballots']:,} of {i['registered']:,}); municipios {m[0][0]}% ({m[0][1]}) to {m[-1][0]}% ({m[-1][1]}); "
            f"sum of municipios {i['municipios_registered']:,} registered, {i['municipios_ballots']:,} ballots")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="read the commission's files first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
