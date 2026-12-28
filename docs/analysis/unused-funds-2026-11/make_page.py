"""Writes the Knowledge Area page "Federal funds returned and unused" (site/unused-funds.html) and its Spanish (i18n_src/es/unused_funds.json).

  python docs/analysis/unused-funds-2026-11/make_page.py   read site/data/unused_funds.json (python unused_funds.py makes it); write the page and its
                                                           Spanish. Then run python i18n.py.

HANDOFF decision 110. Step 1: federal grants that have ended with a balance not paid out, by federal agency and by program (site/data/unused_funds.json).
Step 2: money taken back, the net reduction of each grant (site/data/taken_back.json, python taken_back.py).
Step 3: audit findings that repeat (site/data/audit_findings.json, python audit_findings.py). The page follows the site's
language rule (docs/i18n.md) and the pattern of the Broadband gaps page (docs/analysis/broadband-2026-11/make_page.py): every string is written once,
as an (English, Spanish) pair, and every figure is read from the data file. Its tables and its two pictures (decision 124, step 3) are written here; its only
script, js/unused_funds.js, loads the Spanish of sections 5 to 10 (module 'after') once the first screen is in.
It covers every federal grant program and singles none out; it names no recipient; it states amounts, dates and rules and draws no conclusion
about any agency. Prepared with Claude (AI) for FPR, 2026-11-18.
"""
import html
import json
import math
import re
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}
TOP = 25   # programs shown before the fold

AGENCY_ES = {
    "Department of Health and Human Services": "Departamento de Salud y Servicios Humanos",
    "Department of Education": "Departamento de Educación federal",
    "Environmental Protection Agency": "Agencia de Protección Ambiental",
    "Department of Labor": "Departamento del Trabajo federal",
    "Department of Agriculture": "Departamento de Agricultura federal",
    "Department of Commerce": "Departamento de Comercio federal",
    "Department of Homeland Security": "Departamento de Seguridad Nacional",
    "Department of Justice": "Departamento de Justicia federal",
    "National Science Foundation": "Fundación Nacional de Ciencias",
    "Department of Transportation": "Departamento de Transportación federal",
    "National Endowment for the Humanities": "Fundación Nacional para las Humanidades",
    "Department of Defense": "Departamento de Defensa",
    "Department of Housing and Urban Development": "Departamento de Vivienda y Desarrollo Urbano federal",
    "Corporation for National and Community Service": "Corporación para el Servicio Nacional y Comunitario",
    "Small Business Administration": "Administración de Pequeños Negocios",
    "National Aeronautics and Space Administration": "Administración Nacional de Aeronáutica y el Espacio",
    "Department of the Interior": "Departamento del Interior",
    "Department of Energy": "Departamento de Energía",
    "Department of the Treasury": "Departamento del Tesoro",
    "Department of State": "Departamento de Estado federal",
    "Department of Veterans Affairs": "Departamento de Asuntos de Veteranos",
    "National Endowment for the Arts": "Fundación Nacional para las Artes",
    "Institute of Museum and Library Services": "Instituto de Servicios de Museos y Bibliotecas",
    "Election Assistance Commission": "Comisión de Asistencia Electoral",
    "Social Security Administration": "Administración del Seguro Social",
    "Federal Communications Commission": "Comisión Federal de Comunicaciones",
    "Nuclear Regulatory Commission": "Comisión Reguladora Nuclear",
    "National Archives and Records Administration": "Administración Nacional de Archivos y Registros",
    "Agency for International Development": "Agencia para el Desarrollo Internacional",
    "Appalachian Regional Commission": "Comisión Regional de los Apalaches",
    "Library of Congress": "Biblioteca del Congreso",
    "Other federal agencies": "Otras agencias federales",
    "Not stated": "No indicada",
}


def t(en, es):
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


def num(v, d=0):
    return f"{v:,.{d}f}"


def mil(v):
    """Millions of dollars with one decimal."""
    return f"{v / 1e6:,.1f}"


def bn(v):
    return f"{v / 1e9:.2f}"


def skip(text, cls="num"):
    return f'<td class="{cls}" data-t="skip">{html.escape(str(text), quote=False)}</td>'


def bar(v, top):
    return f'<td class="uf-barcell" data-t="skip"><span class="uf-bar" style="width:{max(1, round(100 * v / top))}%"></span></td>'


def agency(name):
    if name not in AGENCY_ES:
        raise SystemExit(f"no Spanish name for the federal agency {name!r}: add it to AGENCY_ES")
    return t(name, AGENCY_ES[name])


TILE_MIN = 0.03   # an agency with less of the dollars than this joins the block of the other agencies (the table of section 1 gives each)
WIOA = {"17.258", "17.259", "17.278"}   # the three listings of one combined grant; the grant rebuilt shows a record of payments that stops early


def squarify(vals, x, y, w, h):
    """Squarified treemap (Bruls, Huizing and van Wijk, 2000): values from the largest, laid in the rectangle (x, y, w, h); one (x, y, w, h) per value."""
    areas, out = [v * w * h / sum(vals) for v in vals], []
    worst = lambda row, side: max(max(side * side * r / sum(row) ** 2, sum(row) ** 2 / (side * side * r)) for r in row)
    while areas:
        side, row = min(w, h), [areas[0]]
        while len(row) < len(areas) and worst(row + [areas[len(row)]], side) <= worst(row, side):
            row.append(areas[len(row)])
        a = sum(row)
        if w >= h:   # a column on the left
            cw, cy = a / h, y
            for r in row:
                out.append((x, cy, cw, r / cw))
                cy += r / cw
            x, w = x + cw, w - cw
        else:        # a row on top
            rh, cx = a / w, x
            for r in row:
                out.append((cx, y, r / rh, rh))
                cx += r / rh
            y, h = y + rh, h - rh
        areas = areas[len(row):]
    return out


def agency_blocks(D):
    """Section 1's picture: the dollars obligated to the grants that ended with a balance, one block per federal agency (area in proportion), with the part not
    paid out on record at the foot of each block, on the same scale. Drawn here, in HTML: no script. Inspired by The Billion Dollar Gram (Information is Beautiful)."""
    tot = sum(r[2] for r in D["agencies"])
    big = [(agency(a), "", o, u) for a, n, o, u in D["agencies"] if o >= TILE_MIN * tot]
    rest = [r for r in D["agencies"] if r[2] < TILE_MIN * tot]
    if rest:
        big.append((agency("Other federal agencies"), f' <span data-t="skip">({len(rest)})</span>', sum(r[2] for r in rest), sum(r[3] for r in rest)))
    big.sort(key=lambda r: -r[2])
    tiles = []
    for (name, extra, o, u), (x, y, w, h) in zip(big, squarify([r[2] for r in big], 0, 0, 1000, 500)):
        tiles.append(f'<div class="uf-tile" style="left:{x / 10:.2f}%;top:{y / 5:.2f}%;width:{w / 10:.2f}%;height:{h / 5:.2f}%" data-o="{o}" data-u="{u}">'
                     f'<span class="uf-np" style="height:{100 * u / o:.2f}%"></span><div class="uf-tt"><span class="uf-tn"><span>{name}</span>{extra}</span>'
                     f'<span class="uf-tv"><span data-t="skip">${mil(o)} M</span> <span>{t("obligated", "obligados")}</span></span>'
                     f'<span class="uf-tv"><span data-t="skip">${mil(u)} M · {round(100 * u / o)}%</span> <span>{t("not paid out", "sin desembolsar")}</span></span></div></div>')
    k = len(rest)
    return f"""    <p class="pm-p">{t(f"Each block is a federal agency, and its area is in proportion to the dollars obligated to its grants that ended with a balance. The darker part at its foot is the part not paid out on record, on the same scale. The {k} agencies with less than {round(100 * TILE_MIN)}% of the dollars are together in one block; the table below gives each.",
                         f"Cada bloque es una agencia federal, y su área es proporcional a los dólares obligados a sus subvenciones que terminaron con saldo. La parte más oscura al pie es la parte sin desembolsar en el registro, en la misma escala. Las {k} agencias con menos del {round(100 * TILE_MIN)}% de los dólares están juntas en un bloque; la tabla de abajo muestra cada una.")}</p>
    <figure class="card pm-chart uf-fig">
      <div class="uf-key"><span class="uf-keyrow"><i class="uf-k o" aria-hidden="true"></i><span>{t("Obligated to the grants that ended with a balance", "Obligado a las subvenciones que terminaron con saldo")}</span></span><span class="uf-keyrow"><i class="uf-k u" aria-hidden="true"></i><span>{t("Not paid out on record", "Sin desembolsar en el registro")}</span></span></div>
      <div class="uf-scroll"><div class="uf-tree" id="ufTree">
        {(chr(10) + "        ").join(tiles)}
      </div></div>
    </figure>
"""


