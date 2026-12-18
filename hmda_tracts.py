"""Home loans by census tract as a map layer for the PR Data Observatory (HANDOFF decision 136, item H8): the Home Mortgage Disclosure Act rows that
credit.py already reads, counted by 2020 census tract over the newest four years and joined to the tracts' outlines, so that a switch of the
"Map layers" list can shade them.

    python hmda_tracts.py            # build site/data/hmda_tracts.geojson from the HMDA cache of credit.py and the files already in site/data
    python hmda_tracts.py --check    # rebuild and exit 1 when the published file is not what the inputs give (no network, nothing written)

No download of its own: the HMDA files are those of credit.py's cache (cache/credit/hmda<year>.csv and hmda<year>_no_state.csv; run
`python credit.py --refresh` to fill it). The outlines and the households are those of site/data/tract_layers.geojson (tract_layers.py: the 2020
census tracts with land, and the American Community Survey's households of its newest 5-year window).

Writes site/data/hmda_tracts.geojson, one polygon per tract with land: g (GEOID), m (municipio), hh (households), and for the newest YEARS years of HMDA
together (2022-2025: the years whose rows carry 2020 census tracts; 2018-2021 carry 2010 tracts, and about one loan in six of those names a tract
that no longer exists):
  n    home loans made (HMDA action 1; loans bought from another lender, action 6, are left out, as in credit.py)
  np   of them, loans to buy a home (loan purpose 1)
  ln   home loans made a year per 1,000 households (n / YEARS / hh x 1,000)
  pu   home purchase loans made a year per 1,000 households
  am   average amount of a loan made, US dollars, rounded to $1,000 (the public file gives each loan as the midpoint of its $10,000 band)
  dn   share of decided applications that were denied, % (decided: made, approved and not taken, or denied)

The rows describe single borrowers, so nothing under MIN_LOANS is published (decision 107: counts and sums only, with a floor; the decision log's
H8: "nothing under 10"): a tract with fewer than MIN_LOANS loans made over the YEARS years has no count, rate or average amount (n, ln, am; np and pu
likewise under MIN_LOANS home purchase loans), and one with fewer than MIN_LOANS decided applications has no denial share. A tract with no households
has no rate. docs/hmda-tracts.md has the details.
"""
import collections
import csv
import json
import sys
from datetime import date

import credit
import header
import housing_series as hs

OUT = hs.OUT
OUT_LAYER = OUT / "hmda_tracts.geojson"
log = hs.log
YEARS = 4                     # the newest four years of HMDA in the cache, counted together: one year leaves too many tracts under the floor, and before 2022 the rows carry 2010 tracts
MIN_LOANS = credit.MIN_LOANS  # 10: the floor of credit.py, per tract and for the years together
FLOOR = 900                   # fewer tracts with an outline than this means an input changed: stop
MEASURES = ("ln", "pu", "am", "dn")


def tract_counts(paths):
    """{tract GEOID: Counter(loans, purchase, amount, decided, denied)} over the files given, and the rows (not bought) that name no tract."""
    f = collections.defaultdict(collections.Counter)
    no_tract = collections.Counter()
    for p in paths:
        with open(p, encoding="utf-8", newline="") as fh:
            for x in csv.DictReader(fh):
                a = x["action_taken"]
                if a == credit.PURCHASED:
                    continue
                t = x["census_tract"]
                if not (len(t) == 11 and t.isdigit() and t.startswith("72")):
                    no_tract["made" if a == credit.MADE else "other"] += 1
                    continue
                c = f[t]
                if a == credit.MADE:
                    c["loans"] += 1
                    c["amount"] += float(x["loan_amount"])
                    if x["loan_purpose"] == credit.HOME_PURCHASE:
                        c["purchase"] += 1
                if a in (credit.MADE, credit.APPROVED_NOT_ACCEPTED, credit.DENIED):
                    c["decided"] += 1
                if a == credit.DENIED:
                    c["denied"] += 1
    return f, no_tract


def cached_years():
    """{year: [state file, no-state file]} of the newest YEARS years in credit.py's cache; stops when the cache lacks them."""
    years = {}
    y = credit.HMDA_FIRST
    while (credit.CACHE / f"hmda{y}.csv").exists():
        p = credit.CACHE / f"hmda{y}.csv"
        q = credit.no_state_path(p)
        if not q.exists():
            raise SystemExit(f"hmda_tracts: {q.name} is not in the cache; run python credit.py --refresh")
        years[y] = [p, q]
        y += 1
    if len(years) < YEARS:
        raise SystemExit(f"hmda_tracts: the HMDA cache holds fewer than {YEARS} years; run python credit.py --refresh")
    return {y: years[y] for y in sorted(years)[-YEARS:]}


