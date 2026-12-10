"""Municipal property tax for the PR Data Observatory: the rates each municipio sets, and what is on the tax roll.

    python property_tax.py             # read both sources, run every check and print a summary (downloads the fiscal plan once)
    python property_tax.py --refresh   # download the fiscal plan again
    python economy_series.py --ptax    # write the series into the published economy_series.json

Two sources, neither needing a key. Aggregates by municipio only: no parcel, owner or taxpayer is read or kept.

  Rates   CRIM (Centro de Recaudación de Ingresos Municipales), "Tipos contributivos sobre la propiedad mueble e inmueble":
          the table the CRIM certifies each March with the rates of the fiscal year that starts in July. The CRIM publishes
          them as scanned pages with no text layer, so the build cannot read them. They were transcribed once into
          crim_tax_rates.csv (fiscal years 2017-18 to 2026-27) and every row is checked here against the table's own sums:
          basic rate + special additional tax (CAE) = municipal rate; state + municipal = combined; combined less the 0.20
          point discount = what the taxpayer pays. A misread digit breaks a sum and stops the build.
  Roll    The CRIM fiscal plan the Financial Oversight and Management Board certified on 20 May 2022: appendix 6 (real
          property: properties, assessed value, exemptions, exonerations, taxable value, and fiscal 2021 billing and
          collections), appendix 9 (current-year collection rate of real property, fiscal 2016 to 2021) and appendix 10
          (personal property). Read by word position with pdftotext -bbox (Poppler), because the plain text of these pages
          runs the columns together. Checked: 78 municipios in each table, the 78 rows add up to the Total row, and in each
          row the taxable value is the total less exemptions and exonerations.

Fiscal years run July to June and are named by the year they end, as in the rest of the observatory.
"""
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "economy"
RATES_CSV = ROOT / "crim_tax_rates.csv"
RATES_PAGE = "https://portal.crim360.com/crimpr/CMS/DOCUMENTOS/details.html"
PLAN_URL = ("https://docs.pr.gov/files/AAFAF/Financial_Documents/Fiscal%20Plans/CERTIFIED%20FISCAL%20PLANS/2022/May/"
            "FOMB%20-%20Certified%20CRIM%202022%20Fiscal%20Plan%20-%20May%2020%202022.pdf")
PLAN_PAGE = "https://www.aafaf.pr.gov/"   # AAFAF, whose document site (docs.pr.gov) holds the certified fiscal plans
UA = {"User-Agent": "Mozilla/5.0 (compatible; pr-digital-twin research dashboard; +https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory)"}
log = hs.log
RATE_COLS = ["state_personal", "state_real", "basic_personal", "cae_personal", "municipal_personal", "basic_real", "cae_real", "municipal_real",
             "combined_personal", "combined_real", "taxpayer_personal", "taxpayer_real"]
DISCOUNT = 0.20   # points of discount to the taxpayer: the table's last two columns are the combined rate less this


def _same(a, b, tol=0.006):
    return abs(a - b) < tol


def rate_rows():
    """The transcribed CRIM tables: [{fiscal_year, year, crim_code, municipio, <RATE_COLS>, source_url}], every row checked against the table's sums."""
    rows = []
    with RATES_CSV.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            n = {c: float(r[c]) for c in RATE_COLS}
            ok = (_same(n["state_personal"], n["state_real"])
                  and _same(n["basic_personal"] + n["cae_personal"], n["municipal_personal"]) and _same(n["basic_real"] + n["cae_real"], n["municipal_real"])
                  and _same(n["state_personal"] + n["municipal_personal"], n["combined_personal"]) and _same(n["state_real"] + n["municipal_real"], n["combined_real"])
                  and _same(n["combined_personal"] - DISCOUNT, n["taxpayer_personal"]) and _same(n["combined_real"] - DISCOUNT, n["taxpayer_real"]))
            if not ok or r["fiscal_year"] != f"{int(r['year']) - 1}-{r['year']}":
                raise SystemExit(f"crim_tax_rates.csv: the sums of {r['municipio']} {r['fiscal_year']} do not hold; check the row against {r['source_url']}")
            rows.append({**r, **n, "year": int(r["year"])})
    return rows


