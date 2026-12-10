"""CRECE test results: students at the level 'proficient' or above, by municipio and subject, school year 2024-25.

Source: Departamento de Educación de Puerto Rico, Perfil Escolar (https://perfilescolar.dde.pr/), page "Pruebas
estandarizadas". The page draws its map and charts from two requests that need no key and no login:
    /Proficiency/ByMunicipalityBySubject?academicYear=2025&subject=ESPA&accommodation=2     one row per municipio
    /Proficiency/ParticipationBySubjectAndGrade?academicYear=2025&schoolCode=State&...       students by level, the island
Eight requests in all (four subjects), with a pause between them; what was read is kept in cache/economy/crece/.

CRECE replaced META-PR. The site holds both, and names the levels differently: Beginner, Apprentice, Proficient and
Distinguished for CRECE; PreBasic, Basic, Proficient and Advanced for META-PR. The build takes a year only when the
island's rows carry the CRECE levels, so the two tests are never joined. On 2026-12-09 that is one year: 2024-25.

Only the figure for all students is kept. The site also gives shares for small groups (students in foster care,
homeless students, children of military parents) by municipio; those are not read into the observatory.

    values(names, geoids)   {key: {2025: {geoid: percent}}}     the school year 2024-25 is 2025
economy_series.py writes the series: python economy_series.py --crece [--refresh]
"""
import json
import re
import time
import unicodedata
from pathlib import Path

import requests

PAGE = "https://perfilescolar.dde.pr/"
SITE = "https://perfilescolar.dde.pr"
CACHE = Path(__file__).parent / "cache" / "economy" / "crece"
YEARS = (2025,)                 # academic year ids the site holds for CRECE: 2025 is the school year 2024-25
SUBJECTS = {"ESPA": "crece_spanish_pct", "MATE": "crece_math_pct", "INGL": "crece_english_pct", "CIEN": "crece_science_pct"}
CRECE_LEVELS = {"Beginner", "Apprentice", "Proficient", "Distinguished"}
AT_OR_ABOVE = {"Proficient", "Distinguished"}
ALL_ACCOMMODATIONS = 2          # the site's code for "all students, with and without accommodations"


def norm(s):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())


def get(path, name, refresh=False):
    f = CACHE / name
    if f.exists() and not refresh:
        return json.loads(f.read_text(encoding="utf-8"))
    r = requests.get(SITE + path, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"}, timeout=90)
    r.raise_for_status()
    rows = r.json()
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    time.sleep(1.5)
    return rows


def island(rows, year, subject):
    """(percent at proficient or above, students tested) for the island, from the students counted at each level."""
    n = {r["ProficiencyLevel"]: r["All"] for r in rows if r["AcademicYear"] == year and r["Indicator"] == "StudentCount" and r["Subject"] == subject}
    if set(n) != CRECE_LEVELS:
        raise SystemExit(f"CRECE {subject} {year}: the island's levels are {sorted(n)}, not the four CRECE levels (is this year META-PR?)")
    total = sum(n.values())
    return round(100 * sum(n[k] for k in AT_OR_ABOVE) / total, 1), int(total)


def values(names, geoids, refresh=False):
    want = {norm(n): g for n, g in zip(names, geoids)}
    out, tested = {}, {}
    for year in YEARS:
        for subject, key in SUBJECTS.items():
            st = get(f"/Proficiency/ParticipationBySubjectAndGrade?academicYear={year}&schoolCode=State&subject={subject}&grade=All&accommodation={ALL_ACCOMMODATIONS}", f"state_{year}_{subject}.json", refresh)
            pct, n = island(st, year, subject)
            rows = get(f"/Proficiency/ByMunicipalityBySubject?academicYear={year}&subject={subject}&accommodation={ALL_ACCOMMODATIONS}", f"municipios_{year}_{subject}.json", refresh)
            byg = {}
            for r in rows:
                if r["AcademicYear"] != year or r["Subject"] != subject:
                    continue
                g = want.get(norm(r["Municipality"]))
                if g is None or g in byg or r["All"] is None or not 0 <= r["All"] <= 1:
                    raise SystemExit(f"CRECE {subject} {year}: cannot use the row for {r['Municipality']!r} ({r['All']!r})")
                byg[g] = round(100 * r["All"], 1)
            if len(byg) != 78:
                raise SystemExit(f"CRECE {subject} {year}: {len(byg)} of 78 municipios")
            byg["72"] = pct
            out.setdefault(key, {})[year] = byg
            tested.setdefault(key, {})[year] = n
    return out, tested


if __name__ == "__main__":
    import housing_series as hs
    nm, ids = hs.municipalities()
    N = dict(zip(ids, nm))
    v, t = values(nm, ids)
    for k, byy in v.items():
        for y, b in byy.items():
            top = sorted(((b[g], N[g]) for g in ids), reverse=True)
            print(k, y, "PR", b["72"], "students", f"{t[k][y]:,}", "top", top[:4], "least", top[-4:], "median", sorted(b[g] for g in ids)[39],
                  "above PR:", sum(1 for g in ids if b[g] > b["72"]))