def rate(num, den, d=1):
    return round(1000 * num / YEARS / den, d) if den else None


def assemble(counts, no_tract, years, tracts):
    """The layer from the counts by tract, the rows with no tract, the years counted and the tract layer of tract_layers.py."""
    out, stray = [], 0
    known = {f["properties"]["g"] for f in tracts["features"]}
    stray_loans = sum(c["loans"] for t, c in counts.items() if t not in known)   # a tract with no outline (none expected): counted in the notes only
    for f in sorted(tracts["features"], key=lambda f: f["properties"]["g"]):
        q = f["properties"]
        c = counts.get(q["g"], collections.Counter())
        hh = q["hh"] or 0
        ok, okp = c["loans"] >= MIN_LOANS, c["purchase"] >= MIN_LOANS
        p = {"g": q["g"], "m": q["m"], "hh": q["hh"], "n": c["loans"] if ok else None, "np": c["purchase"] if okp else None,
             "ln": rate(c["loans"], hh) if ok else None, "pu": rate(c["purchase"], hh) if okp else None,
             "am": int(round(c["amount"] / c["loans"], -3)) if c["loans"] >= MIN_LOANS else None,
             "dn": round(100 * c["denied"] / c["decided"], 1) if c["decided"] >= MIN_LOANS else None}
        out.append({"type": "Feature", "geometry": f["geometry"], "properties": p})
    if len(out) < FLOOR:
        raise SystemExit(f"hmda_tracts: only {len(out)} tracts with an outline: an input changed")
    stray = sum(1 for t in counts if t not in known)
    inside = {k: sum(c[k] for t, c in counts.items() if t in known) for k in ("loans", "purchase", "amount", "decided", "denied")}
    hh_all = sum(f["properties"]["hh"] or 0 for f in out)
    first, last = min(years), max(years)
    notes = {"tracts": len(out), "years": f"{first}-{last}", "first": first, "last": last, "years_counted": YEARS,
             "households_window": tracts["notes"]["window"], "floor": MIN_LOANS,
             "loans_made": inside["loans"] + stray_loans + no_tract["made"], "loans_in_tracts": inside["loans"],
             "loans_no_tract": no_tract["made"], "loans_tract_no_outline": stray_loans, "tracts_no_outline": stray,
             "purchase_in_tracts": inside["purchase"],
             "island": {"ln": rate(inside["loans"], hh_all), "pu": rate(inside["purchase"], hh_all),
                        "am": int(round(inside["amount"] / inside["loans"], -3)) if inside["loans"] else None,
                        "dn": round(100 * inside["denied"] / inside["decided"], 1) if inside["decided"] else None},
             "with_value": {k: sum(1 for f in out if f["properties"][k] is not None) for k in MEASURES},
             "under_floor": sum(1 for f in out if f["properties"]["n"] is None),
             "no_loans": sum(1 for t in known if not counts.get(t, {}).get("loans")),
             "source": "hmda_tracts.py: Home Mortgage Disclosure Act data, Puerto Rico, " + f"{first}-{last}"
                       + " (FFIEC and CFPB Data Browser; the rows of credit.py's cache), by 2020 census tract; households: US Census Bureau, American Community Survey "
                       + "5-year estimates " + tracts["notes"]["window"] + " (tract_layers.geojson); outlines of the 2020 census tracts (Census cartographic boundary file)"}
    return {"type": "FeatureCollection", "vintage": str(last), "as_of": str(last), "notes": notes, "features": out}


def layer():
    years = cached_years()
    counts, no_tract = tract_counts([p for ps in years.values() for p in ps])
    tracts = json.loads((OUT / "tract_layers.geojson").read_text(encoding="utf-8"))
    return assemble(counts, no_tract, years, tracts)


def build(check=False):
    lay = layer()
    n = lay["notes"]
    log(f"hmda_tracts: {n['tracts']} tracts, HMDA {n['years']}: {n['loans_in_tracts']:,} of {n['loans_made']:,} loans made in a tract; with a value {n['with_value']}")
    fresh = json.loads(json.dumps(lay, ensure_ascii=False))
    old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
    same = old is not None and {**header.bare(old), "built": None} == {**fresh, "built": None}
    if check:
        if not same:
            print(f"{OUT_LAYER.name} is not what the inputs give: run python hmda_tracts.py")
            return 1
        print(f"{OUT_LAYER.name} matches its inputs")
        return 0
    built = old["built"] if same and old.get("built") else date.today().isoformat()
    OUT_LAYER.write_text(json.dumps({"built": built, **lay}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--check" in sys.argv))
