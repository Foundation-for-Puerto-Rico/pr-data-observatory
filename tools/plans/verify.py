"""Check every draft item against its page in the plan.

    python tools/plans/verify.py [plan_id ...]

For each item, reads the cited page(s) of the plan's PDF and checks that
  * the quote is printed there (exactly, once spaces and line-end hyphens are
    ignored; or word by word in the same order, for tables whose columns the
    text tools interleave), and
  * the cost, as the plan states it, is printed there too.
Writes the result into review.quote_check of each item, with the PDF's sha256,
and stops with a list of the items that failed. plans.py refuses an item that
has no passing check. A passing check is not a review: a person still reads
each item against its page before setting review.status to "reviewed".
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
sys.path.insert(0, str(common.ROOT))
import crp_publication


def page_texts(pdf_file, pdf, n):
    """Several readings of PDF page n: pdfplumber's (with and without the small raised footnote marks),
    poppler's in layout and in raw order."""
    page = pdf.pages[n - 1]
    out = [page.extract_text() or ""]
    sizes = sorted(c["size"] for c in page.chars)
    if sizes:
        floor = 0.75 * sizes[len(sizes) // 2]
        out.append(page.filter(lambda o: o.get("object_type") != "char" or o["size"] >= floor).extract_text() or "")
    for mode in (["-layout"], ["-raw"]):
        r = subprocess.run(["pdftotext", *mode, "-f", str(n), "-l", str(n), str(pdf_file), "-"],
                           capture_output=True, text=True)
        out.append(r.stdout)
    return out


def words(text):
    return re.findall(r"[0-9a-záéíóúüñ$]+", common.norm(text).replace("-", ""))


def in_order(needle, hay, slack=4):
    """True when every word of needle appears in hay in the same order within a window."""
    if not needle:
        return False
    for start, w in enumerate(hay):
        if w != needle[0]:
            continue
        i, j = 1, start + 1
        limit = start + slack * len(needle) + 10
        while i < len(needle) and j < min(len(hay), limit):
            if hay[j] == needle[i]:
                i += 1
            j += 1
        if i == len(needle):
            return True
    return False


def check(item, texts):
    q = item["citation"]["quote"]
    joined = "\n".join(texts)
    if common.squash(q) in common.squash(joined):
        method = "exact"
    elif in_order(words(q), words(joined)):
        method = "in_order"
    else:
        return None, "quote not found on the cited page"
    cost = item["cost"].get("as_stated")
    if cost and cost != "—":
        fig = re.search(r"\$\s?[\d,.]+", cost)
        if fig and common.squash(fig.group(0)) not in common.squash(joined):
            return None, f"cost {fig.group(0)} not found on the cited page"
    return method, None


def main(ids):
    reg = common.register()
    today = datetime.date.today().isoformat()
    failed = []
    entries = None
    for pid in ids or sorted(reg):
        crp = pid.startswith("wcrp_") or reg[pid]["kind"] == "community_resilience"
        if crp:
            if entries is None:
                entries = crp_publication.approved(crp_publication.live())
            crp_publication.require_plan(reg[pid], entries)
        path = common.ITEMS / f"{pid}.json"
        doc = json.loads(path.read_text("utf8"))
        pdf_file, sha = common.pdf_path(reg[pid])
        if reg[pid].get("sha256") and reg[pid]["sha256"] != sha:
            if crp:
                raise ValueError(f"{pid}: PDF changed since approval check")
            print(f"{pid}: the PDF changed since the register recorded it ({sha[:12]}); check the version")
        with pdfplumber.open(pdf_file) as pdf:
            cache = {}
            for it in doc["items"]:
                c = it["citation"]
                texts = []
                for n in range(c["page"], c["page_end"] + 1):
                    if n not in cache:
                        cache[n] = page_texts(pdf_file, pdf, n)
                    texts += cache[n]
                method, why = check(it, texts)
                it["review"]["quote_check"] = ({"date": today, "sha256": sha, "method": method, "ok": True}
                                               if method else {"date": today, "sha256": sha, "ok": False, "why": why})
                if not method:
                    failed.append(f"{it['id']}: {why}")
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf8")
        n_ok = sum(1 for it in doc["items"] if it["review"]["quote_check"]["ok"])
        print(f"{pid}: {n_ok} of {len(doc['items'])} items found on their page")
    if failed:
        print("\n".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
