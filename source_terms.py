"""The clock on source terms (docs/governance.md, rule 4.1; decision 134, step 3).

Three checks keep the terms of the sources from going unread.

  1. The clock. The link and terms of every data source are checked again at least every 12 months (dictionary_src/sources.json, "verified"),
     and the text of every license of the register of licenses is read again as often (dictionary_src/licences.json, "read"). contract.py
     fails when a check has run out and warns 60 days before. From 2026-12-13 a check says what the reading of the terms found: a link that
     answers is not a check.
  2. The watch. dictionary_src/terms_pages.json keeps, for the address of each license or set of terms, a mark of what the page said on the
     day its reference was taken. Each morning freshness.py reads every page again and reports the ones that changed, so that a person reads
     them again. Nothing is kept of a page but the mark.
  3. A new year of data. A change that moves a published file's last year (dictionary_src/datasets.json, "time.last") passes only when the
     terms of one of the file's sources were checked in the 30 days before.

    python source_terms.py                      the clock: what has run out and what runs out soon (exit 1 when a check has run out)
    python source_terms.py --watch              read every terms page now and compare it with its reference (network)
    python source_terms.py --marks              print what every terms page says now, as JSON (network)
    python source_terms.py --record [ADDRESS…]  take the reference of the pages that have none, or of the addresses named (network)
    python source_terms.py --renew ID… --found verified|stated|unclear
                                                after reading a source's terms: today's date, what the reading found, a new reference (network)
    python source_terms.py --read LICENCE…      after reading a license of licences.json again: today's date, a new reference (network)
    python source_terms.py --accept ADDRESS MARK SIZE
                                                after reading a page that refuses this computer: its reference becomes the mark and size
                                                the daily report gives under "Now"
    python source_terms.py --vintage [REF]      the files whose last year moved since REF (default origin/main); exit 1 when one lacks its check

The 12 months, the 60 days and the 30 days are the Observatory's own choices: no standard the plan found sets them.
"""
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"
PAGES = SRC / "terms_pages.json"

MONTHS = 12                # a check counts for this long
WARN_DAYS = 60             # contract.py warns, and the daily report lists a check, from this many days before it runs out
VINTAGE_DAYS = 30          # a new year of data needs a check of its source's terms no older than this
READ_FROM = "2026-12-13"   # from this day a check records what the reading of the terms found
READINGS = {"verified": "verified", "stated": "link-works-licence-stated", "unclear": "link-works-licence-unclear"}   # --found -> "verified.status"
STATUSES = ("verified", "link-works-licence-stated", "link-works", "link-works-licence-unclear", "unreachable", "unchecked")
OWN = "own"                # FPR's own work: its terms are FPR's to state, so no page is watched for it
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HTTP = ("https://", "http://")
BUDGET_S = 480             # the daily watch stops after this many seconds; the pages left are read first the next day
MAX_BYTES = 3_000_000      # of a page's text that is read
MIN_CHARS = 600            # a page with less text than this is a menu or the empty frame of a page that a script draws: nothing to compare


# ── the registers ──────────────────────────────────────────────────────────
def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save(path, obj):
    """Writes a register as the repository keeps it (one space of indent, the file's own line ends)."""
    p = Path(path)
    nl = "\r\n" if p.exists() and b"\r\n" in p.read_bytes() else "\n"
    p.write_bytes((json.dumps(obj, ensure_ascii=False, indent=1) + "\n").replace("\n", nl).encode("utf-8"))


def data_sources(sources):
    return {sid: s for sid, s in sources.items() if isinstance(s, dict) and s.get("kind") == "data"}


def _day(text):
    try:
        return date.fromisoformat(text) if isinstance(text, str) and DATE.match(text) else None
    except ValueError:
        return None


def runs_out(day, months=MONTHS):
    """The last day a check made on `day` counts: the same day `months` later (the 28th when that month has no such day)."""
    k = day.year * 12 + day.month - 1 + months
    y, m = divmod(k, 12)
    try:
        return date(y, m + 1, day.day)
    except ValueError:
        return date(y, m + 1, 28)


