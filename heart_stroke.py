"""Deaths from heart disease and from stroke by municipio for the PR Data Observatory: CDC's age-adjusted death rates of adults aged 35 and over, 3-year
averages, for the 78 municipios and Puerto Rico, by sex. HANDOFF decision 114, step 2; docs/heart-stroke-deaths.md.

    python heart_stroke.py --refresh   # find and read CDC's datasets into cache/heart_stroke/, then build
    python heart_stroke.py             # build site/data/heart_stroke_series.json from the cache (no network)
    python heart_stroke.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read (data.cdc.gov, Socrata, no key; CDC's Interactive Atlas of Heart Disease and Stroke): one dataset for each cause and each 3-year window,
"Heart Disease Mortality Data Among US Adults (35+) by State/Territory and County" and "Stroke Mortality Data Among US Adults (35+) by State/Territory and
County". --refresh finds them in the site's catalog by name, so a new window is read as soon as CDC publishes it, and keeps Puerto Rico's rows and the
nation's. Deaths are those of residents, from death certificates (National Vital Statistics System): heart disease is ICD-10 I00-I09, I11, I13 and
I20-I51; stroke is I60-I69 (underlying cause).
What is published: for each cause, for both sexes together, men and women, the age-adjusted deaths per 100,000 adults aged 35 and over a year, averaged
over three years. The municipio rates are CDC's spatially smoothed rates (each borrows from its neighbours, which steadies the small municipios); Puerto
Rico's and the nation's are not smoothed. A window is labeled by its last year (2024 is 2022 to 2024); CDC labels it by the middle year. A rate CDC marks
"Insufficient Data" stays empty. CDC's rows by race and ethnicity are not read.
Nothing is estimated here: every figure is CDC's.
"""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "heart_stroke"
RAW = CACHE / "cdc_rows.json"
OUT = DATA / "heart_stroke_series.json"
GEO = DATA / "population_series.json"   # the municipios' ids and names, in the order every series file uses
CATALOG = "https://api.us.socrata.com/api/catalog/v1"
RESOURCE = "https://data.cdc.gov/resource/{id}.json"
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
NAME = re.compile(r"^(Heart Disease|Stroke) Mortality Data Among US Adults \(35\+\) by State/Territory and County")
CAUSES = {"Heart Disease Mortality": "hd", "Stroke Mortality": "stroke"}
# The datasets known on 2026-12-01 (cause, window's middle year: id). A refresh that finds fewer than these stops: the catalog search failed, not CDC.
KNOWN = {("hd", 2015): "48mw-5apu", ("hd", 2016): "mfvi-hkb9", ("hd", 2017): "6x7h-usvx", ("hd", 2018): "s6p7-fvbw", ("hd", 2019): "jiwm-ppbh", ("hd", 2020): "55yu-xksw",
         ("hd", 2022): "th8y-thx5", ("hd", 2023): "mri7-5jtw",
         ("stroke", 2015): "kgsi-35re", ("stroke", 2016): "v246-z5tb", ("stroke", 2017): "tqwu-4a7k", ("stroke", 2018): "ua33-yiiu", ("stroke", 2019): "g5fg-bgtw",
         ("stroke", 2020): "vutr-sfkh", ("stroke", 2022): "cpdh-8cna", ("stroke", 2023): "y5ii-knwc"}
SEXES = {"Overall": "", "Male": "_m", "Female": "_f"}
G = "Health · Deaths from heart disease and stroke"
SOURCES = {
    "cdc_dhdsp": {"name": "CDC, Division for Heart Disease and Stroke Prevention: Heart Disease Mortality and Stroke Mortality Data Among US Adults (35+) by State/Territory and County",
                  "url": "https://www.cdc.gov/heart-disease-stroke-atlas/about/index.html", "license": "US Government work (no US copyright); cite CDC",
                  "note": "From the Interactive Atlas of Heart Disease and Stroke; deaths from the National Vital Statistics System. One dataset on data.cdc.gov for each cause and 3-year window."},
}
REF = "CDC, Interactive Atlas of Heart Disease and Stroke: mortality data among US adults (35+) by county, 3-year averages (National Vital Statistics System)"


def log(*a):
    print(*a, flush=True)


def discover(get):
    """The datasets of both causes in data.cdc.gov's catalog: [(id, name)]. `get(url, params)` returns the parsed JSON."""
    found, off = {}, 0
    while True:
        d = get(CATALOG, {"domains": "data.cdc.gov", "q": "Mortality Data Among US Adults (35+) by State/Territory and County", "only": "datasets", "limit": 100, "offset": off})
        for r in d.get("results", []):
            x = r["resource"]
            if NAME.match(x["name"]):
                found[x["id"]] = x["name"]
        off += 100
        if off >= min(int(d.get("resultSetSize", 0)), 1000) or not d.get("results"):
            break
    return sorted(found.items())


def refresh():
    import requests

    def get(url, params):
        r = requests.get(url, params=params, headers=UA, timeout=180)
        r.raise_for_status()
        return r.json()
    sets = dict(discover(get))
    for i in KNOWN.values():   # a known dataset the catalog search did not return is still read
        sets.setdefault(i, "")
    keep = ("year", "locationabbr", "locationid", "geographiclevel", "topic", "data_value", "data_value_unit", "data_value_type", "data_value_footnote", "stratification1", "stratification2")
    out = []
    for i, name in sorted(sets.items()):
        rows = get(RESOURCE.format(id=i), {"$where": "locationabbr in ('PR','US') and stratification2='Overall'", "$limit": 50000, "$order": ":id"})
        meta = get(f"https://data.cdc.gov/api/views/{i}.json", {})
        out.append({"id": i, "name": meta.get("name") or name, "updated": date.fromtimestamp(meta.get("rowsUpdatedAt") or 0).isoformat(),
                    "rows": [{k: x.get(k) for k in keep} for x in rows]})
        log(f"  {i}: {len(rows)} rows  {meta.get('name')}")
    have = {(CAUSES.get(s["rows"][0]["topic"]), int(s["rows"][0]["year"])) for s in out if s["rows"]}
    missing = sorted(set(KNOWN) - have)
    if missing:
        raise SystemExit(f"heart_stroke: CDC's datasets for {missing} were not read; nothing written")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps({"read": date.today().isoformat(), "sets": out}), encoding="utf-8")


