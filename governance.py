"""The state of the registers, for the Data governance page (docs/governance.md; decision 134, step 1).

    python governance.py             print the state of the registers, as the page shows it
    python governance.py --json      the same as JSON
    python governance.py --licences  print what the register of licenses lacks, if anything, with the record of the sources that state no license
    python governance.py --credentials   print the register of credentials: what each one is for and when it runs out (step 6)
    python governance.py --protected BASE   list the files a pull request changes that need a second person's approval (rule 4.8)
    python governance.py --withdrawals      print the register of withdrawals and what it lacks (rule 4.9; step 7)
    python governance.py --agenda [DAY]     print the agenda of the quarterly governance review held on DAY (default today; rule 4.10; step 8)

`summary()` counts what the two registers hold: the sources (dictionary_src/sources.json) by licence class and by the kind of check last made of
their terms, and the published files (dictionary_src/datasets.json) by licence class, with their reviews by type and state. dictionary.py writes
it into site/data/dictionary_summary.json ("governance"), so it is rebuilt whenever a register changes and the Tests workflow fails when it is
stale. It holds no date of its own: the page works out which checks are in date from the day of each one ("clock", source_terms.py), and says
how many terms pages the daily check compares ("watch").

`licences()` builds the page's "Licenses and reuse" list (site/data/licences.json, also written by dictionary.py) from the register of licenses
(dictionary_src/licences.json) and the credit lines of sources.json: what each license or set of terms asks, where the Observatory meets it and what
a person who reuses the figures must do. `licence_problems()` says what that register lacks; contract.py fails on any of it, so a source that is
open with conditions cannot be published without its record (docs/governance.md, rule 4.1).

`unstated()` builds the page's "Sources that state no license" list, published in the same file: the sources whose publisher states no license,
by kind of publisher, with what each publisher states, the day its terms were last checked and the number of published files with its data.
`unstated_problems()` says what that record lacks (the same register, key "unstated"), and contract.py fails on it too. A kind of publisher
shows a position only when the register holds the one FPR adopted, with its day and the roles that signed it: this program writes none.

`credentials()` reads the register of credentials (dictionary_src/credentials.json; docs/governance.md, rule 4.8): every key, token or account a
workflow or a build uses, with the role that keeps it and the day it runs out, never its value. `credential_problems()` says what the register
lacks, and contract.py fails on it: a secret a workflow names, or a key a script reads from the environment, that has no record. `credential_clock()`
gives the ones that run out within 30 days or have run out: contract.py warns about them and the daily issue "Data freshness" lists them. A
credential that runs out breaks only the refresh that uses it, so the clock warns and does not stop other changes.

`PROTECTED` lists the files whose changes need a second person's approval under rule 4.8: the data contract, the source register, the license
texts, the privacy rules, this policy and the register of credentials. `protected_changes()` finds them in a pull request; the Tests workflow
names them in its summary. The approval itself is a rule of the repository's settings (docs/governance.md, section 7).

`agenda()` writes the agenda of the quarterly governance review (docs/governance.md, rule 4.10): the open reviews by age with their owner and
target date, the sources that state no license, the monthly spot checks, the corrections, withdrawals, new published files and changes to the
policy since the last quarter, the credentials that run out in the next 90 days, and the day of the yearly policy review. The Governance
review workflow (.github/workflows/governance-review.yml) opens it as an issue on the first working days of each quarter.

`withdrawals()` reads the register of withdrawals (dictionary_src/withdrawals.json; docs/withdrawals.md; rule 4.9): every published file that
left the site, when, why and who decided. `withdrawal_problems()` says what it lacks, and contract.py fails on it: a file the ledger records as
removed with no entry, or an entry that is not whole. `summary()` gives the page the public part of each entry.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"

POLICY = {"version": "0.1", "status": "in-review", "date": "2026-12-11", "review_by": "2027-12-11"}   # the policy of docs/governance.md; the page and the guide carry the same version
LICENCE_CLASSES = ("open", "open-with-conditions", "unstated", "own", "licensed-not-open")   # contract.py; a class nothing uses is left out
# What the last check of a source's link and terms found (sources.json, "verified.status"), strongest first. "none": no check recorded.
CHECKS = ("verified", "link-works-licence-stated", "link-works", "link-works-licence-unclear", "unreachable", "unchecked", "none")
REVIEW_TYPES = ("compliance", "licence", "pii")
CONDITIONS = "open-with-conditions"            # the licence class whose sources need a record in the register of licenses
LICENCES = SRC / "licences.json"               # the register of licenses: what each one asks, where the site meets it, what a re-user must do
LICENCE_TEXTS = ROOT / "site" / "licenses"     # the official texts kept with the site (a license that accepts a link in place of its text has none)
UNSTATED = "unstated"                          # the licence class of a source whose publisher states no license
# The roles that can sign FPR's position on those sources (docs/governance.md, section 3). A role, never a person's name.
SIGNERS = ("data-owner", "legal-reviewer", "compliance-reviewer")
LANGS = ("en", "es")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ROLES = ("data-owner", "data-steward", "compliance-reviewer", "legal-reviewer", "technical-custodian", "contributor", "independent-reviewer")   # docs/governance.md, section 3
CREDENTIALS = SRC / "credentials.json"         # the register of credentials (rule 4.8): never a value
WORKFLOWS = ROOT / ".github" / "workflows"
CREDENTIAL_SOON = 30                           # days before a credential runs out when the contract starts to warn
CREDENTIAL_FIELDS = ("id", "names", "service", "for", "workflows", "scripts", "owner_role", "expires", "expires_note", "guide", "recorded")
SECRET_NAME = re.compile(r"secrets\.([A-Z][A-Z0-9_]*)")
KEY_WORDS = ("TOKEN", "KEY", "SECRET", "HASH", "SAS", "PASSWORD", "USERNAME", "CLIENT_ID", "TENANT_ID")   # an environment variable with one of these in its name is a credential
WITHDRAWALS = SRC / "withdrawals.json"         # the register of withdrawals (rule 4.9)
LEDGER = SRC / "data_ledger.json"
WITHDRAWAL_REASONS = ("privacy", "licence", "publisher-request", "person-request", "retired", "error")
WITHDRAWAL_FIELDS = ("date", "files", "reason", "decided_by", "note", "change")
PROTECTED = ("contract.py", "dictionary_src/datasets.json", "dictionary_src/sources.json", "dictionary_src/licences.json", "dictionary_src/terms_pages.json",
             "site/licenses/", "places_privacy.py", "check_refresh.py", "docs/places-privacy.md", "docs/governance.md", "dictionary_src/credentials.json", "governance.py",
             "dictionary_src/withdrawals.json", "docs/withdrawals.md")   # rule 4.8; a name ending in / is a folder


def _ordered(counter, order):
    """The counts in a fixed order (known keys first, then any other key by name), without zeros."""
    keys = [k for k in order if counter.get(k)] + sorted(k for k in counter if k not in order and counter[k])
    return {k: counter[k] for k in keys}


# The inventory of published files (registry.py) does not list itself. Its record is left out here too, so that this page and the
# Data management page give the same number of published files.
INVENTORY = ("registry.json", "dcat.jsonld", "datapackage.json")   # the inventory, and the same inventory in DCAT (dcat.py) and as a Data Package (datapackage.py)


def summary(sources=None, datasets=None, reg=None, pages=None):
    """`reg`: the register of licenses; `pages`: the register of terms pages (dictionary_src/terms_pages.json). Both are read from the
    repository when the sources are, and are empty otherwise."""
    import source_terms as st
    from_repo = sources is None
    if reg is None:
        reg = _load(LICENCES) if sources is None else {}
    if pages is None:
        pages = _load(st.PAGES) if sources is None and st.PAGES.exists() else {}
    if sources is None:
        sources = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
    if datasets is None:
        datasets = json.loads((SRC / "datasets.json").read_text(encoding="utf-8"))
    data = [s for s in sources.values() if isinstance(s, dict) and s.get("kind") == "data"]
    want, have = st.pages(sources, reg), pages.get("pages") or {}
    off = sum(1 for u in want if (have.get(u) or {}).get("watch") is False)
    checks = [(s.get("verified") or {}) for s in data]
    dates = sorted(c["date"] for c in checks if c.get("date"))
    files = [r for r in datasets["datasets"] if r.get("file") not in INVENTORY]
    reviews = [(x.get("status"), x.get("type")) for r in files for x in r.get("review", [])]
    flags = Counter(f for r in files for f in r.get("flags", []))
    return {
        "policy": dict(POLICY),
        "withdrawals": withdrawal_list() if from_repo else [],   # rule 4.9: the public part of the register of withdrawals
        "sources": {
            "data": len(data),
            "by_class": _ordered(Counter(s.get("licence_class") or "none" for s in data), LICENCE_CLASSES),
            "checks": _ordered(Counter(c.get("status") or "none" for c in checks), CHECKS),
            "oldest_check": dates[0] if dates else None,
            "latest_check": dates[-1] if dates else None,
            # the clock on source terms: a check counts for `months`; the page counts, on the reader's day, the checks in date and those that run out
            "clock": {"months": st.MONTHS, "warn_days": st.WARN_DAYS, "by_day": dict(sorted(Counter(dates).items())), "none": len(data) - len(dates)},
            # the daily watch: the addresses of licenses and terms, how many a program compares, and the sources that name no such address
            "watch": {"pages": len(want), "compared": sum(1 for u in want if u in have) - off, "not_compared": off, "no_page": len(st.no_page(sources))},
        },
        "files": {
            "records": len(files),
            "by_class": _ordered(Counter(r.get("licence_class") or "none" for r in files), LICENCE_CLASSES),
            "reviews": {state: _ordered(Counter(t for s, t in reviews if s == state), REVIEW_TYPES) for state in ("open", "cleared")},
            "flags": dict(sorted(flags.items())),
        },
    }


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _both(v):
    """True when `v` holds a text in each language."""
    return isinstance(v, dict) and all(isinstance(v.get(lang), str) and v[lang].strip() for lang in LANGS)


def conditional(sources):
    """The ids of the data sources that are open with conditions, in the order of sources.json."""
    return [sid for sid, s in sources.items() if isinstance(s, dict) and s.get("kind") == "data" and s.get("licence_class") == CONDITIONS]


def licence_problems(sources=None, reg=None, texts=LICENCE_TEXTS):
    """What the register of licenses lacks: a list of (id, message). Empty when every source that is open with conditions has a license on record,
    with what the license asks, where the Observatory meets it and what a re-user must do, in both languages, and the address of its official text."""
    sources = _load(SRC / "sources.json") if sources is None else sources
    reg = _load(LICENCES) if reg is None else reg
    lic, src, out = reg.get("licences") or {}, reg.get("sources") or {}, []
    need = conditional(sources)
    for sid in need:
        r = src.get(sid)
        if not isinstance(r, dict):
            out.append((sid, "is open with conditions and has no record in licences.json: say what its license asks, where the Observatory meets it and what a re-user must do"))
            continue
        if r.get("licence") not in lic:
            out.append((sid, f"its licence '{r.get('licence')}' is not a record of licences.json"))
        if not _both(r.get("met")):
            out.append((sid, "needs 'met': where the Observatory meets the conditions, in English and Spanish"))
        for k in ("also", "open"):
            if k in r and not _both(r[k]):
                out.append((sid, f"'{k}' needs a text in English and in Spanish"))
        if not (sources[sid].get("credit") or "").strip():
            out.append((sid, "has no credit line in sources.json for a re-user to copy"))
    for sid in src:
        if sid not in need:
            out.append((sid, "has a record in licences.json but is not a data source that is open with conditions in sources.json"))
    used = {r.get("licence") for r in src.values() if isinstance(r, dict)}
    for lid, r in lic.items():
        if not isinstance(r, dict):
            out.append((lid, "the license record is not an object"))
            continue
        if not (isinstance(r.get("name"), str) and r["name"].strip()):
            out.append((lid, "needs a name"))
        if "name_es" in r and not (isinstance(r["name_es"], str) and r["name_es"].strip()):
            out.append((lid, "'name_es' is empty: give the Spanish name or leave the field out"))
        if not str(r.get("url") or "").startswith(("https://", "http://")):
            out.append((lid, "needs 'url': the address of the official text"))
        if not DATE.match(str(r.get("read") or "")):
            out.append((lid, "needs 'read': the date the text was last read on the publisher's page (YYYY-MM-DD)"))
        for k, what in (("asks", "what the license asks"), ("reuse", "what a person who reuses the data must do")):
            if not _both(r.get(k)):
                out.append((lid, f"needs '{k}': {what}, in English and Spanish"))
        if r.get("text") is not None and not (isinstance(r["text"], str) and "/" not in r["text"] and (Path(texts) / r["text"]).is_file()):
            out.append((lid, f"its text '{r.get('text')}' is not a file of site/licenses/"))
        if lid not in used:
            out.append((lid, "no source uses this license record"))
    return out


def licences(sources=None, reg=None, datasets=None):
    """The "Licenses and reuse" list as published: the licenses in the register's order, each with its sources in the order of sources.json.
    The same file carries the list of the sources that state no license ("unstated", from `unstated()`). `datasets` is read from the
    repository when the sources are, and is empty otherwise."""
    if datasets is None:
        datasets = _load(SRC / "datasets.json") if sources is None else {"datasets": []}
    sources = _load(SRC / "sources.json") if sources is None else sources
    reg = _load(LICENCES) if reg is None else reg
    src, need, out = reg.get("sources") or {}, conditional(sources), []
    for lid, r in (reg.get("licences") or {}).items():
        rows = []
        for sid in need:
            m = src.get(sid) or {}
            if m.get("licence") != lid:
                continue
            row = {"id": sid, "name": sources[sid].get("name"), "credit": sources[sid].get("credit"), "met": m.get("met")}
            row.update({k: m[k] for k in ("also", "open") if m.get(k)})
            rows.append(row)
        rec = {"id": lid, "name": r.get("name"), "url": r.get("url"), "read": r.get("read"), "asks": r.get("asks"), "reuse": r.get("reuse"), "sources": rows}
        if r.get("name_es"):
            rec["name_es"] = r["name_es"]
        if r.get("text"):
            rec["text"] = "licenses/" + r["text"]
        out.append(rec)
    return {"sources": len(need), "licences": out, "unstated": unstated(sources, datasets, reg)}


def no_licence(sources):
    """The ids of the data sources whose publisher states no license, in the order of sources.json."""
    return [sid for sid, s in sources.items() if isinstance(s, dict) and s.get("kind") == "data" and s.get("licence_class") == UNSTATED]


def unstated_problems(sources=None, reg=None):
    """What the record of the sources that state no license lacks (licences.json, "unstated"): a list of (id, message). Empty when every such
    source has its kind of publisher and what its publisher states, in both languages, every kind has a name and a source, and a position, where
    there is one, has the day FPR adopted it, the roles that signed it and its basis in both languages."""
    sources = _load(SRC / "sources.json") if sources is None else sources
    reg = _load(LICENCES) if reg is None else reg
    u = reg.get("unstated") or {}
    kinds, recs, need, out = u.get("kinds") or {}, u.get("sources") or {}, no_licence(sources), []
    for sid in need:
        r = recs.get(sid)
        if not isinstance(r, dict):
            out.append((sid, "states no license and has no record under 'unstated' in licences.json: say what kind of publisher it is and what its publisher states"))
            continue
        if r.get("kind") not in kinds:
            out.append((sid, f"its kind of publisher '{r.get('kind')}' is not a record of 'unstated.kinds' in licences.json"))
        if not _both(r.get("says")):
            out.append((sid, "needs 'says': what its publisher states about reuse, in English and Spanish"))
    for sid in recs:
        if sid not in need:
            out.append((sid, "has a record under 'unstated' in licences.json but is not a data source whose class is 'unstated' in sources.json"))
    used = {r.get("kind") for r in recs.values() if isinstance(r, dict)}
    for kid, k in kinds.items():
        if not isinstance(k, dict):
            out.append((kid, "the record of the kind of publisher is not an object"))
            continue
        if not _both(k.get("name")):
            out.append((kid, "the kind of publisher needs a name in English and Spanish"))
        if kid not in used:
            out.append((kid, "no source is of this kind of publisher"))
        if "position" not in k:
            continue
        p = k["position"] if isinstance(k["position"], dict) else {}
        if not DATE.match(str(p.get("date") or "")):
            out.append((kid, "its position needs 'date': the day FPR adopted it (YYYY-MM-DD)"))
        if not (isinstance(p.get("signed"), list) and p["signed"] and all(x in SIGNERS for x in p["signed"])):
            out.append((kid, f"its position needs 'signed': the roles that signed it, among {', '.join(SIGNERS)}; never a person's name"))
        if not _both(p.get("basis")):
            out.append((kid, "its position needs 'basis': FPR's basis for the use of these sources, in English and Spanish"))
    return out


def unstated(sources=None, datasets=None, reg=None):
    """The "Sources that state no license" list as published: the kinds of publisher in the register's order, each with its sources in the order
    of sources.json. A source carries what its publisher states, the day its link and terms were last checked and the number of published files
    with its data; a kind carries FPR's position when the register holds one. `files` counts the published files with data from at least one of
    the sources (the inventory of published files is left out, as in `summary()`)."""
    sources = _load(SRC / "sources.json") if sources is None else sources
    datasets = _load(SRC / "datasets.json") if datasets is None else datasets
    reg = _load(LICENCES) if reg is None else reg
    u, alias, need = reg.get("unstated") or {}, sources.get("_aliases") or {}, no_licence(sources)
    recs, files = u.get("sources") or {}, {sid: set() for sid in need}
    for r in datasets["datasets"]:
        if r.get("file") in INVENTORY:
            continue
        for sid in r.get("sources", []):
            k = _resolve(sid, sources, alias)
            if k in files:
                files[k].add(r["file"])
    kinds = []
    for kid, k in (u.get("kinds") or {}).items():
        rows = [{"id": sid, "name": sources[sid].get("name"), "says": (recs.get(sid) or {}).get("says"), "read": (sources[sid].get("verified") or {}).get("date"),
                 "files": len(files[sid])} for sid in need if (recs.get(sid) or {}).get("kind") == kid]
        rec = {"id": kid, "name": k.get("name"), "files": len(set().union(*(files[r["id"]] for r in rows))), "sources": rows}
        if isinstance(k.get("position"), dict):
            rec["position"] = {f: k["position"].get(f) for f in ("date", "basis")}
        kinds.append(rec)
    return {"sources": len(need), "files": len(set().union(*files.values())), "kinds": kinds}


DOWNLOAD_LABELS = ("sources", "licence", "credit", "url", "from", "none", "note", "blank", "limit")   # the words site/js/download.js writes into a saved file


def _resolve(sid, sources, alias):
    return sid if isinstance(sources.get(sid), dict) and sid != "_aliases" else alias.get(sid)


def credits(sources=None, datasets=None, reg=None):
    """What a saved file says about its sources (site/js/download.js; docs/governance.md, rule 4.1): for each published file the ids of its sources,
    and for each of those sources its name (n), license or terms (l), credit line (c) and the address of the license (u). `alias` gives the id of
    the register for the ids the series files use for their sources, `groups` the sources behind an id that stands for several of them
    (licences.json, `download.groups`: each item is a source or a published file), and `labels` the words of the block in each language.
    What a blank cell means (data standards, rule 8; decision 135, step 6c) comes from value_status.json: `status` gives, in each language, the name
    (n) and meaning (m) of each status, `reasons` the status of each reason a series gives for a blank (`noValue`), and `blank` the fields of a
    published file whose blanks have a status (its record's `value_status`: [field, status, limit in meters or null])."""
    sources = _load(SRC / "sources.json") if sources is None else sources
    datasets = _load(SRC / "datasets.json") if datasets is None else datasets
    reg = _load(LICENCES) if reg is None else reg
    alias = sources.get("_aliases") or {}
    files, used = {}, []
    for r in datasets["datasets"]:
        ids = []
        for sid in r.get("sources", []):
            k = _resolve(sid, sources, alias)
            if k and k not in ids:
                ids.append(k)
        files[r["file"]] = ids
        used += [k for k in ids if k not in used]
    used += [k for k in alias.values() if k not in used and isinstance(sources.get(k), dict) and sources[k].get("kind") == "data"]
    down, groups = reg.get("download") or {}, {}
    for gid, items in (down.get("groups") or {}).items():
        ids = []
        for it in items:
            for k in (files[it] if it in files else [_resolve(it, sources, alias)]):
                if k and k not in ids:
                    ids.append(k)
        groups[gid] = ids
        used += [k for k in ids if k not in used]
    order = [sid for sid in sources if sid in used]
    out = {}
    for sid in order:
        x = sources[sid]
        rec = {"n": x.get("name"), "l": x.get("licence")}
        rec.update({k: x[f] for k, f in (("c", "credit"), ("u", "licence_url")) if x.get(f)})
        out[sid] = rec
    vs = _load(SRC / "value_status.json")
    status = {lang: {s["id"]: {"n": s["name"][lang], "m": s["means"][lang]} for s in vs["statuses"]} for lang in LANGS}
    blank = {r["file"]: [[f, x["blank"], x.get("limit_m")] for f, x in r["value_status"].items()] for r in datasets["datasets"] if r.get("value_status")}
    return {"labels": {lang: down[lang] for lang in LANGS if lang in down}, "sources": out, "alias": {a: k for a, k in alias.items() if a != k and k in out},
            "groups": groups, "files": files, "status": status, "reasons": dict(vs["blank_reasons"]), "blank": blank}


def credit_problems(sources=None, datasets=None, reg=None):
    """What stops a saved file from naming its sources: a file whose record lists a source the register does not have, a source of a published
    file with no name or no license text, or a word of the block missing in a language. A list of (id, message); empty when nothing is missing."""
    sources = _load(SRC / "sources.json") if sources is None else sources
    datasets = _load(SRC / "datasets.json") if datasets is None else datasets
    reg = _load(LICENCES) if reg is None else reg
    alias, out = sources.get("_aliases") or {}, []
    for r in datasets["datasets"]:
        for sid in r.get("sources", []):
            if not _resolve(sid, sources, alias):
                out.append((r.get("file"), f"its source '{sid}' is not in sources.json, so a file saved from it cannot name that source"))
    known = {r.get("file") for r in datasets["datasets"]}
    for gid, items in ((reg.get("download") or {}).get("groups") or {}).items():
        for it in items if isinstance(items, list) else [None]:
            if not (it in known or (isinstance(it, str) and _resolve(it, sources, alias))):
                out.append((gid, f"its item '{it}' is neither a published file nor a source of sources.json (licences.json, download.groups)"))
        if _resolve(gid, sources, alias):
            out.append((gid, "is an id of sources.json already: a group needs an id of its own (licences.json, download.groups)"))
    c = credits(sources, datasets, reg)
    for sid, x in c["sources"].items():
        for k, what in (("n", "name"), ("l", "licence")):
            if not (isinstance(x.get(k), str) and x[k].strip()):
                out.append((sid, f"has no {what}: a saved file names each source with its license or terms"))
    labels = reg.get("download")
    for lang in LANGS:
        for k in DOWNLOAD_LABELS:
            if not (isinstance(labels, dict) and isinstance((labels.get(lang) or {}).get(k), str) and labels[lang][k].strip()):
                out.append(("download", f"the word '{k}' of the block a saved file carries is missing in '{lang}' (licences.json, download)"))
    return out


def credentials(path=None):
    return _load(path or CREDENTIALS).get("credentials", [])


def _workflow_secrets(folder=WORKFLOWS):
    """{secret name: sorted workflow files that name it}."""
    out = {}
    for f in sorted(Path(folder).glob("*.yml")):
        for name in set(SECRET_NAME.findall(f.read_text(encoding="utf-8"))):
            out.setdefault(name, []).append(f.name)
    return {k: sorted(v) for k, v in out.items()}


def _script_keys(root=ROOT):
    """{environment variable that names a credential: sorted scripts at the root that read it}."""
    out = {}
    pat = re.compile(r"""(?:environ(?:\.get)?\(\s*|environ\[\s*|_VAR\s*=\s*)["']([A-Z][A-Z0-9_]*)["']""")
    for f in sorted(Path(root).glob("*.py")):
        for name in set(pat.findall(f.read_text(encoding="utf-8"))):
            if any(w in name for w in KEY_WORDS):
                out.setdefault(name, []).append(f.name)
    return {k: sorted(v) for k, v in out.items()}


def credential_problems(reg=None, folder=WORKFLOWS, root=ROOT):
    """What the register of credentials lacks: [(id, message)]. Every secret a workflow names and every credential a script reads from the
    environment has a record that lists the same workflows and scripts; each record has every field, a role of section 3, a guide that exists and
    dates as YYYY-MM-DD; no record holds a value."""
    reg = credentials() if reg is None else reg
    out, seen = [], {}
    for r in reg:
        rid = r.get("id") or "?"
        missing = [k for k in CREDENTIAL_FIELDS if k not in r]
        if missing:
            out.append((rid, f"lacks {', '.join(missing)}"))
            continue
        extra = sorted(set(r) - set(CREDENTIAL_FIELDS))
        if extra:
            out.append((rid, f"has fields the register does not use ({', '.join(extra)}): a record never holds a value"))
        if r["owner_role"] not in ROLES:
            out.append((rid, f"owner_role must be one of {', '.join(ROLES)}: a role, never a person's name"))
        if r["expires"] is not None and not DATE.match(str(r["expires"])):
            out.append((rid, "expires must be YYYY-MM-DD, or null when it is not recorded"))
        if not DATE.match(str(r["recorded"])):
            out.append((rid, "recorded must be YYYY-MM-DD"))
        if not str(r["expires_note"]).strip() or not str(r["for"]).strip():
            out.append((rid, "needs what it is for and where its expiry comes from"))
        if not (root / r["guide"]).exists():
            out.append((rid, f"its guide {r['guide']} is not in the repository"))
        for n in r["names"]:
            if n in seen:
                out.append((rid, f"{n} is also in the record {seen[n]}"))
            seen[n] = rid
    secrets, keys = _workflow_secrets(folder), _script_keys(root)
    for n in sorted(set(secrets) | set(keys)):
        if n not in seen:
            out.append((n, "is a credential a workflow or a script uses, and the register of credentials has no record of it (rule 4.8)"))
    for r in reg:
        if any(k not in r for k in CREDENTIAL_FIELDS):
            continue
        wf = sorted({w for n in r["names"] for w in secrets.get(n, [])})
        sc = sorted({x for n in r["names"] for x in keys.get(n, [])})
        if wf != sorted(r["workflows"]):
            out.append((r["id"], f"the workflows that use it are {', '.join(wf) or 'none'}, the record says {', '.join(r['workflows']) or 'none'}"))
        if sc != sorted(r["scripts"]):
            out.append((r["id"], f"the scripts that read it are {', '.join(sc) or 'none'}, the record says {', '.join(r['scripts']) or 'none'}"))
        if not wf and not sc:
            out.append((r["id"], "nothing uses it any more: remove the record and the secret"))
    return out


def credential_clock(today, reg=None, soon=CREDENTIAL_SOON):
    """The credentials that run out within `soon` days or have run out, and those with no recorded day: {"due": [(id, expires, days left)], "unrecorded": [ids]}."""
    from datetime import date
    reg = credentials() if reg is None else reg
    due, unrecorded = [], []
    for r in reg:
        if not r.get("expires"):
            unrecorded.append(r.get("id"))
            continue
        left = (date.fromisoformat(r["expires"]) - today).days
        if left <= soon:
            due.append((r["id"], r["expires"], left))
    return {"due": sorted(due, key=lambda x: x[2]), "unrecorded": unrecorded}


def protected_changes(names):
    """The changed files (paths relative to the root) that need a second person's approval under rule 4.8."""
    return sorted(n for n in names if any(n == p or (p.endswith("/") and n.startswith(p)) for p in PROTECTED))


def withdrawals(path=None):
    return _load(path or WITHDRAWALS).get("withdrawals", [])


def withdrawal_problems(reg=None, ledger=None):
    """What the register of withdrawals lacks: [(id, message)]. Every file the ledger records as removed has an entry with the same day or a
    later one; each entry has every field, a known reason, a role of section 3, a note in both languages and the address of its pull request."""
    reg = withdrawals() if reg is None else reg
    led = _load(LEDGER) if ledger is None else ledger
    out, listed = [], {}
    for n, w in enumerate(reg):
        wid = f"withdrawal {n + 1}"
        missing = [k for k in WITHDRAWAL_FIELDS if k not in w]
        if missing:
            out.append((wid, f"lacks {', '.join(missing)}"))
            continue
        extra = sorted(set(w) - set(WITHDRAWAL_FIELDS))
        if extra:
            out.append((wid, f"has fields the register does not use ({', '.join(extra)})"))
        if not DATE.match(str(w["date"])):
            out.append((wid, "date must be YYYY-MM-DD"))
        if not (isinstance(w["files"], list) and w["files"]):
            out.append((wid, "files must list the withdrawn files"))
        if w["reason"] not in WITHDRAWAL_REASONS:
            out.append((wid, f"reason must be one of {', '.join(WITHDRAWAL_REASONS)}"))
        if w["decided_by"] not in ROLES:
            out.append((wid, f"decided_by must be one of {', '.join(ROLES)}: a role, never a person's name"))
        if not _both(w["note"]):
            out.append((wid, "note needs 'en' and 'es'"))
        if not str(w["change"]).startswith("https://github.com/"):
            out.append((wid, "change must be the address of the pull request"))
        for f in w["files"] if isinstance(w["files"], list) else []:
            listed.setdefault(f, []).append(str(w["date"]))
    for name, rec in sorted((led.get("removed") or {}).items()):
        days = listed.get(name)
        if not days:
            out.append((name, "the ledger records it as removed and the register of withdrawals has no entry for it (docs/withdrawals.md)"))
        elif rec.get("removed") and max(days) < rec["removed"]:
            out.append((name, f"it left the site on {rec['removed']}, after its last entry ({max(days)}): add an entry for this withdrawal"))
    return out


def withdrawal_list(reg=None):
    """The public part of each entry, newest first, for the Data governance page."""
    reg = withdrawals() if reg is None else reg
    keep = [{"date": w["date"], "files": list(w["files"]), "reason": w["reason"], "note": w["note"], "change": w["change"]}
            for w in reg if all(k in w for k in WITHDRAWAL_FIELDS)]
    return sorted(keep, key=lambda w: w["date"], reverse=True)


def quarter_start(day):
    """The first day of the quarter before the one `day` falls in: what the agenda counts from."""
    from datetime import date
    q = (day.month - 1) // 3
    y, m = (day.year, 3 * q - 2) if q else (day.year - 1, 10)
    return date(y, m, 1)


def _git(*args):
    import subprocess
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode == 0 else ""


def open_reviews(datasets=None, today=None):
    """Every open review with its file, type, owner, opened, due, age in days and whether it is overdue, oldest first."""
    from datetime import date
    today = today or date.today()
    datasets = json.loads((SRC / "datasets.json").read_text(encoding="utf-8")) if datasets is None else datasets
    out = []
    for r in datasets["datasets"]:
        for x in r.get("review") or []:
            if isinstance(x, dict) and x.get("status") == "open":
                op = x.get("opened")
                out.append({"file": r["file"], "type": x["type"], "owner": x.get("owner"), "opened": op, "due": x.get("due"),
                            "days": (today - date.fromisoformat(op)).days if op else None, "overdue": bool(x.get("due")) and x["due"] < today.isoformat()})
    return sorted(out, key=lambda o: (o["opened"] or "0000", o["file"], o["type"]))


def agenda(day=None, history=True):
    """The agenda of the quarterly governance review held on `day`, in Markdown. `history`: read git for what changed since the last quarter."""
    from datetime import date
    day = day or date.today()
    since = quarter_start(day)
    S, I = since.isoformat(), day.isoformat()
    L = [f"Quarterly governance review of the PR Data Observatory, {I} (docs/governance.md, rule 4.10). It covers {S} to {I}. "
         "The decisions go to the decision log; this issue is closed when the review is held.", ""]
    rv = open_reviews(today=day)
    over = [o for o in rv if o["overdue"]]
    L += [f"## 1. Open reviews: {len(rv)}, {len(over)} past their target date", "",
          "| File | Type | Owner | Opened | Due | Days open |", "|---|---|---|---|---|---|"]
    L += [f"| `{o['file']}` | {o['type']} | {o['owner'] or '—'} | {o['opened'] or '—'} | {o['due'] or '—'}{' **(past)**' if o['overdue'] else ''} | {o['days'] if o['days'] is not None else '—'} |" for o in rv]
    n = unstated()
    L += ["", "## 2. Sources that state no license", "",
          f"{n['sources']} sources of {len(n['kinds'])} kinds of publisher, in {n['files']} published files; "
          f"{sum(1 for k in n['kinds'] if k.get('position'))} kinds with a position adopted by FPR (rule 4.1)."]
    spot = sorted((SRC / "spot_checks").glob("*.json"))
    L += ["", "## 3. Monthly spot checks", ""]
    for f in spot[-3:]:
        d = _load(f)
        L.append(f"- {d.get('month')}: drawn {d.get('drawn') or '—'}, reviewed {d.get('reviewed') or 'not yet'}.")
    if not spot:
        L.append("- None drawn.")
    cor = [c for c in _load(SRC / "corrections.json").get("corrections", []) if S <= c.get("date", "") <= I]
    wd = [w for w in withdrawals() if S <= w.get("date", "") <= I]
    led = _load(LEDGER)
    new = sorted(k for k, v in (led.get("files") or {}).items() if S <= (v.get("first_published") or "") <= I)
    L += ["", "## 4. Since the last quarter", "",
          f"- Corrections: {len(cor)}" + (": " + "; ".join(f"{c['date']} {c.get('doc') or (c.get('label') or {}).get('en', '')[:70]}" for c in cor) if cor else "") + ".",
          f"- Withdrawals: {len(wd)}" + (": " + "; ".join(f"{w['date']} {w['reason']} ({', '.join(w['files'])})" for w in wd) if wd else "") + ".",
          f"- Files published for the first time: {len(new)}" + (": " + ", ".join(f"`{x}`" for x in new[:30]) + (f" and {len(new) - 30} more" if len(new) > 30 else "") if new else "") + "."]
    if history:
        pol = [x for x in _git("log", f"--since={S}", "--first-parent", "--format=%ad %s", "--date=short", "--", "docs/governance.md").splitlines() if x]
        L.append(f"- Changes to the policy (`docs/governance.md`): {len(pol)}.")
        L += [f"  - {x}" for x in pol[:20]]
        base = _git("rev-list", "-1", f"--before={S}", "HEAD").strip()
        old = _git("show", f"{base}:dictionary_src/sources.json") if base else ""
        if not old:
            L.append(f"- New sources: not counted (the repository's history starts after {S}).")
        else:
            now = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
            added = sorted(k for k in now if not k.startswith("_") and k not in json.loads(old))
            L.append(f"- New sources: {len(added)}" + (": " + ", ".join(f"`{x}`" for x in added) if added else "") + ".")
    due = credential_clock(day, soon=90)
    L += ["", "## 5. Credentials", "",
          f"- Run out within 90 days: {len(due['due'])}" + (": " + "; ".join(f"`{r}` on {d}" for r, d, _ in due["due"]) if due["due"] else "") + ".",
          f"- No recorded day: {len(due['unrecorded'])}" + (": " + ", ".join(f"`{x}`" for x in due["unrecorded"]) if due["unrecorded"] else "") + "."]
    L += ["", "## 6. The policy", "",
          f"- Version {POLICY['version']} ({POLICY['status']}, {POLICY['date']}). Yearly review by {POLICY['review_by']}.",
          "- Gaps still open: `docs/governance.md`, section 7.", ""]
    return "\n".join(L)


def main(argv):
    if "--agenda" in argv:
        from datetime import date
        rest = argv[argv.index("--agenda") + 1:]
        print(agenda(date.fromisoformat(rest[0]) if rest and DATE.match(rest[0]) else None))
        return 0
    if "--withdrawals" in argv:
        bad, reg = withdrawal_problems(), withdrawals()
        for i, msg in bad:
            print(f"  {i}: {msg}")
        for w in withdrawal_list(reg):
            print(f"  {w['date']} {w['reason']}: {', '.join(w['files'])}")
        print(f"withdrawals: {len(reg)} entries, {sum(len(w.get('files', [])) for w in reg)} files; {len(bad)} problems")
        return 1 if bad else 0
    if "--credentials" in argv:
        from datetime import date
        bad, reg = credential_problems(), credentials()
        for i, msg in bad:
            print(f"  {i}: {msg}")
        c = credential_clock(date.today(), reg, soon=10 ** 6)
        for rid, day, left in c["due"]:
            print(f"  {rid}: runs out {day} ({'run out ' + str(-left) + ' days ago' if left < 0 else str(left) + ' days left'})")
        print(f"credentials: {len(reg)} records, {sum(len(r.get('names', [])) for r in reg)} names; {len(c['unrecorded'])} with no recorded expiry"
              f" ({', '.join(c['unrecorded'])}); {len(bad)} problems")
        return 1 if bad else 0
    if "--protected" in argv:
        import subprocess
        base = argv[argv.index("--protected") + 1]
        names = subprocess.run(["git", "diff", "--name-only", base, "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        hit = protected_changes(names)
        if hit:
            print("This change touches files that need a second person's approval (docs/governance.md, rule 4.8):")
            for n in hit:
                print(f"- `{n}`")
        else:
            print("This change touches no file that needs a second person's approval (docs/governance.md, rule 4.8).")
        return 0
    if "--credits" in argv:
        bad = credit_problems()
        for i, msg in bad:
            print(f"  {i}: {msg}")
        c = credits()
        print(f"credits for saved files: {len(c['files'])} published files, {len(c['sources'])} sources, {len(bad)} problems")
        return 1 if bad else 0
    if "--licences" in argv:
        bad = licence_problems()
        for i, msg in bad:
            print(f"  {i}: {msg}")
        t = licences()
        print(f"licenses and reuse: {t['sources']} sources that are open with conditions, {len(t['licences'])} licenses or sets of terms, {len(bad)} problems")
        bad2, n = unstated_problems(), t["unstated"]
        for i, msg in bad2:
            print(f"  {i}: {msg}")
        print(f"sources that state no license: {n['sources']} sources of {len(n['kinds'])} kinds of publisher, in {n['files']} published files; "
              f"{sum(1 for k in n['kinds'] if k.get('position'))} kinds with a position adopted by FPR; {len(bad2)} problems")
        for k in n["kinds"]:
            print(f"  {k['id']}: {len(k['sources'])} sources, {k['files']} files")
        return 1 if bad or bad2 else 0
    s = summary()
    if "--json" in argv:
        print(json.dumps(s, indent=1))
        return 0
    so, fi = s["sources"], s["files"]
    print(f"policy: version {s['policy']['version']} ({s['policy']['status']}, {s['policy']['date']})")
    print(f"data sources: {so['data']}; by licence class: {so['by_class']}")
    print(f"last check of each source's terms: {so['checks']}; from {so['oldest_check']} to {so['latest_check']}; "
          f"by month: {dict(sorted(Counter(d[:7] for d, n in so['clock']['by_day'].items() for _ in range(n)).items()))}")
    print(f"terms pages: {so['watch']}  (the clock itself: python source_terms.py)")
    print(f"published files: {fi['records']}; by licence class: {fi['by_class']}")
    print(f"reviews open: {fi['reviews']['open']}; cleared: {fi['reviews']['cleared']}; flags: {fi['flags']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
