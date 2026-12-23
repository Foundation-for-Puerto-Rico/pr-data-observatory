"""Beach notices of the monitoring program — site/data/beach_notices.json.

Puerto Rico's beach monitoring program (Programa de Monitoría de Playas y Notificación Pública, at the
Department of Natural and Environmental Resources, DRNA) samples the water of bathing beaches for
enterococci and posts a notice ("Notificación Ambiental") naming the beaches whose sample was above its
Beach Action Value, 70 colonies per 100 mL. The notices are public pages of DRNA's site, with no key and no
login, listed newest first at:

  https://www.drna.pr.gov/cat/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/

This file holds the notices of the first page of that list (12 on 2026-12-22), as DRNA wrote them: the date
DRNA posted the notice, the days of the samples it reports, and the beaches it names, each with the station
code, the name and the municipio the notice gives.

What this file is not (docs/beach-notices.md):

- It is not the water today. A notice reports samples taken days before it was posted, and this file is a
  copy made on ``built``. DRNA's page is the notice; the map links to it.
- A beach a notice does not name is not a beach that is safe. The notice does not say which beaches were
  sampled that week, and it does not say that the others were below the value.
- A week with no notice is not a week with no beach above the value. DRNA did not post one between
  2026-11-13 and 2026-12-10, and nothing here says why.
- Nothing is corrected. When a notice gives a station a name or a municipio that is not the one of that
  sampling point in beach_water.geojson, the row is kept as written and marked ``differs``; the map does
  not attach such a row to a point.

    python beach_notices.py            build from the cache (downloads when missing)
    python beach_notices.py --refresh  read the list again, and the notices the cache does not have
    python beach_notices.py --check    compare the published file with the cache; writes nothing
"""
import html
import json
import re
import sys
import time
import unicodedata
from datetime import date

import facilities as fac
import housing_series as hs

ROOT = hs.OUT.parent.parent
CACHE = ROOT / "cache" / "beachnotices"
OUT = hs.OUT / "beach_notices.json"
POINTS = hs.OUT / "beach_water.geojson"
LIST = "https://www.drna.pr.gov/cat/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/"
POST = re.compile(r'href="(https://www\.drna\.pr\.gov/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/([a-z0-9-]+)/)"')
HIST = hs.OUT / "beach_notices_history.json"
NEWEST = 12       # the notices of the first page of the list: the file the map reads
MAX_PAGES = 60    # the list had 24 pages on 2026-12-22
BAV = 70          # colonies per 100 mL: the value every notice names
FLOOR = 6         # the first page of the list held 12 notices on 2026-12-22
PAUSE = 1.0       # seconds between two requests to DRNA's site
SHORT = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}
LONG = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
        "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
log = hs.log


