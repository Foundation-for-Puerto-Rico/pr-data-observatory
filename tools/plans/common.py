"""Shared helpers for the plan extraction tools (roadmap area 2, AP-4).

These tools run outside the build. They read a plan's PDF and write a DRAFT
items file. A draft is never published as it is: plans.py refuses an item
whose quote has not been found on its page (verify.py) and labels every item
that a person has not reviewed.

Needs pdfplumber and pypdf (pip install pdfplumber pypdf), which the build
does not need.
"""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "cache" / "plans"
PLANS = ROOT / "plans_src" / "plans.json"
ITEMS = ROOT / "plans_src" / "items"
UA = {"User-Agent": "pr-data-observatory plan extraction (+https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory)"}


def register():
    return {p["id"]: p for p in json.loads(PLANS.read_text("utf8"))["plans"]}


def pdf_path(plan, refresh=False):
    """Download the plan's PDF once into cache/plans/ and return its path and sha256."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{plan['id']}.pdf"
    if refresh or not path.exists():
        r = requests.get(plan["url"], headers=UA, timeout=600)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise SystemExit(f"{plan['id']}: the address did not return a PDF")
        path.write_bytes(r.content)
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def norm(text):
    """Text reduced for comparison: NFC, no soft hyphens or line-end hyphens, one space, lower case."""
    t = unicodedata.normalize("NFKC", text or "")
    t = t.replace("\u00ad", "").replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-")
    t = re.sub(r"-\s*\n\s*", "", t)          # words split at the end of a line
    t = re.sub(r"(\w)- (\w)", r"\1\2", t)     # the same split after cells are joined with spaces
    t = re.sub(r"\s+", " ", t)
    return t.strip().lower()


def squash(text):
    """norm() without any spaces: survives tables whose cells wrap words at different points."""
    return re.sub(r"[\s\-]", "", norm(text))


def write_draft(plan_id, items, about):
    ITEMS.mkdir(parents=True, exist_ok=True)
    out = ITEMS / f"{plan_id}.json"
    out.write_text(json.dumps({"plan": plan_id, "about": about, "items": items},
                              ensure_ascii=False, indent=1) + "\n", "utf8")
    print(f"{out.relative_to(ROOT)}: {len(items)} items")


def money_range(text):
    """'$200 million– $300 million' -> (200000000, 300000000); one figure -> (v, None)."""
    vals = [money(m.group(0)) for m in re.finditer(r"\$\s?[\d,]+(?:\.\d+)?\s*(?:million|billion)?", text or "")]
    if not vals:
        return None, None
    if len(vals) > 1 and re.search(r"\d\s*(?:million|billion)?\s*[–-]\s*\$", text):
        return vals[0], vals[1]
    return vals[0], None


def money(text):
    """'$1,110,000.00' -> 1110000; '$4.5 million' -> 4500000; '$1.8 billion' -> 1800000000; else None."""
    if not text:
        return None
    m = re.search(r"\$\s?([\d,]+(?:\.\d+)?)\s*(million|billion)?", text)
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    v *= {"million": 1e6, "billion": 1e9}.get(m.group(2) or "", 1)
    return int(round(v))
