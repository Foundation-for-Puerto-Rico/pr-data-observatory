"""Flood insurance under the National Flood Insurance Program (NFIP), by municipio: policies in force and claims.

Source: FEMA, OpenFEMA data sets NfipPolicies and NfipClaims, version 3 (https://www.fema.gov/about/openfema/data-sets), no key.
FEMA redacts the records: no name, no address, coordinates rounded to one decimal of a degree. This module reads only the
columns it needs and publishes totals by municipio.

    policies(names, geoids)   policies in force on 31 December of each year, their coverage and their premium
    claims(names, geoids)     claims by year of loss and the amount paid

A record is placed by the first five digits of FEMA's censusGeoid (the census block group of the property) and, for a claim
without one, by FEMA's countyCode. Records with neither count in Puerto Rico's value and in no municipio.
economy_series.py writes the series: python economy_series.py --nfip [--refresh]
"""
import datetime as dt
import json
import time
from pathlib import Path

import requests

API = "https://www.fema.gov/api/open/v3/"
PAGE = "https://www.fema.gov/about/openfema/data-sets"
CACHE = Path(__file__).parent / "cache" / "economy"
PAGE_SIZE = 10000
POLICY_COLS = ["policyCount", "policyEffectiveDate", "policyTerminationDate", "cancellationDateOfFloodPolicy", "censusGeoid",
               "totalBuildingInsuranceCoverage", "totalContentsInsuranceCoverage", "totalInsurancePremiumOfThePolicy"]
CLAIM_COLS = ["yearOfLoss", "countyCode", "censusGeoid", "amountPaidOnBuildingClaim", "amountPaidOnContentsClaim", "amountPaidOnIncreasedCostOfComplianceClaim"]
FIRST_POLICY_YEAR = 2009   # FEMA's file holds policies that took effect from 2009-01-01, so 31 December 2009 is the first complete day
FIRST_CLAIM_YEAR = 1978    # FEMA's claims file starts with losses in 1978; the policies start in 2009


def fetch(entity, state_field, cols, refresh=False):
    """Every Puerto Rico record of an OpenFEMA entity, the chosen columns only; cached as one JSON file with the date FEMA ran it."""
    f = CACHE / f"nfip_{entity}.json"
    if f.exists() and not refresh:
        return json.loads(f.read_text(encoding="utf-8"))
    rows, skip, total, run = [], 0, None, None
    while total is None or skip < total:
        for attempt in range(5):
            r = requests.get(API + entity, params={"$filter": f"{state_field} eq 'PR'", "$select": ",".join(cols), "$top": PAGE_SIZE, "$skip": skip,
                                                   "$count": "true", "$orderby": "id", "$format": "json"}, timeout=180)
            if r.status_code == 200:
                break
            time.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"OpenFEMA {entity}: HTTP {r.status_code} at row {skip}")
        d = r.json()
        total, run = d["metadata"]["count"], d["metadata"]["rundate"]
        got = d[entity]
        if not got:
            break
        rows += [[x.get(c) for c in cols] for x in got]
        skip += len(got)
    if len(rows) != total:
        raise SystemExit(f"OpenFEMA {entity}: {len(rows)} rows read, {total} expected")
    out = {"entity": entity, "read": run, "cols": cols, "rows": rows}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out), encoding="utf-8")
    return out


def _muni(geoid, county, known):
    g = str(geoid or "")[:5]
    if g in known:
        return g
    c = str(county or "")[:5]
    return c if c in known else None


def _day(s):
    return dt.date.fromisoformat(s[:10]) if s else None


