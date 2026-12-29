"""Writes the Knowledge Area page "Birds of Puerto Rico" (site/birds.html) and its Spanish (i18n_src/es/birds.json).

  python docs/analysis/birds-2026-12/make_page.py   read site/data/birds.json (python birds.py makes it); write the page and the Spanish of the page
                                                     and of site/js/birds_page.js. Then run python i18n.py.

What birdwatchers report in Puerto Rico, from the eBird Observation Dataset through GBIF: checklists, species and records by municipio, month and
year, the listed birds for Puerto Rico as a whole, and the licences of the island's bird records. HANDOFF decision 130, step 1 (the biodiversity
proposal of 2026-12-09). It follows the pattern of the page "Air travel" (docs/analysis/air-travel-2026-12/make_page.py): every string is written
once, as an (English, Spanish) pair, and every figure in the static text is read from the data file; the charts' figures are the script's
(js/birds_page.js). No point, eBird location or observer is shown, and a listed bird is never shown by place. Prepared with Claude (AI) for FPR,
2026-12-09.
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


JS = [   # the strings of site/js/birds_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("Checklists", "Listas de cotejo"), ("Species reported", "Especies informadas"), ("Records", "Registros"), ("Shade by", "Colorear por"),
    ("checklists", "listas de cotejo"), ("species reported", "especies informadas"), ("records", "registros"),
    ("Map of the 78 municipios shaded by {what} in eBird, {w}", "Mapa de los 78 municipios coloreados por {what} en eBird, {w}"),
    ("{name}: {c} checklists, {s} species, {r} records", "{name}: {c} listas de cotejo, {s} especies, {r} registros"),
    ("under {a}", "menos de {a}"), ("{a} to under {b}", "de {a} a menos de {b}"), ("{a} or more", "{a} o más"),
    ("From {hi} ({hv}) to {lo} ({lv}). Every municipio has reports; the counts follow where birdwatchers go as much as where the birds are.",
     "De {hi} ({hv}) a {lo} ({lv}). Todos los municipios tienen informes; los conteos reflejan tanto a dónde van los observadores como dónde están las aves."),
    ("Species reported in each month, {w}", "Especies informadas en cada mes, {w}"),
    ("{what} in each month, on average a year, {w}", "{what} en cada mes, en promedio al año, {w}"),
    ("The most in {a} ({av}); the fewest in {b} ({bv}).", "El mayor número en {a} ({av}); el menor en {b} ({bv})."),
    ("Checklists, species and records by month, {w}", "Listas de cotejo, especies y registros por mes, {w}"),
    ("Month", "Mes"), ("Year", "Año"), ("Checklists a year", "Listas de cotejo al año"), ("Records a year", "Registros al año"),
    ("Records in eBird each year, {a} to {b}", "Registros en eBird cada año, de {a} a {b}"),
    ("Municipios, {w}: select a heading to sort", "Municipios, {w}: seleccione un encabezado para ordenar"), ("Municipio", "Municipio"), ("Puerto Rico", "Puerto Rico"),
    ("Listed birds of Puerto Rico in eBird, {w}: Puerto Rico as a whole", "Aves protegidas de Puerto Rico en eBird, {w}: Puerto Rico en conjunto"),
    ("Bird", "Ave"), ("Status", "Estado"), ("since {y}", "desde {y}"),
    ("Checklists that report it", "Listas de cotejo que la informan"), ("Share of all checklists", "Proporción de las listas"),
    ("Endangered", "En peligro"), ("Threatened", "Amenazada"), ("Proposed endangered", "Propuesta como en peligro"), ("Proposed threatened", "Propuesta como amenazada"),
    # the listed birds (USFWS ECOS's English names; the Spanish names used in Puerto Rico)
    ("Black-capped Petrel", "Diablotín"), ("Elfin-woods warbler", "Reinita de bosque enano"), ("Piping Plover", "Chorlito melódico"),
    ("Puerto Rican broad-winged hawk", "Guaraguao de bosque"), ("Puerto Rican nightjar", "Guabairo"), ("Puerto Rican parrot", "Cotorra puertorriqueña (iguaca)"),
    ("Puerto Rican plain Pigeon", "Paloma sabanera"), ("Puerto Rican sharp-shinned hawk", "Halcón de sierra"), ("Roseate tern", "Palometa"),
    ("Yellow-shouldered blackbird", "Mariquita de Puerto Rico"),
]
for en, es in JS:
    t(en, es)


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def num(v):
    return f"{v:,}"


def build():
    D = json.loads((ROOT / "site" / "data" / "birds.json").read_text(encoding="utf-8"))
    y0, y1 = D["period"]
    P, M, L = D["pr"], D["municipios"], D["licences"]
    ed_en, ed_es = day(D["edition"]["published"])
    read_en, read_es = day(D["as_of"])
    top = max(range(len(M["ids"])), key=lambda i: M["checklists"][i])
    top_name, top_ck, top_sp = M["names"][top], M["checklists"][top], M["species"][top]
    lic_total = sum(L["birds"].values())
    pct = lambda v: (lambda x: "less than 1" if 0 < x < 0.5 else f"{x:.0f}")(100 * v / lic_total if lic_total else 0)
    pct_es = lambda v: "menos del 1" if pct(v) == "less than 1" else pct(v)
    eb = pct(L["ebird"])
    cc0, by, nc = pct(L["birds"]["CC0_1_0"]), pct(L["birds"]["CC_BY_4_0"]), pct(L["birds"]["CC_BY_NC_4_0"])
    cc0_es = pct_es(L["birds"]["CC0_1_0"])
    cc0_es = "el " + cc0_es if cc0_es[0].isdigit() else cc0_es
    n_listed = len(D["listed"])
    n_sens = len(D["sensitive"]["taxa"])
    n_prop = sum(x["status"].startswith("Proposed") for x in D["sensitive"]["taxa"])   # proposed, not yet listed
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    I18N_V = 101   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "flutter_dash", "table_view", "calendar_month",
                                                                                              "shield", "gavel", "bar_chart"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Birds of Puerto Rico", "Área de conocimiento · Aves de Puerto Rico")}</title>
<meta name="description" content="{t("What birdwatchers report in Puerto Rico: checklists, species and records by municipio and month from the eBird Observation Dataset, and the birds the Endangered Species Act protects.", "Lo que informan los observadores de aves en Puerto Rico: listas de cotejo, especies y registros por municipio y mes del eBird Observation Dataset, y las aves que protege la Ley de Especies en Peligro.")}">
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
<link rel="stylesheet" href="css/birds.css?v=2">
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="birds"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Birds of Puerto Rico", "Área de conocimiento · Aves de Puerto Rico")}</b><span>{t("Where and when birdwatchers report birds, municipio by municipio", "Dónde y cuándo los observadores informan aves, municipio por municipio")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="birds"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#where">{t("Where", "Dónde")}</a><a href="#when">{t("When", "Cuándo")}</a><a href="#listed">{t("Protected birds", "Aves protegidas")}</a><a href="#licences">{t("Licenses", "Licencias")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Environment", "Área de conocimiento · Ambiente")}</div>
    <h1>{t("Birds of Puerto Rico: what birdwatchers report", "Aves de Puerto Rico: lo que informan los observadores")}</h1>
    <p class="lede">{t(f"From {y0} to {y1}, birdwatchers sent eBird {num(P['checklists'])} checklists from Puerto Rico, with {num(P['records'])} records of {P['species']} species, from all 78 municipios. {top_name} had the most checklists ({num(top_ck)}) and {top_sp} species.", f"De {y0} a {y1}, los observadores de aves enviaron a eBird {num(P['checklists'])} listas de cotejo desde Puerto Rico, con {num(P['records'])} registros de {P['species']} especies, desde los 78 municipios. {top_name} tuvo la mayor cantidad de listas ({num(top_ck)}) y {top_sp} especies.")}</p>
    <div class="note caution"><b>{t("Reports, not a census.", "Informes, no un censo.")}</b> {t("These are counts of what people chose to report where they went birding. A municipio with few checklists may have many birds that nobody reported, and a busy birding spot raises its municipio's counts.", "Son conteos de lo que las personas decidieron informar donde salieron a observar aves. Un municipio con pocas listas puede tener muchas aves que nadie informó, y un lugar muy visitado por observadores sube los conteos de su municipio.")}</div>
  </section>

  <section class="block" id="where">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t("1 · Where birdwatchers report", "1 · Dónde informan los observadores")}</h2>
    <p class="pm-p">{t(f"Each municipio is shaded by its eBird checklists from {y0} to {y1}; switch to the species reported or to the records. The five classes hold about the same number of municipios. Hover over or tap a municipio for its figures.", f"Cada municipio está coloreado según sus listas de cotejo en eBird de {y0} a {y1}; cambie a las especies informadas o a los registros. Las cinco clases tienen más o menos el mismo número de municipios. Pase el cursor sobre un municipio o tóquelo para ver sus cifras.")}</p>
    <div class="pm-controls" id="brControls"></div>
    <div class="card pm-map hd-map" id="brMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="brLegend" data-t="skip"></p>
    <p class="pm-p" id="brRead" data-t="skip" aria-live="polite"></p>
    <p class="pm-small"><a href="index.html#l=birds">{t("See the species and checklists by hexagon of 1 km² on the map", "Ver las especies y las listas de cotejo por hexágono de 1 km² en el mapa")}</a></p>
    <h3 class="hc-h3">{t("The municipios", "Los municipios")}</h3>
    <div class="card pm-tablebox" id="brTable" data-t="skip"></div>
  </section>

  <section class="block" id="when">
    <h2><span class="ms-icon" aria-hidden="true">calendar_month</span>{t("2 · When birdwatchers report", "2 · Cuándo informan los observadores")}</h2>
    <p class="pm-p">{t(f"The checklists, species and records of each calendar month from {y0} to {y1}. Checklists and records are an average a year; species are those reported in that month in any of the five years.", f"Las listas de cotejo, especies y registros de cada mes del año de {y0} a {y1}. Las listas y los registros son un promedio al año; las especies son las informadas en ese mes en cualquiera de los cinco años.")}</p>
    <div class="pm-controls"><label>{t("Show", "Mostrar")} <select id="brMonthBy"></select></label></div>
    <div class="card pm-chart" id="brMonths" data-t="skip"></div>
    <p class="pm-p" id="brMonthRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by month", "Ver las cifras por mes")}</summary><div class="card pm-tablebox" id="brMonthTable" data-t="skip"></div></details>
    <p class="pm-p">{t("eBird grew fast: the records of each year show how many more reports there are now than twenty years ago, so older years are not comparable with recent ones.", "eBird creció rápido: los registros de cada año muestran cuántos más informes hay ahora que hace veinte años, así que los años anteriores no se pueden comparar con los recientes.")}</p>
    <div class="card pm-chart" id="brYears" data-t="skip"></div>
  </section>

  <section class="block" id="listed">
    <h2><span class="ms-icon" aria-hidden="true">shield</span>{t("3 · Protected birds", "3 · Aves protegidas")}</h2>
    <p class="pm-p">{t(f"{n_listed} birds of Puerto Rico are endangered or threatened under the federal Endangered Species Act. They are shown here for Puerto Rico as a whole only: the observatory never shows where a listed species was seen, on this page or on the map. The rule covers the {n_sens} species of plants and animals that the US Fish and Wildlife Service places in Puerto Rico: {n_sens - n_prop} endangered or threatened and {n_prop} proposed for listing. The count leaves out marine species that only NOAA Fisheries lists, such as corals.", f"{n_listed} aves de Puerto Rico están en peligro o amenazadas según la Ley de Especies en Peligro federal. Aquí aparecen solo para Puerto Rico en conjunto: el observatorio nunca muestra dónde se vio una especie protegida, ni en esta página ni en el mapa. La regla cubre las {n_sens} especies de plantas y animales que el Servicio de Pesca y Vida Silvestre federal ubica en Puerto Rico: {n_sens - n_prop} en peligro o amenazadas y {n_prop} propuestas para protección. El conteo no incluye las especies marinas que solo están en la lista de NOAA Fisheries, como los corales.")}</p>
    <div class="card pm-tablebox" id="brListed" data-t="skip"></div>
    <p class="pm-small">{t("A species is reported once on a checklist, so its checklists are its records. A listed subspecies, such as the Puerto Rican broad-winged hawk, is counted with its species. eBird itself withholds the records of some sensitive species, such as the Puerto Rican parrot, so their counts here are low or zero.", "Una especie se informa una vez en cada lista, así que sus listas son sus registros. Una subespecie protegida, como el guaraguao de bosque, se cuenta con su especie. El propio eBird retiene los registros de algunas especies sensibles, como la cotorra puertorriqueña, así que sus conteos aquí son bajos o cero.")}</p>
  </section>

  <section class="block" id="licences">
    <h2><span class="ms-icon" aria-hidden="true">gavel</span>{t("4 · Who may use these records", "4 · Quién puede usar estos registros")}</h2>
    <p class="pm-p">{t(f"GBIF holds {num(lic_total)} bird records of Puerto Rico from {y0} to {y1}; {eb}% come from eBird. Each keeps the license its publisher chose: {by}% are CC BY 4.0 (use with credit), {nc}% are CC BY-NC 4.0, which rules out commercial use, and {cc0}% are CC0 1.0 (no conditions). This page uses only the eBird Observation Dataset, which is CC BY 4.0.", f"GBIF tiene {num(lic_total)} registros de aves de Puerto Rico de {y0} a {y1}; el {eb}% viene de eBird. Cada uno conserva la licencia que escogió quien lo publica: el {by}% es CC BY 4.0 (uso con crédito), el {nc}% es CC BY-NC 4.0, que no permite el uso comercial, y {cc0_es}% es CC0 1.0 (sin condiciones). Esta página usa solo el eBird Observation Dataset, que es CC BY 4.0.")}</p>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("The data.", "Los datos.")}</b> {t(f"The eBird Observation Dataset (EOD) is the part of eBird that the Cornell Lab of Ornithology shares through GBIF once a year: the edition of {ed_en} holds the checklists up to the end of {y1}. The counts were read from GBIF's search on {read_en}, as totals by municipio, month and year; no record was downloaded.", f"El eBird Observation Dataset (EOD) es la parte de eBird que el Laboratorio de Ornitología de Cornell comparte a través de GBIF una vez al año: la edición del {ed_es} tiene las listas hasta el final de {y1}. Los conteos se leyeron de la búsqueda de GBIF el {read_es}, como totales por municipio, mes y año; no se descargó ningún registro.")}</div>
    <div class="note"><b>{t("Records, species and checklists.", "Registros, especies y listas.")}</b> {t("A record is one species reported on one checklist; a checklist is one outing of one or more birdwatchers. Species are counted at the species level: subspecies and forms count as their species, and reports that do not name a species are left out of the species counts.", "Un registro es una especie informada en una lista; una lista de cotejo es una salida de uno o más observadores. Las especies se cuentan a nivel de especie: las subespecies y formas cuentan como su especie, y los informes que no nombran una especie quedan fuera del conteo de especies.")}</div>
    <div class="note"><b>{t("Municipios.", "Municipios.")}</b> {t("Each checklist carries the municipio of its location, as eBird assigns it. The municipios add up to Puerto Rico.", "Cada lista lleva el municipio de su lugar, según lo asigna eBird. Los municipios suman Puerto Rico.")}</div>
    <div class="note"><b>{t("What the page does not show.", "Lo que la página no muestra.")}</b> {t("No point, birding spot, checklist or observer. A protected bird is counted for Puerto Rico as a whole and never by municipio. A test of the project checks the published file for all of this before it is published.", "Ningún punto, lugar de observación, lista ni observador. Un ave protegida se cuenta para Puerto Rico en conjunto y nunca por municipio. Una prueba del proyecto revisa todo esto en el archivo antes de publicarlo.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The full method and the code are in docs/birds.md of the project repository; the file has an entry in the data dictionary (search for 'birds').", "El método completo y el código están en docs/birds.md del repositorio del proyecto; el archivo tiene una entrada en el diccionario de datos (busque «aves»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("eBird Observation Dataset.", "eBird Observation Dataset.")}</b> {t(f"Cornell Lab of Ornithology, through GBIF.org, edition of {ed_en}, doi:10.15468/aomfnb. CC BY 4.0.", f"Laboratorio de Ornitología de Cornell, a través de GBIF.org, edición del {ed_es}, doi:10.15468/aomfnb. CC BY 4.0.")}</div>
    <div class="note"><b>{t("GBIF.org.", "GBIF.org.")}</b> {t("The occurrence search, for the counts and the licenses of every bird record of Puerto Rico. Each record keeps its publisher's license.", "La búsqueda de registros, para los conteos y las licencias de cada registro de aves de Puerto Rico. Cada registro conserva la licencia de quien lo publica.")}</div>
    <div class="note"><b>{t("US Fish and Wildlife Service.", "Servicio de Pesca y Vida Silvestre de EE. UU.")}</b> {t("ECOS, the species listed under the Endangered Species Act with a range in Puerto Rico. US Government work, public domain.", "ECOS, las especies protegidas por la Ley de Especies en Peligro cuya distribución incluye a Puerto Rico. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/birds.json (birds.py), rebuilt when a new edition reaches GBIF; data/municipios.geojson for the map.", "data/birds.json (birds.py), que se prepara de nuevo cuando llega a GBIF una nueva edición; data/municipios.geojson para el mapa.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Birds of Puerto Rico, PR Data Observatory, eBird data {y0} to {y1} (draft). Data: eBird Observation Dataset, Cornell Lab of Ornithology, through GBIF.org; US Fish and Wildlife Service, ECOS.", f"Foundation for Puerto Rico, Área de conocimiento: Aves de Puerto Rico, Observatorio de Datos de PR, datos de eBird de {y0} a {y1} (borrador). Datos: eBird Observation Dataset, Laboratorio de Ornitología de Cornell, a través de GBIF.org; Servicio de Pesca y Vida Silvestre de EE. UU., ECOS.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/birds_page.js?v=2"></script>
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
    (ROOT / "site" / "birds.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Birds of Puerto Rico page of the Knowledge Area (birds.html) and site/js/birds_page.js. Written by docs/analysis/birds-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "birds.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/birds.html and i18n_src/es/birds.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
