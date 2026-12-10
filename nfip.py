"""Flood insurance in Puerto Rico for the PR Data Observatory: the policies of the National Flood Insurance Program (NFIP) in force in each municipio, and the
claims that past floods brought and what they paid, by year.

    python nfip.py            # read OpenFEMA if cache/nfip/ is empty, then build site/data/nfip_series.json
    python nfip.py --refresh  # read OpenFEMA again
    python nfip.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): FEMA's OpenFEMA API, the redacted NFIP datasets.
  - NFIP Redacted Claims (v3, https://www.fema.gov/api/open/v3/NfipClaims): one row per claim since 1978, with the year of loss, the amounts paid on the
    building, on its contents and for Increased Cost of Compliance, the county (often blank) and the census block group (2010 or 2020).
  - NFIP Redacted Policies (v3, https://www.fema.gov/api/open/v3/NfipPolicies): one row per policy term since 2009, with its effective, termination and
    cancellation dates, the number of policies it stands for (a condominium master policy can cover many units) and the census block group.
Names, addresses and exact locations are not in either dataset: FEMA redacts them. The build keeps only the fields below and publishes counts by municipio.

How each figure is made (docs/nfip.md):
  - A row goes to the municipio of its county code, or else of the first five digits of its census block group. A row with neither counts only for Puerto Rico,
    so the 78 municipios add up to less than Puerto Rico; the notes give the unplaced share.
  - Policies in force: the sum of the policy counts of the policy records in force on June 30 of the year (effective on or before that day, ending after it,
    and not cancelled by it). FEMA calls the rows policy transactions; the notes count the records in force that share their block group and dates with
    another, which may be endorsements of one policy (to confirm with FEMA).
  - Claims: the claims with a loss in the year. Paid: what they paid on the building, on contents and for Increased Cost of Compliance, in that year's
    dollars. The current year is left out until it ends.
"""
import json
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "nfip"
OUT = hs.OUT
OUT_SERIES = OUT / "nfip_series.json"
log = hs.log

API = "https://www.fema.gov/api/open"
CLAIMS = API + "/v3/NfipClaims"
POLICIES = API + "/v3/NfipPolicies"
LANDING = "https://www.fema.gov/flood-insurance/work-with-nfip/data-reports"
CLAIM_FIELDS = "id,countyCode,censusGeoid,yearOfLoss,amountPaidOnBuildingClaim,amountPaidOnContentsClaim,amountPaidOnIncreasedCostOfComplianceClaim"
POLICY_FIELDS = "id,censusGeoid,policyEffectiveDate,policyTerminationDate,cancellationDateOfFloodPolicy,policyCount"
PAGE = 10000
FIRST_CLAIM_YEAR = 1978
FIRST_POLICY_YEAR = 2010   # the policies dataset starts with terms written in 2009, so June 30, 2010 is the first day it covers in full
CLAIMS_FLOOR, POLICIES_FLOOR = 20000, 250000   # fewer Puerto Rico rows than this means the API changed: stop
GROUP = "Environment · Flood insurance (NFIP)"


def fetch(url, fields, name, refresh=False):
    """Every Puerto Rico row of one OpenFEMA dataset, with the given fields (cached in cache/nfip/)."""
    p = CACHE / f"{name}.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    flt = "state eq 'PR'" if name == "claims" else "propertyState eq 'PR'"
    log(f"  OpenFEMA {url.rsplit('/', 1)[-1]} ...")
    rows, skip = [], 0
    while True:
        for attempt in range(4):
            try:
                r = requests.get(url, params={"$filter": flt, "$select": fields, "$orderby": "id", "$top": PAGE, "$skip": skip}, timeout=300)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
                time.sleep(10 * (attempt + 1))
        part = r.json()[url.rsplit("/", 1)[-1]]
        rows += part
        log(f"    {len(rows):,} rows")
        if len(part) < PAGE:
            break
        skip += PAGE
    out = {"read": date.today().isoformat(), "url": url, "filter": flt, "rows": rows}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    return out


