"""Writes the Knowledge Area page "15 minutes from here" (site/reach-15.html) and its Spanish (i18n_src/es/reach15.json).

  python docs/analysis/reach15-2026-12/make_page.py   read site/data/reach15.json (python reach15.py makes it); write the page and the Spanish of the page
                                                       and of site/js/reach15_page.js and site/js/reach15.js. Then run python i18n.py.

From one point of the San Juan metro area, the street area reached in 15 minutes on a typical weekday at 5:00 p.m. by six ways of moving: walking, public
transit (the timetables of ATI and of the municipal systems with a current feed), e-scooter, bicycle, car at rush hour and car on empty streets. It grew
from the San Juan prototype of 2026-11 (pull request 10) and follows the pattern of the page of transit by barrio
(docs/analysis/transit-reach-2026-11/make_page.py): every string is written once, as an (English, Spanish) pair, and the static text has no figure
that changes with the timetables: js/reach15_page.js (transitText) writes those sentences from the data file when the page opens. The bicycle and e-scooter speeds and the rush-hour factor come from the Vienna map that inspired the page, because no Puerto Rico
source was found; the page says so where the figures are shown. Prepared with Claude (AI) for FPR, 2026-12-02.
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


JS = [   # the strings of site/js/reach15_page.js and site/js/reach15.js
    ("Walking", "A pie"), ("Public transit", "Transporte colectivo"), ("Car, rush hour", "Carro, hora pico"), ("E-scooter", "E-scooter"),
    ("Bicycle", "Bicicleta"), ("Car, empty streets", "Carro, calles vacías"),
    ("{v} km/h", "{v} km/h"), ("free-flow speed × {f} · estimate from Vienna", "velocidad libre × {f} · estimado de Viena"),
    ("{v} km/h · estimate from Vienna", "{v} km/h · estimado de Viena"), ("free-flow speed, in theory", "velocidad libre, en teoría"),
    ("{n} min", "{n} min"), ("Pause", "Pausar"), ("Play", "Reproducir"),
    ("That point is outside the San Juan metro area of this page. Select a point inside the outline.",
     "Ese punto está fuera del área metropolitana de San Juan de esta página. Seleccione un punto dentro del contorno."),
    ("There is no street within 300 m of that point, apart from expressways. Select another.", "No hay una calle a 300 m o menos de ese punto, aparte de los expresos. Seleccione otro."),
    ("Point {lat}, {lng} · {m} m from the nearest street · computed in {ms} ms", "Punto {lat}, {lng} · a {m} m de la calle más cercana · calculado en {ms} ms"),
    ("Square kilometers of streets reached in {n} minutes, by way of moving", "Kilómetros cuadrados de calles que se alcanzan en {n} minutos, según la manera de moverse"),
    ("{a} km² · ×{x}", "{a} km² · ×{x}"),
    ("Timetable of a typical weekday, 5:00 to 5:15 p.m., from the feeds current on {d}: {n} trips.",
     "Horario de un día laborable típico, de 5:00 a 5:15 p. m., de los horarios vigentes al {d}: {n} viajes."),
    ("Computing…", "Calculando…"),
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
]
JS_PLURAL = [   # Tn(n, one, other): the Spanish entry is [one, other]
    ("timetable · {n} stop reached", "timetable · {n} stops reached", "horario · {n} parada alcanzada", "horario · {n} paradas alcanzadas"),
    ("With the timetables current on {d}, ATI has {n} trip that leaves between 5:00 and 5:15 p.m.", "With the timetables current on {d}, ATI has {n} trips that leave between 5:00 and 5:15 p.m.",
     "Con los horarios vigentes al {d}, la ATI tiene {n} viaje que sale entre las 5:00 y las 5:15 p. m.", "Con los horarios vigentes al {d}, la ATI tiene {n} viajes que salen entre las 5:00 y las 5:15 p. m."),
    ("The municipal system of {m} also has trips at that time.", "The municipal systems of {m} also have trips at that time.",
     "El sistema municipal de {m} también tiene viajes a esa hora.", "Los sistemas municipales de {m} también tienen viajes a esa hora."),
    ("The timetable of {m} is current but adds no trip at that time (it gives times only at a few stops, or its service ends by 5:00).", "The timetables of {m} are current but add no trip at that time (they give times only at a few stops, or their service ends by 5:00).",
     "El horario de {m} está vigente, pero no agrega ningún viaje a esa hora (solo da la hora en algunas paradas, o su servicio termina a las 5:00 o antes).", "Los horarios de {m} están vigentes, pero no agregan ningún viaje a esa hora (solo dan la hora en algunas paradas, o su servicio termina a las 5:00 o antes)."),
    ("The timetable of {m} has ended, so its buses are left out.", "The timetables of {m} have ended, so their buses are left out.",
     "El horario de {m} venció, así que sus guaguas quedan fuera.", "Los horarios de {m} vencieron, así que sus guaguas quedan fuera."),
    ("{m} reports a bus system to the National Transit Database but publishes no timetable.", "{m} report a bus system to the National Transit Database but publish no timetable.",
     "{m} informa un sistema de guaguas a la Base de Datos Nacional de Tránsito, pero no publica horario.", "{m} informan un sistema de guaguas a la Base de Datos Nacional de Tránsito, pero no publican horario."),
    ("{n} stop has no street within 300 m and is left out.", "{n} stops have no street within 300 m and are left out.",
     "{n} parada no tiene una calle a 300 m o menos y queda fuera.", "{n} paradas no tienen una calle a 300 m o menos y quedan fuera."),
]
for en, es in JS:
    t(en, es)


def listing(items, lang):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + (" and " if lang == "en" else " y ") + items[-1]


def build():
    D = json.loads((ROOT / "site" / "data" / "reach15.json").read_text(encoding="utf-8"))
    metro = D["area"]["municipios"]
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 73   # stays as it is: publishing sets the version from the page's strings (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "directions_bus", "account_tree", "dark_mode", "explore", "grid_view", "light_mode", "warning", "timer"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · 15 minutes from here", "Área de conocimiento · A 15 minutos de aquí")}</title>
<meta name="description" content="{t("From any point of the San Juan metro area, the streets you can reach in 15 minutes on a weekday at 5:00 p.m. walking, by public transit, by e-scooter, by bicycle and by car.", "Desde cualquier punto del área metropolitana de San Juan, las calles que se alcanzan en 15 minutos un día laborable a las 5:00 p. m. a pie, en transporte colectivo, en e-scooter, en bicicleta y en carro.")}">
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
<link rel="stylesheet" href="css/reach15.css?v=1">
<link rel="stylesheet" href="css/ws.css?v=10">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="reach"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · 15 minutes from here", "Área de conocimiento · A 15 minutos de aquí")}</b><span>{t("How far six ways of moving reach in the San Juan metro area", "Hasta dónde llegan seis maneras de moverse en el área metropolitana de San Juan")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="reach"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#reach">{t("Map", "Mapa")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#method">{t("How it is computed", "Cómo se calcula")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Infrastructure", "Área de conocimiento · Infraestructura")}</div>
    <h1>{t("How far you can go in 15 minutes by mode of transport", "Hasta dónde se puede llegar en 15 minutos según el medio de transporte")}</h1>
    <p class="lede">{t("Select a point in the San Juan metro area. The chart shows the square kilometers of streets reached in 15 minutes on a typical weekday at 5:00 p.m., and how many times that is what walking reaches. The map draws each area as it grows, from the smallest to the largest.", "Seleccione un punto en el área metropolitana de San Juan. La gráfica muestra los kilómetros cuadrados de calles que se alcanzan en 15 minutos un día laborable típico a las 5:00 p. m., y cuántas veces es eso lo que se alcanza a pie. El mapa dibuja cada área mientras crece, de la más pequeña a la más grande.")}</p>
    <div class="note caution"><b>{t("Estimates borrowed from Vienna.", "Estimados tomados de Viena.")}</b> {t("No Puerto Rico source was found for the speed of a bicycle or an e-scooter, or for how much rush hour slows a car. Those three use the values of the Vienna map that inspired this page: bicycle 14.5 km/h, e-scooter 12 km/h, and a car at 0.55 of its free-flow speed. They are marked with an asterisk and a striped bar. Read them as estimates, not as measurements of San Juan.", "No se encontró una fuente de Puerto Rico para la velocidad de una bicicleta o un e-scooter, ni para cuánto la hora pico frena un carro. Esos tres usan los valores del mapa de Viena que inspiró esta página: bicicleta 14.5 km/h, e-scooter 12 km/h y un carro a 0.55 de su velocidad libre. Llevan un asterisco y una barra a rayas. Léalos como estimados, no como mediciones de San Juan.")}</div>
  </section>

  <section class="block" id="reach">
    <div class="rc-grid">
      <div>
        <div id="rcMap" role="application" aria-label="{t("Map of the San Juan metro area: select a starting point. The areas reached are drawn and grow from 0 to 15 minutes, one way of moving at a time.", "Mapa del área metropolitana de San Juan: seleccione un punto de partida. Las áreas alcanzadas se dibujan y crecen de 0 a 15 minutos, una manera de moverse a la vez.")}"></div>
        <div class="rc-now" id="rcNow" aria-live="off" data-t="skip"></div>
        <div class="rc-anim"><button class="pm-btn" id="rcPlay" type="button" data-t="skip"></button><button class="pm-btn" id="rcReplay" type="button">{t("Replay", "Repetir")}</button></div>
      </div>
      <div>
        <div class="rc-ctl"><label for="rcRush">{t("Rush-hour factor of the car (estimate)", "Factor de hora pico del carro (estimado)")}</label><input id="rcRush" type="range" min="0.3" max="1" step="0.05" value="0.55"><output id="rcRushOut" for="rcRush">0.55</output></div>
        <p class="pm-small" id="rcStatus" role="status">{t("Loading the road network and the timetable…", "Cargando la red vial y el horario…")}</p>
        <div id="rcChart" aria-live="polite" data-t="skip"></div>
        <p class="pm-small" id="rcWindow" data-t="skip"></p>
        <p class="pm-small">{t("* Speed borrowed from Vienna (see the note above). The striped purple bar is a theoretical limit: a car on empty streets.", "* Velocidad tomada de Viena (vea la nota de arriba). La barra morada rayada es un límite teórico: un carro con las calles vacías.")}</p>
      </div>
    </div>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("The metro area.", "El área metropolitana.")}</b> {t(f"A starting point can be any place in {listing(metro, 'en')}: the {len(metro)} municipios where the ATI's buses or the Tren Urbano stop, without the island ferry terminals. It is the area the public timetable serves, narrower than the Census Bureau's San Juan-Bayamón-Caguas metropolitan area, most of which no timetabled route reaches. A trip can end outside it.", f"El punto de partida puede estar en {listing(metro, 'es')}: los {len(metro)} municipios donde paran las guaguas de la ATI o el Tren Urbano, sin las terminales de las lanchas a las islas. Es el área que sirve el horario público, más pequeña que el área metropolitana San Juan-Bayamón-Caguas del Negociado del Censo, a la mayor parte de la cual no llega ninguna ruta con horario. Un viaje puede terminar fuera de ella.")}</div>
    <div class="note"><b>{t("Public transit.", "Transporte colectivo.")}</b> {t("The planned timetables of ATI (AMA buses, Tren Urbano and the Cataño ferry) and of the municipal systems with a current timetable, for the trips that leave between 5:00 and 5:15 p.m. on a typical weekday. Públicos are not included: they publish no timetable. Delays are not counted. The trip starts at 5:00 p.m. exactly: starting a few minutes later can give a larger or a smaller area.", "Los horarios planificados de la ATI (guaguas de la AMA, Tren Urbano y la lancha de Cataño) y de los sistemas municipales con un horario vigente, para los viajes que salen entre las 5:00 y las 5:15 p. m. de un día laborable típico. Los públicos no se incluyen: no publican horario. No se cuentan los retrasos. El recorrido empieza a las 5:00 p. m. en punto: salir unos minutos más tarde puede dar un área mayor o menor.")}</div>
    <div class="note" id="rcSystems" data-t="skip" hidden></div>
    <div class="note"><b>{t("The car.", "El carro.")}</b> {t("Free-flow speeds by type of road, and at rush hour those speeds times the factor you choose. TomTom publishes no figures for San Juan, so the starting value, 0.55, is Vienna's ratio (16.5 ÷ 29.2 km/h). Parking, traffic lights and stops are not counted.", "Velocidades libres por tipo de vía y, en hora pico, esas velocidades por el factor que usted elija. TomTom no publica cifras de San Juan, así que el valor inicial, 0.55, es el cociente de Viena (16.5 ÷ 29.2 km/h). No se cuenta el tiempo de estacionar, los semáforos ni las paradas.")}</div>
    <div class="note"><b>{t("Walking and the streets.", "Caminar y las calles.")}</b> {t("The road network of OpenStreetMap has no sidewalks, paths or stairs, so walking is an estimate. Hills are not counted.", "La red vial de OpenStreetMap no tiene aceras, veredas ni escaleras, así que caminar es un estimado. No se cuentan las cuestas.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("Speeds and rules.", "Velocidades y reglas.")}</b> {t("Walking at 4.8 km/h in both directions of every street. A bicycle, an e-scooter and a car keep to one-way streets. Walking, a bicycle and an e-scooter do not use expressways. A car does not use busways. A starting point or a stop beside an expressway is taken to the nearest street that is not one.", "A pie a 4.8 km/h en ambos sentidos de cada calle. La bicicleta, el e-scooter y el carro respetan las calles de un solo sentido. A pie, en bicicleta y en e-scooter no se usan los expresos. El carro no usa los carriles exclusivos de guaguas. Un punto de partida o una parada junto a un expreso se lleva a la calle más cercana que no lo sea.")}</div>
    <div class="note"><b>{t("Public transit.", "Transporte colectivo.")}</b> {t("Door to door: walk to a stop, wait, ride, change (up to 250 m in a straight line between stops) and walk at the end. Every hop of every trip that leaves in the window is scanned in order of departure.", "De puerta a puerta: caminar a la parada, esperar, viajar, transbordar (hasta 250 m en línea recta entre paradas) y caminar al final. Se recorre cada tramo de cada viaje que sale en el intervalo, en orden de salida.")}</div>
    <div class="note"><b>{t("The area.", "El área.")}</b> {t("Squares of 25 m within 50 m of a stretch of street reached, or less when less time is left to walk off the street. The figure is the street area within reach, not the land area.", "Cuadrados de 25 m que estén a 50 m o menos de un tramo de calle alcanzado, o menos si queda menos tiempo para caminar fuera de la calle. La cifra es el área de calles al alcance, no el área de terreno.")}</div>
    <div class="note"><b>{t("The timetable follows the feeds.", "El horario sigue los horarios publicados.")}</b> {t("Every night the Observatory reads the ATI and municipal timetables again; when they change, the window of this page is rebuilt from them (reach15.py), and a timetable that ends leaves the page that day. The note on public transit, under Limits, is written from the same file.", "Cada noche el Observatorio vuelve a leer los horarios de la ATI y de los municipios; cuando cambian, el intervalo de esta página se reconstruye a partir de ellos (reach15.py), y un horario que vence sale de la página ese día. La nota sobre el transporte colectivo, en Límites, se escribe con ese mismo archivo.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is reach15.py, js/reach15.js and js/reach15_page.js in the project repository, and the data file has an entry in the data dictionary (search for '15-minute reach'). The idea comes from Milan Janosov's map of Vienna.", "El código es reach15.py, js/reach15.js y js/reach15_page.js en el repositorio del proyecto, y el archivo de datos tiene una entrada en el diccionario de datos (busque «alcance en 15 minutos»). La idea viene del mapa de Viena de Milan Janosov.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Timetables.", "Horarios.")}</b> {t("Autoridad de Transporte Integrado (ATI), GTFS feed; the municipal systems' GTFS feeds published through the National RTAP portal.", "Autoridad de Transporte Integrado (ATI), archivo GTFS; los archivos GTFS de los sistemas municipales publicados en el portal de National RTAP.")}</div>
    <div class="note"><b>{t("Streets.", "Calles.")}</b> {t("OpenStreetMap contributors, ODbL (the road network of the Observatory, roads.bin).", "Colaboradores de OpenStreetMap, ODbL (la red vial del Observatorio, roads.bin).")}</div>
    <div class="note"><b>{t("Speeds.", "Velocidades.")}</b> {t("Bicycle, e-scooter and the rush-hour factor: the values of Milan Janosov's map of Vienna. The free-flow speeds by type of road are the Observatory's planning speeds (roads.py).", "Bicicleta, e-scooter y el factor de hora pico: los valores del mapa de Viena de Milan Janosov. Las velocidades libres por tipo de vía son las velocidades de planificación del Observatorio (roads.py).")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/reach15.json (reach15.py) and data/roads.bin (roads.py).", "data/reach15.json (reach15.py) y data/roads.bin (roads.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: 15 minutes from here, PR Data Observatory, timetables as of the date shown under the chart. Data: ATI; municipal transit systems; OpenStreetMap.", "Foundation for Puerto Rico, Área de conocimiento: A 15 minutos de aquí, Observatorio de Datos de PR, horarios a la fecha que aparece bajo la gráfica. Datos: ATI; sistemas municipales de transporte; OpenStreetMap.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" integrity="sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO" crossorigin="anonymous"></script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/roads.js?v=2"></script>
<script src="js/reach15.js?v=1"></script>
<script src="js/reach15_page.js?v=2"></script>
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
    (ROOT / "site" / "reach-15.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page 15 minutes from here of the Knowledge Area (reach-15.html), site/js/reach15_page.js and site/js/reach15.js. Written by docs/analysis/reach15-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    for one, other, es_one, es_other in JS_PLURAL:
        es[one] = [es_one, es_other]
    (ROOT / "i18n_src" / "es" / "reach15.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/reach-15.html and i18n_src/es/reach15.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
