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
    ("{what}: share of adults by year", "{what}: parte de los adultos por año"), ("Median of the 50 states and DC", "Mediana de los 50 estados y DC"),
    ("Share of adults, {a} to {b}", "Parte de los adultos, de {a} a {b}"),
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
    I18N_V = 1   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it above the site's when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "warning", "show_chart", "medication",
                                                                                              "local_bar", "groups"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Substance use", "Área de conocimiento · Uso de sustancias")}</title>
<meta name="description" content="{t("Drug overdose deaths in Puerto Rico by month and drug, and how many adults and high school students drink, vape and smoke.", "Muertes por sobredosis de drogas en Puerto Rico por mes y droga, y cuántos adultos y estudiantes de escuela superior beben, vapean y fuman.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v=2">
<link rel="stylesheet" href="css/substance_use.css?v=2">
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
    <a class="btn" href="data.html" title="{t("Data: every dataset, map layer and set of places", "Datos: todos los conjuntos de datos, capas del mapa y grupos de lugares")}"><span class="ms-icon" aria-hidden="true">grid_view</span><span class="lbl">{t("Data", "Datos")}</span></a>
    <a class="btn" href="workflows.html" title="{t("Workflows: steps that turn data into a result on the map", "Flujos de trabajo: pasos que convierten datos en un resultado en el mapa")}"><span class="ms-icon" aria-hidden="true">account_tree</span><span class="lbl">{t("Workflows", "Flujos")}</span></a>
    <a class="btn" href="knowledge.html" aria-current="page" title="{t("Knowledge: FPR studies, analyses and tools", "Conocimiento: estudios, análisis y herramientas de FPR")}"><span class="ms-icon" aria-hidden="true">lightbulb</span><span class="lbl">{t("Knowledge", "Conocimiento")}</span></a>
    <a class="btn" href="dictionary.html" title="{t("Data Dictionary: meanings, sources, licenses, how to cite", "Diccionario de datos: significados, fuentes, licencias y cómo citar")}"><span class="ms-icon" aria-hidden="true">menu_book</span><span class="lbl">{t("Data Dictionary", "Diccionario de datos")}</span></a>
    <a class="btn" href="learn.html" title="{t("Learn: short lessons about maps and spatial analysis", "Aprende: lecciones cortas sobre mapas y análisis espacial")}"><span class="ms-icon" aria-hidden="true">school</span><span class="lbl">{t("Learn", "Aprende")}</span></a>
    <a class="btn" href="about.html" title="{t("About: this initiative, how to use the Observatory, terms", "Acerca de: esta iniciativa, cómo usar el Observatorio y los términos")}"><span class="ms-icon" aria-hidden="true">info</span><span class="lbl">{t("About", "Acerca de")}</span></a>
  </nav>
</header>

