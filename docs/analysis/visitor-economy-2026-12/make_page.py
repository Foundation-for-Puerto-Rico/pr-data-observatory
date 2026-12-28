"""Writes the Knowledge Area page "Visitor economy" (site/visitor-economy.html) and its Spanish (i18n_src/es/visitor_economy.json).

  python docs/analysis/visitor-economy-2026-12/make_page.py   write the page and the Spanish of the page and of site/js/visitor_economy.js. Then run python i18n.py.

The page follows the site's language rule (docs/i18n.md) and the pattern of the Health conditions page: every string is written once, as an (English, Spanish)
pair. The figures are the script's (js/visitor_economy.js reads data/visitor_economy.json, which visitor_economy.py copies from the result tables of FPR's
Visitor Economy Performance model in Microsoft Fabric), so a monthly refresh of the model needs no new page. HANDOFF decision 116. The page has the tabs of the
model's "VE Output" report without its two notes tabs: VE Annual, VE Annual by Region, Visitors & Spend Trend, Job Impact, and GDP and GNI. Francis added three things on
2026-12-02: daily spending by category, air passengers by month, airport and origin, and lodging by municipio with the list (js/visitor_places.js). The GDP and GNI
section stays hidden until the data file carries it: the model team marks that tab "not for external use". Prepared with Claude (AI) for FPR.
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
    # where visitors stay
    ("Hotels and endorsed lodging", "Hoteles y hospederías endosadas"), ("Non-endorsed lodging", "Hospederías no endosadas"), ("Short-term rentals", "Alquileres a corto plazo"),
    ("With family or friends", "Con familiares o amigos"), ("Cruise passengers in transit", "Pasajeros de crucero en tránsito"), ("Day visitors", "Visitantes de un día"), ("Total", "Total"),
    # the model's figures
    ("Visitors and nights", "Visitantes y noches"), ("Prices and spending per day", "Precios y gasto por día"), ("Spending in the year", "Gasto en el año"),
    ("Visitors (non-residents)", "Visitantes (no residentes)"), ("Lodging nights", "Noches de alojamiento"), ("Visitor nights", "Noches de visitantes"),
    ("Average daily rate", "Tarifa diaria promedio"), ("Fees and room taxes, as a share of the rate", "Cargos e impuestos de habitación, como parte de la tarifa"),
    ("Rate with fees and taxes", "Tarifa con cargos e impuestos"), ("Spending on lodging, per visitor per day", "Gasto en alojamiento, por visitante por día"),
    ("Other spending, per visitor per day", "Otros gastos, por visitante por día"), ("Total spending, per visitor per day", "Gasto total, por visitante por día"), ("Visitor spending", "Gasto de los visitantes"),
    # tiles and controls
    ("projection", "proyección"), ("Year", "Año"),
    ("The model is updated every month. The figures for Puerto Rico on this page were read from it on {date}.", "El modelo se actualiza cada mes. Las cifras de Puerto Rico en esta página se leyeron del modelo el {date}."),
    # how to cite the figures of the year chosen: the island, one region, the East study
    ("How to cite this region.", "Cómo citar esta región."), ("How to cite the East study.", "Cómo citar el estudio del Este."),
    ("Foundation for Puerto Rico, Visitor Economy Performance model, estimate by tourism region, {r}, {what} (draft), model results of {date}. PR Data Observatory.",
     "Foundation for Puerto Rico, modelo de Desempeño de la Economía del Visitante, estimado por región turística, {r}, {what} (borrador), resultados del modelo al {date}. Observatorio de Datos de PR."),
    ("Foundation for Puerto Rico, Visitor Economy Performance model, East study, {what} (draft), model results of {date}. PR Data Observatory.",
     "Foundation for Puerto Rico, modelo de Desempeño de la Economía del Visitante, estudio del Este, {what} (borrador), resultados del modelo al {date}. Observatorio de Datos de PR."),
    ("It covers the estimate by region only. The official figures for the East are those of the East study below, which has its own citation.", "Cubre solo el estimado por región. Las cifras oficiales del Este son las del estudio del Este, más abajo, que tiene su propia cita."),
    ("It covers the figures of the East study only, not the estimate by region.", "Cubre solo las cifras del estudio del Este, no el estimado por región."),
    ("Copy the citation", "Copiar la cita"), ("Citation copied.", "Cita copiada."), ("This browser did not allow the copy: select the text instead.", "Este navegador no permitió copiar: seleccione el texto."),
    ("How to cite these figures.", "Cómo citar estas cifras."), ("{y} projection", "proyección de {y}"), ("{y} estimate", "estimado de {y}"),
    ("Foundation for Puerto Rico, Visitor Economy Performance model, {what} (draft), model results of {date}. PR Data Observatory.",
     "Foundation for Puerto Rico, modelo de Desempeño de la Economía del Visitante, {what} (borrador), resultados del modelo al {date}. Observatorio de Datos de PR."),
    # 1 the trend: the words of the model's report (page "Visitors & Spend Trend"), reviewed word for word. Change them only when the report changes.
    ("Visitor spend growth a year, {a} to {b}", "Crecimiento anual del gasto de los visitantes, {a} a {b}"), ("Overnight visitor growth a year, {a} to {b}", "Crecimiento anual de los visitantes que pernoctan, {a} a {b}"),
    ("Overnight Visitor Arrivals (Millions)", "Llegadas de visitantes que pernoctan (millones)"), ("Non-Resident Visitor Spend ($Billions)", "Gasto de los visitantes no residentes (miles de millones de $)"),
    ("Actual", "Real"),
    ("Puerto Rico, {y}", "Puerto Rico, {y}"), ("Overnight visitors (non-residents)", "Visitantes que pernoctan (no residentes)"),
    ("Spending per overnight visitor per day", "Gasto por visitante que pernocta, por día"),
    ("In {y}, {n} overnight visitors, with cruise passengers, spent {s} in Puerto Rico. The group that spent the most: {c}, with {a} of every 100 dollars.",
     "En {y}, {n} visitantes que pernoctaron, junto a los pasajeros de crucero, gastaron {s} en Puerto Rico. El grupo que más gastó: {c}, con {a} de cada 100 dólares."),
    ("The year is a projection: part of it is measured and the rest is estimated.", "El año es una proyección: una parte está medida y el resto es un estimado."),
    ("Visitors", "Visitantes"), ("Spending", "Gasto"),
    ("With visitors growing {gv} a year and spending {gs} a year after {y0}, {y1} would have {v} visitors and {s} in spending. In {y0} the model has {v0} and {s0}.",
     "Si los visitantes crecen {gv} al año y el gasto {gs} al año después de {y0}, {y1} tendría {v} visitantes y {s} en gasto. En {y0} el modelo tiene {v0} y {s0}."),
    ("Kind", "Clase"), ("Projection", "Proyección"),
    # 2 by lodging type
    ("Lodging", "Alojamiento"), ("Everything else", "Todo lo demás"), ("Figure", "Cifra"), ("Who spends, {y}", "Quiénes gastan, {y}"),
    ("The model by lodging type, Puerto Rico, {y}", "El modelo por tipo de alojamiento, Puerto Rico, {y}"),
    # 3 East
    ("East region, {y}", "Región Este, {y}"), ("Visitor spending in the East", "Gasto de los visitantes en el Este"), ("Share of the island's visitor spending", "Parte del gasto de los visitantes de la isla"),
    ("Visitors, with day visitors", "Visitantes, con los de un día"), ("East", "Este"), ("Puerto Rico", "Puerto Rico"),
    ("The model by lodging type, East region, {y}", "El modelo por tipo de alojamiento, región Este, {y}"),
    # 4 by tourism region (js/visitor_regions.js)
    ("Shade the map by", "Sombrear el mapa según"), ("Nights", "Noches"), ("Average stay", "Estadía promedio"), ("Spending per day", "Gasto por día"), ("Average stay, in nights", "Estadía promedio, en noches"),
    ("Endorsed rooms in each region (Tourism Company inventory)", "Habitaciones endosadas en cada región (inventario de la Compañía de Turismo)"),
    ("Rooms of the non-endorsed places in each region (counts for 90 of 109)", "Habitaciones de las hospederías no endosadas en cada región (conteos de 90 de 109)"),
    ("Seasonal housing units in each region (Census, 2020-2024)", "Unidades de vivienda de uso estacional en cada región (Censo, 2020-2024)"), ("Residents of each region (Census, 2020-2024)", "Residentes de cada región (Censo, 2020-2024)"),
    ("All in the Metro region, where the port of San Juan is", "Todos en la región Metro, donde está el puerto de San Juan"),
    ("Model data", "Datos del modelo"), ("Proxy", "Indicador sustituto"), ("Assumption", "Supuesto"), ("Missing", "Falta"),
    ("Metro", "Metro"), ("North", "Norte"), ("South", "Sur"), ("West, north", "Oeste, norte"), ("West, south", "Oeste, sur"),
    ("Share of Puerto Rico", "Parte de Puerto Rico"), ("Map of the seven tourism regions shaded by: {s}", "Mapa de las siete regiones turísticas sombreado según: {s}"),
    ("{n} municipios: {list}.", "{n} municipios: {list}."), ("Puerto Rico: {v}", "Puerto Rico: {v}"),
    ("What the estimate of each group rests on, {r}, {y}", "En qué se basa el estimado de cada grupo, {r}, {y}"), ("Group of visitors", "Grupo de visitantes"), ("Spending in the region", "Gasto en la región"),
    ("The region's part of Puerto Rico", "La parte de la región en Puerto Rico"), ("Split among the regions by", "Se reparte entre las regiones según"), ("Basis", "Base"),
    ("Day visitors from other regions", "Visitantes de un día desde otras regiones"),
    ("Not estimated: no source says how many visitors spend the day in one region and sleep in another", "Sin estimar: ninguna fuente dice cuántos visitantes pasan el día en una región y duermen en otra"),
    ("The model by lodging type, {r}, {y}", "El modelo por tipo de alojamiento, {r}, {y}"), ("The seven tourism regions and Puerto Rico, {y}", "Las siete regiones turísticas y Puerto Rico, {y}"), ("Region", "Región"),
    # the East's two sets of figures
    ("Official figures", "Cifras oficiales"), ("Estimate for comparing regions", "Estimado para comparar regiones"),
    ("{v} without day visitors", "{v} sin los visitantes de un día"), ("{a} stay overnight and {b} come for the day", "{a} pasan la noche y {b} vienen por el día"),
    ("For the East, use the East study.", "Para el Este, use el estudio del Este."),
    ("It has the official figures for {y}: {spend} of visitor spending, {share} of the island's. The figures below are the estimate for comparing regions.", "Tiene las cifras oficiales de {y}: {spend} en gasto de los visitantes, el {share} del de la isla. Las cifras de abajo son el estimado para comparar regiones."),
    ("See the two sets side by side", "Ver los dos grupos de cifras lado a lado"), ("The two sets of figures of the East, {y}", "Los dos grupos de cifras del Este, {y}"),
    ("East study (official)", "Estudio del Este (oficial)"), ("Estimate by region", "Estimado por región"), ("Difference", "Diferencia"), ("not counted", "no se cuentan"),
    ("Visitor spending by group", "Gasto de los visitantes por grupo"), ("In all", "En total"), ("The same share, without day visitors", "La misma parte, sin los visitantes de un día"), ("{v} points", "{v} puntos"),
    # 5 jobs
    ("Jobs supported, {y}", "Empleos sostenidos, {y}"), ("Workers supported, in all", "Trabajadores sostenidos, en total"), ("By visitor spending", "Por el gasto de los visitantes"),
    ("By residents' spending", "Por el gasto de los residentes"), ("earlier estimate (2024), under review", "estimado anterior (2024), en revisión"),
    ("Workers for each $1 billion visitors spend", "Trabajadores por cada $1,000 millones que gastan los visitantes"),
    ("Workers supported by visitor spending, by what visitors spend on, {y}", "Trabajadores sostenidos por el gasto de los visitantes, según en qué gastan, {y}"),
    ("What visitors spend on", "En qué gastan los visitantes"), ("Workers", "Trabajadores"), ("Share of the workers", "Parte de los trabajadores"), ("Share of the spending", "Parte del gasto"),
    ("Of each dollar, paid to workers", "De cada dólar, lo que se paga a trabajadores"), ("Sales for each worker", "Ventas por cada trabajador"),
    ("Food & Beverage", "Alimentos y bebidas"), ("Essentials & Basic Needs", "Artículos de primera necesidad"), ("Business & Education", "Negocios y educación"),
    ("Performances, Events & Weddings", "Espectáculos, eventos y bodas"), ("Transportation", "Transporte"), ("Gambling & Casinos", "Juegos de azar y casinos"),
    ("Tourism Experiences", "Experiencias turísticas"), ("Retail & Shopping", "Tiendas y compras"), ("Miscellaneous", "Misceláneos"),
    ("Hotels and other traveler accommodation; Vacation rentals, guesthouses and inns", "Hoteles y otros alojamientos para viajeros; alquileres vacacionales, casas de huéspedes y paradores"),
    ("Restaurants; Grocery and convenience stores", "Restaurantes; supermercados y tiendas de conveniencia"),
    ("Grocery and convenience stores; Pharmacies and personal care stores", "Supermercados y tiendas de conveniencia; farmacias y tiendas de cuidado personal"),
    ("Convention and trade show organizers; Other professional services", "Organizadores de convenciones y ferias; otros servicios profesionales"),
    ("Performing arts and spectator sports; Other support services", "Artes escénicas y deportes con público; otros servicios de apoyo"),
    ("Passenger car rental; Shuttle and charter transport", "Alquiler de autos; transporte de enlace y fletado"),
    ("Passenger car rental; Transit and ground passenger transport", "Alquiler de autos; transporte colectivo y terrestre de pasajeros"),
    ("Casino hotels; Gambling (non-hotel)", "Hoteles con casino; juegos de azar (fuera de hoteles)"),
    ("Bars and nightclubs; Sightseeing transport (boats, tours); tips", "Barras y clubes nocturnos; transporte turístico (botes, excursiones); propinas"),
    ("Clothing and jewelry stores; Gift, book and hobby stores", "Tiendas de ropa y joyería; tiendas de regalos, libros y pasatiempos"),
    ("Child care services; Health care", "Servicios de cuido de niños; servicios de salud"),
    ("Workers supported when the suppliers and the spending of workers are counted: low, central and high estimates", "Trabajadores sostenidos cuando se cuentan los suplidores y el gasto de los trabajadores: estimados bajo, central y alto"),
    ("Direct: {n}", "Directos: {n}"), ("With the suppliers of those businesses", "Con los suplidores de esos negocios"), ("With suppliers and what workers spend", "Con los suplidores y lo que gastan los trabajadores"),
    ("Low", "Bajo"), ("Central", "Central"), ("High", "Alto"), ("Workers supported with suppliers and workers' spending counted", "Trabajadores sostenidos al contar los suplidores y el gasto de los trabajadores"),
    ("What is counted", "Qué se cuenta"), ("Estimate", "Estimado"), ("Multiplier", "Multiplicador"),
    # 5 GDP and GNI (drawn only when the data file has the section)
    ("Contribution to GDP", "Aportación al PIB"), ("{v} of Puerto Rico's GDP", "{v} del PIB de Puerto Rico"), ("Contribution to GNI (range)", "Aportación al PNB (rango)"),
    ("{a} to {b} of Puerto Rico's GNI", "De {a} a {b} del PNB de Puerto Rico"), ("Sales supported (not GDP)", "Ventas sostenidas (no es PIB)"),
    ("Spending, contribution to GDP and to GNI by lodging type", "Gasto y aportación al PIB y al PNB por tipo de alojamiento"), ("Spending by", "Gasto de"), ("Of it, GDP", "De ese gasto, PIB"),
    ("Hotels (Endorsed)", "Hoteles (endosados)"), ("Small Local Inns (Non-endorsed)", "Hospederías locales pequeñas (no endosadas)"), ("Short-Term Rentals", "Alquileres a corto plazo"),
    ("Visiting Friends and Relatives", "Visitas a familiares y amigos"), ("In-Transit Cruise Passengers", "Pasajeros de crucero en tránsito"), ("Local resident spend (blended)", "Gasto de residentes (combinado)"),
    # 3 what one visitor spends on in a day
    ("One day of one visitor, {y}", "Un día de un visitante, {y}"),
    ("In {y} a visitor who stays overnight spends {t} a day. The three largest parts are {a} ({av}), {b} ({bv}) and {c} ({cv}).",
     "En {y} un visitante que pernocta gasta {t} al día. Las tres partes más grandes son {a} ({av}), {b} ({bv}) y {c} ({cv})."),
    ("Spending per visitor per day by category, {y}", "Gasto por visitante por día según la categoría, {y}"), ("What the money goes to", "A qué va el dinero"),
    ("Dollars a day, {y}", "Dólares al día, {y}"), ("Chart", "Gráfica"), ("Of every 100 dollars", "De cada 100 dólares"),
    ("Food and Beverages", "Alimentos y bebidas"), ("Tourism Experiences and Services", "Experiencias y servicios turísticos"), ("Retail and Shopping", "Tiendas y compras"),
    ("Gambling and Casinos", "Juegos de azar y casinos"), ("Performances, Events and Weddings", "Espectáculos, eventos y bodas"), ("Business and Education", "Negocios y educación"),
    ("Essentials and Basic Needs", "Artículos de primera necesidad"),
    # 6 arriving by air (js/visitor_places.js)
    ("All of Puerto Rico", "Todo Puerto Rico"), ("{a} to {b}", "{a} a {b}"), ("Passengers arriving, 12 months", "Pasajeros que llegaron, 12 meses"), ("from the 12 months before", "frente a los 12 meses anteriores"),
    ("In {m}", "En {m}"), ("from {m}", "desde {m}"), ("Seats filled, 12 months", "Asientos ocupados, 12 meses"), ("passengers for every 100 seats flown in", "pasajeros por cada 100 asientos que llegaron"),
    ("Passengers arriving by air each month, {a} to {b}", "Pasajeros que llegan por aire cada mes, de {a} a {b}"), ("Passengers", "Pasajeros"),
    ("Other airports", "Otros aeropuertos"), ("Other airports in Puerto Rico", "Otros aeropuertos de Puerto Rico"),
    ("Passengers arriving by origin airport, {span}", "Pasajeros que llegan según el aeropuerto de origen, {span}"), ("Coming from", "Llegan desde"), ("Share of the passengers", "Parte de los pasajeros"),
    ("Change from the 12 months before", "Cambio frente a los 12 meses anteriores"),
    # 7 places to stay (js/visitor_places.js)
    ("Endorsed places to stay", "Hospederías endosadas"), ("in {n} municipios", "en {n} municipios"), ("Endorsed rooms", "Habitaciones endosadas"), ("inventory of {m}", "inventario de {m}"),
    ("Non-endorsed places to stay", "Hospederías no endosadas"), ("Municipios with a place on either list", "Municipios con una hospedería en alguna de las listas"), ("of 78", "de 78"),
    ("Endorsed places", "Hospederías endosadas"), ("Non-endorsed places", "Hospederías no endosadas"),
    ("Places to stay by municipio: select a heading to sort", "Hospederías por municipio: seleccione un encabezado para ordenar"), ("Municipio", "Municipio"),
    ("{n} places to stay", "{n} hospederías"), ("Places to stay: name, municipio, kind and rooms", "Hospederías: nombre, municipio, clase y habitaciones"),
    ("Name", "Nombre"), ("List", "Lista"), ("Rooms", "Habitaciones"), ("Not stated", "No se indica"), ("Endorsed", "Endosada"), ("Non-endorsed", "No endosada"),
    ("Hotel", "Hotel"), ("Parador", "Parador"), ("Guest House", "Casa de huéspedes"), ("Bed and Breakfast", "Alojamiento y desayuno"), ("Condo-Hotel", "Condohotel"), ("Hostel", "Hostal"), ("Resort", "Complejo turístico"),
    ("Villa Turística", "Villa turística"), ("Alternative Lodging", "Alojamiento alternativo"), ("Posada", "Posada"), ("Timeshare", "Tiempo compartido"),
    # the report "VE Output" in Fabric: card labels, table titles, columns and rows (the report's words)
    ("Avg Daily Visitor Spend", "Gasto diario promedio del visitante"), ("Total Visitor Spend", "Gasto total de los visitantes"), ("Total Lodging Demand", "Demanda total de alojamiento"), ("not available", "no disponible"),
    ("Visitor Spend Model", "Modelo de gasto de los visitantes"), ("Visitor Spend Model, Puerto Rico, {y}", "Modelo de gasto de los visitantes, Puerto Rico, {y}"), ("Visitor Spend Model, East region, {y}", "Modelo de gasto de los visitantes, región Este, {y}"),
    ("East share of island spend", "Parte del Este en el gasto de la isla"),
    ("Lodging Nights Sold / Demand", "Noches de alojamiento vendidas / demanda"), ("Number of Unique Non-Resident Visitors", "Número de visitantes no residentes únicos"), ("Total Unique Visitor Nights", "Total de noches de visitantes únicos"),
    ("ADR (Average Daily Rate)", "ADR (tarifa diaria promedio)"), ("Add-on Fees & Room Taxes (% of ADR)", "Cargos adicionales e impuestos de habitación (% de la ADR)"), ("ADR Adjusted for Fees & Taxes", "ADR ajustada por cargos e impuestos"),
    ("Visitor Spend - Lodging Daily", "Gasto del visitante - alojamiento diario"), ("Visitor Spend - Non-Lodging Daily", "Gasto del visitante - diario fuera del alojamiento"), ("Total Avg Visitor Spend Daily", "Gasto diario promedio total del visitante"), ("Visitor Spend Total", "Gasto total de los visitantes en el año"),
    ("Hotels and other PRTC Endorsed Properties", "Hoteles y otras propiedades endosadas por la CTPR"), ("Non-Endorsed Lodging Properties", "Hospederías no endosadas"), ("Short Term Rentals", "Alquileres a corto plazo"),
    ("Visiting Friends and Relatives (VFR)", "Visitas a familiares y amigos (VFR)"), ("Day Visitors", "Visitantes de un día"), ("Cruise Ship Stopover Tourism", "Turismo de escala de cruceros"),
    ("Total Job Impact {y}", "Impacto total en empleos {y}"), ("Jobs from Direct Visitor Spend", "Empleos por el gasto directo de los visitantes"), ("Jobs from Local Spending", "Empleos por el gasto local"), ("VE Jobs per $1B of Spend", "Empleos de la economía del visitante por cada $1,000 millones de gasto"),
    ("Jobs by Spend Category", "Empleos por categoría de gasto"), ("Jobs by spend category, {y}", "Empleos por categoría de gasto, {y}"), ("Spend category", "Categoría de gasto"), ("Main Industries (Census)", "Industrias principales (Censo)"),
    ("Labor Share of Spend (measured)", "Parte laboral del gasto (medida)"), ("Sales per Worker", "Ventas por trabajador"), ("Spend {y}", "Gasto {y}"), ("Jobs {y}", "Empleos {y}"), ("Share of jobs {y}", "Parte de los empleos {y}"), ("Visitor economy total", "Total de la economía del visitante"),
    ("Indirect and Induced Jobs {y}", "Empleos indirectos e inducidos {y}"), ("Type", "Tipo"), ("Case", "Caso"), ("Total Jobs", "Total de empleos"), ("Type I", "Tipo I"), ("Type SAM", "Tipo SAM"),
    ("Census Data Used (Puerto Rico, 2022 Economic Census)", "Datos del Censo usados (Puerto Rico, Censo Económico de 2022)"), ("Industry", "Industria"), ("Labor share of sales", "Parte laboral de las ventas"), ("Sales per worker", "Ventas por trabajador"),
    ("Employees in Puerto Rico", "Empleados en Puerto Rico"), ("Model spend and jobs", "Gasto y empleos del modelo"), ("{s} of spend, {j} jobs", "{s} de gasto, {j} empleos"),
    ("Restaurants", "Restaurantes"), ("Hotels and other traveler accommodation", "Hoteles y otros alojamientos para viajeros"), ("Bars and nightclubs", "Barras y clubes nocturnos"), ("Vacation rentals, guesthouses and inns", "Alquileres vacacionales, casas de huéspedes y hospederías"),
    ("Clothing and jewelry stores", "Tiendas de ropa y joyerías"), ("Grocery and convenience stores", "Supermercados y tiendas de conveniencia"), ("Passenger car rental", "Alquiler de automóviles"), ("Sightseeing transport (boats, tours)", "Transporte turístico (botes, excursiones)"),
    ("Tour operators", "Operadores de excursiones"), ("Casino hotels", "Hoteles con casino"), ("Other amusement and recreation", "Otras diversiones y recreación"), ("Gift, book and hobby stores", "Tiendas de regalos, libros y pasatiempos"),
    ("Shuttle and charter transport", "Transporte de enlace y fletado"), ("Transit and ground passenger transport", "Transporte colectivo y terrestre de pasajeros"), ("Personal care services (spa, salon)", "Servicios de cuidado personal (spa, salón)"),
    ("Performing arts and spectator sports", "Artes escénicas y deportes de espectáculo"), ("Golf courses", "Campos de golf"), ("Pharmacies and personal care stores", "Farmacias y tiendas de cuidado personal"),
    ("Convention and trade show organizers", "Organizadores de convenciones y ferias comerciales"), ("Other professional services", "Otros servicios profesionales"), ("Child care services", "Servicios de cuido de niños"), ("Rental and leasing services", "Servicios de alquiler y arrendamiento"),
    ("Other support services", "Otros servicios de apoyo"), ("Health care", "Atención de salud"), ("Gasoline stations", "Gasolineras"), ("Other schools and instruction", "Otras escuelas e instrucción"), ("Museums and historical sites", "Museos y lugares históricos"),
    ("Real estate", "Bienes raíces"), ("Laundry services", "Servicios de lavandería"), ("Transportation, all types", "Transporte, todos los tipos"), ("Other personal services (incl. parking)", "Otros servicios personales (incluye estacionamiento)"),
    ("Gambling (non-hotel)", "Juegos de azar (fuera de hoteles)"), ("Information services", "Servicios de información"), ("Other services", "Otros servicios"),
    ("Total Economic Impact", "Impacto económico total"), ("Contribution to GDP (Less Imports)", "Aportación al PIB (menos importaciones)"), ("Contribution to GNI (Business Ownership Leakage)", "Aportación al PNB (fuga por dueños de negocios)"),
    ("Share of PR GDP", "Parte del PIB de PR"), ("Share of PR GNI", "Parte del PNB de PR"), ("Contribution by lodging type, {y} (estimate)", "Aportación por tipo de alojamiento, {y} (estimado)"), ("Lodging type", "Tipo de alojamiento"),
    ("Direct Spend {y}", "Gasto directo {y}"), ("GDP Contribution {y}", "Aportación al PIB {y}"), ("Retention Range (GNI / GDP)", "Rango de retención (PNB / PIB)"), ("GNI Contribution {y} (low - high)", "Aportación al PNB {y} (bajo - alto)"),
    ("Total Economic Impact ({x}x output, not GDP)", "Impacto económico total ({x}x la producción, no es PIB)"), ("Basis for Retention Range", "Base del rango de retención"), ("Total visitor economy", "Total de la economía del visitante"),
    ("low: only pay, benefits, tips and taxes stay (Census 2022, Planning Board 2017); high: all value added stays", "bajo: solo se quedan la paga, los beneficios, las propinas y los impuestos (Censo 2022, Junta de Planificación 2017); alto: se queda todo el valor añadido"),
    ("same low-end ratio as visitor spending (no item data for resident spend); direct value added only", "la misma razón del extremo bajo que el gasto de los visitantes (no hay datos por partida del gasto de los residentes); solo valor añadido directo"),
    ("total GNI over total GDP, low and high", "PNB total entre PIB total, bajo y alto"),
    ("Summary and Puerto Rico GDP and GNI", "Resumen y PIB y PNB de Puerto Rico"), ("Measure", "Medida"), ("Note", "Nota"),
    ("Total economic impact", "Impacto económico total"), ("Share of Puerto Rico GDP", "Parte del PIB de Puerto Rico"), ("Share of Puerto Rico GNI", "Parte del PNB de Puerto Rico"),
    ("Reference: GNI at Puerto Rico's economy-wide GNI to GDP ratio", "Referencia: PNB a la razón entre PNB y PIB de toda la economía de Puerto Rico"),
    ("Puerto Rico GDP, 2025 (latest published, FRED)", "PIB de Puerto Rico, 2025 (último publicado, FRED)"), ("Puerto Rico GNI, 2025 (latest published, FRED)", "PNB de Puerto Rico, 2025 (último publicado, FRED)"),
    ("Ceiling: official value added of tourism-related industries, FY2024", "Techo: valor añadido oficial de las industrias relacionadas con el turismo, año fiscal 2024"),
    ("visitor spend x 1.67 output multiplier, plus resident spend: sales supported, not GDP", "gasto de los visitantes x multiplicador de producción de 1.67, más el gasto de los residentes: ventas sostenidas, no es PIB"),
    ("visitors: direct and supply chain (74.1%); residents: direct only (35.9%)", "visitantes: directo y cadena de suministro (74.1%); residentes: solo directo (35.9%)"),
    ("GDP x 67.7%; likely low for tourism (the ratio reflects manufacturing profits that leave)", "PIB x 67.7%; probablemente bajo para el turismo (la razón refleja ganancias de la manufactura que salen)"),
    ("all users, not only visitors", "todos los usuarios, no solo los visitantes"),
]
for en, es in JS:
    t(en, es)


def build():
    D = json.loads((ROOT / "site" / "data" / "visitor_economy.json").read_text(encoding="utf-8"))
    y0, y1 = D["annual"]["years"][0], D["annual"]["years"][-1]
    heat = (ROOT / "site" / "urban-heat.html").read_text(encoding="utf-8")
    ver = lambda name: re.search(re.escape(name) + r"\?v=(\d+)", heat).group(1)   # noqa: E731
    I18N_V = 78   # the ?v= of js/i18n.js also versions this page's Spanish bundle: raise it when the page's strings change (docs/i18n.md, rule 12)
    icons = sorted(set(re.search(r"icon_names=([a-z0-9_,]+)", heat).group(1).split(",")) | {"info", "school", "show_chart", "groups", "open_in_new", "account_tree", "dark_mode", "explore", "grid_view", "light_mode", "menu_book", "table_view", "luggage", "hotel", "pin_drop", "work", "account_balance", "payments", "flight_land", "location_city"})
    title = t("Knowledge Area · Visitor economy", "Área de conocimiento · Economía del visitante")

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{t("How many visitors come to Puerto Rico, where they stay, what they spend and the jobs that spending supports, by year, from Foundation for Puerto Rico's Visitor Economy Performance model.", "Cuántos visitantes llegan a Puerto Rico, dónde se alojan, cuánto gastan y los empleos que ese gasto sostiene, por año, según el modelo de Desempeño de la Economía del Visitante de Foundation for Puerto Rico.")}">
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
<link rel="stylesheet" href="css/visitor_economy.css?v=15">
<link rel="stylesheet" href="css/chat.css?v={ver("css/chat.css")}">
<link rel="stylesheet" href="css/ws.css?v=8">
<script src="js/i18n.js?v={max(int(ver("js/i18n.js")), I18N_V)}" data-page="visitoreconomy"></script>
</head>
<body class="research">
<a class="skip" href="#now">{t("Skip to the content", "Ir al contenido")}</a>
<header class="topbar">
  <a class="logo" href="index.html" title="{t("PR Data Observatory home", "Inicio del Observatorio de Datos de PR")}"><img src="img/fpr-logo.png" alt="{t("Foundation for Puerto Rico. PR Data Observatory home", "Foundation for Puerto Rico. Inicio del Observatorio de Datos de PR")}"></a>
  <div class="brand"><b>{title}</b><span>{t("Visitors, their spending and the jobs it supports", "Los visitantes, su gasto y los empleos que sostiene")}</span></div>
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
  <span class="ka-tabs" role="group" aria-label="{t("Knowledge Area", "Área de conocimiento")}" data-ka="visitoreconomy"></span><span class="ka-sep" aria-hidden="true"></span>
  <a href="#now">{t("Now", "Ahora")}</a><a href="#trend">{t("Over time", "En el tiempo")}</a><a href="#stay">{t("Where they stay", "Dónde se alojan")}</a><a href="#spend">{t("A day's spending", "El gasto de un día")}</a><a href="#regions">{t("By region", "Por región")}</a><a href="#east">{t("East study", "Estudio del Este")}</a><a href="#jobs">{t("Jobs", "Empleos")}</a><a href="#air">{t("By air", "Por aire")}</a><a href="#lodging">{t("Places to stay", "Lugares para hospedarse")}</a><a href="#gdp" hidden>{t("GDP and GNI", "PIB y PNB")}</a><a href="#method">{t("Method", "Método")}</a><a href="#sources">{t("Sources", "Fuentes")}</a>
</nav>

<main class="page">
  <div class="note caution review-note" role="note" data-ka-note></div>

  <section class="hero" id="now">
    <div class="eyebrow">{t("Knowledge Area · Economy", "Área de conocimiento · Economía")}</div>
    <h1>{t("Puerto Rico's visitor economy: who comes, what they spend and the jobs it supports", "La economía del visitante en Puerto Rico: quiénes llegan, cuánto gastan y los empleos que sostiene")}</h1>
    <p class="lede">{t(f"The results of Foundation for Puerto Rico's Visitor Economy Performance model for {y0} to {y1}: visitors who do not live in Puerto Rico, the nights they stay, what they pay for lodging and for everything else, and the workers that spending supports.", f"Los resultados del modelo de Desempeño de la Economía del Visitante de Foundation for Puerto Rico de {y0} a {y1}: los visitantes que no viven en Puerto Rico, las noches que se quedan, lo que pagan por alojamiento y por todo lo demás, y los trabajadores que ese gasto sostiene.")}</p>
    <p class="pm-small" id="veRead" data-t="skip"></p>
    <div class="pm-controls" id="veYear" data-t="skip"></div>
    <h2 class="ve-h3" id="veTilesTitle" data-t="skip"></h2>
    <div class="ve-tiles fb-cards" id="veTiles" data-t="skip"></div>
    <div id="veMatrix" data-t="skip"></div>
    <p class="pm-small">{t("A dash means the model has no figure there: cruise passengers and day visitors have no lodging nights or room rate, and a rate has no total.", "Una raya significa que el modelo no tiene cifra ahí: los pasajeros de crucero y los visitantes de un día no tienen noches de alojamiento ni tarifa, y una tarifa no tiene total.")}</p>
    <p class="pm-p" id="veNow" data-t="skip" aria-live="polite"></p>
    <div class="note caution"><b>{t("These are estimates.", "Estas cifras son estimados.")}</b> {t("No one counts every visitor or every dollar. The model starts from measured figures, such as hotel nights sold, rental nights booked and room rates, and adds assumptions, such as how many people share a room and what a visitor spends in a day. The latest year is a projection until its twelve months are in.", "Nadie cuenta a cada visitante ni cada dólar. El modelo parte de cifras medidas, como las noches de hotel vendidas, las noches de alquiler reservadas y las tarifas de habitación, y agrega supuestos, como cuántas personas comparten una habitación y cuánto gasta un visitante en un día. El año más reciente es una proyección hasta que estén sus doce meses.")}</div>
    <div class="note ve-cite" id="veCite" data-t="skip"></div>
  </section>

  <section class="block" id="trend">
    <h2><span class="ms-icon" aria-hidden="true">show_chart</span>{t("1 · Visitors and spending over time", "1 · Visitantes y gasto en el tiempo")}</h2>
    <div class="card pm-chart ve-chart ve-trend">
      <h3>{t("PR Visitor Economy - Overnight Visitor Arrivals & Spend", "Economía del visitante de PR - Llegadas de visitantes que pernoctan y gasto")}</h3>
      <p class="sub">{t("Non-Resident Overnight Visitors & Non-Resident Visitor Spending from 2014-2025 with Projections through 2030", "Visitantes no residentes que pernoctan y gasto de los visitantes no residentes de 2014 a 2025, con proyecciones hasta 2030")}</p>
      <div id="veTrend" data-t="skip"></div>
      <ul class="vt-legend"><li><i class="b"></i><span>{t("Non-Resident Overnight Visitors", "Visitantes no residentes que pernoctan")}</span></li><li><i class="b p"></i><span>{t("Non-Resident Overnight Visitors (Projection)", "Visitantes no residentes que pernoctan (proyección)")}</span></li><li><i class="l"></i><span>{t("Non-Resident Visitor Spending", "Gasto de los visitantes no residentes")}</span></li><li><i class="l p"></i><span>{t("Non-Resident Visitor Spending (Projection)", "Gasto de los visitantes no residentes (proyección)")}</span></li></ul>
      <div class="ve-slicers"><div id="veGs" data-t="skip"></div><div id="veGv" data-t="skip"></div></div>
      <p class="ve-foot">{t("Dashed line and light bars are projections. 2024 and 2025 are from the VEP lodging model. 2026 combines actual demand months with projected months and the observed 2026 spend prices. From 2027 the projection grows the 2026 value by the growth rates selected above (visitors and spend). 2014 to 2023 are from the Excel model (spend from Tourism Economics).", "La línea entrecortada y las barras claras son proyecciones. 2024 y 2025 vienen del modelo de alojamiento del VEP. 2026 combina meses de demanda reales con meses proyectados y los precios de gasto observados en 2026. Desde 2027 la proyección aumenta el valor de 2026 según las tasas de crecimiento seleccionadas arriba (visitantes y gasto). De 2014 a 2023 vienen del modelo en Excel (gasto de Tourism Economics).")}</p>
    </div>
    <p class="sr-only" id="veTrendRead" data-t="skip" aria-live="polite"></p>
    <details class="hc-more"><summary>{t("See the figures as a table", "Ver las cifras en una tabla")}</summary><div class="card pm-tablebox" id="veTrendTable" data-t="skip"></div></details>
    <div class="note caution"><b>{t("Two methods in one series.", "Dos métodos en una misma serie.")}</b> {t("Up to 2023 the figures are earlier estimates, with spending from Tourism Economics. From 2024 they come from FPR's model, which also counts visitors who stay with family or friends and in short-term rentals. Part of the rise between 2023 and 2024 is the change of method.", "Hasta 2023 las cifras son estimados anteriores, con el gasto de Tourism Economics. Desde 2024 vienen del modelo de FPR, que también cuenta a los visitantes que se quedan con familiares o amigos y en alquileres a corto plazo. Parte del aumento entre 2023 y 2024 es el cambio de método.")}</div>
    <div class="note caution"><b>{t("Do not compare spending in 2026 with 2025.", "No compare el gasto de 2026 con el de 2025.")}</b> {t("In 2026 the model began to use observed hotel prices and better ranges of what visitors spend. A difference between the two years can come from the better data, not from visitors spending more or less. That is why this page does not show the change from one year to the next in the model's figures.", "En 2026 el modelo empezó a usar precios de hotel observados y mejores rangos de lo que gastan los visitantes. Una diferencia entre los dos años puede venir de los mejores datos, y no de que los visitantes gasten más o menos. Por eso esta página no muestra el cambio de un año al siguiente en las cifras del modelo.")}</div>
  </section>

  <section class="block" id="stay">
    <h2><span class="ms-icon" aria-hidden="true">hotel</span>{t("2 · Where visitors stay, and what they spend", "2 · Dónde se alojan los visitantes y cuánto gastan")}</h2>
    <p class="pm-p">{t("The model follows five groups of visitors by where they sleep. A hotel guest and a visitor staying with family spend very different amounts, so the mix of groups matters as much as the number of visitors.", "El modelo sigue a cinco grupos de visitantes según dónde duermen. Un huésped de hotel y un visitante que se queda con su familia gastan cantidades muy distintas, así que la mezcla de grupos importa tanto como el número de visitantes.")}</p>
    <div class="ve-grid2">
      <div class="card ve-card"><h3 id="veStayTitle" data-t="skip"></h3><p class="pm-small">{t("Each group's part of all visitor spending in the year.", "La parte de cada grupo en todo el gasto de los visitantes del año.")}</p><div id="veSplit" data-t="skip"></div></div>
      <div class="card ve-card"><h3>{t("Where non-resident visitors stay", "Dónde se alojan los visitantes no residentes")}</h3><p class="pm-small">{t("Each group's part of the visitors who stay at least one night.", "La parte de cada grupo entre los visitantes que se quedan al menos una noche.")}</p><div id="veSplitV" data-t="skip"></div></div>
    </div>
    <div class="card ve-card" style="margin-top:12px"><h3>{t("What one visitor spends in a day", "Lo que gasta un visitante en un día")}</h3><p class="pm-small">{t("Dollars per visitor per day: the lodging, shared among the people in the room, and everything else, such as food, transport, tours and shopping.", "Dólares por visitante por día: el alojamiento, repartido entre las personas de la habitación, y todo lo demás, como comida, transporte, excursiones y compras.")}</p><div id="veDaily" data-t="skip"></div></div>
  </section>

  <section class="block" id="spend">
    <h2><span class="ms-icon" aria-hidden="true">payments</span>{t("3 · What a visitor spends on in a day", "3 · En qué gasta un visitante en un día")}</h2>
    <p class="pm-p">{t("The average day of a visitor who stays overnight, split by what the money goes to. It is an average over all the groups of section 2, weighted by their nights.", "El día promedio de un visitante que pernocta, dividido según a qué va el dinero. Es un promedio de todos los grupos de la sección 2, ponderado por sus noches.")}</p>
    <h3 class="ve-h3" id="veSpendTitle" data-t="skip"></h3>
    <p class="pm-p" id="veSpendRead" data-t="skip" aria-live="polite"></p>
    <div class="card pm-tablebox" id="veSpend" data-t="skip"></div>
    <div class="note caution"><b>{t("How to read the categories.", "Cómo leer las categorías.")}</b> {t("The model prices a basket of things visitors buy, such as a restaurant meal, a tour or a taxi ride, and how likely a visitor is to buy each one. Some prices are observed each month and the others are carried from the year before with inflation.", "El modelo le pone precio a una canasta de cosas que compran los visitantes, como una comida en restaurante, una excursión o un viaje en taxi, y a la probabilidad de que un visitante compre cada una. Algunos precios se observan cada mes y los demás se traen del año anterior con la inflación.")}</div>
  </section>

  <section class="block" id="regions">
    <h2><span class="ms-icon" aria-hidden="true">pin_drop</span>{t("4 · By tourism region", "4 · Por región turística")}</h2>
    <p class="pm-p">{t("Puerto Rico's figures, split among the seven tourism regions of the Puerto Rico Tourism Company. For each group of visitors, a region gets a part of the island's figure: its part of the endorsed rooms for hotel guests, its part of the non-endorsed rooms for guests of small inns and, until better data exist, a proxy for short-term rentals and for stays with family or friends. Select a region on the map or in the list to see its profile.", "Las cifras de Puerto Rico, repartidas entre las siete regiones turísticas de la Compañía de Turismo de Puerto Rico. Para cada grupo de visitantes, una región recibe una parte de la cifra de la isla: su parte de las habitaciones endosadas para los huéspedes de hotel, su parte de las habitaciones no endosadas para los huéspedes de hospederías pequeñas y, hasta que haya mejores datos, un indicador sustituto para los alquileres a corto plazo y para las estadías con familiares o amigos. Seleccione una región en el mapa o en la lista para ver su perfil.")}</p>
    <p class="pm-p">{t("This section has two parts. The first compares the seven regions with one method, and its figures are estimates. The second is the East study, which has the official figures for the East.", "Esta sección tiene dos partes. La primera compara las siete regiones con un mismo método, y sus cifras son estimados. La segunda es el estudio del Este, que tiene las cifras oficiales del Este.")}</p>
    <h3 class="ve-h3 vr-part">{t("The seven regions compared: estimates", "Comparación de las siete regiones: estimados")}</h3>
    <div class="pm-controls" id="vrStat" data-t="skip"></div>
    <div class="vr-top">
      <div class="card ve-card vr-map"><h3 id="vrMapTitle" data-t="skip"></h3><div id="vrMap" data-t="skip"></div><p class="vr-legend" id="vrLegend" data-t="skip"></p></div>
      <div class="card ve-card"><h3>{t("The seven regions, largest first", "Las siete regiones, de mayor a menor")}</h3><p class="pm-small">{t("Select a region to see its profile below.", "Seleccione una región para ver su perfil abajo.")}</p><div class="vr-rank" id="vrRank" data-t="skip"></div></div>
    </div>
    <h3 class="ve-h3 vr-h" id="vrTitle" data-t="skip" aria-live="polite"></h3>
    <p class="pm-small" id="vrMunis" data-t="skip"></p>
    <div class="note vr-official" id="vrOfficial" data-t="skip" hidden></div>
    <div class="ve-tiles vr-tiles" id="vrTiles" data-t="skip"></div>
    <div class="note ve-cite" id="vrCite" data-t="skip"></div>
    <div class="card ve-card"><h3>{t("Who spends in the region", "Quiénes gastan en la región")}</h3><p class="pm-small">{t("Each group's part of the visitor spending in the region.", "La parte de cada grupo en el gasto de los visitantes en la región.")}</p><div id="vrSplit" data-t="skip"></div></div>
    <h3 class="ve-h3" style="margin-top:16px">{t("What the estimate rests on", "En qué se basa el estimado")}</h3>
    <p class="pm-small">{t("For each group: what it spends in the region, the region's part of what that group spends in Puerto Rico, and the measure the model splits the island's figure by. A proxy takes the place of data that do not exist yet by region.", "Para cada grupo: lo que gasta en la región, la parte de la región en lo que ese grupo gasta en Puerto Rico, y la medida con la que el modelo reparte la cifra de la isla. Un indicador sustituto ocupa el lugar de datos que todavía no existen por región.")}</p>
    <div class="card pm-tablebox" id="vrBasis" data-t="skip"></div>
    <details class="hc-more"><summary>{t("See all the figures of the region", "Ver todas las cifras de la región")}</summary><div class="card pm-tablebox" id="vrMatrix" data-t="skip"></div></details>
    <details class="hc-more"><summary>{t("See the seven regions side by side", "Ver las siete regiones una al lado de la otra")}</summary><div class="card pm-tablebox" id="vrAll" data-t="skip"></div></details>
    <div class="note caution"><b>{t("How to read the regions.", "Cómo leer las regiones.")}</b> {t("This is a first estimate. Every region uses the island's averages: the nights of a stay, the people in a room, the part of the guests who do not live in Puerto Rico and the spending per day of each group. So the average stay and the spending per day differ between regions only because each region has a different mix of groups. The seven regions add up to the figures of Puerto Rico.", "Este es un primer estimado. Todas las regiones usan los promedios de la isla: las noches de una estadía, las personas por habitación, la parte de los huéspedes que no viven en Puerto Rico y el gasto por día de cada grupo. Por eso la estadía promedio y el gasto por día cambian entre regiones solo porque cada región tiene una mezcla distinta de grupos. Las siete regiones suman las cifras de Puerto Rico.")}</div>
    <div class="note"><b>{t("What the regional figures still lack.", "Lo que todavía les falta a las cifras regionales.")}</b> {t("Room counts for 19 of the 109 non-endorsed places. Rental nights by municipio. Where visitors who stay with family or friends sleep. Visitors who spend the day in one region and sleep in another. The length of stay, the room rates and the part of non-resident guests of each region. Cruise passengers by port. When one of these arrives, it fills a gap or replaces a proxy or an island average, and the figures of every region change.", "El conteo de habitaciones de 19 de las 109 hospederías no endosadas. Las noches de alquiler por municipio. Dónde duermen los visitantes que se quedan con familiares o amigos. Los visitantes que pasan el día en una región y duermen en otra. La duración de la estadía, las tarifas de habitación y la parte de huéspedes no residentes de cada región. Los pasajeros de crucero por puerto. Cuando llegue uno de estos datos, llenará un vacío o reemplazará un indicador sustituto o un promedio de la isla, y cambiarán las cifras de todas las regiones.")}</div>
    <div class="vr-east" id="east"><h3 class="ve-h3 vr-part">{t("The East study: the official figures for the East", "El estudio del Este: las cifras oficiales del Este")}</h3>
      <p class="pm-p">{t("FPR's official figures for the East come from this separate study of its 15 municipios, which are the same as the tourism region Porta del Mar. It has its own inputs: the East's share of rooms and of short-term rentals, shorter hotel stays, and visitors who come for the day and sleep elsewhere on the island.", "Las cifras oficiales de FPR para el Este salen de este estudio aparte de sus 15 municipios, que son los mismos de la región turística Porta del Mar. Tiene sus propios insumos: la parte del Este en las habitaciones y en los alquileres a corto plazo, estadías de hotel más cortas, y visitantes que llegan por el día y duermen en otra parte de la isla.")}</p>
      <h3 class="ve-h3" id="veRegTitle" data-t="skip"></h3>
      <div class="ve-tiles fb-cards" id="veRegTiles" data-t="skip"></div>
      <div id="veRegMatrix" data-t="skip"></div>
      <div class="note ve-cite" id="veRegCite" data-t="skip"></div>
      <h3 class="ve-h3 vr-h" id="vrTwoTitle" data-t="skip"></h3>
      <div class="card pm-tablebox" id="vrTwo" data-t="skip"></div>
      <div class="note"><b>{t("Why the two sets differ.", "Por qué los dos grupos de cifras son distintos.")}</b> {t("They use different methods, so neither is an error in the other. The study gives the East its own length of stay, its own part of non-resident guests and its own hotel rates, and it counts day visitors. The estimate divides the island's figures among the seven regions with the island's averages, so that the regions add up to Puerto Rico, and it has no day visitors. The totals can be close even when the groups are far apart, because differences in opposite directions cancel out.", "Usan métodos distintos, así que una cifra no es un error de la otra. El estudio le da al Este su propia duración de estadía, su propia parte de huéspedes no residentes y sus propias tarifas de hotel, y cuenta a los visitantes de un día. El estimado reparte las cifras de la isla entre las siete regiones con los promedios de la isla, para que las regiones sumen a Puerto Rico, y no tiene visitantes de un día. Los totales pueden ser parecidos aunque los grupos sean muy distintos, porque las diferencias en direcciones opuestas se cancelan.")}</div>
      <div class="note"><b>{t("The East's share of the island.", "La parte del Este en la isla.")}</b> {t("The figures for Puerto Rico have no separate count of visitors who sleep in one region and spend the day in another. The study's share includes what they spend in the East, so the share without them is shown as well.", "Las cifras de Puerto Rico no cuentan aparte a los visitantes que duermen en una región y pasan el día en otra. La parte del estudio incluye lo que gastan en el Este, y por eso se muestra también la parte sin ellos.")}</div>
      <div class="ve-grid2">
        <div class="card ve-card"><h3>{t("Who spends in the East", "Quiénes gastan en el Este")}</h3><p class="pm-small">{t("Each group's part of the visitor spending in the East.", "La parte de cada grupo en el gasto de los visitantes en el Este.")}</p><div id="veRegSplit" data-t="skip"></div></div>
        <div class="card ve-card"><h3>{t("The East's part of the island, by group", "La parte del Este en la isla, por grupo")}</h3><p class="pm-small">{t("Of what each group spends in Puerto Rico, the part spent in the East.", "De lo que cada grupo gasta en Puerto Rico, la parte que se gasta en el Este.")}</p><div id="veRegShare" data-t="skip"></div></div>
      </div>
      <div class="note caution"><b>{t("How to read the East.", "Cómo leer el Este.")}</b> {t("Day visitors count in the East's visitors and spending but not in its nights. Nights with family or friends and the number of day visitors are held as estimates, not measured. The latest year scales the East's previous year by the island's change for each group, except the hotel rates, which are the East's own, and the number of day visitors, which is a projection.", "Los visitantes de un día cuentan en los visitantes y en el gasto del Este, pero no en sus noches. Las noches con familiares o amigos y el número de visitantes de un día se mantienen como estimados, no como medidas. El año más reciente ajusta el año anterior del Este según el cambio de la isla en cada grupo, excepto las tarifas de hotel, que son las del Este, y el número de visitantes de un día, que es una proyección.")}</div>
      <p class="pm-small"><a href="profile.html?region=ersv">{t("Open the regional profile of the East: its 15 municipios", "Abrir el perfil regional del Este: sus 15 municipios")}</a></p>
    </div>
  </section>

  <section class="block" id="jobs">
    <h2><span class="ms-icon" aria-hidden="true">work</span>{t("5 · The jobs that spending supports", "5 · Los empleos que ese gasto sostiene")}</h2>
    <p class="pm-p">{t("Each thing visitors spend on is matched to an industry. The spending, divided by that industry's sales for each worker in Puerto Rico, gives the workers it supports. The count is of people on a payroll, full-time and part-time.", "Cada cosa en la que gastan los visitantes se asocia con una industria. El gasto, dividido entre las ventas por trabajador de esa industria en Puerto Rico, da los trabajadores que sostiene. Se cuentan las personas en nómina, a tiempo completo y a tiempo parcial.")}</p>
    <div class="note"><b>{t("For Puerto Rico only.", "Solo para Puerto Rico.")}</b> {t("The model calculates the jobs from the island's visitor spending. It has no jobs figure for the East or for any other region, and the East study's day visitors are not part of the calculation.", "El modelo calcula los empleos con el gasto de los visitantes de toda la isla. No tiene una cifra de empleos del Este ni de otra región, y los visitantes de un día del estudio del Este no son parte del cálculo.")}</div>
    <h3 class="ve-h3" id="veJobsTitle" data-t="skip"></h3>
    <div class="ve-tiles fb-cards" id="veJobTiles" data-t="skip"></div>
    <div id="veJobs" data-t="skip"></div>
    <div class="fb-grid2"><div id="veMult" data-t="skip"></div><div id="veCensus" data-t="skip"></div></div>
    <p class="ve-foot fb-foot">{t("How it is built: each spend item is matched to an industry. Jobs = model spend divided by that industry's sales per worker in Puerto Rico (U.S. Census Bureau, 2022 Economic Census of Island Areas). This counts workers on payroll, full-time and part-time. Labor share = payroll plus employer-paid benefits, divided by sales, measured by the Census; tips are counted as paid fully to workers and add no workers. Short-term rentals use the Census group for vacation rentals and inns, not the one for hotels (the table shows both labor shares). The Census covers businesses with employees only, so self-employed people and contractors are not counted and the result is a floor. Method changed November 18, 2026: before, the page used assumed labor shares from the Excel jobs model and BLS wages (96,641 jobs for 2026). Jobs from local spending are still held at the Excel 2024 value (26,920), which used the earlier assumed shares; it is under review. Total job impact = jobs from visitor spending + jobs from local spending. The multiplier table adds indirect and induced jobs.", "Cómo se calcula: cada partida de gasto se asocia con una industria. Empleos = gasto del modelo dividido entre las ventas por trabajador de esa industria en Puerto Rico (Negociado del Censo de EE. UU., Censo Económico de las Áreas Insulares de 2022). Se cuentan los trabajadores en nómina, a tiempo completo y a tiempo parcial. Parte laboral = nómina más beneficios pagados por el patrono, dividida entre las ventas, según la mide el Censo; las propinas se cuentan como pagadas por completo a los trabajadores y no agregan trabajadores. Los alquileres a corto plazo usan el grupo del Censo de alquileres vacacionales y hospederías, no el de hoteles (la tabla muestra la parte laboral de ambos). El Censo cubre solo negocios con empleados, así que las personas que trabajan por cuenta propia y los contratistas no se cuentan y el resultado es un mínimo. El método cambió el 18 de noviembre de 2026: antes, la página usaba partes laborales supuestas del modelo de empleos en Excel y salarios del BLS (96,641 empleos para 2026). Los empleos por el gasto local se mantienen en el valor de Excel de 2024 (26,920), que usó las partes supuestas anteriores; está en revisión. Impacto total en empleos = empleos por el gasto de los visitantes + empleos por el gasto local. La tabla de multiplicadores agrega los empleos indirectos e inducidos.")}</p>
    <div class="note caution"><b>{t("How to read the jobs.", "Cómo leer los empleos.")}</b> {t("This is an estimate, not a count of workers. The Census covers businesses with employees, so self-employed people and contractors, such as many drivers, guides, musicians and rental hosts, are left out: the result is a floor. Jobs supported by residents' spending are an earlier estimate, from 2024, that is under review; the total of workers includes them.", "Esto es un estimado, no un conteo de trabajadores. El Censo cubre los negocios con empleados, así que las personas que trabajan por cuenta propia y los contratistas, como muchos choferes, guías, músicos y anfitriones de alquileres, quedan fuera: el resultado es un mínimo. Los empleos que sostiene el gasto de los residentes son un estimado anterior, de 2024, que está en revisión; el total de trabajadores los incluye.")}</div>
  </section>

  <section class="block" id="air">
    <h2><span class="ms-icon" aria-hidden="true">flight_land</span>{t("6 · Arriving by air", "6 · Llegadas por aire")}</h2>
    <p class="pm-p">{t("Passengers who land in Puerto Rico each month, by the airport where they land and the airport they come from. Airlines report these figures to the US Bureau of Transportation Statistics. They count every passenger on a flight: visitors, and residents coming home.", "Los pasajeros que aterrizan en Puerto Rico cada mes, según el aeropuerto donde aterrizan y el aeropuerto del que vienen. Las aerolíneas informan estas cifras a la Oficina de Estadísticas de Transporte de EE. UU. Cuentan a todos los pasajeros de un vuelo: visitantes y residentes que regresan a casa.")}</p>
    <div class="pm-controls"><label>{t("Airport", "Aeropuerto")} <select id="vaAirport"></select></label></div>
    <div class="ve-tiles" id="vaTiles" data-t="skip"></div>
    <div class="card pm-chart ve-chart"><h3 class="ve-h3">{t("Passengers arriving each month", "Pasajeros que llegan cada mes")}</h3><div id="vaChart" data-t="skip"></div></div>
    <h3 class="ve-h3" style="margin-top:14px"><span>{t("Where they come from", "De dónde vienen")}</span> · <span id="vaSpan" data-t="skip"></span></h3>
    <div class="card pm-tablebox" id="vaOrigins" data-t="skip"></div>
    <div class="note caution"><b>{t("How to read the arrivals.", "Cómo leer las llegadas.")}</b> {t("The origin is the airport of the last flight, not where the trip began: a traveler from Denver who changes planes in Miami counts as coming from Miami. For all of Puerto Rico, flights between airports of the island are left out. An origin with less than 0.5% of an airport's passengers is counted in Other airports. The latest months can rise as airlines file late reports.", "El origen es el aeropuerto del último vuelo, no donde empezó el viaje: una persona que viaja desde Denver y cambia de avión en Miami cuenta como llegada desde Miami. Para todo Puerto Rico se dejan fuera los vuelos entre aeropuertos de la isla. Un origen con menos del 0.5% de los pasajeros de un aeropuerto se cuenta en Otros aeropuertos. Los meses más recientes pueden subir cuando las aerolíneas entregan informes tardíos.")}</div>
  </section>

  <section class="block" id="lodging">
    <h2><span class="ms-icon" aria-hidden="true">location_city</span>{t("7 · Places to stay", "7 · Hospederías")}</h2>
    <p class="pm-p">{t("Two lists of hotels, paradores, guest houses and similar lodging. Endorsed lodging is the Puerto Rico Tourism Company's room inventory, with the rooms of each place. Non-endorsed lodging is a list Foundation for Puerto Rico keeps of hotels and inns outside that inventory; its room counts are not shown. Short-term rentals are in neither list.", "Dos listas de hoteles, paradores, casas de huéspedes y hospederías similares. Las hospederías endosadas son el inventario de habitaciones de la Compañía de Turismo de Puerto Rico, con las habitaciones de cada lugar. Las no endosadas son una lista que mantiene Foundation for Puerto Rico de hoteles y hospederías fuera de ese inventario; sus conteos de habitaciones no se muestran. Los alquileres a corto plazo no están en ninguna de las dos listas.")}</p>
    <div class="ve-tiles" id="vlTiles" data-t="skip"></div>
    <div class="card ve-card"><h3>{t("The ten municipios with the most endorsed rooms", "Los diez municipios con más habitaciones endosadas")}</h3><p class="pm-small">{t("Rooms, and each municipio's part of all endorsed rooms.", "Habitaciones, y la parte de cada municipio en todas las habitaciones endosadas.")}</p><div id="vlTop" data-t="skip"></div></div>
    <h3 class="ve-h3" style="margin-top:14px">{t("By municipio", "Por municipio")}</h3>
    <div class="card pm-tablebox" id="vlMuni" data-t="skip"></div>
    <h3 class="ve-h3" style="margin-top:14px">{t("The list", "La lista")}</h3>
    <div class="pm-controls"><label>{t("Find a name or a municipio", "Busque un nombre o un municipio")} <input class="ve-find" id="vlQ" type="search" autocomplete="off"></label><label>{t("Show", "Mostrar")} <select id="vlWhich"><option value="all">{t("Both lists", "Las dos listas")}</option><option value="end">{t("Endorsed only", "Solo endosadas")}</option><option value="non">{t("Non-endorsed only", "Solo no endosadas")}</option></select></label><span id="vlCount" data-t="skip" aria-live="polite"></span></div>
    <div class="card pm-tablebox" id="vlList" data-t="skip"></div>
    <div class="note caution"><b>{t("How to read the lists.", "Cómo leer las listas.")}</b> {t("The endorsed inventory is the Tourism Company's, as of the month shown. The non-endorsed list is not a census: it holds the places the model follows, and a municipio with none on it may still have lodging. One place on it has no municipio stated.", "El inventario endosado es el de la Compañía de Turismo, al mes indicado. La lista de no endosadas no es un censo: contiene los lugares que el modelo sigue, y un municipio que no tiene ninguno en ella puede tener hospederías. Un lugar de la lista no indica municipio.")}</div>
  </section>

  <section class="block" id="gdp" hidden>
    <h2><span class="ms-icon" aria-hidden="true">account_balance</span>{t("8 · Contribution to GDP and GNI", "8 · Aportación al PIB y al PNB")}</h2>
    <p class="pm-p">{t("Of what visitors and residents spend, the part that becomes income produced in Puerto Rico (GDP) and the part that stays with its residents (GNI). GNI is a range, because no source says who owns each business.", "De lo que gastan los visitantes y los residentes, la parte que se convierte en ingreso producido en Puerto Rico (PIB) y la parte que se queda con sus residentes (PNB). El PNB es un rango, porque ninguna fuente dice quién es dueño de cada negocio.")}</p>
    <div class="ve-tiles fb-cards" id="veGdpTiles" data-t="skip"></div>
    <div id="veGdp" data-t="skip"></div>
    <div id="veGdpSum" data-t="skip"></div>
    <p class="ve-foot fb-foot">{t("GDP counts value added only. Visitor spending: spend x 74.1% (value added at the businesses visitors use and at their local suppliers; Planning Board input-output matrix 2017, 109 industries; imports add nothing). Resident spending: spend x 35.9% (direct only). GNI is the part of GDP that stays with Puerto Rico residents. Low = only workers and government keep income: pay, benefits and tips at the businesses visitors use (2022 Economic Census), pay at their local suppliers and net taxes on production (Planning Board 2017). High = all value added stays. Puerto Rico's economy-wide ratio of GNI to GDP (67.7%) falls inside the range and is shown in the summary for reference; it reflects manufacturing profits that leave the island, so it is likely low for tourism. Total economic impact is a separate sales measure (1.67x output multiplier). Ceiling check: official value added of accommodation, food, retail, transport and arts industries in FY2024 is $13.5B (all users). Method changed November 18, 2026: before, GDP was a range from 47.0% (direct only) to 74.1%, and the GNI low end counted wages only.", "El PIB cuenta solo el valor añadido. Gasto de los visitantes: gasto x 74.1% (valor añadido en los negocios que usan los visitantes y en sus suplidores locales; matriz de insumo-producto de la Junta de Planificación de 2017, 109 industrias; las importaciones no agregan nada). Gasto de los residentes: gasto x 35.9% (solo directo). El PNB es la parte del PIB que se queda con los residentes de Puerto Rico. Bajo = solo los trabajadores y el gobierno se quedan con ingreso: paga, beneficios y propinas en los negocios que usan los visitantes (Censo Económico de 2022), paga en sus suplidores locales e impuestos netos a la producción (Junta de Planificación, 2017). Alto = todo el valor añadido se queda. La razón entre el PNB y el PIB de toda la economía de Puerto Rico (67.7%) cae dentro del rango y se muestra en el resumen como referencia; refleja ganancias de la manufactura que salen de la isla, así que probablemente es baja para el turismo. El impacto económico total es una medida aparte de ventas (multiplicador de producción de 1.67x). Comprobación de techo: el valor añadido oficial de las industrias de alojamiento, comida, comercio al detal, transporte y artes en el año fiscal 2024 es de $13,500 millones (todos los usuarios). El método cambió el 18 de noviembre de 2026: antes, el PIB era un rango de 47.0% (solo directo) a 74.1%, y el extremo bajo del PNB contaba solo salarios.")}</p>
  </section>

  <section class="block" id="method">
    <h2><span class="ms-icon" aria-hidden="true">info</span>{t("Method", "Método")}</h2>
    <div class="note"><b>{t("From nights to visitors to spending.", "De noches a visitantes y a gasto.")}</b> {t("For each group the model takes the nights sold or booked, turns them into visitors with the people per room and the length of stay, and multiplies the visitor nights by the spending per visitor per day. Lodging spending is the room rate with fees and taxes, shared among the people in the room.", "Para cada grupo, el modelo toma las noches vendidas o reservadas, las convierte en visitantes con las personas por habitación y la duración de la estadía, y multiplica las noches de visitantes por el gasto por visitante por día. El gasto en alojamiento es la tarifa de la habitación con cargos e impuestos, repartida entre las personas de la habitación.")}</div>
    <div class="note"><b>{t("The current year.", "El año en curso.")}</b> {t("The months already measured are used as they are. For the months still to come, the model takes the same months of the year before and raises them by 3%. Cruise passengers, stays with family or friends and nightly fees use the previous year's figures until new ones arrive. Each monthly update replaces estimated months with measured ones.", "Los meses ya medidos se usan como están. Para los meses que faltan, el modelo toma los mismos meses del año anterior y los aumenta en 3%. Los pasajeros de crucero, las estadías con familiares o amigos y los cargos por noche usan las cifras del año anterior hasta que lleguen nuevas. Cada actualización mensual reemplaza meses estimados por meses medidos.")}</div>
    <div class="note"><b>{t("What is published here.", "Lo que se publica aquí.")}</b> {t("The model's results: totals for Puerto Rico, for each tourism region and for the East study, by year and by group. Two public sources the model reads are shown as well: air passengers, and the Tourism Company's room inventory. The other inputs stay with FPR: the rates of each hotel, the rental market figures and the hotel demand files are licensed or collected under terms that do not allow republishing them, so none of them is on this site.", "Los resultados del modelo: totales de Puerto Rico, de cada región turística y del estudio del Este, por año y por grupo. También se muestran dos fuentes públicas que el modelo lee: los pasajeros aéreos y el inventario de habitaciones de la Compañía de Turismo. Los demás insumos se quedan en FPR: las tarifas de cada hotel, las cifras del mercado de alquileres y los archivos de demanda hotelera tienen licencia o se recogen bajo términos que no permiten volver a publicarlos, así que ninguno está en este sitio.")}</div>
    <div class="note"><b>{t("Endorsed and non-endorsed lodging.", "Hospederías endosadas y no endosadas.")}</b> {t("Endorsed lodging is in the Puerto Rico Tourism Company's room inventory: hotels, paradores, guest houses and similar properties. Non-endorsed lodging is small inns and hotels outside that list.", "Las hospederías endosadas están en el inventario de habitaciones de la Compañía de Turismo de Puerto Rico: hoteles, paradores, casas de huéspedes y propiedades similares. Las no endosadas son hospederías y hoteles pequeños fuera de esa lista.")}</div>
  </section>

  <section class="block" id="sources">
    <h2><span class="ms-icon" aria-hidden="true">menu_book</span>{t("Sources and licenses", "Fuentes y licencias")}</h2>
    <div class="note"><b>{t("Foundation for Puerto Rico, Visitor Economy Performance model.", "Foundation for Puerto Rico, modelo de Desempeño de la Economía del Visitante.")}</b> {t("Results by year and lodging type, read from the model. The results are FPR's own work and are published under the site's terms.", "Resultados por año y tipo de alojamiento, leídos del modelo. Los resultados son trabajo propio de FPR y se publican bajo los términos del sitio.")}</div>
    <div class="note"><b>{t("What the model reads.", "Lo que lee el modelo.")}</b> {t("Hotel demand and rates from Discover Puerto Rico; short-term rental demand from AirDNA through Discover Puerto Rico; advertised room rates collected for FPR; the Puerto Rico Tourism Company's room inventory; air passengers from the US Bureau of Transportation Statistics; sales, payroll and workers by industry from the US Census Bureau's 2022 Economic Census of Island Areas; and, up to 2023, visitor spending from Tourism Economics.", "Demanda y tarifas hoteleras de Discover Puerto Rico; demanda de alquileres a corto plazo de AirDNA mediante Discover Puerto Rico; tarifas de habitación anunciadas, recogidas para FPR; el inventario de habitaciones de la Compañía de Turismo de Puerto Rico; pasajeros aéreos de la Oficina de Estadísticas de Transporte de EE. UU.; ventas, nómina y trabajadores por industria del Censo Económico de las Áreas Insulares de 2022, del Negociado del Censo de EE. UU.; y, hasta 2023, el gasto de los visitantes de Tourism Economics.")}</div>
    <div class="note"><b>{t("US Bureau of Transportation Statistics.", "Oficina de Estadísticas de Transporte de EE. UU.")}</b> {t("Air Carrier Statistics (Form 41 Traffic), T-100 segment data, for section 6: passengers and seats by month, origin and destination airport. US Government work, public domain.", "Estadísticas de transportistas aéreos (Formulario 41, tráfico), datos de segmentos T-100, para la sección 6: pasajeros y asientos por mes y por aeropuerto de origen y de destino. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Puerto Rico Tourism Company.", "Compañía de Turismo de Puerto Rico.")}</b> {t("Room inventory of endorsed lodging (tourism.pr.gov), for section 7. The Tourism Company states no license for it; the names, municipios and room counts are shown with credit to it.", "Inventario de habitaciones de hospederías endosadas (tourism.pr.gov), para la sección 7. La Compañía de Turismo no indica una licencia; los nombres, municipios y conteos de habitaciones se muestran dándole crédito.")}</div>
    <div class="note"><b>{t("US Census Bureau.", "Negociado del Censo de EE. UU.")}</b> {t("American Community Survey, 5-year estimates for 2020 to 2024: seasonal housing units and residents by municipio. The model uses them in section 4 as proxies to split short-term rentals and stays with family or friends among the regions. US Government work, public domain.", "Encuesta sobre la Comunidad de Puerto Rico, estimados de 5 años para 2020 a 2024: unidades de vivienda de uso estacional y residentes por municipio. El modelo los usa en la sección 4 como indicadores sustitutos para repartir entre las regiones los alquileres a corto plazo y las estadías con familiares o amigos. Obra del Gobierno de EE. UU., dominio público.")}</div>
    <div class="note"><b>{t("Data and method.", "Datos y método.")}</b> {t("The data files are data/visitor_economy.json, data/visitor_regions.json, data/visitor_air.json and data/visitor_lodging.json. How they are read from the model, and what is left out, is in docs/visitor-economy.md of the project repository.", "Los archivos de datos son data/visitor_economy.json, data/visitor_regions.json, data/visitor_air.json y data/visitor_lodging.json. Cómo se leen del modelo, y qué se deja fuera, está en docs/visitor-economy.md del repositorio del proyecto.")}</div>
    <div class="note"><b>{t("How to cite this page.", "Cómo citar esta página.")}</b> {t("Foundation for Puerto Rico, Knowledge Area: Puerto Rico's visitor economy, PR Data Observatory, Snapshot 2026-12 (draft), https://observatory.foundationpr.org/visitor-economy.html. Data: FPR Visitor Economy Performance model; US Bureau of Transportation Statistics; Puerto Rico Tourism Company.", "Foundation for Puerto Rico, Área de conocimiento: La economía del visitante en Puerto Rico, Observatorio de Datos de PR, Corte de datos 2026-12 (borrador), https://observatory.foundationpr.org/visitor-economy.html. Datos: modelo de Desempeño de la Economía del Visitante de FPR; Oficina de Estadísticas de Transporte de EE. UU.; Compañía de Turismo de Puerto Rico.")}</div>
  </section>
</main>
<script src="js/core/knowledge.js?v={ver("js/core/knowledge.js")}"></script>
<script>Core.knowledge.render(); I18N.apply();</script>
<script src="js/common.js?v={ver("js/common.js")}"></script>
<script src="js/visitor_economy.js?v=12"></script>
<script src="js/visitor_places.js?v=1"></script>
<script src="js/visitor_regions.js?v=7"></script>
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
    (ROOT / "site" / "visitor-economy.html").write_text(page, encoding="utf-8", newline="\n")
    es = {"_about": "The Visitor economy page of the Knowledge Area (visitor-economy.html) and site/js/visitor_economy.js. Written by docs/analysis/visitor-economy-2026-12/make_page.py from its (English, Spanish) pairs: edit them there, not here."}
    es.update(ES)
    (ROOT / "i18n_src" / "es" / "visitor_economy.json").write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote site/visitor-economy.html and i18n_src/es/visitor_economy.json ({len(ES)} strings)")


if __name__ == "__main__":
    build()