def num(v):
    try:
        return round(float(v), 1)
    except (TypeError, ValueError):
        return None


def windows(sets):
    """{(cause, last year of the window): dataset}, one for each cause and window: when CDC has published a window twice, the dataset updated last."""
    out = {}
    for s in sets:
        if not s["rows"]:
            continue
        cause, mid = CAUSES.get(s["rows"][0]["topic"]), {int(x["year"]) for x in s["rows"]}
        if cause is None or len(mid) != 1:
            raise SystemExit(f"heart_stroke: dataset {s['id']} is not one cause and one window; read it before publishing")
        k = (cause, mid.pop() + 1)
        if k not in out or s["updated"] > out[k]["updated"]:
            out[k] = s
    return out


def assemble(raw, ids, names):
    W = windows(raw["sets"])
    years = sorted({y for _, y in W})
    at = {g: k for k, g in enumerate(ids)}
    vars_, nation, datasets = [], {}, {}
    labels = {"hd": "Heart disease", "stroke": "Stroke"}
    who = {"": "", "_m": ", men", "_f": ", women"}
    whose = {"": "adults", "_m": "men", "_f": "women"}
    codes = {"hd": "ICD-10 codes I00 to I09, I11, I13 and I20 to I51", "stroke": "ICD-10 codes I60 to I69"}
    for cause in ("hd", "stroke"):
        for sex, suf in SEXES.items():
            ys, us = {}, {}
            for y in years:
                s = W.get((cause, y))
                if s is None:
                    continue
                datasets.setdefault(cause, {})[str(y)] = s["id"]
                vals = [None] * len(ids)
                for x in s["rows"]:
                    if x.get("stratification1") != sex or x.get("stratification2") != "Overall":
                        continue
                    if x["locationabbr"] == "US":
                        us[str(y)] = num(x.get("data_value"))
                        continue
                    g = "72" if x.get("geographiclevel") != "County" else str(x.get("locationid") or "").zfill(5)
                    if g in at:
                        vals[at[g]] = num(x.get("data_value"))
                if sum(v is not None for v in vals[:-1]) < 70 or vals[-1] is None:
                    raise SystemExit(f"heart_stroke: {cause}{suf} {y} has too few municipios or no Puerto Rico rate; read CDC's dataset {s['id']} before publishing")
                ys[str(y)] = vals
            nation[f"{cause}_deaths{suf}"] = us
            vars_.append({
                "key": f"{cause}_deaths{suf}", "group": G,
                "label": f"{labels[cause]} deaths{who[suf]}, per 100,000 aged 35 and over (age-adjusted, 3-year average)", "unit": "per 100,000", "d": 1, "type": "rate",
                "sources": ["cdc_dhdsp"], "ref": REF,
                "definition": (f"Deaths from {labels[cause].lower()} a year for each 100,000 {whose[suf]} aged 35 and over who live in the municipio, averaged over three years and "
                               f"age-adjusted to the 2000 US standard population, so that places with older and younger residents can be compared. The year shown is the last of the "
                               f"three (2024 is 2022 to 2024); CDC labels the same window by its middle year. Deaths are counted by the underlying cause on the death certificate "
                               f"({codes[cause]}), for residents, from the National Vital Statistics System. The rate of a municipio is CDC's spatially smoothed rate: it borrows from "
                               f"the neighbouring municipios, which steadies the places with few deaths and softens real differences between neighbours. The Puerto Rico figure is "
                               f"CDC's rate for the island and is not smoothed. A rate depends on how the cause of death is written on the certificate. CDC publishes no window "
                               f"ending in 2022."),
                "family": "heart_stroke", "counted": False, "noPerHU": True, "years": ys})
    last = str(years[-1])
    notes = {"read": raw["read"], "windows": {str(y): f"{y - 2}-{y}" for y in years}, "latest": last,
             "ages": "adults aged 35 and over", "standard": "age-adjusted to the 2000 US standard population",
             "smoothing": "municipio rates are CDC's spatially smoothed rates; Puerto Rico's and the nation's are not smoothed",
             "nation": nation, "datasets": datasets,
             "codes": {"hd": "I00-I09, I11, I13, I20-I51", "stroke": "I60-I69"}}
    return {"as_of": max(s["updated"] for s in W.values()), "years": years, "geo": {"ids": list(ids), "names": list(names)}, "vars": vars_, "sources": SOURCES, "notes": notes}


def geo():
    g = json.loads(GEO.read_text(encoding="utf-8"))["geo"]
    return g["ids"], g["names"]


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("heart_stroke: cache/heart_stroke/cdc_rows.json is missing (python heart_stroke.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")), *geo())
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['vars'])} series, windows ending {doc['years'][0]} to {doc['years'][-1]}")
    for v in doc["vars"]:
        y = doc["notes"]["latest"]
        m = [x for x in v["years"][y][:-1] if x is not None]
        log(f"  {v['key']:16s} {y}: Puerto Rico {v['years'][y][-1]}, municipios {min(m)} to {max(m)} ({len(m)} with a rate), nation {doc['notes']['nation'][v['key']].get(y)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="find and read CDC's datasets first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
