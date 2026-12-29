"""Writes the Knowledge Area page "SSI and Puerto Rico" (site/ssi.html) and its Spanish (i18n_src/es/ssi.json).

  python docs/analysis/ssi-2026-12/make_page.py   read site/data/ssi_gap.json (python ssi_gap.py makes it); write the page and the Spanish of the page
                                                   and of site/js/ssi_page.js. Then run python i18n.py.

Supplemental Security Income (SSI) is not paid in Puerto Rico. The Social Security actuary's estimate of what it would pay (letter of 2024-11-08), the
AABD program that Puerto Rico has instead, and the estimate split among the 78 municipios by the people below poverty whom SSI could cover (ACS
C18130). HANDOFF decision 128. It follows the pattern of the page "Substance use" (docs/analysis/substance-use-2026-12/make_page.py): every string
is written once, as an (English, Spanish) pair, and every figure in the static text is read from the data file; the map's and the table's figures
are the script's (js/ssi_page.js). Prepared with Claude (AI) for FPR, 2026-12-09.
"""
import html
import json
import re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def t(en, es):
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


JS = [   # the strings of site/js/ssi_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("Show", "Mostrar"),
    ("SSI amount per resident, {y}", "Monto del SSI por residente, {y}"), ("SSI amount, {y}", "Monto del SSI, {y}"),
    ("Children under 18 with a disability, below poverty", "Menores de 18 años con una discapacidad, bajo el nivel de pobreza"),
    ("Map of the 78 municipios shaded by {what}", "Mapa de los 78 municipios coloreados según {what}"),
    ("{name}: {v} per resident ({m})", "{name}: {v} por residente ({m})"), ("{name}: {m}", "{name}: {m}"),
    ("{name}: {v} children (margin ±{e}; {rel})", "{name}: {v} menores (margen ±{e}; {rel})"),
    ("{v} million", "{v} millones"),
    ("reliable", "confiable"), ("less reliable", "menos confiable"), ("no margin published", "sin margen publicado"),
    ("{a} to {b}", "{a} a {b}"), ("{a} or more", "{a} o más"), ("Cause of death", "Causa de muerte"), ("{a} to under {b}", "de {a} a menos de {b}"), ("Deaths per 100,000 a year", "Muertes por cada 100,000 al año"),
    ("under {a}", "menos de {a}"),
    ("Split by the Observatory: {m} per resident in Puerto Rico as a whole; among the municipios, from {lo} ({lon}) to {hi} ({hin}).",
     "Reparto del Observatorio: {m} por residente en todo Puerto Rico; entre los municipios, de {lo} ({lon}) a {hi} ({hin})."),
    ("Split by the Observatory: the largest amounts are in {list}.", "Reparto del Observatorio: los montos más grandes están en {list}."),
    ("{n} children under 18 with a disability live below poverty in Puerto Rico (margin ±{e}). In {k} of the 78 municipios the estimate is less reliable: its margin of error is more than 30% of the estimate.",
     "{n} menores de 18 años con una discapacidad viven bajo el nivel de pobreza en Puerto Rico (margen ±{e}). En {k} de los 78 municipios el estimado es menos confiable: su margen de error es más de 30% del estimado."),
    ("The estimate of the actuary split by municipio: select a heading to sort", "El estimado del actuario repartido por municipio: seleccione un encabezado para ordenar"),
    ("Municipio", "Municipio"), ("Puerto Rico", "Puerto Rico"),
    ("{y}, millions", "{y}, millones"), ("Per resident, {y}", "Por residente, {y}"), ("{a} to {b}, millions", "{a} a {b}, millones"),
    ("{y}, second reading, millions", "{y}, segunda lectura, millones"), ("Children with a disability below poverty", "Menores con una discapacidad bajo el nivel de pobreza"),
    ("Margin", "Margen"), ("Reliability", "Confiabilidad"), ("Hatched: less reliable", "Rayado: menos confiable"),
]
JS += [   # the strings of js/health_deaths.js, which the page loads for its map helpers: the page scans the whole file (Spanish of the Health conditions page)
    ("Who", "Quiénes"),
    ("Three years", "Tres años"),
    ("Map of the 78 municipios shaded by deaths from {cause} per 100,000 {who} aged 35 and over, {w}", "Mapa de los 78 municipios coloreados según las muertes por {cause} por cada 100,000 {who} de 35 años o más, {w}"),
    ("{name}: no rate", "{name}: sin tasa"),
    ("{name}: {v} per 100,000", "{name}: {v} por cada 100,000"),
    ("In {w}, {v} of every 100,000 {who} aged 35 and over in Puerto Rico died of {cause} each year, with the effect of age taken out. In the United States, {u}. Among the municipios the rate goes from {lo} ({lon}) to {hi} ({hin}).", "En {w}, {v} de cada 100,000 {who} de 35 años o más en Puerto Rico murieron de {cause} cada año, sin el efecto de la edad. En Estados Unidos, {u}. Entre los municipios la tasa va de {lo} ({lon}) a {hi} ({hin})."),
    ("In {w0}, Puerto Rico's rate was {v0}.", "En {w0}, la tasa de Puerto Rico fue {v0}."),
    ("Deaths per 100,000 a year, {w}: select a heading to sort", "Muertes por cada 100,000 al año, {w}: seleccione un encabezado para ordenar"),
    ("Change", "Cambio"),
    ("Puerto Rico (not smoothed)", "Puerto Rico (sin suavizar)"),
    ("Year", "Año"),
]
for en, es in JS:
    t(en, es)


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def n(v):
    return f"{v:,}"


