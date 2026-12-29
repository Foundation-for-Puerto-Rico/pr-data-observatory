"""Writes the Knowledge Area page "Hurricane María landslides" (site/landslides-maria.html) and its Spanish (i18n_src/es/landslides.json).

  python docs/analysis/landslides-maria-2026-11/make_page.py   read site/data/landslides_maria.json (make_data.py makes it); write the page and the
                                                               Spanish of the page and of site/js/landslides.js. Then run python i18n.py.

Every string is written once, as an (English, Spanish) pair (the pattern of docs/analysis/urban-heat-2026-11/make_page.py). The Spanish is the analyst's,
reviewed with her on the local draft (2026-11-25 to 2026-12-02); the English follows it. ANALYST below holds the analyst's own text (the summary for
the reader and the fit of the model), still to be written: until a pair is there, the page shows no box for it and draws no conclusion of its own.
Prepared with Claude (AI) for FPR, 2026-12-02.
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ES = {}


def t(en, es):
    """A plain-text pair: the key is the English text, escaped as it appears in the page."""
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return html.escape(key, quote=False)


def h(en, es):
    """A pair with markup (<b>, <sup>, &lt;): the key is the element's innerHTML, written here as it is in the page."""
    key = " ".join(en.split())
    if key in ES and ES[key] != " ".join(es.split()):
        raise SystemExit(f"two Spanish texts for {key!r}")
    ES[key] = " ".join(es.split())
    return key


JS = [
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("The map could not be loaded. Check your connection and reload.", "No se pudo cargar el mapa. Verifique su conexión y vuelva a cargar la página."),
    ("Alfisols", "Alfisoles"), ("Aridisols", "Aridisoles"), ("Entisols", "Entisoles"), ("Histosols", "Histosoles"), ("Inceptisols", "Inceptisoles"),
    ("Mollisols", "Molisoles"), ("Oxisols", "Oxisoles"), ("Spodosols", "Espodosoles"), ("Ultisols", "Ultisoles"), ("Vertisols", "Vertisoles"),
    ("Mean slope (%)", "Pendiente promedio (%)"), ("Mean yearly rain (mm)", "Lluvia anual promedio (mm)"),
    ("Mean slope", "Pendiente promedio"), ("Soil of low permeability", "Suelo de permeabilidad baja"),
    ("Soil: alfisols", "Suelo: alfisoles"), ("Soil: ultisols", "Suelo: ultisoles"),
    ("{x} · {v} slope", "{x} · {v} de pendiente"), ("{x} · {v} of the land", "{x} · {v} del área"),
    ("Compared with moderately high permeability.", "Comparado con permeabilidad moderadamente alta."), ("Compared with inceptisols.", "Comparado con inceptisoles."),
    ("+{n} landslide per km²", "+{n} deslizamiento por km²"), ("+{n} landslides per km²", "+{n} deslizamientos por km²"),
    ("−{n} landslide per km²", "−{n} deslizamiento por km²"), ("−{n} landslides per km²", "−{n} deslizamientos por km²"),
    ("{p} more than A", "un {p} más que A"), ("{p} fewer than A", "un {p} menos que A"), ("Landslides per km²", "Deslizamientos por km²"),
    ("It could be between {low} and {high} per km².", "Podría ser entre {low} y {high} por km²."),
    ("1 barrio", "1 barrio"), ("{n} barrios", "{n} barrios"),
    ("Landslides per km² by the dominant soil order", "Deslizamientos por km² según el suelo dominante"),
    ("{y} against {x}", "{y} contra {x}"), ("Theoretical (normal)", "Teórico (normal)"), ("Residual of the model", "Residuo del modelo"), ("Fitted value", "Valor ajustado"),
    ("More than double what was expected", "Más del doble de lo esperado"), ("Close to what was expected", "Cerca de lo esperado"),
    ("Less than half of what was expected", "Menos de la mitad de lo esperado"),
    ("none (0)", "ninguno (0)"), ("less than 1", "menos de 1"), ("1 to 5", "1 a 5"), ("5 to 20", "5 a 20"), ("20 or more", "20 o más"),
    ("less than 5%", "menos de 5%"), ("5 to 15%", "5 a 15%"), ("15 to 30%", "15 a 30%"), ("30 to 50%", "30 a 50%"), ("50% or more", "50% o más"),
    ("Landslides after María: no data", "Deslizamientos de María: sin datos"),
    ("Landslides after María: {n} ({y} per km²)", "Deslizamientos de María: {n} ({y} por km²)"),
    ("Expected by the model: {e} per km²", "Esperado por el modelo: {e} por km²"), ("Not in the model", "No entra en el modelo"),
    ("High susceptibility or more (USGS): {s} of the land", "Susceptibilidad alta o más (USGS): {s} del área"),
    ("Landslides after María per km²: what happened (USGS inventory)", "Deslizamientos de María por km²: lo que pasó (inventario del USGS)"),
    ("Both maps are from the USGS, but they do not measure the same thing. On the left is what happened: the landslides that María caused, counted one by one, per km². On the right is a prediction: the share of the barrio's land where the ground is very prone to slide (high susceptibility or more). The USGS made that prediction by learning from the same María landslides, so the two maps look alike and are not independent evidence. The two maps move together.",
     "Los dos mapas son del USGS, pero no miden lo mismo. A la izquierda está lo que pasó: los deslizamientos que hubo con María, contados uno por uno, por km². A la derecha está una predicción: el porcentaje del área del barrio donde el terreno es muy propenso a deslizarse (susceptibilidad alta o más). El USGS hizo esa predicción aprendiendo de los mismos deslizamientos de María, por eso los dos mapas se parecen y no son pruebas independientes. Los dos mapas se mueven juntos."),
    ("This map compares, in each barrio, the landslides that María caused with those that would be expected from its slope, rain, river flow and soil type. <b>Red</b>: more than double what was expected. <b>Blue</b>: less than half. <b>Light yellow</b>: close to what was expected. When a barrio is far from what was expected, the reason may be something this analysis does not measure, such as roads, cuts in the land, land use or the rain that actually fell during María. <b>It is a first approximation:</b> the expected value comes from a simple calculation that can still be improved.",
     "Este mapa compara, en cada barrio, los deslizamientos que hubo con María con los que se esperarían por su pendiente, lluvia, caudal y tipo de suelo. <b>Rojo</b>: hubo más del doble de lo esperado. <b>Azul</b>: hubo menos de la mitad. <b>Amarillo claro</b>: hubo cerca de lo esperado. Cuando un barrio se aleja de lo esperado, puede deberse a cosas que este análisis no mide, como caminos, cortes de terreno, el uso del suelo o la lluvia que de verdad cayó con María. <b>Es una primera aproximación:</b> lo esperado sale de un cálculo sencillo que todavía se puede mejorar."),
    ("No data", "Sin datos"), ("Landslides per km²:", "Deslizamientos por km²:"), ("Land in high susceptibility or more:", "Área en susceptibilidad alta o más:"),
]
for en, es in JS:
    h(en, es) if "<" in en else t(en, es)