# ── 1. the clock ───────────────────────────────────────────────────────────
def clock(sources, reg, today):
    """One row for each check under the clock: the last check of every data source and the last reading of every license of the register.
    {"what": "source" or "licence", "id", "name", "date", "due", "left": days until it runs out (negative: run out), "state"}.
    state: "none" (no date on record), "out" (run out), "soon" (runs out within WARN_DAYS), "ok"."""
    rows = []
    items = [("source", sid, s.get("name"), (s.get("verified") or {}).get("date")) for sid, s in data_sources(sources).items()]
    items += [("licence", lid, r.get("name"), r.get("read")) for lid, r in ((reg or {}).get("licences") or {}).items() if isinstance(r, dict)]
    for what, i, name, d in items:
        day = _day(d)
        if not day:
            rows.append({"what": what, "id": i, "name": name, "date": d or None, "due": None, "left": None, "state": "none"})
            continue
        due = runs_out(day)
        left = (due - today).days
        rows.append({"what": what, "id": i, "name": name, "date": d, "due": due.isoformat(), "left": left,
                     "state": "out" if left < 0 else "soon" if left <= WARN_DAYS else "ok"})
    return rows


def clock_problems(sources, reg, today):
    """What the clock finds: a list of (severity, file, id, message). An error stops the build (contract.py)."""
    out, src = [], data_sources(sources)
    for r in clock(sources, reg, today):
        f = "sources.json" if r["what"] == "source" else "licences.json"
        again = (f"read its terms again and record the check: python source_terms.py --renew {r['id']} --found verified|stated|unclear" if r["what"] == "source"
                 else f"read its text again and record it: python source_terms.py --read {r['id']}")
        if r["state"] == "none":
            if r["what"] == "source":   # a license with no date is reported by governance.licence_problems
                out.append(("error", f, r["id"], "has no check of its link and terms on record (\"verified\": date and status): " + again))
            continue
        if _day(r["date"]) > today:
            out.append(("error", f, r["id"], f"its check is dated {r['date']}, which is in the future"))
        elif r["state"] == "out":
            what = "its link and terms were last checked" if r["what"] == "source" else "its text was last read"
            out.append(("error", f, r["id"], f"{what} on {r['date']}, more than {MONTHS} months ago: {again}"))
        elif r["state"] == "soon":
            out.append(("warn", f, r["id"], f"its check of {r['date']} runs out on {r['due']} ({r['left']} days): {again}"))
    for sid, s in src.items():
        v = s.get("verified") or {}
        if not v.get("date"):
            continue
        if v.get("status") not in STATUSES:
            out.append(("error", "sources.json", sid, f"the check's status '{v.get('status')}' is not one of {STATUSES}"))
        elif v["date"] >= READ_FROM and v["status"] not in READINGS.values() and v["status"] != "unreachable":
            out.append(("error", "sources.json", sid, f"its check of {v['date']} says '{v['status']}': from {READ_FROM} a check records what the reading of "
                        f"the terms found ({', '.join(READINGS.values())}), not only that the link answers"))
    return out


# ── 2. the watch ───────────────────────────────────────────────────────────
def address(url):
    """The address a program asks for: the part after "#" names a place inside the page."""
    return str(url or "").split("#", 1)[0].strip()


def pages(sources, reg):
    """{address: [who names it]}: the address of the license or terms of every data source that is not FPR's own ("licence_url"), and the address
    of the official text of every license of the register. A license of the register is named "licence:<id>"."""
    out = {}
    for sid, s in data_sources(sources).items():
        u = address(s.get("licence_url"))
        if s.get("licence_class") != OWN and u.startswith(HTTP):
            out.setdefault(u, []).append(sid)
    for lid, r in ((reg or {}).get("licences") or {}).items():
        u = address(r.get("url") if isinstance(r, dict) else "")
        if u.startswith(HTTP):
            out.setdefault(u, []).append("licence:" + lid)
    return out


def no_page(sources):
    """The data sources, not FPR's own, with no address for their license or terms: nothing to watch (their publishers state no license)."""
    return [sid for sid, s in data_sources(sources).items() if s.get("licence_class") != OWN and not address(s.get("licence_url")).startswith(HTTP)]