def rates(names, geoids):
    """{key: {year: {geoid: percent}}} for the rates the taxpayer pays on real and personal property and the municipal special additional tax (CAE) on real property."""
    by_name = {hs.norm(n): g for n, g in zip(names, geoids)}
    out = {"ptax_real_rate": {}, "ptax_personal_rate": {}, "ptax_real_cae": {}}
    for r in rate_rows():
        g = by_name[hs.norm(r["municipio"])]
        for key, col in (("ptax_real_rate", "taxpayer_real"), ("ptax_personal_rate", "taxpayer_personal"), ("ptax_real_cae", "cae_real")):
            out[key].setdefault(r["year"], {})[g] = r[col]
    for key, byy in out.items():
        for y, byg in byy.items():
            if len(byg) != 78:
                raise SystemExit(f"crim_tax_rates.csv: {y} has {len(byg)} municipios, not 78")
            byg["72"] = None   # each municipio sets its own rate, so Puerto Rico has no single rate
    return out


# ── The certified fiscal plan (Oversight Board, 20 May 2022) ───────────────────

def plan_pdf(refresh=False):
    p = CACHE / "crim_fiscal_plan_2022.pdf"
    if refresh or not p.exists():
        log("  CRIM fiscal plan certified 2022-05-20 (docs.pr.gov) ...")
        r = requests.get(PLAN_URL, headers=UA, timeout=300)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise SystemExit(f"The CRIM fiscal plan did not download as a PDF ({PLAN_URL})")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(r.content)
    return p


