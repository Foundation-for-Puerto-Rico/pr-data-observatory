"""Writes the Knowledge Area page "Tourism supply" (site/tourism-supply.html) and its Spanish (i18n_src/es/tourism_supply.json).

  python docs/analysis/tourism-supply-2026-12/make_page.py   read site/data/tourism_supply.json (python tourism_supply.py makes it); write the page and
                                                              the Spanish of the page and of site/js/tourism_supply_page.js. Then run python i18n.py.

The inventory of tourism places of Puerto Rico from Overture Maps, counted by category, type, municipio and tourism region, with the Tourism Company's
endorsed lodging beside it. HANDOFF decision 131, step 1: the dashboard of FPR's VIEWPR application carried over to open data (no figure from Google).
It follows the pattern of the page "Birds of Puerto Rico" (docs/analysis/birds-2026-12/make_page.py): every string is written once, as an
(English, Spanish) pair, and every figure in the static text is read from the data file; the charts' figures are the script's
(js/tourism_supply_page.js). The map of section 1 draws the places the main map draws (js/tourism_supply_map.js); no withheld place and no contact detail is shown. Prepared with Claude (AI) for FPR, 2026-12-10.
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


TYPES = [   # the types of build.py's taxonomy, with the Spanish the map already uses (i18n_src/es/labels_places.json)
    ("Restaurants", "Restaurantes"), ("Bars", "Bares"), ("Cafes", "Cafés"), ("Hotels", "Hoteles"), ("Historic Sites", "Sitios históricos"), ("Bakeries", "Panaderías"),
    ("Parks", "Parques"), ("Beaches", "Playas"), ("Tourist Attractions", "Atracciones turísticas"), ("Cultural Attractions", "Atracciones culturales"),
    ("Vacation Properties", "Alquileres vacacionales"), ("Scenic Areas", "Áreas panorámicas"), ("Lodging", "Alojamiento"), ("Transportation", "Transporte"),
    ("Museums", "Museos"), ("Adventure Operators", "Operadores de aventura"), ("Tour Operators", "Operadores turísticos"),
    ("Cultural Experience Providers", "Proveedores de experiencias culturales"), ("Nightlife", "Vida nocturna"), ("Marinas", "Marinas"), ("Inns", "Posadas"),
    ("Nature Reserves", "Reservas naturales"), ("Guest Houses", "Casas de huéspedes"), ("Resorts", "Complejos turísticos"),
    ("Food Experiences", "Experiencias gastronómicas"), ("Visitor Centers", "Centros de visitantes"), ("Landmarks", "Lugares emblemáticos"), ("Food Markets", "Mercados de alimentos"),
]
JS = [   # the strings of site/js/tourism_supply_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("Press Enter to see the list of its places.", "Oprima Enter para ver la lista de sus lugares."),
    ("Attractions", "Atracciones"), ("Gastronomy", "Gastronomía"), ("Accommodations", "Alojamientos"), ("Visitor Services", "Servicios para visitantes"),
    ("All tourism places", "Todos los lugares turísticos"), ("tourism places", "lugares turísticos"),
    ("The {n} tourism places of {area} by category", "Los {n} lugares turísticos de {area} por categoría"),
    ("All regions", "Todas las regiones"), ("All municipios", "Todos los municipios"), ("All types", "Todos los tipos"),
    ("Pins", "Marcadores"), ("Grouped pins", "Marcadores agrupados"), ("Heat map", "Mapa de calor"), ("Heat map of the tourism places", "Mapa de calor de los lugares turísticos"),
    ("Places drawn per km², spread over {a} km around each place", "Lugares dibujados por km², repartidos en los {a} km alrededor de cada lugar"), ("middle of the bar: {a}", "mitad de la barra: {a}"), ("{n} places at this point", "{n} lugares en este punto"),
    ("Hexagons of 2 km²", "Hexágonos de 2 km²"), ("Hexagons of 10 km²", "Hexágonos de 10 km²"), ("Reset filters", "Restablecer filtros"),
    ("Tourism places in {area}: {n}.", "Lugares turísticos en {area}: {n}."),
    ("Counted and not drawn (private homes, holiday rentals of an entire home, or care and shelter services): {w}.",
     "Contados y no dibujados (viviendas privadas, alquileres vacacionales de una vivienda completa, o servicios de cuidado y albergue): {w}."),
    ("No place passes this choice.", "Ningún lugar cumple con esta selección."),
    # the lists behind the numbers (site/js/tourism_supply_list.js)
    ("Close", "Cerrar"), ("Name", "Nombre"), ("Tourism places", "Lugares turísticos"), ("{what} in {area}", "{what} en {area}"), ("{what} in {area}: {sign}", "{what} en {area}: {sign}"),
    ("Places in the list: {n}.", "Lugares en la lista: {n}."), ("{n} of the {all} places of the list match the search.", "{n} de los {all} lugares de la lista coinciden con la búsqueda."),
    ("Counted and not listed (private homes, holiday rentals of an entire home, or care and shelter services): {w}.",
     "Contados y no listados (viviendas privadas, alquileres vacacionales de una vivienda completa, o servicios de cuidado y albergue): {w}."),
    ("The figures of the page also count the places that no map draws and no list names.", "Las cifras de la página también cuentan los lugares que ningún mapa dibuja y ninguna lista nombra."),
    ("Search the list", "Buscar en la lista"), ("Save this list (CSV)", "Guardar esta lista (CSV)"), ("See on the map", "Ver en el mapa"),
    ("The first {n} of {all} places are shown.", "Se muestran los primeros {n} de {all} lugares."), ("Show {n} more", "Mostrar {n} más"),
    ("To copy or share this list, give credit, pass on the license texts and say what changed.", "Para copiar o compartir esta lista, dé crédito, entregue los textos de las licencias e indique qué cambió."),
    ("How to reuse the list", "Cómo reutilizar la lista"), ("see the list of its places", "ver la lista de sus lugares"),
    ("Website", "Sitio web"), ("Telephone", "Teléfono"), ("Social account", "Redes sociales"),
    ("yes", "sí"), ("no", "no"),
    # change over time (site/js/tourism_supply_change.js)
    ("From {first} to {last} the tourism places counted in Puerto Rico went from {a} to {b}: {n} more ({p}).",
     "De {first} a {last} los lugares turísticos contados en Puerto Rico pasaron de {a} a {b}: {n} más ({p})."),
    ("From {first} to {last} the tourism places counted in Puerto Rico went from {a} to {b}: {n} fewer ({p}).",
     "De {first} a {last} los lugares turísticos contados en Puerto Rico pasaron de {a} a {b}: {n} menos ({p})."),
    ("They rose in every municipio.", "Aumentaron en todos los municipios."),
    ("They rose in {up} municipios and fell in none; {same} stayed the same.", "Aumentaron en {up} municipios y no bajaron en ninguno; {same} quedaron igual."),
    ("They rose in {up} municipios and fell in {down}.", "Aumentaron en {up} municipios y bajaron en {down}."),
    ("They rose in {up} municipios, fell in {down} and stayed the same in {same}.", "Aumentaron en {up} municipios, bajaron en {down} y quedaron igual en {same}."),
    ("Only one release has been counted so far: the change will show from the next one.", "Hasta ahora se ha contado una sola versión: el cambio se verá desde la próxima."),
    ("Overture release {r}, downloaded {d}", "Versión {r} de Overture, descargada el {d}"),
    ("Tourism places of each municipio in the first and the newest release: select a heading to sort", "Lugares turísticos de cada municipio en la primera y la más reciente versión: seleccione un encabezado para ordenar"),
    ("Tourism places of Puerto Rico by category in each Overture release", "Lugares turísticos de Puerto Rico por categoría en cada versión de Overture"),
    ("Change", "Cambio"), ("Change (%)", "Cambio (%)"),
    ("Save the counts of every release (CSV)", "Guardar los conteos de cada versión (CSV)"),
    ("Overture release", "Versión de Overture"), ("Downloaded", "Descargada"), ("Municipio code", "Código del municipio"),
    # the Eastern Region baseline (site/js/tourism_supply_east.js)
    ("The Eastern Region has {n} tourism places in its {m} municipios: {p}% of the places of Puerto Rico, with {q}% of its residents. {hi} has the most ({hn}) and {lo} the fewest ({ln}). The Tourism Company endorses {e} lodgings there, with {r} rooms.",
     "La Región Este tiene {n} lugares turísticos en sus {m} municipios: el {p}% de los lugares de Puerto Rico, con el {q}% de sus residentes. {hi} tiene la mayor cantidad ({hn}) y {lo} la menor ({ln}). La Compañía de Turismo endosa allí {e} hospederías, con {r} habitaciones."),
    ("Its municipios are the same as those of the tourism region {g}.", "Sus municipios son los mismos que los de la región turística {g}."),
    ("Tourism places by type in each municipio of the Eastern Region, with the endorsed lodging", "Lugares turísticos por tipo en cada municipio de la Región Este, con las hospederías endosadas"),
    ("Save this table (CSV)", "Guardar esta tabla (CSV)"), ("Latitude", "Latitud"), ("Longitude", "Longitud"), ("Contributor of the listing", "Quién aportó el listado"), ("License of the row", "Licencia de la fila"),
    ("Credit", "Crédito"), ("Terms of reuse", "Términos de reutilización"),
    ("(unnamed)", "(sin nombre)"),
    ("Places © <a href=\"https://overturemaps.org/\">Overture Maps Foundation</a>", "Lugares © <a href=\"https://overturemaps.org/\">Overture Maps Foundation</a>"),
    ("{n} places drawn in this hexagon", "{n} lugares dibujados en este hexágono"),
    ("Places drawn in each hexagon of {a} km²", "Lugares dibujados en cada hexágono de {a} km²"),
    ("{what}: {n} places, {p}% of all", "{what}: {n} lugares, {p}% del total"),
    ("Category", "Categoría"), ("Places", "Lugares"), ("Share", "Proporción"),
    ("Tourism places by type: {what}", "Lugares turísticos por tipo: {what}"),
    ("{type} ({what}): {n} places", "{type} ({what}): {n} lugares"),
    ("Shade by", "Colorear por"),
    ("Map of the 78 municipios shaded by {what}", "Mapa de los 78 municipios coloreados según {what}"),
    ("{name}: {n} tourism places ({a} attractions, {g} gastronomy, {l} accommodations, {v} visitor services)",
     "{name}: {n} lugares turísticos ({a} atracciones, {g} gastronomía, {l} alojamientos, {v} servicios para visitantes)"),
    ("under {a}", "menos de {a}"), ("{a} to under {b}", "de {a} a menos de {b}"), ("{a} or more", "{a} o más"),
    ("{hi} has the most ({hv}); {z} municipios have none listed.", "{hi} tiene el mayor número ({hv}); {z} municipios no tienen ninguno en la lista."),
    ("From {hi} ({hv}) to {lo} ({lv}).", "De {hi} ({hv}) a {lo} ({lv})."),
    ("Tourism places by municipio and category: select a heading to sort", "Lugares turísticos por municipio y categoría: seleccione un encabezado para ordenar"),
    ("Municipio", "Municipio"), ("Tourism region", "Región turística"), ("All places", "Todos los lugares"), ("Puerto Rico", "Puerto Rico"),
    ("Tourism places of each tourism region, by category", "Lugares turísticos de cada región turística, por categoría"),
    ("{name}, {what}: {n} places", "{name}, {what}: {n} lugares"),
    ("The seven tourism regions: municipios, residents and tourism places by category", "Las siete regiones turísticas: municipios, residentes y lugares turísticos por categoría"),
    ("Municipios", "Municipios"), ("Residents (2020)", "Residentes (2020)"),
    ("Places to stay by tourism region: listings in Overture Maps, and endorsed lodging with its rooms",
     "Hospederías por región turística: listados en Overture Maps y hospederías endosadas con sus habitaciones"),
    ("Accommodation listings (Overture)", "Listados de alojamiento (Overture)"), ("Endorsed lodging", "Hospederías endosadas"),
    ("Rooms in endorsed lodging", "Habitaciones en hospederías endosadas"),
    ("With a website", "Con sitio web"), ("With a telephone", "Con teléfono"), ("With a social account", "Con cuenta en redes sociales"), ("With all three", "Con las tres"),
    ("None of the three", "Ninguna de las tres"), ("One", "Una"), ("Two", "Dos"), ("All three", "Las tres"),
    ("Share of tourism places whose listing had each sign of digital presence, by category", "Proporción de lugares turísticos cuyo listado tenía cada señal de presencia digital, por categoría"),
    ("Tourism places by how many of the three signs their listing had", "Lugares turísticos según cuántas de las tres señales tenía su listado"),
    ("{name}, {level}: {n} places, {p}", "{name}, {level}: {n} lugares, {p}"),
    ("Shade by the share", "Colorear por la proporción"),
    ("Map of the 78 municipios shaded by the share of tourism places: {what}", "Mapa de los 78 municipios coloreados según la proporción de lugares turísticos: {what}"),
    ("{name}: of {n} tourism places, {w} had a website, {p} a telephone and {s} a social account", "{name}: de {n} lugares turísticos, {w} tenían sitio web, {p} teléfono y {s} cuenta en redes sociales"),
    ("Digital presence by type of place: select a heading to sort", "Presencia digital por tipo de lugar: seleccione un encabezado para ordenar"),
    ("Type", "Tipo"),
    ("Places per km²", "Lugares por km²"), ("Places per 1,000 residents", "Lugares por cada 1,000 residentes"), ("Effective number of types", "Número efectivo de tipos"),
    ("Share in the busiest barrio", "Proporción en el barrio con más lugares"),
    ("{name}: {d} places per km², {r} per 1,000 residents; {t} types, as varied as {e} equally common types; {s} of its places in {b}",
     "{name}: {d} lugares por km², {r} por cada 1,000 residentes; {t} tipos, una oferta tan variada como {e} tipos igual de comunes; {s} de sus lugares en {b}"),
    ("Density, variety and concentration of tourism places by municipio: select a heading to sort", "Densidad, variedad y concentración de los lugares turísticos por municipio: seleccione un encabezado para ordenar"),
    ("Per km²", "Por km²"), ("Per 1,000 residents", "Por cada 1,000 residentes"), ("Types present", "Tipos presentes"), ("Busiest barrio", "Barrio con más lugares"),
    ("Its share", "Su proporción"), ("Barrios that hold half", "Barrios que reúnen la mitad"),
    ("Density and variety of tourism places by tourism region", "Densidad y variedad de los lugares turísticos por región turística"),
]
for en, es in JS + TYPES:
    t(en, es)


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def month(ym):
    y, m = ym.split("-")
    return f"{MONTHS_EN[int(m) - 1]} {y}", f"{MONTHS_ES[int(m) - 1]} de {y}"


def num(v):
    return f"{v:,}"


def build():
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    D = json.loads((ROOT / "site" / "data" / "tourism_supply.json").read_text(encoding="utf-8"))
    P, M = D["pr"], D["municipios"]
    missing = sorted({x["type"] for x in D["types"]} - {en for en, _ in TYPES})
    if missing:
        raise SystemExit(f"types {missing} have no Spanish name in TYPES")
    pct = lambda v: f"{100 * v / P['places']:.0f}"
    top = max(range(78), key=lambda i: M["places"][i])
    low = min(range(78), key=lambda i: M["places"][i])
    with_lodging = sum(1 for v in M["endorsed"] if v > 0)
    asof_en, asof_es = day(D["as_of"])
    ov = D["sources"]["overture"]   # the Overture release and the day of its download (places_refresh.py), and where the licence texts are
    rel = ov["release"]
    got_en, got_es = day(ov["accessed"])
    dens = [M["places"][i] / M["km2"][i] for i in range(78)]
    per1k = [1000 * M["places"][i] / M["residents"][i] for i in range(78)]
    d_hi, r_hi = max(range(78), key=lambda i: dens[i]), max(range(78), key=lambda i: per1k[i])
    v_hi, v_lo = max(range(78), key=lambda i: M["diversity"][i]), min(range(78), key=lambda i: M["diversity"][i])
    one_barrio = sum(1 for v in M["barrios_half"] if v == 1)
    f1 = lambda v: f"{v:,.1f}"
    pw, pp, ps, p3, p0 = (pct(P[k]) for k in ("with_website", "with_phone", "with_social", "presence3", "presence0"))
    cat = {c: {k: sum(x[k] for x in D["types"] if x["category"] == c) for k in ("places", "with_website")} for c in D["categories"]}
    web = lambda c: f"{100 * cat[c]['with_website'] / cat[c]['places']:.0f}"
    lod_en, lod_es = month(D["lodging_snapshot"])
    n_types = len(D["types"])
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    lt = ov["licence_texts"]
    lic = lambda lead, how, fsq: (f'{lead} <a href="{ov["notice"]}">{how}</a> · <a href="{lt}CDLA-Permissive-2.0.txt">CDLA-Permissive-2.0</a> · <a href="{lt}Apache-2.0.txt">Apache 2.0</a> · '
                                  f'<a href="{lt}FOURSQUARE-NOTICE.txt">{fsq}</a> · <a href="{lt}CC0-1.0.txt">CC0 1.0</a>')
    lic_line = lic("To copy or share the list of places, give credit, pass on the license texts and say what you changed:", "how to reuse the list", "Foursquare's notice")
    ES[lic_line] = lic("Para copiar o compartir la lista de lugares, dé crédito, entregue los textos de las licencias e indique qué cambió:", "cómo reutilizar la lista", "aviso de Foursquare")   # a sentence with links is translated as one unit, by its markup (js/i18n.js)
    I18N_V = 112   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "attractions", "table_view", "donut_small",
                                                                                              "travel_explore", "hotel", "bar_chart", "language", "scatter_plot"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Tourism supply", "Área de conocimiento · Oferta turística")}</title>
<meta name="description" content="{t("The tourism places of Puerto Rico listed in Overture Maps: attractions, gastronomy, accommodations and visitor services, counted by type, municipio and tourism region, with the Tourism Company's endorsed lodging.", "Los lugares turísticos de Puerto Rico que aparecen en Overture Maps: atracciones, gastronomía, alojamientos y servicios para visitantes, contados por tipo, municipio y región turística, con las hospederías endosadas por la Compañía de Turismo.")}">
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
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/tourism_supply.css?v=7">
<link rel="stylesheet" href="css/ws.css?v=3">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="tourismsupply"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Tourism supply", "Área de conocimiento · Oferta turística")}</b><span>{t("What a visitor can find, municipio by municipio", "Lo que un visitante puede encontrar, municipio por municipio")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="tourismsupply"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#what">{t("What there is", "Qué hay")}</a><a href="#where">{t("Where", "Dónde")}</a><a href="#regions">{t("Regions", "Regiones")}</a><a href="#stay">{t("Places to stay", "Lugares para hospedarse")}</a><a href="#presence">{t("Digital presence", "Presencia digital")}</a><a href="#shape">{t("Density and variety", "Densidad y variedad")}</a><a href="#east">{t("Eastern Region", "Región Este")}</a><a href="#change">{t("Over time", "En el tiempo")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Visitor economy", "Área de conocimiento · Economía del visitante")}</div>
    <h1>{t("Tourism supply: what a visitor can find in Puerto Rico", "Oferta turística: lo que un visitante puede encontrar en Puerto Rico")}</h1>
  </section>

  <section class="block" id="what">
    <h2><span class="ms-icon" aria-hidden="true">donut_small</span>{t("1 · What there is", "1 · Qué hay")}</h2>
    <div class="pm-controls ts-filters" id="tsFilters" data-t="skip"></div>
    <div class="ts-explore">
      <div class="card ts-pinmap" role="region" aria-label="{t("Map of the tourism places", "Mapa de los lugares turísticos")}"><div class="ts-views" id="tsViews" role="group" aria-label="{t("Show the places as", "Mostrar los lugares como")}" data-t="skip"></div><div id="tsPins" data-t="skip"></div></div>
      <div class="card" id="tsRing" data-t="skip"></div>
    </div>
    <p class="hc-key hd-legend" id="tsPinLegend" data-t="skip"></p>
    <p class="pm-p" id="tsFRead" data-t="skip" aria-live="polite"></p>
    <div class="ts-listline" id="tsListLine" hidden><button type="button" class="pm-btn" id="tsListOpen">{t("See the list of these places", "Ver la lista de estos lugares")}</button>
      <p class="pm-p">{t("Or select a slice of the ring, a bar or a row of a table on this page: the list of its places opens, to search, sort and save.", "O seleccione una porción del anillo, una barra o una fila de una tabla de esta página: se abre la lista de sus lugares, para buscar, ordenar y guardar.")}</p></div>
    <p class="pm-p ts-maplinks" id="tsMapLinks"><span>{t("See these places with the other layers of the observatory:", "Vea estos lugares con las otras capas del observatorio:")}</span> <a id="tsMap2d" href="index.html#l=places">{t("on the map", "en el mapa")}</a> · <a id="tsMap3d" href="3d.html#l=places">{t("in 3D", "en 3D")}</a></p>
    <p class="pm-p">{t(f"Each pin is a tourism place, in the color of its category. Every place belongs to one of four categories and one of {n_types} types. Choose a tourism region, a municipio, the categories or one type: the map, the ring and the bars follow the choice. The buttons over the map show every pin, group the pins that are close together, or draw the places as a heat map (kernel density) of where the most places are close together, or counted in hexagons.", f"Cada marcador es un lugar turístico, con el color de su categoría. Cada lugar pertenece a una de cuatro categorías y a uno de {n_types} tipos. Elija una región turística, un municipio, las categorías o un tipo: el mapa, el anillo y las barras siguen la selección. Los botones sobre el mapa muestran todos los marcadores, agrupan los que están cerca entre sí, o dibujan los lugares como un mapa de calor (densidad de kernel) de dónde hay más lugares cercanos entre sí, o contados en hexágonos.")}</p>
    <p class="lede">{t(f"Overture Maps lists {num(P['places'])} tourism places in Puerto Rico, in all 78 municipios: {num(P['GASTRONOMY'])} places to eat and drink ({pct(P['GASTRONOMY'])}%), {num(P['ATTRACTIONS'])} attractions, {num(P['ACCOMMODATIONS'])} accommodations and {num(P['VISITOR_SERVICES'])} visitor services. {M['names'][top]} has the most ({num(M['places'][top])}) and {M['names'][low]} the fewest ({num(M['places'][low])}).", f"Overture Maps tiene {num(P['places'])} lugares turísticos en Puerto Rico, en los 78 municipios: {num(P['GASTRONOMY'])} lugares para comer y beber ({pct(P['GASTRONOMY'])}%), {num(P['ATTRACTIONS'])} atracciones, {num(P['ACCOMMODATIONS'])} alojamientos y {num(P['VISITOR_SERVICES'])} servicios para visitantes. {M['names'][top]} tiene el mayor número ({num(M['places'][top])}) y {M['names'][low]} el menor ({num(M['places'][low])}).")}</p>
    <div class="note caution"><b>{t("Listings, not a census of businesses.", "Listados, no un censo de negocios.")}</b> {t("A place is here because someone listed it in a map service that feeds Overture Maps. A business that nobody listed is missing, and a listing can outlive a business that closed. Municipios where fewer people use those services are undercounted.", "Un lugar aparece aquí porque alguien lo listó en un servicio de mapas que alimenta a Overture Maps. Un negocio que nadie listó no aparece, y un listado puede durar más que un negocio que cerró. Los municipios donde menos personas usan esos servicios quedan subcontados.")}</div>
    <div class="card pm-chart" id="tsTypes" data-t="skip"></div>
  </section>

  <section class="block" id="where">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t("2 · Where the places are", "2 · Dónde están los lugares")}</h2>
    <p class="pm-p">{t("Each municipio is shaded by its tourism places; switch to one category. The classes hold about the same number of municipios. Hover over or tap a municipio for its figures.", "Cada municipio está coloreado según sus lugares turísticos; cambie a una categoría. Las clases tienen más o menos el mismo número de municipios. Pase el cursor sobre un municipio o tóquelo para ver sus cifras.")}</p>
    <div class="pm-controls" id="tsControls"></div>
    <div class="card pm-map hd-map" id="tsMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="tsLegend" data-t="skip"></p>
    <p class="pm-p" id="tsRead" data-t="skip" aria-live="polite"></p>
    <p class="pm-p"><a href="index.html#&l=places">{t("See the places one by one on the map", "Ver los lugares uno a uno en el mapa")}</a></p>
    <h3 class="hc-h3">{t("The municipios", "Los municipios")}</h3>
    <div class="card pm-tablebox" id="tsTable" data-t="skip"></div>
  </section>

  <section class="block" id="regions">
    <h2><span class="ms-icon" aria-hidden="true">travel_explore</span>{t("3 · The seven tourism regions", "3 · Las siete regiones turísticas")}</h2>
    <p class="pm-p">{t("The Puerto Rico Tourism Company sorts the 78 municipios into seven tourism regions. Each bar is a region; its parts are the four categories.", "La Compañía de Turismo de Puerto Rico agrupa los 78 municipios en siete regiones turísticas. Cada barra es una región; sus partes son las cuatro categorías.")}</p>
    <div class="card pm-chart" id="tsRegions" data-t="skip"></div>
    <div class="card pm-tablebox" id="tsRegionTable" data-t="skip"></div>
  </section>

  <section class="block" id="stay">
    <h2><span class="ms-icon" aria-hidden="true">hotel</span>{t("4 · Places to stay", "4 · Hospederías")}</h2>
    <p class="pm-p">{t(f"Two counts of places to stay, from two sources. Overture Maps lists {num(P['ACCOMMODATIONS'])} accommodations, from hotels to holiday rentals. The Tourism Company's room inventory of {lod_en} has {num(P['endorsed'])} endorsed lodgings with {num(P['rooms'])} rooms, in {with_lodging} of the 78 municipios. The two lists were made in different ways and are not matched to each other.", f"Dos conteos de hospederías, de dos fuentes. Overture Maps tiene {num(P['ACCOMMODATIONS'])} alojamientos, desde hoteles hasta alquileres vacacionales. El inventario de habitaciones de la Compañía de Turismo de {lod_es} tiene {num(P['endorsed'])} hospederías endosadas con {num(P['rooms'])} habitaciones, en {with_lodging} de los 78 municipios. Las dos listas se hicieron de maneras distintas y no están pareadas entre sí.")}</p>
    <div class="card pm-tablebox" id="tsStay" data-t="skip"></div>
    <p class="pm-small">{t("Endorsed lodging is lodging the Tourism Company has endorsed; lodging without the endorsement is not in its inventory. Overture has no count of rooms.", "Una hospedería endosada es una que la Compañía de Turismo ha endosado; las hospederías sin el endoso no están en su inventario. Overture no tiene conteo de habitaciones.")}</p>
  </section>

  <section class="block" id="presence">
    <h2><span class="ms-icon" aria-hidden="true">language</span>{t("5 · Digital presence", "5 · Presencia digital")}</h2>
    <p class="pm-p">{t(f"A visitor finds a place online through its website, its telephone or its social account. Of the {num(P['places'])} tourism places, {pw}% had a website in their listing, {pp}% a telephone and {ps}% a social account; {p3}% had all three and {num(P['presence0'])} places had none. Accommodations lead in websites ({web('ACCOMMODATIONS')}%) and attractions trail ({web('ATTRACTIONS')}%).", f"Un visitante encuentra un lugar en línea por su sitio web, su teléfono o su cuenta en redes sociales. De los {num(P['places'])} lugares turísticos, el {pw}% tenía sitio web en su listado, el {pp}% teléfono y el {ps}% cuenta en redes sociales; el {p3}% tenía las tres y {num(P['presence0'])} lugares no tenían ninguna. Los alojamientos van al frente en sitios web ({web('ACCOMMODATIONS')}%) y las atracciones van detrás ({web('ATTRACTIONS')}%).")}</p>
    <div class="note caution"><b>{t("Almost every listing has a social account.", "Casi todos los listados tienen cuenta en redes sociales.")}</b> {t("Most of Overture's listings in Puerto Rico come from Meta, where a listing is a Facebook page, so a social account says little about a place. The website and the telephone tell places apart.", "La mayoría de los listados de Overture en Puerto Rico vienen de Meta, donde un listado es una página de Facebook, así que la cuenta en redes sociales dice poco sobre un lugar. El sitio web y el teléfono son lo que distingue a los lugares.")}</div>
    <div class="card pm-tablebox" id="tsSigns" data-t="skip"></div>
    <div class="card pm-chart" id="tsLevels" data-t="skip"></div>
    <h3 class="hc-h3">{t("By municipio", "Por municipio")}</h3>
    <div class="pm-controls" id="tsPControls"></div>
    <div class="card pm-map hd-map" id="tsPMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="tsPLegend" data-t="skip"></p>
    <p class="pm-p" id="tsPRead" data-t="skip" aria-live="polite"></p>
    <h3 class="hc-h3">{t("By type of place", "Por tipo de lugar")}</h3>
    <div class="card pm-tablebox" id="tsTypePresence" data-t="skip"></div>
    <p class="pm-small">{t("Each figure says only whether a listing had the sign. The web address, the telephone number and the account are never published.", "Cada cifra dice solo si un listado tenía la señal. La dirección web, el número de teléfono y la cuenta nunca se publican.")}</p>
  </section>

  <section class="block" id="shape">
    <h2><span class="ms-icon" aria-hidden="true">scatter_plot</span>{t("6 · Density, variety and concentration", "6 · Densidad, variedad y concentración")}</h2>
    <p class="pm-p">{t(f"A count says how much a municipio has; three other measures say what its offer is like. Puerto Rico has {f1(P['places'] / P['km2'])} tourism places per km² of land and {f1(1000 * P['places'] / P['residents'])} per 1,000 residents. {M['names'][d_hi]} is the densest ({f1(dens[d_hi])} per km²); {M['names'][r_hi]} has the most for its size ({f1(per1k[r_hi])} per 1,000 residents).", f"Un conteo dice cuánto tiene un municipio; otras tres medidas dicen cómo es su oferta. Puerto Rico tiene {f1(P['places'] / P['km2'])} lugares turísticos por km² de tierra y {f1(1000 * P['places'] / P['residents'])} por cada 1,000 residentes. {M['names'][d_hi]} es el más denso ({f1(dens[d_hi])} por km²); {M['names'][r_hi]} tiene la mayor cantidad para su tamaño ({f1(per1k[r_hi])} por cada 1,000 residentes).")}</p>
    <p class="pm-p">{t(f"Variety is the effective number of types: how many equally common types would make an offer as varied. Puerto Rico's {P['types_n']} types are as varied as {f1(P['diversity'])}, because restaurants, bars and cafes are most of the places. {M['names'][v_hi]} has the most varied offer ({f1(M['diversity'][v_hi])}) and {M['names'][v_lo]} the least ({f1(M['diversity'][v_lo])}). Concentration is the share of a municipio's places in its busiest barrio: in {one_barrio} municipios one barrio holds half the places or more.", f"La variedad es el número efectivo de tipos: cuántos tipos igual de comunes harían una oferta tan variada. Los {P['types_n']} tipos de Puerto Rico son tan variados como {f1(P['diversity'])}, porque los restaurantes, bares y cafés son la mayoría de los lugares. {M['names'][v_hi]} tiene la oferta más variada ({f1(M['diversity'][v_hi])}) y {M['names'][v_lo]} la menos variada ({f1(M['diversity'][v_lo])}). La concentración es la proporción de los lugares de un municipio en su barrio con más lugares: en {one_barrio} municipios un solo barrio reúne la mitad de los lugares o más.")}</p>
    <div class="pm-controls" id="tsSControls"></div>
    <div class="card pm-map hd-map" id="tsSMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="tsSLegend" data-t="skip"></p>
    <p class="pm-p" id="tsSRead" data-t="skip" aria-live="polite"></p>
    <p class="pm-p"><a href="#what">{t("See the places counted in hexagons on the map of this page", "Ver los lugares contados en hexágonos en el mapa de esta página")}</a></p>
    <h3 class="hc-h3">{t("The municipios", "Los municipios")}</h3>
    <div class="card pm-tablebox" id="tsShapeTable" data-t="skip"></div>
    <h3 class="hc-h3">{t("The tourism regions", "Las regiones turísticas")}</h3>
    <div class="card pm-tablebox" id="tsShapeRegions" data-t="skip"></div>
    <p class="pm-small">{t("Places per 1,000 residents runs high where few people live and many visit, as in Culebra and Vieques: it compares supply with the resident population, not with visitors. The busiest barrio is measured on the places that have a barrio; a place on the shore outside every barrio outline has none.", "Los lugares por cada 1,000 residentes suben donde vive poca gente y llega mucha de visita, como en Culebra y Vieques: comparan la oferta con la población residente, no con los visitantes. El barrio con más lugares se mide con los lugares que tienen barrio; un lugar en la costa fuera de todo límite de barrio no tiene ninguno.")}</p>
  </section>

  <section class="block" id="east">
    <h2><span class="ms-icon" aria-hidden="true">grid_view</span>{t("7 · The Eastern Region baseline", "7 · La línea base de la Región Este")}</h2>
    <p class="pm-p">{t("The Eastern Region is the 15 municipios of Foundation for Puerto Rico's Eastern Region Strategic Vision. The table counts their tourism places by type, municipio by municipio, with the region as their sum. The last two rows are the Tourism Company's endorsed lodging and its rooms, which come from another source. Select a number to see the list of its places.", "La Región Este son los 15 municipios de la Visión Estratégica de la Región Este de Foundation for Puerto Rico. La tabla cuenta sus lugares turísticos por tipo, municipio por municipio, con la región como su suma. Las últimas dos filas son las hospederías endosadas por la Compañía de Turismo y sus habitaciones, que provienen de otra fuente. Seleccione un número para ver la lista de sus lugares.")}</p>
    <div id="tsEast" data-t="skip"></div>
    <p class="pm-p"><a href="profile.html?region=ersv">{t("Open the regional profile of the Eastern Region", "Abrir el perfil regional de la Región Este")}</a></p>
  </section>

  <section class="block" id="change">
    <h2><span class="ms-icon" aria-hidden="true">history</span>{t("8 · Change over time", "8 · Cambio en el tiempo")}</h2>
    <p class="pm-p">{t("Overture Maps publishes a new release of its places about once a month. The tables count the tourism places of each release kept, by the same rules as the rest of this page, from the release of September 2026. A change between two releases can come from Overture's sources, when a contributor is added, dropped or matched differently, as well as from places opening or closing.", "Overture Maps publica una nueva versión de sus lugares cerca de una vez al mes. Las tablas cuentan los lugares turísticos de cada versión guardada, con las mismas reglas que el resto de esta página, desde la versión de septiembre de 2026. Un cambio entre dos versiones puede venir de las fuentes de Overture, cuando se agrega, se quita o se empareja de otra forma una fuente que aporta datos, además de lugares que abren o cierran.")}</p>
    <div id="tsChange" data-t="skip"></div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("The data.", "Los datos.")}</b> {t(f"Overture Maps publishes an open file of places that joins listings from Meta, Microsoft, Foursquare and others. The newest listing in the file used here is dated {asof_en}.", f"Overture Maps publica un archivo abierto de lugares que une listados de Meta, Microsoft, Foursquare y otros. El listado más reciente del archivo usado aquí tiene fecha del {asof_es}.")}</div>
    <div class="note"><b>{t("Which places count.", "Qué lugares cuentan.")}</b> {t("A listing counts when Overture's confidence score is 0.50 or more and its Overture category fits one of FPR's four categories. Places of worship are left out of the counts. A place belongs to the municipio its point falls in.", "Un listado cuenta cuando la puntuación de confianza de Overture es 0.50 o más y su categoría de Overture cabe en una de las cuatro categorías de FPR. Los lugares de culto quedan fuera de los conteos. Un lugar pertenece al municipio donde cae su punto.")}</div>
    <div class="note"><b>{t("Duplicate listings.", "Listados duplicados.")}</b> {t(f"The same place is often listed more than once. Listings in the same municipio and category with matching names and a short distance between them are counted as one place; {num(P['duplicates'])} duplicate listings were folded into another this way.", f"El mismo lugar aparece con frecuencia más de una vez. Los listados del mismo municipio y categoría con nombres que coinciden y poca distancia entre ellos se cuentan como un solo lugar; así se unieron {num(P['duplicates'])} listados duplicados a otro.")}</div>
    <div class="note"><b>{t("Places that are counted and not shown.", "Lugares que se cuentan y no se muestran.")}</b> {t(f"{num(P['withheld'])} of the places are private homes, holiday rentals of an entire home, or care and shelter services. They are in the counts of their municipio, and the map never draws or names them.", f"{num(P['withheld'])} de los lugares son viviendas privadas, alquileres vacacionales de una vivienda completa o servicios de cuido y albergue. Están en los conteos de su municipio, y el mapa nunca los dibuja ni los nombra.")}</div>
    <div class="note"><b>{t("Digital presence.", "Presencia digital.")}</b> {t("A place has a sign when its Overture listing carried a website, a telephone or a social account. A listing can lack a website that the business does have, so the shares are a floor. About one in ten of the websites listed is a page on Facebook, Instagram or another service and not the business's own site. The measure counts signs; it does not judge the quality of a website or how active an account is.", "Un lugar tiene una señal cuando su listado en Overture traía un sitio web, un teléfono o una cuenta en redes sociales. A un listado le puede faltar un sitio web que el negocio sí tiene, así que las proporciones son un mínimo. Cerca de uno de cada diez sitios web listados es una página en Facebook, Instagram u otro servicio y no el sitio propio del negocio. La medida cuenta señales; no juzga la calidad de un sitio web ni cuán activa está una cuenta.")}</div>
    <div class="note"><b>{t("Density, variety and concentration.", "Densidad, variedad y concentración.")}</b> {t("Density divides the places by the land area of the 2020 Census and by its residents. The effective number of types is the exponential of the Shannon entropy of the shares of the types (a Hill number of order 1): one type alone gives 1, and all types in equal shares give the number of types. Concentration counts the places of each barrio.", "La densidad divide los lugares entre el área de tierra del Censo 2020 y entre sus residentes. El número efectivo de tipos es la exponencial de la entropía de Shannon de las proporciones de los tipos (un número de Hill de orden 1): un solo tipo da 1, y todos los tipos en partes iguales dan el número de tipos. La concentración cuenta los lugares de cada barrio.")}</div>
    <div class="note"><b>{t("What the figures cannot say.", "Lo que las cifras no pueden decir.")}</b> {t("Whether a place is open, how big it is, how many people visit it, or how visitors rate it. Overture carries none of that.", "Si un lugar está abierto, qué tamaño tiene, cuántas personas lo visitan o cómo lo califican los visitantes. Overture no trae nada de eso.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The full method and the code are in docs/tourism-supply.md of the project repository; the file has an entry in the data dictionary (search for 'tourism supply').", "El método completo y el código están en docs/tourism-supply.md del repositorio del proyecto; el archivo tiene una entrada en el diccionario de datos (busque «oferta turística»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Overture Maps Foundation, Places.", "Overture Maps Foundation, Places.")}</b> {t(f"The listings, release {rel}, downloaded on {got_en}. The license varies by contributor: CDLA-Permissive-2.0 (Meta, Microsoft and others), Apache 2.0 (Foursquare, © Foursquare Labs, Inc.) or CC0 1.0 (AllThePlaces).", f"Los listados, versión {rel}, descargada el {got_es}. La licencia varía según quien contribuye: CDLA-Permissive-2.0 (Meta, Microsoft y otros), Apache 2.0 (Foursquare, © Foursquare Labs, Inc.) o CC0 1.0 (AllThePlaces).")}</div>
    <p class="pm-small ts-lic">{lic_line}</p>
    <div class="note"><b>{t("Puerto Rico Tourism Company.", "Compañía de Turismo de Puerto Rico.")}</b> {t(f"The room inventory of endorsed lodging, {lod_en}, and the seven tourism regions. No license stated.", f"El inventario de habitaciones de hospederías endosadas, {lod_es}, y las siete regiones turísticas. Sin licencia declarada.")}</div>
    <div class="note"><b>{t("US Census Bureau.", "Negociado del Censo de EE. UU.")}</b> {t("The municipios and their residents, 2020 Census. US Government work, public domain.", "Los municipios y sus residentes, Censo 2020. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/tourism_supply.json (tourism_supply.py), counted from data/places.json; data/municipios.geojson for the map.", "data/tourism_supply.json (tourism_supply.py), contado de data/places.json; data/municipios.geojson para el mapa.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Tourism supply, PR Data Observatory, Overture listings to {asof_en} (draft). Data: Overture Maps Foundation, Places; Puerto Rico Tourism Company; US Census Bureau.", f"Foundation for Puerto Rico, Área de conocimiento: Oferta turística, Observatorio de Datos de PR, listados de Overture hasta el {asof_es} (borrador). Datos: Overture Maps Foundation, Places; Compañía de Turismo de Puerto Rico; Negociado del Censo de EE. UU.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/tourism_supply_page.js?v=10"></script>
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
    (ROOT / "site" / "tourism-supply.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Tourism supply page of the Knowledge Area (tourism-supply.html) and site/js/tourism_supply_page.js. Written by docs/analysis/tourism-supply-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "tourism_supply.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/tourism-supply.html and i18n_src/es/tourism_supply.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