def program_bubbles(D):
    """Section 2's picture: each program a circle, placed by the amount obligated to its grants that ended with a balance (in order from the smallest, equal
    amounts sharing a place) and by the share of it not paid out on record; circle area = dollars not paid out. The four corners are named in words and counted
    on each side of the medians (decision 124, step 2's rule). A static SVG: no script. Inspired by The MicrobeScope and Best in Show (Information is Beautiful)."""
    L = D["listings"]   # listing, name, agency, grants, obligated, not paid out
    n = len(L)
    o, sh = [r[4] for r in L], [r[5] / r[4] for r in L]
    order, rank, i = sorted(range(n), key=lambda i: o[i]), [0.0] * n, 0
    while i < n:   # mid-ranks: equal amounts share a place
        j = i
        while j + 1 < n and o[order[j + 1]] == o[order[i]]:
            j += 1
        for q in range(i, j + 1):
            rank[order[q]] = (i + j) / 2
        i = j + 1
    mo, ms = statistics.median(o), statistics.median(sh)
    W, H, Lm, Rm, Tp, RMAX, RMIN = 760, 430, 58, 18, 8, 24, 2.5
    groups = {}   # programs with the same two values share one circle, whose area is their dollars together
    for q, r in enumerate(L):
        groups.setdefault((r[4], r[5]), []).append(q)
    umax = max(sum(L[q][5] for q in g) for g in groups.values())
    rad = lambda u: max(RMIN, RMAX * math.sqrt(u / umax))
    top_r = max(rad(sum(L[q][5] for q in g)) for g in groups.values() if sh[g[0]] >= 0.85)
    y1, y0 = Tp + 26 + top_r, H - 76   # 100% and 0%; the bands above and below keep the corners' names free of circles
    Bt = y0 + 26                        # the foot of the plot
    xl, xr = Lm + RMAX, W - Rm - RMAX
    X = lambda rk: xl + (xr - xl) * rk / (n - 1)
    Y = lambda v: y0 - (y0 - y1) * v
    xm = X((n - 1) / 2)
    money = lambda v: f"${v:,.0f}" if v < 1e6 else f"${v / 1e6:,.1f} M"
    mark = lambda c: (" †" if c in D["notes"] else "") + (" ‡" if c in WIOA else "")
    s = [f'<rect x="{Lm}" y="{Tp}" width="{W - Rm - Lm}" height="{Bt - Tp}" class="uf-frame"/>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        s.append(f'<line x1="{Lm}" x2="{W - Rm}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="uf-grid"/><text x="{Lm - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="tick" data-t="skip">{round(100 * v)}</text>')
    s.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{Tp}" y2="{Bt}" class="med"/><line x1="{Lm}" x2="{W - Rm}" y1="{Y(ms):.1f}" y2="{Y(ms):.1f}" class="med"/>')
    lo, hi = min(o), max(o)
    for x, v, a in ((xl, lo, "start"), (xm, mo, "middle"), (xr, hi, "end")):
        s.append(f'<text x="{x:.1f}" y="{Bt + 16}" text-anchor="{a}" class="tick" data-t="skip">{money(v)}</text>')
    s.append(f'<text x="{(Lm + W - Rm) / 2:.1f}" y="{H - 6}" text-anchor="middle" class="axis">{t("Amount obligated to the grants of the program that ended with a balance, in order from the smallest", "Monto obligado a las subvenciones del programa que terminaron con saldo, en orden del menor al mayor")}</text>')
    s.append(f'<text transform="translate(16,{(y0 + y1) / 2:.1f}) rotate(-90)" text-anchor="middle" class="axis">{t("Share not paid out on record (%)", "Proporción sin desembolsar en el registro (%)")}</text>')
    big = sorted(groups.values(), key=lambda g: -sum(L[q][5] for q in g))
    labels = []
    for g in big:   # the largest first, so small circles stay on top
        u = sum(L[q][5] for q in g)
        cx, cy, r = X(rank[g[0]]), Y(sh[g[0]]), rad(u)
        tip = "; ".join(f"{L[q][0]} {L[q][1] or L[q][0]}{mark(L[q][0])}: {money(L[q][5])} / {money(L[q][4])} ({round(100 * sh[q])}%)" for q in g)
        s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" class="uf-dot" data-n="{len(g)}" data-u="{u}"><title data-t="skip">{html.escape(tip, quote=False)}</title></circle>')
        if len(labels) < 5:
            right = cx + r + 52 < W - Rm
            labels.append(f'<text x="{cx + (r + 3 if right else -r - 3):.1f}" y="{cy + 4:.1f}" text-anchor="{"start" if right else "end"}" class="uf-lab" data-t="skip">{" + ".join(L[q][0] + mark(L[q][0]) for q in g)}</text>')
    s += labels
    cnt = lambda bx, by: sum(1 for q in range(n) if (o[q] > mo) == bx and (sh[q] > ms) == by)
    for en, es, x, y, a, bx, by in (
            ("Less obligated, larger share not paid out:", "Menos obligado, mayor proporción sin desembolsar:", Lm + 6, Tp + 16, "start", False, True),
            ("More obligated, larger share not paid out:", "Más obligado, mayor proporción sin desembolsar:", W - Rm - 6, Tp + 16, "end", True, True),
            ("Less obligated, smaller share not paid out:", "Menos obligado, menor proporción sin desembolsar:", Lm + 6, Bt - 8, "start", False, False),
            ("More obligated, smaller share not paid out:", "Más obligado, menor proporción sin desembolsar:", W - Rm - 6, Bt - 8, "end", True, False)):
        s.append(f'<text x="{x}" y="{y}" text-anchor="{a}" class="corner">{t(en, es)} <tspan data-t="skip">{cnt(bx, by)}</tspan></text>')
    thr = umax * (RMIN / RMAX) ** 2
    small = sum(1 for g in groups.values() if sum(L[q][5] for q in g) < thr)
    keys = [v for v in (1e7, 5e7, 1e8) if v <= umax]   # all above the smallest size
    kh = 2 * rad(keys[-1]) + 4
    kx, ksvg = 2, []
    for v in keys:
        r = rad(v)
        ksvg.append(f'<circle cx="{kx + r:.1f}" cy="{kh - 2 - r:.1f}" r="{r:.1f}" class="uf-dot"/><text x="{kx + 2 * r + 4:.1f}" y="{kh - 4:.1f}" class="tick" data-t="skip">${v / 1e6:,.0f} M</text>')
        kx += 2 * r + 60
    return f"""    <p class="pm-p">{t(f"Each circle is one of the {n} programs of the table below. Across, the programs in order from the smallest to the largest amount obligated to their grants that ended with a balance; up, the share of that amount not paid out on record. A circle's area is the dollars not paid out. The dashed lines are the medians, and each corner counts the programs on its side of both.",
                         f"Cada círculo es uno de los {n} programas de la tabla de abajo. De izquierda a derecha, los programas en orden del monto menor al mayor obligado a sus subvenciones que terminaron con saldo; de abajo hacia arriba, la proporción de ese monto sin desembolsar en el registro. El área de un círculo son los dólares sin desembolsar. Las líneas discontinuas son las medianas, y cada esquina cuenta los programas de su lado de ambas.")}</p>
    <figure class="card pm-chart uf-fig">
      <div class="uf-scroll"><svg class="uf-bubbles" id="ufBubbles" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Programs by the amount obligated and the share not paid out on record; the table below gives each program", "Programas por el monto obligado y la proporción sin desembolsar en el registro; la tabla de abajo muestra cada programa")}">
      {(chr(10) + "      ").join(s)}
      </svg></div>
      <div class="uf-sizekey"><svg width="{kx:.0f}" height="{kh:.0f}" aria-hidden="true">{"".join(ksvg)}</svg><span>{t(f"Circle area: dollars not paid out on record. The {small} programs with less than {money(thr)} are drawn at the smallest size, so that each one shows.", f"Área del círculo: dólares sin desembolsar en el registro. Los {small} programas con menos de {money(thr)} se dibujan del tamaño más pequeño, para que cada uno se vea.")}</span></div>
      <p class="pm-small">{t("Point at a circle for its listing and program, then the dollars not paid out over the dollars obligated, and the share. The five largest circles carry their listing number.", "Señale un círculo para ver su listado y su programa, los dólares sin desembolsar sobre los dólares obligados y la proporción. Los cinco círculos más grandes llevan su número de listado.")}</p>
    </figure>
"""


def build():
    D = json.loads((ROOT / "site" / "data" / "unused_funds.json").read_text(encoding="utf-8"))
    T = D["totals"]
    STEP1_APART = {
        "medicaid": (t("Medicaid", "Medicaid"),
                     t("Its ended grants show billions not paid out, mostly in grants that ended in 2020 and 2021. That is more likely a gap in what USAspending reports as paid for this program than money that was not paid: USAspending has payments only from fiscal year 2020.", "Sus subvenciones terminadas muestran miles de millones sin desembolsar, casi todo en subvenciones que terminaron en 2020 y 2021. Es más probable que sea un vacío en lo que USAspending informa como pagado en este programa que dinero que no se pagó: USAspending tiene pagos solo desde el año fiscal 2020.")),
        "chip": (t("Children's Health Insurance Program (CHIP)", "Programa de Seguro Médico para Niños (CHIP)"),
                 t("Like Medicaid, it pays a share of the actual costs, so each grant is an estimate that is settled afterwards. In the grant this page rebuilt, the record has no payment for the grant's own years: the payments on record begin after its period. Its balance cannot be read as money not paid.", "Como Medicaid, paga una parte de los costos reales, así que cada subvención es un estimado que se liquida después. En la subvención que esta página reconstruyó, el registro no tiene ningún pago en los años de la propia subvención: los pagos del registro empiezan después de su período. Su saldo no se puede leer como dinero sin desembolsar.")),
        "carryover": (t("TANF (Temporary Assistance for Needy Families)", "TANF (Asistencia Temporal para Familias Necesitadas)"),
                      t("A State or territory may carry its unspent TANF money forward to later years, with no deadline. A balance after a grant's end date is not money left behind.", "Un estado o territorio puede arrastrar a años posteriores el dinero de TANF que no ha gastado, sin fecha límite. Un saldo después de la fecha de cierre de la subvención no es dinero que se quedó atrás.")),
        "federal": (t("Programs the federal government ended", "Programas que el gobierno federal terminó"),
                    t("The Environmental Protection Agency terminated Solar for All on August 7, 2025, and canceled the Community Change Grants in 2025. Their balances come from a federal decision, not from how the grants were carried out in Puerto Rico.", "La Agencia de Protección Ambiental terminó Solar for All el 7 de agosto de 2025 y canceló las Community Change Grants en 2025. Sus saldos vienen de una decisión federal, no de cómo se ejecutaron las subvenciones en Puerto Rico.")),
    }
    if set(D["apart"]) != set(STEP1_APART):
        raise SystemExit("the groups shown apart in step 1 changed: update STEP1_APART")
    apart_rows = "\n".join(f'        <tr class="uf-apart"><th scope="row">{STEP1_APART[g][0]}</th><td>{STEP1_APART[g][1]}</td>{skip(num(v["with_balance"]))}{skip(mil(v["with_balance_unpaid"]))}</tr>' for g, v in D["apart"].items())
    apart_usd = sum(v["with_balance_unpaid"] for v in D["apart"].values())
    APART_N = {3: ("Three", "Tres"), 4: ("Four", "Cuatro"), 5: ("Five", "Cinco")}[len(D["apart"])]
    NOTE_TXT = {"84.010": t("† Title I: under the Tydings Amendment the money stays available for 27 months, and the Department of Education can extend the time to pay it out. Part of this balance may still be paid.", "† Título I: por la Enmienda Tydings el dinero sigue disponible por 27 meses, y el Departamento de Educación federal puede extender el tiempo para desembolsarlo. Parte de este saldo todavía puede pagarse.")}
    if set(D["notes"]) - set(NOTE_TXT):
        raise SystemExit("a program has a note without page text: update NOTE_TXT")
    notes_html = "\n".join(f'    <p class="pm-small">{NOTE_TXT[c]}</p>' for c in D["notes"])
    if any(r[0] in WIOA for r in D["listings"]):
        notes_html += "\n" + f'''    <p class="pm-small">{t("‡ WIOA (listings 17.258, 17.259 and 17.278): in the grant this page rebuilt, the payments on record stop two years before the grant ended, and after that the grant is no longer in the account reports the federal agency files. The balances of these programs may show a record that stops early, not money that was not paid.", "‡ WIOA (listados 17.258, 17.259 y 17.278): en la subvención que esta página reconstruyó, los pagos del registro se detienen dos años antes de que terminara la subvención, y después la subvención ya no está en los informes de cuentas que presenta la agencia federal. Los saldos de estos programas pueden mostrar un registro que se detiene antes, no dinero que no se pagó.")}</p>'''
    blank_rows = "\n".join(f'        <tr class="uf-blank"><th scope="row">{agency(a)}</th>{skip(num(n))}{skip(mil(o))}</tr>' for a, n, o in D["no_outlay"])
    y0, y1 = D["years"][0], D["years"][-1]
    read = D["read"]
    months_en = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    months_es = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    ry, rm, rd = (int(x) for x in read.split("-"))
    read_en, read_es = f"{months_en[rm - 1]} {rd}, {ry}", f"{rd} de {months_es[rm - 1]} de {ry}"
    by, bm, bd = (int(x) for x in D["ended_before"].split("-"))
    before_en, before_es = f"{months_en[bm - 1]} {bd}, {by}", f"{bd} de {months_es[bm - 1]} de {by}"
    n_prog = len({r[0] for r in D["listings"]})
    n_ag = len(D["agencies"])
    share = round(100 * T["with_balance_unpaid"] / T["with_balance_obligated"])
    top_ag = D["agencies"][0][3]
    top_li = D["listings"][0][5]
    top_y = max(r[2] for r in D["end_years"])

    pct = lambda a, b: f"{round(100 * a / b)}%" if b else ""
    ag_rows = "\n".join(
        f'        <tr><th scope="row">{agency(a)}</th>{skip(num(n))}{skip(mil(o))}{skip(mil(u))}{skip(pct(u, o))}{bar(u, top_ag)}</tr>' for a, n, o, u in D["agencies"])

    def li_row(r):
        code, name, ag, n, o, u = r
        return (f'        <tr>{skip(code, "uf-code")}<th scope="row" data-t="skip" lang="en">{html.escape(name or code, quote=False)}{" †" if code in D["notes"] else ""}{" ‡" if code in WIOA else ""}</th><td>{agency(ag)}</td>'
                f'{skip(num(n))}{skip(mil(o))}{skip(mil(u))}{skip(pct(u, o))}{bar(u, top_li)}</tr>')

    li_top = "\n".join(li_row(r) for r in D["listings"][:TOP])
    # two programs of the first lines of section 2 that show why the share matters: a small program almost wholly unpaid, a large one mostly paid
    sh_hi = next(r for r in D["listings"][:TOP] if r[0] == "93.569")
    sh_lo = next(r for r in D["listings"][:TOP] if r[0] == "84.010")
    assert sh_hi[5] / sh_hi[4] > 0.9 and sh_lo[5] / sh_lo[4] < 0.2 and sh_lo[5] > sh_hi[5], (sh_hi, sh_lo)
    li_rest = "\n".join(li_row(r) for r in D["listings"][TOP:])
    rest_n = len(D["listings"]) - TOP
    rest_usd = sum(r[5] for r in D["listings"][TOP:])
    ey_rows = "\n".join(f'        <tr><th scope="row" data-t="skip">{y}</th>{skip(num(n))}{skip(mil(u))}{bar(u, top_y)}</tr>' for y, n, u in D["end_years"])

    B = json.loads((ROOT / "site" / "data" / "taken_back.json").read_text(encoding="utf-8"))
    BT, BC = B["totals"], B["read_counts"]
    MC = json.loads((HERE / "moves_check.json").read_text(encoding="utf-8"))   # the check of the matched reductions (moves_check.py)
    if (MC["pairs"], MC["usd"]) != (BC["moves"], BC["moved"]):
        raise SystemExit("moves_check.json is not of this taken_back.json: run docs/analysis/unused-funds-2026-11/moves_check.py")
    mc_cover, mc_same = round(100 * MC["checked_usd"] / MC["usd"]), round(100 * MC["same_recipient_usd"] / MC["checked_usd"])
    mc_apart = round(100 * MC["apart_usd"] / MC["usd"])
    b0, b1 = B["years"][0], B["years"][-1]
    tb_top_ag, tb_top_li = B["agencies"][0][2], B["listings"][0][4]
    tb_top_y = max(r[2] for r in B["by_year"])
    tb_ag_rows = "\n".join(f'        <tr class="tb-ag"><th scope="row">{agency(a)}</th>{skip(num(n))}{skip(mil(v))}{bar(v, tb_top_ag)}</tr>' for a, n, v in B["agencies"])

    def tb_row(r):
        code, name, ag, n, v, _comb = r
        return (f'        <tr>{skip(code, "tb-code")}<th scope="row" data-t="skip" lang="en">{html.escape(name or code, quote=False)}</th><td>{agency(ag)}</td>'
                f'{skip(num(n))}{skip(mil(v))}{bar(v, tb_top_li)}</tr>')

    tb_top = "\n".join(tb_row(r) for r in B["listings"][:TOP])
    tb_rest = "\n".join(tb_row(r) for r in B["listings"][TOP:])
    tb_rest_n = len(B["listings"]) - TOP
    tb_rest_usd = sum(r[4] for r in B["listings"][TOP:])
    tb_y_rows = "\n".join(f'        <tr><th scope="row" data-t="skip">{y}</th>{skip(num(n))}{skip(mil(v))}{bar(v, tb_top_y)}</tr>' for y, n, v in B["by_year"])
    fed_li = {r[0]: r[3] for r in B["apart"]["federal"]["listings"]}
    fed_doe, fed_hhs = fed_li.get("81.254", 0), fed_li.get("93.323", 0) + fed_li.get("93.268", 0)
    assert fed_doe > 0 and fed_hhs > 0 and fed_doe + fed_hhs == B["apart"]["federal"]["net"], fed_li
    APART_TXT = {
        "estimates": (t("Programs paid by actual cost", "Programas que se pagan por el costo real"),
                      t("These programs pay a share of whatever the costs turn out to be, so each grant is an estimate that is lowered or raised to the actual costs. Medicaid is the largest.", "Estos programas pagan una parte de lo que resulten ser los costos, así que cada subvención es un estimado que se baja o se sube al costo real. Medicaid es el mayor.")),
        "reallocated": (t("WIC (nutrition for women, infants and children)", "WIC (nutrición para mujeres, infantes y niños)"),
                        t("Under the rule of the program (7 CFR 246.16), the federal government recovers each year the money a State agency did not use and gives it to other State agencies. A reduction is part of how the program works. The record does not say this of each reduction; the page sets the program apart because the rule makes it routine.", "Por la regla del programa (7 CFR 246.16), el gobierno federal recupera cada año el dinero que una agencia estatal no usó y lo da a otras agencias estatales. Una reducción es parte de cómo funciona el programa. El registro no lo dice de cada reducción; la página pone el programa aparte porque la regla lo hace rutinario.")),
        "highways": (t("Highway projects", "Proyectos de carreteras"),
                     t("Money released when a highway project closes goes back to the highway balance of Puerto Rico and can be used on another project.", "El dinero que se libera cuando cierra un proyecto de carreteras vuelve al balance de carreteras de Puerto Rico y se puede usar en otro proyecto.")),
        "federal": (t("Money the federal government withdrew by its own decision", "Dinero que el gobierno federal retiró por decisión propia"),
                    t(f"Two decisions of 2025. The Department of Energy redirected the solar funds of the Puerto Rico Energy Resilience Fund: ${mil(fed_doe)} million, on May 21, 2025. And in March 2025 the Department of Health and Human Services ended its public health grants of the COVID-19 years, among them the epidemiology and laboratory grant and the immunization grant; the reductions the record shows on those two grants after that day, in June 2025, add ${mil(fed_hhs)} million. A court order kept those grants alive only for the States that sued, and Puerto Rico was not one of them. The record does not give the reason for a reduction: the page places these here by their program and their date. Solar for All and the Community Change Grants, which the Environmental Protection Agency ended in 2025, show no reduction in the record read: their amounts appear as balances, in section 4.", f"Dos decisiones de 2025. El Departamento de Energía redirigió los fondos de energía solar del Fondo de Resiliencia Energética de Puerto Rico: ${mil(fed_doe)} millones, el 21 de mayo de 2025. Y en marzo de 2025 el Departamento de Salud y Servicios Humanos terminó sus subvenciones de salud pública de los años del COVID-19, entre ellas la de epidemiología y laboratorio y la de vacunación; las reducciones que el registro muestra en esas dos subvenciones después de ese día, en junio de 2025, suman ${mil(fed_hhs)} millones. Una orden judicial mantuvo vivas esas subvenciones solo para los estados que demandaron, y Puerto Rico no fue uno de ellos. El registro no da la razón de una reducción: la página las pone aquí por su programa y su fecha. Solar for All y las Community Change Grants, que la Agencia de Protección Ambiental terminó en 2025, no muestran ninguna reducción en el registro leído: sus montos aparecen como saldos, en la sección 4.")),
        "disaster": (t("Disaster programs", "Programas de desastres"),
                     t("Their projects are re-versioned many times. The Budget and public spending page counts FEMA Public Assistance project by project.", "Sus proyectos se revisan muchas veces. La página de Presupuesto y gasto público cuenta la Asistencia Pública de FEMA proyecto por proyecto.")),
    }
    if set(B["apart"]) != set(APART_TXT):
        raise SystemExit("the groups shown apart changed: update APART_TXT")
    tb_apart_rows = "\n".join(f'        <tr class="tb-apart"><th scope="row">{APART_TXT[g][0]}</th><td>{APART_TXT[g][1]}</td>{skip(num(v["awards"]))}{skip(mil(v["net"]))}</tr>' for g, v in B["apart"].items())
    tb_apart_usd = sum(v["net"] for v in B["apart"].values())
    h_net = (t("Net reduction ($ millions)", "Reducción neta (millones de $)"), ' class="num"')
    h_bar2 = (f'<span class="sr-only">{t("Net reduction, as a bar", "Reducción neta, en barra")}</span>', "")

    A = json.loads((ROOT / "site" / "data" / "audit_findings.json").read_text(encoding="utf-8"))
    a0 = A["years"][0]
    a_done = int(A["read"][:4]) - 2   # the latest audit year whose audits have mostly arrived
    done = [r for r in A["by_year"] if r[0] <= a_done]
    af_audits, af_with, af_find, af_rep = (sum(r[k] for r in done) for k in (1, 2, 3, 4))
    af_late = sum(r[7] for r in done)
    af_share = round(100 * af_rep / af_find)
    af_lo, af_hi = min(round(100 * r[4] / r[3]) for r in done), max(round(100 * r[4] / r[3]) for r in done)
    pct = lambda a, b: f"{round(100 * a / b)}%" if b else ""

    def af_year(r):
        y, n, w, f, rp, mw, qc, late, med, _usd = r
        mark = "" if y <= a_done else " *"
        return (f'        <tr class="af-y"><th scope="row" data-t="skip">{y}{mark}</th>{skip(num(n))}{skip(num(w))}{skip(num(f))}{skip(num(rp))}{skip(pct(rp, f))}{skip(num(mw))}{skip(num(qc))}'
                f'{skip(num(late))}{skip("" if med is None else f"{med:.1f}")}</tr>')

    af_y_rows = "\n".join(af_year(r) for r in A["by_year"] if r[1])
    KIND_TXT = {"state": t("Commonwealth government bodies", "Entidades del Gobierno de Puerto Rico"), "municipio": t("Municipio governments", "Gobiernos municipales"), "local": t("Other local bodies", "Otras entidades locales"),
                "higher_ed": t("Colleges and universities", "Colegios y universidades"), "nonprofit": t("Nonprofit organizations", "Organizaciones sin fines de lucro"),
                "other": t("Other bodies", "Otras entidades")}
    af_k_rows = "\n".join(f'        <tr class="af-k"><th scope="row">{KIND_TXT[k]}</th>{skip(num(v["audits"]))}{skip(num(v["tally"][0]))}{skip(num(v["tally"][1]))}{skip(pct(v["tally"][1], v["tally"][0]))}{skip(num(v["tally"][2]))}{skip(num(v["tally"][3]))}</tr>'
                           for k, v in sorted(A["kinds"].items(), key=lambda kv: -kv[1]["tally"][0]))
    af_a_rows = "\n".join(f'        <tr class="af-ag"><th scope="row">{agency(a)}</th>{skip(num(f))}{skip(num(rp))}{skip(pct(rp, f))}{skip(num(mw))}{skip(num(qc))}</tr>' for a, f, rp, mw, qc in A["agencies"])

    def af_row(r):
        code, name, ag, f, rp, mw, qc = r
        return (f'        <tr>{skip(code, "af-code")}<th scope="row" data-t="skip" lang="en">{html.escape(name or code, quote=False)}</th><td>{agency(ag)}</td>'
                f'{skip(num(f))}{skip(num(rp))}{skip(pct(rp, f))}{skip(num(mw))}{skip(num(qc))}</tr>')

    REQ_TXT = {
        "A": t("Activities allowed or unallowed", "Actividades permitidas o no permitidas"), "B": t("Allowable costs", "Costos permitidos"), "C": t("Cash management", "Manejo de efectivo"),
        "E": t("Eligibility", "Elegibilidad"), "F": t("Equipment and real property", "Equipo y propiedad inmueble"), "G": t("Matching, level of effort and earmarking", "Pareo, nivel de esfuerzo y asignación específica"),
        "H": t("Period of performance", "Período de ejecución"), "I": t("Procurement, suspension and debarment", "Compras, suspensión e inhabilitación"), "J": t("Program income", "Ingresos del programa"),
        "L": t("Reporting", "Informes"), "M": t("Subrecipient monitoring", "Monitoreo de subrecipientes"), "N": t("Special tests and provisions", "Pruebas y disposiciones especiales"),
        "P": t("Other requirements", "Otros requisitos"),
    }
    if {r[0] for r in A["requirements"]} - set(REQ_TXT):
        raise SystemExit("a type of compliance requirement has no page text: update REQ_TXT")
    af_r_rows = "\n".join(f'        <tr class="af-rq"><th scope="row">{REQ_TXT[c]}</th>{skip(num(f))}{skip(num(rp))}{skip(pct(rp, f))}{skip(num(mw))}{skip(num(qc))}</tr>' for c, _n, f, rp, mw, qc in A["requirements"])
    REQ_ES = lambda c: ES[html.unescape(REQ_TXT[c])]   # the Spanish name, for use inside a Spanish sentence (REQ_TXT gives the English key)
    rq_top = A["requirements"][0]
    rq_qc = sorted(A["requirements"], key=lambda r: -r[5])[:2]   # where the questioned costs gather
    assert rq_top[5] < rq_qc[1][5], (rq_top, rq_qc)
    rq_share = round(100 * rq_top[2] / sum(r[3] for r in done))
    af_top = "\n".join(af_row(r) for r in A["listings"][:TOP])
    af_rest = "\n".join(af_row(r) for r in A["listings"][TOP:])
    af_rest_n = len(A["listings"]) - TOP
    h_find = (t("Findings", "Hallazgos"), ' class="num"')
    h_rep = (t("Repeated", "Repetidos"), ' class="num"')
    h_share = (t("Share repeated", "Proporción repetida"), ' class="num"')
    h_mw = (t("Material weakness", "Debilidad material"), ' class="num"')
    h_qc = (t("With questioned costs", "Con costos cuestionados"), ' class="num"')

    def head(*cols):
        return "<thead><tr>" + "".join(f'<th scope="col"{c[1]}>{c[0]}</th>' for c in cols) + "</tr></thead>"

    N = ' class="num"'
    h_awards = (t("Grants", "Subvenciones"), N)
    h_obl = (t("Obligated ($ millions)", "Obligado (millones de $)"), N)
    h_unp = (t("Not paid out ($ millions)", "Sin desembolsar (millones de $)"), N)
    h_pct = (t("Not paid out, share of obligated", "Sin desembolsar, proporción de lo obligado"), N)
    h_bar = (f'<span class="sr-only">{t("Not paid out, as a bar", "Sin desembolsar, en barra")}</span>', "")

    # ── Five grants rebuilt (decision 112, step 4; decision 111 (d)): awards_rebuilt.json beside this file, from rebuild_awards.py ──
    RB = json.loads((HERE / "awards_rebuilt.json").read_text(encoding="utf-8"))

    def day(iso):
        y, m, d = (int(x) for x in iso.split("-"))
        return f"{months_en[m - 1]} {d}, {y}", f"{d} de {months_es[m - 1]} de {y}"

    RB_NAME = {
        "17.258/17.259/17.278": t("WIOA: adult, youth and dislocated worker programs (one combined grant)", "WIOA: programas de adultos, jóvenes y trabajadores desplazados (una subvención combinada)"),
        "93.767": t("Children's Health Insurance Program (CHIP)", "Programa de Seguro Médico para Niños (CHIP)"),
        "84.425": t("Education Stabilization Fund (pandemic relief for schools)", "Fondo de Estabilización Educativa (alivio por la pandemia para las escuelas)"),
        "84.010": t("Title I grants to local educational agencies", "Subvenciones del Título I a agencias educativas locales"),
        "84.287": t("Twenty-First Century Community Learning Centers", "Centros Comunitarios de Aprendizaje del Siglo XXI"),
    }

    def rb_note(g):
        """What the record shows for one grant, in words. Each text holds only while the record reads as it did; the checks stop the build when it changes."""
        k, yrs, efy = "/".join(g["listings"]), g["paid_by_year"], g["end_fiscal_year"]
        paid_years = [y[0] for y in yrs if y[2]]
        share_after = round(100 * g["paid_after_end_year"] / g["paid"]) if g["paid"] > 0 else 0
        if k == "17.258/17.259/17.278":
            assert max(paid_years) < efy - 1 and g["last_period"][0] < efy, g
            return t(f"The record shows payments in fiscal years {paid_years[0]} and {paid_years[-1]} and none after, although the grant ran until fiscal year {efy}. After fiscal year {g['last_period'][0]} the grant is no longer in the account reports the federal agency files. The record does not say why, so the balance cannot be read as money not paid.",
                     f"El registro muestra pagos en los años fiscales {paid_years[0]} y {paid_years[-1]} y ninguno después, aunque la subvención duró hasta el año fiscal {efy}. Después del año fiscal {g['last_period'][0]} la subvención ya no está en los informes de cuentas que presenta la agencia federal. El registro no dice por qué, así que el saldo no se puede leer como dinero sin desembolsar.")
        if k == "93.767":
            cut = min(c for c in g["changes"] if c[2] < 0)
            assert min(paid_years) > efy and cut[0] > g["end"], g
            return t(f"The amount obligated was lowered by ${mil(-cut[2])} million on {day(cut[0])[0]}, after the end date. Payments are on record only from fiscal year {min(paid_years)}: none for fiscal years {fiscal(g['start'])} and {efy}, the years of the grant. For this grant the record of payments begins after the grant's own period.",
                     f"El monto obligado se redujo en ${mil(-cut[2])} millones el {day(cut[0])[1]}, después de la fecha de fin. Solo hay pagos en el registro desde el año fiscal {min(paid_years)}: ninguno en los años fiscales {fiscal(g['start'])} y {efy}, los de la subvención. En esta subvención el registro de pagos empieza después del período de la propia subvención.")
        if k == "84.425":
            assert share_after > 50 and g["record_changed"] < g["end"], g
            return t(f"${mil(g['paid_after_end_year'])} million, {share_after}% of everything paid, was paid in the fiscal years after the end date on record. The reason is known from outside the record: the Department of Education gave the States and territories more time to pay the bills of this fund, for its last round until March 28, 2026. On March 28, 2025 it withdrew that time for everyone, the same day; on June 26, 2025 it gave it back. The record keeps the first end date and shows none of this.",
                     f"${mil(g['paid_after_end_year'])} millones, el {share_after}% de todo lo pagado, se pagaron en los años fiscales posteriores a la fecha de fin del registro. La razón se conoce por fuera del registro: el Departamento de Educación federal les dio a los estados y territorios más tiempo para pagar las cuentas de este fondo, en su última ronda hasta el 28 de marzo de 2026. El 28 de marzo de 2025 retiró ese tiempo para todos, el mismo día; el 26 de junio de 2025 lo devolvió. El registro guarda la primera fecha de fin y no muestra nada de esto.")
        if k == "84.010":
            assert share_after > 50 and yrs[-1][2] > 0 and yrs[-1][0] > fiscal(g['start']) + 2, g   # the last year paid is after the 27 months
            return t(f"{share_after}% of everything paid was paid after the fiscal year of the end date. The law of this program keeps the money available for 27 months, longer than the end date on record. Payments went on after those 27 months too: ${mil(yrs[-1][2])} million in fiscal year {yrs[-1][0]}. The record does not say under what rule, and the balance was still going down when the data were read.",
                     f"El {share_after}% de todo lo pagado se pagó después del año fiscal de la fecha de fin. La ley de este programa mantiene el dinero disponible 27 meses, más allá de la fecha de fin del registro. Los pagos siguieron también después de esos 27 meses: ${mil(yrs[-1][2])} millones en el año fiscal {yrs[-1][0]}. El registro no dice bajo qué regla, y el saldo todavía bajaba cuando se leyeron los datos.")
        if k == "84.287":
            up = sum(y[2] for y in yrs if y[2] > 0)
            assert yrs[-1][2] < 0 and g["paid"] < 0.05 * g["obligated"], g
            return t(f"Payments of ${mil(up)} million through fiscal year {yrs[-2][0]} were followed in fiscal year {yrs[-1][0]} by corrections that lowered the total by ${mil(-yrs[-1][2])} million. A total that goes down means earlier payments were reversed or corrected; the record does not say which.",
                     f"Hubo pagos de ${mil(up)} millones hasta el año fiscal {yrs[-2][0]} y, en el año fiscal {yrs[-1][0]}, correcciones que bajaron el total en ${mil(-yrs[-1][2])} millones. Un total que baja significa que pagos anteriores se revirtieron o se corrigieron; el registro no dice cuál de las dos.")
        raise SystemExit(f"no text for the rebuilt grant {k}: write one in rb_note")

    def fiscal(iso):
        return int(iso[:4]) + (1 if iso[5:7] >= "10" else 0)

    RB_NEED = {
        "17.258/17.259/17.278": t("the recipient's financial reports for the last two years of the grant, and the federal agency's own record of what it paid and of whether it closed the grant.", "los informes financieros de quien recibió la subvención de los últimos dos años de la subvención, y el registro propio de la agencia federal de lo que pagó y de si cerró la subvención."),
        "93.767": t("the quarterly statements of expenditure of the program for fiscal years 2020 and 2021, and the final amount the federal agency settled for those years.", "los estados trimestrales de gastos del programa de los años fiscales 2020 y 2021, y el monto final que la agencia federal liquidó para esos años."),
        "84.425": t("the extension of the time to pay that the federal agency approved for Puerto Rico, the months in 2025 when that time was withdrawn, and what was paid before the last day, March 28, 2026.", "la extensión del tiempo para pagar que la agencia federal le aprobó a Puerto Rico, los meses de 2025 en que ese tiempo estuvo retirado, y lo que se pagó antes del último día, el 28 de marzo de 2026."),
        "84.010": t("whether the federal agency approved more time to pay after the 27 months, and the bills still to be paid.", "si la agencia federal aprobó más tiempo para pagar después de los 27 meses, y las cuentas que faltan por pagar."),
        "84.287": t("what the corrections of the last fiscal year were (payments reversed, or payments moved to another grant) and the federal agency's decision on the balance.", "qué fueron las correcciones del último año fiscal (pagos revertidos, o pagos movidos a otra subvención) y la decisión de la agencia federal sobre el saldo."),
    }
    assert set(RB_NEED) == {"/".join(g["listings"]) for g in RB["grants"]}
    rb_cards = []
    for g in RB["grants"]:
        k = "/".join(g["listings"])
        paid_share = round(100 * g["paid"] / g["obligated"])
        rows = "".join(f'<tr><th scope="row" data-t="skip">{y[0]}</th>{skip(mil(y[2]))}<td>{t("after the year of the end date", "después del año de la fecha de fin") if y[0] > g["end_fiscal_year"] else ""}</td></tr>' for y in g["paid_by_year"] if y[2])
        ch = "".join(f'<tr><th scope="row" data-t="skip">{c[0]}</th>{skip(mil(c[2]))}</tr>' for c in g["changes"] if c[2])
        rb_cards.append(f"""    <div class="card uf-rb">
      <h3 class="uf-h3">{RB_NAME[k]}</h3>
      <p class="pm-small"><span data-t="skip">{k}</span> · <span>{agency(g["agency"])}</span></p>
      <p class="pm-p">{t(f"Signed on {day(g['signed'])[0]}. Period on record: {day(g['start'])[0]} to {day(g['end'])[0]}. Obligated: ${mil(g['obligated'])} million. Paid out on record: ${mil(g['paid'])} million ({paid_share}%).",
                         f"Firmada el {day(g['signed'])[1]}. Período en el registro: del {day(g['start'])[1]} al {day(g['end'])[1]}. Obligado: ${mil(g['obligated'])} millones. Desembolsado en el registro: ${mil(g['paid'])} millones ({paid_share}%).")}</p>
      <p class="pm-p">{rb_note(g)}</p>
      <p class="pm-p"><b>{t("What it would take to know its real status:", "Qué haría falta para conocer su estado real:")}</b> <span>{RB_NEED[k]}</span></p>
      <div class="pm-tablebox uf-all"><table class="pm-table uf-table">
        <caption>{t("Paid out, by federal fiscal year", "Desembolsado, por año fiscal federal")}</caption>
        {head((t("Fiscal year", "Año fiscal"), ""), (t("Paid out ($ millions)", "Desembolsado (millones de $)"), N), ("", ""))}
        <tbody>{rows}</tbody>
      </table></div>
      <details class="uf-more"><summary>{t("See each change of the amount obligated", "Ver cada cambio del monto obligado")}</summary>
      <div class="pm-tablebox uf-all"><table class="pm-table uf-table">
        <caption>{t("Changes of the amount obligated, by day", "Cambios del monto obligado, por día")}</caption>
        {head((t("Date", "Fecha"), ""), (t("Change ($ millions)", "Cambio (millones de $)"), N))}
        <tbody>{ch}</tbody>
      </table></div></details>
    </div>""")
    rb_cards = "\n".join(rb_cards)
    rb_read_en, rb_read_es = day(RB["read"])
    rb_n = len(RB["grants"])
    rb_late = sum(1 for g in RB["grants"] if g["paid"] > 0 and g["paid_after_end_year"] > 0.5 * g["paid"])
    assert rb_n == 5 and rb_late == 3, (rb_n, rb_late)
    rb_after_max = max(round(100 * g["paid_after_end_year"] / g["paid"]) for g in RB["grants"] if g["paid"] > 0 and g["listings"] == ["84.425"])
    # where the five stand in section 2, which adds every grant of a program (the rule of the five orders by the balance of one grant)
    order2 = [r[0] for r in D["listings"]]
    rb_first = sum(1 for g in RB["grants"] if any(c in order2[:3] for c in g["listings"]))
    esser = next(g for g in RB["grants"] if g["listings"] == ["84.425"])
    esser_paid = round(100 * esser["paid"] / esser["obligated"])
    water_n = next(r[3] for r in D["listings"] if r[0] == "10.760")
    assert rb_first == 3 and order2[3] == "10.760" and "93.767" in D["apart"]["chip"]["listings"] and esser_paid >= 96 and order2.index("84.425") > 5, (rb_first, order2[:5], esser_paid)

    ref = (ROOT / "site" / "broadband.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 71   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "hourglass_bottom", "account_balance", "category", "event", "call_split", "help", "info", "menu_book", "undo", "fact_check", "account_tree", "dark_mode", "explore", "grid_view", "light_mode"})
    title = t("Knowledge Area · Federal grants: balances, reductions and audit findings", "Área de conocimiento · Subvenciones federales: saldos, reducciones y hallazgos de auditoría")

    blocks_html, bubbles_html = agency_blocks(D), program_bubbles(D)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{t("Federal grants for Puerto Rico: balances not yet paid out in grants that have ended, reductions of the amounts obligated, and audit findings that repeat, for every program. A balance on record is not money lost.", "Subvenciones federales para Puerto Rico: saldos sin desembolsar en subvenciones que ya terminaron, reducciones de los montos obligados y hallazgos de auditoría que se repiten, en todos los programas. Un saldo en el registro no es dinero perdido.")}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/unused_funds.css?v=7">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="unusedfunds"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand"><b>{title}</b><span>{t("What the federal record shows, and what it cannot say", "Lo que muestra el registro federal y lo que no puede decir")}</span></div>
  <div class="spacer"></div>
  <nav class="views" aria-label="{t("Views", "Vistas")}">
    <a class="btn" href="index.html" title="{t("Map: every layer and tool, in 2D or 3D", "Mapa: todas las capas y herramientas, en 2D o 3D")}"><span class="ms-icon" aria-hidden="true">map</span><span class="lbl">{t("Map", "Mapa")}</span></a>
    <a class="btn" href="explore.html" title="{t("Map Gallery: ready-made maps, topics and your saved maps", "Galería de mapas: mapas preparados, temas y sus mapas guardados")}"><span class="ms-icon" aria-hidden="true">explore</span><span class="lbl">{t("Map Gallery", "Galería de mapas")}</span></a>
    <a class="btn" href="data.html" title="{t("Data: datasets, map layers and places", "Datos: conjuntos de datos, capas del mapa y lugares")}"><span class="ms-icon" aria-hidden="true">grid_view</span><span class="lbl">{t("Data", "Datos")}</span></a>
    <a class="btn" href="workflows.html" title="{t("Workflows: steps that turn data into a result on the map", "Flujos de trabajo: pasos que convierten datos en un resultado en el mapa")}"><span class="ms-icon" aria-hidden="true">account_tree</span><span class="lbl">{t("Workflows", "Flujos")}</span></a>
    <a class="btn" href="knowledge.html" aria-current="page" title="{t("Knowledge: FPR studies, analyses and tools", "Conocimiento: estudios, análisis y herramientas de FPR")}"><span class="ms-icon" aria-hidden="true">lightbulb</span><span class="lbl">{t("Knowledge", "Conocimiento")}</span></a>
    <a class="btn" href="dictionary.html" title="{t("Data Dictionary: meanings, sources, licenses, how to cite", "Diccionario de datos: significados, fuentes, licencias y cómo citar")}"><span class="ms-icon" aria-hidden="true">menu_book</span><span class="lbl">{t("Data Dictionary", "Diccionario de datos")}</span></a>
    <a class="btn" href="learn.html" title="{t("Learn: short lessons about maps and spatial analysis", "Aprende: lecciones cortas sobre mapas y análisis espacial")}"><span class="ms-icon" aria-hidden="true">school</span><span class="lbl">{t("Learn", "Aprende")}</span></a>
    <a class="btn" href="about.html" title="{t("About: this initiative, how to use the Observatory, terms", "Acerca de: esta iniciativa, cómo usar el Observatorio y los términos")}"><span class="ms-icon" aria-hidden="true">info</span><span class="lbl">{t("About", "Acerca de")}</span></a>
  </nav>
</header>

<nav class="toc" id="toc" aria-label="{t("On this page", "En esta página")}">
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="unusedfunds"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#now">{t("Now", "Ahora")}</a><a href="#agencies">{t("By agency", "Por agencia")}</a><a href="#programs">{t("By program", "Por programa")}</a><a href="#years">{t("By end year", "Por año de cierre")}</a><a href="#apart">{t("Shown apart", "Aparte")}</a><a href="#taken">{t("Reductions", "Reducciones")}</a><a href="#findings">{t("Audit findings", "Hallazgos de auditoría")}</a><a href="#rebuilt">{t("Five grants rebuilt", "Cinco subvenciones")}</a><a href="#limits">{t("What is missing", "Lo que falta")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Public money", "Área de conocimiento · Dinero público")}</div>
    <h1>{t("Federal grants: balances, reductions and audit findings", "Subvenciones federales: saldos, reducciones y hallazgos de auditoría")}</h1>
    <p class="lede">{t(f"Of the {num(T['awards'])} federal grants whose period began in federal fiscal years {y0} to {y1} for work in Puerto Rico, {num(T['ended'])} ended more than a year ago. In {num(T['with_balance'])} of them USAspending, the federal record of grants, shows a balance not yet paid out: ${bn(T['with_balance_unpaid'])} billion of the ${bn(T['with_balance_obligated'])} billion obligated to them ({share}%), in {n_prog} federal programs of {n_ag} federal agencies. That is what the record shows. It is not the amount still available, and it is not money lost: the page cannot tell which of these balances can still be paid, which were extended and which come from a record that is late or incomplete.",
                       f"De las {num(T['awards'])} subvenciones federales cuyo período comenzó en los años fiscales federales {y0} a {y1} para trabajos en Puerto Rico, {num(T['ended'])} terminaron hace más de un año. En {num(T['with_balance'])} de ellas USAspending, el registro federal de subvenciones, muestra un saldo sin desembolsar: ${bn(T['with_balance_unpaid'])} mil millones de los ${bn(T['with_balance_obligated'])} mil millones obligados a ellas ({share}%), en {n_prog} programas federales de {n_ag} agencias federales. Eso es lo que muestra el registro. No es el monto que sigue disponible, y no es dinero perdido: la página no puede distinguir cuáles de estos saldos todavía se pueden pagar, cuáles se extendieron y cuáles vienen de un registro atrasado o incompleto.")}</p>
    <div class="note caution"><b>{t("What a closer look showed.", "Lo que mostró una mirada de cerca.")}</b> {t(f"The page followed five large grants through everything the record gives. In {rb_late} of the {rb_n}, more than half of everything paid was paid after the fiscal year of the end date. In one, the payments on record stop two years before the grant ended; in another, they begin after the grant's own period. So a balance after the end date tells where to ask, not how much money went without use. The end date on record is often not the last day to pay. The page builds no indicator from these balances: the figures of sections 1 to 4 count what the record shows, with these limits.",
                       f"La página siguió cinco subvenciones grandes en todo lo que ofrece el registro. En {rb_late} de las {rb_n}, más de la mitad de todo lo pagado se pagó después del año fiscal de la fecha de fin. En una, los pagos del registro se detienen dos años antes de que terminara la subvención; en otra, empiezan después del período de la propia subvención. Por eso un saldo después de la fecha de fin dice dónde preguntar, no cuánto dinero quedó sin uso. La fecha de fin del registro muchas veces no es el último día para pagar. La página no construye ningún indicador con estos saldos: las cifras de las secciones 1 a 4 cuentan lo que muestra el registro, con estos límites.")}</div>
    <p class="pm-p"><a href="#rebuilt">{t("See the five grants, one by one", "Vea las cinco subvenciones, una por una")}</a></p>
    <div class="uf-cards">
      <div class="uf-card"><span class="ms-icon" aria-hidden="true">hourglass_bottom</span><div><div class="uf-v" data-t="skip">{num(T['with_balance'])}</div><div class="uf-l">{t("grants ended with a balance not paid out on record", "subvenciones terminadas con saldo sin desembolsar en el registro")}</div></div></div>
      <div class="uf-card"><span class="ms-icon" aria-hidden="true">payments</span><div><div class="uf-v" data-t="skip">${bn(T['with_balance_unpaid'])} B</div><div class="uf-l">{t("not paid out on record in those grants (B = billion)", "sin desembolsar en el registro en esas subvenciones (B = mil millones)")}</div></div></div>
      <div class="uf-card"><span class="ms-icon" aria-hidden="true">category</span><div><div class="uf-v" data-t="skip">{n_prog}</div><div class="uf-l">{t("federal programs with at least one such grant", "programas federales con al menos una de esas subvenciones")}</div></div></div>
      <div class="uf-card"><span class="ms-icon" aria-hidden="true">account_balance</span><div><div class="uf-v" data-t="skip">{n_ag}</div><div class="uf-l">{t("federal agencies", "agencias federales")}</div></div></div>
    </div>
    <p class="pm-small">{t(f"Data read from USAspending on {read_en}. Medicaid, the Children's Health Insurance Program (CHIP), TANF and two programs the federal government ended in 2025 are shown apart and are not in these figures.", f"Datos leídos de USAspending el {read_es}. Medicaid, el Programa de Seguro Médico para Niños (CHIP), TANF y dos programas que el gobierno federal terminó en 2025 se muestran aparte y no están en estas cifras.")}</p>
    <div class="note"><b>{t("Four different things.", "Cuatro cosas distintas.")}</b> {t("The page keeps them apart: balances not yet paid out (sections 1 to 4), reductions of the amount obligated, or de-obligations (section 5), programs the federal government canceled (shown apart in both), and documented losses. For this last one the page has no figure: no open data source records a loss as such.", "La página las mantiene separadas: saldos sin desembolsar (secciones 1 a 4), reducciones del monto obligado, o desobligaciones (sección 5), programas que el gobierno federal canceló (aparte en ambas), y pérdidas documentadas. De esta última la página no tiene cifra: ninguna fuente de datos abiertos registra una pérdida como tal.")}</div>
    <p class="pm-p">{t(f"A second measure, further down, counts reductions of the amount obligated: from fiscal year {b0} to {b1}, {num(BT['awards'])} grants ended the period ${bn(BT['net'])} billion below the highest amount obligated to them, for reasons the data do not give. The two measures count different things and are never added.", f"Una segunda medida, más abajo, cuenta las reducciones del monto obligado: del año fiscal {b0} al {b1}, {num(BT['awards'])} subvenciones terminaron el período ${bn(BT['net'])} mil millones por debajo del monto más alto que se les obligó, por razones que los datos no dan. Las dos medidas cuentan cosas distintas y nunca se suman.")}</p>
    <p class="pm-p"><a href="#taken">{t("Go to reductions of the amount obligated", "Ir a las reducciones del monto obligado")}</a></p>
    <p class="pm-p">{t(f"A third measure answers a different question: when a yearly audit finds a problem in a federal program, is it corrected? From {a0} to {a_done}, auditors reported {num(af_find)} findings in the audits of bodies in Puerto Rico, and marked {num(af_rep)} of them ({af_share}%) as repeated from the audit before.", f"Una tercera medida contesta otra pregunta: cuando una auditoría anual encuentra un problema en un programa federal, ¿se corrige? De {a0} a {a_done}, los auditores informaron {num(af_find)} hallazgos en las auditorías de entidades de Puerto Rico, y marcaron {num(af_rep)} de ellos ({af_share}%) como repetidos de la auditoría anterior.")}</p>
    <p class="pm-p"><a href="#findings">{t("Go to audit findings that repeat", "Ir a los hallazgos de auditoría que se repiten")}</a></p>
    <p class="pm-p"><a href="money-cycle.html">{t("How public money moves: the stages behind these figures", "Cómo se mueve el dinero público: las etapas detrás de estas cifras")}</a></p>
    <div class="note caution"><b>{t("Read with care.", "Lea con cuidado.")}</b> {t("A balance not paid out is not proof that money was lost or that anyone did something wrong. The federal record of payments can be late or incomplete, a grant's end date can be extended after the data were read, and some programs pay through other accounts. The page counts grants and dollars; it does not say why a balance exists.", "Un saldo sin desembolsar no prueba que el dinero se haya perdido ni que alguien haya hecho algo mal. El registro federal de pagos puede estar atrasado o incompleto, la fecha de cierre de una subvención se puede extender después de leídos los datos, y algunos programas pagan por otras cuentas. La página cuenta subvenciones y dólares; no dice por qué existe un saldo.")}</div>
  </section>

  <section class="block" id="agencies">
    <h2><span class="ms-icon" aria-hidden="true">account_balance</span>{t("1 · By federal agency", "1 · Por agencia federal")}</h2>
    <p class="pm-p">{t(f"The {n_ag} federal agencies whose grants ended with a balance not paid out, from the largest balance. The agency is the one that awarded the grant, not the body in Puerto Rico that received it.", f"Las {n_ag} agencias federales cuyas subvenciones terminaron con un saldo sin desembolsar, del saldo mayor al menor. La agencia es la que otorgó la subvención, no la entidad de Puerto Rico que la recibió.")}</p>
{blocks_html}    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t(f"Grants that ended before {before_en} with a balance not paid out, by awarding federal agency", f"Subvenciones que terminaron antes del {before_es} con un saldo sin desembolsar, por agencia federal que las otorgó")}</caption>
      {head((t("Federal agency", "Agencia federal"), ""), h_awards, h_obl, h_unp, h_pct, h_bar)}
      <tbody>
{ag_rows}
      </tbody>
    </table></div>
  </section>

  <section class="block" id="programs">
    <h2><span class="ms-icon" aria-hidden="true">category</span>{t("2 · By program", "2 · Por programa")}</h2>
    <p class="pm-p">{t(f"The {TOP} programs with the largest balance not paid out in grants that have ended. A program is an assistance listing, the federal government's own list of grant programs; its name is shown as the federal government writes it, in English. The other {rest_n} program lines add ${mil(rest_usd)} million and open below. The order is by amount, which puts large programs first; the share tells a different story. {sh_hi[1]} has ${mil(sh_hi[5])} million not paid out, {pct(sh_hi[5], sh_hi[4])} of what was obligated to it; {sh_lo[1].split(" †")[0]} has ${mil(sh_lo[5])} million, {pct(sh_lo[5], sh_lo[4])}.", f"Los {TOP} programas con el mayor saldo sin desembolsar en subvenciones que ya terminaron. Un programa es un listado de asistencia, la lista de programas de subvenciones del propio gobierno federal; su nombre aparece como lo escribe el gobierno federal, en inglés. Las otras {rest_n} líneas de programas suman ${mil(rest_usd)} millones y se abren abajo. El orden es por monto, lo que pone primero a los programas grandes; la proporción cuenta otra cosa. {sh_hi[1]} tiene ${mil(sh_hi[5])} millones sin desembolsar, el {pct(sh_hi[5], sh_hi[4])} de lo que se le obligó; {sh_lo[1]} tiene ${mil(sh_lo[5])} millones, el {pct(sh_lo[5], sh_lo[4])}.")}</p>
{bubbles_html}    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t(f"Programs by balance not paid out in grants that ended before {before_en}", f"Programas por saldo sin desembolsar en subvenciones que terminaron antes del {before_es}")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_awards, h_obl, h_unp, h_pct, h_bar)}
      <tbody>
{li_top}
      </tbody>
    </table></div>
    <details class="uf-more"><summary>{t(f"See the other {rest_n} program lines", f"Ver las otras {rest_n} líneas de programas")}</summary>
    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t("The other program lines, in the same order", "Las otras líneas de programas, en el mismo orden")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_awards, h_obl, h_unp, h_pct, h_bar)}
      <tbody>
{li_rest}
      </tbody>
    </table></div></details>
    <p class="pm-small">{t("One large grant can put a program near the top. Read the number of grants next to the dollars.", "Una sola subvención grande puede poner un programa cerca del principio. Lea el número de subvenciones junto a los dólares.")}</p>
{notes_html}
  </section>

  <section class="block" id="years">
    <h2><span class="ms-icon" aria-hidden="true">event</span>{t("3 · When the grants ended", "3 · Cuándo terminaron las subvenciones")}</h2>
    <p class="pm-p">{t(f"The same grants by the calendar year of their end date. An older end date does not by itself make a balance less likely to be paid: in one of the five grants followed below, {rb_after_max}% of everything paid came in the fiscal years after its end date.", f"Las mismas subvenciones por el año natural de su fecha de cierre. Una fecha de cierre más vieja no hace por sí sola menos probable que un saldo se pague: en una de las cinco subvenciones que se siguen más abajo, el {rb_after_max}% de todo lo pagado llegó en los años fiscales posteriores a su fecha de fin.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Grants with a balance not paid out, by the year they ended", "Subvenciones con saldo sin desembolsar, por el año en que terminaron")}</caption>
      {head((t("Year the grant ended", "Año en que terminó la subvención"), ""), h_awards, h_unp, h_bar)}
      <tbody>
{ey_rows}
      </tbody>
    </table></div>
  </section>

  <section class="block" id="apart">
    <h2><span class="ms-icon" aria-hidden="true">call_split</span>{t("4 · Shown apart", "4 · Aparte")}</h2>
    <p class="pm-p">{t(f"{APART_N[0]} kinds of programs are not in the figures above, each for a reason that holds for the whole program. Together they show ${bn(apart_usd)} billion in balances, which the page never adds to the rest.", f"{APART_N[1]} clases de programas no están en las cifras de arriba, cada una por una razón que vale para todo el programa. Juntas muestran ${bn(apart_usd)} mil millones en saldos, que la página nunca suma a lo demás.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Programs shown apart, and why", "Programas que se muestran aparte, y por qué")}</caption>
      {head((t("Program", "Programa"), ""), (t("Why it is apart", "Por qué está aparte"), ""), (t("Ended grants with a balance", "Subvenciones terminadas con saldo"), N), h_unp)}
      <tbody>
{apart_rows}
      </tbody>
    </table></div>
    <h3 class="uf-h3">{t("Ended grants with no payment on record", "Subvenciones terminadas sin ningún pago en el registro")}</h3>
    <p class="pm-p">{t(f"{num(T['no_outlay'])} grants that ended more than a year ago (${mil(T['no_outlay_obligated'])} million obligated) show no payment at all in USAspending. A blank is not a zero: the payments may simply not be reported. They are listed here and are in no figure above, until the record can be checked grant by grant.", f"{num(T['no_outlay'])} subvenciones que terminaron hace más de un año (${mil(T['no_outlay_obligated'])} millones obligados) no muestran ningún pago en USAspending. Un espacio en blanco no es un cero: puede que los pagos simplemente no se hayan informado. Se listan aquí y no están en ninguna cifra de arriba, hasta que el registro se pueda verificar subvención por subvención.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Ended grants with no payment on record, by awarding federal agency", "Subvenciones terminadas sin pago en el registro, por agencia federal que las otorgó")}</caption>
      {head((t("Federal agency", "Agencia federal"), ""), h_awards, h_obl)}
      <tbody>
{blank_rows}
      </tbody>
    </table></div>
    <div class="note"><b>{t("Also apart: FEMA Public Assistance.", "También aparte: Asistencia Pública de FEMA.")}</b> {t("Its grants do not follow the projects in USAspending. The Budget and public spending page counts those projects one by one, by stage and by age, from FEMA's own data.", "Sus subvenciones no siguen los proyectos en USAspending. La página de Presupuesto y gasto público cuenta esos proyectos uno por uno, por etapa y por antigüedad, con los datos de la propia FEMA.")}</div>
    <p class="pm-p"><a href="public-spending.html#fema">{t("Open the Budget and public spending page", "Abrir la página de Presupuesto y gasto público")}</a></p>
  </section>

  <section class="block" id="taken" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">undo</span>{t("5 · Reductions of the amount obligated", "5 · Reducciones del monto obligado")}</h2>
    <p class="pm-p">{t(f"After a grant is signed, the federal government can lower the amount obligated to it (a de-obligation). The data do not say why an amount was lowered. A reduction can be an administrative adjustment, an adjustment to the actual cost, a federal cancellation, or money that was not obligated in time, and the page cannot tell them apart. With that limit: from federal fiscal year {b0} to {b1}, {num(BT['awards'])} grants for work in Puerto Rico ended the period below the highest amount obligated to them, a net reduction of ${bn(BT['net'])} billion in {BT['listings']} programs of {BT['agencies']} federal agencies.", f"Después de firmada una subvención, el gobierno federal puede bajar el monto que le obligó (una desobligación). Los datos no dicen por qué se bajó un monto. Una reducción puede ser un ajuste administrativo, un ajuste al costo real, una cancelación federal o dinero que no se obligó a tiempo, y la página no puede distinguirlos. Con ese límite: del año fiscal federal {b0} al {b1}, {num(BT['awards'])} subvenciones para trabajos en Puerto Rico terminaron el período por debajo del monto más alto que se les obligó, una reducción neta de ${bn(BT['net'])} mil millones en {BT['listings']} programas de {BT['agencies']} agencias federales.")}</p>
    <div class="note caution"><b>{t("Not a measure of how grants were carried out.", "No es una medida de cómo se ejecutaron las subvenciones.")}</b> {t("A reduction is not proof that anyone did something wrong, and many come from federal decisions. The page counts all of them the same way.", "Una reducción no prueba que alguien haya hecho algo mal, y muchas vienen de decisiones federales. La página las cuenta todas de la misma manera.")}</div>
    <div class="note"><b>{t("Net, not gross.", "Neto, no bruto.")}</b> {t(f"USAspending lists {num(BC['negative'])} negative transactions worth ${bn(BC['gross_negative'])} billion in these years, but most are lowered one day and raised again later. The page counts only what each grant lost for good: its highest level minus its final level.", f"USAspending lista {num(BC['negative'])} transacciones negativas por ${bn(BC['gross_negative'])} mil millones en estos años, pero la mayoría se bajan un día y se vuelven a subir después. La página cuenta solo lo que cada subvención perdió de forma definitiva: su nivel más alto menos su nivel final.")}</div>

    <h3 class="uf-h3">{t("By federal agency", "Por agencia federal")}</h3>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t(f"Grants with a net reduction, fiscal years {b0} to {b1}, by awarding federal agency", f"Subvenciones con reducción neta, años fiscales {b0} a {b1}, por agencia federal que las otorgó")}</caption>
      {head((t("Federal agency", "Agencia federal"), ""), h_awards, h_net, h_bar2)}
      <tbody>
{tb_ag_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("By program", "Por programa")}</h3>
    <p class="pm-p">{t(f"The {TOP} programs with the largest net reduction. The other {tb_rest_n} program lines add ${mil(tb_rest_usd)} million and open below. A grant that carries several programs, as some workforce grants do, is placed under the program with most money; {BT['combined_awards']} grants are like that.", f"Los {TOP} programas con la mayor reducción neta. Las otras {tb_rest_n} líneas de programas suman ${mil(tb_rest_usd)} millones y se abren abajo. Una subvención que lleva varios programas, como algunas de desarrollo laboral, se pone bajo el programa con más dinero; {BT['combined_awards']} subvenciones son así.")}</p>
    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t(f"Programs by net reduction, fiscal years {b0} to {b1}", f"Programas por reducción neta, años fiscales {b0} a {b1}")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_awards, h_net, h_bar2)}
      <tbody>
{tb_top}
      </tbody>
    </table></div>
    <details class="uf-more"><summary>{t(f"See the other {tb_rest_n} program lines with a net reduction", f"Ver las otras {tb_rest_n} líneas de programas con reducción neta")}</summary>
    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t("The other program lines with a net reduction, in the same order", "Las otras líneas de programas con reducción neta, en el mismo orden")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_awards, h_net, h_bar2)}
      <tbody>
{tb_rest}
      </tbody>
    </table></div></details>

    <h3 class="uf-h3">{t("By year", "Por año")}</h3>
    <p class="pm-p">{t("Each grant is counted in the federal fiscal year of its last reduction, with its whole net reduction, even when most of it came in an earlier year. So a year's total is not the amount lowered in that year. The latest years can still change: a grant lowered this year can be raised again.", "Cada subvención se cuenta en el año fiscal federal de su última reducción, con toda su reducción neta, aunque la mayor parte haya ocurrido en un año anterior. Por eso el total de un año no es el monto que se bajó en ese año. Los años más recientes todavía pueden cambiar: una subvención que se bajó este año se puede volver a subir.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Grants with a net reduction, by the fiscal year of their last reduction", "Subvenciones con reducción neta, por el año fiscal de su última reducción")}</caption>
      {head((t("Federal fiscal year", "Año fiscal federal"), ""), h_awards, h_net, h_bar2)}
      <tbody>
{tb_y_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("Shown apart: routine reductions and federal decisions", "Aparte: reducciones de rutina y decisiones federales")}</h3>
    <p class="pm-p">{t(f"Five kinds of programs are not in the figures above: four whose reductions are part of how they work, and the money the federal government withdrew by its own decision in 2025. Together they show ${bn(tb_apart_usd)} billion in net reductions, which the page never adds to the rest.", f"Cinco clases de programas no están en las cifras de arriba: cuatro cuyas reducciones son parte de cómo funcionan, y el dinero que el gobierno federal retiró por decisión propia en 2025. Juntas muestran ${bn(tb_apart_usd)} mil millones en reducciones netas, que la página nunca suma a lo demás.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Programs shown apart, and why", "Programas que se muestran aparte, y por qué")}</caption>
      {head((t("Kind of program", "Clase de programa"), ""), (t("Why it is apart", "Por qué está aparte"), ""), h_awards, h_net)}
      <tbody>
{tb_apart_rows}
      </tbody>
    </table></div>
    <div class="note"><b>{t("Also apart: reductions matched by an equal increase.", "También aparte: reducciones que coinciden con un aumento igual.")}</b> {t(f"{num(BC['moves'])} reductions, ${mil(BC['moved'])} million, have an equal increase on another grant of the same program and agency within 31 days. The page takes them as money moved between grants. The match is a sign, so the page checked the {MC['checked']} largest, {mc_cover}% of those dollars, against the federal record of each transaction: in {MC['same_recipient']} of them ({mc_same}% of the dollars checked) both grants belong to the same recipient and carry the same program from one grant to the next. In the other {MC['checked'] - MC['same_recipient']} the record does not give the same recipient, so they are not confirmed. The remaining {MC['pairs'] - MC['checked']} were not checked. {mc_apart}% of these dollars are in programs already shown apart, so they would not be in the main figure in any case. None is in a figure of this section.", f"{num(BC['moves'])} reducciones, ${mil(BC['moved'])} millones, tienen un aumento igual en otra subvención del mismo programa y agencia en un plazo de 31 días. La página las toma como dinero movido entre subvenciones. La coincidencia es un indicio, así que la página verificó las {MC['checked']} más grandes, el {mc_cover}% de esos dólares, contra el registro federal de cada transacción: en {MC['same_recipient']} de ellas (el {mc_same}% de los dólares verificados) las dos subvenciones son del mismo recipiente y pasan el mismo programa de una subvención a la siguiente. En las otras {MC['checked'] - MC['same_recipient']} el registro no da el mismo recipiente, así que no están confirmadas. Las {MC['pairs'] - MC['checked']} restantes no se verificaron. El {mc_apart}% de estos dólares está en programas que ya se muestran aparte, así que no entrarían en la cifra principal en ningún caso. Ninguna está en una cifra de esta sección.")}</div>
    <div class="note caution"><b>{t("Never add the two measures.", "Nunca sume las dos medidas.")}</b> {t("The grants that ended with a balance not paid out and the grants with a net reduction overlap, and they cover different years. Each answers its own question.", "Las subvenciones que terminaron con saldo sin desembolsar y las subvenciones con reducción neta se solapan, y cubren años distintos. Cada una contesta su propia pregunta.")}</div>
  </section>

  <section class="block" id="findings" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">fact_check</span>{t("6 · Audit findings that repeat", "6 · Hallazgos de auditoría que se repiten")}</h2>
    <p class="pm-p">{t(f"Every body that spends $750,000 or more of federal money in a year must have a single audit ($1,000,000 for fiscal years that begin on or after October 1, 2024). The auditor reports each problem found in a federal program as a finding, and says whether the same finding was in the audit before. From audit year {a0} to {a_done}, bodies in Puerto Rico filed {num(af_audits)} single audits; {num(af_with)} had at least one finding. Of the {num(af_find)} findings, {num(af_rep)} ({af_share}%) were repeated. The share stayed between {af_lo}% and {af_hi}% every year.", f"Toda entidad que gasta $750,000 o más de dinero federal en un año tiene que hacerse una auditoría única ($1,000,000 en los años fiscales que comienzan el 1 de octubre de 2024 o después). El auditor informa cada problema que encuentra en un programa federal como un hallazgo, y dice si el mismo hallazgo estaba en la auditoría anterior. Del año de auditoría {a0} al {a_done}, las entidades de Puerto Rico radicaron {num(af_audits)} auditorías únicas; {num(af_with)} tuvieron al menos un hallazgo. De los {num(af_find)} hallazgos, {num(af_rep)} ({af_share}%) fueron repetidos. La proporción se mantuvo entre {af_lo}% y {af_hi}% todos los años.")}</p>
    <div class="note caution"><b>{t("A finding is not a loss.", "Un hallazgo no es una pérdida.")}</b> {t("A finding says a rule was not followed or a control was weak. It does not say money was misused or taken back, and many findings are small. The page counts findings; it does not weigh them. Questioned costs appear only as a yes or no: the source publishes no amount.", "Un hallazgo dice que no se siguió una regla o que un control era débil. No dice que el dinero se usó mal ni que se retiró, y muchos hallazgos son menores. La página cuenta hallazgos; no los pondera. Los costos cuestionados aparecen solo como un sí o un no: la fuente no publica ningún monto.")}</div>
    <div class="note"><b>{t("Why repeated findings matter.", "Por qué importan los hallazgos repetidos.")}</b> {t("A repeated finding is the closest open measure of whether a problem found one year was corrected by the next. It does not say why it was not: some corrections take more than a year.", "Un hallazgo repetido es la medida abierta más cercana a si un problema encontrado un año se corrigió para el siguiente. No dice por qué no se corrigió: algunas correcciones toman más de un año.")}</div>

    <h3 class="uf-h3">{t("By audit year", "Por año de auditoría")}</h3>
    <p class="pm-p">{t(f"From {a0} to {a_done}, {num(af_late)} of the {num(af_audits)} audits ({round(100 * af_late / af_audits)}%) were filed after the day they were due. Years marked * are still arriving, so their counts will grow.", f"De {a0} a {a_done}, {num(af_late)} de las {num(af_audits)} auditorías ({round(100 * af_late / af_audits)}%) se radicaron después del día en que vencían. Los años marcados con * todavía están llegando, así que sus conteos van a crecer.")}</p>
    <div class="note"><b>{t("How late is measured.", "Cómo se mide la tardanza.")}</b> {t("An audit is due nine months after the fiscal year ends (2 CFR 200.512). The page adds the months the federal government gave during COVID-19: six more for audits that were due from March 30 to June 30, 2020, three more for those due from July 31 to September 30, 2020, and six more for fiscal years that ended through June 30, 2021 and had not been filed by March 19, 2021 (OMB memoranda M-20-26 and M-21-20). The day of filing is the day the audit was submitted to the Clearinghouse. One limit of the rule cannot be applied: an audit is also due 30 days after the body receives the auditor's report, if that comes first, and the source does not have that day. Extensions a federal agency gave to one body are not in the source either.", "Una auditoría vence nueve meses después del cierre del año fiscal (2 CFR 200.512). La página suma los meses que dio el gobierno federal durante el COVID-19: seis más para las auditorías que vencían del 30 de marzo al 30 de junio de 2020, tres más para las que vencían del 31 de julio al 30 de septiembre de 2020, y seis más para los años fiscales que cerraron hasta el 30 de junio de 2021 y no se habían radicado al 19 de marzo de 2021 (memorandos M-20-26 y M-21-20 de la OMB). El día de radicación es el día en que la auditoría se sometió al Clearinghouse. Un límite de la regla no se puede aplicar: una auditoría también vence 30 días después de que la entidad recibe el informe del auditor, si eso ocurre primero, y la fuente no tiene ese día. Las extensiones que una agencia federal le dio a una entidad tampoco están en la fuente.")}</div>
    <div class="note"><b>{t("The yearly counts are not fully comparable from 2025.", "Los conteos anuales no son del todo comparables desde 2025.")}</b> {t("With the threshold at $1,000,000, fewer bodies must have an audit, so the number of audits can fall for that reason alone.", "Con el umbral en $1,000,000, menos entidades tienen que hacerse una auditoría, así que el número de auditorías puede bajar solo por esa razón.")}</div>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Single audits of bodies in Puerto Rico and their findings, by audit year", "Auditorías únicas de entidades de Puerto Rico y sus hallazgos, por año de auditoría")}</caption>
      {head((t("Audit year", "Año de auditoría"), ""), (t("Audits", "Auditorías"), N), (t("With findings", "Con hallazgos"), N), h_find, h_rep, h_share, h_mw, h_qc, (t("Filed late", "Radicadas tarde"), N), (t("Median months to filing", "Mediana de meses hasta la radicación"), N))}
      <tbody>
{af_y_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("By kind of body", "Por clase de entidad")}</h3>
    <p class="pm-p">{t(f"Audit years {a0} to {a_done}, by the kind of body the Clearinghouse records; the years still arriving are left out. Among local bodies, the governments of the 78 municipios are counted apart from the rest, which are mostly public housing projects, consortia and municipal enterprises. No body is named.", f"Años de auditoría {a0} a {a_done}, por la clase de entidad que registra el Clearinghouse; los años que todavía están llegando se dejan fuera. Entre las entidades locales, los gobiernos de los 78 municipios se cuentan aparte de las demás, que son sobre todo proyectos de vivienda pública, consorcios y empresas municipales. No se nombra ninguna entidad.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t("Findings by kind of audited body", "Hallazgos por clase de entidad auditada")}</caption>
      {head((t("Kind of body", "Clase de entidad"), ""), (t("Audits", "Auditorías"), N), h_find, h_rep, h_share, h_mw, h_qc)}
      <tbody>
{af_k_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("By type of compliance requirement", "Por tipo de requisito de cumplimiento")}</h3>
    <p class="pm-p">{t(f"Every finding names the rule that was not followed, by the types of the federal Compliance Supplement. Audit years {a0} to {a_done}. A finding counts once in each type the auditor gave it, so the rows add up to more than the findings. {REQ_TXT[rq_top[0]]} is the most common: {num(rq_top[2])} findings, {rq_share}% of all. The share repeated shows where the same problem comes back, which is where help to correct it would reach most findings. Frequent is not the same as serious: {REQ_TXT[rq_top[0]]} has {num(rq_top[2])} findings and only {num(rq_top[5])} with questioned costs, while questioned costs gather in {REQ_TXT[rq_qc[0][0]]} ({num(rq_qc[0][5])}) and {REQ_TXT[rq_qc[1][0]]} ({num(rq_qc[1][5])}).", f"Cada hallazgo nombra la regla que no se siguió, por los tipos del Suplemento de Cumplimiento federal. Años de auditoría {a0} a {a_done}. Un hallazgo cuenta una vez en cada tipo que le dio el auditor, así que las filas suman más que los hallazgos. {REQ_ES(rq_top[0])} es el más común: {num(rq_top[2])} hallazgos, el {rq_share}% del total. La proporción repetida muestra dónde vuelve el mismo problema, que es donde la ayuda para corregirlo alcanzaría más hallazgos. Frecuente no es lo mismo que grave: {REQ_ES(rq_top[0])} tiene {num(rq_top[2])} hallazgos y solo {num(rq_top[5])} con costos cuestionados, mientras que los costos cuestionados se concentran en {REQ_ES(rq_qc[0][0]).lower()} ({num(rq_qc[0][5])}) y {REQ_ES(rq_qc[1][0]).lower()} ({num(rq_qc[1][5])}).")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t(f"Findings by type of compliance requirement, audit years {a0} to {a_done}", f"Hallazgos por tipo de requisito de cumplimiento, años de auditoría {a0} a {a_done}")}</caption>
      {head((t("Type of requirement", "Tipo de requisito"), ""), h_find, h_rep, h_share, h_mw, h_qc)}
      <tbody>
{af_r_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("By federal agency", "Por agencia federal")}</h3>
    <p class="pm-p">{t("The agency is the federal agency whose program the finding is about. A finding that touches programs of two agencies counts in both, so the rows add up to more than the findings. The years still arriving are left out, as in every table of this section but the one by year.", "La agencia es la agencia federal del programa al que se refiere el hallazgo. Un hallazgo que toca programas de dos agencias cuenta en las dos, así que las filas suman más que los hallazgos. Los años que todavía están llegando se dejan fuera, como en todas las tablas de esta sección menos la de por año.")}</p>
    <div class="card pm-tablebox uf-all"><table class="pm-table uf-table">
      <caption>{t(f"Findings by federal agency of the program, audit years {a0} to {a_done}", f"Hallazgos por agencia federal del programa, años de auditoría {a0} a {a_done}")}</caption>
      {head((t("Federal agency", "Agencia federal"), ""), h_find, h_rep, h_share, h_mw, h_qc)}
      <tbody>
{af_a_rows}
      </tbody>
    </table></div>

    <h3 class="uf-h3">{t("By program", "Por programa")}</h3>
    <p class="pm-p">{t(f"The {TOP} programs with most findings, of {len(A['listings'])} programs with at least one. A finding counts once in each program it touches. Programs with many audited bodies have more findings, so read the share repeated next to the count.", f"Los {TOP} programas con más hallazgos, de {len(A['listings'])} programas con al menos uno. Un hallazgo cuenta una vez en cada programa que toca. Los programas con muchas entidades auditadas tienen más hallazgos, así que lea la proporción repetida junto al conteo.")}</p>
    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t(f"Programs by number of findings, audit years {a0} to {a_done}", f"Programas por número de hallazgos, años de auditoría {a0} a {a_done}")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_find, h_rep, h_share, h_mw, h_qc)}
      <tbody>
{af_top}
      </tbody>
    </table></div>
    <details class="uf-more"><summary>{t(f"See the other {af_rest_n} programs with findings", f"Ver los otros {af_rest_n} programas con hallazgos")}</summary>
    <div class="card pm-tablebox"><table class="pm-table uf-table">
      <caption>{t("The other programs with findings, in the same order", "Los otros programas con hallazgos, en el mismo orden")}</caption>
      {head((t("Listing", "Listado"), ""), (t("Program", "Programa"), ""), (t("Federal agency", "Agencia federal"), ""), h_find, h_rep, h_share, h_mw, h_qc)}
      <tbody>
{af_rest}
      </tbody>
    </table></div></details>
  </section>

  <section class="block" id="rebuilt" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">payments</span>{t("Five grants rebuilt, one by one", "Cinco subvenciones reconstruidas, una por una")}</h2>
    <p class="pm-p">{t(f"The page follows five large grants through everything the open record gives: each change of the amount obligated and each year's payments. It is a test of the source: how far can a balance on record be trusted? Its conclusion opens this page.",
                       f"La página sigue cinco subvenciones grandes en todo lo que ofrece el registro abierto: cada cambio del monto obligado y los pagos de cada año. Es una prueba de la fuente: ¿cuánto se puede confiar en un saldo del registro? Su conclusión abre esta página.")}</p>
    <div class="note"><b>{t("How the five were chosen.", "Cómo se escogieron las cinco.")}</b> {t(f"By a rule, not by hand, on {rb_read_en}. Among the 300 largest grants signed in each federal fiscal year from 2020 to 2024 that ended more than a year before, the rule takes the grant with the largest balance on record of each program, and then the first five programs. It orders by the balance of one grant, so it does not follow the order of section 2, which adds every grant of a program. Three of the five are the largest grants of the first three programs of section 2. The fourth program there, water and waste systems for rural communities, is made of {water_n} smaller grants, none with a balance as large as these. CHIP was first in section 2 when the five were chosen; it is now shown apart in section 4 because of what this test found. The rule has no floor for the share not paid out: the Education Stabilization Fund grant is {esser_paid}% paid, so it is not among the grants of sections 1 to 4, and it is here because its balance in dollars is large.",
                       f"Por una regla, no a mano, el {rb_read_es}. Entre las 300 subvenciones más grandes firmadas en cada año fiscal federal de 2020 a 2024 que terminaron más de un año antes, la regla toma la subvención con el mayor saldo en el registro de cada programa, y después los primeros cinco programas. Ordena por el saldo de una sola subvención, así que no sigue el orden de la sección 2, que suma todas las subvenciones de un programa. Tres de las cinco son las subvenciones más grandes de los primeros tres programas de la sección 2. El cuarto programa allí, sistemas de agua y desperdicios para comunidades rurales, se compone de {water_n} subvenciones más pequeñas, ninguna con un saldo tan grande como estas. CHIP era el primero de la sección 2 cuando se escogieron las cinco; ahora se muestra aparte en la sección 4 por lo que encontró esta prueba. La regla no tiene un mínimo para la proporción sin desembolsar: la subvención del Fondo de Estabilización Educativa está pagada en un {esser_paid}%, así que no está entre las subvenciones de las secciones 1 a 4, y está aquí porque su saldo en dólares es grande.")}</div>
    <div class="note"><b>{t("What the five show.", "Lo que muestran las cinco.")}</b> {t(f"In {rb_late} of the {rb_n}, more than half of everything paid was paid after the fiscal year of the end date. In one, payments stop in the record two years before the grant ended. In one, the total paid went down. None of the five has a closing date, an approved extension or a decision of the federal agency in the record: USAspending does not publish them. Under each grant the page says what it would take to know its real status. None of it is in open data.",
                       f"En {rb_late} de las {rb_n}, más de la mitad de todo lo pagado se pagó después del año fiscal de la fecha de fin. En una, los pagos se detienen en el registro dos años antes de que terminara la subvención. En una, el total pagado bajó. Ninguna de las cinco tiene en el registro una fecha de cierre, una extensión aprobada o una decisión de la agencia federal: USAspending no las publica. Debajo de cada subvención la página dice qué haría falta para conocer su estado real. Nada de eso está en datos abiertos.")}</div>
{rb_cards}
    <p class="pm-small">{t("The recipient of each grant is not read and no grant number is published; a grant is told apart by its program, its federal agency and its dates. Payments are the ones the federal agency reported to USAspending for each fiscal year, and they add up to the grant's total paid out on record.",
                           "No se lee quién recibió cada subvención ni se publica ningún número de subvención; una subvención se distingue por su programa, su agencia federal y sus fechas. Los pagos son los que la agencia federal informó a USAspending para cada año fiscal, y suman el total desembolsado de la subvención en el registro.")}</p>
  </section>

  <section class="block" id="limits" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">help</span>{t("What this page cannot answer", "Lo que esta página no puede contestar")}</h2>
    <div class="note"><b>{t("What open data cannot answer.", "Lo que los datos abiertos no pueden contestar.")}</b> {t("Why a balance was not used, what services were not delivered, and how much Commonwealth money replaced a federal payment that was denied. No public data source has these.", "Por qué no se usó un saldo, qué servicios no se dieron y cuánto dinero del Gobierno de Puerto Rico reemplazó un pago federal denegado. Ninguna fuente pública de datos tiene esto.")}</div>
  </section>

  <section class="block" id="method" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("Stage and basis.", "Etapa y base.")}</b> {t(f"Obligated and paid out by the federal government, by grant; reported in USAspending, not audited. Grants whose period began in federal fiscal years {y0} to {y1} (October to September), with place of performance Puerto Rico.", f"Obligado y desembolsado por el gobierno federal, por subvención; informado en USAspending, no auditado. Subvenciones cuyo período comenzó en los años fiscales federales {y0} a {y1} (de octubre a septiembre), con lugar de ejecución en Puerto Rico.")}</div>
    <div class="note"><b>{t("The grants read.", "Las subvenciones leídas.")}</b> {t(f"A grant began on the start date of its period of performance, and the page reads the grants that began in federal fiscal years {y0} to {y1}. That date is not the day the grant was signed, which can be earlier or later; USAspending's search works by the day each action was signed, so it also returns older grants that were only amended in those years; those {num(T['older_left_out'])} grants are left out, because USAspending has no payments for them before fiscal year 2020.", f"Una subvención comenzó en la fecha de inicio de su período de ejecución, y la página lee las subvenciones que comenzaron en los años fiscales federales {y0} a {y1}. Esa fecha no es el día en que se firmó la subvención, que puede ser antes o después; la búsqueda de USAspending se basa en el día en que se firmó cada acción, así que también devuelve subvenciones más viejas que solo se enmendaron en esos años; esas {num(T['older_left_out'])} subvenciones se dejan fuera, porque USAspending no tiene sus pagos anteriores al año fiscal 2020.")}</div>
    <div class="note"><b>{t("Ended.", "Terminada.")}</b> {t(f"A grant's end date closes its period of performance. The data were read on {read_en}, and a grant counts as ended when its end date is before {before_en}, more than one year earlier. The one-year line follows the closeout rule (2 CFR 200.344): the recipient has 120 days to pay its bills and send its reports (90 days for grants made before November 12, 2020), and the agency should make every effort to close the grant within a year. Passing that line does not show that the balance was lost: the time to pay out can be extended, and closing is often late on the federal side.", f"La fecha de cierre de una subvención termina su período de ejecución. Los datos se leyeron el {read_es}, y una subvención cuenta como terminada cuando su fecha de cierre es anterior al {before_es}, más de un año antes. La línea de un año sigue la regla de cierre (2 CFR 200.344): quien recibe la subvención tiene 120 días para pagar sus cuentas y enviar sus informes (90 días en las subvenciones otorgadas antes del 12 de noviembre de 2020), y la agencia debe hacer todo esfuerzo por cerrar la subvención dentro de un año. Pasar esa línea no demuestra que el saldo se haya perdido: el tiempo para desembolsar se puede extender, y el cierre muchas veces se atrasa del lado federal.")}</div>
    <div class="note"><b>{t("Balance not paid out.", "Saldo sin desembolsar.")}</b> {t(f"The amount obligated minus what the federal Treasury has paid out, never below zero. A grant is counted when its balance is at least 5% of the grant and at least $1,000. {num(T['no_outlay'])} ended grants (${mil(T['no_outlay_obligated'])} million) report no payment at all; they are shown apart in section 4, because a blank is not a zero.", f"El monto obligado menos lo que el Tesoro federal ha desembolsado, nunca menos de cero. Una subvención se cuenta cuando su saldo es al menos el 5% de la subvención y al menos $1,000. {num(T['no_outlay'])} subvenciones terminadas (${mil(T['no_outlay_obligated'])} millones) no informan ningún pago; se muestran aparte en la sección 4, porque un espacio en blanco no es un cero.")}</div>
    <div class="note"><b>{t("Net reduction.", "Reducción neta.")}</b> {t(f"For money taken back, the page reads every transaction on grants with place of performance Puerto Rico from federal fiscal year {b0} to {b1}: {num(BC['transactions'])} transactions on {num(BC['awards'])} grants. A negative transaction is a de-obligation. For each grant, the transactions of one day count as one change; the net reduction is the highest level the grant reached in the period minus the level where it ended. Grants with less than $1,000 are left out.", f"Para el dinero retirado, la página lee todas las transacciones de las subvenciones con lugar de ejecución en Puerto Rico del año fiscal federal {b0} al {b1}: {num(BC['transactions'])} transacciones en {num(BC['awards'])} subvenciones. Una transacción negativa es una desobligación. En cada subvención, las transacciones de un mismo día cuentan como un solo cambio; la reducción neta es el nivel más alto que alcanzó la subvención en el período menos el nivel donde terminó. Las subvenciones con menos de $1,000 se dejan fuera.")}</div>
    <div class="note"><b>{t("Reductions matched by an equal increase.", "Reducciones que coinciden con un aumento igual.")}</b> {t(f"When a reduction on one grant has an equal increase on another grant of the same program and agency within 31 days, the page takes it as money moved between grants and leaves it out of the net reductions: {num(BC['moves'])} reductions, ${mil(BC['moved'])} million. The match is a sign, not a confirmation. The page checked the largest ones against the federal record of each transaction; section 5 gives the result. They are in no total.", f"Cuando una reducción en una subvención tiene un aumento igual en otra subvención del mismo programa y agencia dentro de 31 días, la página lo toma como dinero movido entre subvenciones y lo deja fuera de las reducciones netas: {num(BC['moves'])} reducciones, ${mil(BC['moved'])} millones. La coincidencia es un indicio, no una confirmación. La página verificó las más grandes contra el registro federal de cada transacción; la sección 5 da el resultado. No están en ningún total.")}</div>
    <div class="note"><b>{t("Audit findings.", "Hallazgos de auditoría.")}</b> {t(f"The page reads every single audit filed by a body in Puerto Rico from audit year {a0} in the Federal Audit Clearinghouse: {num(A['totals']['audits'])} audits. The source lists a finding once for each award line it touches; here a finding is counted once per audit, and it is repeated, a material weakness or has questioned costs when any of its lines says so. Bodies are counted by the kind the source records and are never named.", f"La página lee todas las auditorías únicas radicadas por entidades de Puerto Rico desde el año de auditoría {a0} en el Federal Audit Clearinghouse: {num(A['totals']['audits'])} auditorías. La fuente lista un hallazgo una vez por cada línea de adjudicación que toca; aquí un hallazgo se cuenta una vez por auditoría, y es repetido, debilidad material o tiene costos cuestionados cuando alguna de sus líneas lo dice. Las entidades se cuentan por la clase que registra la fuente y nunca se nombran.")}</div>
    <div class="note"><b>{t("What the page leaves out.", "Lo que la página deja fuera.")}</b> {t("Contracts, loans and direct payments to people. Grants that began before fiscal year 2020, because USAspending has no payments for them. The name of any recipient: this step counts by federal agency and program only.", "Contratos, préstamos y pagos directos a personas. Subvenciones que comenzaron antes del año fiscal 2020, porque USAspending no tiene sus pagos. El nombre de cualquier recipiente: este paso cuenta solo por agencia federal y por programa.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The method, the tests and the code are in docs/unused-funds.md of the project repository. The files data/unused_funds.json, data/taken_back.json and data/audit_findings.json have every program line.", "El método, las pruebas y el código están en docs/unused-funds.md del repositorio del proyecto. Los archivos data/unused_funds.json, data/taken_back.json y data/audit_findings.json tienen todas las líneas de programas.")}</div>
    <p class="pm-p"><a href="data/unused_funds.json" download>{t("Download the data on balances not paid out (JSON)", "Descargar los datos de saldos sin desembolsar (JSON)")}</a> · <a href="data/taken_back.json" download>{t("Download the data on money taken back (JSON)", "Descargar los datos de dinero retirado (JSON)")}</a> · <a href="data/audit_findings.json" download>{t("Download the data on audit findings (JSON)", "Descargar los datos de hallazgos de auditoría (JSON)")}</a></p>
  </section>

  <section class="block" id="sources" data-t-wait>
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("USAspending.gov (US Department of the Treasury).", "USAspending.gov (Departamento del Tesoro de EE. UU.).")}</b> {t(f"Award search: grants with place of performance Puerto Rico, found by the federal fiscal year in which each action was signed, with the start date, the amount obligated, the total outlays and the end date of each. Read on {read_en}. US Government work, public domain.", f"Búsqueda de adjudicaciones: subvenciones con lugar de ejecución en Puerto Rico, halladas por el año fiscal federal en que se firmó cada acción, con la fecha de inicio, el monto obligado, los desembolsos totales y la fecha de cierre de cada una. Leído el {read_es}. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("USAspending.gov, transactions.", "USAspending.gov, transacciones.")}</b> {t(f"Transaction search: every change to the amount obligated to a grant with place of performance Puerto Rico, by action date, federal fiscal years {b0} to {b1}. US Government work, public domain.", f"Búsqueda de transacciones: cada cambio al monto obligado de una subvención con lugar de ejecución en Puerto Rico, por fecha de la acción, años fiscales federales {b0} a {b1}. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Federal Audit Clearinghouse (US General Services Administration).", "Federal Audit Clearinghouse (Administración de Servicios Generales de EE. UU.).")}</b> {t(f"The single audits filed by bodies in Puerto Rico, their findings and the award lines with a finding, audit years from {a0}. Read on {A['read']}. US Government work, public domain.", f"Las auditorías únicas radicadas por entidades de Puerto Rico, sus hallazgos y las líneas de adjudicación con hallazgos, años de auditoría desde {a0}. Leído el {A['read']}. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Code of Federal Regulations, 2 CFR 200.344.", "Código de Regulaciones Federales, 2 CFR 200.344.")}</b> {t("The closeout rule: the days a recipient has to draw down and report after a grant ends, and the time the agency has to close it.", "La regla de cierre: los días que tiene el recipiente para retirar el dinero e informar después de que termina una subvención, y el tiempo que tiene la agencia para cerrarla.")}</div>
    <div class="note"><b>{t("Federal decisions of 2025.", "Decisiones federales de 2025.")}</b> {t("Public health grants: the order of May 16, 2025 of the federal court in Rhode Island in Colorado v. Department of Health and Human Services (case 1:25-cv-00121), which describes the terminations of March 24, 2025 and covers only the States that sued. Education Stabilization Fund: the letters of the Secretary of Education to the States of March 28, 2025 and June 26, 2025, and the Congressional Research Service note IF12978 of July 3, 2025, which gives the dates of the extensions and lists Puerto Rico among those that had one.", "Subvenciones de salud pública: la orden del 16 de mayo de 2025 del tribunal federal de Rhode Island en Colorado v. Department of Health and Human Services (caso 1:25-cv-00121), que describe las terminaciones del 24 de marzo de 2025 y cubre solo a los estados que demandaron. Fondo de Estabilización Educativa: las cartas de la Secretaria de Educación federal a los estados del 28 de marzo de 2025 y del 26 de junio de 2025, y la nota IF12978 del Servicio de Investigación del Congreso del 3 de julio de 2025, que da las fechas de las extensiones y lista a Puerto Rico entre los que tenían una.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Federal grants: balances, reductions and audit findings, PR Data Observatory, USAspending data read on {read_en} (draft). Data: USAspending.gov.", f"Foundation for Puerto Rico, Área de conocimiento: Subvenciones federales: saldos, reducciones y hallazgos de auditoría, Observatorio de Datos de PR, datos de USAspending leídos el {read_es} (borrador). Datos: USAspending.gov.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/unused_funds.js?v=1"></script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*)</(?:div|p)>", page):
        lead, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split())
        ES[key] = f"<b>{html.escape(ES[lead], quote=False)}</b> {html.escape(ES[body], quote=False)}"
        ES.pop(lead, None)
        ES.pop(body, None)
    (ROOT / "site" / "unused-funds.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Federal funds returned and unused page of the Knowledge Area (unused-funds.html). Written by docs/analysis/unused-funds-2026-11/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "unused_funds.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/unused-funds.html and i18n_src/es/unused_funds.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
