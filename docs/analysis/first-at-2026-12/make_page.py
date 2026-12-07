"""Writes the Knowledge Area page "Where each municipio stands out" (site/first-at.html) and its Spanish (i18n_src/es/first_at.json).

  python docs/analysis/first-at-2026-12/make_page.py   rank the municipios (rank.py) and write the page and its Spanish. Then run python i18n.py.

HANDOFF decision 124, idea 5, inspired by Information is Beautiful's "Because Every Country Is the Best at Something": for each of the 78
municipios, one measure where it ranks first in Puerto Rico, or, where no measure is left, its best place. The ranking rules are in rank.py and
docs/first-at.md. The page has no script of its own: the map is a static SVG drawn here from site/data/municipios.geojson, and every figure is
read from the municipio series the map already publishes. Every string is written once, as an (English, Spanish) pair.
Prepared with Claude (AI) for FPR, 2026-12-07.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import rank   # noqa: E402

ES = {}


def t(en, es):
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


# The six themes that colour the map: the file of each measure decides its theme.
THEMES = [
    ("land", "Land and nature", "Tierra y naturaleza", {"environment", "slope", "vegetation", "nightlights", "_geo"}),
    ("farm", "Farms", "Fincas", {"agriculture"}),
    ("work", "Work, money and infrastructure", "Trabajo, dinero e infraestructura",
     {"economy", "credit", "commuting", "jobs_reach", "labor_sex", "infrastructure", "energy", "gateway", "traffic", "bridges", "buildings", "broadband"}),
    ("people", "People, homes and community", "Gente, vivienda y comunidad", {"population", "housing", "netmig_age", "turnout", "nonprofit", "community", "hazard"}),
    ("care", "Health and services", "Salud y servicios", {"care", "health", "providers", "facility", "essentials", "conditions", "storm_recovery"}),
    ("learn", "Schools and colleges", "Escuelas y universidades", {"education", "degrees", "proficiency", "school_conditions"}),
]
THEME_OF = {f: k for k, _, _, files in THEMES for f in files}
ORD_EN = {1: "1st", 2: "2nd", 3: "3rd"}
UNIT_ES = {"cuerdas": "cuerdas", "km": "km", "km²": "km²", "m²": "m²", "min": "min", "months": "meses", "MW": "MW", "MWh": "MWh",
           "nW/cm²/sr": "nW/cm²/sr", "vehicles a day": "vehículos al día"}


UNIT_OF = {   # the unit of a figure where the series gives none, or where the phrase needs it said (English, Spanish)
    "bld_per_km2": ("buildings per km²", "edificios por km²"), "street_intersection_density": ("per square mile", "por milla cuadrada"),
    "sch_ptr": ("students per teacher", "estudiantes por maestro"), "air_passengers": ("passengers boarding", "pasajeros que abordan"),
    "ferry_passengers": ("passengers boarding", "pasajeros que abordan"), "avg_household_size": ("people per household", "personas por hogar"),
    "ag_operator_age": ("years", "años"), "median_age": ("years", "años"), "bld_n": ("buildings", "edificios"), "hc_vans": ("vans", "unidades"),
    "population": ("residents", "residentes"), "power_plants": ("plants", "plantas"), "lfpr_gap": ("percentage points", "puntos porcentuales"),
    "crdc_students_counselor": ("students per counselor", "estudiantes por consejero"),
    "traffic_poor_pct": ("of main-road km with rough pavement", "de los km de carreteras principales con pavimento áspero"),
    "bridges_poor_pct": ("of bridges in poor condition", "de los puentes en malas condiciones"),
}


def ordinal(n):
    return ORD_EN.get(n if n < 20 else n % 10, f"{n}th") if not 10 < n % 100 < 14 else f"{n}th"


def num(v):
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}"
    if a >= 10:
        return f"{v:,.1f}".rstrip("0").rstrip(".")
    return f"{v:.2f}".rstrip("0").rstrip(".") if a >= 0.1 else f"{v:.3f}".rstrip("0").rstrip(".")


def money(v):
    return "$" + (f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}")


def value(row, v):
    """(the figure, its unit as an (English, Spanish) pair or None) for one municipio's value of a measure. The phrase already says
    "per resident" and "share of", so those units are not repeated."""
    how, unit = row["how"], row["unit"]
    if row["key"] in UNIT_OF:
        return (num(v) + "%" if unit.startswith("%") else num(v)), UNIT_OF[row["key"]]
    if how == "k":
        u = rank.HOW_UNIT["k"]
        return num(v), ((f"{unit} " if unit and unit not in ("loans", "offices") else "") + u[0], (f"{UNIT_ES.get(unit, unit)} " if unit and unit not in ("loans", "offices") else "") + u[1])
    if how == "d":
        return money(v), None
    if how in ("f", "j", "c"):
        return num(v) + "%", None
    if unit == "$":
        return money(v), None
    if unit.startswith("%"):
        return num(v) + "%", None
    if unit:
        return num(v), (unit, UNIT_ES[unit])
    return num(v), None


def simplify(pts, eps=0.6):
    """Douglas-Peucker in pixels: drops points closer than eps to the line kept, which no one can see at this size."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1e-9
    far, at = -1, 0
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        d = abs(dy * (x - x1) - dx * (y - y1)) / L if (dx or dy) else math.hypot(x - x1, y - y1)
        if d > far:
            far, at = d, i
    if far <= eps:
        return [pts[0], pts[-1]]
    return simplify(pts[:at + 1], eps)[:-1] + simplify(pts[at:], eps)


