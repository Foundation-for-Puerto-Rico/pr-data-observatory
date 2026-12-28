"""Writes the Knowledge Area page "Electric service reliability" (site/power-reliability.html) and its Spanish (i18n_src/es/power.json).

  python docs/analysis/power-reliability-2026-12/make_page.py   read site/data/energy.json (energy_series.py makes it); write the page and the Spanish of
                                                                 the page and of site/js/power_reliability_page.js. Then run python i18n.py.

The page has no data file of its own: it reads the reliability block ("saidi") of data/energy.json, the same LUMA monthly metrics that section 4 of the
Energy page shows (LUMA's master workbook, case NEPR-MI-2019-0007). The static text names no month, so a new month of data changes the page without
rerunning this script; only a change in the number of LUMA's districts would.

The page follows the site's language rule (docs/i18n.md) and the pattern of the Reservoirs page (docs/analysis/reservoirs-2026-11/make_page.py): every string
is written once, as an (English, Spanish) pair. Requested by FPR on 2026-12-14: LUMA's reliability figures as an area of their own in the Knowledge Area,
listed under Energy in the dictionary. A first version was written for pr-digital-twin on 2026-11-13. Prepared with Claude (AI) for FPR.
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}


def t(en, es):
    key = " ".join(en.split())
    if key in ES and ES[key] != es:
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


JS = [
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("Hours without power per customer", "Horas sin luz por cliente"), ("Interruptions per customer", "Interrupciones por cliente"),
    ("{v} h", "{v} h"), ("FY {y}", "AF {y}"),
    ("LUMA's monthly reports from {from} to {to}.", "Informes mensuales de LUMA de {from} a {to}."),
    ("without power per customer, {from} to {to}", "sin luz por cliente, de {from} a {to}"),
    ("Fiscal year (FY) {y} so far; the same months averaged {v} h in FY {a}-{b}", "Año fiscal (AF) {y} hasta ahora; los mismos meses promediaron {v} h en los AF {a}-{b}"),
    ("interruptions per customer in the same months", "interrupciones por cliente en los mismos meses"),
    ("averaged {v} in the same months of FY {a}-{b}", "promediaron {v} en los mismos meses de los AF {a}-{b}"),
    ("without power per customer in the last 12 months", "sin luz por cliente en los últimos 12 meses"),
    ("{n} interruptions, about {c} h each; the 12 months before: {p} h", "{n} interrupciones, de unas {c} h cada una; los 12 meses anteriores: {p} h"),
    ("From July to {month}, the average customer was without power for {h} hours, more than in {k} of the {n} earlier fiscal years over the same months. In the last 12 months: {h12} hours and {f12} interruptions, against {h12p} hours and {f12p} interruptions in the 12 months before.",
     "De julio a {month}, el cliente promedio estuvo sin luz {h} horas, más que en {k} de los {n} años fiscales anteriores en los mismos meses. En los últimos 12 meses: {h12} horas y {f12} interrupciones, frente a {h12p} horas y {f12p} interrupciones en los 12 meses anteriores."),
    ("{metric} added up month by month from July, one line for each fiscal year since {y}", "{metric} sumadas mes a mes desde julio, una línea por cada año fiscal desde {y}"),
    (", added up from July", ", sumadas desde julio"), ("{fy}, so far", "{fy}, hasta ahora"), ("Earlier fiscal years", "Años fiscales anteriores"),
    ("July to {month}: {v}", "De julio a {month}: {v}"), ("Whole fiscal years: {list}.", "Años fiscales completos: {list}."),
    ("District", "Distrito"), ("Hours without power, last 12 months", "Horas sin luz, últimos 12 meses"),
    ("Change from the 12 months before (h)", "Cambio frente a los 12 meses anteriores (h)"), ("Interruptions, last 12 months", "Interrupciones, últimos 12 meses"),
    ("Hours per interruption", "Horas por interrupción"), ("Puerto Rico, the whole grid", "Puerto Rico, toda la red"), ("East", "Este"),
    ("{n} months without a value", "{n} meses sin valor"),
    ("LUMA's districts: hours without power and interruptions per customer in the last 12 months", "Distritos de LUMA: horas sin luz e interrupciones por cliente en los últimos 12 meses"),
    ("In the last 12 months the most hours without power were in {a} ({ha} h) and {b} ({hb} h), the fewest in {z} ({hz} h). The three districts of the east: {east}.",
     "En los últimos 12 meses, los distritos con más horas sin luz fueron {a} ({ha} h) y {b} ({hb} h), y el de menos, {z} ({hz} h). Los tres distritos del este: {east}."),
    ("{name} {v} h", "{name} {v} h"),
    ("{name}: {metric} each month, the last {n} months, with the whole grid as a line", "{name}: {metric} cada mes, los últimos {n} meses, con toda la red como línea"),
    (", each month", ", cada mes"), ("Month", "Mes"), ("No value reported", "Sin valor informado"), ("{fy} so far", "{fy} hasta ahora"),
    ("Hours without power per customer in each fiscal year, split by where the outage started", "Horas sin luz por cliente en cada año fiscal, según dónde empezó la interrupción"),
    ("Started in distribution (the lines along the streets)", "Empezó en la distribución (las líneas en las calles)"),
    ("Started in transmission or a substation", "Empezó en la transmisión o en una subestación"), ("({n} months)", "({n} meses)"),
    ("Distribution: {v} h", "Distribución: {v} h"), ("Transmission and substations: {v} h", "Transmisión y subestaciones: {v} h"),
    ("In the last 12 months, {p}% of the time without power started in distribution.", "En los últimos 12 meses, el {p}% del tiempo sin luz empezó en la distribución."),
    ("Hours without power per customer in 2025, three ways of counting", "Horas sin luz por cliente en 2025, tres maneras de contar"),
    ("LUMA's monthly reports: transmission and distribution only", "Informes mensuales de LUMA: solo transmisión y distribución"),
    ("EIA: every outage except major event days", "EIA: todas las interrupciones menos los días de eventos mayores"),
    ("EIA: every outage, including major event days and lack of generation", "EIA: todas las interrupciones, incluidos los días de eventos mayores y la falta de generación"),
    ("{h} h, {n} interruptions", "{h} h, {n} interrupciones"),
    ("In 2025, LUMA's monthly reports add up to {a} hours without power per customer. The utility's report to the US Energy Information Administration (EIA) for the same year counts {c} hours when every outage is included, about {x} times as many.",
     "En 2025, los informes mensuales de LUMA suman {a} horas sin luz por cliente. El informe de la empresa a la Administración de Información de Energía de EE. UU. (EIA) para el mismo año cuenta {c} horas cuando se incluyen todas las interrupciones, unas {x} veces esa cifra."),
]
for en, es in JS:
    t(en, es)


def build():
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    D = json.loads((ROOT / "site" / "data" / "energy.json").read_text(encoding="utf-8"))["saidi"]
    nd = len(D["districts"])
    m0 = D["months"][0]
    assert m0 == "2021-06", f"the reliability series starts in {m0}, and the page's text says June 2021"
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 73   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"bolt", "show_chart", "table_view", "info", "menu_book", "power_off", "visibility_off", "account_tree", "dark_mode", "explore", "grid_view", "light_mode"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Electric service reliability", "Área de conocimiento · Confiabilidad eléctrica")}</title>
<meta name="description" content="{t(f"How long and how often the power goes out in Puerto Rico, month by month since June 2021, for the whole grid and each of LUMA's {nd} districts, from the reports LUMA files every month with the Puerto Rico Energy Bureau.", f"Cuánto tiempo y cuántas veces se va la luz en Puerto Rico, mes a mes desde junio de 2021, para toda la red y cada uno de los {nd} distritos de LUMA, con los informes que LUMA presenta cada mes al Negociado de Energía de Puerto Rico.")}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/urban_heat.css?v={ver("css/urban_heat.css")}">
<link rel="stylesheet" href="css/power_reliability.css?v=2">
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/ws.css?v=3">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="power"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand"><b>{t("Knowledge Area · Electric service reliability", "Área de conocimiento · Confiabilidad eléctrica")}</b><span>{t("How long and how often the power goes out, for the whole grid and each district", "Cuánto tiempo y cuántas veces se va la luz, en toda la red y en cada distrito")}</span></div>
  <div class="spacer"></div>
  <nav class="views" aria-label="{t("Views", "Vistas")}">
    <a class="btn" href="index.html" title="{t("Map: every layer and tool, in 2D or 3D", "Mapa: todas las capas y herramientas, en 2D o 3D")}"><span class="ms-icon" aria-hidden="true">map</span><span class="lbl">{t("Map", "Mapa")}</span></a>
    <a class="btn" href="explore.html" title="{t("Map Gallery: ready-made maps, topics and your saved maps", "Galería de mapas: mapas preparados, temas y sus mapas guardados")}"><span class="ms-icon" aria-hidden="true">explore</span><span class="lbl">{t("Map Gallery", "Galería de mapas")}</span></a>
    <a class="btn" href="data.html" title="{t("Data: every dataset, map layer and set of places", "Datos: todos los conjuntos de datos, capas del mapa y grupos de lugares")}"><span class="ms-icon" aria-hidden="true">grid_view</span><span class="lbl">{t("Data", "Datos")}</span></a>
    <a class="btn" href="workflows.html" title="{t("Workflows: steps that turn data into a result on the map", "Flujos de trabajo: pasos que convierten datos en un resultado en el mapa")}"><span class="ms-icon" aria-hidden="true">account_tree</span><span class="lbl">{t("Workflows", "Flujos")}</span></a>
    <a class="btn" href="knowledge.html" aria-current="page" title="{t("Knowledge: FPR studies, analyses and tools", "Conocimiento: estudios, análisis y herramientas de FPR")}"><span class="ms-icon" aria-hidden="true">lightbulb</span><span class="lbl">{t("Knowledge", "Conocimiento")}</span></a>
    <a class="btn" href="dictionary.html" title="{t("Data Dictionary: meanings, sources, licenses, how to cite", "Diccionario de datos: significados, fuentes, licencias y cómo citar")}"><span class="ms-icon" aria-hidden="true">menu_book</span><span class="lbl">{t("Data Dictionary", "Diccionario de datos")}</span></a>
    <a class="btn" href="learn.html" title="{t("Learn: short lessons about maps and spatial analysis", "Aprende: lecciones cortas sobre mapas y análisis espacial")}"><span class="ms-icon" aria-hidden="true">school</span><span class="lbl">{t("Learn", "Aprende")}</span></a>
    <a class="btn" href="about.html" title="{t("About: this initiative, how to use the Observatory, terms", "Acerca de: esta iniciativa, cómo usar el Observatorio y los términos")}"><span class="ms-icon" aria-hidden="true">info</span><span class="lbl">{t("About", "Acerca de")}</span></a>
  </nav>
</header>

<nav class="toc" id="toc" aria-label="{t("On this page", "En esta página")}">
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="power"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#now">{t("Now", "Ahora")}</a><a href="#fiscal">{t("Fiscal year", "Año fiscal")}</a><a href="#districts">{t("Districts", "Distritos")}</a><a href="#where">{t("Where it starts", "Dónde empieza")}</a><a href="#missing">{t("What is left out", "Lo que se deja fuera")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Energy", "Área de conocimiento · Energía")}</div>
    <h1>{t("Electric service reliability: how long and how often the power goes out", "Confiabilidad del servicio eléctrico: cuánto tiempo y cuántas veces se va la luz")}</h1>
    <p class="lede">{t(f"LUMA, which runs Puerto Rico's grid, reports to the Energy Bureau every month how many minutes the average customer was without power (SAIDI) and how many times the power went out (SAIFI), for the whole grid and for each of its {nd} districts. Its reports start in June 2021, when it took over the grid from the Puerto Rico Electric Power Authority (PREPA).", f"LUMA, que opera la red eléctrica de Puerto Rico, informa cada mes al Negociado de Energía cuántos minutos estuvo sin luz el cliente promedio (SAIDI) y cuántas veces se fue la luz (SAIFI), para toda la red y para cada uno de sus {nd} distritos. Sus informes empiezan en junio de 2021, cuando asumió la red de la Autoridad de Energía Eléctrica (AEE).")} <span id="prRange" data-t="skip"></span></p>
    <div id="prNow" aria-live="polite"></div>
    <p class="pm-p" id="prNowRead" data-t="skip"></p>
    <div class="note caution"><b>{t("Read with care.", "Lea con cuidado.")}</b> {t("These are LUMA's figures for transmission and distribution. They leave out the outages caused by a lack of generation (load shedding, when the power plants cannot meet demand), the days of major events and catastrophes such as hurricanes. Those are many of the outages people remember, so the real time without power is longer than these figures: section 4 shows how much longer in 2025.", "Estas son las cifras de LUMA para la transmisión y la distribución. Dejan fuera las interrupciones causadas por falta de generación (los relevos de carga, cuando las plantas no alcanzan para la demanda), los días de eventos mayores y las catástrofes como los huracanes. Esas son muchas de las interrupciones que la gente recuerda, así que el tiempo real sin luz es mayor que estas cifras: la sección 4 muestra cuánto mayor fue en 2025.")}</div>
  </section>

  <section class="block" id="fiscal">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("1 · The fiscal year, month by month", "1 · El año fiscal, mes a mes")}</h2>
    <p class="pm-p">{t("Puerto Rico's fiscal year (FY) runs from July to June and is named by the year it ends: FY 2026 is July 2025 to June 2026. Each line adds up the months from July: where a line ends is the year's total. The darkest line is the current fiscal year.", "El año fiscal (AF) de Puerto Rico va de julio a junio y lleva el nombre del año en que termina: el AF 2026 es de julio de 2025 a junio de 2026. Cada línea suma los meses desde julio: donde termina una línea está el total del año. La línea más oscura es el año fiscal en curso.")}</p>
    <div class="pr-toggle" id="prMetric" role="group" aria-label="{t("Measure", "Medida")}"><button type="button" data-m="saidi" aria-pressed="true">{t("Hours without power", "Horas sin luz")}</button><button type="button" data-m="saifi" aria-pressed="false">{t("Interruptions", "Interrupciones")}</button></div>
    <div class="card pm-chart" id="prFiscal" data-t="skip"></div>
    <p class="pm-small" id="prFiscalRead" data-t="skip"></p>
  </section>

  <section class="block" id="districts">
    <h2><span class="ms-icon" aria-hidden="true">table_view</span>{t(f"2 · LUMA's {nd} districts", f"2 · Los {nd} distritos de LUMA")}</h2>
    <p class="pm-p">{t("LUMA divides the grid into districts named after a town; a district serves its town and the ones around it, and LUMA publishes no map of them. The table is the last 12 months; select a column heading to sort, or a district to see it month by month below. 'East' marks the three districts of FPR's Eastern Region baseline.", "LUMA divide la red en distritos con el nombre de un pueblo; un distrito sirve a su pueblo y a los de alrededor, y LUMA no publica un mapa de ellos. La tabla es de los últimos 12 meses; seleccione el encabezado de una columna para ordenar, o un distrito para verlo mes a mes abajo. «Este» marca los tres distritos de la línea base de la Región Este de FPR.")}</p>
    <div class="card pm-tablebox" id="prDistricts"></div>
    <p class="pm-small" id="prDistrictsRead" data-t="skip"></p>
    <div id="prOne"><div class="pm-controls"><label>{t("District", "Distrito")} <select id="prSel"></select></label></div>
    <div class="card pm-chart" id="prOneChart" data-t="skip"></div></div>
  </section>

  <section class="block" id="where">
    <h2><span class="ms-icon" aria-hidden="true">power_off</span>{t("3 · Where the outages start", "3 · Dónde empiezan las interrupciones")}</h2>
    <p class="pm-p">{t("Each bar is a fiscal year's hours without power per customer, split by where the outage started: in distribution, the lines that run along the streets to homes and businesses, or in transmission and substations, the high-voltage network that carries power across the island.", "Cada barra muestra las horas sin luz por cliente de un año fiscal, según dónde empezó la interrupción: en la distribución, las líneas que van por las calles hasta los hogares y negocios, o en la transmisión y las subestaciones, la red de alto voltaje que lleva la electricidad por la isla.")}</p>
    <div class="card pm-chart" id="prWhere" data-t="skip"></div>
    <p class="pm-small" id="prWhereRead" data-t="skip"></p>
  </section>

  <section class="block" id="missing">
    <h2><span class="ms-icon" aria-hidden="true">visibility_off</span>{t("4 · What LUMA's monthly figures leave out", "4 · Lo que las cifras mensuales de LUMA dejan fuera")}</h2>
    <p class="pm-p">{t("Every year the utility also reports its reliability to the US Energy Information Administration (EIA), counted with the national standard (IEEE 1366), with and without the days of major events, and including the outages caused by a lack of generation. The three bars are the same year, 2025, counted three ways.", "Cada año la empresa también informa su confiabilidad a la Administración de Información de Energía de EE. UU. (EIA), contada con la norma nacional (IEEE 1366), con y sin los días de eventos mayores, e incluidas las interrupciones causadas por falta de generación. Las tres barras son el mismo año, 2025, contado de tres maneras.")}</p>
    <div class="card pm-chart" id="prMissing" data-t="skip"></div>
    <p class="pm-small" id="prMissingRead" data-t="skip"></p>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("The measures.", "Las medidas.")}</b> {t("SAIDI is the total minutes customers were without power in a month divided by the number of customers: the minutes the average customer was without power. SAIFI is the number of times customers lost power divided by the number of customers: how many outages the average customer had. Their ratio, CAIDI, is how long an outage lasted on average. The page shows SAIDI in hours (minutes divided by 60).", "SAIDI es el total de minutos que los clientes estuvieron sin luz en un mes dividido entre el número de clientes: los minutos que el cliente promedio estuvo sin luz. SAIFI es el número de veces que los clientes perdieron la luz dividido entre el número de clientes: cuántas interrupciones tuvo el cliente promedio. Su razón, CAIDI, es cuánto duró en promedio una interrupción. La página muestra SAIDI en horas (minutos divididos entre 60).")}</div>
    <div class="note"><b>{t("What is counted.", "Qué se cuenta.")}</b> {t("LUMA's transmission and distribution (T&D) measures: outages that started in its lines and substations, normalized as LUMA reports them, without major event days, catastrophic events or outages caused by a lack of generation. LUMA began reporting the figures that include them in March 2026, and its workbook has no values for them yet.", "Las medidas de transmisión y distribución (T&D) de LUMA: interrupciones que empezaron en sus líneas y subestaciones, normalizadas como LUMA las informa, sin días de eventos mayores, eventos catastróficos ni interrupciones causadas por falta de generación. LUMA empezó a informar las cifras que las incluyen en marzo de 2026, y su libro de Excel aún no tiene valores para ellas.")}</div>
    <div class="note"><b>{t("The fiscal year.", "El año fiscal.")}</b> {t("A fiscal year (FY) runs from July to June and is named by the year it ends: FY 2026 is July 2025 to June 2026. The current year is compared with the same months of the earlier years.", "Un año fiscal (AF) va de julio a junio y lleva el nombre del año en que termina: el AF 2026 es de julio de 2025 a junio de 2026. El año en curso se compara con los mismos meses de los años anteriores.")}</div>
    <div class="note"><b>{t("What the page does not do.", "Lo que la página no hace.")}</b> {t("It does not show outages by municipio or street, the causes of each outage, or the years before June 2021, when PREPA ran the grid and reported by region with another method. LUMA's districts are not municipios. FPR's Eastern Region baseline (2025) showed these measures from the Energy Bureau's dashboard; this page uses the filings themselves, which are updated every month.", "No muestra interrupciones por municipio o calle, las causas de cada interrupción ni los años antes de junio de 2021, cuando la AEE operaba la red e informaba por región con otro método. Los distritos de LUMA no son municipios. La línea base de la Región Este de FPR (2025) mostró estas medidas del tablero del Negociado de Energía; esta página usa los informes mismos, que se actualizan cada mes.")}</div>
    <div class="note"><b>{t("The Energy page.", "La página de Energía.")}</b> {t("Section 4 of the Energy page shows the same monthly figures next to where Puerto Rico's electricity comes from and what it costs. This page goes further into the fiscal years, the districts and what the figures leave out.", "La sección 4 de la página de Energía muestra las mismas cifras mensuales junto a de dónde viene la electricidad de Puerto Rico y cuánto cuesta. Esta página profundiza en los años fiscales, los distritos y lo que las cifras dejan fuera.")} <a href="energy.html#reliability">{t("Go to the Energy page", "Ir a la página de Energía")}</a></div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("LUMA Energy, filed with the Puerto Rico Energy Bureau.", "LUMA Energy, presentado al Negociado de Energía de Puerto Rico.")}</b> {t("Case NEPR-MI-2019-0007, where LUMA files its performance metrics every month: its master workbook (Resumen Métricas Máster), sheet T&D, the newest one on the docket. Public regulatory filings; the Bureau states no terms of use.", "Caso NEPR-MI-2019-0007, donde LUMA presenta cada mes sus métricas de desempeño: su libro maestro (Resumen Métricas Máster), hoja T&D, el más reciente del caso. Documentos públicos de un caso regulatorio; el Negociado no indica términos de uso.")} <a href="https://energia.pr.gov/en/dockets/?docket=nepr-mi-2019-0007" target="_blank" rel="noopener">{t("The docket", "El caso")}</a></div>
    <div class="note"><b>{t("US Energy Information Administration (EIA).", "Administración de Información de Energía de EE. UU. (EIA).")}</b> {t("Form EIA-861, 2025, reliability of Puerto Rico's utility (section 4). US Government data, public domain.", "Formulario EIA-861, 2025, confiabilidad de la empresa eléctrica de Puerto Rico (sección 4). Datos del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Data and method.", "Datos y método.")}</b> {t("The data file is data/energy.json (energy_series.py), the same file as the Energy page, rebuilt when LUMA files a new month. The method is in the script's header in the project repository.", "El archivo de datos es data/energy.json (energy_series.py), el mismo de la página de Energía, que se prepara de nuevo cuando LUMA presenta un mes nuevo. El método está en el encabezado del script en el repositorio del proyecto.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: Electric service reliability, PR Data Observatory, Snapshot 2026-12 (draft). Data: LUMA Energy, monthly performance metrics filed with the Puerto Rico Energy Bureau, case NEPR-MI-2019-0007; US Energy Information Administration, Form EIA-861.", "Foundation for Puerto Rico, Área de conocimiento: Confiabilidad eléctrica, Observatorio de Datos de PR, Corte de datos 2026-12 (borrador). Datos: LUMA Energy, métricas de desempeño mensuales presentadas al Negociado de Energía de Puerto Rico, caso NEPR-MI-2019-0007; Administración de Información de Energía de EE. UU., Formulario EIA-861.")}</div>
  </section>
</main>
<div class="pr-tip" id="prTip" hidden data-t="skip"></div>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/power_reliability_page.js?v=2"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    # A note is translated as one unit, by its innerHTML: its lead, its text and the link that may end it.
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*?)(?: (<a [^>]*>)([^<]*)</a>)?</(?:div|p)>", page):
        lead, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key, val = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split()), f"<b>{html.escape(ES[lead], quote=False)}</b> {html.escape(ES[body], quote=False)}"
        if m.group(3):
            link = " ".join(html.unescape(m.group(4)).split())
            key += f" {m.group(3)}{m.group(4)}</a>"
            val += f" {m.group(3)}{html.escape(ES[link], quote=False)}</a>"
            ES.pop(link)
        ES[key] = val
        ES.pop(lead, None)
        ES.pop(body, None)
    (ROOT / "site" / "power-reliability.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Electric service reliability page of the Knowledge Area (power-reliability.html) and site/js/power_reliability_page.js. Written by docs/analysis/power-reliability-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "power.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/power-reliability.html and i18n_src/es/power.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
