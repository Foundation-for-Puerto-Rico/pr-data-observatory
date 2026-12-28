"""Writes the Knowledge Area page "Air travel" (site/air-travel.html) and its Spanish (i18n_src/es/air_travel.json).

  python docs/analysis/air-travel-2026-12/make_page.py   read site/data/air_travel.json (python air_travel.py makes it); write the page and the Spanish of
                                                          the page and of site/js/air_travel_page.js. Then run python i18n.py.

Passengers, seats, flights and cargo on every non-stop flight into and out of Puerto Rico since 1990, from BTS's T-100 Segment (All Carriers). HANDOFF
decision 120. It follows the pattern of the page "15 minutes from here" (docs/analysis/reach15-2026-12/make_page.py): every string is written once, as an
(English, Spanish) pair, and every figure in the static text is read from the data file; the charts' figures are the script's (js/air_travel_page.js).
No airline is named (decision 120). Prepared with Claude (AI) for FPR, 2026-12-04.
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


JS = [   # the strings of site/js/air_travel_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("{v} million", "{v} millones"), ("{v} passengers", "{v} pasajeros"), ("{v} million passengers", "{v} millones de pasajeros"),
    ("{code} · {name}, {muni}", "{code} · {name}, {muni}"),
    ("Puerto Rico, every airport", "Puerto Rico, todos los aeropuertos"), ("Without airline passengers in the last five years", "Sin pasajeros de aerolíneas en los últimos cinco años"),
    ("From {m0} to {m1}, {i} flew into Puerto Rico from outside the island and {o} flew out: {c} more than in the 12 months before. The busiest full year on record was {y}, with {t} both ways.",
     "De {m0} a {m1}, {i} llegaron en avión a Puerto Rico desde fuera de la isla y {o} salieron: {c} más que en los 12 meses anteriores. El año completo con más pasajeros fue {y}, con {t} en ambas direcciones."),
    ("From {m0} to {m1}, {i} flew into Puerto Rico from outside the island and {o} flew out: {c} fewer than in the 12 months before. The busiest full year on record was {y}, with {t} both ways.",
     "De {m0} a {m1}, {i} llegaron en avión a Puerto Rico desde fuera de la isla y {o} salieron: {c} menos que en los 12 meses anteriores. El año completo con más pasajeros fue {y}, con {t} en ambas direcciones."),
    ("Arriving from outside Puerto Rico", "Llegan desde fuera de Puerto Rico"), ("Leaving for outside Puerto Rico", "Salen hacia fuera de Puerto Rico"),
    ("Flights within Puerto Rico", "Vuelos dentro de Puerto Rico"),
    ("{where}: passengers in the 12 months to each month", "{where}: pasajeros en los 12 meses hasta cada mes"), ("{where}: passengers each month", "{where}: pasajeros cada mes"),
    ("Passengers arriving and leaving by air, {a} to {b}", "Pasajeros que llegan y salen en avión, de {a} a {b}"),
    ("The first passengers of {code} in the data are of {m}.", "Los primeros pasajeros de {code} en los datos son de {m}."),
    ("{where}: passengers by year", "{where}: pasajeros por año"), ("Year", "Año"), ("Arriving", "Llegan"), ("Leaving", "Salen"),
    ("Arriving minus leaving", "Llegan menos salen"), ("Within Puerto Rico", "Dentro de Puerto Rico"), ("{y} (first {n} months)", "{y} (primeros {n} meses)"),
    ("Passengers arriving minus passengers leaving, each full year, {a} to {b}", "Pasajeros que llegan menos pasajeros que salen, cada año completo, de {a} a {b}"),
    ("Arriving minus leaving by year", "Llegan menos salen, por año"),
    ("12 months to", "12 meses hasta"), ("Month", "Mes"),   # the first column of the charts' tables (js/core/charts.js)
    ("In {n} of the {t} full years, more passengers left Puerto Rico by air than arrived. In {y}, the difference was {v}.",
     "En {n} de los {t} años completos salieron de Puerto Rico en avión más pasajeros de los que llegaron. En {y}, la diferencia fue {v}."),
    ("Seats on flights to and from Puerto Rico, each full year", "Asientos en los vuelos hacia y desde Puerto Rico, cada año completo"), ("Seats", "Asientos"), ("Passengers", "Pasajeros"),
    ("Seats and passengers by year", "Asientos y pasajeros por año"),
    ("In {y}, {f} of the seats were filled; the highest share was {b} in {yb}.", "En {y} se ocupó el {f} de los asientos; la proporción más alta fue {b}, en {yb}."),
    ("Seats, passengers and the share of seats filled by year", "Asientos, pasajeros y proporción de asientos ocupados por año"), ("Seats filled", "Asientos ocupados"), ("Flights", "Vuelos"),
    ("Freight and mail by air, millions of pounds, each full year", "Carga y correo por avión, millones de libras, cada año completo"), ("Freight and mail by year", "Carga y correo por año"),
    ("In {y}, {i} million pounds of freight and mail arrived by air and {o} million left: about {t} metric tons both ways.",
     "En {y} llegaron por avión {i} millones de libras de carga y correo y salieron {o} millones: unas {t} toneladas métricas en ambas direcciones."),
    ("Every Puerto Rico airport", "Todos los aeropuertos de Puerto Rico"), ("Everywhere", "Todos los lugares"),
    ("Passengers by where the other end of the flight is, {y}", "Pasajeros según dónde está el otro extremo del vuelo, {y}"), ("Other end of the flight", "Otro extremo del vuelo"),
    ("Passengers, both ways", "Pasajeros, en ambas direcciones"), ("Chart", "Gráfica"),
    ("Routes of {y}, by passengers both ways", "Rutas de {y}, por pasajeros en ambas direcciones"), ("Airport at the other end", "Aeropuerto en el otro extremo"),
    ("Puerto Rico airports", "Aeropuertos de Puerto Rico"), ("Airlines", "Aerolíneas"), ("No passenger flights in that year and place.", "No hubo vuelos de pasajeros en ese año y lugar."),
    ("Show all {n} routes", "Ver las {n} rutas"),
    ("{n} routes with passengers in {y}. The busiest: {a}, with {p} passengers both ways.", "{n} rutas con pasajeros en {y}. La de más pasajeros: {a}, con {p} pasajeros en ambas direcciones."),
    # the regions
    ("United States (mainland)", "Estados Unidos (continente)"), ("US Virgin Islands", "Islas Vírgenes de EE. UU."), ("Rest of the Caribbean", "Resto del Caribe"),
    ("Latin America", "América Latina"), ("Canada", "Canadá"), ("Europe", "Europa"), ("Other countries", "Otros países"),
]
COUNTRIES = [   # the countries of the routes, as BTS names them
    ("Angola", "Angola"), ("Anguilla", "Anguila"), ("Antigua and Barbuda", "Antigua y Barbuda"), ("Argentina", "Argentina"), ("Aruba", "Aruba"),
    ("Australia", "Australia"), ("Barbados", "Barbados"), ("Belgium", "Bélgica"), ("Belize", "Belice"), ("Bermuda", "Bermudas"), ("Bolivia", "Bolivia"),
    ("Bonaire, Sint Eustatius, and Saba", "Bonaire, San Eustaquio y Saba"), ("Brazil", "Brasil"), ("British Virgin Islands", "Islas Vírgenes Británicas"),
    ("Cape Verde", "Cabo Verde"), ("Cayman Islands", "Islas Caimán"), ("Colombia", "Colombia"), ("Costa Rica", "Costa Rica"), ("Cuba", "Cuba"),
    ("Curacao", "Curazao"), ("Czech Republic", "República Checa"), ("Denmark", "Dinamarca"), ("Dominica", "Dominica"), ("Dominican Republic", "República Dominicana"),
    ("Ecuador", "Ecuador"), ("Egypt", "Egipto"), ("El Salvador", "El Salvador"), ("Equatorial Guinea", "Guinea Ecuatorial"), ("Finland", "Finlandia"),
    ("France", "Francia"), ("French Guiana", "Guayana Francesa"), ("Germany", "Alemania"), ("Ghana", "Ghana"), ("Grenada", "Granada"), ("Guadeloupe", "Guadalupe"),
    ("Guatemala", "Guatemala"), ("Guinea", "Guinea"), ("Guyana", "Guyana"), ("Haiti", "Haití"), ("Honduras", "Honduras"), ("Iceland", "Islandia"), ("Iran", "Irán"),
    ("Ireland", "Irlanda"), ("Italy", "Italia"), ("Jamaica", "Jamaica"), ("Martinique", "Martinica"), ("Mexico", "México"), ("Montserrat", "Montserrat"),
    ("Namibia", "Namibia"), ("Nepal", "Nepal"), ("Netherlands", "Países Bajos"), ("Nicaragua", "Nicaragua"), ("Nigeria", "Nigeria"), ("Norway", "Noruega"),
    ("Panama", "Panamá"), ("Paraguay", "Paraguay"), ("Peru", "Perú"), ("Portugal", "Portugal"), ("Saint Barthelemy", "San Bartolomé"),
    ("Saint Kitts and Nevis", "San Cristóbal y Nieves"), ("Saint Lucia", "Santa Lucía"), ("Saint Martin", "San Martín"),
    ("Saint Vincent and the Grenadines", "San Vicente y las Granadinas"), ("Senegal", "Senegal"), ("Sint Maarten", "Sint Maarten"), ("South Africa", "Sudáfrica"),
    ("Spain", "España"), ("Suriname", "Surinam"), ("Sweden", "Suecia"), ("Switzerland", "Suiza"), ("The Bahamas", "Bahamas"), ("The Gambia", "Gambia"),
    ("Trinidad and Tobago", "Trinidad y Tobago"), ("Turkey", "Turquía"), ("Turks and Caicos Islands", "Islas Turcas y Caicos"), ("United Kingdom", "Reino Unido"),
    ("Uruguay", "Uruguay"), ("Venezuela", "Venezuela"),
]
for en, es in JS + COUNTRIES:
    t(en, es)


def month(ym):
    y, m = int(ym[:4]), int(ym[5:])
    return f"{MONTHS_EN[m - 1]} {y}", f"{MONTHS_ES[m - 1]} de {y}"


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def build():
    D = json.loads((ROOT / "site" / "data" / "air_travel.json").read_text(encoding="utf-8"))
    R = json.loads((ROOT / "site" / "data" / "air_routes.json").read_text(encoding="utf-8"))
    COUNTRY_SET = {v[1] for v in R["places"].values() if v[2] not in ("mainland", "usvi")}
    missing = COUNTRY_SET - {en for en, _ in COUNTRIES + JS}
    if missing:
        raise SystemExit(f"add the Spanish of these countries to COUNTRIES: {sorted(missing)}")
    last_en, last_es = month(D["latest"])
    first_en, first_es = month(D["months"][0])
    read_en, read_es = day(D["as_of"])
    y0 = D["months"][0][:4]
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    I18N_V = 73   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "warning", "flight", "flight_land", "show_chart", "balance",
                                                                                              "public", "airline_seat_recline_normal", "inventory_2"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Air travel", "Área de conocimiento · Viajes en avión")}</title>
<meta name="description" content="{t("Passengers, seats, flights and cargo on every non-stop flight into and out of Puerto Rico, by airport, month and route, since 1990.", "Pasajeros, asientos, vuelos y carga de cada vuelo sin escalas que llega a Puerto Rico o sale de la isla, por aeropuerto, mes y ruta, desde 1990.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v=1">
<link rel="stylesheet" href="css/air_travel.css?v=3">
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="airtravel"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Air travel", "Área de conocimiento · Viajes en avión")}</b><span>{t("Who flies in and out of Puerto Rico, from where, and how full the planes are", "Cuántos llegan y salen de Puerto Rico en avión, desde dónde y cuán llenos van los aviones")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="airtravel"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#trend">{t("Over time", "En el tiempo")}</a><a href="#balance">{t("Arriving minus leaving", "Llegan menos salen")}</a><a href="#routes">{t("Routes", "Rutas")}</a><a href="#seats">{t("Seats", "Asientos")}</a><a href="#cargo">{t("Cargo", "Carga")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Infrastructure", "Área de conocimiento · Infraestructura")}</div>
    <h1>{t("Air travel to and from Puerto Rico", "Viajes en avión hacia y desde Puerto Rico")}</h1>
    <p class="lede">{t(f"Every non-stop flight that lands in Puerto Rico or leaves it, as the airlines report it to the US Bureau of Transportation Statistics (BTS): passengers, seats, flights, freight and mail, by airport and month from {first_en} to {last_en}, and by route each year.", f"Cada vuelo sin escalas que aterriza en Puerto Rico o sale de la isla, según las aerolíneas lo informan al Negociado de Estadísticas de Transportación de EE. UU. (BTS): pasajeros, asientos, vuelos, carga y correo, por aeropuerto y mes de {first_es} a {last_es}, y por ruta cada año.")}</p>
    <p class="pm-p" id="atNow" data-t="skip" aria-live="polite"></p>
    <div class="note caution"><b>{t("Passengers, not people.", "Pasajeros, no personas.")}</b> {t("A passenger is counted on each flight. Someone who changes planes in San Juan is counted arriving and leaving, and a round trip counts twice. The figures count trips, not travelers.", "Un pasajero se cuenta en cada vuelo. Quien cambia de avión en San Juan se cuenta al llegar y al salir, y un viaje de ida y vuelta cuenta dos veces. Las cifras cuentan viajes, no viajeros.")}</div>
  </section>

  <section class="block" id="trend">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("1 · Passengers over time", "1 · Los pasajeros en el tiempo")}</h2>
    <p class="pm-p">{t("Passengers on flights that arrive from outside Puerto Rico and that leave for outside it. The 12-month total smooths the seasons; each month shows them.", "Pasajeros de los vuelos que llegan desde fuera de Puerto Rico y de los que salen hacia fuera. El total de 12 meses suaviza las temporadas; cada mes las muestra.")}</p>
    <div class="pm-controls"><label>{t("Airport", "Aeropuerto")} <select id="atAp"></select></label> <label>{t("Show", "Mostrar")} <select id="atView"><option value="y12">{t("12-month total", "Total de 12 meses")}</option><option value="m">{t("Each month", "Cada mes")}</option></select></label></div>
    <div class="card pm-chart" id="atTrend" data-t="skip"></div>
    <p class="pm-p" id="atRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="atYears" data-t="skip"></div></details>
  </section>

  <section class="block" id="balance">
    <h2><span class="ms-icon" aria-hidden="true">balance</span>{t("2 · Arriving minus leaving", "2 · Llegan menos salen")}</h2>
    <p class="pm-p">{t("Each full year, the passengers who flew into Puerto Rico minus those who flew out.", "Cada año completo, los pasajeros que llegaron en avión a Puerto Rico menos los que salieron.")}</p>
    <div class="card pm-chart" id="atNet" data-t="skip"></div>
    <p class="pm-p" id="atNetRead" data-t="skip" aria-live="polite"></p>
    <div class="note caution"><b>{t("This is not migration.", "Esto no es migración.")}</b> {t("The difference mixes visitors who have not left yet, residents who travel, people who change planes and people who move. Trips by sea, private planes and the last flights of a year all shift it. It shows how the flows compare, not how many people moved to or from Puerto Rico.", "La diferencia mezcla a visitantes que aún no se han ido, residentes que viajan, personas que cambian de avión y personas que se mudan. Los viajes por mar, los aviones privados y los últimos vuelos de un año la mueven. Muestra cómo se comparan los flujos, no cuántas personas se mudaron a Puerto Rico o se fueron.")}</div>
  </section>

  <section class="block" id="routes">
    <h2><span class="ms-icon" aria-hidden="true">public</span>{t("3 · Routes: where the flights come from and go to", "3 · Rutas: de dónde vienen y a dónde van los vuelos")}</h2>
    <p class="pm-p">{t("Every airport outside Puerto Rico with a non-stop passenger flight to or from the island in a year. A traveler who changes planes in Miami counts on the Miami route, not on the route of the final destination.", "Cada aeropuerto fuera de Puerto Rico con un vuelo de pasajeros sin escalas hacia o desde la isla en un año. Un viajero que cambia de avión en Miami cuenta en la ruta de Miami, no en la de su destino final.")}</p>
    <div class="pm-controls"><label>{t("Year", "Año")} <select id="atYear"></select></label> <label>{t("Puerto Rico airport", "Aeropuerto de Puerto Rico")} <select id="atRap"></select></label> <label>{t("Other end", "Otro extremo")} <select id="atRegion"></select></label></div>
    <div class="card pm-tablebox" id="atRegions" data-t="skip"></div>
    <p class="pm-p" id="atRoutesRead" data-t="skip" aria-live="polite"></p>
    <div class="card pm-tablebox" id="atRoutes" data-t="skip"></div>
    <p><button class="pm-btn" id="atMore" type="button" data-t="skip" hidden></button></p>
    <p class="pm-small">{t("Seats filled: the passengers of the route both ways over its seats both ways. The number of airlines is shown when one Puerto Rico airport is selected; no airline is named.", "Asientos ocupados: los pasajeros de la ruta en ambas direcciones entre sus asientos en ambas direcciones. El número de aerolíneas se muestra cuando se selecciona un aeropuerto de Puerto Rico; no se nombra ninguna aerolínea.")}</p>
  </section>

  <section class="block" id="seats">
    <h2><span class="ms-icon" aria-hidden="true">airline_seat_recline_normal</span>{t("4 · Seats and how full the flights are", "4 · Los asientos y cuán llenos van los vuelos")}</h2>
    <p class="pm-p">{t("The seats offered on flights to and from Puerto Rico each year, beside the passengers who filled them.", "Los asientos que ofrecieron los vuelos hacia y desde Puerto Rico cada año, junto a los pasajeros que los ocuparon.")}</p>
    <div class="card pm-chart" id="atSeats" data-t="skip"></div>
    <p class="pm-p" id="atSeatsRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="atSeatsTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="cargo">
    <h2><span class="ms-icon" aria-hidden="true">inventory_2</span>{t("5 · Freight and mail", "5 · Carga y correo")}</h2>
    <p class="pm-p">{t("The weight of freight and mail on the same flights, passenger and all-cargo, each year. Goods that come or go by sea are not counted.", "El peso de la carga y el correo en los mismos vuelos, de pasajeros y de solo carga, cada año. No se cuentan los bienes que llegan o salen por mar.")}</p>
    <div class="card pm-chart" id="atCargo" data-t="skip"></div>
    <p class="pm-p" id="atCargoRead" data-t="skip" aria-live="polite"></p>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("Airlines that report.", "Las aerolíneas que informan.")}</b> {t("U.S. airlines and foreign airlines that fly to the United States report every flight. Small commuter airlines, such as those that fly to Vieques and Culebra, report only from October 2002, so the counts of the small airports start then. Private planes and air taxis that do not report are not counted.", "Las aerolíneas de EE. UU. y las extranjeras que vuelan a Estados Unidos informan cada vuelo. Las aerolíneas pequeñas de cercanías, como las que vuelan a Vieques y Culebra, informan solo desde octubre de 2002, así que las cifras de los aeropuertos pequeños empiezan entonces. No se cuentan los aviones privados ni los taxis aéreos que no informan.")}</div>
    <div class="note"><b>{t("The newest months.", "Los meses más recientes.")}</b> {t(f"BTS publishes each month about three months later, once the foreign airlines have reported, and the airlines may correct a month later on. The data runs to {last_en}; it was read on {read_en}.", f"El BTS publica cada mes unos tres meses después, cuando las aerolíneas extranjeras ya informaron, y las aerolíneas pueden corregir un mes más adelante. Los datos llegan a {last_es}; se leyeron el {read_es}.")}</div>
    <div class="note"><b>{t("Seats filled.", "Asientos ocupados.")}</b> {t("For one route, the passengers over the seats is the route's load factor. For a year or a group of routes it is the plain share of all seats, not weighted by distance as BTS's load factor is, so it can differ from BTS's figure by a point or two.", "Para una ruta, los pasajeros entre los asientos es el factor de ocupación de la ruta. Para un año o un grupo de rutas es la proporción simple de todos los asientos, sin ponderar por distancia como el factor de ocupación del BTS, así que puede diferir de la cifra del BTS por un punto o dos.")}</div>
    <div class="note"><b>{t("Flights within Puerto Rico.", "Vuelos dentro de Puerto Rico.")}</b> {t("Flights between two Puerto Rico airports, such as San Juan to Vieques, are shown apart in section 1 and are counted once, at the airport where they land. They are not in the arrivals, the departures or the routes.", "Los vuelos entre dos aeropuertos de Puerto Rico, como de San Juan a Vieques, se muestran aparte en la sección 1 y se cuentan una vez, en el aeropuerto donde aterrizan. No están en las llegadas, las salidas ni las rutas.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("The rows.", "Las filas.")}</b> {t(f"BTS's table T-100 Segment (All Carriers) has one row for each airline, pair of airports, aircraft type, service class and month. The Observatory reads every row since {y0} with an origin or a destination in Puerto Rico and adds them up: by airport and month for sections 1, 2, 4 and 5, by route and year for section 3. Arrivals are the rows that land in Puerto Rico from elsewhere; departures, the rows that leave for elsewhere.", f"La tabla T-100 Segment (All Carriers) del BTS tiene una fila por aerolínea, par de aeropuertos, tipo de avión, clase de servicio y mes. El Observatorio lee cada fila desde {y0} con origen o destino en Puerto Rico y las suma: por aeropuerto y mes para las secciones 1, 2, 4 y 5, y por ruta y año para la sección 3. Las llegadas son las filas que aterrizan en Puerto Rico desde otro lugar; las salidas, las que salen hacia otro lugar.")}</div>
    <div class="note"><b>{t("Freight and mail.", "Carga y correo.")}</b> {t("In pounds, as the airlines report them, on passenger flights and on all-cargo flights. A metric ton is 2,204.6 pounds.", "En libras, como las informan las aerolíneas, en los vuelos de pasajeros y en los de solo carga. Una tonelada métrica son 2,204.6 libras.")}</div>
    <div class="note"><b>{t("The same source as the Visitor economy page.", "La misma fuente que la página de Economía del visitante.")}</b> {t("The Visitor economy page shows arrivals by airport and origin from FPR's visitor economy model, which keeps its own copy of this BTS table. That page counts the flights from Vieques and Culebra among San Juan's arrivals; with them added back, the two agree to the passenger, except where BTS corrected a month after the model's copy was made.", "La página de Economía del visitante muestra las llegadas por aeropuerto y origen del modelo de economía del visitante de FPR, que guarda su propia copia de esta tabla del BTS. Esa página cuenta los vuelos desde Vieques y Culebra entre las llegadas a San Juan; al sumarlos, las dos coinciden hasta el último pasajero, salvo en los meses que el BTS corrigió después de hacerse la copia del modelo.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is air_travel.py and js/air_travel_page.js in the project repository, and the data files have entries in the data dictionary (search for 'air travel').", "El código es air_travel.py y js/air_travel_page.js en el repositorio del proyecto, y los archivos de datos tienen entradas en el diccionario de datos (busque «viajes en avión»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Flights.", "Vuelos.")}</b> {t("US Bureau of Transportation Statistics, TranStats, Air Carrier Statistics (Form 41 Traffic), table T-100 Segment (All Carriers). A work of the US Government, in the public domain.", "Negociado de Estadísticas de Transportación de EE. UU. (BTS), TranStats, Air Carrier Statistics (Form 41 Traffic), tabla T-100 Segment (All Carriers). Obra del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/air_travel.json and data/air_routes.json (air_travel.py).", "data/air_travel.json y data/air_routes.json (air_travel.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Air travel, PR Data Observatory, data to {last_en}. Data: US Bureau of Transportation Statistics, T-100 Segment (All Carriers).", f"Foundation for Puerto Rico, Área de conocimiento: Viajes en avión, Observatorio de Datos de PR, datos hasta {last_es}. Datos: Negociado de Estadísticas de Transportación de EE. UU., T-100 Segment (All Carriers).")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/air_travel_page.js?v=4"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    base = dict(ES)   # a lead and its note: one Spanish entry for the pair, as the page's text is read whole
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*)</(?:div|p)>", page):
        lead, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split())
        ES[key] = f"<b>{html.escape(base[lead], quote=False)}</b> {html.escape(base[body], quote=False)}"
        ES.pop(lead, None)
        ES.pop(body, None)
    (ROOT / "site" / "air-travel.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page Air travel of the Knowledge Area (air-travel.html) and site/js/air_travel_page.js. Written by docs/analysis/air-travel-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "air_travel.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/air-travel.html and i18n_src/es/air_travel.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