def place(row, mids):
    """The municipio GEOID of a row, or None."""
    for g in (row.get("countyCode"), (row.get("censusGeoid") or "")[:5]):
        if g and str(g) in mids:
            return str(g)
    return None


def assemble(claims, policies):
    names, geoids = hs.municipalities()
    order = sorted(zip(geoids, names))
    mids = [g for g, _ in order]
    ids, gnames = mids + ["72"], [n for _, n in order] + ["Puerto Rico"]
    midset = set(mids)
    if len(claims["rows"]) < CLAIMS_FLOOR or len(policies["rows"]) < POLICIES_FLOOR:
        raise SystemExit(f"nfip: only {len(claims['rows']):,} claims and {len(policies['rows']):,} policy rows for Puerto Rico: the API changed")
    last_full = min(int(claims["read"][:4]), int(policies["read"][:4])) - 1

    # claims and paid, by year of loss
    n_cl, paid = defaultdict(lambda: defaultdict(int)), defaultdict(lambda: defaultdict(float))
    unplaced_cl = 0
    for r in claims["rows"]:
        y = r.get("yearOfLoss")
        if not y or y < FIRST_CLAIM_YEAR or y > last_full:
            continue
        g = place(r, midset) or "none"
        unplaced_cl += g == "none"
        amt = sum(r.get(k) or 0 for k in ("amountPaidOnBuildingClaim", "amountPaidOnContentsClaim", "amountPaidOnIncreasedCostOfComplianceClaim"))
        n_cl[y][g] += 1
        paid[y][g] += amt
    cl_years = list(range(FIRST_CLAIM_YEAR, last_full + 1))

    # policies in force on June 30 of each year
    pol_last = int(policies["read"][:4]) if policies["read"][5:] >= "06-30" else int(policies["read"][:4]) - 1
    pol_years = list(range(FIRST_POLICY_YEAR, pol_last + 1))
    days = {y: f"{y}-06-30" for y in pol_years}
    n_pol = defaultdict(lambda: defaultdict(int))
    unplaced_pol = defaultdict(int)
    same_terms = defaultdict(int)   # records in force on the last June 30 by (block group, start, end): a record that shares them may be an endorsement of the same policy
    for r in policies["rows"]:
        eff, end, cxl = (r.get("policyEffectiveDate") or "")[:10], (r.get("policyTerminationDate") or "")[:10], (r.get("cancellationDateOfFloodPolicy") or "")[:10]
        if not eff or not end:
            continue
        g = None
        for y in pol_years:
            d = days[y]
            if eff <= d < end and not (cxl and cxl <= d):
                if g is None:
                    g = place(r, midset) or "none"
                n_pol[y][g] += r.get("policyCount") or 1
                if y == pol_years[-1]:
                    same_terms[(r.get("censusGeoid"), eff, end)] += 1
                if g == "none":
                    unplaced_pol[y] += r.get("policyCount") or 1

    def col(table, y, rnd=round):
        row = table.get(y, {})
        return [rnd(row.get(m, 0)) for m in mids] + [rnd(sum(row.values()))]

    srcs = ["fema_nfip"]
    common = {"group": GROUP, "sources": srcs, "family": "hazards", "counted": False}
    ref_c = f"FEMA OpenFEMA, NFIP Redacted Claims (v3), read {claims['read']}"
    ref_p = f"FEMA OpenFEMA, NFIP Redacted Policies (v3), read {policies['read']}"
    vars_ = [
        {"key": "nfip_policies", "label": "Flood insurance policies in force (NFIP), June 30", "unit": "", "d": 0, "type": "count", "ref": ref_p,
         "definition": "The National Flood Insurance Program (NFIP) policies in force on June 30 of the year for buildings in the municipio: the policy counts of the terms that had started by that day, had not ended and were not cancelled. A condominium association's master policy counts once for each unit it covers. Puerto Rico's figure also counts the policies FEMA does not place in a municipio.",
         "years": {str(y): col(n_pol, y) for y in pol_years}},
        {"key": "nfip_claims", "label": "Flood insurance claims (NFIP), by year of loss", "unit": "", "d": 0, "type": "count", "noPerHU": True, "ref": ref_c,
         "definition": "Claims to the National Flood Insurance Program for flood losses in the year, by the municipio of the insured building, paid or not. Puerto Rico's figure also counts the claims FEMA does not place in a municipio (about one in six).",
         "years": {str(y): col(n_cl, y) for y in cl_years}},
        {"key": "nfip_paid", "label": "Flood insurance paid on claims (NFIP), by year of loss", "unit": "$", "d": 0, "type": "total$", "noPerHU": True, "ref": ref_c,
         "definition": "What the National Flood Insurance Program paid on the claims for flood losses in the year: on the building, on its contents and for Increased Cost of Compliance (money to elevate, move or demolish a damaged building to meet floodplain rules), in that year's dollars, not adjusted for inflation. Puerto Rico's figure also counts the claims FEMA does not place in a municipio.",
         "years": {str(y): col(paid, y) for y in cl_years}},
    ]
    all_cl = sum(sum(v.values()) for v in n_cl.values())
    series = {"as_of": max(claims["read"], policies["read"]), "years": sorted(set(cl_years) | set(pol_years)), "geo": {"ids": ids, "names": gnames},
              "vars": [{**v, **common} for v in vars_],
              "sources": {"fema_nfip": {"name": "FEMA — OpenFEMA, National Flood Insurance Program redacted claims and policies", "url": LANDING,
                                        "license": "US Government work (no US copyright); OpenFEMA terms of use",
                                        "note": "NfipClaims v3 and NfipPolicies v3 on the OpenFEMA API, filtered to Puerto Rico; FEMA removes names, addresses and exact locations."}},
              "notes": {"source": "nfip.py: OpenFEMA NFIP redacted claims and policies, counted by municipio (docs/nfip.md)",
                        "claims_api": CLAIMS, "policies_api": POLICIES, "claims_read": claims["read"], "policies_read": policies["read"],
                        "claims_rows": len(claims["rows"]), "policy_rows": len(policies["rows"]),
                        "claims_counted": all_cl, "claims_unplaced": unplaced_cl, "claims_unplaced_pct": round(100 * unplaced_cl / all_cl, 1) if all_cl else None,
                        "policies_unplaced_pct": {str(y): round(100 * unplaced_pol[y] / sum(n_pol[y].values()), 1) for y in pol_years if n_pol[y]},
                        "policy_day": "June 30",
                        "records_in_force_last_year": sum(same_terms.values()),
                        "records_sharing_block_group_and_dates_last_year": sum(c for c in same_terms.values() if c > 1), "last_claim_year": last_full,
                        "paid_dollars": "the year's dollars, not adjusted for inflation"}}
    return series


