"""Writes the Knowledge Area page "Crops by agricultural region" (site/crops-by-region.html) and its Spanish (i18n_src/es/cropsbyregion.json).

  python docs/analysis/crops-by-region-2026-12/make_page.py   read site/data/ag_regions.json (python ag_regions.py makes it); write the page and
                                                               its Spanish. Then run python i18n.py.

The 2022 Census of Agriculture publishes each crop for Puerto Rico and for eight agricultural regions, never for a municipio (docs/agriculture.md).
The page is tables only, one for each crop, with a row for Puerto Rico and one for each region. It has no map: the Observatory's maps shade
municipios, and a regional figure must not be drawn on a municipio as if it were its own. Every figure is read from the data file. A figure USDA
withholds, or does not have, is written in words and never as zero. The page has no script of its own. It follows the pattern of the page "SSI and
Puerto Rico" (docs/analysis/ssi-2026-12/make_page.py): every string is written once, as an (English, Spanish) pair. Prepared with Claude (AI) for
FPR, 2026-12-21.
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}

CROPS_ES = {"coffee": "Café", "pineapples": "Piñas", "plantains": "Plátanos", "bananas": "Guineos", "pigeon_peas": "Gandules", "dry_beans": "Habichuelas secas",
            "green_beans": "Habichuelas tiernas", "corn_seed": "Maíz (para semilla)", "soybeans_seed": "Soya (para semilla)", "other_field_crops": "Otros cultivos de campo",
            "dasheens": "Malangas", "cassava": "Yuca", "root_celery": "Apio", "sweet_potatoes": "Batatas", "ginger_root": "Jengibre", "yams": "Ñames", "taniers": "Yautías",
            "other_root_crops": "Otras raíces o tubérculos", "coconuts": "Cocos", "grapefruit": "Toronjas", "oranges": "Chinas", "chironjas": "Chironjas",
            "avocados": "Aguacates", "breadfruit": "Panas", "mangoes": "Mangós", "soursops": "Guanábanas", "citrons": "Cidras", "papayas": "Papayas",
            "passion_fruit": "Parchas", "quenepas": "Quenepas", "lemons_limes": "Limones y limas", "starfruit": "Carambolas", "rambutan": "Rambután", "other_fruit": "Otras frutas",
            # the tables that hold several items each (62, 79, 80, 81); names as in the census's own Spanish questionnaire for Puerto Rico (2022)
            "fruits_coconuts_total": "Frutas y cocos, total", "vegetables_total": "Total de hortalizas", "tomatoes": "Tomates (incluye hidropónicos)",
            "peppers": "Pimientos (incluye hidropónicos)", "pumpkins": "Calabazas", "watermelons": "Melones de agua",
            "herbs_spices": "Hierbas, especias y plantas aromáticas (incluye hidropónicos)",
            "nursery_potted_flowering_plants": "Plantas florecedoras en tiesto (excepto orquídeas)", "nursery_orchid_plants": "Plantas de orquídeas",
            "nursery_cut_flowers": "Flores cortadas (excepto orquídeas)", "nursery_cut_orchid_flowers": "Flores de orquídeas cortadas",
            "nursery_fruit_bearing_trees": "Plántulas de árboles frutales", "nursery_ornamental_tree_seedlings": "Plántulas de árboles y arbustos ornamentales",
            "nursery_bedding_plants": "Plántulas (incluye las de hortalizas)", "nursery_bulbs_and_roots": "Bulbos y raíces (excepto bulbos de plantas florecedoras)",
            "nursery_foliage_plants": "Plantas de follaje", "nursery_lawn_grass": "Grama para césped", "nursery_palm_trees": "Palmas", "nursery_poinsettias": "Pascuas",
            "nursery_other_horticulture": "Otra horticultura (excepto hidropónicos)",
            "grasses_total": "Todas las yerbas cosechadas", "hay_paragrass": "Heno seco de yerba malojillo", "hay_guinea": "Heno seco de yerba guinea",
            "hay_merker": "Heno seco de yerba Merker", "hay_pangola": "Heno seco de yerba pangola", "hay_star": "Heno seco de yerba estrella",
            "hay_pajon": "Heno seco de yerba pajón", "hay_maralfalfa": "Heno seco de yerba maralfalfa", "hay_other": "Heno seco de otras yerbas",
            "haylage_greenchop": "Henilaje o pasto verde (chopeo)", "other_silage": "Otro ensilaje (incluye maíz y sorgo)"}
GROUPS = [("crops", "One crop in each census table", "Un cultivo en cada tabla del censo"),
          ("fruits", "Fruits and coconuts together", "Frutas y cocos juntos"),
          ("vegetables", "Selected vegetables or melons", "Hortalizas o melones seleccionados"),
          ("nursery", "Nursery and greenhouse crops, floriculture and sod", "Cultivos de vivero e invernadero, floricultura y grama"),
          ("grasses", "Grasses", "Yerbas")]
HEADS = {"farms": ("Farms", "Fincas"), "cuerdas": ("Cuerdas", "Cuerdas"), "quantity": ("Harvest", "Cosecha"), "sales": ("Sales", "Ventas")}
UNITS = {"cwt": ("hundredweight (100 pounds)", "quintales (100 libras)"), "tons": ("tons", "toneladas"), "thousands": ("thousands of fruit", "miles de frutas"),
         "hundreds": ("hundreds of fruit", "cientos de frutas"), "pounds": ("pounds", "libras")}


def t(en, es):
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


JS = [   # the strings of site/js/crops_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("Change in cuerdas from {a} to {b}, by crop, Puerto Rico", "Cambio en cuerdas de {a} a {b}, por cultivo, Puerto Rico"), ("Crop", "Cultivo"), ("Region", "Región"),
    ("Change in cuerdas", "Cambio en cuerdas"),
    ("{crop}: farms by region, {a} and {b}", "{crop}: fincas por región, {a} y {b}"), ("{crop}: cuerdas by region, {a} and {b}", "{crop}: cuerdas por región, {a} y {b}"),
    ("{crop}: harvest by region, in {unit}, {a} and {b}", "{crop}: cosecha por región, en {unit}, {a} y {b}"), ("{crop}: sales by region, in dollars, {a} and {b}", "{crop}: ventas por región, en dólares, {a} y {b}"),
    ("Puerto Rico: {v} farms in {a} and {w} in {b}.", "Puerto Rico: {v} fincas en {a} y {w} en {b}."), ("Puerto Rico: {v} cuerdas in {a} and {w} in {b}.", "Puerto Rico: {v} cuerdas en {a} y {w} en {b}."),
    ("Puerto Rico: {v} {unit} in {a} and {w} in {b}.", "Puerto Rico: {v} {unit} en {a} y {w} en {b}."), ("Puerto Rico: ${v} in {a} and ${w} in {b}.", "Puerto Rico: ${v} en {a} y ${w} en {b}."),
    ("hundredweight", "quintales"), ("tons", "toneladas"), ("thousands of fruit", "miles de frutas"), ("hundreds of fruit", "cientos de frutas"), ("pounds", "libras"),
    ("No bar:", "Sin barra:"), ("Withheld in {y}: {r}.", "No divulgada en {y}: {r}."), ("Not available in {y}: {r}.", "No disponible en {y}: {r}."), ("Not in the census of {y}.", "No está en el censo de {y}."),
    ("all eight regions", "las ocho regiones"), ("Region {n}", "Región {n}"), ("Regions {n}", "Regiones {n}"),
    ("no figure (withheld or not available)", "sin cifra (no divulgada o no disponible)"), ("No region has a figure above zero to draw.", "Ninguna región tiene una cifra mayor que cero para dibujar."),
    ("{m} is in {region}, with {others}. These figures are the whole region's, not the figures of {m}.", "{m} está en la {region}, junto con {others}. Estas cifras son de toda la región, no de {m}."),
    ("{region}: the crops and grasses with the most cuerdas in {b}, beside {a}", "{region}: los cultivos y las yerbas con más cuerdas en {b}, junto a {a}"),
    ("Not in this chart, because the census withholds their {b} cuerdas in this region and their size is not known: {r}.", "No están en esta gráfica, porque el censo no divulga sus cuerdas de {b} en esta región y no se conoce su tamaño: {r}."),
    ("Select a crop's name to open its chart and table.", "Seleccione el nombre de un cultivo para abrir su gráfica y su tabla."), ("Press Enter to open its chart and table.", "Presione Enter para abrir su gráfica y su tabla."),
    ("Paragrass hay", "Heno malojillo"), ("Guinea hay", "Heno guinea"), ("Merker hay", "Heno Merker"), ("Pangola hay", "Heno pangola"), ("Star hay", "Heno estrella"), ("Pajón hay", "Heno pajón"), ("Maralfalfa hay", "Heno maralfalfa"), ("Other hay", "Otro heno"),
    ("The census gives no harvest or sales for this item.", "El censo no da cosecha ni ventas para este renglón."),
]
for _en, _es in JS:
    t(_en, _es)


def n(v):
    return f"{v:,}"


def build():
    D = json.loads((ROOT / "site" / "data" / "ag_regions.json").read_text(encoding="utf-8"))
    ids, regions, crops, V, F = D["ids"], D["regions"], D["crops"], D["values"], D["flags"]
    if ids[0] != "PR" or [r["id"] for r in regions] != ids[1:] or len(regions) != 8:
        raise SystemExit("make_page: the file is not Puerto Rico and eight regions")
    if set(CROPS_ES) != {c["key"] for c in crops}:
        raise SystemExit("make_page: the crops of the file are not the crops this page has Spanish names for")
    y_new, y_old = max(D["years"]), min(D["years"])
    only_new = [c for c in crops if y_old not in c["years"]]   # a crop the older census did not publish (rambután): the lede names it
    only_en = f" {' and '.join(c['name'] for c in only_new)} {'is' if len(only_new) == 1 else 'are'} only in the census of {y_new}." if only_new else ""
    only_es = f" {'El ' + CROPS_ES[only_new[0]['key']].lower() if len(only_new) == 1 else ' y '.join(CROPS_ES[c['key']] for c in only_new)} solo {'está' if len(only_new) == 1 else 'están'} en el censo de {y_new}." if only_new else ""
    counts = {"D": 0, "NA": 0, "Z": 0}
    for c in F.values():
        for m in c.values():
            for y in m.values():
                for f in y.values():
                    counts[f] += 1
    if counts["D"] != D["notes"]["withheld_cells"]:
        raise SystemExit("make_page: the withheld figures counted here are not the file's count")

    def region_name(r):   # "Region 1 - Utuado" / "Región 1 - Utuado"
        return t(r["name"], r["name"].replace("Region", "Región"))

    def cell(key, measure, year, i):
        """One figure in words or digits. No value is never a zero."""
        by = V[key][measure].get(str(year))
        if by is None:
            return f'<td class="num cr-none">{t("not in this census", "no está en este censo")}</td>'
        flag = F.get(key, {}).get(measure, {}).get(str(year), {}).get(ids[i])
        v = by[i]
        if flag == "D":
            if v is not None:
                raise SystemExit(f"make_page: {key} {measure} {year} {ids[i]} is withheld and has a value")
            return f'<td class="num cr-none">{t("withheld", "no divulgada")}</td>'
        if flag == "NA":
            if v is not None:
                raise SystemExit(f"make_page: {key} {measure} {year} {ids[i]} is not available and has a value")
            return f'<td class="num cr-none">{t("not available", "no disponible")}</td>'
        if v is None:
            raise SystemExit(f"make_page: {key} {measure} {year} {ids[i]} has no value and no flag")
        if flag == "Z":
            return f'<td class="num">{t("under half a unit", "menos de media unidad")}</td>'
        return f'<td class="num">{n(v)}</td>'

    def crop_table(c, first):
        key = c["key"]
        if "quantity" in c["measures"]:
            u_en, u_es = UNITS[c["quantity_unit"]]
            if u_en != c["quantity_unit_long"]:
                raise SystemExit(f"make_page: the unit of {key} is not the one this page names")
            unit = t(f"Harvest in {u_en}.", f"Cosecha en {u_es}.")
        elif "sales" in c["measures"]:
            if c.get("sales_unit") != "dollars":
                raise SystemExit(f"make_page: the sales of {key} are not in dollars")
            unit = t("Sales in dollars. The census gives no harvest for this item.", "Ventas en dólares. El censo no da cosecha para este renglón.")
        else:
            unit = t("The census gives farms and cuerdas for this total, and no harvest.", "El censo da fincas y cuerdas para este total, sin cosecha.")
        if c.get("total"):
            unit += " <b>" + t("This is the total of its census table. The items listed with it can add up to less or more than the total.", "Este es el total de su tabla del censo. Los renglones que aparecen con él pueden sumar menos o más que el total.") + "</b>"
        name = t(c["name"], CROPS_ES[key])
        years = [y for y in (y_old, y_new)]
        head = "".join(f'<th scope="col" class="num">{t(lab_en, lab_es)}</th>' for lab_en, lab_es in (
            [(f"{HEADS[m][0]}, {y}", f"{HEADS[m][1]}, {y}") for m in c["measures"] for y in years]))
        rows = []
        for i, rid in enumerate(ids):
            lab = t("Puerto Rico", "Puerto Rico") if i == 0 else region_name(regions[i - 1])
            cells = "".join(cell(key, m, y, i) for m in c["measures"] for y in years)
            rows.append(f'<tr{" class=\"hd-pr\"" if i == 0 else ""}><th scope="row">{lab}</th>{cells}</tr>')
        table_no = t(f"Table {c['table']} of the census.", f"Tabla {c['table']} del censo.")
        return (f'<details class="hc-more cr-crop" id="crop-{key.replace("_", "-")}"{" open" if first else ""}><summary>{name}</summary>'
                f'<div class="cr-chart" data-crop="{key}"></div>'
                f'<div class="card pm-tablebox"><table class="pm-table hc-table"><caption>{name}</caption>'
                f'<thead><tr><th scope="col">{t("Area", "Área")}</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                f'<p class="hc-key"><span>{unit}</span> <span>{table_no}</span></p></details>')

    # what changed: the single crops with cuerdas for Puerto Rico in both censuses (site/js/crops_page.js draws the same list)
    name_es = lambda c: CROPS_ES[c["key"]]
    diff, no_diff = [], []
    for c in (c for c in crops if c["group"] == "crops"):
        a, b = ((V[c["key"]]["cuerdas"].get(str(y)) or [None])[0] for y in (y_old, y_new))
        diff.append((b - a, c)) if a is not None and b is not None else no_diff.append(c)
    up, down = [x for x in diff if x[0] > 0], [x for x in diff if x[0] < 0]
    same = len(diff) - len(up) - len(down)
    best, worst = sorted(up, key=lambda x: -x[0])[:2], min(down, key=lambda x: x[0])
    lower = str.lower
    if same != 1:
        raise SystemExit("make_page: the sentence on the crops with the same cuerdas is written for one crop")
    change_en = (f"{len(diff)} of the {len(diff) + len(no_diff)} crops have a figure for Puerto Rico in both censuses. {len(up)} of them had more cuerdas in {y_new} than in {y_old}, {len(down)} had fewer and one had the same. "
                 f"The largest rises were {lower(best[0][1]['name'])} ({n(best[0][0])} cuerdas more) and {lower(best[1][1]['name'])} ({n(best[1][0])} more). The largest fall was {lower(worst[1]['name'])} ({n(-worst[0])} fewer).")
    change_es = (f"{len(diff)} de los {len(diff) + len(no_diff)} cultivos tienen una cifra para Puerto Rico en ambos censos. {len(up)} de ellos tuvieron más cuerdas en {y_new} que en {y_old}, {len(down)} tuvieron menos y uno tuvo las mismas. "
                 f"Los mayores aumentos fueron los de {lower(name_es(best[0][1]))} ({n(best[0][0])} cuerdas más) y {lower(name_es(best[1][1]))} ({n(best[1][0])} más). La mayor reducción fue la de {lower(name_es(worst[1]))} ({n(-worst[0])} menos).")
    listed = lambda xs, last: ", ".join(xs[:-1]) + last + xs[-1]
    left_en = f"The chart leaves out {listed([lower(c['name']) for c in no_diff], ' and ')}: the census withholds or does not have one of their two figures. {y_old} was the first census after Hurricane María, so these changes may reflect the recovery of farms, among other causes."
    left_es = f"La gráfica no incluye {listed([lower(name_es(c)) for c in no_diff], ' y ')}: el censo no divulga o no tiene una de sus dos cifras. {y_old} fue el primer censo después del huracán María, así que estos cambios pueden reflejar la recuperación de las fincas, entre otras causas."

    coffee = V["coffee"]
    r_top = sorted(range(1, 9), key=lambda i: -coffee["cuerdas"][str(y_new)][i])[:2]
    top_en = " and ".join(f"{regions[i - 1]['name']} ({n(coffee['cuerdas'][str(y_new)][i])})" for i in r_top)
    top_es = " y ".join(f"{regions[i - 1]['name'].replace('Region', 'Región')} ({n(coffee['cuerdas'][str(y_new)][i])})" for i in r_top)
    region_rows = "".join(f'<tr><th scope="row">{region_name(r)}</th><td class="num">{len(r["municipios"])}</td><td>{", ".join(html.escape(x) for x in r["municipio_names"])}</td></tr>' for r in regions)
    if sum(len(r["municipios"]) for r in regions) != 78:
        raise SystemExit("make_page: the regions do not hold the 78 municipios")
    if {c["group"] for c in crops} != {g for g, _, _ in GROUPS}:
        raise SystemExit("make_page: the groups of the file are not the groups this page names")
    tables = "".join(f'<h3 class="cr-group" id="group-{g}">{t(en, es)} <span class="cr-n">({sum(1 for c in crops if c["group"] == g)})</span></h3>'
                     + "".join(crop_table(c, g == "crops" and c is crops[0]) for c in crops if c["group"] == g) for g, en, es in GROUPS)
    single = sum(1 for c in crops if c["group"] == "crops")
    ref = (ROOT / "site" / "ssi.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore", "grid_view", "light_mode", "lightbulb", "warning", "table_view", "bar_chart", "download"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Crops by agricultural region", "Área de conocimiento · Cultivos por región agrícola")}</title>
<meta name="description" content="{t("The farms, the cuerdas and the harvest or sales of crops in Puerto Rico and in each of its eight agricultural regions, from the Census of Agriculture.", "Las fincas, las cuerdas y la cosecha o las ventas de los cultivos en Puerto Rico y en cada una de sus ocho regiones agrícolas, según el Censo de Agricultura.")}">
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
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/crops.css?v=4">
<link rel="stylesheet" href="css/ws.css?v=8">
<script src="js/i18n.js?v=71" data-page="cropsbyregion"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Crops by agricultural region", "Área de conocimiento · Cultivos por región agrícola")}</b><span>{t("What the Census of Agriculture publishes for regions and not for municipios", "Lo que el Censo de Agricultura publica por región y no por municipio")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="cropsbyregion"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#regions">{t("The regions", "Las regiones")}</a><a href="#change">{t("What changed", "Qué cambió")}</a><a href="#crops">{t("The crops", "Los cultivos")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Economy", "Área de conocimiento · Economía")}</div>
    <h1>{t("Crops by agricultural region", "Cultivos por región agrícola")}</h1>
    <p class="lede">{t(f"The Census of Agriculture publishes each crop for Puerto Rico and for eight agricultural regions, never for a municipio. This page shows the farms that grow each of {single} crops, the cuerdas in the crop and the harvest, in the census of {y_old} and the census of {y_new}. It also shows {len(crops) - single} items from the four census tables that hold several each: vegetables, nursery crops, grasses, and the total of fruits and coconuts.{only_en}", f"El Censo de Agricultura publica cada cultivo para Puerto Rico y para ocho regiones agrícolas, nunca para un municipio. Esta página muestra las fincas que siembran cada uno de {single} cultivos, las cuerdas sembradas y la cosecha, en el censo de {y_old} y en el censo de {y_new}. También muestra {len(crops) - single} renglones de las cuatro tablas del censo que reúnen varios: hortalizas, cultivos de vivero, yerbas y el total de frutas y cocos.{only_es}")}</p>
    <p class="pm-p">{t(f"In {y_new}, coffee grew on {n(coffee['farms'][str(y_new)][0])} farms and {n(coffee['cuerdas'][str(y_new)][0])} cuerdas in Puerto Rico. The regions with the most cuerdas in coffee were {top_en}.", f"En {y_new}, el café se sembró en {n(coffee['farms'][str(y_new)][0])} fincas y {n(coffee['cuerdas'][str(y_new)][0])} cuerdas en Puerto Rico. Las regiones con más cuerdas de café fueron {top_es}.")}</p>
    <div class="note caution"><b>{t("A regional figure is the region's.", "Una cifra regional es de la región.")}</b> {t("It is not divided among the municipios of the region and it is not the figure of any of them. That is why this page has charts and tables and no map: the Observatory's maps shade municipios.", "No se reparte entre los municipios de la región y no es la cifra de ninguno de ellos. Por eso esta página tiene gráficas y tablas y no un mapa: los mapas del Observatorio colorean municipios.")}</div>
  </section>

  <section class="block" id="regions">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t("1 · The eight agricultural regions", "1 · Las ocho regiones agrícolas")}</h2>
    <p class="pm-p">{t("The regions are those of the census. Each municipio is in one region. The list says which region a municipio is in; no figure on this page is for a municipio. Choose a municipio to see what is grown in its region.", "Las regiones son las del censo. Cada municipio está en una región. La lista dice en qué región está un municipio; ninguna cifra de esta página es de un municipio. Elija un municipio para ver qué se cultiva en su región.")}</p>
    <div class="pm-controls"><label>{t("Municipio", "Municipio")} <select id="crMuni" disabled><option value="">{t("Choose a municipio", "Elija un municipio")}</option></select></label></div>
    <div id="crRegion" aria-live="polite"></div>
    <div class="card pm-tablebox"><table class="pm-table hc-table cr-regions"><caption>{t("The eight agricultural regions and their municipios", "Las ocho regiones agrícolas y sus municipios")}</caption>
      <thead><tr><th scope="col">{t("Region", "Región")}</th><th scope="col" class="num">{t("Municipios", "Municipios")}</th><th scope="col">{t("Which ones", "Cuáles")}</th></tr></thead>
      <tbody>{region_rows}</tbody></table></div>
  </section>

  <section class="block" id="change">
    <h2><span class="ms-icon" aria-hidden="true">bar_chart</span>{t(f"2 · What changed from {y_old} to {y_new}", f"2 · Qué cambió de {y_old} a {y_new}")}</h2>
    <p class="pm-p">{t(change_en, change_es)}</p>
    <div class="card cr-card"><div id="crChange"></div></div>
    <p class="pm-p">{t(left_en, left_es)}</p>
  </section>

  <section class="block" id="crops">
    <h2><span class="ms-icon" aria-hidden="true">table_view</span>{t(f"3 · The {single} crops and {len(crops) - single} other items", f"3 · Los {single} cultivos y otros {len(crops) - single} renglones")}</h2>
    <p class="pm-p">{t(f"Select a crop to open its chart and its table. The chart compares the eight regions in both censuses. Each table has a row for Puerto Rico and a row for each region, with the census of {y_old} beside the census of {y_new}. A cuerda is 0.9712 acre.", f"Seleccione un cultivo para abrir su gráfica y su tabla. La gráfica compara las ocho regiones en ambos censos. Cada tabla tiene una fila para Puerto Rico y una fila para cada región, con el censo de {y_old} junto al censo de {y_new}. Una cuerda equivale a 0.9712 acres.")}</p>
    <div class="note"><b>{t("Words in place of a number.", "Palabras en lugar de un número.")}</b> {t("'Withheld' is a figure that USDA does not publish so that no single farm can be identified. 'Not available' is a figure the census does not have. Neither one is zero, and this page does not work them out from the totals. 'Under half a unit' is the census's own mark for a very small figure.", "«No divulgada» es una cifra que el USDA no publica para que no se pueda identificar una finca. «No disponible» es una cifra que el censo no tiene. Ninguna de las dos es cero, y esta página no las calcula a partir de los totales. «Menos de media unidad» es la marca del propio censo para una cifra muy pequeña.")}</div>
    <div class="pm-controls"><label>{t("The charts show", "Las gráficas muestran")} <select id="crMeasure" disabled><option value="cuerdas" selected>{t("Cuerdas", "Cuerdas")}</option><option value="farms">{t("Farms", "Fincas")}</option><option value="third">{t("Harvest or sales", "Cosecha o ventas")}</option></select></label></div>
    {tables}
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("Withheld figures.", "Cifras no divulgadas.")}</b> {t(f"USDA withholds {n(counts['D'])} of the figures in these tables, and {n(counts['NA'])} are not available. When a figure is withheld, Puerto Rico's figure can be larger than the sum of the regions shown.", f"El USDA no divulga {n(counts['D'])} de las cifras de estas tablas, y {n(counts['NA'])} no están disponibles. Cuando una cifra no se divulga, la cifra de Puerto Rico puede ser mayor que la suma de las regiones que se muestran.")}</div>
    <div class="note"><b>{t("Two censuses, not a trend.", "Dos censos, no una tendencia.")}</b> {t(f"Each census counts one calendar year. {y_old} was the first census after Hurricane María (September 2017), so a change from {y_old} to {y_new} may reflect the recovery of farms after the hurricane, among other causes.", f"Cada censo cuenta un año natural. {y_old} fue el primer censo después del huracán María (septiembre de 2017), así que un cambio de {y_old} a {y_new} podría reflejar la recuperación de las fincas tras el huracán, entre otras causas.")}</div>
    <div class="note"><b>{t("Units differ by crop.", "Las unidades varían por cultivo.")}</b> {t("The harvest is in the unit of each census table: hundredweight, pounds, tons, thousands of fruit or hundreds of fruit. The harvests of two crops cannot be added or compared unless they share a unit. Nursery crops have sales in dollars and no harvest.", "La cosecha está en la unidad de cada tabla del censo: quintales, libras, toneladas, miles de frutas o cientos de frutas. Las cosechas de dos cultivos no se pueden sumar ni comparar a menos que tengan la misma unidad. Los cultivos de vivero tienen ventas en dólares y no tienen cosecha.")}</div>
    <div class="note"><b>{t("What is not on this page.", "Lo que no está en esta página.")}</b> {t("Irrigated land and farms by size, which some census tables also give, are not read. A total of a census table is that table's own figure: it is not added up from the items shown here, which can add up to less or more than the total.", "No se leen la tierra bajo riego ni las fincas por tamaño, que algunas tablas del censo también dan. El total de una tabla del censo es la cifra de esa tabla: no se calcula con los renglones que aquí aparecen, que pueden sumar menos o más que el total.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("The census.", "El censo.")}</b> {t(f"US Department of Agriculture (USDA), National Agricultural Statistics Service, {y_new} Census of Agriculture, Puerto Rico Island and Regional Data (Volume 1, Part 52), Tables {min(c['table'] for c in crops)} to {max(c['table'] for c in crops)} (nass.usda.gov). A work of the US Government, in the public domain.", f"Departamento de Agricultura de EE. UU. (USDA), Servicio Nacional de Estadísticas Agrícolas, Censo de Agricultura de {y_new}, Puerto Rico Island and Regional Data (volumen 1, parte 52), tablas {min(c['table'] for c in crops)} a {max(c['table'] for c in crops)} (nass.usda.gov). Obra del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Data file.", "Archivo de datos.")}</b> {t("data/ag_regions.json (ag_regions.py). The data dictionary has an entry for it (search for 'Crops by agricultural region').", "data/ag_regions.json (ag_regions.py). El diccionario de datos tiene una entrada para el archivo (busque «Cultivos por región agrícola»).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Crops by agricultural region, PR Data Observatory. Data: USDA, National Agricultural Statistics Service, {y_new} Census of Agriculture.", f"Foundation for Puerto Rico, Área de conocimiento: Cultivos por región agrícola, Observatorio de Datos de PR. Datos: USDA, Servicio Nacional de Estadísticas Agrícolas, Censo de Agricultura de {y_new}.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/crops_page.js?v=2"></script>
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
    (ROOT / "site" / "crops-by-region.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page Crops by agricultural region of the Knowledge Area (crops-by-region.html). Written by docs/analysis/crops-by-region-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "cropsbyregion.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/crops-by-region.html ({len(page) // 1024} KB) and i18n_src/es/cropsbyregion.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
