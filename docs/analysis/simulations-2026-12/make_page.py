"""Writes the Knowledge Area page "Simulations" (site/simulations.html) and its Spanish (i18n_src/es/simulations.json).

  python docs/analysis/simulations-2026-12/make_page.py   read site/data/surge_surface.json (surge_surface.py), exposure_municipio.json (exposure.py) road_closures.json (road_closures.py), tsunami_walk.json (tsunami_walk.py) and sea_level_rise.json (sea_level_rise.py);
                                                           write the page and the Spanish of the page, site/js/simulations_page.js, site/js/closures_page.js and site/js/sim_player.js.
                                                           Then run python i18n.py.

Every string is written once, as an (English, Spanish) pair, and every figure in the static text is read from the data files. The first simulation is storm
surge: NOAA's model, not one of ours. The second, road closures, is the Observatory's own estimate (docs/simulations.md). Prepared with Claude (AI) for FPR, 2026-12-23.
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
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


JS = [   # the strings of site/js/simulations_page.js and site/js/sim_player.js
    ("Play", "Reproducir"), ("Pause", "Pausar"), ("Hurricane category", "Categoría del huracán"), ("Category {c}", "Categoría {c}"),
    ("sustained winds of {w} mph", "vientos sostenidos de {w} mph"),
    ("residents in the surge area ({p}% of Puerto Rico)", "residentes en el área de marejada ({p}% de Puerto Rico)"),
    ("of them, where the water may be deeper than 3 ft", "de ellos, donde el agua puede pasar de 3 pies"),
    ("homes in the surge area", "viviendas en el área de marejada"), ("of land may flood", "de terreno se pueden inundar"),
    ("Map of the land that storm surge may flood in a category {c} hurricane, by depth of water",
     "Mapa del terreno que la marejada ciclónica puede inundar en un huracán de categoría {c}, según la profundidad del agua"),
    ("Depth of water above the ground", "Profundidad del agua sobre el terreno"),
    ("up to 3 ft", "hasta 3 pies"), ("3 to 6 ft", "de 3 a 6 pies"), ("6 to 9 ft", "de 6 a 9 pies"), ("more than 9 ft", "más de 9 pies"),
    ("Residents in the surge area by hurricane category", "Residentes en el área de marejada según la categoría del huracán"),
    ("Residents in the surge area", "Residentes en el área de marejada"), ("Where the water may be deeper than 3 ft", "Donde el agua puede pasar de 3 pies"),
    ("From category 1 to category 5, the residents in the surge area go from {a} to {b}.", "De la categoría 1 a la 5, los residentes en el área de marejada pasan de {a} a {b}."),
    ("Municipio", "Municipio"), ("Residents", "Residentes"), ("% of its residents", "% de sus residentes"), ("Deeper than 3 ft", "A más de 3 pies"), ("Homes", "Viviendas"),
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    # site/js/closures_page.js
    ("Bridge on {road}, over {water}", "Puente de la {road}, sobre {water}"), ("Bridge on {road}", "Puente de la {road}"),
    ("Bridge on a local road near {road}, over {water}", "Puente de un camino local cerca de la {road}, sobre {water}"), ("Bridge on a local road near {road}", "Puente de un camino local cerca de la {road}"),
    ("Bridge on a local road, over {water}", "Puente de un camino local, sobre {water}"), ("Bridge on a local road", "Puente de un camino local"),
    ("Loading the roads of Puerto Rico…", "Cargando las carreteras de Puerto Rico…"), ("Zoom in more to select a road.", "Acerque más el mapa para seleccionar una carretera."),
    ("There is no road there. Select a point on a road.", "Ahí no hay una carretera. Seleccione un punto sobre una carretera."), ("You can close up to {n} roads at once.", "Puede cerrar hasta {n} carreteras a la vez."),
    ("Real closure {n}", "Cierre real {n}"), ("Real closures", "Cierres reales"), ("Closed road {n}", "Carretera cerrada {n}"), ("Open again", "Volver a abrir"), ("Open again: {road}", "Volver a abrir: {road}"),
    ("No road is closed. Zoom in and select one on the map.", "No hay carreteras cerradas. Acerque el mapa y seleccione una."),
    ("residents with no open road to a hospital", "residentes sin una carretera abierta a un hospital"), ("residents with a drive at least {n} minutes longer", "residentes con un viaje al menos {n} minutos más largo"),
    ("{n} min", "{n} min"), ("the longest added drive", "el mayor aumento en el viaje"),
    ("No barrio has residents cut off or with a drive at least {n} minutes longer.", "Ningún barrio tiene residentes incomunicados ni con un viaje al menos {n} minutos más largo."),
    ("The {n} most affected barrios of {all}", "Los {n} barrios más afectados de {all}"), ("Affected barrios", "Barrios afectados"), ("Barrio", "Barrio"), ("No open road", "Sin carretera abierta"),
    ("{n} minutes more", "{n} minutos más"), ("Longest added drive", "Mayor aumento en el viaje"), ("no open road to a hospital", "sin una carretera abierta a un hospital"),
    ("at least 15 minutes more", "al menos 15 minutos más"), ("5 to 15 minutes more", "de 5 a 15 minutos más"), ("closed road", "carretera cerrada"), ("hospital", "hospital"),
    ("{n} stretches of road in the flood area", "{n} tramos de carretera en la zona inundable"), ("Open the flooded roads again", "Volver a abrir las carreteras inundables"),
    ("road in the flood area, closed", "carretera en la zona inundable, cerrada"),
    ("{own} of the residents with no open road live on a street that floods. The other {dry} live on a dry street, but every road from it to a hospital floods somewhere.",
     "{own} de los residentes sin una carretera abierta viven en una calle que se inunda. Los otros {dry} viven en una calle seca, pero toda ruta a un hospital se inunda en algún punto."),
    # site/js/fires_page.js
    ("All years, {a} to {b}", "Todos los años, {a} a {b}"), ("Month", "Mes"), ("Detections in the month", "Detecciones en el mes"), ("no detections", "sin detecciones"),
    ("{month} {year}", "{month} de {year}"), ("{month}, {a} to {b} together", "{month}, {a} a {b} en conjunto"), ("detections in Puerto Rico", "detecciones en Puerto Rico"),
    ("of the detections of {year}", "de las detecciones de {year}"), ("of the detections of all the years", "de las detecciones de todos los años"),
    ("of 78 municipios had at least one", "de 78 municipios tuvieron al menos una"),
    ("Map of satellite fire detections by municipio: {period}", "Mapa de las detecciones de fuegos por satélite por municipio: {period}"),
    ("No detections in this month.", "No hubo detecciones en este mes."),
    ("The {n} municipios with the most detections: {period}", "Los {n} municipios con más detecciones: {period}"), ("Municipios with detections: {period}", "Municipios con detecciones: {period}"),
    ("Detections", "Detecciones"),
    ("Satellite fire detections in Puerto Rico by month, {year}", "Detecciones de fuegos por satélite en Puerto Rico por mes, {year}"),
    ("Satellite fire detections in Puerto Rico by month, {a} to {b} together", "Detecciones de fuegos por satélite en Puerto Rico por mes, {a} a {b} en conjunto"),
    ("January to April had {p}% of the detections ({a} of {b}).", "De enero a abril hubo el {p}% de las detecciones ({a} de {b})."),
    # site/js/tsunami_page.js
    ("Minute {n}", "Minuto {n}"), ("Minutes after the earthquake", "Minutos después del terremoto"), ("Right away", "De inmediato"), ("After waiting {n} minutes", "Tras esperar {n} minutos"),
    ("up to 5 minutes", "hasta 5 minutos"), ("5 to 10 minutes", "de 5 a 10 minutos"), ("10 to 20 minutes", "de 10 a 20 minutos"), ("more than 20 minutes", "más de 20 minutos"),
    ("Still to walk", "Lo que falta por caminar"), ("out of the zone", "fuera de la zona"), ("After {n} min", "Tras {n} min"), ("no one has left yet", "nadie ha salido todavía"), ("people have walked for {n} min", "las personas llevan {n} min caminando"),
    ("of the streets in the zone: a person who was there is already out of it", "de las calles de la zona: una persona que estaba ahí ya salió"),
    ("residents would not have enough time before the wave", "residentes no tendrían tiempo suficiente antes de la ola"), ("residents in the zone that floods", "residentes en la zona que se inunda"),
    ("Map of the streets in the tsunami zone, by the minutes still to walk to safety, at minute {n}", "Mapa de las calles en la zona de tsunami, según los minutos que faltan por caminar para estar a salvo, en el minuto {n}"),
    ("Residents without enough time, by when they start to walk", "Residentes sin tiempo suficiente, según cuándo empiezan a caminar"), ("Residents without enough time", "Residentes sin tiempo suficiente"),
    ("They start to walk", "Empiezan a caminar"), ("In the zone", "En la zona"),
    ("Leaving right away, {a} residents would not have enough time. After waiting 5 minutes, {b}. After waiting 10, {c}.", "Si salen de inmediato, {a} residentes no tendrían tiempo suficiente. Si esperan 5 minutos, {b}. Si esperan 10, {c}."),
    ("Residents without enough time, by when they start to walk. Select a municipio to see it on the map.", "Residentes sin tiempo suficiente, según cuándo empiezan a caminar. Seleccione un municipio para verlo en el mapa."),
    # site/js/sea_level_page.js
    ("Low", "Bajo"), ("Intermediate-Low", "Intermedio-bajo"), ("Intermediate", "Intermedio"), ("Intermediate-High", "Intermedio-alto"), ("High", "Alto"), ("Year", "Año"), ("Scenario", "Escenario"),
    ("{a} to {b}", "{a} a {b}"), ("{a} to {b} ft", "{a} a {b} pies"), ("{n} at {f}", "{n} con {f}"), ("Zoom in", "Acercar"), ("Zoom out", "Alejar"),
    ("{ft} ft (NOAA's middle value) above the average high tide of 1983-2001", "{ft} pies (valor central de NOAA) sobre la marea alta promedio de 1983-2001"),
    ("residents of census blocks whose center point falls in the flooded area (a whole block counts in or out). First number: NOAA's {a} map. Second: its {b} map. In both, {n} are in blocks already wet on the 0 ft map.",
     "residentes de bloques censales cuyo punto central cae en el área inundada (un bloque cuenta completo o no cuenta). Primera cifra: el mapa de NOAA de {a}. Segunda: el de {b}. En las dos, {n} están en bloques que ya se mojan en el mapa de 0 pies."),
    ("NOAA's low and high values for this scenario and year: from {a} residents (the {x} map) to {b} (the {y} map)", "valores bajo y alto de NOAA para este escenario y año: de {a} residentes (el mapa de {x}) a {b} (el de {y})"),
    ("under the sea at {f}", "bajo el mar con {f}"), ("also at {f}", "también con {f}"), ("under the sea at 1 ft (at this height, only part)", "bajo el mar con 1 pie (a esta altura, solo una parte)"),
    ("low area not connected to the sea", "área baja sin conexión con el mar"), ("already wet at the average high tide of 1983-2001", "ya se moja con la marea alta promedio de 1983-2001"),
    ("The five scenarios in {year}, at NOAA's middle values. This page does not say which one will happen.", "Los cinco escenarios en {year}, con los valores centrales de NOAA. Esta página no dice cuál ocurrirá."),
    ("Height (ft)", "Altura (pies)"), ("Residents where the sea would be", "Residentes donde estaría el mar"),
    ("At {f}", "Con {f}"), ("% of its residents at {f}", "% de sus residentes con {f}"), ("Low area at {f}", "Área baja con {f}"),
    ("At NOAA's middle value, the number is between the first two columns.", "Con el valor central de NOAA, la cantidad está entre las dos primeras columnas."),
    ("residents in low areas not connected to the sea, counted apart", "residentes en áreas bajas sin conexión con el mar, contados aparte"),
    ("Select a place to see it on the map.", "Seleccione un lugar para verlo en el mapa."), ("The figures of a barrio are approximate.", "Las cifras de un barrio son aproximadas."),
    ("Height of the sea in San Juan by scenario (ft above the average high tide of 1983-2001)", "Altura del mar en San Juan según el escenario (pies sobre la marea alta promedio de 1983-2001)"), ("Map of the land under the sea in {year}, {scenario} scenario", "Mapa del terreno bajo el mar en {year}, escenario {scenario}"),
    ("Bridge", "Puente"), ("Most affected barrio", "Barrio más afectado"),
    ("Bridges that are the only way out for the most residents", "Puentes que son la única salida para más residentes"),
    ("Bridges whose closure lengthens the drive of the most residents by {n} minutes or more", "Puentes cuyo cierre alarga {n} minutos o más el viaje de más residentes"),
]
JS_PLURAL = [   # Tn(n, one, other): the Spanish entry is [one, other]
    ("{n} ft", "{n} ft", "{n} pie", "{n} pies"),
    ("{place}: {n} detection", "{place}: {n} detections", "{place}: {n} detección", "{place}: {n} detecciones"),
    ("Category {c}: {n} municipio with residents in the surge area. Select it to see it on the map.",
     "Category {c}: {n} municipios with residents in the surge area. Select one to see it on the map.",
     "Categoría {c}: {n} municipio con residentes en el área de marejada. Selecciónelo para verlo en el mapa.",
     "Categoría {c}: {n} municipios con residentes en el área de marejada. Seleccione uno para verlo en el mapa."),
]
for en, es in JS:
    t(en, es)


def build():
    D = json.loads((ROOT / "site" / "data" / "surge_surface.json").read_text(encoding="utf-8"))
    X = json.loads((ROOT / "site" / "data" / "exposure_municipio.json").read_text(encoding="utf-8"))
    C = json.loads((ROOT / "site" / "data" / "road_closures.json").read_text(encoding="utf-8"))
    W = json.loads((ROOT / "site" / "data" / "tsunami_walk.json").read_text(encoding="utf-8"))["coasts"]
    n0, n10 = f"{W['north']['late'][0]:,}", f"{W['north']['late'][2]:,}"
    N = json.loads((ROOT / "site" / "data" / "sea_level_rise.json").read_text(encoding="utf-8"))
    ft = lambda sc, y, st="san_juan", add=None: (N["stations"][st]["cm"][sc][N["years"].index(y)][0] + (sum(N["stations"][st]["offset_cm"].values()) if add is None else add)) / 30.48   # noqa: E731
    when = [(sc, y) for sc in N["stations"]["san_juan"]["cm"] for y in range(2030, 2101, 10)]
    if any(int(ft(sc, y)) != int(ft(sc, y, "magueyes")) for sc, y in when) or [(sc, y) for sc, y in when if int(ft(sc, y, add=0)) != int(ft(sc, y))] != [("Low", 2080), ("Intermediate-Low", 2060)]:
        raise SystemExit("the text says that the two gauges never fall in different feet, and that the 3 cm move only Low in 2080 and Intermediate-Low in 2060")
    start = {f"{ft(sc, 2020):.1f}" for sc in N["stations"]["san_juan"]["cm"]}
    if len(start) != 1 or list(N["stations"]["san_juan"]["offset_cm"].values()) != [2, 1]:
        raise SystemExit("the text gives one height for 2020 in all scenarios, and NOAA's offsets as 2 and 1 cm")
    start = start.pop()
    slr = lambda n: f"{sum(X['vars'][f'slr_{n}ft']['pop']):,}"   # noqa: E731
    lo, hi = int(ft("Low", 2100)), int(ft("High", 2100))
    gap = f"{max(abs(k['drawn'] / k['noaa'] - 1) for k in N['km2'].values()) * 100:.1f}"
    ev = [next(b for b in C["bridges"] if b["id"] == i) for i in C["events"]]
    n_hosp, tested = len(C["hospitals"]), f"{C['notes']['tested']:,}"
    total, unclear = f"{C['notes']['bridges']:,}", f"{C['notes']['ambiguous'] + C['notes']['no_road']:,}"
    pop = {c: sum(X["vars"][f"surge_cat{c}"]["pop"]) for c in range(1, 6)}
    p1, p5 = f"{pop[1]:,}", f"{pop[5]:,}"
    k1, k5 = round(D["km2"]["1"]["total"]), round(D["km2"]["5"]["total"])
    px = round(D["pixel_m"])
    ref = (ROOT / "site" / "birds.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    roads_v = re.search(r"js/roads\.js\?v=(\d+)", (ROOT / "site" / "reach-15.html").read_text(encoding="utf-8")).group(1)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"account_tree", "dark_mode", "explore", "grid_view", "info", "light_mode", "play_arrow", "pause", "cyclone", "zoom_out_map", "compare_arrows", "block", "water"})
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Simulations", "Área de conocimiento · Simulaciones")}</title>
<meta name="description" content="{t("Simulations on the map of Puerto Rico. First: how far a hurricane's storm surge may reach, by category, with the residents and homes in its path. Second: close a road or a bridge and see who is cut off.", "Simulaciones en el mapa de Puerto Rico. La primera: hasta dónde puede llegar la marejada ciclónica de un huracán, según su categoría, con los residentes y las viviendas a su paso. La segunda: cierre una carretera o un puente y vea quién queda incomunicado.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" integrity="sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb" crossorigin="anonymous">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/charts.css?v={ver("css/charts.css")}">
<link rel="stylesheet" href="css/simulations.css?v=5">
<link rel="stylesheet" href="css/ws.css?v=10">
<script src="js/i18n.js?v={ver("js/i18n.js")}" data-page="simulations"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Simulations", "Área de conocimiento · Simulaciones")}</b><span>{t("See what could happen, step by step, on the map of Puerto Rico", "Vea en el mapa de Puerto Rico, paso a paso, lo que podría pasar")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="simulations"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#surge">{t("Storm surge", "Marejada ciclónica")}</a><a href="#compare">{t("Surge and sea level", "Marejada y nivel del mar")}</a><a href="#roads">{t("Road closures", "Cierre de carreteras")}</a><a href="#fires">{t("Fires", "Fuegos")}</a><a href="#tsunami">{t("Tsunami", "Tsunami")}</a><a href="#sealevel">{t("Sea level by year", "Nivel del mar por año")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Hazards", "Área de conocimiento · Riesgos")}</div>
    <h1>{t("Simulations: how far could a hurricane push the sea?", "Simulaciones: ¿hasta dónde puede empujar el mar un huracán?")}</h1>
    <p class="lede">{t(f"Storm surge is seawater that a hurricane's wind pushes onto land. In a category 1 hurricane it may reach land where {p1} people live. In a category 5, {p5}. Choose a category, or select Play to go from 1 to 5.", f"La marejada ciclónica es agua de mar que el viento de un huracán empuja hacia la tierra. En un huracán de categoría 1 puede llegar a terrenos donde viven {p1} personas. En uno de categoría 5, {p5}. Escoja una categoría o seleccione Reproducir para ir de la 1 a la 5.")}</p>
    <div class="note caution"><b>{t("Do not use this page to decide whether to evacuate.", "No use esta página para decidir si debe desalojar.")}</b> {t("In an emergency, follow your municipio's emergency management office and the National Weather Service in San Juan (weather.gov/sju).", "En una emergencia, siga las instrucciones de la oficina de manejo de emergencias de su municipio y del Servicio Nacional de Meteorología en San Juan (weather.gov/sju).")}</div>
  </section>

  <section class="block" id="surge">
    <h2><span class="ms-icon" aria-hidden="true">cyclone</span>{t("1 · Storm surge by hurricane category", "1 · Marejada ciclónica según la categoría del huracán")}</h2>
    <p class="su-label">{t("Simulation, not a forecast", "Simulación, no es un pronóstico")}</p>
    <div id="suPlayer" data-t="skip"></div>
    <div class="su-grid">
      <div>
        <div id="suMap" role="region" data-t="skip"></div>
        <p class="su-legend" id="suLegend" data-t="skip"></p>
        <p class="pm-small" id="suStatus" role="status" data-t="skip" hidden></p>
        <button type="button" class="pm-btn" id="suHome">{t("See all of Puerto Rico", "Ver todo Puerto Rico")}</button>
      </div>
      <div aria-live="polite">
        <p class="su-now" id="suNow" data-t="skip"></p>
        <div class="su-figs" id="suFigures" data-t="skip"></div>
      </div>
    </div>
    <div class="note"><b>{t("How to read the map.", "Cómo leer el mapa.")}</b> {t("Each color shows the deepest water that surge may bring to that place, at high tide, over many simulated hurricanes of that category. No single hurricane floods all of these places at once.", "Cada color muestra el agua más profunda que la marejada puede llevar a ese lugar, con marea alta, entre muchos huracanes simulados de esa categoría. Ningún huracán inunda todos estos lugares a la vez.")}</div>
    <div class="card pm-chart" id="suChart" data-t="skip"></div>
    <p class="pm-p" id="suRead" data-t="skip"></p>
    <h3>{t("Municipios in the surge area", "Municipios en el área de marejada")}</h3>
    <div class="card pm-tablebox" id="suTable" data-t="skip" tabindex="0" role="region" aria-label="{t("Municipios in the surge area", "Municipios en el área de marejada")}"></div>
  </section>

  <section class="block" id="compare">
    <h2><span class="ms-icon" aria-hidden="true">compare_arrows</span>{t("Storm surge is not sea level rise", "La marejada ciclónica no es el aumento del nivel del mar")}</h2>
    <div class="note"><b>{t("Storm surge is sudden.", "La marejada ciclónica es repentina.")}</b> {t("It arrives with a hurricane and drains afterward.", "Llega con un huracán y luego el agua se retira.")}</div>
    <div class="note"><b>{t("Sea level rise is slow.", "El aumento del nivel del mar es lento.")}</b> {t("It happens over decades and the land stays under water. A higher sea also lets surge reach farther inland. This simulation does not include that effect.", "Ocurre a lo largo de décadas y el terreno queda bajo el agua. Con el mar más alto, la marejada también llega más adentro. Esta simulación no incluye ese efecto.")}</div>
    <p class="pm-small"><a href="#sealevel">{t("See sea level rise by year, with the residents in each place", "Ver el aumento del nivel del mar por año, con los residentes de cada lugar")}</a></p>
    <p class="pm-small"><a href="3d.html">{t("See sea level rise by year in the 3D view", "Ver el aumento del nivel del mar por año en la vista 3D")}</a></p>
  </section>

  <section class="block" id="roads">
    <h2><span class="ms-icon" aria-hidden="true">block</span>{t("2 · Close a road or a bridge", "2 · Cierre una carretera o un puente")}</h2>
    <p class="su-label">{t("An estimate, not live traffic", "Un estimado, no es el tránsito en vivo")}</p>
    <p class="pm-p">{t("Close any road in Puerto Rico and see who is left with no open road to a hospital, or with a longer drive to one.", "Cierre cualquier carretera de Puerto Rico y vea quiénes se quedan sin una carretera abierta a un hospital, o con un viaje más largo para llegar a uno.")}</p>
    <button type="button" class="pm-btn" id="rxOpen">{t("Open the road map (loads 3.8 MB)", "Abrir el mapa de carreteras (carga 3.8 MB)")}</button>
    <p class="pm-small" id="rxStatus" role="status" data-t="skip" hidden></p>
    <div id="rxBody" hidden>
      <div id="rxPlayer" data-t="skip"></div>
      <div class="su-grid">
        <div>
          <div id="rxMap" role="region" aria-label="{t("Map to close roads", "Mapa para cerrar carreteras")}"></div>
          <p class="su-legend" id="rxLegend" data-t="skip"></p>
          <button type="button" class="pm-btn" id="rxFlood" aria-pressed="false">{t("Close all roads that can flood", "Cerrar todas las carreteras inundables")}</button>
          <button type="button" class="pm-btn" id="rxClear">{t("Open every road again", "Volver a abrir todas las carreteras")}</button>
        </div>
        <div>
          <h3>{t("Closed now", "Cerradas ahora")}</h3>
          <ul class="rx-closed" id="rxClosed" data-t="skip"></ul>
          <div class="su-figs" id="rxFigures" data-t="skip" aria-live="polite"></div>
          <p class="pm-small" id="rxFloodNote" data-t="skip" hidden></p>
        </div>
      </div>
      <div class="note"><b>{t("How to use the map.", "Cómo usar el mapa.")}</b> {t("Zoom in and select a road to close it at that point. You can close up to 10. Each dot is a census block whose residents are affected, not a house.", "Acerque el mapa y seleccione una carretera para cerrarla en ese punto. Puede cerrar hasta 10. Cada punto es un bloque censal con residentes afectados, no una casa.")}</div>
      <div class="note"><b>{t("The flood button.", "El botón de inundación.")}</b> {t("It closes, all at once, every road in the area that FEMA maps as having a 1% chance of flooding each year. Expressways and bridges in good or fair condition stay open. It is a worst case: in a real storm only some rivers rise, and the water stays for a few hours.", "Cierra a la vez todas las carreteras del área que, según FEMA, tiene un 1% de probabilidad de inundarse cada año. Las autopistas y los puentes en condición buena o aceptable siguen abiertos. Es el peor caso: en una tormenta real solo crecen algunos ríos y el agua se queda unas horas.")}</div>
      <div class="card pm-tablebox" id="rxTable" data-t="skip" tabindex="0" role="region" aria-label="{t("Affected barrios", "Barrios afectados")}"></div>
      <h3>{t("Bridges that matter most", "Los puentes que más importan")}</h3>
      <p class="pm-p">{t(f"Each bridge was closed alone, one at a time. The list says who depends on a bridge, not how likely it is to fail. {tested} of the {total} bridges of the federal inventory were tested. For {unclear} the inventory does not make clear which road the bridge carries.", f"Cada puente se cerró solo, uno a la vez. La lista dice quién depende de un puente, no qué probabilidad tiene de fallar. Se probaron {tested} de los {total} puentes del inventario federal. En {unclear}, el inventario no deja claro a qué carretera pertenece el puente.")}</p>
      <div class="card pm-tablebox" id="rxCut" data-t="skip" tabindex="0" role="region" aria-label="{t("Bridges that are the only way out for the most residents", "Puentes que son la única salida para más residentes")}"></div>
      <div class="card pm-tablebox" id="rxLate" data-t="skip" tabindex="0" role="region" aria-label="{t("Bridges whose closure lengthens the drive the most", "Puentes cuyo cierre más alarga el viaje")}"></div>
    </div>
    <h3 id="rxCheck">{t("Does it match what really happened? In 3 of 4 cases", "¿Coincide con lo que pasó de verdad? En 3 de 4 casos")}</h3>
    <p class="pm-p">{t("We closed four bridges that hurricanes closed, and compared the result with the news of those days.", "Cerramos cuatro puentes que los huracanes cerraron y comparamos el resultado con las noticias de esos días.")}</p>
    <ol class="rx-events" id="rxEvents">
      <li data-event="0"><p><b>{t("Río Abajo, Utuado, 2017.", "Río Abajo, Utuado, 2017.")}</b> {t(f"Hurricane Maria took the bridge, and 27 families had no road out. The model also leaves the community with no open road: {ev[0]['cut']} residents.", f"El huracán María se llevó el puente y 27 familias quedaron sin salida por carretera. El modelo también deja a la comunidad sin una carretera abierta: {ev[0]['cut']} residentes.")}</p><p class="pm-small"><a href="https://ensegundos.do/2017/10/20/a-un-mes-del-huracan-puerto-rico-batalla-sin-electricidad-y-con-areas-inaccesibles" target="_blank" rel="noopener">AFP, En Segundos, 2017-10-20</a></p></li>
      <li data-event="1"><p><b>{t("San Lorenzo, Morovis, 2017.", "San Lorenzo, Morovis, 2017.")}</b> {t(f"After Maria the only way in was through Orocovis, on a difficult road. The model also finds only a detour: {ev[1]['late']} residents with a longer drive, up to {ev[1]['most_min']} minutes more.", f"Después de María, solo se llegaba por Orocovis, por una ruta difícil. El modelo también encuentra solo un desvío: {ev[1]['late']} residentes con un viaje más largo, hasta {ev[1]['most_min']} minutos más.")}</p><p class="pm-small"><a href="https://www.metro.pr/noticias/2017/10/02/la-isla-menos-morovis-se-queda-sin-puente-rio-grande" target="_blank" rel="noopener">Metro, 2017-10-02</a></p></li>
      <li data-event="2"><p><b>{t("Salto Arriba, Utuado, 2022.", "Salto Arriba, Utuado, 2022.")}</b> {t(f"Hurricane Fiona swept away the temporary bridge on PR-603. The municipio said that residents had other routes. The model agrees: no one is cut off, and the drive grows by less than one minute.", f"El huracán Fiona arrastró el puente provisional de la PR-603. El municipio dijo que los residentes tenían otras rutas. El modelo coincide: nadie queda incomunicado y el viaje aumenta menos de un minuto.")}</p><p class="pm-small"><a href="https://www.primerahora.com/noticias/policia-tribunales/notas/colapsa-puente-en-barrio-salto-arriba-de-utuado-arrastrado-por-la-creciente/" target="_blank" rel="noopener">Primera Hora, 2022-09-18</a></p></li>
      <li data-event="3"><p><b>{t("Antigua, Arroyo, 2017: the model was wrong.", "Antigua, Arroyo, 2017: el modelo se equivocó.")}</b> {t(f"Residents said that the bridge on PR-752 was their only way out. The model finds another road, up to {ev[3]['most_min']} minutes longer. It may not be passable, or not after a storm.", f"Los residentes dijeron que el puente de la PR-752 era su única salida. El modelo encuentra otra ruta, hasta {ev[3]['most_min']} minutos más larga. Quizás no es transitable, o no lo es después de una tormenta.")}</p><p class="pm-small"><a href="https://www.primerahora.com/noticias/puerto-rico/notas/indignacion-y-frustracion-en-el-barrio-antigua-de-arroyo/" target="_blank" rel="noopener">Primera Hora, 2017-10-20</a></p></li>
    </ol>
  </section>

  <section class="block" id="fires">
    <h2><span class="ms-icon" aria-hidden="true">calendar_month</span>{t("3 · Satellite fire detections, month by month", "3 · Detecciones de fuegos por satélite, mes a mes")}</h2>
    <p class="su-label">{t("Real records, not a simulation", "Registros reales, no es una simulación")}</p>
    <p class="pm-p">{t("Vegetation fires have a season in Puerto Rico. Select Play to see it go from January to December.", "Los fuegos de vegetación tienen una temporada en Puerto Rico. Seleccione Reproducir para verla de enero a diciembre.")}</p>
    <p class="pm-p fi-year"><label for="fiYear">{t("Years", "Años")}</label> <select id="fiYear" data-t="skip"></select></p>
    <div id="fiPlayer" data-t="skip"></div>
    <div class="su-grid">
      <div>
        <div id="fiMap" role="region" data-t="skip"></div>
        <p class="su-legend" id="fiLegend" data-t="skip"></p>
        <p class="pm-small" id="fiStatus" role="status" data-t="skip" hidden></p>
      </div>
      <div aria-live="polite">
        <p class="su-now" id="fiNow" data-t="skip"></p>
        <div class="su-figs" id="fiFigures" data-t="skip"></div>
      </div>
    </div>
    <div class="note"><b>{t("How to read it.", "Cómo leerlo.")}</b> {t("A detection is a square of about 375 m where a satellite saw heat as it passed, not a fire. A large fire counts several times. A small one, or one under clouds, may not appear. The map colors the whole municipio, not the place that burned.", "Una detección es un cuadro de unos 375 m donde un satélite vio calor al pasar, no un fuego. Un fuego grande cuenta varias veces. Uno pequeño, o uno bajo nubes, puede no aparecer. El mapa colorea el municipio completo, no el lugar que se quemó.")}</div>
    <div class="card pm-chart" id="fiChart" data-t="skip"></div>
    <p class="pm-p" id="fiRead" data-t="skip"></p>
    <div class="card pm-tablebox" id="fiTable" data-t="skip" tabindex="0" role="region" aria-label="{t("Municipios with fire detections", "Municipios con detecciones de fuegos")}"></div>
    <p class="pm-small">{t("Why there is no fire spread simulation: we tested a model on seven real fires in the region, and it was not accurate enough to publish.", "Por qué no hay una simulación de cómo se propaga un fuego: probamos un modelo con siete fuegos reales de la región y no fue lo bastante preciso para publicarlo.")}</p>
  </section>

  <section class="block" id="tsunami">
    <h2><span class="ms-icon" aria-hidden="true">timer</span>{t("4 · Walk out of a tsunami zone", "4 · Salir a pie de una zona de tsunami")}</h2>
    <p class="su-label">{t("Simulation, not an evacuation map", "Simulación, no es un mapa de desalojo")}</p>
    <p class="pm-p">{t(f"After a strong earthquake near the coast, minutes count. In this USGS simulation for the north coast, {n0} residents would not have enough time to walk to safety if everyone left right away. If they waited 10 minutes, {n10}.", f"Después de un terremoto fuerte cerca de la costa, los minutos cuentan. En esta simulación del USGS para la costa norte, {n0} residentes no tendrían tiempo suficiente para llegar a pie a un lugar seguro si todos salieran de inmediato. Si esperaran 10 minutos, {n10}.")}</p>
    <div class="note caution"><b>{t("If you feel a strong or long earthquake near the coast, do not wait for an alert.", "Si siente un terremoto fuerte o largo cerca de la costa, no espere una alerta.")}</b> {t("Go to high ground on foot, right away. Follow the official evacuation maps, not this one.", "Vaya a pie a un lugar alto, de inmediato. Siga los mapas oficiales de desalojo, no este.")}</div>
    <p class="pm-small"><a href="https://redsismica.uprm.edu/spanish/tsunami/mapas_desalojo.php" target="_blank" rel="noopener">{t("Official tsunami evacuation maps, Red Sísmica de Puerto Rico (in Spanish)", "Mapas oficiales de desalojo por tsunami, Red Sísmica de Puerto Rico")}</a></p>
    <p class="pm-p ts-pick"><span><label for="tsCoast">{t("Coast", "Costa")}</label> <select id="tsCoast"><option value="north">{t(f"North, magnitude {W['north']['mw']} earthquake", f"Norte, terremoto de magnitud {W['north']['mw']}")}</option><option value="south">{t(f"South, magnitude {W['south']['mw']} earthquake", f"Sur, terremoto de magnitud {W['south']['mw']}")}</option></select></span>
      <span><label for="tsWait">{t("People start to walk", "Las personas empiezan a caminar")}</label> <select id="tsWait"><option value="0">{t("Right away", "De inmediato")}</option><option value="5">{t("5 minutes later", "5 minutos después")}</option><option value="10">{t("10 minutes later", "10 minutos después")}</option></select></span></p>
    <div id="tsPlayer" data-t="skip"></div>
    <div class="su-grid">
      <div>
        <div id="tsMap" role="region" data-t="skip"></div>
        <p class="su-legend" id="tsLegend" data-t="skip"></p>
        <p class="pm-small" id="tsStatus" role="status" data-t="skip" hidden></p>
        <button type="button" class="pm-btn" id="tsHome">{t("See the whole coast", "Ver toda la costa")}</button>
      </div>
      <div aria-live="polite">
        <p class="su-now" id="tsNow" data-t="skip"></p>
        <div class="su-figs" id="tsFigures" data-t="skip"></div>
      </div>
    </div>
    <div class="note"><b>{t("How to read it.", "Cómo leerlo.")}</b> {t("Each street turns green when a person who was there has reached the edge of the zone that floods. The map does not show the wave, because the USGS files do not say at what minute it reaches each place. The residents without enough time are the USGS count of those whose walk takes longer than the wave.", "Cada calle se pone verde cuando una persona que estaba ahí ya llegó al borde de la zona que se inunda. El mapa no muestra la ola, porque los archivos del USGS no dicen en qué minuto llega a cada lugar. Los residentes sin tiempo suficiente son los que contó el USGS: los que tardan más en salir que la ola en llegar.")}</div>
    <div class="card pm-chart" id="tsChart" data-t="skip"></div>
    <p class="pm-p" id="tsRead" data-t="skip"></p>
    <div class="card pm-tablebox" id="tsTable" data-t="skip" tabindex="0" role="region" aria-label="{t("Residents in the tsunami zone by municipio", "Residentes en la zona de tsunami por municipio")}"></div>
    <p class="pm-small">{t("A municipio that is not in the table is not safe: these maps cover only part of the coast and one tsunami for each side.", "Que un municipio no esté en la tabla no quiere decir que esté a salvo: estos mapas cubren solo parte de la costa y un tsunami por cada lado.")}</p>
  </section>

  <section class="block" id="sealevel">
    <h2><span class="ms-icon" aria-hidden="true">water</span>{t("5 · Sea level rise by year", "5 · Aumento del nivel del mar por año")}</h2>
    <p class="su-label">{t("Simulation, not a forecast", "Simulación, no es un pronóstico")}</p>
    <p class="pm-p">{t(f"How much the sea rises depends on how much the planet warms and on how the ice responds. That is why NOAA gives five scenarios and not one number. For 2050 they are close to each other: from {ft('Low', 2050):.1f} to {ft('High', 2050):.1f} ft in San Juan. For 2100 they are far apart: from {ft('Low', 2100):.1f} to {ft('High', 2100):.1f} ft. For 2100, the maps just below and just above the lowest scenario count {slr(lo)} and {slr(lo + 1)} residents of 2020. For the highest one, {slr(hi)} and {slr(hi + 1)}.", f"Cuánto suba el mar dependerá de cuánto se caliente el planeta y de cómo responda el hielo. Por eso NOAA da cinco escenarios y no una sola cifra. Para 2050 los escenarios se parecen: de {ft('Low', 2050):.1f} a {ft('High', 2050):.1f} pies en San Juan. Para 2100 se separan mucho: de {ft('Low', 2100):.1f} a {ft('High', 2100):.1f} pies. Para 2100, los mapas justo por debajo y por encima del escenario más bajo cuentan {slr(lo)} y {slr(lo + 1)} residentes de 2020. Para el más alto, {slr(hi)} y {slr(hi + 1)}.")}</p>
    <p class="pm-p">{t(f"The heights start from the average high tide of 1983-2001. By NOAA's scenarios, about {start} ft of that rise had already happened by 2020.", f"Las alturas se miden desde la marea alta promedio de 1983-2001. Según los escenarios de NOAA, unos {start} pies de ese aumento ya habían ocurrido para 2020.")}</p>
    <p class="pm-p ts-pick"><span><label for="slScenario">{t("NOAA scenario", "Escenario de NOAA")}</label> <select id="slScenario"><option value="0">{t("Low", "Bajo")}</option><option value="1">{t("Intermediate-Low", "Intermedio-bajo")}</option><option value="2" selected>{t("Intermediate", "Intermedio")}</option><option value="3">{t("Intermediate-High", "Intermedio-alto")}</option><option value="4">{t("High", "Alto")}</option></select></span></p>
    <div id="slPlayer" data-t="skip"></div>
    <div class="su-grid">
      <div>
        <div id="slMap" role="region" data-t="skip"></div>
        <p class="su-legend" id="slLegend" data-t="skip"></p>
        <p class="pm-small" id="slStatus" role="status" data-t="skip" hidden></p>
        <button type="button" class="pm-btn" id="slHome">{t("See all of Puerto Rico", "Ver todo Puerto Rico")}</button>
      </div>
      <div aria-live="polite">
        <p class="su-now" id="slNow" data-t="skip"></p>
        <div class="su-figs" id="slFigures" data-t="skip"></div>
      </div>
    </div>
    <div class="note"><b>{t("Why there are two numbers.", "Por qué hay dos cifras.")}</b> {t("NOAA has a map for each whole foot, and the height of a year falls between two of them. At NOAA's middle value, the number is somewhere between the two counts, and we do not try to guess where.", "NOAA tiene un mapa para cada pie entero, y la altura de un año cae entre dos de ellos. Con el valor central de NOAA, la cantidad está entre las dos cifras, y no tratamos de adivinar en qué punto.")}</div>
    <div class="note"><b>{t("The real number can be lower or higher.", "La cantidad real puede ser menor o mayor.")}</b> {t("NOAA also gives a low and a high value for each year, and the page shows the counts for those heights. The maps have their own error too: NOAA advises rounding to the nearest foot.", "NOAA también da un valor bajo y uno alto para cada año, y la página muestra las cifras con esas alturas. Los mapas también tienen su propio margen de error: NOAA recomienda redondear al pie más cercano.")}</div>
    <div class="note"><b>{t("They are the residents of 2020.", "Son los residentes de 2020.")}</b> {t("The page does not say how many people will live there in the future. It also does not say what will happen to a house: it is for comparing areas, not houses.", "La página no dice cuántas personas vivirán ahí en el futuro. Tampoco dice qué pasará con una casa: sirve para comparar áreas, no casas.")}</div>
    <div class="note"><b>{t("What this map leaves out.", "Lo que no incluye este mapa.")}</b> {t("Storm surge, rain, erosion and new construction. With a higher sea, a storm would reach farther inland than what you see here.", "La marejada ciclónica, la lluvia, la erosión y las construcciones nuevas. Con el mar más alto, una tormenta llegaría más adentro de lo que se ve aquí.")}</div>
    <div class="card pm-tablebox" id="slAll" data-t="skip" tabindex="0" role="region" aria-label="{t("The five scenarios compared", "Comparación de los cinco escenarios")}"></div>
    <div class="card pm-chart" id="slChart" data-t="skip"></div>
    <p class="pm-p ts-pick"><span><label for="slLevel">{t("Show the residents by", "Mostrar los residentes por")}</label> <select id="slLevel"><option value="municipio">{t("municipio", "municipio")}</option><option value="barrio">{t("barrio", "barrio")}</option></select></span></p>
    <div class="card pm-tablebox" id="slTable" data-t="skip" tabindex="0" role="region" aria-label="{t("Residents where the sea would be, by place", "Residentes donde estaría el mar, por lugar")}"></div>
    <p class="pm-small"><a href="https://coast.noaa.gov/slr/" target="_blank" rel="noopener">{t("NOAA Sea Level Rise Viewer", "Visor de aumento del nivel del mar de NOAA (en inglés)")}</a> · <a href="https://coast.noaa.gov/data/digitalcoast/pdf/slr-faq.pdf" target="_blank" rel="noopener">{t("NOAA's questions and answers on the viewer (PDF)", "Preguntas y respuestas de NOAA sobre el visor (PDF, en inglés)")}</a> · <a href="https://cdn.oceanservice.noaa.gov/oceanserviceprod/hazards/sealevelrise/noaa-nos-techrpt01-global-regional-SLR-scenarios-US.pdf" target="_blank" rel="noopener">{t("NOAA's 2022 report on the scenarios (PDF, 22 MB)", "Informe de NOAA de 2022 sobre los escenarios (PDF de 22 MB, en inglés)")}</a></p>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("Whose model it is.", "De quién es el modelo.")}</b> {t("The National Hurricane Center ran its SLOSH surge model with many simulated hurricanes of each category, changing their direction, speed and point of landfall. For each place it kept the highest water. The Observatory did not run or change the model.", "El Centro Nacional de Huracanes corrió su modelo de marejada SLOSH con muchos huracanes simulados de cada categoría, con distintas direcciones, velocidades y puntos de entrada. Para cada lugar guardó el agua más alta. El Observatorio no corrió ni cambió el modelo.")}</div>
    <div class="note"><b>{t("What we did.", "Qué hicimos.")}</b> {t(f"We drew NOAA's cells of about 10 m in blocks of about {px} m, so the map loads quickly. A block is colored when at least half of it floods, with its middle depth. This is not an official NOAA map. The land that may flood, {k1} km² in category 1 and {k5} km² in category 5, is measured on NOAA's own cells.", f"Dibujamos las celdas de NOAA, de unos 10 m, en bloques de unos {px} m, para que el mapa cargue rápido. Un bloque lleva color cuando se inunda al menos la mitad, con su profundidad mediana. No es un mapa oficial de NOAA. El terreno que se puede inundar, {k1} km² en la categoría 1 y {k5} km² en la categoría 5, se mide en las celdas originales de NOAA.")}</div>
    <div class="note"><b>{t("Residents and homes.", "Residentes y viviendas.")}</b> {t("They come from the 2020 Census. Each census block counts whole, by one point inside it, so the figures for a small area are approximate.", "Vienen del Censo 2020. Cada bloque censal cuenta completo, según un punto en su interior, así que las cifras de un área pequeña son aproximadas.")}</div>
    <div class="note"><b>{t("What it leaves out.", "Lo que no incluye.")}</b> {t("Rain and river floods, waves breaking on the shore as they happen in a real storm, erosion, a higher sea in the future, and new construction. A hurricane's category measures only its wind: its size, speed and path also change the surge. Water can go beyond the area shown.", "La lluvia y las crecidas de los ríos, el golpe de las olas en la costa como ocurre en una tormenta real, la erosión, un mar más alto en el futuro y las construcciones nuevas. La categoría de un huracán mide solo su viento: su tamaño, velocidad y trayectoria también cambian la marejada. El agua puede pasar del área que se muestra.")}</div>
    <div class="note"><b>{t("Road closures.", "Cierre de carreteras.")}</b> {t(f"This model is the Observatory's own estimate, and no specialist has reviewed it yet. It places each 2020 census block on its nearest road and finds its fastest drive to any of {n_hosp} hospitals in OpenStreetMap, before and after the closure, at a planning speed for each type of road. It leaves out traffic, road conditions, landslides and one-way rules. It does not check that a hospital is open or has an emergency room. OpenStreetMap may lack a road or show one that is not passable. Vieques and Culebra are left out, because no road joins them to a hospital.", f"Este modelo es un estimado del propio Observatorio y ningún especialista lo ha revisado todavía. Ubica cada bloque censal de 2020 en su carretera más cercana y busca su viaje más rápido a cualquiera de {n_hosp} hospitales de OpenStreetMap, antes y después del cierre, con una velocidad de planificación para cada tipo de carretera. No incluye el tránsito, el estado de las carreteras, los derrumbes ni las vías de una sola dirección. No verifica que un hospital esté abierto ni que tenga sala de emergencias. A OpenStreetMap le puede faltar una carretera, o puede mostrar una que no es transitable. Vieques y Culebra no se incluyen, porque ninguna carretera las une a un hospital.")}</div>
    <div class="note"><b>{t("Fire detections.", "Detecciones de fuegos.")}</b> {t("We count the detections of one satellite, NOAA-20, that NASA marks as likely vegetation fires with nominal or high confidence, in complete years only. Each one goes to the municipio that holds its center. We do not publish the points, because a detection can hold a house.", "Contamos las detecciones de un solo satélite, NOAA-20, que NASA marca como probables fuegos de vegetación con confianza nominal o alta, solo en años completos. Cada una va al municipio donde está su centro. No publicamos los puntos, porque una detección puede incluir una casa.")}</div>
    <div class="note"><b>{t("Tsunami.", "Tsunami.")}</b> {t("The model is the USGS's. For each point of the paved streets it finds the shortest walk out of the zone that floods, at a slow pace of 1.2 meters per second, taking slopes into account. Of the 16 tsunamis that the USGS mapped, we show for each coast the one with the most residents in its zone. We drew the streets in cells of about 27 m and added its counts by place up to municipios. It leaves out visitors, workers, people who cannot walk at that pace, damaged streets and tall buildings used as shelter.", "El modelo es del USGS. Para cada punto de las calles pavimentadas busca el camino más corto para salir de la zona que se inunda, a un paso lento de 1.2 metros por segundo, y toma en cuenta las cuestas. De los 16 tsunamis que el USGS cartografió, mostramos para cada costa el que tiene más residentes en su zona. Dibujamos las calles en celdas de unos 27 m y sumamos sus conteos por lugar para cada municipio. No incluye a visitantes ni trabajadores, a personas que no pueden caminar a ese paso, calles dañadas ni edificios altos que sirvan de refugio.")}</div>
    <div class="note"><b>{t("Our check of the tsunami figures.", "Nuestra verificación de las cifras de tsunami.")}</b> {t("We counted the residents of the two zones again with 2020 census blocks and streets. On the north coast we got 52,979, and the USGS 51,854. On the south coast, 2,902 and 2,488. In municipios with few residents in the zone the two counts can differ by much more. We did not check how many would not have enough time.", "Volvimos a contar los residentes de las dos zonas con los bloques y las calles del Censo 2020. En la costa norte obtuvimos 52,979, y el USGS 51,854. En la costa sur, 2,902 y 2,488. En los municipios con pocos residentes en la zona, los dos conteos pueden diferir mucho más. No verificamos cuántos no tendrían tiempo suficiente.")}</div>
    <div class="note"><b>{t("Sea level: the heights.", "Nivel del mar: las alturas.")}</b> {t(f"They are NOAA's local projections for the San Juan tide gauge, from the 2022 report. NOAA also gives them for Magueyes Island, in Lajas. The two differ by 2 cm at most until 2100 and always fall between the same two maps, so we use San Juan's for all of Puerto Rico. The projections start in 2005, and the maps start from the average of the highest tide of each day from 1983 to 2001, centered in 1992. This page calls it the average high tide. NOAA's report says that comparing the two needs an adjustment, and NOAA gives its size: 2 cm from 1992 to 2000 and 1 cm from 2000 to 2005. We add the two, 3 cm, to every height. That changes the pair of maps in only two cases: Low in 2080 and Intermediate-Low in 2060.", f"Son las proyecciones locales de NOAA para el mareógrafo de San Juan, del informe de 2022. NOAA también las da para Isla Magueyes, en Lajas. Las dos se diferencian en 2 cm como máximo hasta 2100 y siempre caen entre los mismos dos mapas, así que usamos las de San Juan para todo Puerto Rico. Las proyecciones empiezan en 2005, y los mapas parten del promedio de la marea más alta de cada día de 1983 a 2001, con centro en 1992. Esta página lo llama la marea alta promedio. Según el informe de NOAA, para compararlos hace falta un ajuste, y NOAA indica de cuánto es: 2 cm de 1992 a 2000 y 1 cm de 2000 a 2005. Sumamos los dos, 3 cm, a cada altura. Eso cambia el par de mapas en solo dos casos: Bajo en 2080 e Intermedio-bajo en 2060.")}</div>
    <div class="note"><b>{t("Sea level: the map and the residents.", "Nivel del mar: el mapa y los residentes.")}</b> {t(f"NOAA mapped the land that each foot of rise would cover, from 1 to 10. We drew its maps in cells of about 55 m; the area drawn differs from NOAA's by {gap}% at most. Each 2020 census block counts whole, in or out, by one point at or near its center, on NOAA's own maps. The count of every foot includes {N['residents_today']:,} residents of blocks whose point is already wet on NOAA's 0 ft map, the average high tide of 1983-2001. NOAA calls its maps a screening-level tool: they show the scale of what could flood, not exact places, and are not for permits or legal purposes.", f"NOAA hizo mapas del terreno que cubriría cada pie de aumento, de 1 a 10. Los dibujamos en celdas de unos 55 m; el área dibujada difiere de la de NOAA en {gap}% como máximo. Cada bloque censal de 2020 cuenta completo o no cuenta, según un punto en su centro o cerca de él, en los mapas originales de NOAA. La cifra de cada pie incluye {N['residents_today']:,} residentes de bloques cuyo punto ya se moja en el mapa de NOAA de 0 pies, el de la marea alta promedio de 1983-2001. NOAA dice que sus mapas son una herramienta de evaluación preliminar: muestran la magnitud de lo que podría inundarse, no lugares exactos, y no sirven para permisos ni fines legales.")}</div>
    <div class="note"><b>{t("Not for one house.", "No es para una casa en particular.")}</b> {t("A block is larger than a lot. The storm surge maps are from 2018, and the sea level maps use NOAA's data of 2017. They help compare areas, not judge a property.", "Un bloque es más grande que un solar. Los mapas de marejada son de 2018, y los del nivel del mar usan datos de NOAA de 2017. Sirven para comparar áreas, no para evaluar una propiedad.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Storm surge.", "Marejada ciclónica.")}</b> {t("NOAA National Hurricane Center, storm surge maps for Puerto Rico (SLOSH Maximum of MEOWs, high tide), November 2018. US Government work.", "Centro Nacional de Huracanes de NOAA, mapas de marejada ciclónica de Puerto Rico (SLOSH Maximum of MEOWs, marea alta), noviembre de 2018. Obra del Gobierno de los Estados Unidos.")}</div>
    <div class="note"><b>{t("Residents and homes counted.", "Residentes y viviendas contados.")}</b> {t("US Census Bureau, 2020 Census blocks.", "Negociado del Censo de los Estados Unidos, bloques del Censo 2020.")}</div>
    <div class="note"><b>{t("Roads and hospitals.", "Carreteras y hospitales.")}</b> {t("OpenStreetMap contributors, Open Database License (ODbL) 1.0.", "Colaboradores de OpenStreetMap, licencia Open Database License (ODbL) 1.0.")}</div>
    <div class="note"><b>{t("Bridges.", "Puentes.")}</b> {t("Federal Highway Administration, National Bridge Inventory, 2025. US Government work.", "Administración Federal de Carreteras, Inventario Nacional de Puentes, 2025. Obra del Gobierno de los Estados Unidos.")}</div>
    <div class="note"><b>{t("Flood area.", "Área inundable.")}</b> {t("FEMA, National Flood Hazard Layer, 1% annual chance flood area. US Government work.", "FEMA, National Flood Hazard Layer, área con 1% de probabilidad anual de inundación. Obra del Gobierno de los Estados Unidos.")}</div>
    <div class="note"><b>{t("Fires.", "Fuegos.")}</b> {t("NASA FIRMS, VIIRS 375 m active fire detections, NOAA-20, 2019 to 2025. Open data.", "NASA FIRMS, detecciones de fuegos activos VIIRS de 375 m, NOAA-20, 2019 a 2025. Datos abiertos.")}</div>
    <div class="note"><b>{t("Tsunami walking times.", "Tiempos de desalojo a pie por tsunami.")}</b> {t("Peters and Wood, 2025, Pedestrian evacuation time maps for Puerto Rico tsunami-hazard zones, doi.org/10.5066/P13QYXUT; and Wood, Peters and Jones, 2025, resident counts by place, doi.org/10.5066/P13GXERU. US Geological Survey data releases, CC0 1.0.", "Peters y Wood, 2025, Pedestrian evacuation time maps for Puerto Rico tsunami-hazard zones, doi.org/10.5066/P13QYXUT; y Wood, Peters y Jones, 2025, conteos de residentes por lugar, doi.org/10.5066/P13GXERU. Datos publicados por el Servicio Geológico de los Estados Unidos (USGS), CC0 1.0.")}</div>
    <div class="note"><b>{t("Sea level rise.", "Aumento del nivel del mar.")}</b> {t("NOAA Center for Operational Oceanographic Products and Services, sea level rise projections for stations 9755371 (San Juan) and 9759110 (Magueyes Island), from Sweet et al., 2022, Global and Regional Sea Level Rise Scenarios for the United States; and NOAA Office for Coastal Management, Sea Level Rise Viewer, Puerto Rico data of 2017.", "Centro de Productos y Servicios Oceanográficos Operacionales de NOAA (CO-OPS), proyecciones de aumento del nivel del mar para las estaciones 9755371 (San Juan) y 9759110 (Isla Magueyes), de Sweet et al., 2022, Global and Regional Sea Level Rise Scenarios for the United States; y Oficina de Manejo Costero de NOAA, Sea Level Rise Viewer, datos de Puerto Rico de 2017.")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/surge_surface.png and data/surge_surface.json (surge_surface.py), data/exposure_municipio.json (exposure.py), data/road_closures.json (road_closures.py), data/roads.bin (roads.py), data/fires_monthly.json (fires.py), data/tsunami_walk.json with its two pictures (tsunami_walk.py), data/sea_level_rise.json and data/sea_level_rise.png (sea_level_rise.py) and data/exposure_barrio.json (exposure.py).", "data/surge_surface.png y data/surge_surface.json (surge_surface.py), data/exposure_municipio.json (exposure.py), data/road_closures.json (road_closures.py), data/roads.bin (roads.py), data/fires_monthly.json (fires.py), data/tsunami_walk.json con sus dos imágenes (tsunami_walk.py), data/sea_level_rise.json y data/sea_level_rise.png (sea_level_rise.py) y data/exposure_barrio.json (exposure.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: Simulations, PR Data Observatory, December 2026 (draft). Data: NOAA National Hurricane Center, CO-OPS and Office for Coastal Management; US Census Bureau; OpenStreetMap; Federal Highway Administration; FEMA; NASA FIRMS; US Geological Survey.", "Foundation for Puerto Rico, Área de conocimiento: Simulaciones, Observatorio de Datos de PR, diciembre de 2026 (borrador). Datos: Centro Nacional de Huracanes, CO-OPS y Oficina de Manejo Costero de NOAA; Negociado del Censo de los Estados Unidos; OpenStreetMap; Administración Federal de Carreteras; FEMA; NASA FIRMS; Servicio Geológico de los Estados Unidos.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={ver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={ver("js/core/charts.js")}"></script>
<script src="js/sim_player.js?v=1"></script>
<script src="js/simulations_page.js?v=5"></script>
<script src="js/roads.js?v={roads_v}"></script>
<script src="js/closures.js?v=2"></script>
<script src="js/closures_page.js?v=2"></script>
<script src="js/fires_page.js?v=1"></script>
<script src="js/tsunami_page.js?v=1"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    base = dict(ES)   # a lead can open two notes ("Public transit."): read the pairs from a copy
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*)</(?:div|p)>", page):
        lead, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split())
        ES[key] = f"<b>{html.escape(base[lead], quote=False)}</b> {html.escape(base[body], quote=False)}"
        ES.pop(lead, None)
        ES.pop(body, None)
    (ROOT / "site" / "simulations.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Simulations page of the Knowledge Area (simulations.html), site/js/simulations_page.js, site/js/closures_page.js, site/js/fires_page.js, site/js/tsunami_page.js, site/js/sea_level_page.js and site/js/sim_player.js. Written by docs/analysis/simulations-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    for one, other, es_one, es_other in JS_PLURAL:
        es[one] = [es_one, es_other]
    (ROOT / "i18n_src" / "es" / "simulations.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/simulations.html and i18n_src/es/simulations.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