def page_problems(sources, reg, ref):
    """What the register of terms pages lacks: a list of (id, message). Every address of `pages` has a record, either the mark of what the page
    said on a day or the reason it cannot be compared; no record is left without a source."""
    out, want, have = [], pages(sources, reg), (ref or {}).get("pages")
    if not isinstance(have, dict):
        return [("pages", "terms_pages.json needs \"pages\": one record for each address")]
    for u, ids in want.items():
        r = have.get(u)
        if not isinstance(r, dict):
            out.append((u, f"the terms page of {', '.join(ids)} has no reference: python source_terms.py --record"))
            continue
        if not _day(r.get("taken")):
            out.append((u, "needs 'taken': the day the reference was taken (YYYY-MM-DD)"))
        if r.get("watch") is False:
            if not (isinstance(r.get("why"), str) and r["why"].strip()):
                out.append((u, "is not compared and gives no reason ('why')"))
        elif r.get("kind") not in ("text", "file") or not (isinstance(r.get("mark"), str) and r["mark"]) or not isinstance(r.get("size"), int):
            out.append((u, "needs 'kind' (text or file), 'mark' and 'size', or \"watch\": false with the reason"))
    for u in have:
        if u not in want:
            out.append((u, "has a reference and no data source or license names this address: remove the record"))
    return out


def readable(markup):
    """The words a person reads on a page: scripts, styles and tags out, entities resolved, runs of blank space as one space."""
    t = re.sub(r"(?is)<(script|style|noscript|template|svg|head)\b.*?</\1\s*>", " ", markup)
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"(?s)<[^>]*>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def mark_of(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class PageError(Exception):
    pass


def look(http, url):
    """What a terms page says now: (kind, mark, size). A page of text ("text"): the mark of its readable words and how many characters they are.
    Any other file, such as a PDF ("file"): its size in bytes, which is its mark; the file is not downloaded."""
    r = http.request("GET", url, stream=True, headers={"Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.8"})
    try:
        if r.status_code != 200:
            raise PageError(f"HTTP {r.status_code}")
        ctype = r.headers.get("Content-Type", "").lower()
        if any(k in ctype for k in ("html", "text/plain", "xml")) or not ctype:
            raw = b""
            for chunk in r.iter_content(65536):
                raw += chunk
                if len(raw) > MAX_BYTES:
                    break
            text = readable(raw.decode(getattr(r, "encoding", None) or "utf-8", "replace"))
            if len(text) < MIN_CHARS:
                raise PageError(f"too little text ({len(text)} characters): a script draws the page, or the server sent a notice in its place")
            return "text", mark_of(text), len(text)
        size = r.headers.get("Content-Length", "")
        if not size.isdigit():
            raise PageError(f"a file ({ctype.split(';')[0]}) whose size the server does not give")
        return "file", size + " bytes", int(size)
    finally:
        r.close()


def watch(want, have, http, state, today, budget_s=BUDGET_S, now=time.monotonic):
    """Reads every watched page and compares it with its reference. `want`: pages(); `have`: the records of terms_pages.json; `state`: what the
    last runs kept, {address: {"checked", "failing_since", "seen"}}, changed in place. The pages checked longest ago are read first, and the run
    stops after `budget_s` seconds: the rest wait for the next run. Returns {"changed", "failed", "same", "left", "unwatched", "missing"}.
    A changed page stays in the result every day until its reference is taken again; "new" is true the first day its new text is seen."""
    res = {"changed": [], "failed": [], "same": 0, "left": 0, "unwatched": 0, "missing": 0}
    for u in [k for k in state if k not in want]:
        del state[u]
    todo = []
    for u, ids in want.items():
        r = have.get(u)
        if not isinstance(r, dict):
            res["missing"] += 1
        elif r.get("watch") is False:
            res["unwatched"] += 1
        else:
            todo.append(u)
    todo.sort(key=lambda u: (state.get(u, {}).get("checked") or "", u))
    start, day = now(), today.isoformat()
    for k, u in enumerate(todo):
        if now() - start > budget_s:
            res["left"] = len(todo) - k
            break
        e, r = state.setdefault(u, {}), have[u]
        try:
            kind, mark, size = look(http, u)
        except Exception as x:   # a server down, a refusal, a timeout: tried again the next run
            since = e.get("failing_since") or day
            e["failing_since"] = since
            res["failed"].append({"address": u, "ids": want[u], "error": (str(x) or type(x).__name__)[:160], "since": since, "new": since == day})
            continue
        e.pop("failing_since", None)
        e["checked"] = day
        if (kind, mark) == (r.get("kind"), r.get("mark")):
            e.pop("seen", None)
            res["same"] += 1
            continue
        res["changed"].append({"address": u, "ids": want[u], "taken": r.get("taken"), "was": f"{r.get('mark')} ({r.get('size')})", "now": f"{mark} ({size})",
                               "new": e.get("seen") != mark})
        e["seen"] = mark
    return res


