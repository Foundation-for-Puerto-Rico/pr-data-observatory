"""The factors of Puerto Rico's electricity bill, read from the Energy Bureau's orders (energia.pr.gov) for electricity_bill.py. docs/electricity-bill.md.

    python electricity_orders.py            # find the orders, read what the cache lacks, write energy_src/electricity_order_factors.csv
    python electricity_orders.py --check    # the same, writing nothing; exit 1 when the Bureau has an order the table lacks or an order says otherwise

Where the orders are: energia.pr.gov lists every document of a case on one public page (numero_orden/...), with its date, title and subject. The page of case
NEPR-MI-2020-0001 is filed under a misspelled address, "nerp-mi-2020-0001", which is why a search for the case number does not lead to it. The orders of 2019
are in case CEPR-AP-2015-0001, and the pension and provisional charges were set by one order of case NEPR-AP-2023-0003.

What is read: the table of each order titled "Fechas de Efectividad" (effective dates), which lists the factors it sets in dollars per kWh. The text comes from
pdftotext (xpdf or Poppler). An order with no text is a scanned image: its pages are read with RapidOCR (text recognition, run on this computer), which needs
`pip install pypdfium2 rapidocr-onnxruntime`; only a scan the cache lacks needs it. pdftotext can print a table's labels a line away from their numbers, so a
table's numbers are matched to the factors by their order in it, which never changes: CILTA, SUBA-HH, SUBA-NHH, EE, then FCA, PPCA, FOS. Three orders are read
another way: the one of 2019-04-25 (its table, "Summary of factors approved", has no dates and starts with the FCA), the one of 2019-06-28 (its table shows how
each factor was computed, so the factors come from the sentences that order them) and the one of case NEPR-AP-2023-0003.

Two guards stop the program: an order that sets factors with a table that cannot be read whole, and a factor that the orders do not print at least twice (its
own order repeats it in the text, and the next orders quote it), so that one misread digit cannot pass.

Output energy_src/electricity_order_factors.csv: a row for each order, with only the factors that order sets (dollars per kWh): orden (its date), caso, url,
lectura (texto, or ocr for a scanned image), desde (the first month they apply), hasta (the last one, only where the order says so), and the factors.
"""
import csv
import datetime
import html
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import infrastructure_series as ins

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "energy_src" / "electricity_order_factors.csv"
CACHE = ROOT / "cache" / "electricity_bill" / "orders"
CASES = {
    "CEPR-AP-2015-0001": "https://energia.pr.gov/numero_orden/cepr-ap-2015-0001/",
    "NEPR-MI-2020-0001": "https://energia.pr.gov/numero_orden/nerp-mi-2020-0001/",   # the Bureau's own spelling
    "NEPR-AP-2023-0003": "https://energia.pr.gov/numero_orden/nepr-ap-2023-0003/",
}
YEARLY = ["cilta", "suba_hh", "suba_nhh", "ee"]
QUARTERLY = ["fca", "ppca", "fos"]
FACTORS = QUARTERLY + YEARLY + ["pension", "provisional", "tup"]   # tup: a refund, so a negative number
HEAD = ["orden", "caso", "url", "lectura", "desde", "hasta"] + FACTORS
FIRST = "2019-04-25"   # the first order under the 2019 tariff book, for May 2019
TEXT_MIN = 2000        # characters: an order with less text is a scanned image
# the subjects of the orders that set factors ("Determinación sobre los Factores ...", "Ajuste Acelerado ...", "Determination on the Permanent Rates Rider Factors ...")
SETS = re.compile(r"^(determinaci\S+ (sobre|de|respecto)|actualizaci\S+ de|ajuste acelerado|resoluci\S+ y orden sobre los factores|determination on the permanent rate).*factor", re.I | re.S)
# orders whose subject speaks of factors but that set none: read once by a person, kept here so that a new one is not missed in silence
NO_FACTORS = {
    "2020-07-28": "turns down new factors for August and September 2020: those of 2020-06-28 stay",
    "2021-10-26": "keeps the factors of 2021-09-30 after a public hearing",
    "2022-07-13": "asks LUMA for new calculations; the factors came in the order of 2022-07-31",
    "2026-12-14": "gives LUMA until December 15 to file its calculations for January to March 2027",
}
# a factor an order set and that was never charged, with the order that says so
NOT_APPLIED = {("2019-09-27", "ee"): "cancelled by the order of 2019-10-24, which keeps the rest of the order"}
PROVISIONAL = "2025-07-31"   # case NEPR-AP-2023-0003: two charges from September 2025 until the permanent rates of July 2026, stated in the text and not in a table
log = ins.log


