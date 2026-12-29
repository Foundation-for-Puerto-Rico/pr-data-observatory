"""Writes the Knowledge Area page "What we pay for electricity" (site/electricity-bill.html) and its Spanish (i18n_src/es/electricity_bill.json).

  python docs/analysis/electricity-bill-2026-12/make_page.py   read site/data/electricity_bill.json (python electricity_bill.py makes it); write the page and
                                                                the Spanish of the page and of site/js/electricity_bill_page.js. Then run python i18n.py.

The electricity bill of Puerto Rico taken apart: what each charge pays for, each charge month by month since May 2019, what homes and businesses pay on
average since 2015 (EIA), and what moves the price. A calculator applies the Energy Bureau's rates to any kWh and period. Requested by FPR staff on
2026-12-10 as an educational page; it follows the pattern of the page "Air travel" (docs/analysis/air-travel-2026-12/make_page.py): every string is written
once, as an (English, Spanish) pair, and every figure in the static text is read from the data file; the charts' figures are the script's
(js/electricity_bill_page.js). Prepared with Claude (AI) for FPR, 2026-12-10.
"""
import html
import json
import re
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


JS = [   # the strings of site/js/electricity_bill_page.js
    ("The data could not be loaded ({error}). Check your connection and reload.", "No se pudieron cargar los datos ({error}). Verifique su conexión y vuelva a cargar la página."),
    ("{v}¢ per kWh", "{v}¢ por kWh"), ("{a} to {b}", "{a} a {b}"),
    ("Customer charge", "Cargo por cliente"), ("Base energy charge", "Cargo base por energía"), ("Fuel (FCA)", "Combustible (FCA)"),
    ("Purchased power (PPCA)", "Compra de energía (PPCA)"), ("Municipalities (CILTA)", "Municipios (CILTA)"), ("Subsidies (SUBA)", "Subsidios (SUBA)"),
    ("Energy efficiency (EE)", "Eficiencia energética (EE)"), ("Pensions (provisional)", "Pensiones (provisional)"), ("Provisional rate", "Tarifa provisional"), ("Refund (TUP)", "Devolución (TUP)"),
    ("Base rate (customer and energy charges)", "Tarifa base (cargos por cliente y por energía)"), ("Municipalities, subsidies and efficiency, less the refund of 2019-20", "Municipios, subsidios y eficiencia, menos la devolución de 2019-20"),
    ("Pensions and provisional rate (Sep 2025 to Jun 2026)", "Pensiones y tarifa provisional (sep. 2025 a jun. 2026)"),
    ("For {per}, a home that uses 800 kWh a month pays {b}: {c}¢ for each kWh, the most since at least {m0} and {x} more than then. Fuel and the power bought from private plants are {s} of that bill. Most homes use less: in {y}, the average home used {k} kWh a month and paid {a}.",
     "Para {per}, un hogar que usa 800 kWh al mes paga {b}: {c}¢ por cada kWh, lo más alto desde por lo menos {m0} y {x} más que entonces. El combustible y la energía comprada a plantas privadas son el {s} de esa factura. La mayoría de los hogares usa menos: en {y}, el hogar promedio usó {k} kWh al mes y pagó {a}."),
    ("For {per}, a home that uses 800 kWh a month pays {b}: {c}¢ for each kWh, {x} more than in {m0}. Fuel and the power bought from private plants are {s} of that bill. Most homes use less: in {y}, the average home used {k} kWh a month and paid {a}.",
     "Para {per}, un hogar que usa 800 kWh al mes paga {b}: {c}¢ por cada kWh, {x} más que en {m0}. El combustible y la energía comprada a plantas privadas son el {s} de esa factura. La mayoría de los hogares usa menos: en {y}, el hogar promedio usó {k} kWh al mes y pagó {a}."),
    ("Use the average home: {k} kWh", "Usar el hogar promedio: {k} kWh"),
    ("a home (GRS rate)", "un hogar (tarifa GRS)"), ("a small business (GSS rate)", "un pequeño negocio (tarifa GSS)"),
    ("The bill of {who} for {k} kWh, {per}: {t}", "La factura de {who} por {k} kWh, {per}: {t}"),
    ("Charge", "Cargo"), ("Price per kWh", "Precio por kWh"), ("Dollars", "Dólares"), ("Share", "Proporción"), ("a month", "al mes"), ("Total", "Total"),
    ("A home", "Un hogar"), ("A small business", "Un pequeño negocio"),
    ("{who} that uses {k} kWh a month, {per}, pays {t}. Of that, {f} ({s}) pays for fuel and for power bought from private plants, costs passed on to the customer at what they cost.",
     "{who} que usa {k} kWh al mes, {per}, paga {t}. De eso, {f} ({s}) paga el combustible y la energía comprada a plantas privadas, costos que se le pasan al cliente por lo que cuestan."),
    ("The Energy Bureau's order of {d} prints this bill as {v}.", "La orden del Negociado de Energía del {d} publica esta factura como {v}."),
    ("Cents per kWh of an 800 kWh home bill, by charge, each month", "Centavos por kWh de la factura de un hogar de 800 kWh, por cargo, cada mes"),
    ("Cents per kWh of an 800 kWh home bill, {a} to {b}", "Centavos por kWh de la factura de un hogar de 800 kWh, de {a} a {b}"),
    ("The bill of an 800 kWh home went from {a} in {ma} to {b} in {mb}; the lowest was {c}, in {mc}. Fuel and purchased power were between {f0} and {f1} of the bill; the base rate stayed the same from {ma} to June 2026.",
     "La factura de un hogar de 800 kWh pasó de {a} en {ma} a {b} en {mb}; la más baja fue {c}, en {mc}. El combustible y la compra de energía fueron entre el {f0} y el {f1} de la factura; la tarifa base no cambió desde {ma} hasta junio de 2026."),
    ("The factors of each period, in cents per kWh, as the Energy Bureau's orders set them", "Los factores de cada período, en centavos por kWh, según las órdenes del Negociado de Energía"),
    ("Period", "Período"), ("800 kWh home bill", "Factura de hogar de 800 kWh"),
    ("Set by the orders of", "Fijados por las órdenes del"),
    ("The factors are those printed in {t} orders of the Energy Bureau, published on energia.pr.gov. {s} of the orders are scanned images, read with text recognition software; each of their factors appears at least twice in the orders.",
     "Los factores son los que publican {t} órdenes del Negociado de Energía en energia.pr.gov. {s} de las órdenes son imágenes escaneadas, leídas con un programa de reconocimiento de texto; cada uno de sus factores aparece al menos dos veces en las órdenes."),
    ("The average home bill, dollars a month", "La factura promedio de un hogar, dólares al mes"),
    ("The average monthly bill of a home in Puerto Rico, {a} to {b}", "La factura mensual promedio de un hogar en Puerto Rico, de {a} a {b}"),
    ("Average price, cents per kWh: Puerto Rico and the United States", "Precio promedio, centavos por kWh: Puerto Rico y Estados Unidos"),
    ("Homes, Puerto Rico", "Hogares, Puerto Rico"), ("Homes, United States", "Hogares, Estados Unidos"),
    ("Businesses, Puerto Rico", "Negocios, Puerto Rico"), ("Businesses, United States", "Negocios, Estados Unidos"),
    ("Average price of electricity in cents per kWh, homes and businesses, Puerto Rico and the United States, {a} to {b}",
     "Precio promedio de la electricidad en centavos por kWh, hogares y negocios, Puerto Rico y Estados Unidos, de {a} a {b}"),
    ("In {y}, the average home in Puerto Rico used {k} kWh a month and paid {b}; the average business used {kc} kWh and paid {bc}. Homes paid {c}¢ per kWh, {x} times the United States average ({u}¢). The highest average home bill was {pb}, in {py}.",
     "En {y}, el hogar promedio en Puerto Rico usó {k} kWh al mes y pagó {b}; el negocio promedio usó {kc} kWh y pagó {bc}. Los hogares pagaron {c}¢ por kWh, {x} veces el promedio de Estados Unidos ({u}¢). La factura promedio más alta de un hogar fue {pb}, en {py}."),
    ("Average monthly use, bill and price by year, homes and businesses", "Uso, factura y precio mensual promedio por año, hogares y negocios"),
    ("Year", "Año"), ("Home: kWh a month", "Hogar: kWh al mes"), ("Home: bill a month", "Hogar: factura al mes"), ("Home: ¢ per kWh", "Hogar: ¢ por kWh"),
    ("Business: kWh a month", "Negocio: kWh al mes"), ("Business: bill a month", "Negocio: factura al mes"), ("Business: ¢ per kWh", "Negocio: ¢ por kWh"),
    ("Homes, United States: ¢ per kWh", "Hogares, Estados Unidos: ¢ por kWh"),
    ("The fuel and purchased power charges, cents per kWh", "Los cargos de combustible y de compra de energía, centavos por kWh"),
    ("The fuel and purchased power charges in cents per kWh, {a} to {b}", "Los cargos de combustible y de compra de energía en centavos por kWh, de {a} a {b}"),
    ("Brent crude oil, dollars a barrel", "Petróleo crudo Brent, dólares por barril"), ("Brent, monthly average", "Brent, promedio mensual"),
    ("Month", "Mes"), ("Average home bill", "Factura promedio de un hogar"),   # the shared charts' tables (js/core/charts.js)
    ("The price of Brent crude oil in dollars a barrel, {a} to {b}", "El precio del petróleo crudo Brent en dólares por barril, de {a} a {b}"),
    ("The fuel charge went from {a}¢ per kWh in {ma}, its lowest, to {b}¢ in {mb}, its highest; it is {c}¢ in {mc}. Oil cost {oa} a barrel in {moa} and {ob} in {mob}. The charge follows oil and gas prices with a lag: each quarter it is set on the fuel expected for the next three months, plus what was over- or under-collected before.",
     "El cargo de combustible pasó de {a}¢ por kWh en {ma}, su nivel más bajo, a {b}¢ en {mb}, su nivel más alto; es {c}¢ en {mc}. El petróleo costó {oa} por barril en {moa} y {ob} en {mob}. El cargo sigue los precios del petróleo y del gas con atraso: cada trimestre se fija según el combustible que se espera usar en los próximos tres meses, más lo que se cobró de más o de menos antes."),
]
for en, es in JS:
    t(en, es)