def why_not(error):
    """Why a program cannot compare a page, from the error of reading it; None for an error that may pass (a server down, a timeout)."""
    e = str(error)
    m = re.match(r"HTTP (\d+)", e)
    if m and m.group(1) in ("401", "403"):
        return f"The server refuses programs (HTTP {m.group(1)}): a person reads this page."
    if m and m.group(1) in ("404", "410"):
        return f"The address answered HTTP {m.group(1)} when its reference was to be taken: the page has moved or is gone."
    if e.startswith("too little text"):
        return "A program reads too little text here to compare: a script draws the page."
    if "whose size the server does not give" in e:
        return "A file whose size the server does not give: a program cannot tell a new copy without downloading it."
    if "SSLError" in e or "CERTIFICATE" in e.upper():
        return "A program cannot verify the server's certificate."
    return None


def take(http, url, today, pause=2.0):
    """The record of a page's reference. The page is read twice: when the two readings differ, its text changes between visits and a program
    cannot compare it, which the record then says. So does a page that refuses programs or that a script draws (why_not)."""
    try:
        kind, mark, size = look(http, url)
    except Exception as x:
        why = why_not(x)
        if not why:
            raise
        return {"taken": today.isoformat(), "watch": False, "why": why}
    if kind == "text":
        time.sleep(pause)
        if look(http, url)[1] != mark:
            return {"taken": today.isoformat(), "watch": False, "why": "The page's text changes between two readings, so a program cannot compare it."}
    return {"taken": today.isoformat(), "kind": kind, "mark": mark, "size": size}


# ── 3. a new year of data ──────────────────────────────────────────────────
def moved(old, new):
    """The files whose last year moved forward: {file: (was, now)}. `old`, `new`: datasets.json before and after. A new file has not moved."""
    was = {r.get("file"): (r.get("time") or {}).get("last") for r in old.get("datasets", [])}
    out = {}
    for r in new.get("datasets", []):
        a, b = was.get(r.get("file")), (r.get("time") or {}).get("last")
        if isinstance(a, int) and isinstance(b, int) and b > a:
            out[r["file"]] = (a, b)
    return out


def vintage_problems(old, new, sources, today):
    """A list of (file, message): a file's last year moved, and none of its sources has a reading of its terms from the last VINTAGE_DAYS days.
    FPR's own sources do not count; a file that has no other source needs nothing."""
    alias, src, out = sources.get("_aliases") or {}, data_sources(sources), []
    files = {r.get("file"): r for r in new.get("datasets", [])}
    since = (today - timedelta(days=VINTAGE_DAYS)).isoformat()
    for f, (a, b) in moved(old, new).items():
        ids = []
        for sid in files[f].get("sources", []):
            k = sid if sid in src else alias.get(sid)
            if k in src and src[k].get("licence_class") != OWN and k not in ids:
                ids.append(k)
        if not ids:
            continue
        fresh = [k for k in ids if ((src[k].get("verified") or {}).get("date") or "") >= since and (src[k].get("verified") or {}).get("status") in READINGS.values()]
        if not fresh:
            last = ", ".join(f"{k} ({(src[k].get('verified') or {}).get('date') or 'no check'})" for k in ids)
            out.append((f, f"now reaches {b} (was {a}): a new year of data. Read again the terms of the source that brought it and record the check "
                           f"(python source_terms.py --renew ID --found verified|stated|unclear). Last checks: {last}"))
    return out