def fold(s):
    """Plain capitals, for comparing labels that pdftotext and text recognition spell in several ways."""
    import unicodedata
    return re.sub(r"[^A-Z]", "", unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().upper())


def index_rows(page):
    """The documents a case page lists: [{date, title, subject, url}]."""
    clean = lambda s: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s))).strip()
    out = []
    for tr in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        link = re.search(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', tr, re.S)
        day = re.search(r"(\d{4})/(\d\d)/(\d\d)\s*</span>", tr)
        if not link or not day:
            continue
        subject = re.search(r"Asunto:(.*?)</span>", tr, re.S)
        out.append({"date": "-".join(day.groups()), "title": clean(link[2]), "subject": clean(subject[1]) if subject else "", "url": html.unescape(link[1])})
    return out


def sets_factors(case, doc):
    """True for an order that sets factors of the bill, by its title, subject and date."""
    if doc["date"] < FIRST or not re.match(r"resol", doc["title"], re.I) or not doc["url"].lower().endswith(".pdf"):
        return False
    if case == "NEPR-AP-2023-0003":
        return doc["date"] == PROVISIONAL and "provisional rates" in doc["subject"].lower()
    return bool(SETS.search(doc["subject"]))


def find_orders():
    """[(case, document)] of every order that sets factors, oldest first."""
    out = []
    for case, url in CASES.items():
        resp = ins.get(url)
        docs = index_rows(resp.text) if resp is not None else []
        if len(docs) < 100:
            raise SystemExit(f"electricity_orders: the page of case {case} lists {len(docs)} documents; it may have changed: {url}")
        seen = {}
        for d in docs:
            if sets_factors(case, d):
                seen.setdefault((d["date"], d["url"]), (case, d))
        out += seen.values()
        log(f"  {case}: {len(docs)} documents, {len(seen)} orders on the factors")
    return sorted(out, key=lambda x: (x[1]["date"], x[0]))


def order_pdf(case, doc):
    p = CACHE / f"{doc['date']}-{case[5:]}.pdf"
    if not p.exists():
        resp = ins.get(urllib.parse.quote(doc["url"], safe=":/%"))
        if resp is None or resp.content[:4] != b"%PDF":
            raise SystemExit(f"electricity_orders: {doc['url']} did not give a PDF")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(resp.content)
        time.sleep(0.5)
        log(f"  downloaded {p.name} ({len(resp.content) // 1024} KB)")
    return p


def scan_text(pdf):
    """The text of a scanned order, line by line, with RapidOCR."""
    try:
        import pypdfium2
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        raise SystemExit(f"electricity_orders: {pdf.name} is a scanned image; to read it: pip install pypdfium2 rapidocr-onnxruntime")
    read, doc, out = RapidOCR(), pypdfium2.PdfDocument(str(pdf)), []
    for page in doc:
        boxes, _ = read(page.render(scale=150 / 72).to_numpy())
        rows = []
        for y, x, h, s in sorted(((b[0][1] + b[2][1]) / 2, b[0][0], abs(b[2][1] - b[0][1]), s) for b, s, _ in boxes or []):
            if rows and abs(rows[-1][0] - y) < h / 2:
                rows[-1][1].append((x, s))
            else:
                rows.append((y, [(x, s)]))
        out += ["   ".join(s for _, s in sorted(r)) for _, r in rows]
    return "\n".join(out)


def order_text(pdf):
    """(the order's text, 'texto' or 'ocr'), kept in the cache beside its PDF."""
    txt, scan = pdf.with_suffix(".txt"), pdf.with_suffix(".ocr.txt")
    if not txt.exists():
        try:
            raw = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError) as e:
            raise SystemExit(f"electricity_orders: pdftotext (xpdf or Poppler) is needed to read the Energy Bureau's orders: {e}")
        txt.write_text(raw.decode("utf-8", "replace").replace("\r", ""), encoding="utf-8", newline="\n")
    t = txt.read_text(encoding="utf-8")
    if len(t.strip()) >= TEXT_MIN:
        return t, "texto"
    if not scan.exists():
        log(f"  reading the scanned order {pdf.name}")
        scan.write_text(scan_text(pdf), encoding="utf-8", newline="\n")
    return scan.read_text(encoding="utf-8"), "ocr"


