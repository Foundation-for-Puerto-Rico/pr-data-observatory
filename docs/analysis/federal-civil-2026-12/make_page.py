"""Writes the Knowledge Area page "Federal civil cases" (site/federal-civil-cases.html) and its Spanish (i18n_src/es/fedcivil.json).

  python docs/analysis/federal-civil-2026-12/make_page.py   read site/data/federal_civil.json (python federal_civil.py makes it); write the page
                                                             and the Spanish of the page. Then run python i18n.py.

The civil cases filed each year since 1988 in the U.S. District Court for the District of Puerto Rico, by nature of suit and by basis of
jurisdiction, counted from the Federal Judicial Center's Integrated Database (docs/federal-civil.md). Counts for Puerto Rico as a whole: no
names, no case numbers and nothing by municipio. The page has no script of its own: the chart and the tables are drawn here, and every figure
in the text is read from the data file. It follows the pattern of the page "SSI and Puerto Rico" (docs/analysis/ssi-2026-12/make_page.py): every
string is written once, as an (English, Spanish) pair. Prepared with Claude (AI) for FPR, 2026-12-11.
"""
import html
import json
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}
SHARED = json.loads((ROOT / "i18n_src" / "es" / "ssi.json").read_text(encoding="utf-8"))   # the top bar and the common headings: the same Spanish as the other area pages
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

GROUPS = [   # the nature of suit, in the order of the table: key of the data file, name, what it holds
    ("torts", ("Personal injury and property damage", "Daños a personas o a la propiedad"),
     ("Claims for an injury or for damage: accidents, medical malpractice, product liability and others.", "Reclamaciones por una lesión o por daños: accidentes, impericia médica, responsabilidad por productos y otras.")),
    ("civil_rights", ("Civil rights", "Derechos civiles"),
     ("Employment, housing, disability, voting and other civil rights claims.", "Reclamaciones de empleo, vivienda, discapacidad, voto y otros derechos civiles.")),
    ("foreclosure", ("Foreclosure", "Ejecución de hipoteca"),
     ("A lender asks the court to sell a property to collect a mortgage debt.", "Un acreedor le pide al tribunal vender una propiedad para cobrar una deuda hipotecaria.")),
    ("contract", ("Contracts", "Contratos"),
     ("Insurance, shipping, loans, student loans and other contract claims.", "Seguros, transporte marítimo, préstamos, préstamos estudiantiles y otras reclamaciones de contratos.")),
    ("prisoner", ("Petitions by people in prison or detention", "Peticiones de personas confinadas o detenidas"),
     ("Requests to review a sentence or a detention, and claims about prison conditions.", "Solicitudes para revisar una sentencia o una detención, y reclamaciones sobre las condiciones de confinamiento.")),
    ("social_security", ("Social Security", "Seguro Social"),
     ("A person asks the court to review a decision on Social Security benefits.", "Una persona le pide al tribunal revisar una decisión sobre beneficios del Seguro Social.")),
    ("labor", ("Labor", "Asuntos laborales"),
     ("Wages and hours, labor relations, employee benefit plans and family leave.", "Salarios y horas, relaciones obrero-patronales, planes de beneficios para empleados y licencia familiar.")),
    ("forfeiture", ("Forfeiture and penalties", "Confiscaciones y penalidades"),
     ("The government asks to keep property tied to an offense, or to collect a penalty.", "El gobierno pide quedarse con propiedad vinculada a un delito, o cobrar una penalidad.")),
    ("property_rights", ("Copyright, patents and trademarks", "Derechos de autor, patentes y marcas"),
     ("Disputes over intellectual property.", "Disputas sobre propiedad intelectual.")),
    ("bankruptcy", ("Bankruptcy appeals", "Apelaciones de quiebra"),
     ("Appeals of bankruptcy court decisions, and matters taken out of the bankruptcy court.", "Apelaciones de decisiones del tribunal de quiebras, y asuntos retirados del tribunal de quiebras.")),
    ("real_property", ("Other real property", "Otros casos de bienes raíces"),
     ("Land condemnation, leases, title to land and other property claims.", "Expropiaciones, arrendamientos, títulos de terrenos y otras reclamaciones de propiedad.")),
    ("tax", ("Federal tax suits", "Pleitos de contribuciones federales"),
     ("Disputes over federal taxes.", "Disputas sobre contribuciones federales.")),
    ("immigration", ("Immigration", "Inmigración"),
     ("Naturalization and other immigration matters.", "Naturalización y otros asuntos de inmigración.")),
    ("other", ("Other federal statutes", "Otras leyes federales"),
     ("Every other case: consumer credit, banking, the environment, securities, antitrust and other laws.", "Todos los demás casos: crédito al consumidor, banca, ambiente, valores, monopolios y otras leyes.")),
]
JURIS = [
    ("federal_question", ("A question of federal law", "Una cuestión de derecho federal"),
     ("The claim rests on the Constitution or on a federal law.", "La reclamación se basa en la Constitución o en una ley federal.")),
    ("diversity", ("Parties from different states or countries", "Partes de distintos estados o países"),
     ("A claim under state or Puerto Rico law for more than $75,000 between parties from different places (diversity of citizenship).",
      "Una reclamación bajo las leyes de un estado o de Puerto Rico por más de $75,000 entre partes de distintos lugares (diversidad de ciudadanía).")),
    ("us_defendant", ("The United States is the defendant", "Estados Unidos es la parte demandada"),
     ("Someone sues the federal government or one of its agencies.", "Alguien demanda al gobierno federal o a una de sus agencias.")),
    ("us_plaintiff", ("The United States is the plaintiff", "Estados Unidos es la parte demandante"),
     ("The federal government or one of its agencies sues.", "El gobierno federal o una de sus agencias demanda.")),
]


