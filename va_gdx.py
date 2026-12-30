"""What the US Department of Veterans Affairs (VA) spent in each municipio, by federal fiscal year: VA's GDX report (docs/va-spending.md).

    python va_gdx.py             # build site/data/va_gdx_series.json from the cache (downloads only what is missing)
    python va_gdx.py --refresh   # download again
    python va_gdx.py --check     # rebuild and exit 1 when the published file is not what the cache gives (nothing written)

Source, no key: the yearly workbooks of the Geographic Distribution of VA Expenditures, www.va.gov/vetdata/expenditures.asp.
VA changed the categories in fiscal year 2024, so each figure is two series that are never joined:
- FY2008-FY2023, one sheet for Puerto Rico in thousands of dollars. Compensation and pension includes the payments to survivors (DIC and survivors
  pension) and burial benefits; education includes vocational rehabilitation, cars and adapted homes; the total includes VA's general operating expenses.
  VA books all its loan guaranty money in Travis County, Texas, so it is 0 for Puerto Rico.
  FY2006 and FY2007 are left out: until then education also held the loan guaranty program.
- FY2024 on, two sheets of counties (direct and indirect), in dollars. Compensation and pension no longer has survivors (burial benefits are named apart only in FY2025); education and
  vocational rehabilitation no longer has cars and adapted homes; the total has no general operating expenses and adds memorial benefits.
  The FY2024 total leaves out insurance, which that workbook marks with an asterisk; the FY2025 total has it.
A category can be negative (loan guaranty in FY2025), so the totals are net.
Direct and indirect are not published as series: in FY2024 the loan guaranty program is direct and adapted homes are indirect, and in FY2025 the reverse.
VA's money for medical care follows where the patient lives; construction and research are booked at the facility.

Overlap: never add this report to USAspending. The notes of VA's workbooks say where the figures come from:
- FY2012-FY2023: USAspending.gov for compensation, pension, education and vocational rehabilitation. FY2009-FY2011: the older federal list of awards
  (FAADS) for compensation, pension and vocational rehabilitation. The FY2008 sheet names no source.
- FY2024 on: VA's benefits office for those programs, which USAspending reports too (economy_series.json, fed_prog_va_compensation, is one of them).
- Medical care: VA's Allocation Resource Center and its financial system.
"""
import muni_names
import muni_series as ms
import xlsx_read

CACHE = ms.ROOT / "cache" / "va_gdx"
OUT = "va_gdx_series.json"
BASE = "https://www.va.gov/vetdata/docs/GDX/"
OLD = {2008: "GDX_FY08_V2.xls", 2009: "GDX_FY09_2.xls", 2010: "GDX_FY10V14.xls", 2011: "GDX_FY11.xls", 2012: "GDX_FY12_V1.xlsx", 2013: "GDX_FY13.xlsx",
       2014: "GDX_FY14.xlsx", 2015: "GDX_FY15.xlsx", 2016: "GDX_FY16.xlsx", 2017: "GDX_FY17_v1.xlsx", 2018: "GDX_FY18.xlsx", 2019: "GDX_FY19.xlsx",
       2020: "GDX_FY20.xlsx", 2021: "GDX_FY21.xlsx", 2022: "GDX_FY22.xlsx", 2023: "GDX_FY23.xlsx"}
NEW = {2024: "GDX_FY24.xlsx", 2025: "GDX_FY25.xlsx"}
G = "Public money · Veterans Affairs (VA)"
SRC = "va_gdx"
PARTS = ("cp", "medical", "education")
# the beginning of the column heads that add up to each figure (spaces and case aside); None: every column of both sheets' totals
OLD_COLS = {"total": ["total expenditure"], "cp": ["compensation & pension"], "medical": ["medical care"], "education": ["education & vocational"]}
OLD_ALL = ["compensation & pension", "construction", "education & vocational", "loan guaranty", "general operating", "insurance", "medical care"]
NEW_COLS = {2024: {"total": ["total direct", "total indirect"], "cp": ["compensation & pension"], "medical": ["medical care"], "education": ["education & vocational"]},
            2025: {"total": ["total direct", "total indirect"], "cp": ["compensation & pension"], "medical": ["medical community care", "medical va care"],
                   "education": ["education", "veteran readiness"]}}