def numbers(line):
    """The six-decimal numbers of a line, without their sign (FOS is printed as a credit in some orders)."""
    return [float("0." + m) for m in re.findall(r"(?<![\d.,])[0Oo]?[.,] ?(\d{6})(?!\d)", line)]


def tables(text):
    """The tables of effective dates: [(labels, numbers)]. A table starts at its heading and ends at the first line of prose or line with two numbers."""
    lines = [s for s in text.split("\n") if s.strip()]
    out = []
    for i, s in enumerate(lines):
        if not re.search(r"FECHASDEEFECT|EFFECTIVEDATE|EFFECTIVEPERIOD|EFFECTIVITYDATE", fold(s)):
            continue
        labels, found = set(), []
        for r in lines[i:i + 30]:
            n, f = numbers(r), fold(r)
            if len(n) > 1 or (n and "KWH" in f) or (found and not n and len(f) > 60) or (found and re.search(r"ESTOSFACTORES|THESEFACTORS|ORDENA|ORDERS", f)):
                break
            labels |= {k for k in ("FCA", "FOS", "CILT", "SUBA") if k in f.replace("PPCA", "").replace("CILIA", "CILT")}
            found += n
        if found:
            out.append((labels, found))
    return out


def read_factors(text):
    """{factor: dollars per kWh} an order sets, from its tables of effective dates."""
    out = {}
    for labels, n in tables(text):
        yearly = bool(labels & {"CILT", "SUBA"})
        keys = {(True, 3): YEARLY[:3], (True, 4): YEARLY, (True, 6): YEARLY[:3] + QUARTERLY, (True, 7): YEARLY + QUARTERLY,
                (False, 4): QUARTERLY + ["ee"], (False, 3): QUARTERLY, (False, 2): QUARTERLY[:2] if "FCA" in labels or "FOS" not in labels else QUARTERLY[1:]}.get((yearly, len(n)))
        if keys is None and not yearly and len(n) == 1:
            keys = ["fca"] if "FCA" in labels else ["ppca"]
        if keys is None:
            raise SystemExit(f"electricity_orders: a table of effective dates with {len(n)} factors: {n}")
        for k, v in zip(keys, n):
            if out.setdefault(k, v) != v:
                raise SystemExit(f"electricity_orders: two values of {k} in one order: {out[k]} and {v}")
    return out


def read_first(text):
    """The factors of the order of 2019-04-25, from its part "Summary of factors approved"."""
    m = re.search(r"Summary of factors approved(.{0,900}?)SUBA-NHH\s+([\d.]+)", text, re.S)
    n = numbers(m[1] + m[2]) if m else []
    if len(n) != 6:
        raise SystemExit(f"electricity_orders: the order of 2019-04-25 shows {len(n)} factors, not 6")
    return dict(zip(QUARTERLY + YEARLY[:3], n))


def read_sentences(text):
    """The factors of the order of 2019-06-28, from its sentences: 'ORDERS PREPA to implement a CILTA rider factor of $0.007246/kWh'."""
    flat, out = re.sub(r"\s+", "", text).replace("F0S", "FOS"), {}
    for name, v in re.findall(r"implement(?:an|a|the)?(FCA|PPCA|FOS|CILTA|SUBA-HH|SUBA-NHH|TUP)rider(?:for.{30,45}?rider)?factor(?:equalto|of)(?:-\(0\.7771\).{5,12}?)?-?\(?\$0\.(\d{6})\)?/kWh", flat):
        k = name.lower().replace("-", "_")
        out[k] = float("0." + v) * (-1 if k == "tup" else 1)
    if sorted(out) != sorted(QUARTERLY + YEARLY[:3] + ["tup"]):
        raise SystemExit(f"electricity_orders: the order of 2019-06-28 orders {sorted(out)}")
    return out


