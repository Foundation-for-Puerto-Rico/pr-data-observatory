"""Read the action plan tables of a Puerto Rico municipal hazard mitigation plan (roadmap area 2, AP-4).

The municipal plans that the Planning Board publishes share one table layout for their action plan
(chapter 6, "Plan de Acción de Mitigación"): # Acción, Descripción, Peligros evaluados, Prioridad
relativa, Agencia/Departamento, Posibles fuentes de fondos/Valor, Itinerario de implementación and
Estado de su implementación. The tables are drawn differently from plan to plan, so this reader does
not trust a PDF table finder: it takes the columns from the header row of each page (or the last page
that had one) and the rows from the horizontal lines that cross most of the table, and puts each word
in the column and row it falls in. A row with no action code at the top of a page continues the last
action of the page before.

    rows(pdf_path, first_page, last_page) -> list of dicts with code, page, page_end and the columns.
"""
import re

import pdfplumber

CODE = re.compile(r"^((?:P|PP|PRN|PE|SE|EPC|ECP)-\s?\d+)\b ?(.*)$")
COLUMNS = [("desc", "Descripción"), ("haz", "Peligros"), ("pri", "Prioridad"), ("dept", "Agencia"),
           ("funds", "Posibles"), ("when", "Itinerario"), ("state", "Estado")]


def clean(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    return re.sub(r"(\S)- (\S)", r"\1-\2", text)   # a word cut at the end of a line inside a cell


def header(page):
    """The left edge of each column and the bottom of the header, from the header row of the page's table."""
    for table in page.find_tables():
        for row in table.rows:
            cells = [(c, clean(page.crop(c).extract_text())) for c in row.cells if c]
            found = {}
            for key, word in COLUMNS:
                hit = [c for c, text in cells if text.startswith(word)]
                if hit:
                    found[key] = hit[0]
            if len(found) >= 6:
                bottom = max(c[3] for c, _ in cells)
                for other in table.rows:   # a header drawn over several rows
                    text = " ".join(clean(page.crop(c).extract_text()) for c in other.cells if c)
                    if len(text) < 80 and any(w in text for w in ("evaluados", "relativa", "implementación", "fondos", "20")) \
                            and not CODE.match(text):
                        bottom = max(bottom, max(c[3] for c in other.cells if c))
                return {k: c[0] for k, c in found.items()}, bottom
    return None


def row_lines(page, top):
    """The y of each horizontal line that crosses at least half the table: the borders between rows."""
    cover = {}
    for e in page.edges:
        if e["orientation"] == "h" and e["top"] > top + 1:
            y = round(e["top"])
            cover[y] = cover.get(y, 0) + e["x1"] - e["x0"]
    merged = {}
    for y in sorted(cover):
        k = next((m for m in merged if abs(m - y) <= 2), y)
        merged[k] = merged.get(k, 0) + cover[y]
    return sorted(y for y, w in merged.items() if w >= 0.5 * (page.width - 120))


def bands(pdf_path, first, last):
    """Every row of the tables between two PDF pages (1-based, inclusive), as read from the page."""
    out, cols = [], None
    with pdfplumber.open(pdf_path) as pdf:
        for pno in range(first, last + 1):
            page = pdf.pages[pno - 1]
            h = header(page)
            if h:
                cols, top = h
            elif cols:
                tops = [e["top"] for e in page.edges if e["orientation"] == "h" and e["top"] > 60]
                if not tops:
                    continue
                top = min(tops)
            else:
                continue
            lines = row_lines(page, top)
            if not lines:
                continue
            words = [w for w in page.extract_words(extra_attrs=["size"]) if w["bottom"] <= lines[-1] + 1]
            if words:   # footnote marks are set small and raised: leave them out, they break the order of the words
                sizes = sorted(w["size"] for w in words)
                words = [w for w in words if w["size"] >= 0.75 * sizes[len(sizes) // 2]]
            order = sorted(cols.items(), key=lambda kv: kv[1])
            starts = [top] + lines
            for i in range(len(starts) - 1):
                y0, y1 = starts[i], starts[i + 1]
                ws = [w for w in words if w["top"] >= y0 - 1 and w["bottom"] <= y1 + 1]
                if not ws:
                    continue
                rec = {"code": "", **{k: "" for k, _ in COLUMNS}}
                for w in sorted(ws, key=lambda w: (round(w["top"]), w["x0"])):
                    key = "code"
                    for k, x in order:
                        if w["x0"] >= x - 2:
                            key = k
                    rec[key] = (rec[key] + " " + w["text"]).strip()
                rec = {k: clean(v) for k, v in rec.items()}
                m = CODE.match(rec["code"])
                rec["code"], rec["code_note"] = (m.group(1).replace(" ", ""), m.group(2)) if m else ("", rec["code"])
                rec["page"], rec["first"] = pno, i == 0
                if rec["code"] or any(rec[k] for k, _ in COLUMNS):
                    out.append(rec)
    return out


def rows(pdf_path, first, last):
    """The actions of the tables: one dict per action code, with the rows that continue it joined."""
    items = []
    for r in bands(pdf_path, first, last):
        if r["code"]:
            items.append({**{k: r[k] for k in ("code", "code_note", "page")}, "page_end": r["page"],
                          **{k: r[k] for k, _ in COLUMNS}})
        elif r["first"] and items and items[-1]["page_end"] == r["page"] - 1:
            last_item = items[-1]
            last_item["page_end"] = r["page"]
            for k, _ in COLUMNS:
                if r[k]:
                    last_item[k] = (last_item[k] + " " + r[k]).strip()
    return items