def project(features):
    """SVG paths of the municipios: an equirectangular projection at Puerto Rico's latitude, rounded to 0.1 px."""
    lon0, lat0, k = -67.95, 18.53, 560
    c = math.cos(math.radians(18.2))
    out, xs, ys = {}, [], []
    for ft in features:
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        d = []
        for poly in polys:
            for ring in poly:
                pts, last = [], None
                for x, y in ring:
                    p = (round((x - lon0) * c * k, 1), round((lat0 - y) * k, 1))
                    if p != last:
                        pts.append(p)
                        last = p
                pts = simplify(pts)
                xs += [x for x, _ in pts]
                ys += [y for _, y in pts]
                if len(pts) >= 4:
                    steps = [f"{round(x - px, 1):g},{round(y - py, 1):g}" for (px, py), (x, y) in zip(pts, pts[1:-1])]   # relative moves: shorter text
                    d.append(f"M{pts[0][0]:g},{pts[0][1]:g}l" + " ".join(steps) + "z")
        out[ft["properties"]["GEOID"]] = "".join(d)
    return out, (math.floor(min(xs)) - 4, math.floor(min(ys)) - 4, math.ceil(max(xs) - min(xs)) + 8, math.ceil(max(ys) - min(ys)) + 8)


def build():
    hids, names, table, record = rank.rank()
    n = len(hids)
    firsts = sum(1 for m, p in record.values() if p == 1)
    rest = sorted(p for m, p in record.values() if p > 1)
    G = json.loads((ROOT / "site" / "data" / "municipios.geojson").read_text(encoding="utf-8"))
    paths, box = project(G["features"])
    ref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 1   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode",
                                                                                          "explore", "grid_view", "light_mode", "warning", "diversity_3"})
    datasets = {d["file"]: d for d in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))["datasets"] if "file" in d}

    # the cards, in alphabetical order (Spanish collation is close enough to the order of the names without accents)
    cards, shapes = [], []
    strip = str.maketrans("ÁÉÍÓÚÑÜáéíóúñü", "AEIOUNUaeiounu")
    for i in sorted(range(n), key=lambda i: names[hids[i]].translate(strip)):
        g = hids[i]
        m, place = record[i]
        row = table[m]
        v = row["values"][i]
        fig, unit = value(row, v)
        theme = THEME_OF[row["file"]]
        rec = t(row["en"][0].upper() + row["en"][1:], row["es"][0].upper() + row["es"][1:])
        tied = sum(1 for p in row["places"] if p == place) - 1
        if place == 1:
            badge = t("1st in Puerto Rico", "1.º en Puerto Rico") if not tied else t(f"Tied for 1st with {tied} other{'s' if tied > 1 else ''}", f"Empatado en 1.º con {'otros ' + str(tied) if tied > 1 else 'otro'}")
        else:
            badge = t(f"{ordinal(place)} of {n}", f"{place}.º de {n}") + (" " + t(f"(tied with {tied} other{'s' if tied > 1 else ''})", f"(empatado con {'otros ' + str(tied) if tied > 1 else 'otro'})") if tied else "")
        u = f' <span>{t(*unit)}</span>' if unit else ""
        cards.append(f"""  <li class="fa-card fa-{theme}{' fa-top' if place == 1 else ''}" id="m-{g}"><h3><a href="profile.html?area={g}" data-t="skip">{html.escape(names[g])}</a></h3>
   <p class="fa-place">{badge}</p><p class="fa-rec">{rec}</p><p class="fa-val"><b data-t="skip">{fig}</b>{u} <small data-t="skip">· {row['year']}</small></p></li>""")
    for g, d in paths.items():
        i = hids.index(g)
        m, place = record[i]
        shapes.append(f'<a href="#m-{g}"><path class="fa-{THEME_OF[table[m]["file"]]}{" fa-top" if place == 1 else ""}" d="{d}"><title>{html.escape(names[g])}</title></path></a>')
    legend = "".join(f'<li><i class="fa-{k}" aria-hidden="true"></i>{t(en, es)}</li>' for k, en, es, _ in THEMES)
    files_used = sorted({row["file"] for row in table} - {"_geo"})
    # a dataset title that names federal grant programs would put its Spanish under the Compliance hold (tests/test_held_for_review.py):
    # say what this page uses from it instead
    OWN_TITLE = {"conditions": ("Street intersections (Census TIGER/Line) and drive time to a general hospital (observatory estimate), by municipio",
                                "Intersecciones de calles (TIGER/Line del Censo) y tiempo en carro a un hospital general (estimado del observatorio), por municipio")}
    title = lambda f, lang: OWN_TITLE[f][lang == "es"] if f in OWN_TITLE else datasets[f + "_series.json"]["title"][lang]
    src_en = "; ".join(title(f, "en") for f in files_used if f + "_series.json" in datasets)
    src_es = "; ".join(title(f, "es") for f in files_used if f + "_series.json" in datasets)
    n_moe = sum(1 for row in table if row["moe"])
    n_moe_dropped = sum(1 for row in table if row["moe"] and not row["firsts"])

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Where each municipio stands out", "Área de conocimiento · Dónde se destaca cada municipio")}</title>
<meta name="description" content="{t("For each of Puerto Rico's 78 municipios, a measure where it ranks first, or its best place, from the Observatory's municipio data.", "Para cada uno de los 78 municipios de Puerto Rico, una medida en la que ocupa el primer lugar, o su mejor lugar, de los datos por municipio del Observatorio.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/first_at.css?v=1">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="firstat"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Where each municipio stands out", "Área de conocimiento · Dónde se destaca cada municipio")}</b><span>{t("A first place or a best place for each of the 78 municipios", "Un primer lugar o un mejor lugar para cada uno de los 78 municipios")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="firstat"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#where">{t("Map", "Mapa")}</a><a href="#list">{t("The 78 municipios", "Los 78 municipios")}</a><a href="#method">{t("How it is computed", "Cómo se calcula")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Communities", "Área de conocimiento · Comunidades")}</div>
    <h1>{t("Where each municipio stands out", "Dónde se destaca cada municipio")}</h1>
    <p class="lede">{t(f"{firsts} of the {n} municipios rank first in Puerto Rico on at least one of {len(table)} measures, each a different one. The other {n - firsts} hold their best place on a measure no other municipio was given: {ordinal(rest[0])} to {ordinal(rest[-1])}.", f"{firsts} de los {n} municipios ocupan el primer lugar de Puerto Rico en al menos una de {len(table)} medidas, cada uno en una distinta. Los otros {n - firsts} tienen su mejor lugar en una medida que no se le dio a otro municipio: del {rest[0]}.º al {rest[-1]}.º.")}</p>
  </section>

  <section class="block" id="where">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t("Map", "Mapa")}</h2>
    <figure class="fa-map">
      <svg viewBox="{' '.join(map(str, box))}" role="img" aria-labelledby="faMapTitle"><title id="faMapTitle">{t("Map of the 78 municipios coloured by the theme of each one's measure; a solid colour is a first place, a pale one the best place of a municipio with no first place. Each municipio links to its card below.", "Mapa de los 78 municipios coloreados según el tema de la medida de cada uno; un color sólido es un primer lugar, uno pálido el mejor lugar de un municipio sin primer lugar. Cada municipio enlaza a su ficha abajo.")}</title>
{chr(10).join(shapes)}
      </svg>
      <ul class="fa-legend">{legend}</ul>
      <p class="pm-small">{t("Solid colour: first in Puerto Rico. Pale: the municipio's best place where it has no first place.", "Color sólido: primero en Puerto Rico. Pálido: el mejor lugar del municipio donde no tiene un primer lugar.")}</p>
    </figure>
  </section>

  <section class="block" id="list">
    <h2><span class="ms-icon" aria-hidden="true">diversity_3</span>{t("The 78 municipios", "Los 78 municipios")}</h2>
    <ul class="fa-cards">
{chr(10).join(cards)}
    </ul>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("The measures.", "Las medidas.")}</b> {t(f"{len(table)} measures from the Observatory's municipio data where ranking first reads as a distinction: farms and crops, jobs and pay, schools and degrees, services nearby, land and nature, people and homes. Deaths, disease, crime, poverty, hazard losses, vacant homes and shortages are left out. For distances, drive times and a few others, the lowest value is first.", f"{len(table)} medidas de los datos por municipio del Observatorio en las que el primer lugar se lee como una distinción: fincas y cosechas, empleos y paga, escuelas y grados, servicios cercanos, tierra y naturaleza, gente y vivienda. Se dejan fuera las muertes, las enfermedades, el crimen, la pobreza, las pérdidas por desastres, las viviendas vacías y las escaseces. En distancias, tiempos en carro y algunas otras, el valor más bajo es el primero.")}</div>
    <div class="note"><b>{t("For its population.", "Para su población.")}</b> {t("Counts of farms, offices, organizations, providers and the like are divided by the latest population estimate, per 1,000 residents, so a large municipio does not lead by size alone. A small municipio can lead with a handful: one library in a small town is many per resident.", "Los conteos de fincas, oficinas, organizaciones, proveedores y similares se dividen por el estimado de población más reciente, por cada 1,000 residentes, para que un municipio grande no gane solo por su tamaño. Un municipio pequeño puede ganar con pocos: una biblioteca en un pueblo pequeño son muchas por residente.")}</div>
    <div class="note"><b>{t("Survey estimates.", "Estimados de encuesta.")}</b> {t(f"{n_moe} measures come from the ACS, which has a margin of error. Their first place counts only when the leader's lead over the second is larger than the two margins combined (90% confidence). In {n_moe_dropped} of them it is not, and they give no first place to anyone.", f"{n_moe} medidas vienen de la ACS, que tiene margen de error. Su primer lugar cuenta solo cuando la ventaja del primero sobre el segundo es mayor que los dos márgenes combinados (90% de confianza). En {n_moe_dropped} de ellas no lo es, y no le dan el primer lugar a nadie.")}</div>
    <div class="note"><b>{t("One measure each.", "Una medida para cada uno.")}</b> {t("A municipio that is first at several measures keeps one, and each measure goes to one municipio only, chosen so that as many municipios as possible are first at something; among equals, the measure where the lead is widest. Equal values share a place; a place shared by more than three municipios is left out. A municipio first at nothing that is still free gets its best place among the measures no one holds.", "Un municipio que es primero en varias medidas se queda con una, y cada medida se le da a un solo municipio, de modo que la mayor cantidad posible de municipios sea primero en algo; entre iguales, la medida con la ventaja más amplia. Los valores iguales comparten el lugar; un lugar compartido por más de tres municipios se deja fuera. Un municipio que no es primero en ninguna medida libre recibe su mejor lugar entre las medidas que nadie tiene.")}</div>
    <div class="note"><b>{t("Years.", "Años.")}</b> {t("Each measure uses its latest year, shown beside the figure, and only if that year has a value for at least 70 of the 78 municipios. Wetlands and mangroves are from the 1983 inventory, the latest there is; school proficiency is from 2018.", "Cada medida usa su año más reciente, que aparece junto a la cifra, y solo si ese año tiene un valor para al menos 70 de los 78 municipios. Los humedales y los mangles son del inventario de 1983, el más reciente que hay; el dominio escolar es de 2018.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is docs/analysis/first-at-2026-12/rank.py and make_page.py in the project repository, with the list of measures and the rules in docs/first-at.md. The idea comes from Information is Beautiful's chart of the countries of the world, each the best at something.", "El código es docs/analysis/first-at-2026-12/rank.py y make_page.py en el repositorio del proyecto, con la lista de medidas y las reglas en docs/first-at.md. La idea viene de la gráfica de Information is Beautiful de los países del mundo, cada uno el mejor en algo.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Municipio data.", "Datos por municipio.")}</b> {t(src_en + ".", src_es + ".")}</div>
    <div class="note"><b>{t("Outlines and land area.", "Contornos y extensión de tierra.")}</b> {t("US Census Bureau, TIGER/Line municipio boundaries (municipios.geojson), public domain.", "Negociado del Censo de EE. UU., límites municipales de TIGER/Line (municipios.geojson), dominio público.")}</div>
    <div class="note"><b>{t("Inspiration.", "Inspiración.")}</b> {t("Information is Beautiful, Because Every Country Is the Best at Something (informationisbeautiful.net). The idea only: no artwork, data or text is reused.", "Information is Beautiful, Because Every Country Is the Best at Something (informationisbeautiful.net). Solo la idea: no se reusa ningún arte, dato ni texto.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: Where each municipio stands out, PR Data Observatory, 2026. Data: the sources above, as published on the Observatory's municipio layers.", "Foundation for Puerto Rico, Área de conocimiento: Dónde se destaca cada municipio, Observatorio de Datos de PR, 2026. Datos: las fuentes de arriba, según se publican en las capas por municipio del Observatorio.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    base = dict(ES)   # a lead can open two notes: read the pairs from a copy
    for m in re.finditer(r"<b>([^<]*)</b> ([^<]*)</(?:div|p)>", page):
        lead, body = " ".join(html.unescape(m.group(1)).split()), " ".join(html.unescape(m.group(2)).split())
        key = " ".join(f"<b>{m.group(1)}</b> {m.group(2)}".split())
        ES[key] = f"<b>{html.escape(base[lead], quote=False)}</b> {html.escape(base[body], quote=False)}"
        ES.pop(lead, None)
        ES.pop(body, None)
    (ROOT / "site" / "first-at.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page Where each municipio stands out of the Knowledge Area (first-at.html). Written by docs/analysis/first-at-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "first_at.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/first-at.html ({len(page) // 1024} KB) and i18n_src/es/first_at.json ({len(es) - 1} strings); {firsts} of {n} first, the rest {rest}")


if __name__ == "__main__":
    build()
