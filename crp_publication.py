"""PRDOH WCRP publication control. No implicit approval based on filenames or local status."""
import argparse
import json
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
INDEX = "https://recuperacion.pr.gov/wcrp/"
MANIFEST = ROOT / "plans_src/prdoh_public.json"
PREFIX = "/wcrp/api/blob/assets/planes/"


def canonical(value):
    u = urlsplit(value)
    path = unquote(u.path, errors="strict")
    name = path[len(PREFIX):]
    if (u.scheme != "https" or u.netloc != "recuperacion.pr.gov" or u.query or u.fragment
            or not path.startswith(PREFIX) or not name.lower().endswith(".pdf")
            or any(c in name for c in "/\\%?#") or any(ord(c) < 32 for c in name)):
        raise ValueError("Not a direct PRDOH WCRP PDF: " + value)
    return "https://recuperacion.pr.gov" + quote(path, safe="/-_.()")


class ApprovedSection(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.heading = None
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "h2", "footer"):
            self.active = False
            self.heading = [] if tag == "h2" else None
        if tag == "a" and self.active:
            link = dict(attrs).get("href") or ""
            try:
                self.urls.add(canonical(urljoin(INDEX, link)))
            except ValueError:
                pass

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "h2" and self.heading is not None:
            title = " ".join("".join(self.heading).lower().split())
            self.active = title in ("presentación de planes de aprobados", "presentación de planes aprobados")
            self.heading = None

    def handle_comment(self, data):
        if data.strip().lower() == "planes aprobados":
            self.active = False


def listing(html):
    parser = ApprovedSection()
    parser.feed(html)
    if not parser.urls:
        raise ValueError("Vivienda approved-plan section missing or empty")
    return parser.urls


def live():
    for delay in (0, 2, 5):
        time.sleep(delay)
        try:
            with urlopen(Request(INDEX, headers={"User-Agent": "Mozilla/5.0 (PR Data Observatory)"}), timeout=40) as r:
                if r.geturl() != INDEX:
                    raise ValueError("Unexpected PRDOH redirect")
                return listing(r.read().decode("utf8"))
        except (OSError, ValueError) as exc:
            error = exc
    raise ValueError(f"Unable to verify Vivienda publication: {error}")


def read(path):
    return json.loads(path.read_text("utf8"))


def approved(current=None):
    data = read(MANIFEST)
    if data["source"] != INDEX:
        raise ValueError("Unexpected approval authority")
    entries = {}
    seen = set()
    for p in data["records"]:
        url = canonical(p["url"])
        if url in seen or p["id"] in entries:
            raise ValueError("Duplicate approved plan")
        if current is not None and url not in current:
            raise ValueError(f"Not on Vivienda approved list: {p['id']}")
        if not re.fullmatch("[a-f0-9]{64}", p["sha256"]):
            raise ValueError("Missing PDF fingerprint")
        seen.add(url)
        entries[p["id"]] = p
    return entries


def require_plan(plan, entries):
    pid = plan["id"]
    entry = entries.get(pid)
    if not entry or entry["mode"] != "indexed" or plan.get("kind") != "community_resilience":
        raise ValueError(f"{pid}: no approved public CRP for extraction")
    expected = (canonical(entry["url"]), entry["community"], entry["municipio"], entry["sha256"])
    cfg = plan.get("extract", {})
    if (canonical(plan["url"]), plan.get("community"), cfg.get("municipio"), plan.get("sha256")) != expected or (
            cfg.get("community") != entry["community"] or plan["covers"]["geoids"] != [entry["municipio"]]):
        raise ValueError(f"{pid}: PDF, version or community does not match approved record")


def check_register(reg, entries=None):
    entries = approved() if entries is None else entries
    for p in reg["plans"]:
        if p.get("kind") == "community_resilience" or p["id"].startswith("wcrp_") or p.get("community"):
            require_plan(p, entries)


def check_catalog(doc, entries):
    indexed = {k: v for k, v in entries.items() if v["mode"] == "indexed"}
    found = {p["id"]: p for p in doc["plans"] if p["kind"] == "community_resilience" or p["id"].startswith("wcrp_")}
    if found.keys() != indexed.keys():
        raise ValueError("Published CRP register differs from approved set")
    for pid, p in found.items():
        if canonical(p["url"]) != canonical(indexed[pid]["url"]) or p["kind"] != "community_resilience":
            raise ValueError(f"{pid}: unapproved published PDF")
    for c in doc["by_wcrp_community"]:
        for pid in c["plans"]:
            if pid not in indexed or (c["comunidad"], c["municipio"]) != (indexed[pid]["community"], indexed[pid]["municipio"]):
                raise ValueError(f"{pid}: wrong community")
    for row in doc["items"]:
        pid = row["plan"]
        if pid in indexed or pid.startswith("wcrp_") or "plan" in row.get("wcrp_basis", []):
            page = row.get("page")
            if (pid not in found or not isinstance(page, int) or page < 1
                    or row["source"] != found[pid]["url"] + "#page=" + str(page)
                    or [c for c,b in zip(row["wcrp"],row["wcrp_basis"]) if b=="plan"] != [indexed[pid]["community"]]):
                raise ValueError(f"{row['id']}: invalid public CRP attribution")


def audit(current=None):
    entries = approved(current)
    check_register(read(ROOT/"plans_src/plans.json"), entries)
    doc = read(ROOT/"site/data/plan_items.json")
    check_catalog(doc, entries)
    # Scan guides have no action records; verify their destinations separately.
    script = (ROOT/"site/js/crp.js").read_text("utf8")
    scans = {p["municipio"]+":"+p["community"]:p["url"] for p in entries.values() if p["mode"]=="guide"}
    raw = re.search(r"const scans = new Map\((\[.*?\])\);", script, re.S)
    if not raw or dict(json.loads(raw[1])) != scans:
        raise ValueError("Reading guide destinations differ from approved scans")
    return doc, entries


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    current = live() if args.live else None
    doc, entries = audit(current)
    print(f"{len(entries)} approved PDFs, {sum(p['mode']=='indexed' for p in entries.values())} indexed plans")
    if current is not None:
        print("New links awaiting review:", sorted(current - {canonical(e["url"]) for e in entries.values()}))
