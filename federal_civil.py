"""Federal civil cases filed in the U.S. District Court for the District of Puerto Rico, counted by year (site/data/federal_civil.json).

    python federal_civil.py             build site/data/federal_civil.json from cache/economy/fjc_civil_pr.json
    python federal_civil.py --refresh   download the file again first (333 MB zipped) and read it
    python federal_civil.py --check     say whether the published file matches a new build

Source: Federal Judicial Center, Integrated Database (IDB), civil cases filed, terminated and pending from 1988
(https://www.fjc.gov/research/idb), the tab-delimited file cv88on.zip (333 MB zipped, 2 GB unzipped; no key, no login).
A work of the U.S. Government.

The build reads the file as a stream, keeps the rows of district 04 (Puerto Rico) and seven coded columns, and never
keeps the two columns that name the parties (PLT, DEF). What it saves, cache/economy/fjc_civil_pr.json, holds no name
and no docket number. What it publishes is one row for each calendar year: counts only.

The counts are for Puerto Rico as a whole. The file has a COUNTY column (the county of residence of the first listed
plaintiff, as the clerk coded it), but it is not reliable for Puerto Rico (docs/federal-civil.md), so nothing is
published by municipio. Where the events of a case happened is not in the file, and the court sits in San Juan.
A case filed is a claim made, not a claim proved.
"""
import argparse
import io
import json
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
URL = "https://www.fjc.gov/sites/default/files/idb/textfiles/cv88on_0.zip"
PAGE = "https://www.fjc.gov/research/idb"
ZIP = ROOT / "cache" / "fjc" / "cv88on.zip"
CACHE = ROOT / "cache" / "economy" / "fjc_civil_pr.json"
OUT = ROOT / "site" / "data" / "federal_civil.json"
DISTRICT = "04"                      # the District of Puerto Rico in the IDB
COLS = ("ORIGIN", "FILEDATE", "JURIS", "NOS", "COUNTY", "TERMDATE", "DISP")
NAMES = ("PLT", "DEF")               # party names: never read into memory beyond the line, never saved
FIRST, LAST = 1988, 2025             # full calendar years of filing in the file: raise LAST when a file holds the whole next year

# Nature of suit: the codes of the civil cover sheet (form JS 44), under the sheet's own headings. Foreclosure (220) is
# kept apart from the rest of "Real property" because it is the largest single code in Puerto Rico. The first test that
# matches wins; "other" takes every code left (the sheet's "Other statutes", and any code not on the sheet).
GROUPS = (
    ("foreclosure", lambda n: n == 220),
    ("contract", lambda n: 110 <= n <= 199),
    ("real_property", lambda n: 210 <= n <= 290),
    ("torts", lambda n: 310 <= n <= 385 and n not in (375, 376)),   # 375 False Claims Act and 376 Qui Tam are under the sheet's "Other statutes"
    ("civil_rights", lambda n: 440 <= n <= 448),
    ("prisoner", lambda n: n == 463 or 510 <= n <= 560),
    ("labor", lambda n: 710 <= n <= 799),
    ("social_security", lambda n: 861 <= n <= 865),
    ("forfeiture", lambda n: 610 <= n <= 690),
    ("bankruptcy", lambda n: n in (422, 423)),
    ("property_rights", lambda n: 820 <= n <= 840 or n == 880),
    ("tax", lambda n: n in (870, 871)),
    ("immigration", lambda n: n in (462, 465)),
    ("other", lambda n: True),
)
JURIS = {"1": "us_plaintiff", "2": "us_defendant", "3": "federal_question", "4": "diversity"}   # the basis of jurisdiction on the cover sheet
COLUMNS = ["year", "filed"] + [g for g, _ in GROUPS] + list(JURIS.values()) + ["juris_other"]
SOURCES = {"fjc_idb_civil": {"name": "Federal Judicial Center, Integrated Database: civil cases filed, terminated and pending, 1988 to present", "url": PAGE,
                             "license": "US Government work (no US copyright)"}}