def at_ref(path, ref, root=ROOT):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, cwd=root)
    if r.returncode != 0:
        raise SystemExit(f"cannot read {path} at {ref}: {r.stderr.decode('utf-8', 'replace').strip()[:200]} (fetch it first: git fetch origin main)")
    return json.loads(r.stdout.decode("utf-8"))


# ── the daily report (freshness.py) ────────────────────────────────────────
def _names(ids, sources, reg):
    lic = (reg or {}).get("licences") or {}
    return "; ".join((lic.get(i[8:], {}).get("name") or i[8:]) + " (license)" if i.startswith("licence:") else f"{(sources.get(i) or {}).get('name') or i} (`{i}`)" for i in ids)


def report(res, rows, sources, reg):
    """The "Source terms" part of the issue "Data freshness": the pages that changed, the pages that could not be read, and the checks that
    have run out or run out soon. `res`: the result of watch(); `rows`: clock()."""
    L = ["## Source terms", ""]
    if res["changed"]:
        L += ["### Terms pages that changed: read them again", "", "| Page | Named by | Reference taken | Was | Now |", "|---|---|---|---|---|"]
        L += [f"| {c['address']} | {_names(c['ids'], sources, reg)} | {c['taken']} | {c['was']} | {c['now']} |" for c in res["changed"]]
        L += ["", "After reading a page, record it: `python source_terms.py --renew ID --found verified|stated|unclear` for a source, "
              "`python source_terms.py --read LICENCE` for a license of the register. A page stays in this list until then.", ""]
    if res["failed"]:
        L += ["### Terms pages that could not be read (tried again next time)", ""]
        L += [f"- {f['address']} ({_names(f['ids'], sources, reg)}), failing since {f['since']}: {f['error']}" for f in res["failed"]] + [""]
    due = sorted((r for r in rows if r["state"] in ("out", "soon", "none")), key=lambda r: (r["due"] or "", r["id"]))
    if due:
        L += [f"### Checks that have run out or run out within {WARN_DAYS} days", ""]
        for r in due:
            what = "license" if r["what"] == "licence" else "source"
            when = "no check on record" if r["state"] == "none" else f"checked {r['date']}, " + (f"**ran out on {r['due']}**: the build fails" if r["state"] == "out" else f"runs out on {r['due']}")
            L.append(f"- {r['name']} (`{r['id']}`, {what}): {when}")
        L.append("")
    L += [f"Terms pages: {res['same']} unchanged, {len(res['changed'])} changed, {len(res['failed'])} could not be read, {res['left']} left for the next run, "
          f"{res['unwatched']} not compared by a program (the reasons are in `dictionary_src/terms_pages.json`)"
          + (f", {res['missing']} with no reference" if res["missing"] else "") + ".", ""]
    return "\n".join(L)


def daily(http, state, today, root=ROOT, budget_s=BUDGET_S):
    """The run freshness.py makes each morning. `state`: the "_terms" part of the answers it keeps, changed in place. Returns (markdown, how many
    things are new today and deserve a notice): a page whose new text is seen for the first time, a page that starts failing, a check that
    enters the list of those that run out."""
    sources, reg = _load(root / "dictionary_src" / "sources.json"), _load(root / "dictionary_src" / "licences.json")
    have = _load(root / "dictionary_src" / "terms_pages.json").get("pages") or {}
    res = watch(pages(sources, reg), have, http, state.setdefault("pages", {}), today, budget_s)
    rows = clock(sources, reg, today)
    due = sorted(f"{r['what']}:{r['id']}" for r in rows if r["state"] != "ok")
    news = sum(1 for c in res["changed"] if c["new"]) + sum(1 for f in res["failed"] if f["new"]) + len(set(due) - set(state.get("due") or []))
    state["due"] = due
    return report(res, rows, sources, reg), news, res


# ── by hand ────────────────────────────────────────────────────────────────
def _http():
    import freshness
    return freshness.Http(tries=2, wait=(3,), timeout=25)


def _today():
    return date.fromisoformat(os.environ["FRESHNESS_TODAY"]) if os.environ.get("FRESHNESS_TODAY") else date.today()