def build(refresh=False, check=False):
    if check and not ((CACHE / "claims.json").exists() and (CACHE / "policies.json").exists()):
        print("nfip: nothing cached in cache/nfip/: run python nfip.py first")
        return 1
    claims = fetch(CLAIMS, CLAIM_FIELDS, "claims", refresh and not check)
    policies = fetch(POLICIES, POLICY_FIELDS, "policies", refresh and not check)
    series = assemble(claims, policies)
    n, v = series["notes"], {x["key"]: x for x in series["vars"]}
    py = str(max(int(y) for y in v["nfip_policies"]["years"]))
    log(f"nfip: {v['nfip_policies']['years'][py][-1]:,} policies in force on June 30, {py}; {n['claims_counted']:,} claims {FIRST_CLAIM_YEAR}-{n['last_claim_year']} "
        f"({n['claims_unplaced_pct']}% not placed in a municipio)")
    if check:
        old = json.loads(OUT_SERIES.read_text(encoding="utf-8")) if OUT_SERIES.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(series, ensure_ascii=False)), "built": None}:
            print(f"{OUT_SERIES.name} is not what the cache gives: run python nfip.py")
            return 1
        print(f"{OUT_SERIES.name} matches the cache")
        return 0
    OUT_SERIES.write_text(json.dumps({"built": date.today().isoformat(), **series}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_SERIES.name}: {OUT_SERIES.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