def plan_lines(pdf):
    """{page number: [[(x_right, text), ...] for each printed line, left to right]}: the words of every page, grouped into lines by their height on the page."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "words.html"
        r = subprocess.run(["pdftotext", "-bbox", str(pdf), str(out)], capture_output=True)   # pdftotext comes with Poppler
        if r.returncode or not out.exists():
            raise SystemExit("pdftotext -bbox failed. It needs the pdftotext of Poppler; Xpdf's pdftotext (the one Git for Windows ships) has no -bbox. Put Poppler first on the PATH.")
        html = out.read_text(encoding="utf-8", errors="replace")
    pages = {}
    for n, page in enumerate(re.findall(r"<page [^>]*>(.*?)</page>", html, re.S), 1):
        words = [(float(a), float(b), float(c), float(e), re.sub(r"&amp;", "&", t)) for a, b, c, e, t in
                 re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', page)]
        words.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
        lines, cur, cy = [], [], None
        for w in words:
            y = (w[1] + w[3]) / 2
            if cy is None or abs(y - cy) > 3:
                if cur:
                    lines.append(cur)
                cur, cy = [w], y
            else:
                cur.append(w)
                cy += (y - cy) / len(cur)
        if cur:
            lines.append(cur)
        pages[n] = [sorted(l, key=lambda w: w[0]) for l in lines]
    return pages


def _number(t):
    """A cell of the plan as a number: '$19,937,181', '(1,877)' (shown in brackets because it is taken off), '43.4%'; None for a dash or text."""
    m = re.fullmatch(r"\(?\$?([\d,]+(?:\.\d+)?)\)?%?", t)
    return float(m.group(1).replace(",", "")) if m else None


def _ratio(num, den, pct):
    """Whether pct is 100 * num / den, allowing for num and den being printed in whole thousands and pct to a tenth."""
    return not den or abs(100 * num / den - pct) <= 0.06 + 50 * (1 + num / den) / den


def plan_table(pages, heading, ncols, names):
    """{normalized name or 'total': [ncols numbers]} of the appendix that starts with `heading` (it runs over two pages and repeats its Total row)."""
    start = next((n for n, lines in sorted(pages.items()) if n > 12 and any(heading in " ".join(w[4] for w in l) for l in lines)), None)   # after the table of contents
    if start is None:
        raise SystemExit(f"CRIM fiscal plan: '{heading}' was not found")
    known = {hs.norm(n) for n in names}
    spaceless = {k.replace(" ", ""): k for k in known}   # appendix 10 prints "San Sebas tían"
    rows = {}
    for n in (start, start + 1):
        for l in pages[n]:
            words = [w[4] for w in l]
            k = next((i for i, t in enumerate(words) if _number(t) is not None), len(words))
            name, cells = hs.norm(" ".join(words[:k])), [_number(t) for t in words[k:]]
            name = "total" if name in ("total", "average") else spaceless.get(name.replace(" ", ""), name)
            if (name in known or name == "total") and len(cells) == ncols and None not in cells:
                if rows.get(name, cells) != cells:
                    raise SystemExit(f"CRIM fiscal plan, {heading}: two different rows for {name}")
                rows[name] = cells
    if len(rows) != 79:
        raise SystemExit(f"CRIM fiscal plan, {heading}: {len(rows) - ('total' in rows)} municipios read, not 78 (missing: {sorted(known - set(rows))})")
    return rows


def plan(names, refresh=False):
    """The three appendices as {'real': rows, 'personal': rows, 'rate': rows}, checked against their own totals."""
    pages = plan_lines(plan_pdf(refresh))
    real = plan_table(pages, "Appendix 6: FY2020 Real Property Counts", 12, names)
    personal = plan_table(pages, "Appendix 10: FY2020 Personal Property Counts", 12, names)
    rate = plan_table(pages, "Appendix 9: Current Year Real Property Collection", 6, names)
    for label, rows in (("appendix 6", real), ("appendix 10", personal)):
        tot = rows["total"]
        for i in range(11):
            if i == 8:   # the share that is taxable: a ratio, checked row by row below
                continue
            s = sum(v[i] for k, v in rows.items() if k != "total")
            if abs(s - tot[i]) > (0.5 if i < 4 else 40):   # counts add up exactly; dollars are in thousands, each row rounded
                raise SystemExit(f"CRIM fiscal plan, {label}: column {i + 1} adds up to {s:,.0f}, the Total row says {tot[i]:,.0f}")
        for k, v in rows.items():
            if abs(v[4] - v[5] - v[6] - v[7]) > 2 or not _ratio(v[7], v[4], v[8]):
                raise SystemExit(f"CRIM fiscal plan, {label}, {k}: total less exemptions and exonerations is not the taxable value")
            if not _ratio(v[10], v[9], v[11]):
                raise SystemExit(f"CRIM fiscal plan, {label}, {k}: collections over billing is not the collection rate")
    for k, v in real.items():   # the two appendices give the fiscal 2021 collection rate: to a tenth in appendix 6, to a whole point in appendix 9
        if k != "total" and abs(v[11] - rate[k][5]) > 0.51:
            raise SystemExit(f"CRIM fiscal plan, {k}: the fiscal 2021 collection rate differs between appendix 6 ({v[11]}) and appendix 9 ({rate[k][5]})")
    return {"real": real, "personal": personal, "rate": rate}


def roll(names, geoids, refresh=False):
    """{key: {year: {geoid or '72': value}}} from the fiscal plan. Dollars are published in thousands and written here in dollars."""
    t = plan(names, refresh)
    gid = {hs.norm(n): g for n, g in zip(names, geoids)}
    gid["total"] = "72"
    out = {}

    def put(key, year, rows, col, scale=1):
        out.setdefault(key, {})[year] = {gid[k]: (int(round(v[col] * scale)) if scale != 1 or float(v[col]).is_integer() else v[col]) for k, v in rows.items()}

    put("ptax_real_parcels", 2020, t["real"], 0)
    put("ptax_real_value", 2020, t["real"], 4, 1000)
    put("ptax_real_taxable_value", 2020, t["real"], 7, 1000)
    put("ptax_personal_taxable_value", 2020, t["personal"], 7, 1000)
    put("ptax_real_billed", 2021, t["real"], 9, 1000)
    put("ptax_real_collected", 2021, t["real"], 10, 1000)
    for i, y in enumerate(range(2016, 2022)):
        put("ptax_real_collection_rate", y, t["rate"], i)
    return out


def values(names, geoids, refresh=False):
    """Every property tax series, {key: {year: {geoid: value}}}."""
    return {**rates(names, geoids), **roll(names, geoids, refresh)}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    names, geoids = hs.municipalities()
    vals = values(names, geoids, "--refresh" in sys.argv)
    sj = geoids[names.index("San Juan")]
    for key, byy in vals.items():
        ys = sorted(byy)
        log(f"  {key}: {ys[0]}-{ys[-1]} ({len(ys)} years), {len(byy[ys[-1]]) - 1} municipios; {ys[-1]}: Puerto Rico {byy[ys[-1]]['72']}, San Juan {byy[ys[-1]][sj]}")
