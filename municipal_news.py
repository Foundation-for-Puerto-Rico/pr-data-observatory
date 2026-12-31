"""Municipal news pilot, December 1 to 31, 2026 (docs/municipal-news-pilot.md).

Reads a frozen copy of the archive of the "Data Observatory Municipal News" project and writes one public file for the map's
Place panel and the area profile, plus the reports a reviewer needs. It collects nothing: no scan, no web request, no AI call.

    python municipal_news.py --freeze "<path to the news project>"   copy the December inputs into news_src/pilot-2026-12/source (once)
    python municipal_news.py                                          build site/data/municipal_news_pilot.json and the reports
    python municipal_news.py --check                                  the published file is what the frozen inputs give; writes nothing
    python municipal_news.py --batches 6                              write the review inputs for the AI pass (news_src/.../work/)
    python municipal_news.py --merge-review                           check the review answers and write ai/review.json and ai/text.json
    python municipal_news.py --overview-inputs 6                      write the overview inputs (after a build)
    python municipal_news.py --merge-overviews                        check the overviews and write ai/overviews.json; then build again

What is what:

- A *record* is one line of the archive. A *story* is one id (the collector's hash of the headline's words); the newest record of an id is kept.
- An *association* is one story with one municipio. A story can have several.
- A *source article* is one link: the story's own and each "also reported by" link.
- *Eligible* means shown: the collector surfaced it (place match of 0.6 or more), today's rules do not exclude it, a review decision says the
  story occurred in or affects the municipio, and it was published inside the window, by the date in Puerto Rico.
- Everything else is counted, with its reason, and stays out of site/: news_src/pilot-2026-12/reports/.

The match is rule-based and the review decisions and translations are AI-assisted (news_src/pilot-2026-12/ai/). Neither confirms the reporting.
"""
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PILOT = ROOT / "news_src" / "pilot-2026-12"
SRC = PILOT / "source"
OUT = ROOT / "site" / "data" / "municipal_news_pilot.json"
SCHEMA = 1
START, END = date(2026, 12, 1), date(2026, 12, 31)   # extended on 2026-12-23 (scans of December 22 and 23) and on 2026-12-31 (scans of December 24 to 31)
PR = timezone(timedelta(hours=-4))   # America/Puerto_Rico: Atlantic Standard Time all year, no daylight saving time
SURFACE = 0.6                        # the collector's own line (config/rules.json, thresholds.surface)
RELATIONS = ("occurred_here", "affects", "mentions", "false_match", "unresolved")
SHOWN = ("occurred_here", "affects")
# The Observatory themes a story must tie to (ai/relevance.json). They follow the Observatory's own data domains, so a story
# shown here is about something the map or the data already hold. The collector's own topic tags are word rules and are not used.
TOPICS = ["utilities", "mobility", "infrastructure", "environment", "hazards", "economy", "visitor_economy", "housing", "health", "education", "public_money"]
SIGNALS = ["scheduled_event", "hazard", "opening_closing", "investment_jobs", "utility_outage", "public_funds", "road_closure", "municipal_announcement"]
PRESETS = {"all": None, "last14": 14, "last7": 7}


def load(path, default=None):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def dump(obj, compact=False):
    return json.dumps(obj, ensure_ascii=False, indent=None if compact else 1, separators=(",", ":") if compact else None) + "\n"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()   # the same on a checkout that turns line ends into CRLF


def norm(s):
    """Lowercase, no accents: the form the collector's rules are written for."""
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def local_day(iso):
    """The publication date in Puerto Rico, from the collector's UTC timestamp."""
    return datetime.fromisoformat(iso).astimezone(PR).date()


def safe_url(u):
    """An http(s) link, or None. Anything else (javascript:, data:, a bare word) is never published."""
    return u if isinstance(u, str) and re.match(r"https?://[^\s<>\"']+$", u) else None


def route(u):
    return "google_news_redirect" if "news.google.com/" in u else "publisher"


