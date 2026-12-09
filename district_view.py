"""Public money by legislative district, for the "My legislative district" section of the Public spending page (HANDOFF decision 127, step 4).

    python district_view.py           # build site/data/spending_district.json and site/data/geo/districts.json from the published files (no network)
    python district_view.py --check   # exit 1 when a published file is not what the published files give

Reads only files the observatory already publishes, so it adds no source:
- spending_municipio.json (municipio_view.py): each municipio's capital plan (planned), disaster recovery subawards and FEMA Public Assistance
  that name it (obligated), and federal awards of every type in the latest year (obligated);
- legislative_districts.geojson (legislative_districts.py): the 40 representative districts of the plan of 2022, the 2020 Census residents of each
  municipio inside each district, the 8 senatorial districts, and the legislators as the House and the Senate list them.

The money is published by municipio, not by district. A municipio wholly inside one district gives it all its money. A municipio split between
districts gives each district the share of its 2020 Census residents who live there: an estimate, because the money is not spread by residents
(a project sits in one barrio). The file keeps, for each district and measure, the part from whole municipios ("exact") beside the total, so the page
can say how much of each figure is estimated. The four measures are never added together: they are different stages (planned, obligated) over
different years.

It also writes site/data/geo/districts.json (decision 127, step 4, part 2): for each of the 48 districts, its municipios and the share of each municipio's
2020 Census residents who live in it (1 for a whole municipio). The area profile (profile.html?district=rd-27, js/profile_region.js) adds up every dataset
of the observatory with these weights: exact for a district of whole municipios, an estimate where a municipio is split.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
D = ROOT / "site" / "data"
OUT = D / "spending_district.json"
WEIGHTS = D / "geo" / "districts.json"
MEASURES = ["plan", "cdbgdr", "fema", "fed"]


def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))


def amounts(m):
    """A spending_municipio row's four measures, in MEASURES order."""
    return [m["plan"], m["cdbgdr"], sum(m["fema_usd"]), m["fed_last"]]