<nav class="toc" id="toc" aria-label="{t("On this page", "En esta página")}">
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="substanceuse"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#deaths">{t("Overdose deaths", "Muertes por sobredosis")}</a><a href="#drugs">{t("Which drugs", "Qué drogas")}</a><a href="#adults">{t("Adults", "Adultos")}</a><a href="#youth">{t("Students", "Estudiantes")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Health", "Área de conocimiento · Salud")}</div>
    <h1>{t("Substance use in Puerto Rico", "Uso de sustancias en Puerto Rico")}</h1>
    <p class="lede">{t(f"Deaths from drug overdoses in Puerto Rico, month by month from {first_en} to {last_en} and by the drugs involved, from the provisional death counts of the US Centers for Disease Control and Prevention (CDC); and how many adults and high school students drink, vape and smoke, from CDC's health surveys of Puerto Rico.", f"Las muertes por sobredosis de drogas en Puerto Rico, mes a mes de {first_es} a {last_es} y según las drogas involucradas, de los conteos provisionales de muertes de los Centros para el Control y la Prevención de Enfermedades de EE. UU. (CDC); y cuántos adultos y estudiantes de escuela superior beben, vapean y fuman, de las encuestas de salud de los CDC en Puerto Rico.")}</p>
    <p class="pm-p" id="suNow" data-t="skip" aria-live="polite"></p>
  </section>

  <section class="block" id="deaths">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("1 · Overdose deaths over time", "1 · Las muertes por sobredosis en el tiempo")}</h2>
    <p class="pm-p">{t("Deaths from drug overdoses in the 12 months that end with each month. The 12-month total smooths the counts of single months, which are small and change as records arrive.", "Las muertes por sobredosis de drogas en los 12 meses que terminan con cada mes. El total de 12 meses suaviza los conteos de cada mes, que son pequeños y cambian según llegan los registros.")}</p>
    <div class="pm-controls"><label>{t("Show", "Mostrar")} <select id="suView"><option value="n">{t("Number of deaths", "Número de muertes")}</option><option value="r">{t("Deaths per 100,000 residents, with the United States", "Muertes por cada 100,000 residentes, con Estados Unidos")}</option></select></label></div>
    <div class="card pm-chart" id="suTrend" data-t="skip"></div>
    <p class="pm-p" id="suRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="suYears" data-t="skip"></div></details>
    <div class="note caution"><b>{t("Provisional counts.", "Conteos provisionales.")}</b> {t("A death is counted once its certificate reaches CDC, and the cause may wait for a toxicology test. CDC's estimate adds the deaths it expects once the pending cases close; the count reported so far is lower, most of all in the newest months.", "Una muerte se cuenta cuando su certificado llega a los CDC, y la causa puede esperar por una prueba toxicológica. El estimado de los CDC añade las muertes que espera cuando se cierren los casos pendientes; el conteo informado hasta ahora es menor, sobre todo en los meses más recientes.")}</div>
  </section>

  <section class="block" id="drugs">
    <h2><span class="ms-icon" aria-hidden="true">medication</span>{t("2 · Which drugs", "2 · Qué drogas")}</h2>
    <p class="pm-p">{t(f"The drugs named on the death certificates of the overdose deaths, from the 12 months to {drug_en}, the first period CDC publishes them for Puerto Rico. A death with two drugs counts under both, so the lines add up to more than the total.", f"Las drogas que mencionan los certificados de defunción de las muertes por sobredosis, desde los 12 meses hasta {drug_es}, el primer periodo que los CDC las publican para Puerto Rico. Una muerte con dos drogas cuenta en ambas, así que las líneas suman más que el total.")}</p>
    <div class="card pm-chart" id="suDrugs" data-t="skip"></div>
    <p class="pm-p" id="suDrugsRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures", "Ver las cifras")}</summary><div class="card pm-tablebox" id="suDrugsTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="adults">
    <h2><span class="ms-icon" aria-hidden="true">local_bar</span>{t("3 · Adults: drinking, vaping and smoking", "3 · Adultos: beber, vapear y fumar")}</h2>
    <p class="pm-p">{t(f"The share of adults who report each habit in CDC's Behavioral Risk Factor Surveillance System (BRFSS), every year from {a_years[0]} to {a_years[-1]}, beside the median of the 50 states and the District of Columbia.", f"La parte de los adultos que informa cada hábito en el Sistema de Vigilancia de Factores de Riesgo del Comportamiento (BRFSS) de los CDC, cada año de {a_years[0]} a {a_years[-1]}, junto a la mediana de los 50 estados y el Distrito de Columbia.")}</p>
    <div class="card pm-tablebox" id="suAdults" data-t="skip"></div>
    <div class="pm-controls"><label>{t("Habit", "Hábito")} <select id="suHabit"></select></label></div>
    <div class="card pm-chart" id="suAdultTrend" data-t="skip"></div>
    <p class="pm-p" id="suAdultRead" data-t="skip" aria-live="polite"></p>
    <div class="card pm-tablebox" id="suAdultBy" data-t="skip"></div>
    <p class="pm-small">{t("Binge drinking: 5 or more drinks on one occasion for men, 4 or more for women, at least once in the last 30 days. Heavy drinking: 15 or more drinks a week for men, 8 or more for women.", "Bebida excesiva en una ocasión: 5 tragos o más en una ocasión para los hombres, 4 o más para las mujeres, al menos una vez en los últimos 30 días. Bebida excesiva habitual: 15 tragos o más a la semana para los hombres, 8 o más para las mujeres.")}</p>
  </section>

  <section class="block" id="youth">
    <h2><span class="ms-icon" aria-hidden="true">groups</span>{t("4 · High school students", "4 · Estudiantes de escuela superior")}</h2>
    <p class="pm-p">{t(f"The share of high school students who drank, vaped or used tobacco on at least one of the last 30 days, from the Youth Risk Behavior Survey (YRBS) of {ylist_en}, beside the United States.", f"La parte de los estudiantes de escuela superior que tomó alcohol, vapeó o usó tabaco en al menos uno de los últimos 30 días, de la Encuesta de Conductas de Riesgo en Jóvenes (YRBS) de {ylist_es}, junto a Estados Unidos.")}</p>
    <div class="card pm-tablebox" id="suYouth" data-t="skip"></div>
    <p class="pm-p" id="suYouthRead" data-t="skip" aria-live="polite"></p>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("Where a death is counted.", "Dónde se cuenta una muerte.")}</b> {t("CDC counts an overdose death where it happened, not where the person lived. Its count for the United States leaves out the deaths in Puerto Rico.", "Los CDC cuentan una muerte por sobredosis donde ocurrió, no donde vivía la persona. Su conteo para Estados Unidos deja fuera las muertes en Puerto Rico.")}</div>
    <div class="note"><b>{t("Rates per 100,000.", "Tasas por cada 100,000.")}</b> {t("The rates divide the 12-month count by the residents on 1 July of the year of the last month. They are not adjusted for age, so they can differ from the age-adjusted rates CDC publishes for full years.", "Las tasas dividen el conteo de 12 meses entre los residentes al 1 de julio del año del último mes. No están ajustadas por edad, así que pueden diferir de las tasas ajustadas por edad que los CDC publican para años completos.")}</div>
    <div class="note"><b>{t("Small counts.", "Conteos pequeños.")}</b> {t("CDC does not publish a count from 1 to 9, and the Observatory publishes no count of people under 10. A drug with fewer deaths shows as a gap.", "Los CDC no publican un conteo de 1 a 9, y el Observatorio no publica ningún conteo de personas menor de 10. Una droga con menos muertes aparece como un hueco.")}</div>
    <div class="note"><b>{t("Surveys.", "Encuestas.")}</b> {t("The shares of adults and students come from samples, so each has a margin: the 95% interval is shown where CDC gives it. Adults are surveyed by telephone, students in school; people who do not answer, or are not in school that day, are not counted.", "Las partes de adultos y estudiantes vienen de muestras, así que cada una tiene un margen: se muestra el intervalo de 95% donde los CDC lo dan. A los adultos se les encuesta por teléfono y a los estudiantes en la escuela; no se cuentan quienes no contestan o no están en la escuela ese día.")}</div>
    <div class="note"><b>{t("Puerto Rico as a whole.", "Puerto Rico en conjunto.")}</b> {t("None of these sources gives a figure by municipio.", "Ninguna de estas fuentes da una cifra por municipio.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("Overdose deaths.", "Muertes por sobredosis.")}</b> {t("Deaths whose underlying cause is poisoning by a drug, whether accidental, intentional, by assault or of undetermined intent (ICD-10 codes X40 to X44, X60 to X64, X85 and Y10 to Y14), as CDC's National Center for Health Statistics counts them from death certificates. The drugs are the ICD-10 codes on the certificate: T40.4 for synthetic opioids other than methadone, mostly fentanyl; T40.5 for cocaine; T40.2 for natural and semi-synthetic opioids, such as oxycodone; T40.1 for heroin.", "Muertes cuya causa básica es el envenenamiento por una droga, sea accidental, intencional, por agresión o de intención no determinada (códigos CIE-10 de X40 a X44, de X60 a X64, X85 y de Y10 a Y14), según el Centro Nacional de Estadísticas de Salud de los CDC las cuenta en los certificados de defunción. Las drogas son los códigos CIE-10 del certificado: T40.4 para los opioides sintéticos distintos de la metadona, sobre todo fentanilo; T40.5 para la cocaína; T40.2 para los opioides naturales y semisintéticos, como la oxicodona; T40.1 para la heroína.")}</div>
    <div class="note"><b>{t("Adults.", "Adultos.")}</b> {t("CDC's published shares for Puerto Rico, weighted to the adult population, with the median of the states CDC publishes beside them. The latest year is shown by sex and age where CDC gives it.", "Las partes que los CDC publican para Puerto Rico, ponderadas a la población adulta, con la mediana de los estados que los CDC publican junto a ellas. El año más reciente se muestra por sexo y edad donde los CDC lo dan.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is substance_use.py and js/substance_use_page.js in the project repository, and the data file has an entry in the data dictionary (search for 'substance use').", "El código es substance_use.py y js/substance_use_page.js en el repositorio del proyecto, y el archivo de datos tiene una entrada en el diccionario de datos (busque «uso de sustancias»).")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Overdose deaths.", "Muertes por sobredosis.")}</b> {t(f"CDC, National Center for Health Statistics, VSRR Provisional Drug Overdose Death Counts (data.cdc.gov, xkb8-kh2a), read on {read_en}. A work of the US Government, in the public domain.", f"CDC, Centro Nacional de Estadísticas de Salud, VSRR Provisional Drug Overdose Death Counts (data.cdc.gov, xkb8-kh2a), leído el {read_es}. Obra del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Adults.", "Adultos.")}</b> {t("CDC, Behavioral Risk Factor Surveillance System, Prevalence Data (data.cdc.gov, dttw-5yxu). Puerto Rico's survey is carried out by the Puerto Rico Department of Health with CDC. Public domain.", "CDC, Sistema de Vigilancia de Factores de Riesgo del Comportamiento, Prevalence Data (data.cdc.gov, dttw-5yxu). La encuesta de Puerto Rico la realiza el Departamento de Salud de Puerto Rico con los CDC. Dominio público.")}</div>
    <div class="note"><b>{t("Students.", "Estudiantes.")}</b> {t("CDC, U.S. Chronic Disease Indicators (data.cdc.gov, hksd-2xuw), from the Youth Risk Behavior Survey. Public domain.", "CDC, U.S. Chronic Disease Indicators (data.cdc.gov, hksd-2xuw), de la Encuesta de Conductas de Riesgo en Jóvenes. Dominio público.")}</div>
    <div class="note"><b>{t("Residents.", "Residentes.")}</b> {t("US Census Bureau, Population Estimates Program, state totals. Public domain.", "Negociado del Censo de EE. UU., Programa de Estimados de Población, totales por estado. Dominio público.")}</div>
    <div class="note"><b>{t("Data file.", "Archivo de datos.")}</b> {t("data/substance_use.json (substance_use.py).", "data/substance_use.json (substance_use.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: Substance use, PR Data Observatory, data to {last_en}. Data: CDC, National Center for Health Statistics; CDC, BRFSS and YRBS.", f"Foundation for Puerto Rico, Área de conocimiento: Uso de sustancias, Observatorio de Datos de PR, datos hasta {last_es}. Datos: CDC, Centro Nacional de Estadísticas de Salud; CDC, BRFSS y YRBS.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/substance_use_page.js?v=1"></script>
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