def t(en, es=None):
    key = " ".join(en.split())
    es = SHARED[key] if es is None else es
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def n(v):
    return f"{v:,}"


def pct(a, b):
    return f"{100 * a / b:.0f}%"


def chart(years, total, fore):
    """A static stacked bar chart, drawn here: the cases filed each year, foreclosures on top of the other cases. No script."""
    W, H, top, bot, left, right = 680, 270, 14, 30, 44, 8
    vmax = 2500
    ph = H - top - bot
    bw = (W - left - right) / len(years)
    out = []
    for g in range(0, vmax + 1, 500):
        y = H - bot - ph * g / vmax
        out.append(f'<line class="fc-grid" x1="{left}" x2="{W - right}" y1="{y:.1f}" y2="{y:.1f}"/><text class="fc-ax fc-ax-y" x="{left - 6}" y="{y + 4:.1f}">{n(g)}</text>')
    for i, (y, v, f) in enumerate(zip(years, total, fore)):
        x = left + i * bw + bw * 0.14
        w = bw * 0.72
        h_all, h_f = ph * v / vmax, ph * f / vmax
        y_all = H - bot - h_all
        out.append(f'<g><title>{y}: {n(v)} ({n(f)})</title><rect class="fc-bar-a" x="{x:.1f}" y="{y_all + h_f:.1f}" width="{w:.1f}" height="{h_all - h_f:.1f}"/>'
                   f'<rect class="fc-bar-b" x="{x:.1f}" y="{y_all:.1f}" width="{w:.1f}" height="{h_f:.1f}"/></g>')
        if (years[-1] - y) % 4 == 0:   # every fourth year, counted back from the last
            out.append(f'<text class="fc-ax" x="{x + w / 2:.1f}" y="{H - bot + 16}">{y}</text>')
    out.append(f'<line class="fc-base" x1="{left}" x2="{W - right}" y1="{H - bot}" y2="{H - bot}"/>')
    return W, H, "".join(out)