def bars(L):
    """A static bar chart of the actuary's Table 1 (SSI payments by year, millions), drawn here: no script."""
    W, H, top, bot, left = 640, 230, 26, 34, 8
    vmax = 2400
    bw = (W - left * 2) / len(L["years"])
    out = []
    for i, (y, v) in enumerate(zip(L["years"], L["ssi"])):
        h = (H - top - bot) * v / vmax
        x = left + i * bw + bw * 0.15
        yy = H - bot - h
        out.append(f'<rect class="ssi-bar" x="{x:.1f}" y="{yy:.1f}" width="{bw * 0.7:.1f}" height="{h:.1f}"><title>{y}: ${n(v)}</title></rect>'
                   f'<text class="ssi-v" x="{x + bw * 0.35:.1f}" y="{yy - 6:.1f}">{n(v)}</text>'
                   f'<text class="ssi-y" x="{x + bw * 0.35:.1f}" y="{H - bot + 18:.1f}">{y}</text>')
    out.append(f'<line class="ssi-base" x1="{left}" x2="{W - left}" y1="{H - bot}" y2="{H - bot}"/>')
    return W, H, "".join(out)


def build():
    D = json.loads((ROOT / "site" / "data" / "ssi_gap.json").read_text(encoding="utf-8"))
    L, A, I, Y = D["letter"], D["aabd_fy2020"], D["island"], D["year"]
    v = D["vintage"]
    acs_en, acs_es = f"{v - 4}-{v}", f"{v - 4}-{v}"
    let_en, let_es = day(L["date"])
    read_en, read_es = day(D["as_of"])
    y0, y1 = L["years"][0], L["years"][-1]
    usd_y = L["ssi"][L["years"].index(Y)]
    per_res = I["per_res"]
    kids, kids_e = I["kids"]
    pct_aabd = round(100 * A["pr_avg"] / A["ssi_avg"])
    pct_cap = 100 * L["left"] / usd_y
    cap_s = f"{pct_cap:.1f}".rstrip("0").rstrip(".")
    key, key_b = I["key"], I["key_b"]
    k_old = I["old_dis"][0] + I["old_nodis"][0]
    W, H, svg = bars(L)
    F = D["fbr"]
    fbr_pct = round(100 * I["per_key_month"] / F["individual"])
    C = D["columns"]
    moved = sorted(((abs(r[C.index("usd_b")] - r[C.index("usd")]) / r[C.index("usd")], r[C.index("name")]) for r in D["rows"]), reverse=True)
    m40 = [nm for d, nm in moved if d >= 0.4]
    if len(m40) < 3:
        raise SystemExit("make_page: fewer than three municipios move 40% or more between the two readings; rewrite the Limits note")
    m40_en = f"{len(m40)} municipios move by 40% or more ({', '.join(m40[:-1])} and {m40[-1]})"
    m40_es = f"{len(m40)} municipios cambian 40% o más ({', '.join(m40[:-1])} y {m40[-1]})"
    n_lr = sum(r[C.index("kids_lr")] for r in D["rows"])
    hd_v = re.search(r"health_deaths\.js\?v=(\d+)", (ROOT / "site" / "js" / "substance_use_page.js").read_text(encoding="utf-8")).group(1)
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 68   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "warning", "show_chart", "accessible",
                                                                                              "groups", "payments"})
    row = lambda h_en, h_es, a_en, a_es, b_en, b_es: (f'<tr><th scope="row">{t(h_en, h_es)}</th><td>{t(a_en, a_es)}</td><td>{t(b_en, b_es)}</td></tr>')

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · SSI and Puerto Rico", "Área de conocimiento · El SSI y Puerto Rico")}</title>
<meta name="description" content="{t("Supplemental Security Income (SSI) is not paid in Puerto Rico. What the Social Security actuary estimates it would pay, the AABD program Puerto Rico has instead, and the estimate split among the 78 municipios.", "La Seguridad de Ingreso Suplementario (SSI) no se paga en Puerto Rico. Lo que el actuario del Seguro Social estima que pagaría, el programa AABD que Puerto Rico tiene en su lugar, y el estimado repartido entre los 78 municipios.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v=4">
<link rel="stylesheet" href="css/ssi.css?v=1">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="ssi"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · SSI and Puerto Rico", "Área de conocimiento · El SSI y Puerto Rico")}</b><span>{t("The federal payment for people with low income who are 65 or older, blind or disabled", "El pago federal para personas de bajos ingresos de 65 años o más, ciegas o con discapacidad")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="ssi"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#programs">{t("SSI and AABD", "SSI y AABD")}</a><a href="#estimate">{t("The estimate", "El estimado")}</a><a href="#municipios">{t("By municipio", "Por municipio")}</a><a href="#people">{t("Who is counted", "A quién se cuenta")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Public money", "Área de conocimiento · Dinero público")}</div>
    <h1>{t("SSI and Puerto Rico", "El SSI y Puerto Rico")}</h1>
    <p class="lede">{t("Supplemental Security Income (SSI) is a monthly federal payment for people with low income and few resources who are 65 or older, blind or disabled, children included. It is paid in the 50 states, the District of Columbia and the Northern Mariana Islands. It is not paid in Puerto Rico, which has the Aid to the Aged, Blind and Disabled program (AABD) instead.", "La Seguridad de Ingreso Suplementario (SSI) es un pago federal mensual para personas de bajos ingresos y pocos recursos que tienen 65 años o más, son ciegas o tienen una discapacidad, incluidos los menores. Se paga en los 50 estados, el Distrito de Columbia y las Islas Marianas del Norte. No se paga en Puerto Rico, que tiene en su lugar el programa de Ayuda a Personas de Edad Avanzada, Ciegas o con Discapacidad (AABD).")}</p>
    <p class="pm-p">{t(f"On {let_en}, the Office of the Chief Actuary of the Social Security Administration (SSA) estimated that, had SSI been extended to residents of Puerto Rico on January 1, {y0}, it would pay ${n(L['ssi_10y'])} million in {y0} to {y1}, ${n(usd_y)} million of it in {Y}. That is about ${n(per_res)} per resident of Puerto Rico in {Y}.", f"El {let_es}, la Oficina del Actuario Principal de la Administración del Seguro Social (SSA) estimó que, si el SSI se hubiera extendido a los residentes de Puerto Rico el 1 de enero de {y0}, pagaría ${n(L['ssi_10y'])} millones de {y0} a {y1}, ${n(usd_y)} millones de ellos en {Y}. Eso es cerca de ${n(per_res)} por residente de Puerto Rico en {Y}.")}</p>
  </section>

  <section class="block" id="programs">
    <h2><span class="ms-icon" aria-hidden="true">accessible</span>{t("1 · SSI and AABD", "1 · SSI y AABD")}</h2>
    <p class="pm-p">{t("The two programs side by side. SSI replaced the states' programs for the aged, blind and disabled in 1974; Puerto Rico kept its program, which became AABD.", "Los dos programas lado a lado. El SSI reemplazó en 1974 los programas de los estados para personas de edad avanzada, ciegas y con discapacidad; Puerto Rico mantuvo su programa, que pasó a ser AABD.")}</p>
    <div class="card pm-tablebox"><table class="pm-table hc-table ssi-cmp"><caption>{t("SSI and AABD", "SSI y AABD")}</caption>
      <thead><tr><th scope="col"></th><th scope="col">{t("SSI (the states)", "SSI (los estados)")}</th><th scope="col">{t("AABD (Puerto Rico)", "AABD (Puerto Rico)")}</th></tr></thead>
      <tbody>
      {row("Children with a disability", "Menores con una discapacidad", "Covered", "Cubiertos", "Only if blind", "Solo si son ciegos")}
      {row("Who is paid", "A quién se le paga", "Everyone who qualifies", "A toda persona que cumple los requisitos", "As many as the funds allow", "A cuantas personas alcancen los fondos")}
      {row("Federal money", "Fondos federales", "No ceiling", "Sin tope", f"At most ${L['left']} million a year for AABD and other programs, the same since {L['since']}", f"Como máximo ${L['left']} millones al año para AABD y otros programas, la misma cifra desde el año fiscal {L['since'][2:]}")}
      {row("Average monthly payment, fiscal year 2020", "Pago mensual promedio, año fiscal 2020", f"${A['ssi_avg']}", f"${A['ssi_avg']}", f"${A['pr_avg']}", f"${A['pr_avg']}")}
      {row("People paid, fiscal year 2020", "Personas pagadas, año fiscal 2020", n(A['ssi_recipients']), n(A['ssi_recipients']), n(A['pr_recipients']), n(A['pr_recipients']))}
      </tbody></table></div>
    <p class="pm-p">{t(f"In fiscal year 2020 the average AABD payment was {pct_aabd}% of the average SSI payment. The federal ceiling under Section 1108 of the Social Security Act is ${L['ceiling']} million a year for Puerto Rico; the TANF block grant counts ${L['tanf']} million of it, which leaves at most ${L['left']} million for AABD and the other programs. That is {cap_s}% of what the actuary estimates SSI would pay in {Y}.", f"En el año fiscal 2020 el pago promedio de AABD fue el {pct_aabd}% del pago promedio del SSI. El tope federal de la Sección 1108 de la Ley de Seguro Social es ${L['ceiling']} millones al año para Puerto Rico; la subvención en bloque de TANF cuenta ${L['tanf']} millones de él, lo que deja como máximo ${L['left']} millones para AABD y los otros programas. Eso es el {cap_s}% de lo que el actuario estima que el SSI pagaría en {Y}.")}</p>
    <p class="pm-p">{t("In United States v. Vaello Madero (2022), the Supreme Court held that the Constitution allows Congress to leave residents of Puerto Rico out of SSI. Whether SSI is extended to Puerto Rico is for Congress to decide.", "En Estados Unidos v. Vaello Madero (2022), el Tribunal Supremo resolvió que la Constitución permite que el Congreso deje a los residentes de Puerto Rico fuera del SSI. Extender o no el SSI a Puerto Rico le corresponde al Congreso.")}</p>
  </section>

  <section class="block" id="estimate">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("2 · The actuary's estimate", "2 · El estimado del actuario")}</h2>
    <p class="pm-p">{t(f"Federal SSI payments that extending SSI to residents of Puerto Rico from January 1, {y0} would add, by calendar year, in millions of dollars, as the Office of the Chief Actuary estimated on {let_en}. The estimate uses the assumptions of the 2024 SSI Report to Congress and the 2024 Social Security Trustees Report, and the Census Bureau's projection of Puerto Rico's population.", f"Los pagos federales del SSI que agregaría extender el SSI a los residentes de Puerto Rico desde el 1 de enero de {y0}, por año natural, en millones de dólares, según los estimó la Oficina del Actuario Principal el {let_es}. El estimado usa los supuestos del Informe del SSI al Congreso de 2024 y del Informe de los Fideicomisarios del Seguro Social de 2024, y la proyección de la población de Puerto Rico del Negociado del Censo.")}</p>
    <div class="card pm-chart"><svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{t(f"Bar chart: estimated federal SSI payments in Puerto Rico, {y0} to {y1}, from ${n(L['ssi'][0])} million in {y0} to ${n(L['ssi'][-1])} million in {y1}", f"Gráfica de barras: pagos federales estimados del SSI en Puerto Rico, de {y0} a {y1}, de ${n(L['ssi'][0])} millones en {y0} a ${n(L['ssi'][-1])} millones en {y1}")}">{svg}</svg></div>
    <p class="pm-p">{t(f"Total: ${n(L['ssi_5y'])} million in {y0} to {y0 + 4} and ${n(L['ssi_10y'])} million in {y0} to {y1}. {y0} is smaller because the payments would start that year.", f"Total: ${n(L['ssi_5y'])} millones de {y0} a {y0 + 4} y ${n(L['ssi_10y'])} millones de {y0} a {y1}. {y0} es menor porque los pagos empezarían ese año.")}</p>
    <div class="note"><b>{t("What the estimate leaves out.", "Lo que el estimado deja fuera.")}</b> {t("It does not subtract the federal money AABD would no longer need, and it does not count effects on Medicaid or on other programs whose eligibility depends on income. It gives no number of people and no figure by municipio.", "No resta el dinero federal que AABD dejaría de necesitar, y no cuenta los efectos en Medicaid ni en otros programas cuya elegibilidad depende del ingreso. No da un número de personas ni una cifra por municipio.")}</div>
    <div class="note"><b>{t("Pensions from work not covered by Social Security.", "Pensiones de trabajo no cubierto por el Seguro Social.")}</b> {t(f"The same letter estimated that ending the Windfall Elimination Provision (WEP) and the Government Pension Offset (GPO) for pensions from work in Puerto Rico not covered by Social Security would cost ${n(L['wepgpo_10y'])} million in {y0} to {y1}. The Social Security Fairness Act, signed on January 5, 2025, ended both provisions for everyone, Puerto Rico included.", f"La misma carta estimó que eliminar la Disposición de Eliminación de Ganancias Imprevistas (WEP) y la Compensación por Pensión del Gobierno (GPO) para las pensiones de trabajo en Puerto Rico no cubierto por el Seguro Social costaría ${n(L['wepgpo_10y'])} millones de {y0} a {y1}. La Ley de Equidad del Seguro Social, firmada el 5 de enero de 2025, eliminó ambas disposiciones para todos, incluido Puerto Rico.")}</div>
  </section>

  <section class="block" id="municipios">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t(f"3 · The {Y} estimate by municipio", f"3 · El estimado de {Y} por municipio")}</h2>
    <div class="note caution"><b>{t("A split, not an SSA figure.", "Un reparto, no una cifra de la SSA.")}</b> {t(f"The actuary gives one amount for Puerto Rico. The Observatory splits it among the 78 municipios by each one's share of the people below poverty whom SSI could cover, from the American Community Survey (ACS) {acs_en}. It is not a count of the people who would qualify: SSI also has a limit on resources and its own definition of income.", f"El actuario da un solo monto para Puerto Rico. El Observatorio lo reparte entre los 78 municipios según la parte de cada uno de las personas bajo el nivel de pobreza que el SSI podría cubrir, de la Encuesta sobre la Comunidad Estadounidense (ACS) {acs_es}. No es un conteo de las personas que cumplirían los requisitos: el SSI también tiene un límite de recursos y su propia definición de ingreso.")}</div>
    <div class="pm-controls" id="ssiControls" data-t="skip"></div>
    <p class="pm-p" id="ssiRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="ssiMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="ssiLegend" data-t="skip"></p>
    <details class="hc-more" open><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="ssiTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="people">
    <h2><span class="ms-icon" aria-hidden="true">groups</span>{t("4 · Who is counted in the split", "4 · A quiénes se cuenta en el reparto")}</h2>
    <p class="pm-p">{t(f"The people below poverty whom SSI could cover, in Puerto Rico as a whole, ACS {acs_en}. SSI covers people 65 and older without a disability test, so all of them are counted.", f"Las personas bajo el nivel de pobreza que el SSI podría cubrir, en todo Puerto Rico, ACS {acs_es}. El SSI cubre a las personas de 65 años o más sin una prueba de discapacidad, así que se cuentan todas.")}</p>
    <div class="card pm-tablebox"><table class="pm-table hc-table"><caption>{t(f"People below poverty, Puerto Rico, ACS {acs_en}", f"Personas bajo el nivel de pobreza, Puerto Rico, ACS {acs_es}")}</caption>
      <thead><tr><th scope="col">{t("Group", "Grupo")}</th><th scope="col" class="num">{t("Estimate", "Estimado")}</th><th scope="col" class="num">{t("Margin", "Margen")}</th></tr></thead>
      <tbody>
      <tr><th scope="row">{t("Children under 18 with a disability", "Menores de 18 años con una discapacidad")}</th><td class="num">{n(kids)}</td><td class="num">±{n(kids_e)}</td></tr>
      <tr><th scope="row">{t("Adults 18 to 64 with a disability", "Adultos de 18 a 64 años con una discapacidad")}</th><td class="num">{n(I['adults'][0])}</td><td class="num">±{n(I['adults'][1])}</td></tr>
      <tr><th scope="row">{t("65 and over with a disability", "65 años o más con una discapacidad")}</th><td class="num">{n(I['old_dis'][0])}</td><td class="num">±{n(I['old_dis'][1])}</td></tr>
      <tr><th scope="row">{t("65 and over without a disability", "65 años o más sin una discapacidad")}</th><td class="num">{n(I['old_nodis'][0])}</td><td class="num">±{n(I['old_nodis'][1])}</td></tr>
      <tr class="hd-pr"><th scope="row">{t("Total", "Total")}</th><td class="num">{n(key)}</td><td class="num"></td></tr>
      </tbody></table></div>
    <p class="pm-p">{t(f"AABD covers children only if they are blind, not children with other disabilities; this table does not say how many of the {n(kids)} children (margin ±{n(kids_e)}) are blind. The actuary's {Y} amount comes to ${n(I['per_key_month'])} a month for each person in the total, {fbr_pct}% of the full federal SSI payment for one person in {F['year']} (${F['individual']}): not everyone below poverty would qualify, and a person's other income lowers the payment.", f"AABD cubre a menores solo si son ciegos, no a menores con otras discapacidades; esta tabla no dice cuántos de los {n(kids)} menores (margen ±{n(kids_e)}) son ciegos. El monto de {Y} del actuario equivale a ${n(I['per_key_month'])} al mes por cada persona del total, el {fbr_pct}% del pago federal completo del SSI para una persona en {F['year']} (${F['individual']}): no toda persona bajo el nivel de pobreza cumpliría los requisitos, y los demás ingresos de una persona reducen el pago.")}</p>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("The choice of who counts.", "A quiénes se cuenta.")}</b> {t(f"Counting only people with a disability (leaving out the {n(I['old_nodis'][0])} people 65 and over who report none) changes the split little for most municipios, but {m40_en}. The table shows both readings.", f"Contar solo a las personas con una discapacidad (dejando fuera a las {n(I['old_nodis'][0])} personas de 65 años o más que no informan ninguna) cambia poco el reparto en la mayoría de los municipios, pero {m40_es}. La tabla muestra ambas lecturas.")}</div>
    <div class="note"><b>{t("Small samples.", "Muestras pequeñas.")}</b> {t(f"The ACS is a survey: each estimate has a 90% margin of error. In {n_lr} of the 78 municipios the estimate of children with a disability below poverty is less reliable, its margin of error being more than 30% of the estimate; the figure for Puerto Rico as a whole is reliable. The amounts of the split rest on larger groups and move less.", f"La ACS es una encuesta: cada estimado tiene un margen de error con 90% de confianza. En {n_lr} de los 78 municipios el estimado de menores con una discapacidad bajo el nivel de pobreza es menos confiable, porque su margen de error es más de 30% del estimado; la cifra de todo Puerto Rico es confiable. Los montos del reparto descansan en grupos más grandes y varían menos.")}</div>
    <div class="note"><b>{t("AABD is not subtracted.", "No se resta AABD.")}</b> {t("No AABD figures by municipio are published, and the actuary's estimate does not subtract AABD either. The amounts are what SSI would pay, not the difference from what AABD pays.", "No se publican cifras de AABD por municipio, y el estimado del actuario tampoco resta AABD. Los montos son lo que el SSI pagaría, no la diferencia con lo que paga AABD.")}</div>
    <div class="note"><b>{t("The dates of the estimate.", "Las fechas del estimado.")}</b> {t(f"The actuary assumed that SSI would start on January 1, {y0}, with the assumptions of 2024. A later start or newer assumptions would give other amounts.", f"El actuario supuso que el SSI empezaría el 1 de enero de {y0}, con los supuestos de 2024. Un inicio más tarde o supuestos más recientes darían otros montos.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("The split.", "El reparto.")}</b> {t(f"A municipio's amount is the actuary's {Y} amount for Puerto Rico times the municipio's share of the people below poverty in ACS table C18130: children under 18 and adults 18 to 64 with a disability, and everyone 65 and over. The second reading leaves out the people 65 and over with no disability. Per resident divides the amount by the municipio's total population (ACS table B01003). The amounts are rounded to the thousand dollars.", f"El monto de un municipio es el monto de {Y} del actuario para Puerto Rico por la parte del municipio de las personas bajo el nivel de pobreza de la tabla C18130 de la ACS: menores de 18 años y adultos de 18 a 64 años con una discapacidad, y todas las personas de 65 años o más. La segunda lectura deja fuera a las personas de 65 años o más sin discapacidad. Por residente divide el monto entre la población total del municipio (tabla B01003 de la ACS). Los montos se redondean al millar de dólares.")}</div>
    <div class="note"><b>{t("Reliability.", "Confiabilidad.")}</b> {t("As everywhere in the Observatory, an estimate is marked less reliable, and its municipio hatched on the map, when its 90% margin of error is more than 30% of the estimate, or when the estimate is 0.", "Como en todo el Observatorio, un estimado se marca menos confiable, y su municipio se raya en el mapa, cuando su margen de error, con 90% de confianza, es más de 30% del estimado, o cuando el estimado es 0.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is ssi_gap.py and js/ssi_page.js in the project repository, and the data file has an entry in the data dictionary (search for 'SSI').", "El código es ssi_gap.py y js/ssi_page.js en el repositorio del proyecto, y el archivo de datos tiene una entrada en el diccionario de datos (busque «SSI»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("The estimate.", "El estimado.")}</b> {t(f"Social Security Administration, Office of the Chief Actuary, letter of {let_en} to Senator William E. Villafañe Ramos of the Senate of Puerto Rico, tables 1 and 2 (ssa.gov/oact/solvency). A work of the US Government, in the public domain.", f"Administración del Seguro Social, Oficina del Actuario Principal, carta del {let_es} al senador William E. Villafañe Ramos del Senado de Puerto Rico, tablas 1 y 2 (ssa.gov/oact/solvency). Obra del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Children in AABD.", "Los menores en AABD.")}</b> {t("Puerto Rico Regulation 7653 of December 29, 2008, of the Administración de Desarrollo Socioeconómico de la Familia (ADSEF), sections 3.2 and 3.5: the category for blind people has no age requirement, and the category for people with a disability starts at age 18. Read on December 29, 2026; later amendments were not checked.", "Reglamento 7653 del 29 de diciembre de 2008, de la Administración de Desarrollo Socioeconómico de la Familia (ADSEF), secciones 3.2 y 3.5: la categoría para personas ciegas no tiene requisito de edad, y la categoría para personas con una discapacidad empieza a los 18 años. Leído el 29 de diciembre de 2026; no se verificaron enmiendas posteriores.")}</div>
    <div class="note"><b>{t("Payments of fiscal year 2020.", "Pagos del año fiscal 2020.")}</b> {t("Congressional Research Service, Insight IN11793, Proposed Extension of Supplemental Security Income (SSI) to American Samoa, Guam, Puerto Rico, and the U.S. Virgin Islands (2021-11-04). Public domain.", "Servicio de Investigación del Congreso, Insight IN11793, Proposed Extension of Supplemental Security Income (SSI) to American Samoa, Guam, Puerto Rico, and the U.S. Virgin Islands (2021-11-04). Dominio público.")}</div>
    <div class="note"><b>{t("People below poverty and residents.", "Personas bajo el nivel de pobreza y residentes.")}</b> {t(f"US Census Bureau, American Community Survey {acs_en} 5-year estimates, tables C18130 and B01003, read on {read_en}. Public domain.", f"Negociado del Censo de EE. UU., Encuesta sobre la Comunidad Estadounidense {acs_es}, estimados de 5 años, tablas C18130 y B01003, leídas el {read_es}. Dominio público.")}</div>
    <div class="note"><b>{t("The full SSI payment.", "El pago completo del SSI.")}</b> {t(f"Social Security Administration, Cost-of-Living Adjustment (COLA) Information for {F['year']} (ssa.gov/cola). Public domain.", f"Administración del Seguro Social, información sobre el ajuste por costo de vida (COLA) de {F['year']} (ssa.gov/cola). Dominio público.")}</div>
    <div class="note"><b>{t("The court case.", "El caso judicial.")}</b> {t("United States v. Vaello Madero, 596 U.S. 159 (2022).", "Estados Unidos v. Vaello Madero, 596 U.S. 159 (2022).")}</div>
    <div class="note"><b>{t("Data file.", "Archivo de datos.")}</b> {t("data/ssi_gap.json (ssi_gap.py).", "data/ssi_gap.json (ssi_gap.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: SSI and Puerto Rico, PR Data Observatory. Data: SSA, Office of the Chief Actuary ({let_en}); US Census Bureau, ACS {acs_en}.", f"Foundation for Puerto Rico, Área de conocimiento: El SSI y Puerto Rico, Observatorio de Datos de PR. Datos: SSA, Oficina del Actuario Principal ({let_es}); Negociado del Censo de EE. UU., ACS {acs_es}.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/health_deaths.js?v={hd_v}"></script>
<script src="js/ssi_page.js?v=1"></script>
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
    (ROOT / "site" / "ssi.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page SSI and Puerto Rico of the Knowledge Area (ssi.html) and site/js/ssi_page.js. Written by docs/analysis/ssi-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "ssi.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/ssi.html and i18n_src/es/ssi.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
