"""The state of the registers, for the Data governance page (docs/governance.md; decision 134, step 1).

    python governance.py           print the state of the registers, as the page shows it
    python governance.py --json    the same as JSON

`summary()` counts what the two registers hold: the sources (dictionary_src/sources.json) by licence class and by the kind of check last made of
their terms, and the published files (dictionary_src/datasets.json) by licence class, with their reviews by type and state. dictionary.py writes
it into site/data/dictionary_summary.json ("governance"), so it is rebuilt whenever a register changes and the Tests workflow fails when it is
stale. It holds no date of its own: the page works out "in the last 12 months" from the months of the checks.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"

POLICY = {"version": "0.1", "status": "in-review", "date": "2026-12-11"}   # the policy of docs/governance.md; the page and the guide carry the same version
LICENCE_CLASSES = ("open", "open-with-conditions", "unstated", "own", "licensed-not-open")   # contract.py; a class nothing uses is left out
# What the last check of a source's link and terms found (sources.json, "verified.status"), strongest first. "none": no check recorded.
CHECKS = ("verified", "link-works-licence-stated", "link-works", "link-works-licence-unclear", "unreachable", "unchecked", "none")
REVIEW_TYPES = ("compliance", "licence", "pii")


def _ordered(counter, order):
    """The counts in a fixed order (known keys first, then any other key by name), without zeros."""
    keys = [k for k in order if counter.get(k)] + sorted(k for k in counter if k not in order and counter[k])
    return {k: counter[k] for k in keys}


# The inventory of published files (registry.py) does not list itself. Its record is left out here too, so that this page and the
# Data management page give the same number of published files.
INVENTORY = "registry.json"


def summary(sources=None, datasets=None):
    if sources is None:
        sources = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
    if datasets is None:
        datasets = json.loads((SRC / "datasets.json").read_text(encoding="utf-8"))
    data = [s for s in sources.values() if isinstance(s, dict) and s.get("kind") == "data"]
    checks = [(s.get("verified") or {}) for s in data]
    dates = sorted(c["date"] for c in checks if c.get("date"))
    files = [r for r in datasets["datasets"] if r.get("file") != INVENTORY]
    reviews = [(x.get("status"), x.get("type")) for r in files for x in r.get("review", [])]
    flags = Counter(f for r in files for f in r.get("flags", []))
    return {
        "policy": dict(POLICY),
        "sources": {
            "data": len(data),
            "by_class": _ordered(Counter(s.get("licence_class") or "none" for s in data), LICENCE_CLASSES),
            "checks": _ordered(Counter(c.get("status") or "none" for c in checks), CHECKS),
            "checked_by_month": dict(sorted(Counter(d[:7] for d in dates).items())),
            "oldest_check": dates[0] if dates else None,
            "latest_check": dates[-1] if dates else None,
        },
        "files": {
            "records": len(files),
            "by_class": _ordered(Counter(r.get("licence_class") or "none" for r in files), LICENCE_CLASSES),
            "reviews": {state: _ordered(Counter(t for s, t in reviews if s == state), REVIEW_TYPES) for state in ("open", "cleared")},
            "flags": dict(sorted(flags.items())),
        },
    }


def main(argv):
    s = summary()
    if "--json" in argv:
        print(json.dumps(s, indent=1))
        return 0
    so, fi = s["sources"], s["files"]
    print(f"policy: version {s['policy']['version']} ({s['policy']['status']}, {s['policy']['date']})")
    print(f"data sources: {so['data']}; by licence class: {so['by_class']}")
    print(f"last check of each source's terms: {so['checks']}; from {so['oldest_check']} to {so['latest_check']}; by month: {so['checked_by_month']}")
    print(f"published files: {fi['records']}; by licence class: {fi['by_class']}")
    print(f"reviews open: {fi['reviews']['open']}; cleared: {fi['reviews']['cleared']}; flags: {fi['flags']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