# the categories that a total leaves out in the workbook itself: insurance in FY2024 ($1,142,415 in Puerto Rico), marked "Insurance*" there
NOT_IN_TOTAL = {2024: ("insurance",)}


def sheet(path, name):
    """The rows of one sheet, each a list of cells."""
    if path.suffix == ".xls":
        import xlrd
        s = xlrd.open_workbook(path).sheet_by_name(name)
        return [s.row_values(i) for i in range(s.nrows)]
    return [[r.get(i) for i in range(max(r) + 1)] if r else [] for r in xlsx_read.rows(path.read_bytes(), name)]


def head(c):
    return " ".join(str(c or "").split()).lower()


def table(rows, first):
    """(heads, the rows under them, the column of the places) of the table whose place column starts with `first`."""
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            if head(c).startswith(first):
                return [head(x) for x in r], rows[i + 1:], j
    raise SystemExit(f"va_gdx: no column {first!r}")


def pick(heads, row, names):
    """The sum of the row's cells whose head starts with each of the names; every name must be a column."""
    out = 0.0
    for n in names:
        j = next((j for j, h in enumerate(heads) if h.startswith(n)), None)
        if j is None:
            raise SystemExit(f"va_gdx: no column {n!r} in {heads}")
        out += float(row[j] or 0) if j < len(row) else 0.0
    return out


def old_year(rows):
    """{geoid: {figure: dollars}} of a sheet of FY2008-FY2023 (thousands of dollars)."""
    heads, body, at = table(rows, "county/ congressional")
    out = {}
    for r in body:
        g = muni_names.municipio_id(r[at]) if len(r) > at and r[at] else None
        if not g or g in out:
            continue
        out[g] = {k: round(1000 * pick(heads, r, c)) for k, c in OLD_COLS.items()}
        if abs(out[g]["total"] - 1000 * pick(heads, r, OLD_ALL)) > 2000:
            raise SystemExit(f"va_gdx: the categories of {r[at]} do not add up to its total")
    return out


def add_up(year, place, d):
    """Stop when the categories of one sheet do not add up to its total (within $2), other than those of NOT_IN_TOTAL."""
    total = [h for h in d if h.startswith("total")]
    if len(total) != 1:
        raise SystemExit(f"va_gdx: {len(total)} total columns in a sheet of FY{year}")
    parts = sum(x for h, x in d.items() if h not in total and not h.startswith(NOT_IN_TOTAL.get(year, ("\0",))))
    if abs(parts - d[total[0]]) > 2:
        raise SystemExit(f"va_gdx: the categories of {place} in FY{year} add up to {parts:,.2f} and its {total[0]} is {d[total[0]]:,.2f}")


def new_year(year, direct, indirect):
    """{geoid: {figure: dollars}} of the two county sheets of a year since FY2024 (dollars)."""
    parts = {}
    for rows in (direct, indirect):
        heads, body, at = table(rows, "county")
        st = heads.index("state")
        for r in body:
            if len(r) > at and head(r[st]) == "puerto rico":
                g = muni_names.municipio_id(r[at])
                d = {h: float(r[j] or 0) if j < len(r) else 0.0 for j, h in enumerate(heads) if h and j not in (st, at)}
                add_up(year, r[at], d)
                parts.setdefault(g, {}).update(d)
    return {g: {k: round(pick(list(d), list(d.values()), c)) for k, c in NEW_COLS[year].items()} for g, d in parts.items()}


def values():
    out = {y: old_year(sheet(CACHE / f, "PR")) for y, f in OLD.items()}
    for y, f in NEW.items():
        out[y] = new_year(y, sheet(CACHE / f, "County Direct Exp"), sheet(CACHE / f, "County Indirect Exp"))
    return out