def read_provisional(text):
    """The pension and provisional charges of the order of 2025-07-31 (case NEPR-AP-2023-0003), from its summary of the two riders."""
    flat = re.sub(r"\s+", "", text)
    a = re.search(r"Riderforpensioncosts:\$0\.(\d{6})/kWh", flat)
    b = re.search(r"provisionalrateof(\d\.\d{4})cents/kWh", flat)
    if not a or not b or "fromSeptember1,2025,throughJune30,2026" not in flat:
        raise SystemExit("electricity_orders: the order of 2025-07-31 does not state the provisional charges as expected")
    return {"pension": float("0." + a[1]), "provisional": round(float(b[1]) / 100, 6)}


def next_month(day):
    d = datetime.date.fromisoformat(day).replace(day=1) + datetime.timedelta(days=32)
    return f"{d.year}-{d.month:02d}"


def twice(rows, texts):
    """The factors that the orders print fewer than two times in all (one number misread once would be among them)."""
    blob = [re.sub(r"(?<=\d) (?=\d)", "", t) for t in texts]
    few = []
    for r in rows:
        for k in FACTORS:
            if k in r and r[k] and k not in ("pension", "provisional"):
                pat = re.compile(r"(?<![\d.])[0Oo]?[.,] ?" + f"{abs(r[k]):.6f}"[2:] + r"(?!\d)")
                if sum(len(pat.findall(t)) for t in blob) < 2:
                    few.append(f"{k} {r[k]:.6f} ({r['orden']})")
    return few


def read_all():
    rows, texts = [], []
    for case, doc in find_orders():
        text, how = order_text(order_pdf(case, doc))
        texts.append(text)
        read = {("NEPR-AP-2023-0003", PROVISIONAL): read_provisional, ("CEPR-AP-2015-0001", "2019-04-25"): read_first,
                ("CEPR-AP-2015-0001", "2019-06-28"): read_sentences}.get((case, doc["date"]), read_factors)
        got = {k: v for k, v in read(text).items() if (doc["date"], k) not in NOT_APPLIED}
        if not got:
            if doc["date"] in NO_FACTORS:
                continue
            raise SystemExit(f"electricity_orders: no factors read in the order of {doc['date']} ({doc['subject']}): {doc['url']}. If it sets none, add it to NO_FACTORS.")
        if not all(0 <= v < 0.5 or k == "tup" and -0.05 < v < 0 for k, v in got.items()):
            raise SystemExit(f"electricity_orders: a factor outside 0 to 0.5 dollars per kWh in the order of {doc['date']}: {got}")
        span = ("2025-09", "2026-06") if case == "NEPR-AP-2023-0003" else (next_month(doc["date"]), "")
        row = {"orden": doc["date"], "caso": case, "url": doc["url"], "lectura": how, "desde": span[0], "hasta": span[1]}
        if "tup" in got:   # the refund ended on 2020-06-30 (the order of 2020-06-28 says so); the other factors of its order last until a new one
            rows.append({**row, "hasta": "2020-06", "tup": got.pop("tup")})
        rows.append({**row, **got})
    few = twice(rows, texts)
    if few:
        raise SystemExit("electricity_orders: printed only once in the orders, so check by eye: " + "; ".join(few))
    return rows


def as_csv(rows):
    import io
    f = io.StringIO()
    w = csv.DictWriter(f, HEAD, restval="", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: f"{v:.6f}" if k in FACTORS else v for k, v in r.items()})
    return f.getvalue()


def main(check=False):
    text = as_csv(read_all())
    same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
    if not check and not same:
        OUT.write_text(text, encoding="utf-8", newline="\n")
    rows = list(csv.DictReader(text.splitlines()))
    log(f"{len({r['url'] for r in rows})} orders, {rows[0]['orden']} to {rows[-1]['orden']}, {len({r['url'] for r in rows if r['lectura'] == 'ocr'})} of them scanned images: "
        f"{OUT.name} {'is up to date' if same else 'is NOT what the orders say' if check else 'written'}")
    return 0 if same or not check else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main("--check" in sys.argv))
