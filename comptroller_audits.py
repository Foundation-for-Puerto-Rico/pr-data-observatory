"""Audit reports the Puerto Rico Comptroller published on each municipio government, counted by year of publication.

Source: Oficina del Contralor de Puerto Rico, "Informes de auditoría" search (https://iapconsulta.ocpr.gov.pr/), the list
behind the page: one row per report with its number, the entity audited, the branch, the type and the publication date.
No key, no login. The list gives ten rows a request, so the municipal branch takes about 142 requests; the build waits
between them and keeps what it read in cache/economy/ocpr_informes.json.

Only the list is read, never the reports: no finding, no name of an official. A report is an audit, not a finding of
wrongdoing; the count says how often a municipio was audited, not how it was run.

    values(names, geoids)   {"ocpr_audit_reports": {year: {geoid: count}}}
economy_series.py writes the series: python economy_series.py --audits [--refresh]
"""
import json
import re
import time
import unicodedata
from pathlib import Path

import requests

PAGE = "https://iapconsulta.ocpr.gov.pr/"
LIST = "https://iapconsulta.ocpr.gov.pr/app/server/code/handler/InformesPublicos.ashx"
CACHE = Path(__file__).parent / "cache" / "economy" / "ocpr_informes.json"
BRANCH = "MUNICIPIO"
FIRST, LAST = 2000, 2025   # full calendar years of publication that the series carries
KEEP = ("NumInforme", "TipoInforme", "Entidad", "Rama", "Publicacion")


def norm(s):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())


def fetch(refresh=False):
    """Every row of the municipal branch: [{NumInforme, TipoInforme, Entidad, Rama, Publicacion}]."""
    if CACHE.exists() and not refresh:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    rows, start, total = [], 0, None
    while total is None or start < total:
        r = requests.post(LIST, data={"draw": 1, "start": start, "length": 10, "rama": BRANCH}, headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}, timeout=90)
        r.raise_for_status()
        j = r.json()
        total = j["recordsFiltered"]
        if not j["data"]:
            break
        rows += [{k: row.get(k) for k in KEEP} for row in j["data"]]
        start += len(j["data"])
        time.sleep(0.4)
    seen = {}
    for row in rows:
        seen[(row["NumInforme"], row["Publicacion"], row["Entidad"])] = row
    rows = list(seen.values())
    if total is None or len(rows) < 0.98 * total or any(row["Rama"] != BRANCH for row in rows):
        raise SystemExit(f"Comptroller reports: {len(rows)} rows read, the list reports {total}, or the branch filter was ignored")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return rows


def place(entity, known):
    """The municipio an entity name belongs to ("MUNICIPIO DE AGUADA", "MUNICIPIO DE SAN JUAN - DEPARTAMENTO DE ..."), or None."""
    k = norm(re.sub(r"^\s*MUNICIPIO\s+(AUT[OÓ]NOMO\s+)?DE\s+", "", entity or "", flags=re.I))
    if k in known:
        return known[k]
    hits = [g for n, g in known.items() if k.startswith(n)]
    return max(hits, key=lambda g: len([n for n, x in known.items() if x == g][0])) if hits else None


def values(names, geoids, refresh=False):
    """Reports by calendar year of publication. "72" counts every report of the municipal branch, placed or not."""
    known = {norm(n): g for n, g in zip(names, geoids)}
    out = {y: dict.fromkeys(list(geoids) + ["72"], 0) for y in range(FIRST, LAST + 1)}
    unplaced = {}
    for row in fetch(refresh):
        m = re.match(r"\d{1,2}/\d{1,2}/(\d{4})", row["Publicacion"] or "")
        if not m or not FIRST <= int(m.group(1)) <= LAST:
            continue
        y, g = int(m.group(1)), place(row["Entidad"], known)
        out[y]["72"] += 1
        if g:
            out[y][g] += 1
        else:
            unplaced[row["Entidad"]] = unplaced.get(row["Entidad"], 0) + 1
    return {"ocpr_audit_reports": out}, unplaced


if __name__ == "__main__":
    import sys
    import housing_series as hs
    nm, ids = hs.municipalities()
    vals, unplaced = values(nm, ids, "--refresh" in sys.argv)
    v = vals["ocpr_audit_reports"]
    print({y: v[y]["72"] for y in v})
    tot = {g: sum(v[y][g] for y in v) for g in ids}
    top = sorted(tot.items(), key=lambda x: -x[1])
    N = dict(zip(ids, nm))
    print("total", sum(v[y]["72"] for y in v), "placed", sum(tot.values()), "most", [(N[g], n) for g, n in top[:6]], "fewest", [(N[g], n) for g, n in top[-4:]])
    print("not placed:", unplaced)
    rows = fetch()
    print(len(rows), sorted({r["TipoInforme"] for r in rows}), min(r["Publicacion"].split("/")[-1][:4] for r in rows if r["Publicacion"]), max(r["Publicacion"].split("/")[-1][:4] for r in rows if r["Publicacion"]))