def month(ym):
    y, m = int(ym[:4]), int(ym[5:])
    return f"{MONTHS_EN[m - 1]} {y}", f"{MONTHS_ES[m - 1]} de {y}"


def build():
    D = json.loads((ROOT / "site" / "data" / "electricity_bill.json").read_text(encoding="utf-8"))
    F = D["factors"]
    last_en, last_es = month(F["months"][-1])
    first_en, first_es = month(F["months"][0])
    order = F["periods"][-1]["order"]
    oy, om, od = int(order[:4]), int(order[5:7]), int(order[8:10])
    order_en, order_es = f"{MONTHS_EN[om - 1]} {od}, {oy}", f"{od} de {MONTHS_ES[om - 1]} de {oy}"
    y0, y1 = D["eia"]["years"][0], D["eia"]["years"][-1]
    # the share of fuel and purchased power in the newest 800 kWh home bill, as the script computes it
    per, keys = F["periods"][-1], F["keys"]
    b = next(x for x in D["base"] if x["rate"] == "GRS" and x["from"] <= per["from"] and (not x["to"] or per["from"] <= x["to"]))
    f = lambda k: per["f"][keys.index(k)]
    n1 = min(800, b["block1_kwh"])
    bill = b["customer"] + n1 * b["energy1"] + (800 - n1) * b["energy2"] + 800 * sum(f(k) for k in F["billed"])
    share = round(100 * 800 * (f("fca") + f("ppca")) / bill)
    ref = (ROOT / "site" / "reservoirs.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", ref).group(1)
    cref = (ROOT / "site" / "substance-use.html").read_text(encoding="utf-8")   # the first page on the shared charts: their ?v= follow it
    cver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", cref).group(1)
    I18N_V = 114   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", ref).group(1).split(",")) | {"school", "map", "info", "menu_book", "account_tree", "dark_mode", "explore",
                                                                                              "grid_view", "light_mode", "warning", "receipt_long", "show_chart", "payments",
                                                                                              "oil_barrel", "calculate"})

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t("Knowledge Area · What we pay for electricity", "Área de conocimiento · ¿Qué pagamos por la luz?")}</title>
<meta name="description" content="{t("The electricity bill of Puerto Rico taken apart: what each charge pays for, how each one changed since 2019, what homes and businesses pay on average and what moves the price, with a bill calculator.", "La factura de luz de Puerto Rico parte por parte: para qué es cada cargo, cómo cambió cada uno desde 2019, cuánto pagan en promedio los hogares y los negocios y qué mueve el precio, con una calculadora de la factura.")}">
<meta name="theme-color" content="#FFFFFF">
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="img/fpr-mark.png">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,1,0&icon_names={",".join(icons)}&display=block">
<link rel="stylesheet" href="css/twin.css?v={ver("css/twin.css")}">
<link rel="stylesheet" href="css/housing.css?v={ver("css/housing.css")}">
<link rel="stylesheet" href="css/public_money.css?v={ver("css/public_money.css")}">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/health_conditions.css?v=1">
<link rel="stylesheet" href="css/electricity_bill.css?v=3">
<link rel="stylesheet" href="css/charts.css?v={cver("css/charts.css")}">
<link rel="stylesheet" href="css/ws.css?v=2">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="electricitybill"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand" data-gloss="off"><b>{t("Knowledge Area · What we pay for electricity", "Área de conocimiento · ¿Qué pagamos por la luz?")}</b><span>{t("Each charge of the electricity bill, how it changed and why", "Cada cargo de la factura de luz, cómo ha cambiado y por qué")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="electricbill"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#bill">{t("Your bill", "Su factura")}</a><a href="#history">{t("Since 2019", "Desde 2019")}</a><a href="#average">{t("Averages", "Promedios")}</a><a href="#drivers">{t("What moves the price", "Qué mueve el precio")}</a><a href="#limits">{t("Limits", "Límites")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Infrastructure", "Área de conocimiento · Infraestructura")}</div>
    <h1>{t("What we pay for electricity", "¿Qué pagamos por la luz?")}</h1>
    <p class="lede">{t("The electricity bill in Puerto Rico has several charges, and most of them change every three months. This page takes the bill apart: what each charge pays for, how each one has changed since 2019, what homes and businesses pay on average, and what makes the price go up or down. Every figure comes from the orders of the Puerto Rico Energy Bureau, the tariff books and the US Energy Information Administration (EIA).", "La factura de luz en Puerto Rico tiene varios cargos, y la mayoría cambia cada tres meses. Esta página separa la factura en partes: para qué es cada cargo, cómo ha cambiado cada uno desde 2019, cuánto pagan en promedio los hogares y los negocios, y qué hace que el precio suba o baje. Cada cifra viene de las órdenes del Negociado de Energía de Puerto Rico, de los libros de tarifas y de la Administración de Información de Energía de EE. UU. (EIA).")}</p>
    <p class="pm-p" id="ebNow" data-t="skip" aria-live="polite"></p>
    <div class="note caution"><b>{t("A model bill, not your bill.", "Una factura modelo, no su factura.")}</b> {t("The bills on this page apply the rates the Energy Bureau approved. Your own bill can differ: it may include a subsidy or a credit, net metering for rooftop solar, a late charge, an adjustment for an earlier month, or a reading that covers more or fewer than 30 days.", "Las facturas de esta página aplican las tarifas que aprobó el Negociado de Energía. Su propia factura puede ser distinta: puede incluir un subsidio o un crédito, la medición neta de placas solares, un cargo por atraso, un ajuste de un mes anterior o una lectura de más o menos de 30 días.")}</div>
  </section>

  <section class="block" id="bill">
    <h2><span class="ms-icon" aria-hidden="true">calculate</span>{t("1 · Your bill, piece by piece", "1 · Su factura, parte por parte")}</h2>
    <p class="pm-p">{t("Choose who pays, how much electricity they use in a month and the months. The calculator applies the rates the Energy Bureau approved for those months. The bill counts electricity in kilowatt-hours (kWh): a 1,000-watt microwave oven on for one hour uses 1 kWh.", "Escoja quién paga, cuánta electricidad usa en un mes y los meses. La calculadora aplica las tarifas que el Negociado de Energía aprobó para esos meses. La factura cuenta la electricidad en kilovatios-hora (kWh): un microondas de 1,000 vatios encendido por una hora usa 1 kWh.")}</p>
    <div class="pm-controls eb-controls"><label>{t("Who pays", "Quién paga")} <select id="ebRate"><option value="GRS">{t("A home (GRS rate)", "Un hogar (tarifa GRS)")}</option><option value="GSS">{t("A small business (GSS rate)", "Un pequeño negocio (tarifa GSS)")}</option></select></label> <label>{t("kWh in the month", "kWh en el mes")} <input id="ebKwh" type="number" min="0" max="100000" step="10" value="800" inputmode="numeric"></label> <label>{t("Months", "Meses")} <select id="ebPeriod"></select></label> <button class="pm-btn" id="ebAvg" type="button" data-t="skip"></button></div>
    <div class="card" id="ebBill" data-t="skip"></div>
    <p class="pm-p" id="ebBillRead" data-t="skip" aria-live="polite"></p>
    <p class="pm-small" id="ebRef" data-t="skip"></p>
    <h3 class="hc-h3">{t("What each charge pays for", "Para qué es cada cargo")}</h3>
    <div class="note"><b>{t("Customer charge.", "Cargo por cliente.")}</b> {t("A fixed amount each month, however much you use: $4 for a home and $5 for a small business from 2019 to June 2026; $8 and $25 since July 2026.", "Una cantidad fija cada mes, sin importar cuánto use: $4 para un hogar y $5 para un pequeño negocio desde 2019 hasta junio de 2026; $8 y $25 desde julio de 2026.")}</div>
    <div class="note"><b>{t("Base energy charge.", "Cargo base por energía.")}</b> {t("A price for each kWh that pays the costs of running the system other than fuel and purchased power: the Electric Power Authority (AEE, PREPA in English), which owns the system; LUMA Energy, which runs the lines and customer service; and Genera PR, which runs the Authority's power plants. It changes only in a rate review; the last one ended on April 15, 2026.", "Un precio por cada kWh que paga los costos de operar el sistema que no son combustible ni compra de energía: la Autoridad de Energía Eléctrica (AEE), dueña del sistema; LUMA Energy, que opera las líneas y el servicio al cliente; y Genera PR, que opera las plantas de la Autoridad. Solo cambia en una revisión tarifaria; la más reciente terminó el 15 de abril de 2026.")}</div>
    <div class="note"><b>{t("Fuel (FCA).", "Combustible (FCA).")}</b> {t("The fuel burned in the Authority's power plants: oil, natural gas and diesel. The Energy Bureau sets it every three months from the fuel expected for those months, plus or minus what was over- or under-collected before, so that it recovers what the fuel cost.", "El combustible que se quema en las plantas de la Autoridad: petróleo, gas natural y diésel. El Negociado de Energía lo fija cada tres meses según el combustible que se espera usar en esos meses, más o menos lo que se cobró de más o de menos antes, para que recupere lo que costó el combustible.")}</div>
    <div class="note"><b>{t("Purchased power (PPCA).", "Compra de energía (PPCA).")}</b> {t("The power the Authority buys from private plants, such as the AES coal plant, the EcoEléctrica natural gas plant and the solar and wind farms under contract. It is set the same way, every three months.", "La energía que la Autoridad compra a plantas privadas, como la planta de carbón de AES, la planta de gas natural de EcoEléctrica y los parques solares y eólicos bajo contrato. Se fija de la misma forma, cada tres meses.")}</div>
    <div class="note"><b>{t("Municipalities (CILTA).", "Municipios (CILTA).")}</b> {t("The contribution in lieu of taxes: the municipalities do not pay for the electricity they use, and its cost is spread over every kWh that customers buy.", "La contribución en lugar de impuestos: los municipios no pagan la electricidad que usan, y su costo se reparte entre todos los kWh que compran los clientes.")}</div>
    <div class="note"><b>{t("Subsidies (SUBA).", "Subsidios (SUBA).")}</b> {t("SUBA-HH pays for the discounts to people: life-preserving equipment, the flat rate of public housing, the fuel subsidy and municipal street lighting. SUBA-NHH pays for the other discounts: churches and social welfare organizations, farms, hotels, rural aqueducts and small businesses in town centers.", "SUBA-HH paga los descuentos a personas: equipos para preservar la vida, la tarifa fija de los residenciales públicos, el subsidio de combustible y el alumbrado público municipal. SUBA-NHH paga los demás descuentos: iglesias y organizaciones de bienestar social, fincas agrícolas, hoteles, acueductos rurales y pequeños comercios en los centros urbanos.")}</div>
    <div class="note"><b>{t("Energy efficiency (EE).", "Eficiencia energética (EE).")}</b> {t("The energy efficiency programs the Energy Bureau approves.", "Los programas de eficiencia energética que aprueba el Negociado de Energía.")}</div>
    <div class="note"><b>{t("Pensions and provisional rate.", "Pensiones y tarifa provisional.")}</b> {t("From September 2025 to June 2026, two provisional charges that the Energy Bureau set on July 31, 2025, while it decided the rate review: 1.9191¢ per kWh for the pensions of the Authority's retirees and 1.4931¢ for other costs. Since July 2026 those costs are in the base rate.", "De septiembre de 2025 a junio de 2026, dos cargos provisionales que el Negociado de Energía fijó el 31 de julio de 2025, mientras decidía la revisión tarifaria: 1.9191¢ por kWh para las pensiones de los jubilados de la Autoridad y 1.4931¢ para otros costos. Desde julio de 2026 esos costos están en la tarifa base.")}</div>
    <div class="note"><b>{t("Refund (TUP).", "Devolución (TUP).")}</b> {t("From July 2019 to June 2020, 0.7771¢ per kWh came off the bill. From August 2016 to April 2019 customers had paid a provisional rate that collected $123 million more than the permanent rate allowed, and the Energy Bureau ordered the Authority to give it back.", "De julio de 2019 a junio de 2020, la factura bajó 0.7771¢ por kWh. De agosto de 2016 a abril de 2019 los clientes habían pagado una tarifa provisional que cobró $123 millones más de lo que permitía la tarifa permanente, y el Negociado de Energía le ordenó a la Autoridad devolverlos.")}</div>
    <div class="note"><b>{t("Fuel subsidy (FOS).", "Subsidio de combustible (FOS).")}</b> {t("A credit, not a charge, for homes on a subsidized rate (people with disabilities, older adults and university students, the special residential rate and public housing) that use up to 500 kWh a month. The bills on this page leave it out, as the Energy Bureau's reference bills do.", "Un crédito, no un cargo, para los hogares con tarifa subsidiada (personas con impedimentos, personas de edad avanzada y estudiantes universitarios, la tarifa residencial especial y los residenciales públicos) que usan hasta 500 kWh al mes. Las facturas de esta página no lo incluyen, como tampoco lo incluyen las facturas de referencia del Negociado de Energía.")}</div>
  </section>

  <section class="block" id="history">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("2 · Each charge since 2019", "2 · Cada cargo desde 2019")}</h2>
    <p class="pm-p">{t("The bill of a home that uses 800 kWh a month, the amount the Energy Bureau uses for its reference bill, in cents for each kWh and split by charge. Each bar is a month.", "La factura de un hogar que usa 800 kWh al mes, la cantidad que el Negociado de Energía usa para su factura de referencia, en centavos por cada kWh y dividida por cargo. Cada barra es un mes.")}</p>
    <div class="card pm-chart" id="ebHistory" data-t="skip"></div>
    <p class="pm-p" id="ebHistoryRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the factors of each period", "Ver los factores de cada período")}</summary><div class="card pm-tablebox" id="ebPeriods" data-t="skip"></div>
    <p class="pm-small">{t("In cents per kWh. FOS is a credit for qualified homes only and is not in the bill. TUP is a refund, so it is below zero. Where a later order corrected a factor, the corrected one applies.", "En centavos por kWh. FOS es un crédito solo para hogares que cualifican y no está en la factura. TUP es una devolución, así que es menor que cero. Cuando una orden posterior corrigió un factor, aplica el corregido.")}</p></details>
  </section>

  <section class="block" id="average">
    <h2><span class="ms-icon" aria-hidden="true">payments</span>{t("3 · What homes and businesses pay on average", "3 · Cuánto pagan en promedio los hogares y los negocios")}</h2>
    <p class="pm-p">{t("What the average customer paid each month, from what the utility reports to EIA: the revenue of each year divided by its customers and by 12. A business is any commercial customer, from a corner store to a mall, so its average is much larger than a small business's bill.", "Lo que pagó el cliente promedio cada mes, según lo que la empresa eléctrica informa a la EIA: los ingresos de cada año divididos entre sus clientes y entre 12. Un negocio es cualquier cliente comercial, desde un colmado hasta un centro comercial, así que su promedio es mucho mayor que la factura de un pequeño negocio.")}</p>
    <div class="card pm-chart" id="ebAvgChart" data-t="skip"></div>
    <div class="card pm-chart" id="ebUsChart" data-t="skip"></div>
    <p class="pm-p" id="ebAvgRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures by year", "Ver las cifras por año")}</summary><div class="card pm-tablebox" id="ebAvgTable" data-t="skip"></div></details>
    <p class="pm-small">{t("2017 is low because of Hurricane María: many customers had no service for months, so they used and paid less.", "Las cifras de 2017 son bajas por el huracán María: muchos clientes estuvieron sin servicio por meses, así que usaron y pagaron menos.")}</p>
  </section>

  <section class="block" id="drivers">
    <h2><span class="ms-icon" aria-hidden="true">oil_barrel</span>{t("4 · What moves the price", "4 · Qué mueve el precio")}</h2>
    <p class="pm-p">{t(f"Most of Puerto Rico's electricity is made by burning oil, natural gas and coal brought by ship, so the bill follows world fuel prices. In {last_en}, fuel and purchased power were {share}% of an 800 kWh home bill.", f"La mayor parte de la electricidad de Puerto Rico se produce quemando petróleo, gas natural y carbón que llegan por barco, así que la factura sigue los precios mundiales del combustible. En {last_es}, el combustible y la compra de energía fueron el {share}% de la factura de un hogar de 800 kWh.")}</p>
    <div class="card pm-chart" id="ebFuel" data-t="skip"></div>
    <div class="card pm-chart" id="ebOil" data-t="skip"></div>
    <p class="pm-p" id="ebFuelRead" data-t="skip" aria-live="polite"></p>
    <div class="note"><b>{t("The base rate.", "La tarifa base.")}</b> {t("It did not change from 2019 to June 2026. In the rate review (case NEPR-AP-2023-0003), LUMA asked on July 3, 2025, on behalf of the three companies, for about 75% more base-rate revenue; the Energy Bureau rejected that request and approved a smaller amount in its final order of April 15, 2026. Since July 2026 a home's customer charge is $8 instead of $4, and the energy charge is one price per kWh instead of two blocks. In fiscal year (FY) 2028, from July 2027, the order raises the home customer charge to $16 and lowers the energy charge from 8.65¢ to 6.28¢ per kWh, about 2.4¢ less (the order's table of adopted rates, Appendix B).", "No cambió desde 2019 hasta junio de 2026. En la revisión tarifaria (caso NEPR-AP-2023-0003), LUMA pidió el 3 de julio de 2025, a nombre de las tres compañías, cerca de 75% más ingresos por tarifa base; el Negociado de Energía rechazó esa petición y aprobó una cantidad menor en su orden final del 15 de abril de 2026. Desde julio de 2026 el cargo por cliente de un hogar es $8 en vez de $4, y el cargo por energía es un solo precio por kWh en vez de dos bloques. En el año fiscal (AF) 2028, desde julio de 2027, la orden sube el cargo por cliente de un hogar a $16 y baja el cargo por energía de 8.65¢ a 6.28¢ por kWh, cerca de 2.4¢ menos (la tabla de tarifas adoptadas de la orden, Apéndice B).")}</div>
    <div class="note"><b>{t("Pensions.", "Pensiones.")}</b> {t("The pensions of the Authority's retirees are now paid from what customers pay: from September 2025 to June 2026 through a provisional charge, and since July 2026 through the base rate. The Energy Bureau's final order says the new rates let the Authority keep paying its pensioners.", "Las pensiones de los jubilados de la Autoridad ahora se pagan con lo que pagan los clientes: de septiembre de 2025 a junio de 2026 mediante un cargo provisional, y desde julio de 2026 mediante la tarifa base. La orden final del Negociado de Energía dice que las nuevas tarifas le permiten a la Autoridad seguir pagando a sus pensionados.")}</div>
    <div class="note"><b>{t("The Authority's old debt.", "La deuda vieja de la Autoridad.")}</b> {t("The Authority has been in bankruptcy under Title III of PROMESA since July 2017 and, for now, pays nothing on its old bonds. The Energy Bureau's final order did not put that debt in the rates; it approved an empty legacy debt charge that stays at zero until the Title III court decides how much is to be repaid. If that decision has customers pay, the charge would be added to the bill.", "La Autoridad está en quiebra bajo el Título III de PROMESA desde julio de 2017 y, por ahora, no paga nada de sus bonos viejos. La orden final del Negociado de Energía no incluyó esa deuda en las tarifas; aprobó un cargo de deuda heredada vacío, que se queda en cero hasta que el tribunal del Título III decida cuánto hay que pagar. Si esa decisión hace que los clientes paguen, el cargo se agregaría a la factura.")}</div>
    <div class="note"><b>{t("Who does what.", "Quién hace qué.")}</b> {t("Since June 2021 LUMA Energy runs the transmission and distribution lines and customer service, and since July 2023 Genera PR runs the Authority's power plants. The Authority still owns the system, and the Energy Bureau sets the rates and the factors.", "Desde junio de 2021 LUMA Energy opera las líneas de transmisión y distribución y el servicio al cliente, y desde julio de 2023 Genera PR opera las plantas de la Autoridad. La Autoridad sigue siendo la dueña del sistema, y el Negociado de Energía fija las tarifas y los factores.")}</div>
    <p class="pm-small"><a href="energy.html">{t("Where the electricity comes from, rooftop solar and reliability: the Energy page", "De dónde viene la electricidad, la solar en techos y la confiabilidad: la página de Energía")}</a></p>
  </section>

  <section class="block" id="limits">
    <h2><span class="ms-icon" aria-hidden="true">warning</span>{t("Limits", "Límites")}</h2>
    <div class="note"><b>{t("The newest quarter.", "El trimestre más reciente.")}</b> {t(f"The factors run to {last_en} (the Energy Bureau's order of {order_en}). The Bureau sets each quarter's factors near the end of the quarter before; a correction can change them before the quarter ends.", f"Los factores llegan a {last_es} (la orden del Negociado de Energía del {order_es}). El Negociado fija los factores de cada trimestre cerca del final del trimestre anterior; una corrección puede cambiarlos antes de que termine el trimestre.")}</div>
    <div class="note"><b>{t("Before May 2019.", "Antes de mayo de 2019.")}</b> {t(f"The orders with these factors start in {first_en}, so the bills of section 1 and 2 start then. EIA's averages start in {y0} and run to {y1}.", f"Las órdenes con estos factores empiezan en {first_es}, así que las facturas de las secciones 1 y 2 empiezan entonces. Los promedios de la EIA empiezan en {y0} y llegan a {y1}.")}</div>
    <div class="note"><b>{t("Averages hide differences.", "Los promedios esconden diferencias.")}</b> {t("EIA's averages mix homes that use little with homes that run air conditioning all day, and every season: summer bills are higher. They include every subsidy and credit.", "Los promedios de la EIA mezclan los hogares que usan poco con los que tienen aire acondicionado todo el día, y todas las temporadas: las facturas de verano son más altas. Incluyen todos los subsidios y créditos.")}</div>
    <div class="note"><b>{t("Rounding.", "Redondeo.")}</b> {t("The computed bill can differ by a cent from the one the Energy Bureau prints, because the factors are rounded to six decimals.", "La factura calculada puede diferir por un centavo de la que publica el Negociado de Energía, porque los factores se redondean a seis decimales.")}</div>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("How it is computed", "Cómo se calcula")}</h2>
    <div class="note"><b>{t("The bill.", "La factura.")}</b> {t("As the tariff book says: the customer charge, plus the energy charge for each kWh (for a home, one price for the first 425 kWh and another above them until June 2026), plus the kWh times the sum of the factors in force in the month: FCA, PPCA, CILTA, SUBA-HH, SUBA-NHH, EE, from September 2025 to June 2026 the pension and provisional charges, and from July 2019 to June 2020 the refund (TUP), which is below zero. Where two orders set the same factor for a month, the later order applies.", "Como dice el libro de tarifas: el cargo por cliente, más el cargo por energía por cada kWh (para un hogar, un precio por los primeros 425 kWh y otro por los demás hasta junio de 2026), más los kWh multiplicados por la suma de los factores vigentes en el mes: FCA, PPCA, CILTA, SUBA-HH, SUBA-NHH, EE, de septiembre de 2025 a junio de 2026 los cargos de pensiones y provisional, y de julio de 2019 a junio de 2020 la devolución (TUP), que es menor que cero. Cuando dos órdenes fijan el mismo factor para un mes, aplica la más reciente.")}</div>
    <div class="note"><b>{t("Checked against the orders.", "Verificado con las órdenes.")}</b> {t("The page's bill matches, to the cent, the 800 kWh home bill and the 1,200 kWh small business bill that the Energy Bureau's orders print for each quarter from October 2025 to December 2026, and the home bill of August 2023 to December 2023. Earlier quarters use the same tariff book and formula.", "La factura de la página coincide, al centavo, con la factura de un hogar de 800 kWh y la de un pequeño negocio de 1,200 kWh que publican las órdenes del Negociado de Energía para cada trimestre de octubre de 2025 a diciembre de 2026, y con la factura del hogar de agosto a diciembre de 2023. Los trimestres anteriores usan el mismo libro de tarifas y la misma fórmula.")}</div>
    <div class="note"><b>{t("The averages.", "Los promedios.")}</b> {t("For each year and sector, EIA's revenue from sales divided by its number of customers and by 12 (the bill) and its sales in kWh divided the same way (the use). The price is EIA's average: revenue divided by sales.", "Para cada año y sector, los ingresos por ventas de la EIA divididos entre su número de clientes y entre 12 (la factura), y sus ventas en kWh divididas de la misma forma (el uso). El precio es el promedio de la EIA: ingresos divididos entre ventas.")}</div>
    <div class="note"><b>{t("More detail.", "Más detalle.")}</b> {t("The code is electricity_bill.py and js/electricity_bill_page.js in the project repository; the factors are read from the Energy Bureau's orders by electricity_orders.py, and the base rates are kept by hand in energy_src/electricity_base_rates.csv, each row with its source.", "El código es electricity_bill.py y js/electricity_bill_page.js en el repositorio del proyecto; electricity_orders.py lee los factores de las órdenes del Negociado de Energía, y las tarifas base se mantienen a mano en energy_src/electricity_base_rates.csv, cada fila con su fuente.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Factors.", "Factores.")}</b> {t("Puerto Rico Energy Bureau, quarterly and annual orders on the factors of the adjustment clauses (cases NEPR-MI-2020-0001 and, for 2019, CEPR-AP-2015-0001), and its order of July 31, 2025 on the pension and provisional charges (case NEPR-AP-2023-0003). Public documents.", "Negociado de Energía de Puerto Rico, órdenes trimestrales y anuales sobre los factores de las cláusulas de ajuste (casos NEPR-MI-2020-0001 y, para 2019, CEPR-AP-2015-0001), y su orden del 31 de julio de 2025 sobre los cargos de pensiones y provisional (caso NEPR-AP-2023-0003). Documentos públicos.")}</div>
    <div class="note"><b>{t("Base rates.", "Tarifas base.")}</b> {t("The Electric Power Authority's tariff book of 2019 (revised by the Energy Bureau's order of May 17, 2019 and approved by its order of May 28, 2019) and LUMA's tariff book for FY2027; the Energy Bureau's final order on electricity rates of April 15, 2026 (case NEPR-AP-2023-0003) and its executive summary. Public documents.", "El libro de tarifas de la Autoridad de Energía Eléctrica de 2019 (revisado por la orden del Negociado de Energía del 17 de mayo de 2019 y aprobado por su orden del 28 de mayo de 2019) y el libro de tarifas de LUMA para el AF 2027; la orden final del Negociado de Energía sobre las tarifas de electricidad del 15 de abril de 2026 (caso NEPR-AP-2023-0003) y su resumen ejecutivo. Documentos públicos.")}</div>
    <div class="note"><b>{t("Averages and prices.", "Promedios y precios.")}</b> {t("US Energy Information Administration (EIA), Electric Power Annual, tables 12.1 to 12.4 (Puerto Rico) and 2.4 (United States); Europe Brent spot price, monthly. Works of the US Government, in the public domain.", "Administración de Información de Energía de EE. UU. (EIA), Electric Power Annual, tablas 12.1 a 12.4 (Puerto Rico) y 2.4 (Estados Unidos); precio al contado del Brent de Europa, mensual. Obras del Gobierno de EE. UU., de dominio público.")}</div>
    <div class="note"><b>{t("Data file.", "Archivo de datos.")}</b> {t("data/electricity_bill.json (electricity_bill.py).", "data/electricity_bill.json (electricity_bill.py).")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t(f"Foundation for Puerto Rico, Knowledge Area: What we pay for electricity, PR Data Observatory, factors to {last_en}. Data: Puerto Rico Energy Bureau; US Energy Information Administration.", f"Foundation for Puerto Rico, Área de conocimiento: ¿Qué pagamos por la luz?, Observatorio de Datos de PR, factores hasta {last_es}. Datos: Negociado de Energía de Puerto Rico; Administración de Información de Energía de EE. UU.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/core/text.js?v={cver("js/core/text.js")}"></script>
<script src="js/core/charts.js?v={cver("js/core/charts.js")}"></script>
<script src="js/electricity_bill_page.js?v=5"></script>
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
    (ROOT / "site" / "electricity-bill.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The page What we pay for electricity of the Knowledge Area (electricity-bill.html) and site/js/electricity_bill_page.js. Written by docs/analysis/electricity-bill-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "electricity_bill.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/electricity-bill.html and i18n_src/es/electricity_bill.json ({len(es) - 1} strings)")


if __name__ == "__main__":
    build()