def documents():
    names, ids = ms.places()
    got = values()
    for y, by in got.items():
        if set(by) != set(ids):
            raise SystemExit(f"va_gdx: {len(by)} municipios in FY{y} (78 expected)")
        by[ms.PR] = {k: sum(v[k] for v in by.values()) for k in ("total", *PARTS)}
    add = "The amounts are as VA reports them, in dollars of each year. Do not add it to the federal awards from USAspending: part of the same money is in both."
    text = {
        "total": ("Veterans Affairs spending, total",
                  "All the money VA's report places in the municipio in the federal fiscal year: compensation and pensions, medical care, education, construction, insurance and VA's general operating expenses. VA books its loan guaranty money in Texas, so there is none here.",
                  "All the money VA's report places in the municipio in the federal fiscal year, direct and indirect: compensation and pensions, payments to survivors, medical care, education, construction, loan guaranty, adapted homes and cars, memorial benefits and, only in 2025, insurance. General operating expenses are not in it."),
        "cp": ("Veterans Affairs compensation and pensions",
               "Compensation for a disability from military service, pensions, payments to survivors, and burial benefits.",
               "Compensation for a disability from military service, and pensions for veterans. Payments to survivors are apart since 2024. Burial benefits are apart in 2025; VA does not say where they are in 2024."),
        "medical": ("Veterans Affairs medical care",
                    "VA's medical services, their administration and buildings, and research. Medical care is placed where the patient lives, not where the care is given.",
                    "Medical care in VA's facilities and in the community, research, prosthetics and canteens. Medical care is placed where the patient lives, not where the care is given."),
        "education": ("Veterans Affairs education and vocational rehabilitation",
                      "Education benefits for veterans and their families, vocational rehabilitation, adapted cars and adapted homes.",
                      "Education benefits for veterans and their families, and vocational rehabilitation and employment. Adapted cars and homes are apart since 2024.")}
    vs = []
    for k, (label, before, since) in text.items():
        for key, span, what, ys in ((f"va_{k}_to2023", "2008-2023", before, OLD), (f"va_{k}", "since 2024", since, NEW)):
            other = "VA changed its categories in 2024, so the years before and after are two series that cannot be compared."
            vs.append({"key": key, "label": f"{label} ({span})", "unit": "$", "d": 0, "type": "total$", "group": G, "sources": [SRC],
                       "ref": f"US Department of Veterans Affairs, Geographic Distribution of VA Expenditures (GDX), fiscal years {min(ys)}-{max(ys)}",
                       "definition": f"{what} {add} {other}", "years": ms.series(ids, {y: {g: v[k] for g, v in got[y].items()} for y in ys})})
    years = [*OLD, *NEW]
    return {"as_of": str(years[-1]), "years": years, "geo": {"ids": [*ids, ms.PR], "names": [*names, "Puerto Rico"]}, "vars": vs,
            "sources": {SRC: {"name": "US Department of Veterans Affairs, Geographic Distribution of VA Expenditures (GDX)", "url": "https://www.va.gov/vetdata/expenditures.asp",
                              "license": "US Government work; VA says its materials are not copyright protected", "note": "Yearly workbooks, federal fiscal years 2008 to 2025."}},
            "notes": {"break": "FY2008-FY2023 and FY2024 on have different categories: two series, never joined",
                      "units": "Thousands of dollars in the source up to FY2023, dollars since; dollars here",
                      "island": "Puerto Rico is the sum of the 78 municipios; in FY2009 VA's own total for the territory is 0.5% higher ($1,093.3 million against $1,087.7 million)",
                      "insurance": "The FY2024 total leaves out insurance ($1,142,415 in Puerto Rico, $131,323 in San Juan), as VA's workbook does; the FY2025 total has it",
                      "net": "A category can be negative, so totals are net: loan guaranty is -$385,687 in FY2025",
                      "not_added": "Compensation, pension, education and vocational rehabilitation overlap USAspending: VA took them from it for FY2012-FY2023"}}


def build(refresh=False, check=False):
    if not check:
        for f in (*OLD.values(), *NEW.values()):
            ms.download(BASE + f, CACHE / f, refresh)
    doc = documents()
    for v in doc["vars"]:
        print(f"  {v['key']:<24}", {y: f"{a[-1] / 1e6:,.1f}M" for y, a in v["years"].items()})
    return ms.finish(OUT, doc, check)


if __name__ == "__main__":
    ms.main(build)