def build():
    D = json.loads((ROOT / "site" / "data" / "federal_civil.json").read_text(encoding="utf-8"))
    C, R = D["columns"], D["rows"]
    col = lambda k: [r[C.index(k)] for r in R]
    years, filed, fore = col("year"), col("filed"), col("foreclosure")
    y0, y1 = years[0], years[-1]
    if [y0, y1] != D["years"] or len(years) != y1 - y0 + 1:
        raise SystemExit("make_page: the years of the file are not a full run")
    d0 = y1 - 9                                    # the last ten years
    last10 = lambda k: sum(v for y, v in zip(years, col(k)) if y >= d0)
    allyrs = lambda k: sum(col(k))
    T10, TALL, TY = last10("filed"), allyrs("filed"), filed[-1]
    if sum(last10(k) for k, _, _ in GROUPS) != T10 or sum(last10(k) for k, _, _ in JURIS) != T10:
        raise SystemExit("make_page: the groups or the bases of jurisdiction of the page do not add up to the cases filed")
    hi = max(range(len(years)), key=lambda i: filed[i])
    lo = min(range(len(years)), key=lambda i: filed[i])
    f2 = sorted(range(len(years)), key=lambda i: -fore[i])[:2]   # the two years with the most foreclosures
    f2 = sorted(f2)
    if any(fore[i] / filed[i] < 0.4 for i in f2) or f2[1] - f2[0] != 1:
        raise SystemExit("make_page: the two years with the most foreclosures are no longer consecutive years with 40% or more of the cases; rewrite section 1")
    rest_max = max(fore[i] for i in range(len(years)) if i not in f2)
    top3 = sorted(GROUPS, key=lambda g: -last10(g[0]))[:3]
    as_en, as_es = day(D["as_of"])
    W, H, svg = chart(years, filed, fore)
    ref = (ROOT / "site" / "ssi.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"gavel", "bar_chart", "category", "balance", "warning", "info", "menu_book", "account_tree", "dark_mode", "explore", "grid_view", "light_mode", "school", "map"})

    def rows_of(items):
        out = []
        for k, (en, es), (den, des) in items:
            out.append(f'<tr><th scope="row">{t(en, es)}<small class="fc-what">{t(den, des)}</small></th><td class="num">{n(col(k)[-1])}</td>'
                       f'<td class="num">{n(last10(k))}</td><td class="num">{pct(last10(k), T10)}</td><td class="num">{n(allyrs(k))}</td></tr>')
        out.append(f'<tr class="hd-pr"><th scope="row">{t("Total")}</th><td class="num">{n(TY)}</td><td class="num">{n(T10)}</td><td class="num">100%</td><td class="num">{n(TALL)}</td></tr>')
        return "\n      ".join(out)

    head = (f'<thead><tr><th scope="col"></th><th scope="col" class="num">{y1}</th><th scope="col" class="num">{t(f"{d0} to {y1}", f"{d0} a {y1}")}</th>'
            f'<th scope="col" class="num">{t(f"Share, {d0} to {y1}", f"Parte, {d0} a {y1}")}</th><th scope="col" class="num">{t(f"{y0} to {y1}", f"{y0} a {y1}")}</th></tr></thead>')
    year_rows = "".join(f'<tr><th scope="row">{y}</th><td class="num">{n(v)}</td><td class="num">{n(f)}</td><td class="num">{n(v - f)}</td></tr>' for y, v, f in zip(years, filed, fore))
    g3_en = ", ".join(f"{g[1][0].lower()} ({pct(last10(g[0]), T10)})" for g in top3[:2]) + f" and {top3[2][1][0].lower()} ({pct(last10(top3[2][0]), T10)})"
    g3_es = ", ".join(f"{g[1][1].lower()} ({pct(last10(g[0]), T10)})" for g in top3[:2]) + f" y {top3[2][1][1].lower()} ({pct(last10(top3[2][0]), T10)})"
    title = ("Knowledge Area · Federal civil cases", "Área de conocimiento · Casos civiles federales")

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t(*title)}</title>
<meta name="description" content="{t("The civil cases filed each year since 1988 in the federal court of Puerto Rico, by type of case. Counts for Puerto Rico as a whole, with no names.", "Los casos civiles presentados cada año desde 1988 en el tribunal federal de Puerto Rico, por tipo de caso. Conteos para todo Puerto Rico, sin nombres.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v={ver("css/health_conditions.css")}">
<link rel="stylesheet" href="css/federal_civil.css?v=1">
<link rel="stylesheet" href="css/ws.css?v=3">
<script src="js/i18n.js?v={ver("js/i18n.js")}" data-page="fedcivil"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home")}"></a>
  <div class="brand" data-gloss="off"><b>{t(*title)}</b><span>{t("The civil cases filed each year in the federal court of Puerto Rico", "Los casos civiles presentados cada año en el tribunal federal de Puerto Rico")}</span></div>
  <div class="spacer"></div>
  <nav class="views" aria-label="{t("Views")}">
    <a class="btn" href="index.html" title="{t("Map: every layer and tool, in 2D or 3D")}"><span class="ms-icon" aria-hidden="true">map</span><span class="lbl">{t("Map")}</span></a>
    <a class="btn" href="explore.html" title="{t("Map Gallery: ready-made maps, topics and your saved maps")}"><span class="ms-icon" aria-hidden="true">explore</span><span class="lbl">{t("Map Gallery")}</span></a>
    <a class="btn" href="data.html" title="{t("Data: every dataset, map layer and set of places")}"><span class="ms-icon" aria-hidden="true">grid_view</span><span class="lbl">{t("Data")}</span></a>
    <a class="btn" href="workflows.html" title="{t("Workflows: steps that turn data into a result on the map")}"><span class="ms-icon" aria-hidden="true">account_tree</span><span class="lbl">{t("Workflows")}</span></a>
    <a class="btn" href="knowledge.html" aria-current="page" title="{t("Knowledge: FPR studies, analyses and tools")}"><span class="ms-icon" aria-hidden="true">lightbulb</span><span class="lbl">{t("Knowledge")}</span></a>
    <a class="btn" href="dictionary.html" title="{t("Data Dictionary: meanings, sources, licenses, how to cite")}"><span class="ms-icon" aria-hidden="true">menu_book</span><span class="lbl">{t("Data Dictionary")}</span></a>
    <a class="btn" href="learn.html" title="{t("Learn: short lessons about maps and spatial analysis")}"><span class="ms-icon" aria-hidden="true">school</span><span class="lbl">{t("Learn")}</span></a>
    <a class="btn" href="about.html" title="{t("About: this initiative, how to use the Observatory, terms")}"><span class="ms-icon" aria-hidden="true">info</span><span class="lbl">{t("About")}</span></a>
  </nav>
