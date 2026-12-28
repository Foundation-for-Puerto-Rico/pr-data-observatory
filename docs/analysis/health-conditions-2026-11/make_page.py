"""Writes the Knowledge Area page "Health conditions" (site/health-conditions.html) and its Spanish (i18n_src/es/health_conditions.json).

  python docs/analysis/health-conditions-2026-11/make_page.py   read site/data/health_conditions.json (python health_conditions.py makes it); write the page
                                                                 and the Spanish of the page and of site/js/health_page.js. Then run python i18n.py.

The page follows the site's language rule (docs/i18n.md) and the pattern of the Reservoirs page: every string is written once, as an (English, Spanish)
pair. The figures are the script's (js/health_page.js reads the data file), so a new survey year needs no new page. HANDOFF decision 114, step 1: the share
of adults in Puerto Rico with each chronic condition, from CDC's BRFSS, for the island as a whole. Step 2 (2026-12-01) adds section 4, deaths from heart
disease and stroke by municipio (site/js/health_deaths.js reads data/heart_stroke_series.json, made by heart_stroke.py). Prepared with Claude (AI) for FPR.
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


JS = [
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    # the indicators
    ("High blood pressure", "Presión alta"), ("High cholesterol", "Colesterol alto"), ("Diabetes", "Diabetes"), ("Arthritis", "Artritis"), ("Depression", "Depresión"),
    ("Asthma (current)", "Asma (actual)"), ("COPD (chronic lung disease)", "EPOC (enfermedad pulmonar crónica)"), ("Coronary heart disease or angina", "Enfermedad coronaria o angina"),
    ("Heart attack (ever)", "Ataque al corazón (alguna vez)"), ("Stroke (ever)", "Derrame cerebral (alguna vez)"), ("Kidney disease", "Enfermedad de los riñones"),
    ("Fair or poor health (self-rated)", "Salud regular o mala (según la propia persona)"), ("Obesity", "Obesidad"), ("No exercise in the past month", "Sin ejercicio en el último mes"),
    ("Smokes now", "Fuma actualmente"),
    ("Adults who say a health professional has told them they have high blood pressure. Asked in odd years only.",
     "Adultos que dicen que un profesional de la salud les ha dicho que tienen la presión alta. Se pregunta solo en años impares."),
    ("Adults who have had their cholesterol checked and were told it was high. Asked in odd years only.",
     "Adultos que se han medido el colesterol y a quienes les dijeron que lo tenían alto. Se pregunta solo en años impares."),
    ("Adults who say a doctor has told them they have diabetes. Diabetes only during pregnancy and prediabetes are not counted.",
     "Adultos que dicen que un médico les ha dicho que tienen diabetes. No se cuentan la diabetes solo durante el embarazo ni la prediabetes."),
    ("Adults who say a health professional has told them they have some form of arthritis, rheumatoid arthritis, gout, lupus or fibromyalgia.",
     "Adultos que dicen que un profesional de la salud les ha dicho que tienen algún tipo de artritis, artritis reumatoide, gota, lupus o fibromialgia."),
    ("Adults who say a health professional has ever told them they have a form of depression.",
     "Adultos que dicen que un profesional de la salud les ha dicho alguna vez que tienen algún tipo de depresión."),
    ("Adults who were told they have asthma and say they still have it.", "Adultos a quienes les dijeron que tienen asma y que dicen que todavía la tienen."),
    ("Adults who say a health professional has told them they have COPD (chronic obstructive pulmonary disease), emphysema or chronic bronchitis.",
     "Adultos que dicen que un profesional de la salud les ha dicho que tienen EPOC (enfermedad pulmonar obstructiva crónica), enfisema o bronquitis crónica."),
    ("Adults who say a health professional has told them they had angina or coronary heart disease.",
     "Adultos que dicen que un profesional de la salud les ha dicho que tuvieron angina o enfermedad coronaria."),
    ("Adults who say a health professional has told them they had a heart attack.", "Adultos que dicen que un profesional de la salud les ha dicho que tuvieron un ataque al corazón."),
    ("Adults who say a health professional has told them they had a stroke.", "Adultos que dicen que un profesional de la salud les ha dicho que tuvieron un derrame cerebral."),
    ("Adults who say a health professional has told them they have kidney disease, not counting kidney stones, bladder infection or incontinence.",
     "Adultos que dicen que un profesional de la salud les ha dicho que tienen una enfermedad de los riñones, sin contar piedras en los riñones, infección de la vejiga ni incontinencia."),
    ("Adults who rate their own general health as fair or poor, the two lowest of five answers.",
     "Adultos que califican su propia salud general como regular o mala, las dos respuestas más bajas de cinco."),
    ("Adults whose body mass index, from the height and weight they report, is 30 or more.",
     "Adultos cuyo índice de masa corporal, según la estatura y el peso que informan, es de 30 o más."),
    ("Adults who say they did no physical activity or exercise outside their job in the past month.",
     "Adultos que dicen que no hicieron actividad física ni ejercicio fuera de su trabajo en el último mes."),
    ("Adults who have smoked at least 100 cigarettes in their life and smoke now, every day or some days.",
     "Adultos que han fumado al menos 100 cigarrillos en su vida y fuman ahora, todos los días o algunos días."),
    # groups
    ("Chronic conditions", "Condiciones crónicas"), ("General health", "Salud general"), ("Risk factors", "Factores de riesgo"),
    ("By sex", "Por sexo"), ("By age", "Por edad"), ("By household income a year", "Por ingreso anual del hogar"), ("By education", "Por educación"),
    ("Less than high school", "Menos de escuela superior"), ("High school or equivalent", "Escuela superior o equivalente"), ("Some college or technical school", "Algo de universidad o escuela técnica"),
    ("College graduate", "Graduado de universidad"), ("Women", "Mujeres"), ("Men", "Hombres"), ("65 or older", "65 años o más"), ("Less than $15,000", "Menos de $15,000"),
    ("Too few answers to report", "Muy pocas respuestas para informar"),
    # the table and the chart
    ("{a} to {b}", "{a} a {b}"),
    # out of every 100 adults (js/core/units.js; decision 124, step 1)
    ("of 100", "de 100"), ("{who}: {n} of every 100 adults", "{who}: {n} de cada 100 adultos"),
    ("{name}, {y}: out of every 100 adults", "{name}, {y}: de cada 100 adultos"),
    ("Each figure stands for 1 in 100 adults (rounded to whole numbers).", "Cada figura representa a 1 de cada 100 adultos (redondeado a números enteros)."),
    ("As surveyed in {y}: {v} of every 100 adults in Puerto Rico.", "Según la encuesta de {y}: {v} de cada 100 adultos en Puerto Rico."),
    ("As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state. A difference of {p} percentage points: {p} more adults of every 100 in Puerto Rico.",
     "Según la encuesta de {y}: {v} de cada 100 adultos en Puerto Rico y {u} en la mediana de los estados de EE. UU. Una diferencia de {p} puntos porcentuales: {p} adultos más de cada 100 en Puerto Rico."),
    ("As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state. A difference of {p} percentage points: {p} fewer adults of every 100 in Puerto Rico.",
     "Según la encuesta de {y}: {v} de cada 100 adultos en Puerto Rico y {u} en la mediana de los estados de EE. UU. Una diferencia de {p} puntos porcentuales: {p} adultos menos de cada 100 en Puerto Rico."),
    ("As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state, the same share.",
     "Según la encuesta de {y}: {v} de cada 100 adultos en Puerto Rico y {u} en la mediana de los estados de EE. UU., el mismo porcentaje."),
    ("In {y}, {a}% of adults in Puerto Rico said they have high blood pressure and {b}% diabetes. {c}% rate their own health as fair or poor; in the median US state, {d}% do.",
     "En {y}, el {a}% de los adultos en Puerto Rico dijo tener la presión alta y el {b}%, diabetes. El {c}% califica su propia salud como regular o mala; en la mediana de los estados de EE. UU., el {d}%."),
    ("Share of adults with each condition, Puerto Rico and the median US state, latest year", "Porcentaje de adultos con cada condición, Puerto Rico y la mediana de los estados de EE. UU., año más reciente"),
    ("Condition or risk factor", "Condición o factor de riesgo"), ("Puerto Rico, age-adjusted", "Puerto Rico, ajustado por edad"), ("Puerto Rico (and its range)", "Puerto Rico (y su rango)"),
    ("Chart", "Gráfica"), ("Median US state", "Mediana de los estados de EE. UU."), ("Difference (points)", "Diferencia (puntos)"), ("Year", "Año"), ("Puerto Rico", "Puerto Rico"),
    ("Range the true share is likely in (95% confidence interval)", "Rango donde probablemente está el porcentaje real (intervalo de confianza de 95%)"),
    ("{name}: share of adults, {a} to {b}", "{name}: porcentaje de adultos, {a} a {b}"),
    ("{name}: share of adults in Puerto Rico and in the median US state by year", "{name}: porcentaje de adultos en Puerto Rico y en la mediana de los estados de EE. UU. por año"),
    ("Median US state, {y}: {v}%", "Mediana de los estados de EE. UU., {y}: {v}%"), ("Puerto Rico, {y}: {v}%", "Puerto Rico, {y}: {v}%"),
    ("Age-adjusted, {y1}: Puerto Rico {v}%, the median US state {u}%. In {y0}, Puerto Rico had {v0}%.",
     "Ajustado por edad, {y1}: Puerto Rico {v}%, la mediana de los estados de EE. UU. {u}%. En {y0}, Puerto Rico tenía {v0}%."),
    ("In {y1}: {v}% of adults in Puerto Rico (likely between {lo}% and {hi}%), against {u}% in the median US state. In {y0}, Puerto Rico had {v0}%.",
     "En {y1}: el {v}% de los adultos en Puerto Rico (probablemente entre {lo}% y {hi}%), frente al {u}% en la mediana de los estados de EE. UU. En {y0}, Puerto Rico tenía {v0}%."),
    ("{name}: the figures of the chart", "{name}: las cifras de la gráfica"), ("Range (95%)", "Rango (95%)"),
    ("Median US state, age-adjusted", "Mediana de los estados de EE. UU., ajustado por edad"), ("People who gave this answer", "Personas que dieron esta respuesta"),
    ("{name}: share of adults in each group, {y}", "{name}: porcentaje de adultos en cada grupo, {y}"),
    # section 4: deaths from heart disease and stroke by municipio (js/health_deaths.js)
    ("Heart disease", "Enfermedades del corazón"), ("Stroke", "Derrame cerebral"), ("Everyone", "Todos"),
    ("adults", "adultos"), ("men", "hombres"), ("women", "mujeres"), ("heart disease", "enfermedades del corazón"), ("stroke", "derrame cerebral"),
    ("Cause of death", "Causa de muerte"), ("Who", "Quiénes"), ("Three years", "Tres años"),
    ("Map of the 78 municipios shaded by deaths from {cause} per 100,000 {who} aged 35 and over, {w}",
     "Mapa de los 78 municipios coloreados según las muertes por {cause} por cada 100,000 {who} de 35 años o más, {w}"),
    ("{name}: no rate", "{name}: sin tasa"), ("{name}: {v} per 100,000", "{name}: {v} por cada 100,000"),
    ("under {a}", "menos de {a}"), ("{a} to under {b}", "de {a} a menos de {b}"), ("{a} or more", "{a} o más"),
    ("Deaths per 100,000 a year", "Muertes por cada 100,000 al año"),
    ("In {w}, {v} of every 100,000 {who} aged 35 and over in Puerto Rico died of {cause} each year, with the effect of age taken out. In the United States, {u}. Among the municipios the rate goes from {lo} ({lon}) to {hi} ({hin}).",
     "En {w}, {v} de cada 100,000 {who} de 35 años o más en Puerto Rico murieron de {cause} cada año, sin el efecto de la edad. En Estados Unidos, {u}. Entre los municipios la tasa va de {lo} ({lon}) a {hi} ({hin})."),
    ("In {w0}, Puerto Rico's rate was {v0}.", "En {w0}, la tasa de Puerto Rico fue {v0}."),
    ("Deaths per 100,000 a year, {w}: select a heading to sort", "Muertes por cada 100,000 al año, {w}: seleccione un encabezado para ordenar"),
    ("Municipio", "Municipio"), ("Change", "Cambio"), ("Puerto Rico (not smoothed)", "Puerto Rico (sin suavizar)"),
    # section 5: deaths by cause by municipio, 2017-2021 (js/health_causes.js)
    ("cancer", "cáncer"), ("diabetes", "diabetes"), ("Alzheimer's", "la enfermedad de Alzheimer"), ("chronic lower respiratory diseases", "enfermedades crónicas de las vías respiratorias inferiores"),
    ("kidney disease", "enfermedades de los riñones"), ("all causes", "todas las causas"),
    ("All causes", "Todas las causas"), ("Cancer", "Cáncer"), ("Alzheimer's disease", "Enfermedad de Alzheimer"),
    ("Chronic lower respiratory diseases", "Enfermedades crónicas de las vías respiratorias inferiores"),
    ("Puerto Rico, {w}: deaths by cause", "Puerto Rico, {w}: muertes por causa"), ("Deaths in five years", "Muertes en cinco años"), ("Of every 100 deaths", "De cada 100 muertes"),
    ("Per 100,000 a year, age-adjusted", "Por cada 100,000 al año, ajustada por edad"),
    ("Map of the 78 municipios shaded by deaths from {cause} per 100,000 residents a year, age-adjusted, {w}",
     "Mapa de los 78 municipios coloreados según las muertes por {cause} por cada 100,000 residentes al año, ajustadas por edad, {w}"),
    ("{name}: fewer than {n} deaths, no rate", "{name}: menos de {n} muertes, sin tasa"), ("{name}: {v} per 100,000 ({d} deaths)", "{name}: {v} por cada 100,000 ({d} muertes)"),
    ("fewer than {n} deaths: no rate", "menos de {n} muertes: sin tasa"), ("fewer than {n}", "menos de {n}"),
    ("In {w}, {d} residents of Puerto Rico died: {v} a year for every 100,000, with the effect of age taken out.",
     "En {w} murieron {d} residentes de Puerto Rico: {v} al año por cada 100,000, sin el efecto de la edad."),
    ("In {w}, {d} residents of Puerto Rico died of {cause}, {s} of every 100 deaths: {v} a year for every 100,000, with the effect of age taken out.",
     "En {w}, {d} residentes de Puerto Rico murieron de {cause}, {s} de cada 100 muertes: {v} al año por cada 100,000, sin el efecto de la edad."),
    ("Among the municipios with a rate, it goes from {lo} ({lon}) to {hi} ({hin}).", "Entre los municipios con tasa, va de {lo} ({lon}) a {hi} ({hin})."),
    ("{cause}, {w}: select a heading to sort", "{cause}, {w}: seleccione un encabezado para ordenar"),
    # section 6: cancer by type (js/health_cancer.js)
    ("All cancers", "Todos los cánceres"), ("Prostate", "Próstata"), ("Breast", "Mama"), ("Colon and rectum", "Colon y recto"), ("Lung and bronchus", "Pulmón y bronquios"), ("Uterus", "Útero"), ("Thyroid", "Tiroides"), ("Non-Hodgkin lymphoma", "Linfoma no Hodgkin"), ("Bladder", "Vejiga"), ("Kidney and renal pelvis", "Riñón y pelvis renal"), ("Mouth and throat", "Boca y garganta"), ("Liver and bile duct", "Hígado y vías biliares"), ("Pancreas", "Páncreas"), ("Stomach", "Estómago"), ("Leukemia", "Leucemia"), ("Cervix", "Cuello uterino"), ("Ovary", "Ovario"), ("Brain and nervous system", "Cerebro y sistema nervioso"), ("Melanoma of the skin", "Melanoma de la piel"), ("Esophagus", "Esófago"),
    ("(men)", "(hombres)"), ("(women)", "(mujeres)"), ("Show", "Mostrar"), ("New cases, {w}", "Casos nuevos, {w}"), ("Deaths, {w}", "Muertes, {w}"),
    ("rising", "en aumento"), ("falling", "en descenso"), ("stable", "estable"),
    ("In {w}, {n} new cases of cancer a year were found in Puerto Rico: {v} for every 100,000 residents, with the effect of age taken out. In the United States, {u}.",
     "En {w} se encontraron {n} casos nuevos de cáncer al año en Puerto Rico: {v} por cada 100,000 residentes, sin el efecto de la edad. En Estados Unidos, {u}."),
    ("In {w}, {n} residents of Puerto Rico a year died of cancer: {v} for every 100,000, with the effect of age taken out. In the United States, {u}.",
     "En {w}, {n} residentes de Puerto Rico al año murieron de cáncer: {v} por cada 100,000, sin el efecto de la edad. En Estados Unidos, {u}."),
    ("New cases of cancer by type, Puerto Rico and the United States", "Casos nuevos de cáncer por tipo, Puerto Rico y Estados Unidos"),
    ("Deaths from cancer by type, Puerto Rico and the United States", "Muertes por cáncer por tipo, Puerto Rico y Estados Unidos"),
    ("Type of cancer", "Tipo de cáncer"), ("Puerto Rico, per 100,000 (and its range)", "Puerto Rico, por cada 100,000 (y su rango)"), ("United States", "Estados Unidos"),
    ("Cases a year", "Casos al año"), ("Deaths a year", "Muertes al año"), ("Recent trend", "Tendencia reciente"), ("Too few to report", "Muy pocos para informar"),
]
for en, es in JS:
    t(en, es)


def build():
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    D = json.loads((ROOT / "site" / "data" / "health_conditions.json").read_text(encoding="utf-8"))
    y0, y1 = D["notes"]["years"]
    n = len(D["indicators"])
    heat = (ROOT / "site" / "urban-heat.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", heat).group(1)   # noqa: E731
    I18N_V = 71   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", heat).group(1).split(",")) | {"info", "school", "favorite", "monitor_heart", "show_chart", "groups", "open_in_new", "account_tree", "dark_mode", "explore", "grid_view", "light_mode", "menu_book", "table_view"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Health conditions", "Área de conocimiento · Condiciones de salud")}</title>
<meta name="description" content="{t("The share of adults in Puerto Rico with diabetes, high blood pressure, asthma, heart disease and other chronic conditions, every year since 2011, by age, sex, income and education, beside the median US state, from CDC's health survey.", "El porcentaje de adultos en Puerto Rico con diabetes, presión alta, asma, enfermedades del corazón y otras condiciones crónicas, cada año desde 2011, por edad, sexo, ingreso y educación, junto a la mediana de los estados de EE. UU., según la encuesta de salud de los CDC.")}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/urban_heat.css?v={ver("css/urban_heat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v=4">
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="healthconditions"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand"><b>{t("Knowledge Area · Health conditions", "Área de conocimiento · Condiciones de salud")}</b><span>{t("How many adults in Puerto Rico live with each chronic condition", "Cuántos adultos en Puerto Rico viven con cada condición crónica")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="healthconditions"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#now">{t("Now", "Ahora")}</a><a href="#all">{t("All conditions", "Todas las condiciones")}</a><a href="#trend">{t("Over time", "En el tiempo")}</a><a href="#who">{t("Who", "Quiénes")}</a><a href="#deaths">{t("Deaths", "Muertes")}</a><a href="#causes">{t("Causes of death", "Causas de muerte")}</a><a href="#cancer">{t("Cancer", "Cáncer")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Health", "Área de conocimiento · Salud")}</div>
    <h1>{t("Health conditions in Puerto Rico: how many adults live with each one", "Condiciones de salud en Puerto Rico: cuántos adultos viven con cada una")}</h1>
    <p class="lede">{t(f"The share of adults in Puerto Rico who report each of {n} chronic conditions and risk factors, every year from {y0} to {y1}, beside the median US state. The figures come from the federal health survey that Puerto Rico's Department of Health carries out with the Centers for Disease Control and Prevention (CDC).", f"El porcentaje de adultos en Puerto Rico que informa cada una de {n} condiciones crónicas y factores de riesgo, cada año de {y0} a {y1}, junto a la mediana de los estados de EE. UU. Las cifras vienen de la encuesta federal de salud que el Departamento de Salud de Puerto Rico realiza con los Centros para el Control y la Prevención de Enfermedades (CDC).")}</p>
    <p class="pm-p" id="hcNow" data-t="skip" aria-live="polite"></p>
    <div class="note caution"><b>{t("Read with care.", "Lea con cuidado.")}</b> {t("The survey's figures, in sections 1 to 3, are for Puerto Rico as a whole. No open source gives them for each municipio, and the observatory does not estimate them. They come from a telephone survey of adults, so each share has a range the true figure is likely in, and they count what a doctor has told the person: illness nobody has diagnosed is not in them.", "Las cifras de la encuesta, en las secciones 1 a 3, son de Puerto Rico en conjunto. Ninguna fuente abierta las da para cada municipio, y el observatorio no las estima. Vienen de una encuesta telefónica a adultos, así que cada cifra tiene un rango donde probablemente está la cifra real, y cuentan lo que un médico le ha dicho a la persona: la enfermedad que nadie ha diagnosticado no está en ellas.")}</div>
  </section>

  <section class="block" id="all">
    <h2><span class="ms-icon" aria-hidden="true">monitor_heart</span>{t("1 · All conditions, side by side", "1 · Todas las condiciones, lado a lado")}</h2>
    <p class="pm-p">{t("The share of adults with each condition in its latest year. The bar is Puerto Rico; the vertical mark is the median US state. Select a condition to see it over time and by group below.", "El porcentaje de adultos con cada condición en su año más reciente. La barra es Puerto Rico; la marca vertical es la mediana de los estados de EE. UU. Seleccione una condición para verla en el tiempo y por grupo abajo.")}</p>
    <div class="pm-controls"><label>{t("Figures", "Cifras")} <select id="hcBasis"><option value="crude">{t("As surveyed", "Como en la encuesta")}</option><option value="adj">{t("Age-adjusted (to compare with the states)", "Ajustadas por edad (para comparar con los estados)")}</option></select></label></div>
    <div class="card pm-tablebox" id="hcAll" data-t="skip"></div>
    <p class="hc-key" id="hcAllKey" data-t="skip"></p>
    <p class="pm-small">{t("Puerto Rico's adults are older than those of most states, and most chronic conditions grow with age. The age-adjusted figures show what each share would be if Puerto Rico and the states had the same ages.", "Los adultos de Puerto Rico son mayores que los de la mayoría de los estados, y casi todas las condiciones crónicas aumentan con la edad. Las cifras ajustadas por edad muestran cuál sería cada porcentaje si Puerto Rico y los estados tuvieran las mismas edades.")}</p>
  </section>

  <section class="block" id="trend">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("2 · One condition over time", "2 · Una condición en el tiempo")}</h2>
    <div class="pm-controls"><label>{t("Condition", "Condición")} <select id="hcSel"></select></label></div>
    <div class="card pm-chart hc-units" id="hcUnits" data-t="skip"></div>
    <div class="card pm-chart" id="hcTrend" data-t="skip"></div>
    <p class="pm-p" id="hcRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures as a table", "Ver las cifras en una tabla")}</summary><div class="card pm-tablebox" id="hcTrendTable" data-t="skip"></div></details>
  </section>

  <section class="block" id="who">
    <h2><span class="ms-icon" aria-hidden="true">groups</span>{t("3 · Who is affected", "3 · A quiénes afecta")}</h2>
    <p class="pm-p" id="hcWhoTitle" data-t="skip"></p>
    <div class="hc-whos" id="hcWho" data-t="skip"></div>
    <p class="pm-small">{t("A group with too few answers has no figure. The ranges are wider here than for Puerto Rico as a whole, because each group has fewer people in the survey. When the ranges of two groups overlap, the difference between them may be chance.", "Un grupo con muy pocas respuestas no tiene cifra. Los rangos son más anchos aquí que para Puerto Rico en conjunto, porque cada grupo tiene menos personas en la encuesta. Cuando los rangos de dos grupos se solapan, la diferencia entre ellos puede deberse al azar.")}</p>
  </section>

  <section class="block" id="deaths">
    <h2><span class="ms-icon" aria-hidden="true">favorite</span>{t("4 · Deaths from heart disease and stroke, by municipio", "4 · Muertes por enfermedades del corazón y derrame cerebral, por municipio")}</h2>
    <p class="pm-p">{t("For deaths, CDC publishes a figure for each of the 78 municipios: the deaths from heart disease and from stroke each year for every 100,000 residents aged 35 and over, age-adjusted and averaged over three years.", "Para las muertes, los CDC publican una cifra para cada uno de los 78 municipios: las muertes por enfermedades del corazón y por derrame cerebral cada año por cada 100,000 residentes de 35 años o más, ajustadas por edad y promediadas en tres años.")}</p>
    <div class="pm-controls" id="hdControls" data-t="skip"></div>
    <p class="pm-p" id="hdRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="hdMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="hdLegend" data-t="skip"></p>
    <p class="pm-small">{t("A color stands for the same rate in every three-year period, so the map can be compared across them. Point at or tap a municipio for its rate. On a phone, slide the map sideways.", "Un color representa la misma tasa en cada período de tres años, así que el mapa se puede comparar entre ellos. Apunte o toque un municipio para ver su tasa. En un teléfono, deslice el mapa hacia los lados.")}</p>
    <p class="pm-small"><a id="hdOpen" href="index.html#e=hd_deaths.f">{t("Open it on the main map", "Abrirlo en el mapa principal")}</a></p>
    <details class="hc-more"><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="hdTable" data-t="skip"></div></details>
    <div class="note caution"><b>{t("How to read the rates.", "Cómo leer las tasas.")}</b> {t("The rate of a municipio is spatially smoothed by CDC: it borrows from the neighbouring municipios, which steadies the places with few deaths and makes neighbours look more alike. The figures count the underlying cause of death written on the death certificate, so a death certified with another cause, such as diabetes, is not counted here. The three-year periods overlap: compare periods three years apart.", "La tasa de un municipio está suavizada espacialmente por los CDC: toma información de los municipios vecinos, lo que estabiliza los lugares con pocas muertes y hace que los vecinos se parezcan más. Las cifras cuentan la causa básica de muerte escrita en el certificado de defunción, así que una muerte certificada con otra causa, como la diabetes, no se cuenta aquí. Los períodos de tres años se solapan: compare períodos separados por tres años.")}</div>
  </section>

  <section class="block" id="causes">
    <h2><span class="ms-icon" aria-hidden="true">table_view</span>{t("5 · What people die of, by municipio", "5 · De qué muere la gente, por municipio")}</h2>
    <p class="pm-p">{t("The residents of each municipio who died in the five years 2017 to 2021, by the cause on the death certificate, counted from the Registro Demográfico's file of registered deaths. The rate takes out the effect of age, so municipios with older and younger residents can be compared.", "Los residentes de cada municipio que murieron en los cinco años de 2017 a 2021, según la causa en el certificado de defunción, contados a partir del archivo de defunciones registradas del Registro Demográfico. La tasa quita el efecto de la edad, así que se pueden comparar municipios con residentes más viejos y más jóvenes.")}</p>
    <div class="card pm-tablebox" id="dcIsland" data-t="skip"></div>
    <div class="pm-controls" id="dcControls" data-t="skip"></div>
    <p class="pm-p" id="dcRead" data-t="skip" aria-live="polite"></p>
    <div class="card hd-map" id="dcMap" data-t="skip"></div>
    <p class="hc-key hd-legend" id="dcLegend" data-t="skip"></p>
    <p class="pm-small"><a id="dcOpen" href="index.html#e=deaths_diabetes_rate.f">{t("Open it on the main map", "Abrirlo en el mapa principal")}</a></p>
    <details class="hc-more"><summary>{t("See the 78 municipios as a table", "Ver los 78 municipios en una tabla")}</summary><div class="card pm-tablebox" id="dcTable" data-t="skip"></div></details>
    <div class="note caution"><b>{t("How to read the causes.", "Cómo leer las causas.")}</b> {t("Each death is counted under one cause, the underlying cause of death on the certificate. In Puerto Rico diabetes is written as the underlying cause of about one death in ten, which lowers the counts of the causes it leads to, such as heart disease. These rates are not smoothed: in a small municipio a few deaths more or less move the rate, even over five years. The five years include 2017, the year of Hurricane María, and 2020 and 2021, the years of COVID-19.", "Cada muerte se cuenta bajo una sola causa, la causa básica de muerte en el certificado. En Puerto Rico la diabetes aparece como causa básica de cerca de una de cada diez muertes, lo que reduce los conteos de las causas a las que lleva, como las enfermedades del corazón. Estas tasas no están suavizadas: en un municipio pequeño, unas pocas muertes de más o de menos mueven la tasa, aun en cinco años. Los cinco años incluyen 2017, el año del huracán María, y 2020 y 2021, los años del COVID-19.")}</div>
    <div class="note"><b>{t("Small numbers.", "Números pequeños.")}</b> {t("The file of deaths has one row for each person. The observatory reads it and publishes counts only: no count under 10, and no rate that rests on fewer than 20 deaths. When one municipio alone is under 10 for a cause, a second one is withheld too, so that Puerto Rico's total does not give the small count away.", "El archivo de defunciones tiene una fila por cada persona. El observatorio lo lee y publica solo conteos: ningún conteo menor de 10, y ninguna tasa que se base en menos de 20 muertes. Cuando un solo municipio está por debajo de 10 en una causa, se retiene también un segundo, para que el total de Puerto Rico no revele el conteo pequeño.")}</div>
  </section>

  <section class="block" id="cancer">
    <h2><span class="ms-icon" aria-hidden="true">monitor_heart</span>{t("6 · Cancer by type", "6 · Cáncer por tipo")}</h2>
    <p class="pm-p">{t("The new cases of each type of cancer found in a year and the deaths from it, for every 100,000 residents of Puerto Rico, beside the United States. Five-year averages, age-adjusted, from the National Cancer Institute's State Cancer Profiles. The bar is Puerto Rico; the vertical mark is the United States.", "Los casos nuevos de cada tipo de cáncer que se encuentran en un año y las muertes por ese cáncer, por cada 100,000 residentes de Puerto Rico, junto a Estados Unidos. Promedios de cinco años, ajustados por edad, de los Perfiles Estatales de Cáncer del Instituto Nacional del Cáncer. La barra es Puerto Rico; la marca vertical es Estados Unidos.")}</p>
    <div class="pm-controls" id="caControls" data-t="skip"></div>
    <p class="pm-p" id="caRead" data-t="skip" aria-live="polite"></p>
    <div class="card pm-tablebox" id="caTable" data-t="skip"></div>
    <p class="hc-key" id="caKey" data-t="skip"></p>
    <div class="note caution"><b>{t("How to read the cancer figures.", "Cómo leer las cifras de cáncer.")}</b> {t("These figures are for Puerto Rico as a whole: the source gives none for a municipio. A new case is counted when the cancer is found, so a type that is looked for more, with screening tests, shows more cases. The United States figures do not include Puerto Rico. The trend is the source's reading of the last five years of its series.", "Estas cifras son de Puerto Rico en conjunto: la fuente no da ninguna por municipio. Un caso nuevo se cuenta cuando el cáncer se encuentra, así que un tipo que se busca más, con pruebas de detección, muestra más casos. Las cifras de Estados Unidos no incluyen a Puerto Rico. La tendencia es la lectura que hace la fuente de los últimos cinco años de su serie.")}</div>
    <p class="pm-small">{t("For figures by municipio and more detail, see the Puerto Rico Central Cancer Registry, which collects the cases.", "Para cifras por municipio y más detalle, vea el Registro Central de Cáncer de Puerto Rico, que recoge los casos.")}</p>
    <p class="pm-small"><a href="https://rcpr.org/" rel="noopener">rcpr.org</a></p>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("The survey.", "La encuesta.")}</b> {t("The Behavioral Risk Factor Surveillance System (BRFSS) asks adults aged 18 and over, by telephone, about their health. Each state and territory runs its own every year with CDC; in Puerto Rico the Department of Health does. People living in institutions, such as nursing homes, are not surveyed.", "El Sistema de Vigilancia de Factores de Riesgo del Comportamiento (BRFSS) pregunta por teléfono a adultos de 18 años o más sobre su salud. Cada estado y territorio realiza la suya cada año con los CDC; en Puerto Rico la hace el Departamento de Salud. No se encuesta a las personas que viven en instituciones, como hogares de ancianos.")}</div>
    <div class="note"><b>{t("The share and its range.", "El porcentaje y su rango.")}</b> {t("Each figure is the share of adults who gave the answer, weighted by CDC to represent all adults. The range is CDC's 95% confidence interval: the survey reaches a few thousand people, so the true share is likely inside it. A change from one year to the next that stays inside the range may be chance.", "Cada cifra es el porcentaje de adultos que dio la respuesta, ponderada por los CDC para representar a todos los adultos. El rango es el intervalo de confianza de 95% de los CDC: la encuesta llega a unos miles de personas, así que el porcentaje real probablemente está dentro de él. Un cambio de un año al siguiente que se queda dentro del rango puede ser casualidad.")}</div>
    <div class="note"><b>{t("The median US state.", "La mediana de los estados de EE. UU.")}</b> {t("Half of the 50 states and the District of Columbia have a higher share and half a lower one. For the figures as surveyed it is CDC's own median; for the age-adjusted figures the observatory takes the median of CDC's state values. Age-adjusted figures use the 2000 US standard population.", "La mitad de los 50 estados y el Distrito de Columbia tiene un porcentaje más alto y la otra mitad uno más bajo. Para las cifras como en la encuesta es la mediana de los propios CDC; para las ajustadas por edad, el observatorio toma la mediana de los valores estatales de los CDC. Las cifras ajustadas por edad usan la población estándar de EE. UU. del año 2000.")}</div>
    <div class="note"><b>{t("The death rates.", "Las tasas de muertes.")}</b> {t("Section 4 uses CDC's Interactive Atlas of Heart Disease and Stroke: deaths of residents by the underlying cause on the death certificate (heart disease, ICD-10 codes I00 to I09, I11, I13 and I20 to I51; stroke, I60 to I69), from the National Vital Statistics System. Each rate is for adults aged 35 and over, averaged over three years and age-adjusted to the 2000 US standard population. Municipio rates are smoothed with a Local Empirical Bayes method; Puerto Rico's and the United States' are not. CDC publishes no period ending in 2022.", "La sección 4 usa el Atlas Interactivo de Enfermedades del Corazón y Derrame Cerebral de los CDC: muertes de residentes según la causa básica en el certificado de defunción (enfermedades del corazón, códigos CIE-10 I00 a I09, I11, I13 e I20 a I51; derrame cerebral, I60 a I69), del Sistema Nacional de Estadísticas Vitales. Cada tasa es de adultos de 35 años o más, promediada en tres años y ajustada por edad a la población estándar de EE. UU. del año 2000. Las tasas de los municipios se suavizan con un método bayesiano empírico local; las de Puerto Rico y Estados Unidos no. Los CDC no publican un período que termine en 2022.")}</div>
    <div class="note"><b>{t("The deaths by cause.", "Las muertes por causa.")}</b> {t("Section 5 counts the deaths of residents in 2017 to 2021 from the Registro Demográfico's file of registered deaths, published by the Instituto de Estadísticas de Puerto Rico, by the cause groups of the National Center for Health Statistics' list of leading causes (ICD-10). The rate divides the deaths of each five-year age group by the Census Bureau's population of that group over the same years and weights it by the 2000 US standard population. The Registro Demográfico calls the file preliminary; 2022 is not used, because the public file ends in November 2022. As a check, the heart disease rate of ages 35 and over computed this way for Puerto Rico is 203.2 per 100,000, against 205.2 in CDC's data of section 4 for the same years.", "La sección 5 cuenta las muertes de residentes de 2017 a 2021 a partir del archivo de defunciones registradas del Registro Demográfico, publicado por el Instituto de Estadísticas de Puerto Rico, según los grupos de causas de la lista de causas principales del Centro Nacional de Estadísticas de Salud (CIE-10). La tasa divide las muertes de cada grupo de edad de cinco años entre la población de ese grupo según el Negociado del Censo en los mismos años y la pondera con la población estándar de EE. UU. del año 2000. El Registro Demográfico llama preliminar al archivo; no se usa 2022, porque el archivo público termina en noviembre de 2022. Como comprobación, la tasa de enfermedades del corazón en personas de 35 años o más, calculada así para Puerto Rico es 203.2 por cada 100,000, frente a 205.2 en los datos de los CDC de la sección 4 para los mismos años.")}</div>
    <div class="note"><b>{t("The cancer figures.", "Las cifras de cáncer.")}</b> {t("Section 6 uses State Cancer Profiles, of the National Cancer Institute and CDC. New cases come from the Puerto Rico Central Cancer Registry through CDC's National Program of Cancer Registries; deaths come from the National Vital Statistics System. Rates are five-year averages, age-adjusted to the 2000 US standard population, with a 95% confidence interval. The source asks that the data be used for statistical reporting only, with no attempt to identify a person.", "La sección 6 usa los Perfiles Estatales de Cáncer, del Instituto Nacional del Cáncer y los CDC. Los casos nuevos vienen del Registro Central de Cáncer de Puerto Rico mediante el Programa Nacional de Registros de Cáncer de los CDC; las muertes vienen del Sistema Nacional de Estadísticas Vitales. Las tasas son promedios de cinco años, ajustadas por edad a la población estándar de EE. UU. del año 2000, con un intervalo de confianza de 95%. La fuente pide que los datos se usen solo para informes estadísticos, sin intentar identificar a ninguna persona.")}</div>
    <div class="note"><b>{t("What the figures leave out.", "Lo que las cifras no cubren.")}</b> {t("The survey gives no figure for a municipio or a region: the survey's public data has none, and spreading the island's figures over municipios would draw a pattern nobody measured. The survey does not count undiagnosed illness or children, and does not say how severe a condition is.", "La encuesta no da cifras para un municipio ni una región: los datos públicos de la encuesta no las tienen, y repartir las cifras de la isla entre los municipios dibujaría un patrón que nadie midió. La encuesta no cuenta la enfermedad sin diagnosticar ni a los menores, y no dice qué tan grave es una condición.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Centers for Disease Control and Prevention (CDC).", "Centros para el Control y la Prevención de Enfermedades (CDC).")}</b> {t("Behavioral Risk Factor Surveillance System: Prevalence Data and Age-Adjusted Prevalence Data, 2011 to present (data.cdc.gov). US Government work, public domain. Puerto Rico's survey is carried out by the Puerto Rico Department of Health.", "Sistema de Vigilancia de Factores de Riesgo del Comportamiento: datos de prevalencia y de prevalencia ajustada por edad, de 2011 al presente (data.cdc.gov). Obra del Gobierno de EE. UU., dominio público. La encuesta de Puerto Rico la realiza el Departamento de Salud de Puerto Rico.")}</div>
    <div class="note"><b>{t("CDC, Interactive Atlas of Heart Disease and Stroke.", "CDC, Atlas Interactivo de Enfermedades del Corazón y Derrame Cerebral.")}</b> {t("Heart Disease Mortality and Stroke Mortality Data Among US Adults (35+) by State/Territory and County, 3-year averages (data.cdc.gov), for section 4. US Government work. Deaths from the National Vital Statistics System.", "Datos de mortalidad por enfermedades del corazón y por derrame cerebral en adultos de EE. UU. (35 años o más) por estado, territorio y condado, promedios de 3 años (data.cdc.gov), para la sección 4. Obra del Gobierno de EE. UU. Muertes del Sistema Nacional de Estadísticas Vitales.")}</div>
    <div class="note"><b>{t("Registro Demográfico de Puerto Rico.", "Registro Demográfico de Puerto Rico.")}</b> {t("Defunciones registradas, published by the Instituto de Estadísticas de Puerto Rico (datos.estadisticas.pr), license CC BY, for section 5; counted by the observatory, with the US Census Bureau's population estimates by age.", "Defunciones registradas, publicadas por el Instituto de Estadísticas de Puerto Rico (datos.estadisticas.pr), licencia CC BY, para la sección 5; contadas por el observatorio, con los estimados de población por edad del Negociado del Censo de EE. UU.")}</div>
    <div class="note"><b>{t("National Cancer Institute and CDC, State Cancer Profiles.", "Instituto Nacional del Cáncer y CDC, Perfiles Estatales de Cáncer.")}</b> {t("Incidence and death rate tables (statecancerprofiles.cancer.gov), for section 6. US Government work, for statistical use. Cases from the Puerto Rico Central Cancer Registry through CDC's National Program of Cancer Registries.", "Tablas de tasas de incidencia y de muertes (statecancerprofiles.cancer.gov), para la sección 6. Obra del Gobierno de EE. UU., para uso estadístico. Casos del Registro Central de Cáncer de Puerto Rico mediante el Programa Nacional de Registros de Cáncer de los CDC.")}</div>
    <div class="note"><b>{t("Data and method.", "Datos y método.")}</b> {t("The data files are data/health_conditions.json, data/heart_stroke_series.json, data/deaths_cause_series.json and data/cancer_types.json. The methods are in docs/health-conditions.md, docs/heart-stroke-deaths.md, docs/deaths-by-cause.md and docs/cancer-by-type.md of the project repository.", "Los archivos de datos son data/health_conditions.json, data/heart_stroke_series.json, data/deaths_cause_series.json y data/cancer_types.json. Los métodos están en docs/health-conditions.md, docs/heart-stroke-deaths.md, docs/deaths-by-cause.md y docs/cancer-by-type.md del repositorio del proyecto.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: Health conditions in Puerto Rico, PR Data Observatory, Snapshot 2026-12 (draft). Data: CDC; Registro Demográfico de Puerto Rico; National Cancer Institute; US Census Bureau.", "Foundation for Puerto Rico, Área de conocimiento: Condiciones de salud en Puerto Rico, Observatorio de Datos de PR, Corte de datos 2026-12 (borrador). Datos: CDC; Registro Demográfico de Puerto Rico; Instituto Nacional del Cáncer; Negociado del Censo de EE. UU.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/units.js?v=1"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/health_page.js?v=4"></script><!-- it adds health_deaths.js, health_causes.js and health_cancer.js (sections 4 to 6) once the page is ready -->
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
    (ROOT / "site" / "health-conditions.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Health conditions page of the Knowledge Area (health-conditions.html) and site/js/health_page.js. Written by docs/analysis/health-conditions-2026-11/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "health_conditions.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/health-conditions.html and i18n_src/es/health_conditions.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