# The analyst's own text, as an (English, Spanish) pair with markup, or None while it is not written. A box is drawn only for a pair that is there:
# the public page never shows an empty placeholder.
ANALYST = {
    "summary": None,  # summary for the reader: two or three sentences that answer the question
    "fit": None,  # fit of the model: adjusted R² and the AIC/BIC comparison with and without the soil orders
}


def yours(part):
    """The analyst's box for one part of ANALYST, or nothing while that text is not written."""
    pair = ANALYST[part]
    return f'\n    <div class="ls-yours">{h(*pair)}</div>' if pair else ""


def build():
    D = json.loads((ROOT / "site" / "data" / "landslides_maria.json").read_text(encoding="utf-8"))
    n = D["n_model"]
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)   # the shared files' ?v= as the site has them now (pattern of the Opportunity Zones page)
    I18N_V = 65   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · Hurricane María landslides", "Área de conocimiento · Deslizamientos del huracán María")}</title>
<meta name="description" content="{t("How many landslides Hurricane María caused per km² in each barrio, beside the slope, the rain, the river flow and the soil, with a statistical model that measures how each one goes with the landslides.", "Cuántos deslizamientos causó el huracán María por km² en cada barrio, junto a la pendiente, la lluvia, el caudal de los ríos y el suelo, con un modelo estadístico que mide cómo cada uno va con los deslizamientos.")}">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#FFFFFF">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names=accessible,account_balance,account_tree,bar_chart,bolt,chat_bubble,close,commute,dark_mode,delete,directions_bus,diversity_3,download,explore,flight,gavel,grid_on,grid_view,home_work,hourglass_bottom,info,landslide,light_mode,lightbulb,luggage,map,medication,menu_book,monitor_heart,park,payments,price_change,receipt_long,rocket_launch,route,scatter_plot,school,send,table_view,thermostat,timer,view_in_ar,warning,water,wifi,woman,work&display=block">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.min.css" integrity="sha384-K282sW/zFjTkrjR/+yr1H+gCukuy4OEYrkXRybV88g7pk+kZZYpNV6SAV59NcgFg" crossorigin="anonymous">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/landslides.css?v=1">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="landslides"></script>
</head>
<body class="research">
<a class="skip" href="#question">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand"><b>{t("Knowledge Area · Hurricane María landslides", "Área de conocimiento · Deslizamientos del huracán María")}</b><span>{t("Soil, rain and slope, by barrio", "Suelo, lluvia y pendiente, por barrio")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="landslides"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#question">{t("The question", "La pregunta")}</a><a href="#maps">{t("Map", "Mapa")}</a><a href="#association">{t("Association", "Asociación")}</a><a href="#data">{t("Landslides by each measure", "Deslizamientos según cada medida")}</a><a href="#conclusions">{t("Conclusions", "Conclusiones")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="question">
    <div class="eyebrow">{t("Knowledge Area · Hazards", "Área de conocimiento · Riesgos")}</div>
    <h1>{t("Hurricane María landslides: soil, rain and slope, by barrio", "Deslizamientos del huracán María: suelo, lluvia y pendiente, por barrio")}</h1>
    <p class="lede">{t("Hurricane María (September 2017) caused more than 71,000 landslides in Puerto Rico. This page shows, barrio by barrio, how many landslides there were per square kilometer (km²). It also shows how much that number goes with the slope of the land, the rain, the flow of the rivers and the type of soil.", "El huracán María (septiembre de 2017) causó más de 71,000 deslizamientos de tierra en Puerto Rico. Esta página muestra, barrio por barrio, cuántos deslizamientos hubo por kilómetro cuadrado (km²). También muestra cuánto se relaciona esa cantidad con la pendiente del terreno, la lluvia, el caudal de los ríos y el tipo de suelo.")}</p>
    <p class="ls-question">{h("<b>The question:</b> how much does the number of landslides in an event like María go with the type of soil, the rain and the slope?", "<b>La pregunta:</b> ¿cuánto se asocia la cantidad de deslizamientos en un evento como María con el tipo de suelo, la lluvia y la pendiente?")}</p>{yours("summary")}
    <div class="note caution">{h("<b>Read with care.</b> The page shows what goes together, not what causes what. It is a single extreme event, and the rain is the yearly average, not the rain that fell during María.", "<b>Lea con cuidado.</b> La página muestra qué cosas van juntas, no qué las causa. Es un solo evento extremo, y la lluvia es el promedio del año, no la que cayó con María.")}</div>
  </section>

  <section class="block" id="maps">
    <h2><span class="ms-icon" aria-hidden="true">map</span>{t("1 · The map", "1 · El mapa")}</h2>
    <p class="pm-p">{h("Pick a view. In <b>3D</b>, the height of each barrio is its number of María landslides per km².", "Escoja una vista. En <b>3D</b>, la altura de cada barrio es su número de deslizamientos de María por km².")}</p>
    <div class="pm-controls">
      <span class="ls-seg" role="group" aria-label="{t("Map", "Mapa")}">
        <button type="button" id="lsSide" aria-pressed="true">{t("What happened and the susceptibility", "Lo que pasó y la susceptibilidad")}</button>
        <button type="button" id="lsExp" aria-pressed="false">{t("More or less than expected", "Más o menos de lo esperado")}</button>
      </span>
      <span class="ls-seg" role="group" aria-label="{t("View", "Vista")}">
        <button type="button" id="ls2d" aria-pressed="true"><span class="ms-icon" aria-hidden="true">map</span>2D</button>
        <button type="button" id="ls3d" aria-pressed="false"><span class="ms-icon" aria-hidden="true">view_in_ar</span>3D</button>
      </span>
      <span class="ls-seg" role="group" aria-label="{t("Island or region", "Isla o región")}">
        <button type="button" id="lsIsland" aria-pressed="true">{t("The whole island", "Toda la isla")}</button>
        <button type="button" id="lsEast" aria-pressed="false">{t("Eastern Region", "Región Este")}</button>
      </span>
    </div>
    <p class="pm-p" id="lsWhat" data-t="skip"></p>
    <div class="ls-maps" id="lsMaps">
      <div class="card" style="padding:8px"><h3 class="ls-map-t" id="lsT1" data-t="skip"></h3><div id="lsMap" class="ls-map" role="img" aria-label="{t("Map of the barrios of Puerto Rico", "Mapa de los barrios de Puerto Rico")}"></div><div class="ls-leg" id="lsLeg" data-t="skip"></div></div>
      <div class="card" style="padding:8px" id="lsBox2" hidden><h3 class="ls-map-t">{t("Susceptibility: where the ground is prone to slide (USGS prediction)", "Susceptibilidad: dónde el terreno es propenso a deslizarse (predicción del USGS)")}</h3><div id="lsMap2" class="ls-map" role="img" aria-label="{t("Map of susceptibility by barrio", "Mapa de susceptibilidad por barrio")}"></div><div class="ls-leg" id="lsLeg2" data-t="skip"></div></div>
    </div>
    <p class="pm-small">{h("Tap a barrio to see its values. In 3D, drag with the right button (or with two fingers) to turn. <b>Gray: no data.</b> The USGS looked at images of Vieques and Culebra and found no landslides from María there, so it left them out of its susceptibility map. It did not examine Mona. On these maps the three islands appear without data.", "Toque un barrio para ver sus valores. En 3D, arrastre con el botón derecho (o con dos dedos) para girar. <b>Gris: sin datos.</b> El USGS examinó imágenes de Vieques y Culebra y no encontró deslizamientos de María allí, por eso no las incluyó en su mapa de susceptibilidad. No examinó Mona. En estos mapas las tres islas aparecen sin datos.")}</p>
    <p class="pm-small" id="lsEastNote" hidden>{h("<b>Eastern Region:</b> the 15 municipios of FPR's Eastern Region Strategic Vision (Canóvanas, Ceiba, Culebra, Fajardo, Humacao, Juncos, Las Piedras, Loíza, Luquillo, Maunabo, Naguabo, Río Grande, San Lorenzo, Vieques and Yabucoa). The dark line marks the region. In 2D, the rest of the island looks lighter. What is expected in each barrio comes from the calculation with the whole island. In the view \"More or less than expected\", 12 urban barrios with no soil data are also gray.", "<b>Región Este:</b> los 15 municipios de la Visión Estratégica de la Región Este de FPR (Canóvanas, Ceiba, Culebra, Fajardo, Humacao, Juncos, Las Piedras, Loíza, Luquillo, Maunabo, Naguabo, Río Grande, San Lorenzo, Vieques y Yabucoa). La línea oscura marca la región. En 2D, el resto de la isla se ve más claro. Lo esperado de cada barrio sale del cálculo con toda la isla. En la vista \"Más o menos de lo esperado\" también salen en gris 12 barrios urbanos que no tienen datos de suelo.")}</p>
  </section>

  <section class="block" id="association">
    <h2><span class="ms-icon" aria-hidden="true">bar_chart</span>{t("2 · The association of each measure", "2 · La asociación de cada medida")}</h2>
    <div class="ls-explain">
      <h3>{t("What does \"association\" mean?", "¿Qué quiere decir \"asociación\"?")}</h3>
      <p>{t("A measure is associated with the landslides when the barrios that have more of it also tend to have more landslides per km² (or fewer).", "Una medida está asociada con los deslizamientos cuando los barrios que tienen más de ella suelen tener también más deslizamientos por km² (o menos).")}</p>
      <p>{t("To make the comparison fair, the analysis compares barrios that are alike in everything else. For example, for the slope it compares barrios with the same rain, the same river flow and the same soils. So each card shows what changes with a single measure.", "Para que la comparación sea justa, el análisis compara barrios que se parecen en todo lo demás. Por ejemplo, para la pendiente compara barrios con la misma lluvia, el mismo caudal y los mismos suelos. Así, cada tarjeta muestra lo que cambia con una sola medida.")}</p>
      <h3>{t("How to read the percentage", "Cómo leer el porcentaje")}</h3>
      <p>{t("Each card compares two similar barrios: one with more of that measure and one with less. The percentage says how many more (+ sign) or fewer (− sign) landslides per km² the first one tends to have.", "Cada tarjeta compara dos barrios parecidos: uno con más de esa medida y otro con menos. El porcentaje dice cuántos deslizamientos por km² más (signo +) o menos (signo −) suele tener el primero.")}</p>
      <table class="ls-table">
        <thead><tr><th>{t("If the card says", "Si la tarjeta dice")}</th><th>{t("It means", "Quiere decir")}</th><th>{t("If the other barrio had 10 landslides per km², this one would have about", "Si el otro barrio tuvo 10 deslizamientos por km², este tendría unos")}</th></tr></thead>
        <tbody>
          <tr><td>+100%</td><td>{t("double", "el doble")}</td><td class="num">20</td></tr>
          <tr><td>+50%</td><td>{t("half again as many", "la mitad más")}</td><td class="num">15</td></tr>
          <tr><td>+10%</td><td>{t("a little more", "un poco más")}</td><td class="num">11</td></tr>
          <tr><td>−10%</td><td>{t("a little less", "un poco menos")}</td><td class="num">9</td></tr>
          <tr><td>−50%</td><td>{t("half", "la mitad")}</td><td class="num">5</td></tr>
        </tbody>
      </table>
      <p>{h("<b>The margin</b> gives the two numbers between which the real percentage most likely lies.", "<b>El margen</b> dice entre qué dos números está, con mucha probabilidad, el porcentaje real.")}</p>
      <h3>{t("What it does not say", "Lo que no dice")}</h3>
      <ul>
        <li>{h("That the measure <b>causes</b> the landslides. It only says that they go together.", "Que esa medida <b>cause</b> los deslizamientos. Solo dice que van juntos.")}</li>
        <li>{t("How large or harmful the landslides were. It only counts how many there were per km².", "Qué tan grandes o dañinos fueron los deslizamientos. Solo cuenta cuántos hubo por km².")}</li>
        <li>{t("What would happen in another hurricane. It is a single event, María.", "Lo que pasaría en otro huracán. Es un solo evento, María.")}</li>
      </ul>
    </div>
    <p class="pm-p">{t("These are the four measures that gave the same result in the four checks of the calculation.", "Estas son las cuatro medidas que dieron el mismo resultado en las cuatro revisiones del cálculo.")}</p>
    <details class="ls-fold"><summary>{t("How was the calculation checked?", "¿Cómo se revisó el cálculo?")}</summary>
      <p class="pm-small" style="margin-top:8px">{t("To make sure the result does not depend on a single way of doing the sum, it was repeated in four ways:", "Para asegurarnos de que el resultado no depende de una sola forma de hacer la cuenta, se repitió de cuatro maneras:")}</p>
      <ul class="pm-small">
        <li>{t("working out the margin without assuming that all barrios vary alike;", "calculando el margen sin suponer que todos los barrios varían igual;")}</li>
        <li>{t("grouping the barrios that take their rain from the same rain gauge;", "agrupando los barrios que toman la lluvia del mismo pluviómetro;")}</li>
        <li>{t("leaving out the most extreme barrios;", "quitando los barrios más extremos;")}</li>
        <li>{t("with a method that gives less weight to unusual values.", "con un método que les da menos peso a los valores raros.")}</li>
      </ul>
      <p class="pm-small">{t("A measure stays on the cards only if, in all four checks, it kept pointing the same way (more or fewer landslides) and its margin did not include zero.", "Una medida se queda en las tarjetas solo si en las cuatro revisiones siguió apuntando hacia el mismo lado (más o menos deslizamientos) y su margen no incluyó el cero.")}</p>
    </details>
    <p class="ls-p">{t("Each card compares two barrios alike in everything but one measure. Barrio A had 10 landslides per km² (an example). In barrio B's bar, grey is the same as A and red is the extra.", "Cada tarjeta compara dos barrios iguales en todo menos en una medida. El barrio A tuvo 10 deslizamientos por km² (un ejemplo). En la barra del barrio B, el gris es lo mismo que A y el rojo es lo extra.")}</p>
    <div class="ls-cards" id="lsCards" data-t="skip"></div>
  </section>

  <section class="block" id="data">
    <h2><span class="ms-icon" aria-hidden="true">scatter_plot</span>{t("3 · Landslides by each measure", "3 · Los deslizamientos según cada medida")}</h2>
    <p class="pm-p">{h("These charts show the data as they are, <b>one measure at a time</b>. Unlike the cards, they do not compare barrios that are alike in everything else: a barrio with a lot of slope may also have a lot of rain, and the chart cannot separate the two. That is why they may not fully match the cards.", "Estas gráficas muestran los datos tal como son, <b>una medida a la vez</b>. A diferencia de las tarjetas, no comparan barrios parecidos en lo demás: un barrio con mucha pendiente puede tener también mucha lluvia, y la gráfica no puede separar una cosa de la otra. Por eso pueden no coincidir del todo con las tarjetas.")}</p>
    <div class="card pm-chart ls-chart" style="padding:12px 14px"><h3>{t("Landslides per km², by the soil order that covers most of the barrio", "Deslizamientos por km², según el tipo de suelo que más área ocupa en el barrio")}</h3>
      <p>{h("<b>How to read:</b> each barrio goes into the group of the soil that covers most of it. The bar gives how many landslides there were per km² of that group: the longer, the more landslides per km². On the right is how many barrios the group has. The groups with few barrios (spodosols with 1, histosols with 4 and aridisols with 6) say little: with so few barrios, a single one can change the number a lot.", "<b>Cómo leer:</b> cada barrio se pone en el grupo del suelo que más área ocupa en él. La barra dice cuántos deslizamientos hubo por cada km² de ese grupo. Mientras más larga, más deslizamientos por km². A la derecha está cuántos barrios tiene el grupo. Los grupos con pocos barrios (espodosoles con 1, histosoles con 4 y aridisoles con 6) dicen poco: con tan pocos barrios, uno solo puede cambiar mucho el número.")}</p><div id="lsOrders"></div></div>
    <div class="ls-two">
      <div class="card pm-chart ls-chart" style="padding:12px 14px"><h3>{t("Landslides per km² and slope", "Deslizamientos por km² y pendiente")}</h3><p>{h("<b>How to read:</b> each dot is a barrio. To the right, more slope; up, more landslides per km². If the dots rise from left to right, the slope and the landslides rise together.", "<b>Cómo leer:</b> cada punto es un barrio. Hacia la derecha, más pendiente; hacia arriba, más deslizamientos por km². Si los puntos suben de izquierda a derecha, la pendiente y los deslizamientos suben juntos.")}</p><div id="lsSlope"></div></div>
      <div class="card pm-chart ls-chart" style="padding:12px 14px"><h3>{t("Landslides per km² and yearly rain", "Deslizamientos por km² y lluvia anual")}</h3><p>{h("<b>How to read:</b> each dot is a barrio. To the right, more yearly average rain; up, more landslides per km². The dots form columns because many barrios take their rain from the same rain gauge (46 in all).", "<b>Cómo leer:</b> cada punto es un barrio. Hacia la derecha, más lluvia promedio del año; hacia arriba, más deslizamientos por km². Los puntos forman columnas porque muchos barrios toman la lluvia del mismo pluviómetro (46 en total).")}</p><div id="lsRain"></div></div>
    </div>
  </section>

  <section class="block" id="conclusions">
    <h2><span class="ms-icon" aria-hidden="true">lightbulb</span>{t("4 · Conclusions", "4 · Conclusiones")}</h2>
    <div class="ls-explain">
      <p>{h("The slope and the type of soil kept their association with the Hurricane María landslides in every check. Association means that they go together, not that one causes the other, and it is a single event.", "La pendiente y el tipo de suelo mantuvieron su asociación con los deslizamientos del huracán María en todas las pruebas. Asociación quiere decir que van juntos, no que uno cause el otro, y es un solo evento.")}</p>
      <p>{h("<b>The slope.</b> Comparing barrios alike in everything else, the one with more slope had 92% more landslides per km². In the scatter plot, landslides tend to rise as the mean slope reaches 40–50%.", "<b>La pendiente.</b> Comparando barrios iguales en todo lo demás, el de más pendiente tuvo un 92% más de deslizamientos por km². En la gráfica de dispersión, los deslizamientos tienden a aumentar cuando la pendiente promedio llega al 40–50%.")}</p>
      <p>{h("<b>The soil.</b> Barrios with more ultisols, instead of inceptisols, had 69% more landslides per km², even with the same slope. The 200 barrios where ultisols dominate had the highest rate: 20.15 per km². Low permeability (9% more) and alfisols (13% fewer) also passed every check.", "<b>El suelo.</b> Los barrios con más ultisoles, en vez de inceptisoles, tuvieron un 69% más de deslizamientos por km², aun con la misma pendiente. Los 200 barrios donde dominan los ultisoles tuvieron la tasa más alta: 20.15 por km². La permeabilidad baja (9% más) y los alfisoles (13% menos) también pasaron todas las pruebas.")}</p>
      <p>{h("<b>Why these measures?</b> Of 16 measures of rain, river flow, slope and soils, these four are the ones with a clear association with the landslides: they always pointed the same way in the four checks. The others did not. That does not mean they do not matter, only that, with these data, their association is not clear.", "<b>¿Por qué estas medidas?</b> De 16 medidas de lluvia, caudal, pendiente y suelos, estas cuatro son las que tienen una asociación clara con los deslizamientos: en las cuatro pruebas apuntaron siempre hacia el mismo lado. Las demás no. Eso no quiere decir que no importen, sino que, con estos datos, su asociación no es clara.")}</p>
      <p>{h("<b>For the communities.</b> Barrios with steep slopes and soils like ultisols may be more exposed to landslides. The Soils and Land use (PUT 2015) layers on the map show where they come together. The next step is to cross them with population and housing data and review mitigation measures.", "<b>Para las comunidades.</b> Los barrios con mucha pendiente y suelos como los ultisoles pueden estar más expuestos a deslizamientos. Las capas de Suelos y de Uso de terrenos (PUT 2015) del mapa muestran dónde coinciden. El próximo paso es cruzarlas con datos de población y vivienda y revisar medidas de mitigación.")}</p>
      <p>{h("<b>The rain.</b> Barrios with more mean yearly rain (2011–2025, not María's) tend to have more landslides per km². When similar barrios are compared, it is associated only in part.", "<b>La lluvia.</b> Los barrios con más lluvia anual promedio (2011–2025, no la de María) tienden a tener más deslizamientos por km². Al comparar barrios parecidos, se asocia solo en parte.")}</p>
    </div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note">{h("<b>Unit.</b> <span id=\"lsN\"></span> barrios of the main island with every value. The analysis leaves out Vieques and Culebra, where the USGS found no landslides from María, and Mona, which it did not examine. It also leaves out 12 urban barrios with no soil data.", "<b>Unidad.</b> <span id=\"lsN\"></span> barrios de la isla grande con todos los datos. El análisis no incluye Vieques ni Culebra, donde el USGS no encontró deslizamientos de María, ni Mona, que no examinó. Tampoco incluye 12 barrios urbanos sin datos de suelo.")}</div>
    <div class="note">{h("<b>Model.</b> Linear regression of log(1 + landslides per km²) on 16 standardized measures: slope, yearly rain, peak river flow, 4 permeability classes and 9 soil orders (as a share of the barrio's land). The change in % is (e<sup>coefficient</sup> − 1) × 100.", "<b>Modelo.</b> Regresión lineal de log(1 + deslizamientos por km²) con 16 medidas estandarizadas: pendiente, lluvia anual, caudal máximo, 4 categorías de permeabilidad y 9 órdenes de suelo (como % del área del barrio). El cambio en % se calcula como (e<sup>coeficiente</sup> − 1) × 100.")}</div>
    <div class="note">{h("<b>Checks.</b> A measure \"holds\" if its sign and its significance (p &lt; 0.05) hold with robust errors (HC3), with errors clustered by rain gauge (46), without the influential barrios (Cook's distance) and with robust regression (lmrob).", "<b>Comprobación.</b> Una medida \"se mantiene\" si su signo y su significancia (p &lt; 0.05) se sostienen con errores robustos (HC3), con errores agrupados por pluviómetro (46), sin los barrios influyentes (distancia de Cook) y con regresión robusta (lmrob).")}</div>{yours("fit")}
    <details class="ls-fold"><summary>{t("Check of the model (residuals)", "Revisión del modelo (residuos)")}</summary>
      <p class="pm-small" style="margin-top:8px">{h("The <b>residual</b> of a barrio is the difference between what happened and what the model expects (on the log scale). It is what colors the map in the view \"More or less than expected\". These two charts are for checking whether the model is adequate.", "El <b>residuo</b> de un barrio es la diferencia entre lo que pasó y lo que el modelo espera (en la escala log). Es lo mismo que colorea el mapa en la vista \"Más o menos de lo esperado\". Estas dos gráficas sirven para revisar si el modelo es adecuado.")}</p>
      <div class="ls-two" style="margin-top:8px">
        <div class="ls-chart"><h3>{t("Q-Q plot of the residuals", "Gráfica Q-Q de los residuos")}</h3><p>{h("<b>How to read:</b> if the residuals follow a normal distribution, the dots fall on the red line. If the ends move away from the line, there are barrios with more (above) or fewer (below) landslides than a normal distribution would expect.", "<b>Cómo leer:</b> si los residuos siguen una distribución normal, los puntos caen sobre la línea roja. Si los extremos se separan de la línea, hay barrios con más (arriba) o menos (abajo) deslizamientos de lo esperado en una distribución normal.")}</p><div id="lsQQ"></div></div>
        <div class="ls-chart"><h3>{t("Residuals against fitted values", "Residuos contra valores ajustados")}</h3><p>{h("<b>How to read:</b> each dot is a barrio. The ideal is an even cloud around the red line (0), with no funnel shape (opening to one side) and no curve. Dots above the line: more than expected; below: fewer.", "<b>Cómo leer:</b> cada punto es un barrio. Lo ideal es una nube pareja alrededor de la línea roja (0), sin forma de embudo (que se abra hacia un lado) ni de curva. Puntos arriba de la línea: más de lo esperado; abajo: menos.")}</p><div id="lsRes"></div></div>
      </div>
    </details>
    <div class="note">{h("<b>Limits.</b> A single extreme event. The rain is the yearly average of 46 rain gauges, not the rain of María, and many barrios share the same value. These are associations, not causes. The USGS susceptibility map is not used as a measure because it was made from the same landslide inventory.", "<b>Limitaciones.</b> Un solo evento extremo. La lluvia es el promedio anual de 46 pluviómetros, no la lluvia de María, y muchos barrios comparten el mismo valor. Son asociaciones, no causas. El mapa de susceptibilidad del USGS no se usa como medida porque se hizo con el mismo inventario de deslizamientos.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources", "Fuentes")}</h2>
    <div class="note">{h("<b>Landslides.</b> USGS, map of slope-failure locations in Puerto Rico after Hurricane María (Hughes and others, 2019), 71,431 landslides; copy kept at UPRM. Public domain.", "<b>Deslizamientos.</b> USGS, mapa de lugares con deslizamientos después del huracán María (Hughes y otros, 2019), 71,431 deslizamientos; copia de la UPRM. Dominio público.")}</div>
    <div class="note">{h("<b>Susceptibility.</b> USGS, map depicting susceptibility to landslides triggered by intense rainfall, Puerto Rico (Hughes and Schulz, 2020). Public domain.", "<b>Susceptibilidad.</b> USGS, mapa de susceptibilidad a deslizamientos causados por lluvia intensa, Puerto Rico (Hughes y Schulz, 2020). Dominio público.")}</div>
    <div class="note">{h("<b>Soils, permeability and slope.</b> USDA NRCS, Soil Survey Geographic Database (SSURGO). The slope is the representative slope of each soil map unit, weighted by area.", "<b>Suelos, permeabilidad y pendiente.</b> USDA NRCS, Soil Survey Geographic Database (SSURGO). La pendiente es la pendiente representativa de cada unidad de suelo, ponderada por área.")}</div>
    <div class="note">{h("<b>Rain and river flow.</b> Daily history of the USGS rain gauges and river stations used by the observatory's \"Rainfall\" and \"River flow\" layers, from 2011 to 2025 (for some rain gauges, from 2016). Each barrio takes the nearest station.", "<b>Lluvia y caudal.</b> Historial diario de los pluviómetros y las estaciones de río del USGS que usan las capas \"Lluvia\" y \"Caudal de ríos\" del Observatorio, desde 2011 hasta 2025 (en ciertos pluviómetros, desde 2016). Cada barrio toma la estación más cercana.")}</div>
    <div class="note">{h("<b>Data and method.</b> The data file is data/landslides_maria.json, written by docs/analysis/landslides-maria-2026-11/make_data.py from the analysis tables in that folder.", "<b>Datos y método.</b> El archivo de datos es data/landslides_maria.json, escrito por docs/analysis/landslides-maria-2026-11/make_data.py a partir de las tablas del análisis en esa carpeta.")}</div>
    <div class="note">{h("<b>How to cite this page.</b> Foundation for Puerto Rico, Knowledge Area: Hurricane María landslides, PR Data Observatory (draft). Data: USGS and USDA NRCS.", "<b>Cómo citar esta página.</b> Foundation for Puerto Rico, Área de conocimiento: Deslizamientos del huracán María, PR Data Observatory (borrador). Datos: USGS y USDA NRCS.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.min.js" integrity="sha384-KKgyz2mG25bKJ1O2PyqTJPlAF8Kw2BpDmsLTNBXslICOBvhTAyF5F0XhLWF2ZovY" crossorigin="anonymous"></script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/landslides.js?v=2"></script>
<script src="js/chatboot.js?v={ver("js/chatboot.js")}"></script>
</body>
</html>
"""
    (ROOT / "site" / "landslides-maria.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Hurricane María landslides page of the Knowledge Area (landslides-maria.html) and site/js/landslides.js. Written by docs/analysis/landslides-maria-2026-11/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "landslides.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/landslides-maria.html and i18n_src/es/landslides.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