def plain(s):
    """Markup to text, with single spaces."""
    return " ".join(html.unescape(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", s, flags=re.S)).split())


def fold(s):
    """A name without accents, case or punctuation, to compare two spellings."""
    s = unicodedata.normalize("NFD", s or "")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn").lower()).split())


def cached(name, url, refresh, check):
    path = CACHE / name
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    if check:
        raise FileNotFoundError(name)
    text = fac.get(url).content.decode("utf-8", errors="replace")
    time.sleep(PAUSE)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")
    return text


def posted(page, n):
    """The date DRNA shows on the notice ("21 Dic 2026"), as ISO."""
    m = re.search(r'class="date entry_date[^"]*">\s*(\d{1,2})\s+([A-Za-zé]{3})\w*\.?\s+(\d{4})', page)
    if not m or m.group(2).lower() not in SHORT:
        raise SystemExit(f"beach_notices: notice {n} shows no date this build can read")
    return date(int(m.group(3)), SHORT[m.group(2).lower()], int(m.group(1))).isoformat()


def sampled(text):
    """The days of the samples, from "muestreos del 14 y 15 de diciembre de 2026": the words as written, and
    the dates when every part of them is read. A wording this does not read gives the words and no dates."""
    m = re.search(r"muestreos?\s+del?\s+(.{4,90}?)\s*,?\s+(?:realizados|las\s+playas)", text)
    if not m:
        return None, None
    words = m.group(1).strip(" ,")
    y = re.search(r"de\s+(\d{4})$", words)
    if not y:
        return words, None
    days, pending = [], []
    rest = words[: y.start()].strip()
    for part in re.split(r"\s*(?:,|\by\b|\bal\b)\s*", rest):   # "14", "15 de diciembre", "30 de noviembre", "1 de diciembre"
        g = re.fullmatch(r"(\d{1,2})(?:\s+de\s+([a-zé]+))?", part.strip().lower())
        if not g:
            return words, None
        pending.append(int(g.group(1)))
        if g.group(2):
            if g.group(2) not in LONG:
                return words, None
            days += [(LONG[g.group(2)], d) for d in pending]
            pending = []
    if pending or not days or re.search(r"\bal\b", rest):   # a day with no month, or a range: not read
        return words, None
    try:
        return words, [date(int(y.group(1)), mth, d).isoformat() for mth, d in days]
    except ValueError:
        return words, None


def rows(page, n):
    """The table of the notice: station, name of the beach, municipio."""
    tables = re.findall(r"<table.*?</table>", page, flags=re.S)
    if len(tables) != 1:
        raise SystemExit(f"beach_notices: notice {n} has {len(tables)} tables, not the one this build reads. Read the notice and docs/beach-notices.md")
    out = []
    for tr in re.findall(r"<tr.*?</tr>", tables[0], flags=re.S):
        cells = [plain(td) for td in re.findall(r"<t[dh].*?</t[dh]>", tr, flags=re.S)]
        if len(cells) != 3:
            raise SystemExit(f"beach_notices: notice {n} has a row of {len(cells)} cells")
        if fold(cells[0]) in ("estacion", ""):
            continue
        code = re.sub(r"^RW-?", "RW-", cells[0].strip().upper())   # DRNA also writes Rw-30 and RW20A: the same codes
        if not re.fullmatch(r"RW-\d{1,2}[A-Z]?", code):
            raise SystemExit(f"beach_notices: notice {n} names a station this build does not know how to read: {cells[0]!r}")
        out.append([code, cells[1], cells[2]])
    if not out:
        raise SystemExit(f"beach_notices: notice {n} names no beach")
    return out


def points():
    """Sampling points of beach_water.geojson by station code: the municipio and the name the program gives."""
    d = json.loads(POINTS.read_text(encoding="utf-8"))
    return {f["properties"]["wqp"].split("-", 1)[1]: f["properties"] for f in d["features"]}


def notice(n, url, page, P):
    m = re.search(r"<article.*?</article>", page, flags=re.S)
    text = plain(m.group(0) if m else page)
    words, days = sampled(text)
    if "se encuentran aptas para bañistas" in text and "no son aptas" not in text and "<table" not in page:
        # DRNA's notice that no beach of the program was above the value on the days sampled: it names no beach and has no table
        return {"id": n, "posted": posted(page, n), "sampled": days, "sampled_words": words, "url": url, "finding": "all_suitable", "beaches": []}
    if "no son aptas para bañistas" not in text or f"({BAV} colonias/100 mL)" not in text:
        raise SystemExit(f"beach_notices: notice {n} does not have the wording this build reads (not suitable for bathers, {BAV} colonies per 100 mL)")
    out = {"id": n, "posted": posted(page, n), "sampled": days, "sampled_words": words, "url": url, "finding": "not_suitable", "beaches": []}
    for station, name, muni in rows(page, n):
        p = P.get(station)
        b = {"station": station, "name": name, "municipio": muni, "geoid": None, "wqp": None}
        if p is None:
            b["differs"] = "station"        # a station that has no point in beach_water.geojson
        elif fold(p["municipio"]) != fold(muni):
            b["differs"] = "municipio"      # the sampling point of that code is in another municipio
        else:
            b["geoid"], b["wqp"] = p["geoid"], p["wqp"]
        out["beaches"].append(b)
    return out


def links(page):
    """The notices a page of the list links to, in its order: (slug, address). 'feed' and the pages of the list are not notices."""
    out = []
    for url, slug in POST.findall(page):
        if slug != "feed" and (slug, url) not in out:
            out.append((slug, url))
    return out


def number_of(slug):
    """DRNA's number of the notice, from its address (notificacion-monitoria-de-playas-277), or None when the address has none."""
    m = re.search(r"-(\d+)$", slug)
    return int(m.group(1)) if m else None


def walk(refresh, check):
    """Every notice of DRNA's list, newest first: [(slug, address)]. The cache keeps an index of the notices already seen, so a rebuild
    asks only for the first pages of the list, until one holds a notice it knows, and for the notices that are new."""
    index_path = CACHE / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
    if check or (index and not refresh):
        if not index:
            raise FileNotFoundError("index.json")
        return [tuple(x) for x in index]
    known, found = {x[0] for x in index}, []
    for n in range(1, MAX_PAGES + 1):
        page = fac.get(LIST if n == 1 else f"{LIST}page/{n}/").content.decode("utf-8", errors="replace")
        time.sleep(PAUSE)
        here = links(page)
        if not here:
            break
        found += [x for x in here if x[0] not in known and x not in found]
        if any(slug in known for slug, _ in here) or f"/page/{n + 1}/" not in page:
            break
    else:
        raise SystemExit(f"beach_notices: DRNA's list has more than {MAX_PAGES} pages; read it and raise MAX_PAGES")
    index = [list(x) for x in found] + index
    CACHE.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")
    return [tuple(x) for x in index]


def read_all(listing, pages, P):
    """(the notices read, newest first; the notices the build could not read). One of the NEWEST first that cannot be read stops the build:
    the map shows those. An older one that cannot be read is listed with the reason and is in no count."""
    read, unread = [], []
    for k, (slug, url) in enumerate(listing):
        try:
            read.append(notice(number_of(slug) if number_of(slug) is not None else slug, url, pages[slug], P))
        except SystemExit as e:
            if k < NEWEST:
                raise
            unread.append({"url": url, "why": str(e).split(": ", 1)[-1]})
    order = {url: k for k, (_, url) in enumerate(listing)}
    read.sort(key=lambda x: (x["posted"], -order[x["url"]]), reverse=True)
    return read, unread


NOTE = ("A copy of DRNA's notices, newest first. A notice reports samples taken days before it was posted. A notice with finding not_suitable names the beaches "
        "DRNA found above the value; a beach it does not name is not shown to be safe. A notice with finding all_suitable is DRNA's statement that the beaches of the "
        "program were suitable for bathers on the days sampled; it says nothing about later days. A week with no notice is not a week with no beach above the value.")


def body(notices, extra=None):
    differs = [{"notice": x["id"], "station": b["station"], "name": b["name"], "municipio": b["municipio"], "differs": b["differs"]}
               for x in notices for b in x["beaches"] if "differs" in b]
    return {"source": "drna_beach_notices", "as_of": notices[0]["posted"], "vintage": notices[0]["posted"], "page": LIST, "action_value": BAV, "notices": notices,
            "notes": {"unit": "colonies of enterococci per 100 mL", "years": sorted({int(x["posted"][:4]) for x in notices}), "notices": len(notices),
                      "first": notices[-1]["posted"], "last": notices[0]["posted"], "differs": differs, **(extra or {}), "note": NOTE}}


def compute(listing, pages, P):
    """(the file the map reads: the NEWEST notices; the history: every notice read, with a count for each sampling point and each year)."""
    read, unread = read_all(listing, pages, P)
    if len(read) < FLOOR:
        raise SystemExit(f"beach_notices: {len(read)} notices, fewer than {FLOOR}")
    by_year, by_point = {}, {}
    for x in read:
        y = by_year.setdefault(x["posted"][:4], {"year": int(x["posted"][:4]), "notices": 0, "naming_no_beach": 0, "beaches_named": 0})
        y["notices"] += 1
        y["naming_no_beach"] += x["finding"] == "all_suitable"
        y["beaches_named"] += len(x["beaches"])
        for w in {b["wqp"] for b in x["beaches"] if b["wqp"]}:
            t = by_point.setdefault(w, {"wqp": w, "notices": 0, "first": x["posted"], "last": x["posted"]})
            t["notices"] += 1
            t["first"], t["last"] = min(t["first"], x["posted"]), max(t["last"], x["posted"])
    extra = {"by_year": [by_year[y] for y in sorted(by_year)], "by_point": [by_point[w] for w in sorted(by_point)], "unread": unread,
             "history_note": "by_point counts the notices that name each sampling point, among the notices read; a point that is not listed was named in none of them, "
                             "which is not a finding about its water. by_year counts notices by the year DRNA posted them. 'unread' lists the notices on DRNA's list that "
                             "the build could not read (another wording, no table, or a station code it does not know): they are in no count."}
    return body(read[:NEWEST]), body(read, extra)


def same(path, out):
    try:
        now = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return False, None
    return {k: v for k, v in now.items() if k not in ("built", "source_ids")} == out, now.get("built")


def build(refresh=False, check=False):
    try:
        listing = walk(refresh, check)
        pages = {slug: cached(f"notice-{slug}.html", url, False, check) for slug, url in listing}
    except FileNotFoundError as e:
        log(f"beach_notices --check: {e} is not in the cache")
        return None
    newest, history = compute(listing, pages, points())
    ok = True
    for path, out in ((OUT, newest), (HIST, history)):
        is_same, built = same(path, out)
        if check:
            log(f"{path.name} {'is' if is_same else 'is NOT'} what the cache gives")
            ok = ok and is_same
        else:
            path.write_text(json.dumps({"built": built if is_same else date.today().isoformat(), **out}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    if check:
        return ok
    n = history["notes"]
    log(f"{OUT.name}: {len(newest['notices'])} notices, newest {newest['as_of']}, naming {len(newest['notices'][0]['beaches'])} beaches; "
        f"{HIST.name}: {n['notices']} notices from {n['first']} to {n['last']}, {len(n['unread'])} not read, {len(n['differs'])} rows differ from the sampling points")
    return newest, history


if __name__ == "__main__":
    r = build(refresh="--refresh" in sys.argv, check="--check" in sys.argv)
    if "--check" in sys.argv and r is False:
        sys.exit(1)