def build(check=False):
    sm, ld = load("spending_municipio.json"), load("legislative_districts.geojson")
    money = {str(m["id"]): amounts(m) for m in sm["municipios"]}
    pieces = defaultdict(dict)   # municipio id -> {district: residents of the municipio in it}
    names = {}
    for n, x in ld["districts"].items():
        for g, name, p, _hu, _share in x["m"]:
            pieces[str(g)][int(n)] = p
            names[str(g)] = name
    assert set(pieces) == set(money), "every municipio of the spending file is in the districts file, and only those"
    residents = {g: sum(v.values()) for g, v in pieces.items()}

    def apportion(of):   # of(district number) -> True when the district counts; returns totals, exact parts, municipios
        tot, exact, rows = [0.0] * 4, [0.0] * 4, []
        for g, parts in pieces.items():
            inside = sum(p for k, p in parts.items() if of(k))
            if not inside:
                continue
            share = inside / residents[g]
            whole = inside == residents[g]
            for i, v in enumerate(money[g]):
                tot[i] += v * share
                if whole:
                    exact[i] += v
            rows.append([g, names[g], round(100 * share, 1), inside, [round(v * share) for v in money[g]]])
        rows.sort(key=lambda r: (-r[3], r[1]))
        return [round(v) for v in tot], [round(v) for v in exact], rows

    mem = ld["members"]
    who = lambda c, d: [[x["name"], x["url"], x.get("email")] for x in mem if x["c"] == c and x["d"] == d]
    house, senate = [], []
    for f in sorted(ld["features"], key=lambda f: f["properties"]["n"]):
        n, s, p = f["properties"]["n"], f["properties"]["s"], f["properties"]["p"]
        v, e, rows = apportion(lambda k, n=n: k == n)
        house.append({"n": n, "s": s, "pop": p, "v": v, "exact": e, "m": rows, "who": who("h", n)})
    for x in ld["senate"]:
        k = x["n"]
        v, e, rows = apportion(lambda d, k=k: (d + 4) // 5 == k)
        senate.append({"n": k, "roman": x["roman"], "name": x["name"], "pop": x["p"], "v": v, "exact": e,
                       "m": [r[:4] for r in rows], "house": x["house"], "who": who("s", k)})
    island = [sum(r[i] for r in money.values()) for i in range(4)]
    for i in range(4):   # every dollar placed in a municipio is in exactly one district's total, up to rounding
        assert abs(sum(h["v"][i] for h in house) - island[i]) <= 40, MEASURES[i]
        assert abs(sum(s["v"][i] for s in senate) - island[i]) <= 8, MEASURES[i]
    sj = money["72127"]
    doc = {"version": 1, "built": max(sm["built"], ld["built"]), "level": "legislative district", "plan_of": ld["notes"]["plan"],
           "measures": MEASURES, "years": {k: sm["years"][k] for k in ("plan", "cdbgdr", "fed", "fema_read")},
           "island": island, "san_juan": sj, "residents": ld["notes"]["residents"],
           "at_large": {"h": sum(1 for x in mem if x["c"] == "h" and x["d"] is None), "s": sum(1 for x in mem if x["c"] == "s" and x["d"] is None)},
           "house": house, "senate": senate}
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if check:
        same = OUT.exists() and json.loads(OUT.read_text(encoding="utf-8")) == json.loads(text)
        print(f"  spending_district.json {'is current' if same else 'differs: run python district_view.py'}")
        return same
    OUT.write_text(text, encoding="utf-8", newline="\n")
    est = [1 - sum(h["exact"][i] for h in house) / island[i] if island[i] else 0 for i in range(4)]
    print(f"  wrote spending_district.json: 40 representative and 8 senatorial districts, {OUT.stat().st_size / 1e3:.0f} KB; "
          "share estimated from split municipios: " + ", ".join(f"{k} {100 * e:.0f}%" for k, e in zip(MEASURES, est)))
    return doc


def weights(check=False):
    """The 48 districts with their municipios and weights, for the area profile."""
    ld = load("legislative_districts.geojson")
    pieces = defaultdict(dict)
    for n, x in ld["districts"].items():
        for g, _name, p, _hu, _share in x["m"]:
            pieces[str(g)][int(n)] = p
    residents = {g: sum(v.values()) for g, v in pieces.items()}

    def part(of):
        rows = sorted((g, sum(p for k, p in v.items() if of(k))) for g, v in pieces.items())
        rows = [(g, p) for g, p in rows if p]
        return [g for g, _ in rows], [round(p / residents[g], 6) for g, p in rows], sum(p for _, p in rows)

    out = []
    for x in ld["senate"]:
        k = x["n"]
        ids, w, p = part(lambda d, k=k: (d + 4) // 5 == k)
        out.append({"id": f"sd-{k}", "kind": "senate", "n": k, "name": {"en": f"Senatorial district {x['roman']} ({x['name']})", "es": f"Distrito senatorial {x['roman']} ({x['name']})"},
                    "ids": ids, "w": w, "pop": p})
    for k in range(1, 41):
        ids, w, p = part(lambda d, k=k: d == k)
        out.append({"id": f"rd-{k}", "kind": "house", "n": k, "senate": (k + 4) // 5, "name": {"en": f"Representative district {k}", "es": f"Distrito representativo {k}"},
                    "ids": ids, "w": w, "pop": p})
    for g in residents:   # every resident of a municipio is in exactly one district of each chamber
        for kind in ("senate", "house"):
            assert abs(sum(d["w"][d["ids"].index(g)] for d in out if d["kind"] == kind and g in d["ids"]) - 1) < 0.002, (g, kind)
    doc = {"version": 1, "built": ld["built"], "plan_of": ld["notes"]["plan"], "residents_year": 2020, "districts": out}
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if check:
        same = WEIGHTS.exists() and json.loads(WEIGHTS.read_text(encoding="utf-8")) == json.loads(text)
        print(f"  geo/districts.json {'is current' if same else 'differs: run python district_view.py'}")
        return same
    WEIGHTS.write_text(text, encoding="utf-8", newline="\n")
    print(f"  wrote geo/districts.json: {len(out)} districts, {WEIGHTS.stat().st_size / 1e3:.1f} KB")
    return doc


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--check" in argv:
        a, b = build(check=True), weights(check=True)
        sys.exit(0 if a and b else 1)
    build()
    weights()


if __name__ == "__main__":
    main()