def record(urls, today, http, root=ROOT, log=print):
    """Takes the reference of the addresses named, or of every address that has none. A record that is not wanted any more is removed."""
    sources, reg = _load(root / "dictionary_src" / "sources.json"), _load(root / "dictionary_src" / "licences.json")
    p = root / "dictionary_src" / "terms_pages.json"
    ref = _load(p) if p.exists() else {"_about": ABOUT, "pages": {}}
    want, have = pages(sources, reg), ref.setdefault("pages", {})
    for u in urls:
        if u not in want:
            raise SystemExit(f"{u} is not the address of the license or terms of a data source or of a license of the register")
    bad = 0
    for u in (urls or [u for u in want if u not in have]):
        try:
            new = take(http, u, today)
            if new.get("watch") is False and (have.get(u) or {}).get("note") == BY_THE_CHECK:
                # this computer is refused and the daily check is not: its reference stays, and the daily report keeps the page listed if it changed
                log(f"  {u}: this computer cannot read it ({new['why']}) Its reference, the daily check's own reading, stays as it was. "
                    "If the daily report lists the page as changed, read it in a browser and copy the mark: python source_terms.py --accept ADDRESS MARK SIZE")
                continue
            have[u] = new
            log(f"  {u}: " + ("not compared: " + have[u]["why"] if have[u].get("watch") is False else f"{have[u]['kind']}, {have[u]['mark']}, {have[u]['size']}"))
        except Exception as x:
            bad += 1
            log(f"  {u}: could not be read ({str(x)[:120] or type(x).__name__}); " + ("its record stays as it was" if u in have else "try again later"))
    ref["pages"] = {u: have[u] for u in sorted(have) if u in want}
    _save(p, ref)
    return bad


ABOUT = ("What the page of each license or set of terms said on the day its reference was taken (source_terms.py; docs/governance.md, rule 4.1). "
         "One record for each address that a data source ('licence_url' in sources.json) or a license of licences.json names. kind 'text': 'mark' is a "
         "short SHA-256 of the page's readable words and 'size' their length in characters. kind 'file' (a PDF): 'mark' and 'size' are its size in "
         "bytes. 'watch': false with 'why': a program cannot compare the page. freshness.py reads every page each morning and reports a page whose "
         "mark differs: a person then reads it and takes the reference again (--renew, --read).")


BY_THE_CHECK = "The reference is the daily check's own reading: this server refuses programs on other computers."


def accept(url, mark, size, today, root=ROOT, log=print):
    """The reference of a page that this computer cannot read (its server refuses it) and the daily check can: the mark and the size the daily
    report gives for it under "Now", copied after a person read the page in a browser."""
    sources, reg = _load(root / "dictionary_src" / "sources.json"), _load(root / "dictionary_src" / "licences.json")
    if url not in pages(sources, reg):
        raise SystemExit(f"{url} is not the address of the license or terms of a data source or of a license of the register")
    if not str(size).isdigit() or not mark:
        raise SystemExit("give the mark and the size as the daily report prints them under \"Now\": MARK (SIZE)")
    p = root / "dictionary_src" / "terms_pages.json"
    ref = _load(p)
    ref["pages"][url] = {"taken": today.isoformat(), "kind": "file" if mark.endswith(" bytes") else "text", "mark": mark, "size": int(size), "note": BY_THE_CHECK}
    ref["pages"] = {u: ref["pages"][u] for u in sorted(ref["pages"])}
    _save(p, ref)
    log(f"  {url}: {mark}, {size}")
    return 0


def renew(ids, found, today, http, root=ROOT, log=print):
    """After a person read the terms of the sources named: the check gets today's date and what the reading found, and the reference of each
    source's terms page is taken again."""
    if found not in READINGS:
        raise SystemExit(f"--found says what the reading found: one of {', '.join(READINGS)}")
    p = root / "dictionary_src" / "sources.json"
    sources = _load(p)
    src = data_sources(sources)
    for sid in ids:
        if sid not in src:
            raise SystemExit(f"{sid} is not a data source of sources.json")
    urls = []
    for sid in ids:
        sources[sid]["verified"] = {"date": today.isoformat(), "status": READINGS[found]}
        u = address(src[sid].get("licence_url"))
        if src[sid].get("licence_class") != OWN and u.startswith(HTTP) and u not in urls:
            urls.append(u)
        log(f"  {sid}: checked {today.isoformat()}, {READINGS[found]}")
    _save(p, sources)
    return record(urls, today, http, root, log) if urls else 0