NOTES = {
    "place": "the U.S. District Court for the District of Puerto Rico (district code 04): Puerto Rico as a whole; nothing by municipio, because the file's county "
             "column is not reliable for Puerto Rico (docs/federal-civil.md)",
    "year": "the calendar year of the filing date; cases filed before 1988 that were still open then are in the source file but not counted here",
    "filed": "every record of the file with a filing date in the year: new cases, cases removed from a Puerto Rico court, cases transferred in and cases reopened. "
             "A reopened case is a new record, so it counts again in the year it was reopened.",
    "groups": "the nature of suit the filer marked on the civil cover sheet (form JS 44), under the sheet's headings; foreclosure (code 220) apart from the rest of "
              "real property; other = the sheet's 'Other statutes' and any code not on the sheet",
    "juris": "the basis of jurisdiction on the cover sheet: the United States as plaintiff, the United States as defendant, a federal question, or diversity of "
             "citizenship (parties from different states or countries); juris_other = any other code",
    "claims": "a case filed is a claim made, not a claim proved; the counts say nothing about who was right",
    "names": "the build never keeps the two columns that name the parties, and no docket number is kept",
}


def log(*a):
    print(*a, flush=True)


def group_of(nos):
    n = int(nos) if nos.isdigit() else -1
    return next(g for g, test in GROUPS if test(n))


def download(refresh=False):
    import requests
    if ZIP.exists() and not refresh:
        return ZIP
    ZIP.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(ZIP, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return ZIP


def read(refresh=False):
    """The cache: {"file", "file_date", "columns", "rows"}, the Puerto Rico rows with the coded columns only."""
    if CACHE.exists() and not refresh:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    z = zipfile.ZipFile(download(refresh))
    info = z.infolist()[0]
    out = []
    with z.open(info) as f:
        tx = io.TextIOWrapper(f, encoding="latin-1", newline="")
        head = tx.readline().rstrip("\r\n").split("\t")
        if not set(COLS + NAMES + ("DISTRICT",)) <= set(head):
            raise SystemExit(f"FJC civil file: columns changed: {head}")
        i_d, take = head.index("DISTRICT"), [head.index(c) for c in COLS]
        for line in tx:
            p = line.split("\t")
            if len(p) == len(head) and p[i_d] == DISTRICT:
                out.append([p[i].strip() for i in take])
    if len(out) < 50000:
        raise SystemExit(f"FJC civil file: only {len(out)} Puerto Rico rows: the district code may have changed")
    doc = {"file": info.filename, "file_date": "%04d-%02d-%02d" % info.date_time[:3], "columns": COLS, "rows": out}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return doc


def assemble(raw):
    """One row for each year of filing, FIRST to LAST: the cases filed, by nature of suit and by basis of jurisdiction."""
    if tuple(raw["columns"]) != COLS:
        raise SystemExit(f"federal_civil: the cache has other columns: {raw['columns']}")
    i_filed, i_juris, i_nos = COLS.index("FILEDATE"), COLS.index("JURIS"), COLS.index("NOS")
    at = {c: i for i, c in enumerate(COLUMNS)}
    rows = {y: [y] + [0] * (len(COLUMNS) - 1) for y in range(FIRST, LAST + 1)}
    for r in raw["rows"]:
        filed = r[i_filed]
        y = int(filed[-4:]) if len(filed) == 10 and filed[-4:].isdigit() else 0
        if y not in rows:
            continue
        row = rows[y]
        row[at["filed"]] += 1
        row[at[group_of(r[i_nos])]] += 1
        row[at[JURIS.get(r[i_juris], "juris_other")]] += 1
    out = [rows[y] for y in sorted(rows)]
    for row in out:   # the two splits each add up to the year's cases
        g = sum(row[at[k]] for k, _ in GROUPS)
        j = sum(row[at[k]] for k in list(JURIS.values()) + ["juris_other"])
        if not row[at["filed"]] == g == j or row[at["filed"]] < 300:
            raise SystemExit(f"federal_civil: {row[0]}: {row[at['filed']]} cases, {g} by nature of suit, {j} by jurisdiction")
    return {"as_of": raw["file_date"], "file": raw["file"], "district": "Puerto Rico", "years": [FIRST, LAST], "columns": COLUMNS, "rows": out,
            "sources": SOURCES, "notes": NOTES}


def build(do_refresh=False, check=False):
    if not CACHE.exists() and not ZIP.exists() and not do_refresh:
        log("federal_civil: cache/economy/fjc_civil_pr.json is missing (python federal_civil.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(read(do_refresh))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    at = COLUMNS.index("filed")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): file of {doc['as_of']}, {sum(r[at] for r in doc['rows']):,} cases filed {FIRST} to {LAST}, "
        f"{doc['rows'][-1][at]:,} in {LAST}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