# ── freeze ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def freeze(project):
    """Copy the December inputs, unchanged, and record what was copied and when. The news project is only read."""
    project = Path(project)
    if SRC.exists():
        raise SystemExit(f"municipal_news: {SRC} exists; the snapshot is frozen. Delete the folder to take a new one.")
    files = [(p, Path("archive") / p.name) for p in sorted((project / "data" / "archive" / "2026").glob("2026-12-*.json"))]
    files += [(project / "runs" / "range-2026-12-01_to_2026-12-21" / "run.json", Path("range_run") / "run.json"),
              (project / "briefs" / "2026-12-01_to_2026-12-21-all-of-puerto-rico.md", Path("brief") / "2026-12-01_to_2026-12-21-all-of-puerto-rico.md"),
              (project / "config" / "rules.json", Path("config") / "rules.json")]
    listed = []
    for src, rel in files:
        dst = SRC / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        listed.append({"file": rel.as_posix(), "bytes": dst.stat().st_size, "sha256": sha(dst),
                       "modified": datetime.fromtimestamp(src.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")})
    rng = load(project / "runs" / "range-2026-12-01_to_2026-12-21" / "stories.json")
    snap = {"captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "project": "Data Observatory Municipal News (FPR, working prototype)",
            "files": listed,
            "range_run_stories": {"surfaced": len(rng["surfaced"]), "review": len(rng["review"]),
                                  "note": "Counted from runs/range-2026-12-01_to_2026-12-21/stories.json, which is not copied: the archive holds the same records and later ones."}}
    (SRC / "SNAPSHOT.json").write_text(dump(snap), encoding="utf-8", newline="\n")
    print(f"froze {len(listed)} files into {SRC}")


# ── read ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def read_archive():
    """(stories by id, number of records, ids seen more than once). The newest record of an id wins; every day it was seen is kept."""
    by, records = {}, 0
    for p in sorted((SRC / "archive").glob("2026-12-*.json")):
        for s in load(p)["stories"]:
            records += 1
            seen = by[s["id"]]["archive_days"] if s["id"] in by else []
            by[s["id"]] = dict(s, archive_days=seen + [p.stem])
    return by, records, sorted(i for i, s in by.items() if len(s["archive_days"]) > 1)


QUIET = "no items in the window"   # the collector's note for an outlet search that worked and found nothing: not a failure


def feed(by):
    """(the public block, the manifest block). The collector's own files for the Observatory: data/latest.json, its last seven days grouped by
    municipio, and data/status.json, when each source last worked. latest.json holds the same records as the archive, so it is a check and
    not a second source: a story in it that the archive lacks stops the build. Its weather alerts expire within hours and are not copied on."""
    L, S = load(SRC / "feed" / "latest.json"), load(SRC / "feed" / "status.json")
    if not L or not S:
        return None, None
    items = {s["id"] for v in L["by_municipio"].values() for s in v["items"]}
    possible = {s["id"] for v in L["by_municipio"].values() for s in v.get("possible", [])}
    missing = sorted((items | possible) - set(by))
    if missing:
        raise SystemExit(f"municipal_news: feed/latest.json holds {len(missing)} stories the frozen archive lacks, such as {missing[0]}")
    src = [{"source": x["source"], "kind": x["kind"], "ok": bool(x["ok"]), "items": x["items"], "last_ok": x["last_ok"], "last_run": x["last_run"],
            "partial": bool(x["ok"] and x.get("error") and not x["error"].startswith(QUIET))} for x in S["sources"]]
    public = {"updated": S["updated"], "sources": [{k: x[k] for k in ("source", "kind", "ok", "partial", "last_ok")} for x in src if x["kind"] != "official_alert"]}
    man = {"latest": {"updated": L["updated"], "covers_days": L["covers_days"], "municipios": len(L["by_municipio"]), "surfaced_stories": len(items),
                      "possible_stories": len(possible), "all_in_archive": True, "weather_alerts_not_copied": len(L.get("weather_alerts", []))},
           "status": {"updated": S["updated"], "sources": src, "errors": {x["source"]: x["error"] for x in S["sources"] if x.get("error")}}}
    return public, man


def rules():
    R = load(SRC / "config" / "rules.json")
    grab = lambda d: {k: re.compile(v) for k, v in d.items() if not k.startswith("_")}
    return {"sports": re.compile(R["sports"]), "sports_outlets": re.compile(R.get("sports_outlets", "(?!)")), "hygiene": re.compile(R["hygiene"]),
            "sensitive": grab(R["sensitive"]), "on": R.get("exclude_sensitive", True), "sports_on": not R.get("surface_sports", False)}


def rule_exclusion(s, rx):
    """The reason today's rules of the news project leave a story out, or None. The same tests as muninews.py classify(), on the headline:
    older archive days were written under earlier rules."""
    text = norm(s["title"] + " . ")
    if rx["hygiene"].search(norm(s["title"])):
        return "junk"
    if rx["sports_on"] and (rx["sports"].search(text) or rx["sports_outlets"].search(norm(s.get("outlet", "")))):
        return "sports"
    sens = [k for k in ("crime", "death_or_injury") if rx["sensitive"][k].search(text)]
    if sens == ["death_or_injury"] and rx["sensitive"]["not_sensitive"].search(text):
        sens = []
    if rx["on"] and sens and not rx["sensitive"]["public_interest"].search(text):
        return "sensitive_" + sens[0]
    return None


def municipios():
    doc = load(ROOT / "site" / "data" / "geo" / "crosswalk.json")
    i, n = doc["fields"].index("id"), doc["fields"].index("name_es")
    out = {u[i]: u[n] for u in doc["units"]["municipio"]}
    if len(out) != 78:
        raise SystemExit(f"municipal_news: {len(out)} municipios in geo/crosswalk.json, not 78")
    return out


# ── build ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def classify(by, M, review, rx, themes):
    """Each story with its decision: ('eligible', None) or (bucket, reason); and each association's relation."""
    rows = []
    for sid_, s in sorted(by.items()):
        r = review.get(sid_, {})
        day = local_day(s["published"])
        bad_geo = [p["geoid"] for p in s["places"] if p["geoid"] not in M]
        if bad_geo:
            raise SystemExit(f"municipal_news: {sid_} names a municipio the Observatory does not have: {bad_geo}")
        if not safe_url(s["url"]):
            bucket, why = "excluded", "no_usable_link"
        elif not (START <= day <= END):
            bucket, why = "excluded", "outside_window"
        elif r.get("override") == "include":
            bucket, why = "eligible", None            # a person's explicit override of a rule exclusion (review.json; none in the pilot)
        elif rule_exclusion(s, rx):
            bucket, why = "excluded", rule_exclusion(s, rx)
        elif r.get("exclude"):
            bucket, why = "excluded", "review_" + r["exclude"]
        elif s["status"] != "surfaced":
            bucket, why = "review", "weak_place_match"
        else:
            bucket, why = "eligible", None
        assoc = []
        for p in s["places"]:
            rel = (r.get("places") or {}).get(p["geoid"], {})
            relation = rel.get("relation", "unresolved")
            if relation not in RELATIONS:
                raise SystemExit(f"municipal_news: {sid_} {p['geoid']}: unknown relation {relation!r}")
            shown = bucket == "eligible" and p["confidence"] >= SURFACE and relation in SHOWN
            assoc.append({"geoid": p["geoid"], "confidence": p["confidence"], "matched_in": p["matched_in"], "why": p["why"],
                          "barrio": p.get("barrio"), "relation": relation, "note": rel.get("note"), "shown": shown})
        if bucket == "eligible" and not any(a["shown"] for a in assoc):
            bucket, why = "review", "no_supported_municipio"   # every association is a mention, a false match or unresolved
        th = themes.get(sid_)
        if th and th.get("source_title") != s["title"]:
            th = None                                 # the headline changed since the decision: it is made again, not reused
        tied = [t for t in (th or {}).get("themes", []) if t in TOPICS]
        if th and [t for t in th.get("themes", []) if t not in TOPICS]:
            raise SystemExit(f"municipal_news: {sid_}: a theme the pilot does not have: {th['themes']}")
        if bucket == "eligible" and th is None:
            bucket, why = "review", "themes_not_reviewed"
        elif bucket == "eligible" and not tied:
            bucket, why = "excluded", "no_observatory_theme"   # an event, a personal story, a court case: nothing the map or the data hold
            for a in assoc:
                a["shown"] = False
        if bucket != "eligible":
            for a in assoc:
                a["shown"] = False
        rows.append({"s": s, "bucket": bucket, "why": why, "day": day.isoformat(), "assoc": assoc, "review": r, "themes": tied})
    return rows


# ── investment announcements ─────────────────────────────────────────────────────
INV = SRC / "investments"
INV_KINDS = ("private", "public_funds")


def investments(M, rx):
    """(the public block, counts). The candidate announcements of the news project's investment ledger (investments.py there), as its headlines
    state them. A record is shown when the review keeps it and today's rules for sensitive content pass it; records the review calls the same
    announcement are one row. The amount and the jobs are the headline's words: never summed, never a confirmed figure. None when not frozen."""
    snap = load(INV / "SNAPSHOT.json")
    if not snap:
        return None, None
    for f in snap["files"]:
        if sha(INV / f["file"]) != f["sha256"]:
            raise SystemExit(f"municipal_news: investments/{f['file']} is not the file that was frozen")
    led = load(INV / "ledger.json")["records"]
    rev = load(PILOT / "ai" / "investments_review.json", {"records": {}})["records"]
    by, why = {x["id"]: x for x in led}, Counter()
    lead = lambda i: rev[i].get("same_as") if rev[i].get("same_as") in by else i
    rows = {}
    for x in sorted(led, key=lambda x: (x["first_published"], x["id"])):
        r = rev.get(x["id"])
        if not r or r.get("source_title") != x["title"]:
            why["not_reviewed"] += 1
            continue
        if not r["keep"]:
            why[r["why"]] += 1
            continue
        ex = rule_exclusion({"title": x["title"], "outlet": x.get("outlet", "")}, rx)
        if ex:
            why[ex] += 1
            continue
        rows.setdefault(lead(x["id"]), []).append(x)
    out = []
    for i, group in rows.items():
        if i not in [x["id"] for x in group]:
            why["lead_record_left_out"] += len(group)
            continue
        x, r = by[i], rev[i]
        heads, seen = [], set()
        for g in group:
            for h in g["headlines"]:
                u = safe_url(h.get("url"))
                if u and (h["outlet"], h["title"]) not in seen:
                    seen.add((h["outlet"], h["title"]))
                    heads.append({"title": h["title"], "outlet": h["outlet"], "url": u, "route": route(u), "day": local_day(h["published"]).isoformat()})
        if not heads:
            why["no_link"] += len(group)
            continue
        heads.sort(key=lambda h: (h["day"], h["outlet"]))
        first = next((h for h in heads if h["title"] == x["title"]), heads[0])
        geoids = sorted({m["geoid"] for g in group for m in g["municipios"] if m["geoid"] in M})
        amounts = [a for a in dict.fromkeys(g["amount_text"] for g in group if g.get("amount_text"))]
        jobs = [j for j in dict.fromkeys(g["jobs"] for g in group if g.get("jobs"))]
        # the ledger's own check: the headlines of one announcement give amounts that differ (compared at three significant figures)
        differ = len({float(f"{v:.3g}") for g in group for v in (g.get("amounts_reported_usd") or [])}) > 1
        out.append({"id": i, "day": min(h["day"] for h in heads), "title": x["title"], "outlet": first["outlet"], "url": first["url"], "route": first["route"],
                    "amount_text": amounts, "jobs": jobs, "geoids": geoids, "kind": r.get("kind") or (x["kind"] if x["kind"] in INV_KINDS else "private"),
                    "outside": bool(r.get("outside") or any(g.get("other_places_named") for g in group)), "amounts_differ": differ,
                    "outlets": len({h["outlet"] for h in heads}), "also": list({h["outlet"]: h for h in reversed(heads) if h["outlet"] != first["outlet"]}.values())[::-1][:3], "status": "candidate"})
    out.sort(key=lambda a: (a["day"], a["id"]), reverse=True)
    counts = {"ledger_records": len(led), "announcements": len(out), "with_an_amount": sum(bool(a["amount_text"]) for a in out), "with_jobs": sum(bool(a["jobs"]) for a in out),
              "naming_a_municipio": sum(bool(a["geoids"]) for a in out), "municipios_named": len({g for a in out for g in a["geoids"]}),
              "records_merged_as_the_same_announcement": sum(len(g) - 1 for i, g in rows.items()), "left_out_by_reason": dict(sorted(why.items()))}
    days = [a["day"] for a in out]
    block = {"window": {"start": min(days), "end": max(days)}, "ledger_updated": snap["ledger_updated"], "evidence_level": "headline", "status": "candidate",
             "counts": {k: counts[k] for k in ("announcements", "with_an_amount", "with_jobs", "naming_a_municipio", "municipios_named")},
             "generation": {k: load(PILOT / "ai" / "investments_review.json")["generation"][k] for k in ("version", "model")}, "records": out}
    return block, dict(counts, sources=[{"file": "investments/" + f["file"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in snap["files"]], captured_at=snap["captured_at"])


def window_of(preset):
    n = PRESETS[preset]
    return (START if n is None else END - timedelta(days=n - 1)), END


def build(check=False):
    snap = load(SRC / "SNAPSHOT.json")
    if not snap and check:
        # The frozen inputs hold every collected headline, with the crime reports that are left out, so they are kept out of the public
        # repository (docs/municipal-news-pilot.md). Without them there is nothing to compare the published file with.
        print("municipal_news: the frozen inputs are not in this checkout; the published file was not checked against them")
        return None, None
    if not snap:
        raise SystemExit("municipal_news: no frozen snapshot; run --freeze first")
    for f in snap["files"]:
        if sha(SRC / f["file"]) != f["sha256"]:
            raise SystemExit(f"municipal_news: {f['file']} is not the file that was frozen")
    M = municipios()
    by, records, repeated = read_archive()
    review = load(PILOT / "ai" / "review.json", {"stories": {}})["stories"]
    text = load(PILOT / "ai" / "text.json", {"stories": {}})["stories"]
    over = load(PILOT / "ai" / "overviews.json", {"overviews": {}})
    themes = load(PILOT / "ai" / "relevance.json", {"stories": {}})["stories"]
    rows = classify(by, M, review, rules(), themes)
    inv, inv_counts = investments(M, rules())
    fd, fd_man = feed(by)
    stories, by_muni, dev = {}, {g: [] for g in M}, Counter()
    for r in rows:
        if r["bucket"] != "eligible":
            continue
        s, tx, rv = r["s"], text.get(r["s"]["id"], {}), r["review"]
        if tx.get("source_title") != s["title"]:
            tx = {}                               # the headline changed since it was translated: the page says the translation is missing
        lang = tx.get("lang")
        title = {"en": tx.get("title_en"), "es": tx.get("title_es")}
        if lang in ("en", "es"):
            title[lang] = s["title"]              # the original headline is never replaced by a translation
        also = [{"outlet": a["outlet"], "url": a["url"], "route": route(a["url"])} for a in s["also_reported_by"] if safe_url(a.get("url"))]
        loc = rv.get("location")
        if loc and not any(a["shown"] and a["geoid"] == loc["geoid"] for a in r["assoc"]):
            loc = None                            # a location is shown only inside a municipio the story is shown for
        stories[s["id"]] = {
            "title": s["title"], "lang": lang, "title_tr": title, "synopsis": {"en": tx.get("synopsis_en"), "es": tx.get("synopsis_es")},
            "outlet": s["outlet"], "published": s["published"], "day": r["day"], "collected": s["first_seen"],
            "url": s["url"], "route": route(s["url"]), "resolved_url": None, "also": also,
            "topics": r["themes"], "signals": [t for t in s["signals"] if t in SIGNALS],
            "evidence": "headline", "excerpt": None, "event_date": None,
            "location": {"name": loc["name"], "kind": loc["kind"], "geoid": loc["geoid"]} if loc else None,
            "development": rv.get("development"), "stage": rv.get("stage")}
        if rv.get("development"):
            dev[rv["development"]] += 1
        for a in r["assoc"]:
            if a["shown"]:
                by_muni[a["geoid"]].append({"id": s["id"], "relation": a["relation"], "confidence": a["confidence"], "matched_in": a["matched_in"], "why": a["why"]})
    for g in by_muni:
        by_muni[g].sort(key=lambda a: (stories[a["id"]]["published"], a["id"]), reverse=True)
    # overviews: kept only when every citation is an eligible story of that municipio inside the preset's window
    overviews, dropped_over = {}, []
    for g, per in sorted(over.get("overviews", {}).items()):
        ids = {a["id"] for a in by_muni.get(g, [])}
        for preset, o in sorted(per.items()):
            a, b = window_of(preset)
            inside = sorted(i for i in ids if a.isoformat() <= stories[i]["day"] <= b.isoformat())
            cited = {c for lang in ("en", "es") for part in (o[lang]["sentences"] + o[lang].get("highlights", [])) for c in part["cite"]}
            parity = [sorted(p["cite"]) for p in o["en"]["sentences"]] == [sorted(p["cite"]) for p in o["es"]["sentences"]]
            if cited <= set(inside) and cited and parity and sorted(o.get("evidence", [])) == inside:
                overviews.setdefault(g, {})[preset] = o
            else:
                dropped_over.append(f"{g}/{preset}")
    n_assoc = sum(len(v) for v in by_muni.values())
    counts = {
        "archive_records": records, "stories": len(by), "records_merged_as_duplicates": records - len(by), "stories_seen_on_more_than_one_day": len(repeated),
        "eligible_stories": len(stories), "eligible_associations": n_assoc,
        "eligible_source_articles": sum(1 + len(s["also"]) for s in stories.values()),
        "municipios_with_eligible_stories": sum(1 for v in by_muni.values() if v),
        "review_stories": sum(r["bucket"] == "review" for r in rows), "excluded_stories": sum(r["bucket"] == "excluded" for r in rows),
        "review_by_reason": dict(sorted(Counter(r["why"] for r in rows if r["bucket"] == "review").items())),
        "excluded_by_reason": dict(sorted(Counter(r["why"] for r in rows if r["bucket"] == "excluded").items())),
        "associations_not_shown_by_relation": dict(sorted(Counter(a["relation"] for r in rows if r["bucket"] == "eligible" for a in r["assoc"] if not a["shown"]).items())),
        "developments_with_several_stories": sum(1 for n in dev.values() if n > 1),
        "overviews": sum(len(v) for v in overviews.values()), "overviews_dropped_as_stale": len(dropped_over)}
    newest = max(f["modified"] for f in snap["files"] if f["file"].startswith("archive/"))   # the last time the collector wrote the archive: the collection cutoff
    manifest = {
        "schema": SCHEMA, "pilot": "2026-12", "label": {"en": "December 2026 pilot", "es": "Piloto de diciembre de 2026"},
        "window": {"start": START.isoformat(), "end": END.isoformat(), "timezone": "America/Puerto_Rico"},
        "collected_through": newest, "newest_publication": max(s["published"] for s in by.values()), "captured_at": snap["captured_at"], "evidence_level": "headline",
        "sources": [{"file": f["file"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in snap["files"]],
        "range_run": dict(load(SRC / "range_run" / "run.json")["funnel"], run_at=load(SRC / "range_run" / "run.json")["run_at"], stories_file=snap["range_run_stories"]),
        "counts": counts,
        "generation": dict(over.get("generation") or {}, review=load(PILOT / "ai" / "review.json", {}).get("generation"), text=load(PILOT / "ai" / "text.json", {}).get("generation"))}
    public = {"schema": SCHEMA, "pilot": manifest["pilot"], "label": manifest["label"], "window": manifest["window"], "collected_through": newest,
              "evidence_level": "headline", "geoids": sorted(M), "topics": TOPICS, "signals": SIGNALS, "presets": {k: [d.isoformat() for d in window_of(k)] for k in PRESETS},
              "counts": {k: counts[k] for k in ("eligible_stories", "eligible_associations", "eligible_source_articles", "municipios_with_eligible_stories")},
              "generation": {"version": (over.get("generation") or {}).get("version"), "model": (over.get("generation") or {}).get("model")},
              "stories": stories, "by_municipio": by_muni, "overviews": overviews}
    if fd:
        public["source_status"] = fd
        manifest["feed"] = fd_man
    if inv:
        public["investments"] = inv
        manifest["investments"] = inv_counts
    was = load(OUT, {})
    head = {k: was[k] for k in ("built", "source_ids") if k in was}   # the header that header.py stamps on every data file: kept, and not compared
    public = {**head, **public}
    out = dump(public, compact=True)
    if check:
        if not OUT.exists() or was != public:
            raise SystemExit("municipal_news: site/data/municipal_news_pilot.json is not what the frozen inputs give; run python municipal_news.py")
        print("municipal_news_pilot.json is current")
        return manifest, rows
    OUT.write_text(out, encoding="utf-8", newline="\n")
    (PILOT / "manifest.json").write_text(dump(manifest), encoding="utf-8", newline="\n")
    reports(rows, M, manifest, dropped_over)
    print(f"wrote {OUT.name}: {len(stories)} eligible stories, {n_assoc} associations in {counts['municipios_with_eligible_stories']} municipios; "
          f"{counts['review_stories']} for review, {counts['excluded_stories']} excluded; {counts['overviews']} overviews ({len(out) // 1024} KB)")
    return manifest, rows


def reports(rows, M, manifest, dropped_over):
    """What a reviewer reads. Not published: these files hold the records left out, including the ones excluded as sensitive."""
    rep = PILOT / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    out = [{"id": r["s"]["id"], "bucket": r["bucket"], "reason": r["why"], "title": r["s"]["title"], "outlet": r["s"]["outlet"], "day": r["day"],
            "collector_status": r["s"]["status"], "archive_days": r["s"]["archive_days"],
            "places": [{"geoid": a["geoid"], "name": M[a["geoid"]], "confidence": a["confidence"], "matched_in": a["matched_in"], "relation": a["relation"], "note": a["note"], "shown": a["shown"]} for a in r["assoc"]]}
           for r in rows]
    (rep / "decisions.json").write_text(dump(out), encoding="utf-8", newline="\n")
    c = manifest["counts"]
    L = ["# Municipal news pilot, December 1 to 31, 2026: review and exclusion report", "",
         f"Written by `municipal_news.py` from the snapshot frozen at {manifest['captured_at']}. Not published.", "",
         "| Count | Number |", "|---|---|"]
    L += [f"| {k.replace('_', ' ')} | {v} |" for k, v in c.items() if not isinstance(v, dict)]
    for k in ("excluded_by_reason", "review_by_reason", "associations_not_shown_by_relation"):
        L += ["", f"## {k.replace('_', ' ').capitalize()}", "", "| Reason | Number |", "|---|---|"] + [f"| {a} | {b} |" for a, b in c[k].items()]
    L += ["", "## Associations a review decision kept out of a municipio", "",
          "Stories that stay in the pilot for another municipio, or leave it, because the headline only mentions the place or the match is false.", "",
          "| Municipio | Relation | Headline | Note |", "|---|---|---|---|"]
    for r in rows:
        for a in r["assoc"]:
            if a["relation"] in ("mentions", "false_match") and r["s"]["status"] == "surfaced" and not (r["why"] or "").startswith("sensitive") and r["why"] not in ("sports", "junk"):
                L.append(f"| {M[a['geoid']]} | {a['relation']} | {r['s']['title'].replace('|', '/')} | {(a['note'] or '').replace('|', '/')} |")
    if dropped_over:
        L += ["", "## Overviews dropped", "", "Their citations are not the eligible stories of the municipio and window any more: " + ", ".join(dropped_over) + ". Generate them again."]
    (rep / "review-report.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


def batches(n):
    """The inputs of the AI review pass: the stories that pass the rules and that the collector surfaced, in n files."""
    M = municipios()
    by, _, _ = read_archive()
    rx = rules()
    todo = [{"id": s["id"], "title": s["title"], "outlet": s["outlet"], "day": local_day(s["published"]).isoformat(),
             "places": [{"geoid": p["geoid"], "name": M[p["geoid"]], "confidence": p["confidence"], "matched_in": p["matched_in"], "barrio": (p.get("barrio") or {}).get("name")} for p in s["places"]],
             "topics": s["topics"], "signals": s["signals"], "other_outlets": [a["outlet"] for a in s["also_reported_by"]]}
            for s in sorted(by.values(), key=lambda s: (min(p["geoid"] for p in s["places"]), s["published"]))
            if s["status"] == "surfaced" and START <= local_day(s["published"]) <= END and not rule_exclusion(s, rx) and safe_url(s["url"])]
    work = PILOT / "work"
    work.mkdir(parents=True, exist_ok=True)
    size = -(-len(todo) // n)
    for i in range(n):
        (work / f"review_in_{i + 1}.json").write_text(dump(todo[i * size:(i + 1) * size]), encoding="utf-8", newline="\n")
    print(f"{len(todo)} stories to review, in {n} files of up to {size}")


# ── the AI passes: merge their answers, after checking them ──────────────────────────────────────────────────────────
GEN = {"version": "2026-12-21.1", "date": "2026-12-21", "model": "Claude (claude-fable-5-2, a Claude Code session and its subagents)",
       "evidence": "headline, outlet and date only; no article was opened",
       "human_review": "none yet: the concept document's hand check of about 200 articles has not been done"}
EXCLUDES = ("sensitive", "sports", "not_news", "not_puerto_rico")
KINDS = ("barrio", "neighborhood", "sector", "landmark", "road", "facility")
STAGES = ("proposed", "announced", "underway", "completed", "resolved")


def merge_review():
    """work/review_out_*.json -> ai/review.json and ai/text.json. Stops on an answer that does not fit the prompt's schema."""
    work, stories, text, bad = PILOT / "work", {}, {}, []
    for f in sorted(work.glob("review_in_*.json")):
        n = f.stem.split("_")[-1]
        asked = load(f)
        got = [x for g in sorted(work.glob(f"review_out_{n}*.json")) for x in load(g)]
        by = {x["id"]: x for x in got}
        for a in asked:
            x = by.get(a["id"])
            if not x:
                bad.append(f"{a['id']}: no answer (file {n})")
                continue
            geos = {p["geoid"] for p in a["places"]}
            ok = (x.get("lang") in ("es", "en") and isinstance(x.get("title_tr"), str) and x["title_tr"].strip() and x.get("exclude") in (None,) + EXCLUDES
                  and set(x.get("places") or {}) == geos and all(v.get("relation") in RELATIONS for v in x["places"].values())
                  and x.get("stage") in (None,) + STAGES
                  and (x.get("location") is None or (x["location"].get("kind") in KINDS and x["location"].get("geoid") in geos and str(x["location"].get("name") or "").strip())))
            if not ok:
                bad.append(f"{a['id']}: answer does not fit the schema (file {n})")
                continue
            stories[a["id"]] = {"exclude": x["exclude"], "places": {g: {"relation": v["relation"], "note": v.get("note")} for g, v in sorted(x["places"].items())},
                                "location": x.get("location"), "stage": x.get("stage"), "development": f"{n}:{x['development']}" if x.get("development") else None}
            other = "en" if x["lang"] == "es" else "es"
            text[a["id"]] = {"lang": x["lang"], f"title_{other}": x["title_tr"].strip(), "source_title": a["title"]}
    if bad:
        raise SystemExit("municipal_news: " + "\n  ".join(bad[:20]) + f"\n  ({len(bad)} problems)")
    ai = PILOT / "ai"
    about = "AI-assisted review decisions for the December 2026 pilot, one per story the collector surfaced. Edit a decision by hand here; add \"override\": \"include\" to keep a story the rules exclude. Prompt: PROMPT-review.md."
    (ai / "review.json").write_text(dump({"about": about, "generation": GEN, "stories": dict(sorted(stories.items()))}), encoding="utf-8", newline="\n")
    (ai / "text.json").write_text(dump({"about": "Machine translations of the collected headlines. source_title is the headline that was translated: when it changes, the translation is stale and is not used.",
                                        "generation": GEN, "stories": dict(sorted(text.items()))}), encoding="utf-8", newline="\n")
    print(f"merged {len(stories)} review decisions and translations")


def overview_inputs(n):
    """The inputs of the overview pass: for each municipio, its eligible stories and the distinct evidence sets of the three windows."""
    M = municipios()
    doc = load(OUT)
    tasks = []
    for g, assoc in sorted(doc["by_municipio"].items()):
        if not assoc:
            continue
        sets = {}
        for preset, (a, b) in doc["presets"].items():
            ids = sorted(x["id"] for x in assoc if a <= doc["stories"][x["id"]]["day"] <= b)
            if ids:
                sets.setdefault(tuple(ids), []).append(preset)
        st = [{"id": x["id"], "day": doc["stories"][x["id"]]["day"], "headline": doc["stories"][x["id"]]["title"], "headline_en": doc["stories"][x["id"]]["title_tr"]["en"],
               "outlet": doc["stories"][x["id"]]["outlet"], "other_outlets": [o["outlet"] for o in doc["stories"][x["id"]]["also"]], "relation": x["relation"],
               "topics": doc["stories"][x["id"]]["topics"], "signals": doc["stories"][x["id"]]["signals"], "stage": doc["stories"][x["id"]]["stage"],
               "same_development": doc["stories"][x["id"]]["development"]} for x in assoc]
        tasks.append({"geoid": g, "municipio": M[g], "stories": st, "windows": [{"presets": p, "from": doc["presets"][p[0]][0], "to": doc["presets"][p[0]][1], "evidence": list(ids)} for ids, p in sets.items()]})
    work = PILOT / "work"
    for f in work.glob("overview_in_*.json"):
        f.unlink()
    tasks.sort(key=lambda t: -len(t["stories"]))
    parts = [tasks[i::n] for i in range(n)]
    for i, part in enumerate(parts):
        (work / f"overview_in_{i + 1}.json").write_text(dump(part), encoding="utf-8", newline="\n")
    print(f"{len(tasks)} municipios, {sum(len(t['windows']) for t in tasks)} overviews to write, in {n} files")


def merge_overviews():
    """work/overview_out_*.json -> ai/overviews.json. An overview is kept only when its citations are in its evidence and both languages cite alike."""
    work, out, bad = PILOT / "work", {}, []
    for f in sorted(work.glob("overview_in_*.json")):
        n = f.stem.split("_")[-1]
        got = {(x["geoid"], tuple(sorted(x["evidence"]))): x for g in sorted(work.glob(f"overview_out_{n}*.json")) for x in load(g)}
        for t in load(f):
            for w in t["windows"]:
                x, ev = got.get((t["geoid"], tuple(sorted(w["evidence"])))), set(w["evidence"])
                if not x:
                    bad.append(f"{t['municipio']} {w['presets']}: no overview")
                    continue
                parts = lambda L: x[L]["sentences"] + x[L].get("highlights", [])
                ok = all(p["text"].strip() and p["cite"] and set(p["cite"]) <= ev for L in ("en", "es") for p in parts(L)) and \
                    [sorted(p["cite"]) for p in parts("en")] == [sorted(p["cite"]) for p in parts("es")] and len(x["en"].get("highlights", [])) <= 3
                if not ok:
                    bad.append(f"{t['municipio']} {w['presets']}: a sentence without a citation, a citation outside the evidence, or the languages cite differently")
                    continue
                for p in w["presets"]:
                    out.setdefault(t["geoid"], {})[p] = {"evidence": sorted(ev), "en": x["en"], "es": x["es"]}
    for b in bad:
        print("  not merged:", b)
    about = "AI-generated overviews of the eligible headlines of one municipio in one window. Each sentence cites story ids. municipal_news.py drops an overview when its evidence is no longer the eligible set. Prompt: PROMPT-overview.md."
    (PILOT / "ai" / "overviews.json").write_text(dump({"about": about, "generation": dict(GEN, prompt="PROMPT-overview.md"), "overviews": dict(sorted(out.items()))}), encoding="utf-8", newline="\n")
    print(f"merged {sum(len(v) for v in out.values())} overviews for {len(out)} municipios; {len(bad)} not merged")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--freeze" in a:
        freeze(a[a.index("--freeze") + 1])
    elif "--batches" in a:
        batches(int(a[a.index("--batches") + 1]))
    elif "--merge-review" in a:
        merge_review()
    elif "--overview-inputs" in a:
        overview_inputs(int(a[a.index("--overview-inputs") + 1]))
    elif "--merge-overviews" in a:
        merge_overviews()
    else:
        build(check="--check" in a)