def read_again(lids, today, http, root=ROOT, log=print):
    """After a person read the official text of the licenses named again: 'read' gets today's date and the reference is taken again."""
    p = root / "dictionary_src" / "licences.json"
    reg = _load(p)
    lic = reg.get("licences") or {}
    for lid in lids:
        if lid not in lic:
            raise SystemExit(f"{lid} is not a license of licences.json")
    for lid in lids:
        lic[lid]["read"] = today.isoformat()
        log(f"  {lid}: read {today.isoformat()}")
    _save(p, reg)
    urls = [u for u in dict.fromkeys(address(lic[lid].get("url")) for lid in lids) if u.startswith(HTTP)]
    return record(urls, today, http, root, log) if urls else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    today = _today()
    rest = lambda flag: [a for a in argv[argv.index(flag) + 1:] if not a.startswith("--")]   # noqa: E731
    if "--vintage" in argv:
        ref = (rest("--vintage") or ["origin/main"])[0]
        new, sources = _load(SRC / "datasets.json"), _load(SRC / "sources.json")
        old = at_ref("dictionary_src/datasets.json", ref)
        bad = vintage_problems(old, new, sources, today)
        for f, msg in bad:
            print(f"  {f}: {msg}")
        print(f"new years of data since {ref}: {len(moved(old, new))} files moved, {len(bad)} without a check of a source's terms in the last {VINTAGE_DAYS} days")
        return 1 if bad else 0
    if "--renew" in argv:
        ids = [a for a in rest("--renew") if a not in READINGS]
        found = argv[argv.index("--found") + 1] if "--found" in argv and argv.index("--found") + 1 < len(argv) else None
        return 1 if renew(ids, found, today, _http()) else 0
    if "--read" in argv:
        return 1 if read_again(rest("--read"), today, _http()) else 0
    if "--record" in argv:
        return 1 if record(rest("--record"), today, _http()) else 0
    if "--accept" in argv:
        a = argv[argv.index("--accept") + 1:argv.index("--accept") + 4]
        if len(a) != 3:
            raise SystemExit("--accept ADDRESS MARK SIZE")
        return accept(a[0], a[1], a[2], today)
    sources, reg = _load(SRC / "sources.json"), _load(SRC / "licences.json")
    if "--marks" in argv:   # what every page says now, whatever its record: to see what a given computer is served
        http, out = _http(), {}
        for u in pages(sources, reg):
            try:
                out[u] = dict(zip(("kind", "mark", "size"), look(http, u)))
            except Exception as x:
                out[u] = {"error": (str(x) or type(x).__name__)[:160]}
        print(json.dumps(out, indent=1))
        return 0
    if "--watch" in argv:
        md, _, res = daily(_http(), {}, today)
        print(md)
        return 1 if res["changed"] else 0
    rows = clock(sources, reg, today)
    for sev, f, i, msg in clock_problems(sources, reg, today):
        print(f"  {sev.upper():5s} {f}:{i}  {msg}")
    n = {s: sum(1 for r in rows if r["state"] == s) for s in ("ok", "soon", "out", "none")}
    first = min((r["due"] for r in rows if r["due"]), default=None)
    pg = page_problems(sources, reg, _load(PAGES) if PAGES.exists() else {})
    for u, msg in pg:
        print(f"  ERROR terms_pages.json:{u}  {msg}")
    print(f"clock on source terms ({MONTHS} months), {today.isoformat()}: {n['ok']} checks in date, {n['soon']} run out within {WARN_DAYS} days, {n['out']} run out, "
          f"{n['none']} with no date; the first runs out on {first}; {len(pages(sources, reg))} terms pages on watch, {len(pg)} problems")
    return 1 if n["out"] or n["none"] or pg else 0


if __name__ == "__main__":
    sys.exit(main())
