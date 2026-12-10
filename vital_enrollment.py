"""People enrolled in the government health plan (Plan Vital) and in Medicare Platino, by municipio.

Source: Administración de Seguros de Salud de Puerto Rico (ASES), "Beneficiarios Plan Vital y Platino por región y municipio",
one Excel file a month, listed by the Instituto de Estadísticas de Puerto Rico:
https://www.estadisticas.pr.gov/productos/asegurados-y-elegibles-por-region-y-municipios  (no key, no login).
Counts by municipio and sex only; no person is in the files.

The files change layout from month to month (the municipio is in the first or the second column, some carry an ASES code
before the name, some hold more than one sheet or table). read_file() finds the municipio rows wherever they are and accepts a
sheet only when the 78 municipios add up to the file's own total.

    values(names, geoids)   {key: {year: {geoid: value}}} from the report the Instituto lists for December of each year
economy_series.py writes the series: python economy_series.py --vital [--refresh]
"""
import re
import unicodedata
from pathlib import Path

import requests

import xlsx_lite

PAGE = "https://www.estadisticas.pr.gov/productos/asegurados-y-elegibles-por-region-y-municipios"
CACHE = Path(__file__).parent / "cache" / "ases"
MONTHS = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
TYPOS = {"urtuado": "utuado", "naguaboi": "naguabo"}   # misspellings seen in the files
CODE = re.compile(r"^\s*[\dA-Za-z]{1,3}\s*-\s*")       # "028 - Arecibo": the ASES code some files put before the name


def norm(s):
    k = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())
    return TYPOS.get(k, k)


def _num(x):
    if isinstance(x, (int, float)):
        return float(x)
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return None


def links(refresh=False):
    """The address of every monthly file on the Instituto's listing (the list is paged)."""
    f = CACHE / "links.txt"
    if f.exists() and not refresh:
        return [u for u in f.read_text(encoding="utf-8").split() if u]
    found, page, param = set(), 1, None
    while page <= 40:
        r = requests.get(PAGE, params={param: page} if param and page > 1 else None, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
        r.raise_for_status()
        new = set(re.findall(r'href="(https://cdn[^"]+\.xlsx?)"', r.text)) - found
        if not param:
            m = re.search(r"\?([0-9a-z]+_page)=\d+", r.text)
            param = m.group(1) if m else None
        if not new or (page > 1 and not param):
            break
        found |= new
        page += 1
    if len(found) < 80:
        raise SystemExit(f"ASES listing: {len(found)} files found, 86 expected in December 2026: the page may have changed")
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(sorted(found)), encoding="utf-8")
    return sorted(found)


def local(url):
    return CACHE / re.sub(r"\.xlsx\.xlsx$", ".xlsx", re.sub(r"^[0-9a-f]+_", "", url.rsplit("/", 1)[1]))


def listed_month(name):
    """(year, month) the Instituto lists the file under, from its name: ..._201909.xlsx, ...-2023-12.xlsx, ...noviembre%202020.xlsx."""
    m = re.search(r"([a-z]+)%20(20\d\d)\.xlsx$", name.lower())
    if m and m.group(1) in MONTHS:
        return int(m.group(2)), MONTHS[m.group(1)]
    m = re.search(r"(20\d\d)[-_]?(0[1-9]|1[0-2])\.xlsx$", name)
    return (int(m.group(1)), int(m.group(2))) if m else None


