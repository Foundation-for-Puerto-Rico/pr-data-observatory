"""Writes the Knowledge Area page "Substance use" (site/substance-use.html) and its Spanish (i18n_src/es/substance_use.json).

  python docs/analysis/substance-use-2026-12/make_page.py   read site/data/substance_use.json (python substance_use.py makes it); write the page and the
                                                             Spanish of the page and of site/js/substance_use_page.js. Then run python i18n.py.

Drug overdose deaths in Puerto Rico by month and drug (CDC's provisional counts), and drinking, vaping and smoking among adults (BRFSS) and high school
students (YRBS, through CDC's Chronic Disease Indicators). HANDOFF decision 125, step 1. It follows the pattern of the page "Air travel"
(docs/analysis/air-travel-2026-12/make_page.py): every string is written once, as an (English, Spanish) pair, and every figure in the static text is read
from the data file; the charts' figures are the script's (js/substance_use_page.js). Prepared with Claude (AI) for FPR, 2026-12-05.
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


JS = [   # the strings of site/js/substance_use_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("In the 12 months to {m}, {n} people died of a drug overdose in Puerto Rico, by CDC's estimate: {r} per 100,000 residents, against {u} in the United States. The highest 12-month count was {p}, in the 12 months to {pm}.",
     "En los 12 meses hasta {m}, {n} personas murieron por sobredosis de drogas en Puerto Rico, según el estimado de los CDC: {r} por cada 100,000 residentes, frente a {u} en Estados Unidos. El conteo de 12 meses más alto fue {p}, en los 12 meses hasta {pm}."),
    ("Overdose deaths in Puerto Rico in the 12 months to each month", "Muertes por sobredosis en Puerto Rico en los 12 meses hasta cada mes"),
    ("Overdose deaths per 100,000 residents in the 12 months to each month", "Muertes por sobredosis por cada 100,000 residentes en los 12 meses hasta cada mes"),
    ("CDC's estimate", "Estimado de los CDC"), ("Reported so far", "Informadas hasta ahora"), ("Puerto Rico", "Puerto Rico"), ("United States", "Estados Unidos"),
    ("Drug overdose deaths, {a} to {b}", "Muertes por sobredosis de drogas, de {a} a {b}"),
    ("The 12-month count rose from {a} in the 12 months to {ma} to {b} in the 12 months to {mb}, more than {x} times as many.",
     "El conteo de 12 meses subió de {a} en los 12 meses hasta {ma} a {b} en los 12 meses hasta {mb}, más de {x} veces más."),
    ("CDC marks the months of {y} as undercounted, because their records are not complete yet.", "Los CDC marcan los meses de {y} como subcontados, porque sus registros aún no están completos."),
    ("Overdose deaths by year", "Muertes por sobredosis por año"), ("12 months to", "12 meses hasta"), ("Reported", "Informadas"),
    ("Per 100,000, Puerto Rico", "Por cada 100,000, Puerto Rico"), ("Per 100,000, United States", "Por cada 100,000, Estados Unidos"),
    ("All overdose deaths", "Todas las muertes por sobredosis"), ("Fentanyl and other synthetic opioids", "Fentanilo y otros opioides sintéticos"),
    ("Cocaine", "Cocaína"), ("Prescription-type opioids", "Opioides de tipo recetado"), ("Heroin", "Heroína"), ("Any opioid", "Cualquier opioide"),
    ("Overdose deaths by drug named, in the 12 months to each month", "Muertes por sobredosis según la droga mencionada, en los 12 meses hasta cada mes"),
    ("Overdose deaths by drug, {a} to {b}", "Muertes por sobredosis por droga, de {a} a {b}"),
    ("In the 12 months to {m}, fentanyl and other synthetic opioids were named in {a} of the {t} overdose deaths ({p}), and cocaine in {c} ({q}).",
     "En los 12 meses hasta {m}, el fentanilo y otros opioides sintéticos se mencionan en {a} de las {t} muertes por sobredosis ({p}), y la cocaína en {c} ({q})."),
    ("Overdose deaths by drug, 12 months to each date", "Muertes por sobredosis por droga, 12 meses hasta cada fecha"),
    ("Fewer than 10 deaths, or not published by CDC", "Menos de 10 muertes, o no publicado por los CDC"),
    ("Binge drinking", "Bebida excesiva en una ocasión"), ("Heavy drinking", "Bebida excesiva habitual"), ("At least one drink in the last 30 days", "Al menos un trago en los últimos 30 días"),
    ("Uses e-cigarettes now", "Usa cigarrillos electrónicos actualmente"), ("Smokes cigarettes now", "Fuma cigarrillos actualmente"),
    ("Habit", "Hábito"), ("Puerto Rico, {y}", "Puerto Rico, {y}"), ("Median state, {y}", "Estado mediano, {y}"), ("95% interval {a} to {b}", "intervalo de 95%: {a} a {b}"),
    ("Adults who drink, vape and smoke: Puerto Rico and the median state", "Adultos que beben, vapean y fuman: Puerto Rico y el estado mediano"),
    ("{what}: share of adults by year", "{what}: proporción de adultos por año"), ("Median of the 50 states and DC", "Mediana de los 50 estados y DC"),
    ("Share of adults, {a} to {b}", "Proporción de adultos, de {a} a {b}"),
    ("{what}, {y}: by sex and age", "{what}, {y}: por sexo y edad"), ("Group", "Grupo"), ("Share", "Proporción"), ("Respondents", "Personas encuestadas"),
    ("Female", "Mujeres"), ("Male", "Hombres"), ("Sex", "Sexo"), ("Age", "Edad"), ("{a} years", "{a} años"), ("65 and over", "65 o más"),
    ("Too few respondents to publish", "Muy pocas personas encuestadas para publicar"),
    ("In {y}, {v} of adults in Puerto Rico reported {what_l}, against {u} in the median state.", "En {y}, el {v} de los adultos en Puerto Rico informó {what_l}, frente a {u} en el estado mediano."),
    ("binge drinking in the last 30 days", "bebida excesiva en una ocasión en los últimos 30 días"), ("heavy drinking", "bebida excesiva habitual"),
    ("at least one drink in the last 30 days", "al menos un trago en los últimos 30 días"), ("using e-cigarettes now", "usar cigarrillos electrónicos actualmente"),
    ("smoking cigarettes now", "fumar cigarrillos actualmente"),
    ("Drank alcohol", "Tomó alcohol"), ("Binge drank", "Bebió en exceso en una ocasión"), ("Vaped", "Vapeó"), ("Used any tobacco product", "Usó algún producto de tabaco"),
    ("High school students, in the last 30 days", "Estudiantes de escuela superior, en los últimos 30 días"), ("United States, {y}", "Estados Unidos, {y}"),
    ("Girls, {y}", "Muchachas, {y}"), ("Boys, {y}", "Muchachos, {y}"),
    ("In {y}, {a} of Puerto Rico's high school students drank alcohol in the last 30 days and {b} vaped, against {c} and {d} in the United States.",
     "En {y}, el {a} de los estudiantes de escuela superior de Puerto Rico tomó alcohol en los últimos 30 días y el {b} vapeó, frente al {c} y el {d} en Estados Unidos."),
]
JS += [   # the strings of site/js/substance_deaths.js (section 5); shared ones keep the Spanish of the Health conditions page
    ("Drug overdose", "Sobredosis de drogas"), ("Alcohol-induced", "Inducida por el alcohol"), ("a drug overdose", "sobredosis de drogas"), ("an alcohol-induced cause", "una causa inducida por el alcohol"),
    ("Overdose deaths", "Muertes por sobredosis"), ("CDC's provisional count", "Conteo provisional de los CDC"), ("Alcohol-induced deaths", "Muertes inducidas por el alcohol"),
    ("Alcoholic liver disease", "Enfermedad alcohólica del hígado"), ("Mental and behavioural disorders due to alcohol", "Trastornos mentales y del comportamiento debidos al alcohol"),
    ("Alcohol poisoning", "Envenenamiento por alcohol"), ("Municipios with a count", "Municipios con un conteo"),
    ("Cause of death", "Causa de muerte"), ("Deaths in five years", "Muertes en cinco años"), ("Per 100,000 a year, age-adjusted", "Por cada 100,000 al año, ajustada por edad"),
    ("Puerto Rico, {w}: overdose and alcohol-induced deaths", "Puerto Rico, {w}: muertes por sobredosis e inducidas por el alcohol"),
    ("Map of the 78 municipios shaded by deaths from {cause} per 100,000 residents a year, age-adjusted, {w}", "Mapa de los 78 municipios coloreados según las muertes por {cause} por cada 100,000 residentes al año, ajustadas por edad, {w}"),
    ("{name}: {v} per 100,000 ({d} deaths)", "{name}: {v} por cada 100,000 ({d} muertes)"), ("{name}: {d} deaths, fewer than {n}: no rate", "{name}: {d} muertes, menos de {n}: sin tasa"),
    ("{name}: fewer than {n} deaths, or not published", "{name}: menos de {n} muertes, o no se publica"),
    ("under {a}", "menos de {a}"), ("{a} to under {b}", "de {a} a menos de {b}"), ("{a} or more", "{a} o más"), ("Deaths per 100,000 a year", "Muertes por cada 100,000 al año"),
    ("fewer than {n} deaths: no rate", "menos de {n} muertes: sin tasa"), ("fewer than {n}", "menos de {n}"),
    ("In {w}, {d} residents of Puerto Rico died of {cause}: {v} a year for every 100,000, with the effect of age taken out.",
     "En {w}, {d} residentes de Puerto Rico murieron por {cause}: {v} al año por cada 100,000, sin el efecto de la edad."),
    ("{k} municipios had {n} deaths or more; among them the rate goes from {lo} ({lon}) to {hi} ({hin}).", "{k} municipios tuvieron {n} muertes o más; entre ellos la tasa va de {lo} ({lon}) a {hi} ({hin})."),
    ("Year", "Año"), ("Overdose deaths of residents by year, and the drugs named", "Muertes por sobredosis de residentes por año, y las drogas mencionadas"),
    ("Alcohol-induced deaths of residents by year, and their main causes", "Muertes inducidas por el alcohol de residentes por año, y sus causas principales"),
    ("{cause}, {w}: select a heading to sort", "{cause}, {w}: seleccione un encabezado para ordenar"), ("Municipio", "Municipio"),
]
JS += [   # the strings of js/health_deaths.js, which section 5 loads for its map helpers: the page scans the whole file (Spanish of the Health conditions page)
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
]
JS += [   # the strings of site/js/opioid_prescribing.js (section 6)
    ("Opioids, % of all prescriptions", "Opioides, % de todas las recetas"), ("Long-acting, % of opioid prescriptions", "De acción prolongada, % de las recetas de opioides"),
    ("{year} (the year on the map)", "{year} (el año del mapa)"),
    ("95% interval", "intervalo de 95%"),   # the shared chart of section 1 (js/substance_use_page.js) names its interval with it
    ("Measure", "Medida"), ("{what}: Puerto Rico and the United States, by year", "{what}: Puerto Rico y Estados Unidos, por año"),
    ("{what}, {a} to {b}", "{what}, de {a} a {b}"), ("United States (CMS national figure)", "Estados Unidos (cifra nacional de CMS)"),
    ("Opioid prescriptions filled, Puerto Rico", "Recetas de opioides despachadas, Puerto Rico"),
    ("Map of the 78 municipios shaded by {what}, {y}", "Mapa de los 78 municipios coloreados según {what}, {y}"),
    ("{name}: {v} ({n} opioid prescriptions filled)", "{name}: {v} ({n} recetas de opioides despachadas)"),
    ("{name}: left out by CMS (1 to 10 prescriptions)", "{name}: omitido por CMS (de 1 a 10 recetas)"),
    ("left out by CMS", "omitido por CMS"), ("left out", "omitido"),
    ("In {y}, {v} of the Medicare Part D prescriptions written in Puerto Rico were opioids ({n} of them), against {u} in the United States; in {y0}, {v0}.",
     "En {y}, el {v} de las recetas de la Parte D de Medicare escritas en Puerto Rico fueron opioides ({n} de ellas), frente al {u} en Estados Unidos; en {y0}, el {v0}."),
    ("In {y}, {v} of the opioid prescriptions filled in Puerto Rico under Medicare Part D were long-acting, against {u} in the United States.",
     "En {y}, el {v} de las recetas de opioides despachadas en Puerto Rico bajo la Parte D de Medicare fueron de acción prolongada, frente al {u} en Estados Unidos."),
    ("Among the {k} municipios with a figure it goes from {lo} ({lon}) to {hi} ({hin}).", "Entre los {k} municipios con una cifra va de {lo} ({lon}) a {hi} ({hin})."),
    ("{what}, {y}: select a heading to sort", "{what}, {y}: seleccione un encabezado para ordenar"),
    ("Opioid prescriptions filled, {y}", "Recetas de opioides despachadas, {y}"),
]
JS += [   # the strings of site/js/treatment_places.js (section 7)
    ("All places that offer substance use treatment", "Todos los lugares que ofrecen tratamiento por uso de sustancias"),
    ("Substance use treatment only", "Solo tratamiento por uso de sustancias"), ("Substance use and mental health treatment", "Tratamiento por uso de sustancias y de salud mental"),
    ("No places", "Sin lugares"), ("1", "1"), ("2", "2"), ("3 to 4", "3 a 4"), ("5 or more", "5 o más"), ("Places", "Lugares"),
    ("Map of the 78 municipios shaded by the number of places: {what}", "Mapa de los 78 municipios coloreados según el número de lugares: {what}"),
    ("{name}: 1 place", "{name}: 1 lugar"), ("{name}: {n} places", "{name}: {n} lugares"),
    ("{n} places, in {k} of the 78 municipios; {z} municipios have none.", "{n} lugares, en {k} de los 78 municipios; {z} municipios no tienen ninguno."),
    ("The most are in {list}.", "La mayor cantidad está en {list}."),
    ("Places that offer substance use treatment: select a heading to sort", "Lugares que ofrecen tratamiento por uso de sustancias: seleccione un encabezado para ordenar"),
    ("All", "Todos"), ("Substance use only", "Solo uso de sustancias"), ("Also mental health", "También salud mental"),
]
for en, es in JS:
    t(en, es)


def month(ym):
    y, m = int(ym[:4]), int(ym[5:])
    return f"{MONTHS_EN[m - 1]} {y}", f"{MONTHS_ES[m - 1]} de {y}"


def day(iso):
    d = date.fromisoformat(iso)
    return f"{MONTHS_EN[d.month - 1]} {d.day}, {d.year}", f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def build():
    D = json.loads((ROOT / "site" / "data" / "substance_use.json").read_text(encoding="utf-8"))
    O = D["overdose"]
    M = json.loads((ROOT / "site" / "data" / "substance_deaths_series.json").read_text(encoding="utf-8"))["notes"]
    P = json.loads((ROOT / "site" / "data" / "opioid_prescribing_series.json").read_text(encoding="utf-8"))
    C = json.loads((ROOT / "site" / "data" / "community_series.json").read_text(encoding="utf-8"))
    H = json.loads((ROOT / "site" / "data" / "housing_series.json").read_text(encoding="utf-8"))
    tv = {v["key"]: list(v["years"].values())[0] for v in C["vars"] if v["key"] in ("bh_su", "bh_both")}
    nm = len(C["geo"]["ids"]) - 1
    if H["geo"]["ids"][:nm] != C["geo"]["ids"][:nm]:
        raise SystemExit("make_page: community_series.json and housing_series.json do not list the municipios in the same order")
    tsu = [(a or 0) + (b or 0) for a, b in zip(tv["bh_su"][:nm], tv["bh_both"][:nm])]
    hp = next(v for v in H["vars"] if v["key"] == "population")["years"]
    hy = max(hp, key=int)
    pop = hp[hy][:nm]
    t_none = [k for k, n in enumerate(tsu) if n == 0]
    t_res, t_tot = sum(pop[k] for k in t_none), sum(pop)
    tvin = C["notes"]["vintages"]["samhsa_nsumhss"]
    t_n, t_only, t_both = sum(tsu), sum(x or 0 for x in tv["bh_su"][:nm]), sum(x or 0 for x in tv["bh_both"][:nm])
    t_with, t_wo, t_pct = nm - len(t_none), len(t_none), f"{t_res / t_tot * 100:.0f}%"
    t_res_s = f"{round(t_res, -3):,}"
    p0, p1 = str(P["years"][0]), str(P["years"][-1])
    pi, pn = P["notes"]["island"], P["notes"]["national"]
    pf = lambda v, d=2: f"{v:.{d}f}%"
    ck = M["check"]["years"]
    y0, y1 = M["years"][0], M["years"][-1]
    last_en, last_es = month(O["months"][-1])
    first_en, first_es = month(O["months"][0])
    drug0 = next(k for k, v in enumerate(O["drugs"]["synthetic"]["reported"]) if v is not None)
    drug_en, drug_es = month(O["months"][drug0])
    read_en, read_es = day(D["as_of"])
    a_years, y_years = D["adults"]["years"], D["youth"]["years"]
    ylist_en = ", ".join(str(y) for y in y_years[:-1]) + " and " + str(y_years[-1])
    ylist_es = ", ".join(str(y) for y in y_years[:-1]) + " y " + str(y_years[-1])
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    I18N_V = 69   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "warning", "show_chart", "medication",
                                                                                              "local_bar", "groups", "local_hospital", "accessible"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Substance use", "Área de conocimiento · Uso de sustancias")}</title>
<meta name="description" content="{t("Drug overdose deaths in Puerto Rico by month, drug and municipio, alcohol-induced deaths by municipio, opioid prescriptions in Medicare by municipio, places that offer substance use treatment, and how many adults and high school students drink, vape and smoke.", "Muertes por sobredosis de drogas en Puerto Rico por mes, droga y municipio, muertes inducidas por el alcohol por municipio, recetas de opioides en Medicare por municipio, lugares que ofrecen tratamiento por uso de sustancias, y cuántos adultos y estudiantes de escuela superior beben, vapean y fuman.")}">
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
<link rel="stylesheet" href="css/substance_use.css?v=5">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="substanceuse"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · Substance use", "Área de conocimiento · Uso de sustancias")}</b><span>{t("Overdose deaths, and how many people drink, vape and smoke", "Muertes por sobredosis, y cuántas personas beben, vapean y fuman")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="substanceuse"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#deaths">{t("Overdose deaths", "Muertes por sobredosis")}</a><a href="#drugs">{t("Which drugs", "Qué drogas")}</a><a href="#adults">{t("Adults", "Adultos")}</a><a href="#youth">{t("Students", "Estudiantes")}</a><a href="#municipios">{t("By municipio", "Por municipio")}</a><a href="#prescribing">{t("Prescriptions", "Recetas")}</a><a href="#treatment">{t("Treatment", "Tratamiento")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Health", "Área de conocimiento · Salud")}</div>
    <h1>{t("Substance use in Puerto Rico", "Uso de sustancias en Puerto Rico")}</h1>
    <p class="lede">{t(f"Deaths from drug overdoses in Puerto Rico, month by month from {first_en} to {last_en} and by the drugs involved, from the provisional death counts of the US Centers for Disease Control and Prevention (CDC); and how many adults and high school students drink, vape and smoke, from CDC's health surveys of Puerto Rico; and the overdose and alcohol-induced deaths of {y0} to {y1} in each municipio, from the death records of the Registro Demográfico.", f"Las muertes por sobredosis de drogas en Puerto Rico, mes a mes de {first_es} a {last_es} y según las drogas involucradas, de los conteos provisionales de muertes de los Centros para el Control y la Prevención de Enfermedades de EE. UU. (CDC); y cuántos adultos y estudiantes de escuela superior beben, vapean y fuman, de las encuestas de salud de los CDC en Puerto Rico; y las muertes por sobredosis e inducidas por el alcohol de {y0} a {y1} en cada municipio, de los registros de defunción del Registro Demográfico.")}</p>
    <p class="pm-p" id="suNow" data-t="skip" aria-live="polite"></p>
  </section>

  <section class="block" id="deaths">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("1 · Overdose deaths over time", "1 · Las muertes por sobredosis en el tiempo")}</h2>
    <p class="pm-p">{t("Deaths from drug overdoses in the 12 months that end with each month. The 12-month total smooths the counts of single months, which are small and change as records arrive.", "Las muertes por sobredosis de drogas en los 12 meses que terminan con cada mes. El total de 12 meses suaviza los conteos de cada mes, que son pequeños y cambian según llegan los registros.")}</p>
    <div class="pm-controls"><label>{t("Show", "Mostrar")} <select id="suView"><option value="n">{t("Number of deaths", "Número de muertes")}</option><option value="r">{t("Deaths per 100,000 residents, with the United States", "Muertes por cada 100,000 residentes, con Estados Unidos")}</option></select></label></div>
    <div class="card pm-chart" id="suTrend" data-t="skip"></div>
    <p class="pm-p" id="suRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="suYears" data-t="skip"></div></details>
    <div class="note caution"><b>{t("Provisional counts.", "Conteos provisionales.")}</b> {t("A death is counted once its certificate reaches CDC, and the cause may wait for a toxicology test. CDC's estimate adds the deaths it expects once the pending cases close; the count reported so far is lower, most of all in the newest months.", "Una muerte se cuenta cuando su certificado llega a los CDC, y la causa puede esperar por una prueba toxicológica. El estimado de los CDC agrega las muertes que espera cuando se cierren los casos pendientes; el conteo informado hasta ahora es menor, sobre todo en los meses más recientes.")}</div>
  </section>

  <section class="block" id="drugs">
    <h2><span class="ms-icon" aria-hidden="true">medication</span>{t("2 · Which drugs", "2 · Qué drogas")}</h2>
    <p class="pm-p">{t(f"The drugs named on the death certificates of the overdose deaths, from the 12 months to {drug_en}, the first period CDC publishes them for Puerto Rico. A death with two drugs counts under both, so the lines add up to more than the total.", f"Las drogas que mencionan los certificados de defunción de las muertes por sobredosis, desde los 12 meses hasta {drug_es}, el primer período para el que los CDC las publican para Puerto Rico. Una muerte con dos drogas cuenta en ambas, así que las líneas suman más que el total.")}</p>
    <div class="card pm-chart" id="suDrugs" data-t="skip"></div>
    <p class="pm-p" id="suDrugsRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures", "Ver las cifras")}</summary><div class="card pm-tablebox" id="suDrugsTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="adults">
    <h2><span class="ms-icon" aria-hidden="true">local_bar</span>{t("3 · Adults: drinking, vaping and smoking", "3 · Adultos: beber, vapear y fumar")}</h2>
    <p class="pm-p">{t(f"The share of adults who report each habit in CDC's Behavioral Risk Factor Surveillance System (BRFSS), every year from {a_years[0]} to {a_years[-1]}, beside the median of the 50 states and the District of Columbia.", f"La proporción de adultos que informa cada hábito en el Sistema de Vigilancia de Factores de Riesgo del Comportamiento (BRFSS) de los CDC, cada año de {a_years[0]} a {a_years[-1]}, junto a la mediana de los 50 estados y el Distrito de Columbia.")}</p>
    <div class="card pm-tablebox" id="suAdults" data-t="skip"></div>
    <div class="pm-controls"><label>{t("Habit", "Hábito")} <select id="suHabit"></select></label></div>
    <div class="card pm-chart" id="suAdultTrend" data-t="skip"></div>
    <p class="pm-p" id="suAdultRead" data-t="skip" aria-live="polite"></p>
    <div class="card pm-tablebox" id="suAdultBy" data-t="skip"></div>
    <p class="pm-small">{t("Binge drinking: 5 or more drinks on one occasion for men, 4 or more for women, at least once in the last 30 days. Heavy drinking: 15 or more drinks a week for men, 8 or more for women.", "Bebida excesiva en una ocasión: 5 tragos o más en una ocasión para los hombres, 4 o más para las mujeres, al menos una vez en los últimos 30 días. Bebida excesiva habitual: 15 tragos o más a la semana para los hombres, 8 o más para las mujeres.")}</p>
  </section>

  <section class="block" id="youth">
    <h2><span class="ms-icon" aria-hidden="true">groups</span>{t("4 · High school students", "4 · Estudiantes de escuela superior")}</h2>
    <p class="pm-p">{t(f"The share of high school students who drank, vaped or used tobacco on at least one of the last 30 days, from the Youth Risk Behavior Survey (YRBS) of {ylist_en}, beside the United States.", f"La proporción de estudiantes de escuela superior que tomó alcohol, vapeó o usó tabaco en al menos uno de los últimos 30 días, de la Encuesta de Conductas de Riesgo en Jóvenes (YRBS) de {ylist_es}, junto a Estados Unidos.")}</p>
    <div class="card pm-tablebox" id="suYouth" data-t="skip"></div>
    <p class="pm-p" id="suYouthRead" data-t="skip" aria-live="polite"></p>
  </section>

  <section class="block" id="municipios">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t(f"5 · Deaths by municipio, {y0} to {y1}", f"5 · Las muertes por municipio, de {y0} a {y1}")}</h2>
    <p class="pm-p">{t(f"The residents of each municipio who died of a drug overdose or of an alcohol-induced cause in the five years {y0} to {y1}, counted by the Observatory from the death records of the Registro Demográfico. The five years are counted together because one year has too few deaths in most municipios. A municipio with fewer than 10 deaths shows no count, and one with fewer than 20 shows no rate.", f"Los residentes de cada municipio que murieron por sobredosis de drogas o por una causa inducida por el alcohol en los cinco años de {y0} a {y1}, contados por el Observatorio a partir de los registros de defunción del Registro Demográfico. Los cinco años se cuentan juntos porque un año tiene muy pocas muertes en la mayoría de los municipios. Un municipio con menos de 10 muertes no muestra conteo, y uno con menos de 20 no muestra tasa.")}</p>
    <div class="card pm-tablebox" id="sdIsland" data-t="skip"></div>
    <div class="pm-controls" id="sdControls" data-t="skip"></div>
    <p class="pm-p" id="sdRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="sdMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="sdLegend" data-t="skip"></p>
    <p class="pm-small"><a id="sdOpen" href="index.html#e=deaths_overdose_rate.f">{t("Open it on the main map", "Abrirlo en el mapa principal")}</a></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="sdYears" data-t="skip"></div></details>
    <details class="hc-more"><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="sdTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="prescribing">
    <h2><span class="ms-icon" aria-hidden="true">medication</span>{t(f"6 · Opioid prescriptions in Medicare, {p0} to {p1}", f"6 · Las recetas de opioides en Medicare, de {p0} a {p1}")}</h2>
    <p class="pm-p">{t(f"Of the prescriptions filled under Medicare Part D, the share that were opioids, by the municipio where the prescriber works, as CMS publishes it. In {p1} it was {pf(pi[p1]['rate'])} in Puerto Rico, against {pf(pn[p1]['rate'])} in the United States; in {p0}, {pf(pi[p0]['rate'])}.", f"De las recetas despachadas bajo la Parte D de Medicare, la proporción que fueron opioides, según el municipio donde trabaja quien receta, como lo publica CMS. En {p1} fue {pf(pi[p1]['rate'])} en Puerto Rico, frente a {pf(pn[p1]['rate'])} en Estados Unidos; en {p0}, {pf(pi[p0]['rate'])}.")}</p>
    <div class="pm-controls" id="opControls" data-t="skip"></div>
    <div class="card" id="opIsland" data-t="skip"></div>
    <p class="pm-p" id="opRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="opMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="opLegend" data-t="skip"></p>
    <p class="pm-small"><a id="opOpen" href="index.html#e=opioid_rx_rate.f">{t("Open it on the main map", "Abrirlo en el mapa principal")}</a></p>
    <details class="hc-more"><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="opTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="treatment">
    <h2><span class="ms-icon" aria-hidden="true">local_hospital</span>{t(f"7 · Places that offer treatment, {tvin['survey_year']}", f"7 · Los lugares que ofrecen tratamiento, {tvin['survey_year']}")}</h2>
    <p class="pm-p">{t(f"The places that offer treatment for substance use in each municipio, counted from SAMHSA's National Directories of {tvin['directory']}, which list the facilities that answered its {tvin['survey_year']} survey. {t_n} places offer it: {t_only} treat substance use only and {t_both} also treat mental health. They are in {t_with} of the 78 municipios; the other {t_wo} have none, and {t_pct} of Puerto Rico's residents ({t_res_s} people in {hy}) live in them.", f"Los lugares que ofrecen tratamiento por uso de sustancias en cada municipio, contados a partir de los Directorios Nacionales de {tvin['directory']} de SAMHSA, que listan las instalaciones que contestaron su encuesta de {tvin['survey_year']}. {t_n} lugares lo ofrecen: {t_only} tratan solo el uso de sustancias y {t_both} también tratan la salud mental. Están en {t_with} de los 78 municipios; los otros {t_wo} no tienen ninguno, y el {t_pct} de los residentes de Puerto Rico ({t_res_s} personas en {hy}) vive en ellos.")}</p>
    <div class="pm-controls" id="tpControls" data-t="skip"></div>
    <p class="pm-p" id="tpRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="tpMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="tpLegend" data-t="skip"></p>
    <p class="pm-small"><a href="index.html#e=bh_all.f">{t("Open the treatment facilities on the main map", "Abrir las instalaciones de tratamiento en el mapa principal")}</a></p>
    <details class="hc-more"><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="tpTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("Where a death is counted.", "Dónde se cuenta una muerte.")}</b> {t("CDC counts an overdose death where it happened, not where the person lived. Its count for the United States leaves out the deaths in Puerto Rico.", "Los CDC cuentan una muerte por sobredosis donde ocurrió, no donde vivía la persona. Su conteo para Estados Unidos deja fuera las muertes en Puerto Rico.")}</div>
    <div class="note"><b>{t("Rates per 100,000.", "Tasas por cada 100,000.")}</b> {t("The rates divide the 12-month count by the residents on 1 July of the year of the last month. They are not adjusted for age, so they can differ from the age-adjusted rates CDC publishes for full years.", "Las tasas dividen el conteo de 12 meses entre los residentes al 1 de julio del año del último mes. No están ajustadas por edad, así que pueden diferir de las tasas ajustadas por edad que los CDC publican para años completos.")}</div>
    <div class="note"><b>{t("Small counts.", "Conteos pequeños.")}</b> {t("CDC does not publish a count from 1 to 9, and the Observatory publishes no count of people under 10. A drug with fewer deaths shows as a gap.", "Los CDC no publican un conteo de 1 a 9, y el Observatorio no publica ningún conteo de personas menor de 10. Una droga con menos muertes aparece como un hueco.")}</div>
    <div class="note"><b>{t("Surveys.", "Encuestas.")}</b> {t("The shares of adults and students come from samples, so each has a margin: the 95% interval is shown where CDC gives it. Adults are surveyed by telephone, students in school; people who do not answer, or are not in school that day, are not counted.", "Las proporciones de adultos y estudiantes vienen de muestras, así que cada una tiene un margen: se muestra el intervalo de 95% donde los CDC lo dan. A los adultos se les encuesta por teléfono y a los estudiantes en la escuela; no se cuentan quienes no contestan o no están en la escuela ese día.")}</div>
    <div class="note"><b>{t("Two counts of overdose deaths.", "Dos conteos de muertes por sobredosis.")}</b> {t(f"CDC's provisional counts count the deaths that happened in Puerto Rico; the death records of section 5 count the residents of Puerto Rico, by the underlying cause on the certificate. In {y1} the records hold {ck[str(y1)]['records']} overdose deaths against CDC's {ck[str(y1)]['cdc']}; in 2017, {ck['2017']['records']} against {ck['2017']['cdc']}, and in 2020, {ck['2020']['records']} against {ck['2020']['cdc']}.", f"Los conteos provisionales de los CDC cuentan las muertes que ocurrieron en Puerto Rico; los registros de defunción de la sección 5 cuentan a los residentes de Puerto Rico, según la causa básica del certificado. En {y1} los registros tienen {ck[str(y1)]['records']} muertes por sobredosis frente a {ck[str(y1)]['cdc']} de los CDC; en 2017, {ck['2017']['records']} frente a {ck['2017']['cdc']}, y en 2020, {ck['2020']['records']} frente a {ck['2020']['cdc']}.")}</div>
    <div class="note"><b>{t("The death records.", "Los registros de defunción.")}</b> {t("The Registro Demográfico calls its file preliminary: a death can be registered late. The public file was last updated in January 2023, so 2022 is not used. When one municipio alone is under 10 deaths, a second one is withheld too, so that Puerto Rico's total does not give the small count away. The rates are not smoothed: in a small municipio a few deaths more or less move the rate.", "El Registro Demográfico llama preliminar a su archivo: una muerte puede registrarse tarde. El archivo público se actualizó por última vez en enero de 2023, así que no se usa 2022. Cuando un solo municipio tiene menos de 10 muertes, se retiene también un segundo, para que el total de Puerto Rico no revele el conteo pequeño. Las tasas no se suavizan: en un municipio pequeño unas pocas muertes más o menos mueven la tasa.")}</div>
    <div class="note"><b>{t("Where a prescription is counted.", "Dónde se cuenta una receta.")}</b> {t("CMS places a prescription in the municipio of the prescriber's office, not where the patient lives, so a municipio with large hospitals or many doctors' offices fills prescriptions for people from other municipios. Only people with Medicare drug coverage are counted.", "CMS ubica una receta en el municipio de la oficina de quien receta, no donde vive el paciente, así que un municipio con hospitales grandes o muchas oficinas médicas despacha recetas de personas de otros municipios. Solo se cuentan las personas con cobertura de medicamentos de Medicare.")}</div>
    <div class="note"><b>{t("What counts as an opioid.", "Qué cuenta como opioide.")}</b> {t("CMS takes the list of opioids from its Part D Overutilization Monitoring System, and the list can change from year to year. A prescription says nothing about whether the care was right: cancer, palliative and end-of-life care can call for opioids. CMS leaves out a municipio with 1 to 10 opioid prescriptions in a year.", "CMS toma la lista de opioides de su Sistema de Monitoreo de Sobreutilización de la Parte D, y la lista puede cambiar de un año a otro. Una receta no dice si el cuidado fue el adecuado: el cuidado del cáncer, el paliativo y el del final de la vida pueden requerir opioides. CMS omite un municipio que tenga de 1 a 10 recetas de opioides en un año.")}</div>
    <div class="note"><b>{t("Treatment places.", "Lugares de tratamiento.")}</b> {t(f"The directories list only the facilities that answered SAMHSA's {tvin['survey_year']} survey and agreed to be listed. Most doctors who treat substance use in their own offices, such as those who prescribe buprenorphine, are not in them, and a place that opened or closed after the survey is not counted. A place is counted where it is, not where the people it treats live. The count says how many places there are, not how many people they can take.", f"Los directorios listan solo las instalaciones que contestaron la encuesta de {tvin['survey_year']} de SAMHSA y aceptaron aparecer. La mayoría de los médicos que tratan el uso de sustancias en sus propias oficinas, como los que recetan buprenorfina, no están en ellos, y un lugar que abrió o cerró después de la encuesta no se cuenta. Un lugar se cuenta donde está, no donde viven las personas que trata. El conteo dice cuántos lugares hay, no a cuántas personas pueden atender.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("Overdose deaths.", "Muertes por sobredosis.")}</b> {t("Deaths whose underlying cause is poisoning by a drug, whether accidental, intentional, by assault or of undetermined intent (ICD-10 codes X40 to X44, X60 to X64, X85 and Y10 to Y14), as CDC's National Center for Health Statistics counts them from death certificates. The drugs are the ICD-10 codes on the certificate: T40.4 for synthetic opioids other than methadone, mostly fentanyl; T40.5 for cocaine; T40.2 for natural and semi-synthetic opioids, such as oxycodone; T40.1 for heroin.", "Muertes cuya causa básica es el envenenamiento por una droga, sea accidental, intencional, por agresión o de intención no determinada (códigos CIE-10 de X40 a X44, de X60 a X64, X85 y de Y10 a Y14), según el Centro Nacional de Estadísticas de Salud de los CDC las cuenta a partir de los certificados de defunción. Las drogas son los códigos CIE-10 del certificado: T40.4 para los opioides sintéticos distintos de la metadona, sobre todo fentanilo; T40.5 para la cocaína; T40.2 para los opioides naturales y semisintéticos, como la oxicodona; T40.1 para la heroína.")}</div>
    <div class="note"><b>{t("Adults.", "Adultos.")}</b> {t("CDC's published shares for Puerto Rico, weighted to the adult population, with the median of the states CDC publishes beside them. The latest year is shown by sex and age where CDC gives it.", "Las proporciones que los CDC publican para Puerto Rico, ponderadas a la población adulta, con la mediana de los estados que los CDC publican junto a ellas. El año más reciente se muestra por sexo y edad donde los CDC lo dan.")}</div>
    <div class="note"><b>{t("Deaths by municipio.", "Muertes por municipio.")}</b> {t(f"Residents who died in {y0} to {y1} whose underlying cause is a drug overdose (the codes above) or an alcohol-induced cause (ICD-10 E24.4, F10, G31.2, G62.1, G72.1, I42.6, K29.2, K70, K85.2, K86.0, R78.0, X45, X65 and Y15), as CDC's National Center for Health Statistics defines them. A death with no municipio counts for Puerto Rico only. The rate divides the deaths of each age group by the Census Bureau's residents of that group over the same five years and weights the result by the 2000 US standard population, so that municipios with older and younger residents can be compared.", f"Residentes que murieron de {y0} a {y1} cuya causa básica es una sobredosis de drogas (los códigos de arriba) o una causa inducida por el alcohol (CIE-10 E24.4, F10, G31.2, G62.1, G72.1, I42.6, K29.2, K70, K85.2, K86.0, R78.0, X45, X65 e Y15), según las define el Centro Nacional de Estadísticas de Salud de los CDC. Una muerte sin municipio cuenta solo para Puerto Rico. La tasa divide las muertes de cada grupo de edad entre los residentes de ese grupo según el Negociado del Censo en los mismos cinco años y pondera el resultado por la población estándar de EE. UU. del 2000, para poder comparar municipios con residentes de más y menos edad.")}</div>
    <div class="note"><b>{t("Opioid prescriptions.", "Recetas de opioides.")}</b> {t("CMS's opioid prescribing rate: the opioid prescriptions filled under Medicare Part D, originals and refills, divided by all the Part D prescriptions filled, times 100. The long-acting share divides the long-acting opioid prescriptions by all the opioid prescriptions. The figures are CMS's, as published; a figure CMS left out stays empty.", "La tasa de recetas de opioides de CMS: las recetas de opioides despachadas bajo la Parte D de Medicare, originales y repeticiones, divididas entre todas las recetas de la Parte D despachadas, por 100. La proporción de acción prolongada divide las recetas de opioides de acción prolongada entre todas las recetas de opioides. Las cifras son las de CMS, tal como se publican; una cifra que CMS omitió queda vacía.")}</div>
    <div class="note"><b>{t("Treatment places.", "Lugares de tratamiento.")}</b> {t("A place that offers substance use treatment is a facility in the directory of drug and alcohol use treatment, or in the directory of mental health treatment with substance use treatment in its type of care. A facility listed in both directories counts once. Each one is counted in the municipio of the city in its listing.", "Un lugar que ofrece tratamiento por uso de sustancias es una instalación del directorio de tratamiento por uso de drogas y alcohol, o del directorio de tratamiento de salud mental con tratamiento por uso de sustancias en su tipo de cuidado. Una instalación que aparece en ambos directorios cuenta una vez. Cada una se cuenta en el municipio de la ciudad de su listado.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is substance_use.py, substance_deaths.py, opioid_prescribing.py, community_assets.py, js/substance_use_page.js, js/substance_deaths.js, js/opioid_prescribing.js and js/treatment_places.js in the project repository, and the data files have entries in the data dictionary (search for 'substance use', 'overdose', 'opioid' and 'treatment').", "El código es substance_use.py, substance_deaths.py, opioid_prescribing.py, community_assets.py, js/substance_use_page.js, js/substance_deaths.js, js/opioid_prescribing.js y js/treatment_places.js en el repositorio del proyecto, y los archivos de datos tienen entradas en el diccionario de datos (busque «uso de sustancias», «sobredosis», «opioide» y «tratamiento»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Overdose deaths.", "Muertes por sobredosis.")}</b> {t(f"CDC, National Center for Health Statistics, VSRR Provisional Drug Overdose Death Counts (data.cdc.gov, xkb8-kh2a), read on {read_en}. A work of the US Government, in the public domain.", f"CDC, Centro Nacional de Estadísticas de Salud, VSRR Provisional Drug Overdose Death Counts (data.cdc.gov, xkb8-kh2a), leído el {read_es}. Obra del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Adults.", "Adultos.")}</b> {t("CDC, Behavioral Risk Factor Surveillance System, Prevalence Data (data.cdc.gov, dttw-5yxu). Puerto Rico's survey is carried out by the Puerto Rico Department of Health with CDC. Public domain.", "CDC, Sistema de Vigilancia de Factores de Riesgo del Comportamiento, Prevalence Data (data.cdc.gov, dttw-5yxu). La encuesta de Puerto Rico la realiza el Departamento de Salud de Puerto Rico con los CDC. Dominio público.")}</div>
    <div class="note"><b>{t("Students.", "Estudiantes.")}</b> {t("CDC, U.S. Chronic Disease Indicators (data.cdc.gov, hksd-2xuw), from the Youth Risk Behavior Survey. Public domain.", "CDC, U.S. Chronic Disease Indicators (data.cdc.gov, hksd-2xuw), de la Encuesta de Conductas de Riesgo en Jóvenes. Dominio público.")}</div>
    <div class="note"><b>{t("Deaths by municipio.", "Muertes por municipio.")}</b> {t("Registro Demográfico de Puerto Rico, Defunciones registradas, published by the Instituto de Estadísticas de Puerto Rico (datos.estadisticas.pr), file of January 2023. CC BY. Counted by the PR Data Observatory: no record of a person is published.", "Registro Demográfico de Puerto Rico, Defunciones registradas, publicado por el Instituto de Estadísticas de Puerto Rico (datos.estadisticas.pr), archivo de enero de 2023. CC BY. Contado por el Observatorio de Datos de PR: no se publica ningún registro de una persona.")}</div>
    <div class="note"><b>{t("Opioid prescriptions.", "Recetas de opioides.")}</b> {t("Centers for Medicare & Medicaid Services, Medicare Part D Opioid Prescribing Rates by Geography (data.cms.gov), state, county and national rows. US federal government data, in the public domain.", "Centros de Servicios de Medicare y Medicaid, Medicare Part D Opioid Prescribing Rates by Geography (data.cms.gov), filas del estado, de los condados y nacionales. Datos del gobierno federal de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Treatment places.", "Lugares de tratamiento.")}</b> {t(f"Substance Abuse and Mental Health Services Administration (SAMHSA), {tvin['directory']} National Directories of Drug and Alcohol Use and of Mental Health Treatment Facilities, from the {tvin['survey_year']} National Substance Use and Mental Health Services Survey (N-SUMHSS). Public domain (SAMHSA's Public Domain Notice).", f"Administración de Servicios de Salud Mental y Abuso de Sustancias (SAMHSA), Directorios Nacionales de {tvin['directory']} de Instalaciones de Tratamiento por Uso de Drogas y Alcohol y de Salud Mental, de la Encuesta Nacional de Servicios de Uso de Sustancias y Salud Mental (N-SUMHSS) de {tvin['survey_year']}. Dominio público (Aviso de Dominio Público de SAMHSA).")}</div>
    <div class="note"><b>{t("Residents.", "Residentes.")}</b> {t("US Census Bureau, Population Estimates Program, state totals and residents by age for the municipios. Public domain.", "Negociado del Censo de EE. UU., Programa de Estimados de Población, totales por estado y residentes por edad para los municipios. Dominio público.")}</div>
    <div class="note"><b>{t("Data files.", "Archivos de datos.")}</b> {t("data/substance_use.json (substance_use.py), data/substance_deaths_series.json (substance_deaths.py), data/opioid_prescribing_series.json (opioid_prescribing.py) and data/community_series.json (community_assets.py; the treatment places).", "data/substance_use.json (substance_use.py), data/substance_deaths_series.json (substance_deaths.py), data/opioid_prescribing_series.json (opioid_prescribing.py) y data/community_series.json (community_assets.py; los lugares de tratamiento).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Substance use, PR Data Observatory, data to {last_en}. Data: CDC, National Center for Health Statistics; CDC, BRFSS and YRBS; Registro Demográfico de Puerto Rico; CMS; SAMHSA.", f"Foundation for Puerto Rico, Área de conocimiento: Uso de sustancias, Observatorio de Datos de PR, datos hasta {last_es}. Datos: CDC, Centro Nacional de Estadísticas de Salud; CDC, BRFSS y YRBS; Registro Demográfico de Puerto Rico; CMS; SAMHSA.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/substance_use_page.js?v=6"></script>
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
    (ROOT / "site" / "substance-use.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page Substance use of the Knowledge Area (substance-use.html) and site/js/substance_use_page.js. Written by docs/analysis/substance-use-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "substance_use.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/substance-use.html and i18n_src/es/substance_use.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