def policies(names, geoids, refresh=False):
    """{key: {year: [78 municipios..., Puerto Rico]}} for policies in force on 31 December, and a note of how many were placed."""
    d = fetch("NfipPolicies", "propertyState", POLICY_COLS, refresh)
    ci = {c: i for i, c in enumerate(d["cols"])}
    known, idx = set(geoids) - {"72"}, {g: i for i, g in enumerate(geoids)}
    last = int(d["read"][:4]) - 1   # the last 31 December before FEMA's run
    keys = ("nfip_policies", "nfip_coverage", "nfip_premium")
    out = {k: {y: [0] * len(geoids) for y in range(FIRST_POLICY_YEAR, last + 1)} for k in keys}
    placed = {y: [0, 0] for y in range(FIRST_POLICY_YEAR, last + 1)}
    isl = idx["72"]
    for r in d["rows"]:
        start, end, cancel = _day(r[ci["policyEffectiveDate"]]), _day(r[ci["policyTerminationDate"]]), _day(r[ci["cancellationDateOfFloodPolicy"]])
        if not start or not end:
            continue
        if cancel and cancel < end:
            end = cancel
        n = r[ci["policyCount"]] or 0
        cov = (r[ci["totalBuildingInsuranceCoverage"]] or 0) + (r[ci["totalContentsInsuranceCoverage"]] or 0)
        prem = r[ci["totalInsurancePremiumOfThePolicy"]] or 0
        m = _muni(r[ci["censusGeoid"]], None, known)
        for y in range(max(start.year, FIRST_POLICY_YEAR), min(end.year, last) + 1):
            if start <= dt.date(y, 12, 31) < end:
                for k, v in zip(keys, (n, cov, prem)):
                    out[k][y][isl] += v
                    if m:
                        out[k][y][idx[m]] += v
                placed[y][0] += n
                placed[y][1] += n if m else 0
    return out, placed, d["read"]


def claims(names, geoids, refresh=False):
    """{key: {year: [78 municipios..., Puerto Rico]}} for claims by year of loss, and a note of how many were placed."""
    d = fetch("NfipClaims", "state", CLAIM_COLS, refresh)
    ci = {c: i for i, c in enumerate(d["cols"])}
    known, idx = set(geoids) - {"72"}, {g: i for i, g in enumerate(geoids)}
    last = int(d["read"][:4]) - 1   # the last complete calendar year
    keys = ("nfip_claims", "nfip_claims_paid")
    out = {k: {y: [0] * len(geoids) for y in range(FIRST_CLAIM_YEAR, last + 1)} for k in keys}
    placed = {y: [0, 0] for y in range(FIRST_CLAIM_YEAR, last + 1)}
    isl = idx["72"]
    for r in d["rows"]:
        y = r[ci["yearOfLoss"]]
        if y is None or not FIRST_CLAIM_YEAR <= int(y) <= last:
            continue
        y = int(y)
        paid = sum(r[ci[c]] or 0 for c in ("amountPaidOnBuildingClaim", "amountPaidOnContentsClaim", "amountPaidOnIncreasedCostOfComplianceClaim"))
        m = _muni(r[ci["censusGeoid"]], r[ci["countyCode"]], known)
        for k, v in zip(keys, (1, round(paid, 2))):
            out[k][y][isl] += v
            if m:
                out[k][y][idx[m]] += v
        placed[y][0] += 1
        placed[y][1] += 1 if m else 0
    return out, placed, d["read"]


def values(names, geoids, refresh=False):
    """{key: {year: {geoid: value}}} for economy_series.py ("72" is Puerto Rico), and {key: {year: share placed in a municipio}}."""
    ids = list(geoids) + ["72"]
    out, share = {}, {}
    for fn in (policies, claims):
        vals, placed, _ = fn(names, ids, refresh)
        for k, by in vals.items():
            out[k] = {y: dict(zip(ids, (round(v, 2) for v in a))) for y, a in by.items()}
            share[k] = {y: (p / n if n else None) for y, (n, p) in placed.items()}
    return out, share


if __name__ == "__main__":
    import sys
    import housing_series as hs
    nm, ids = hs.municipalities()
    vals, share = values(nm, ids, "--refresh" in sys.argv)
    for k, by in vals.items():
        for y in by:
            top = sorted(((by[y][g], n) for g, n in zip(ids, nm)), reverse=True)[:3]
            print(f"{k} {y}: Puerto Rico {by[y]['72']:,.0f}; placed {share[k][y] if share[k][y] is None else format(share[k][y], '.1%')}; " + ", ".join(f"{n} {v:,.0f}" for v, n in top))