</header>

<nav class="toc" id="toc" aria-label="{t("On this page")}">
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area")}" data-ka="fedcivil"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#years">{t("By year", "Por año")}</a><a href="#types">{t("By type of case", "Por tipo de caso")}</a><a href="#basis">{t("Why in federal court", "Por qué en el tribunal federal")}</a><a href="#limits">{t("Limits")}</a><a href="#sources">{t("Sources")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Communities", "Área de conocimiento · Comunidades")}</div>
    <h1>{t("Federal civil cases filed in Puerto Rico", "Casos civiles federales presentados en Puerto Rico")}</h1>
    <p class="lede">{t("The U.S. District Court for the District of Puerto Rico is the federal trial court for the whole island. This page counts the civil cases filed there each year, by type of case. It holds counts only: no names and no case numbers.", "El Tribunal de Distrito de los Estados Unidos para el Distrito de Puerto Rico es el tribunal federal de primera instancia para toda la isla. Esta página cuenta los casos civiles presentados allí cada año, por tipo de caso. Solo contiene conteos: ni nombres ni números de caso.")}</p>
    <p class="pm-p">{t(f"In {y1}, {n(TY)} civil cases were filed. Between {y0} and {y1}, the most in one year was {n(filed[hi])}, in {years[hi]}, and the fewest was {n(filed[lo])}, in {years[lo]}. A case filed is a claim made, not a claim proved.", f"En {y1} se presentaron {n(TY)} casos civiles. Entre {y0} y {y1}, el máximo en un año fue {n(filed[hi])}, en {years[hi]}, y el mínimo fue {n(filed[lo])}, en {years[lo]}. Un caso presentado es una reclamación hecha, no una reclamación probada.")}</p>
  </section>

  <section class="block" id="years">
    <h2><span class="ms-icon" aria-hidden="true">bar_chart</span>{t("1 · Cases filed by year", "1 · Casos presentados por año")}</h2>
    <p class="pm-p">{t(f"Civil cases filed in the District of Puerto Rico by calendar year, {y0} to {y1}. The darker part of each bar is foreclosures.", f"Casos civiles presentados en el Distrito de Puerto Rico por año calendario, de {y0} a {y1}. La parte más oscura de cada barra son las ejecuciones de hipoteca.")}</p>
    <div class="card pm-chart"><svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{t(f"Bar chart: civil cases filed each year in the District of Puerto Rico, {y0} to {y1}, from {n(filed[0])} in {y0} to {n(TY)} in {y1}, with foreclosures marked. The table below has every year.", f"Gráfica de barras: casos civiles presentados cada año en el Distrito de Puerto Rico, de {y0} a {y1}, de {n(filed[0])} en {y0} a {n(TY)} en {y1}, con las ejecuciones de hipoteca marcadas. La tabla de abajo tiene todos los años.")}">{svg}</svg>
    <p class="hc-key"><span data-t="text"><i class="fc-k-b"></i>{t("Foreclosures", "Ejecuciones de hipoteca")}</span><span data-t="text"><i class="fc-k-a"></i>{t("All other civil cases", "Todos los demás casos civiles")}</span></p></div>
    <p class="pm-p">{t(f"Foreclosures were {pct(fore[f2[0]], filed[f2[0]])} of the cases filed in {years[f2[0]]} ({n(fore[f2[0]])} of {n(filed[f2[0]])}) and {pct(fore[f2[1]], filed[f2[1]])} in {years[f2[1]]} ({n(fore[f2[1]])} of {n(filed[f2[1]])}). In every other year there were {n(rest_max)} or fewer. The file does not say why.", f"Las ejecuciones de hipoteca fueron {pct(fore[f2[0]], filed[f2[0]])} de los casos presentados en {years[f2[0]]} ({n(fore[f2[0]])} de {n(filed[f2[0]])}) y {pct(fore[f2[1]], filed[f2[1]])} en {years[f2[1]]} ({n(fore[f2[1]])} de {n(filed[f2[1]])}). En todos los demás años hubo {n(rest_max)} o menos. El archivo no dice por qué.")}</p>
    <details class="hc-more"><summary>{t("See every year as a table", "Ver todos los años en una tabla")}</summary><div class="card pm-tablebox"><table class="pm-table hc-table"><caption>{t(f"Civil cases filed in the District of Puerto Rico, {y0} to {y1}", f"Casos civiles presentados en el Distrito de Puerto Rico, de {y0} a {y1}")}</caption>
      <thead><tr><th scope="col">{t("Year")}</th><th scope="col" class="num">{t("Cases filed", "Casos presentados")}</th><th scope="col" class="num">{t("Foreclosures", "Ejecuciones de hipoteca")}</th><th scope="col" class="num">{t("All other civil cases", "Todos los demás casos civiles")}</th></tr></thead>
      <tbody>{year_rows}</tbody></table></div></details>
  </section>

  <section class="block" id="types">
    <h2><span class="ms-icon" aria-hidden="true">category</span>{t("2 · By type of case", "2 · Por tipo de caso")}</h2>
    <p class="pm-p">{t(f"Whoever files a civil case marks its type on a cover sheet, and the court records it. From {d0} to {y1}, {n(T10)} cases were filed. The three largest types were {g3_en}.", f"Quien presenta un caso civil marca su tipo en una hoja de portada, y el tribunal lo registra. De {d0} a {y1} se presentaron {n(T10)} casos. Los tres tipos más grandes fueron {g3_es}.")}</p>
    <div class="card pm-tablebox fc-box"><table class="pm-table hc-table fc-table"><caption>{t("Civil cases filed in the District of Puerto Rico, by type of case", "Casos civiles presentados en el Distrito de Puerto Rico, por tipo de caso")}</caption>
      {head}
      <tbody>
      {rows_of(GROUPS)}
      </tbody></table></div>
  </section>

  <section class="block" id="basis">
    <h2><span class="ms-icon" aria-hidden="true">balance</span>{t("3 · Why the case is in federal court", "3 · Por qué el caso está en el tribunal federal")}</h2>
    <p class="pm-p">{t("A federal court hears only certain cases. The cover sheet says which of four reasons brings the case to it. The courts of Puerto Rico hear civil cases too; this page does not count them.", "Un tribunal federal atiende solo ciertos casos. La hoja de portada dice cuál de cuatro razones lleva el caso a ese tribunal. Los tribunales de Puerto Rico también atienden casos civiles; esta página no los cuenta.")}</p>
    <div class="card pm-tablebox fc-box"><table class="pm-table hc-table fc-table"><caption>{t("Civil cases filed in the District of Puerto Rico, by the reason the federal court hears them", "Casos civiles presentados en el Distrito de Puerto Rico, por la razón por la que el tribunal federal los atiende")}</caption>
      {head}
      <tbody>
      {rows_of(JURIS)}
      </tbody></table></div>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits")}</h2>
    <div class="note caution"><b>{t("A claim, not a finding.", "Una reclamación, no una determinación.")}</b> {t("These are cases filed. The counts do not say who was right, how a case ended or whether anyone did anything wrong.", "Estos son casos presentados. Los conteos no dicen quién tenía la razón, cómo terminó un caso ni si alguien hizo algo indebido.")}</div>
    <div class="note"><b>{t("Puerto Rico as a whole, not by municipio.", "Todo Puerto Rico, no por municipio.")}</b> {t("The file has a column for the county where the first plaintiff lives, but it is not reliable for Puerto Rico: Adjuntas, the first municipio in code order, has more cases than Bayamón or Ponce from 2006 on, and many cases have no municipio at all. The file also does not say where the events of a case happened, and the court sits in San Juan. So the Observatory publishes nothing by municipio.", "El archivo tiene una columna para el condado donde vive la primera parte demandante, pero no es confiable para Puerto Rico: Adjuntas, el primer municipio en orden de código, tiene más casos que Bayamón o Ponce desde 2006, y muchos casos no tienen ningún municipio. El archivo tampoco dice dónde ocurrieron los hechos de un caso, y el tribunal tiene su sede en San Juan. Por eso el Observatorio no publica nada por municipio.")}</div>
    <div class="note"><b>{t("Only the federal court, only civil cases.", "Solo el tribunal federal, solo casos civiles.")}</b> {t("Cases in the courts of Puerto Rico, criminal cases and bankruptcy cases are not counted here.", "Los casos en los tribunales de Puerto Rico, los casos criminales y los casos de quiebra no se cuentan aquí.")}</div>
    <div class="note"><b>{t("Reopened cases count again.", "Los casos reabiertos se cuentan otra vez.")}</b> {t("The source has one record each time a case is opened. A case that was closed and then reopened is counted in the year it was filed and again in the year it was reopened.", "La fuente tiene un registro cada vez que se abre un caso. Un caso que se cerró y luego se reabrió se cuenta en el año en que se presentó y otra vez en el año en que se reabrió.")}</div>
    <div class="note"><b>{t("The type is the filer's choice.", "El tipo lo escoge quien presenta el caso.")}</b> {t("Each case has one type, the one marked on the cover sheet when it was filed. A case with several claims is counted once, under that type.", "Cada caso tiene un solo tipo, el que se marcó en la hoja de portada al presentarlo. Un caso con varias reclamaciones se cuenta una vez, bajo ese tipo.")}</div>
    <div class="note"><b>{t("Not checked against the courts' own tables.", "Sin comparar con las tablas de los tribunales.")}</b> {t("The counts come from the Federal Judicial Center's file. The Observatory has not compared them with the yearly tables of the Administrative Office of the U.S. Courts, which count 12-month periods their own way.", "Los conteos salen del archivo del Federal Judicial Center. El Observatorio no los ha comparado con las tablas anuales de la Oficina Administrativa de los Tribunales de los Estados Unidos, que cuentan períodos de 12 meses a su manera.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed")}</h2>
    <div class="note"><b>{t("The count.", "El conteo.")}</b> {t(f"Every record of the source file for the District of Puerto Rico with a filing date in the calendar year. The file read was dated {as_en}. It holds part of {y1 + 1}, which is left out until the year is complete, and cases filed before {y0} that were still open then, which are not counted.", f"Todos los registros del archivo de la fuente para el Distrito de Puerto Rico con fecha de presentación en el año calendario. El archivo leído tenía fecha del {as_es}. Contiene parte de {y1 + 1}, que se deja fuera hasta que el año esté completo, y casos presentados antes de {y0} que seguían abiertos entonces, que no se cuentan.")}</div>
    <div class="note"><b>{t("The types.", "Los tipos.")}</b> {t("The nature-of-suit codes of the civil cover sheet (form JS 44), grouped under the sheet's own headings. Foreclosure, one code under real property, is shown apart because it is the largest single code.", "Los códigos de naturaleza del pleito de la hoja de portada civil (formulario JS 44), agrupados bajo los encabezados de la propia hoja. La ejecución de hipoteca, un código dentro de bienes raíces, se muestra aparte porque es el código individual más grande.")}</div>
    <div class="note"><b>{t("No names.", "Sin nombres.")}</b> {t("The source file names the parties of each case. The Observatory's script never keeps those two columns, and keeps no case number.", "El archivo de la fuente nombra a las partes de cada caso. El programa del Observatorio nunca conserva esas dos columnas, ni conserva números de caso.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is federal_civil.py in the project repository, and the data file has an entry in the data dictionary (search for 'federal civil').", "El código es federal_civil.py en el repositorio del proyecto, y el archivo de datos tiene una entrada en el diccionario de datos (busque 'civiles federales').")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses")}</h2>
    <div class="note"><b>{t("The cases.", "Los casos.")}</b> {t(f"Federal Judicial Center, Integrated Database: civil cases filed, terminated and pending from 1988 to the present (fjc.gov/research/idb), file dated {as_en}. A work of the US Government, in the public domain.", f"Federal Judicial Center, Integrated Database: casos civiles presentados, terminados y pendientes desde 1988 hasta el presente (fjc.gov/research/idb), archivo con fecha del {as_es}. Obra del Gobierno de los Estados Unidos, en el dominio público.")}</div>
    <div class="note"><b>{t("Data file.", "Archivo de datos.")}</b> {t("data/federal_civil.json (federal_civil.py).", "data/federal_civil.json (federal_civil.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Federal civil cases filed in Puerto Rico, PR Data Observatory. Data: Federal Judicial Center, Integrated Database (file of {as_en}).", f"Foundation for Puerto Rico, Área de conocimiento: Casos civiles federales presentados en Puerto Rico, Observatorio de Datos de PR. Datos: Federal Judicial Center, Integrated Database (archivo del {as_es}).")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    base = dict(ES)   # a lead and its note: one Spanish entry for the pair, as the page's text is read whole
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*)</(?:div|p)>", page):
        lead_, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key_ = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split())
        ES[key_] = f"<b>{html.escape(base[lead_], quote=False)}</b> {html.escape(base[body], quote=False)}"
        ES.pop(lead_, None)
        ES.pop(body, None)
    (ROOT / "site" / "federal-civil-cases.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page Federal civil cases of the Knowledge Area (federal-civil-cases.html). Written by docs/analysis/federal-civil-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "fedcivil.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/federal-civil-cases.html and i18n_src/es/fedcivil.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