def download(refresh=False):
    out = []
    for u in links(refresh):
        f = local(u)
        if not f.exists() or f.stat().st_size == 0:
            r = requests.get(u, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
            r.raise_for_status()
            f.write_bytes(r.content)
        out.append((u, f))
    return out


def _adds_up(v):
    return abs(v[0] + v[1] - v[2]) < 0.5 and abs(v[3] + v[4] - v[5]) < 0.5 and abs(v[2] + v[5] - v[6]) < 0.5


def _seven(r, at):
    """The seven figures to the right of a name: Platino female, male, total; Vital female, male, total; both. Layouts differ: some
    leave empty columns between the groups, some carry stray figures further right, and an empty cell can stand for a zero. The
    figures are accepted only when the three sums hold."""
    cells = list(r[at + 1:at + 13])
    nums = [n for n in (_num(c) for c in cells) if n is not None]
    if len(nums) >= 7 and _adds_up(nums[:7]):
        return nums[:7]
    start = next((i for i, c in enumerate(cells[:3]) if _num(c) is not None), 0)
    raw = cells[start:start + 7] + [""] * 7
    v = [0.0 if c in (None, "") else _num(c) for c in raw[:7]]
    return v if all(x is not None for x in v) and any(v) and _adds_up(v) else None


def _table(rows, known):
    """({geoid: [platino, vital, total]}, grand total) of one sheet, or the reason (text) it is not a clean table.

    Every row that names a municipio and holds seven figures that add up is added to that municipio: until 2021 the files list the
    people of the "Virtual" region by municipio in a block of their own, and a few people appear under a region that is not their
    municipio's. A region that has one municipio (San Juan) repeats its row: a row equal to the one before it is counted once.
    The table ends at its grand total row, and it is accepted only when the 78 municipios add up to that total."""
    seen, grand, last = {}, None, None
    for r in rows:
        r = list(r)
        names = [(i, c) for i, c in enumerate(r[:4]) if isinstance(c, str) and c.strip() and _num(c) is None]
        if not names:
            continue
        at, g = None, None
        for i, c in names:
            k = norm(CODE.sub("", c))
            if k in known:
                at, g = i, known[k]
        label = norm(" ".join(c for _, c in names))
        if g and "subtotal" not in label:
            v = _seven(r, at)
            if v is not None:
                now = [v[2], v[5], v[6]]
                if (g, now) != last:
                    seen[g] = [a + b for a, b in zip(seen.get(g, [0, 0, 0]), now)]
                last = (g, now)
            continue
        v = _seven(r, names[-1][0])
        if v is not None and "total" in label and "subtotal" not in label and len(seen) >= 70:
            grand = v[6]
            break
    if len(seen) != len(set(known.values())) or grand is None:
        return f"{len(seen)} municipios, grand total {grand}"
    placed = sum(v[2] for v in seen.values())
    if abs(placed - grand) > 0.5:
        return f"the 78 municipios add up to {placed:,.0f}, the file's total is {grand:,.0f}"
    return seen, grand


def read_file(path, known):
    """The month's table, from the first sheet that holds a clean one: ({geoid: [platino, vital, total]}, grand total), or the reasons (text)."""
    why = []
    for sheet in xlsx_lite.sheet_names(path):
        t = _table(list(xlsx_lite.sheet_rows(path, sheet)), known)
        if not isinstance(t, str):
            return t
        why.append(f"{sheet}: {t}")
    return "; ".join(why)


def months(names, geoids, refresh=False):
    """Every month that could be read: {(year, month): (url, table, grand total)}, and the files that could not be, with the reason."""
    known = {norm(n): g for n, g in zip(names, geoids)}
    out, bad = {}, []
    for u, f in download(refresh):
        ym = listed_month(f.name)
        got = read_file(f, known) if ym else "no month in the file's name"
        if isinstance(got, str):
            bad.append(f"{f.name}: {got}")
            continue
        out[ym] = (u, *got)
    return out, bad


KEYS = (("platino_enrolled", 0), ("vital_enrolled", 1), ("vital_platino_enrolled", 2))


def values(names, geoids, refresh=False):
    """The December report of each year: people in Medicare Platino, in Plan Vital, and both. "72" is the sum of the 78 municipios,
    which read_file() has checked against the file's own total; see december() for a count the file leaves blank."""
    mo, _ = months(names, geoids, refresh)
    out, urls = {k: {} for k, _ in KEYS}, {}
    for (y, m), (u, table, grand) in sorted(mo.items()):
        if m != 12:
            continue
        urls[y] = u
        for k, i in KEYS:
            out[k][y] = december(table, i)
    return out, urls


def december(table, i):
    """One series of one December table. A municipio whose Platino or Vital count is zero was left blank in the file (Arecibo's Vital
    count in December 2022): that count and the municipio's total are not reported (None), and neither is Puerto Rico, because the
    file's own total leaves those people out."""
    byg = {g: None if v[i] == 0 or (i == 2 and 0 in (v[0], v[1])) else round(v[i]) for g, v in table.items()}
    byg["72"] = None if any(x is None for x in byg.values()) else sum(byg.values())
    return byg


if __name__ == "__main__":
    import sys
    import housing_series as hs
    nm, ids = hs.municipalities()
    mo, bad = months(nm, ids, "--refresh" in sys.argv)
    for (y, m), (u, table, grand) in sorted(mo.items()):
        print(f"{y}-{m:02d}: total {grand:>9,.0f}, Vital {sum(v[1] for v in table.values()):>9,.0f}, San Juan {table['72127'][2]:>7,.0f}")
    print(len(mo), "months read;", len(bad), "files not read")
    for b in bad:
        print("  ", b[:60], "…", b[-110:])
