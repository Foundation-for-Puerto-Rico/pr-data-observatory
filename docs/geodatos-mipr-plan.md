# Plan: los geodatos de MiPR frente al observatorio

Fecha: 2026-12-10. Pedido por Francis Pérez: revisar los datos del observatorio contra la *Guía rápida geodatos disponibles MIPR* de la Junta de Planificación (JP), hacer un plan para añadir lo que esté disponible y añadirlo.

Estado: **propuesta, con los primeros grupos construidos en ramas aparte** (sección 4). Nada llega a `main` sin revisión.

## 1. En un párrafo

La guía (2 páginas, actualizada el 4 de junio de 2015) lista unas 400 capas del visor MiPR de la JP en 20 temas. El observatorio ya tiene, de una fuente igual o mejor, la mayor parte de lo que importa para su propósito: límites, suelos, geología, cuencas, humedales, áreas protegidas, zonas inundables, sismos, deslizamientos, escuelas, hospitales, aeropuertos, energía, transporte, Censo, salud, criminalidad y lugares turísticos. **Cuatro conjuntos están disponibles como datos abiertos federales, con licencia clara y actualización automática, y no están en el observatorio.** Este plan los añade en cuatro grupos de trabajo (hábitat crítico, seguro de inundación, subbarrios, represas). El resto de lo que es solo de la JP no se puede publicar todavía: **la JP no declara licencia en ninguna de sus capas** y la carpeta `MIPR` de su servidor (`sigejp.pr.gov/server/rest/services/MIPR`) no lista servicios públicos (comprobado el 2026-12-10). Esas capas van a `site/data/wanted.json` como `blocked`, con la pregunta para la JP. Otras capas quedan fuera de alcance por datos personales (CRIM, dueños extranjeros), por ser infraestructura crítica (tuberías, válvulas, postes, pozos de agua potable) o por ser series viejas que el observatorio ya tiene más nuevas (Censo 1990 y 2000, estadísticas de 2010).

## 2. Cómo se clasificó

| Clase | Qué quiere decir | Qué se hace |
|---|---|---|
| **Ya está** | El observatorio tiene el dato de una fuente igual o mejor (más nueva, oficial, abierta, que se actualiza sola). | Nada. No se duplica una capa. |
| **Añadir** | Hay una fuente abierta, sin llave, con licencia clara, con filas de Puerto Rico, y el dato añade algo. | Se construye completo según `docs/adding-data.md` (sección 4). |
| **Bloqueado** | El dato existe pero no tiene licencia declarada, pide cuenta o no responde. | Fila en `wanted.json` con la razón y a quién preguntar. No se publica. |
| **Fuera de alcance** | Datos personales, infraestructura crítica, series superadas o algo que no es un dato geográfico. | Nada; la razón queda aquí. |

Comprobaciones hechas el 2026-12-10 desde la máquina de trabajo, sin llaves:

- **USFWS, hábitat crítico** (`services.arcgis.com/QVENGdaPbd4LUkLV/.../USFWS_Critical_Habitat/FeatureServer/0`): 12 designaciones finales en el rectángulo de Puerto Rico (de Mona a Culebra), entre ellas el coquí llanero (*Eleutherodactylus juanariveroi*, 2012), el guajón, el coquí dorado, la boa de Mona (*Epicrates monensis monensis*), la iguana de Mona, el carey, la reinita de bosque enano, la mariquita y la mariposa arlequín (2022). Crédito del servicio: U.S. Fish and Wildlife Service. Obra del Gobierno de EE. UU.
- **OpenFEMA** (`fema.gov/api/open`): `v3/NfipClaims` tiene 25,387 reclamaciones de Puerto Rico (filtro `state eq 'PR'`), con `countyCode`, `censusGeoid`, año y montos pagados; `v3/NfipPolicies` tiene 315,745 pólizas de Puerto Rico (filtro `propertyState eq 'PR'`) con fechas de vigencia y `censusGeoid`; `v1/HmaSubapplicationsProjectSiteInventories` tiene 2,104 sitios de Puerto Rico (adquisiciones, elevaciones y otros proyectos de mitigación) con municipio y actividad. Pero el dinero de mitigación de FEMA (HMGP, BRIC, FMA, PDM) ya está en el observatorio por municipio y año (`economy_series.json`, entradas `economy.hma_approved_federal`, `economy.hma_obligated`, `economy.hma_pending_federal` y `economy.hma_projects`), así que no se añade de nuevo. Los registros están redactados por FEMA (sin nombres ni direcciones). `NfipMultipleLossProperties` (pérdidas repetitivas) aparece en la lista de OpenFEMA pero su dirección contesta 404 en v1 y v2.
- **Censo, TIGERweb** (`tigerweb.geo.census.gov/.../Places_CouSub_ConCity_SubMCD/MapServer`): la capa *Subbarrios* existe para Censo 2020, ACS 2025 y ACS 2026. Obra del Gobierno de EE. UU.
- **USACE, National Inventory of Dams** (`services2.arcgis.com/FiaPA4ga0iQKduv3/.../NID_v1/FeatureServer/0`): 36 represas de Puerto Rico. La descarga nacional del propio NID (`nid.sec.usace.army.mil/api/nation/csv`, unos 70 MB, actualizada el 2026-12-09) también responde, con las mismas 36; el grupo D usa esa, que es la fuente oficial. En 2026-10 la API del NID había contestado 403 (fila `dams` de `wanted.json`).
- **JP, `sigejp.pr.gov`**: el directorio de servicios responde. Las carpetas `MIPR`, `MIPR_DetStan`, `DRNA`, `USGS` y `mitigacion` no listan ningún servicio público. En la raíz hay servicios sueltos, entre ellos `Tsunami_flood_zones`, `Licuación`, `Deslizamiento_por_lluvia`, `Calificación` e `Instalaciones_Críticas_para_Manejo_de_Emergencias_MIL1`; ninguno trae texto de licencia ni descripción (`copyrightText` vacío).

## 3. Inventario y clasificación

Las capas van en el orden de la guía. El tema de la guía está en la primera columna; la columna "En el observatorio" nombra el archivo o la fila de `wanted.json`.

### Límites

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Municipios, Barrios | Ya está | `municipios.geojson`, `barrios.geojson` (Censo TIGER 2020). |
| SubBarrios | **Añadir (grupo C)** | Censo TIGER, capa *Subbarrios*. Una capa de referencia nueva. |
| Municipio de interrelación, Áreas funcionales | Bloqueado | Regiones definidas por la JP; sin licencia. El observatorio usa las regiones turísticas (`geo/regions.json`). Fila `jp-mipr-layers`. |

### Valor ecológico

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Bosque auxiliar, Bosques naturales, Tipo de bosque, Delimitación propuesta bosque modelo | Bloqueado | Capas del DRNA y la JP sin licencia. Los bosques estatales y El Yunque están en Áreas protegidas (`protected.geojson`: DRNA 2024 y PAD-US). El tipo de bosque necesita una cobertura de suelo (filas `landcover`, `landcover-annual`, `esa-worldcover`). |
| Propiedad del Fideicomiso de Conservación, Propiedades Parques Nacionales, Refugios de Vida Silvestre FWS, Departamento de Recursos Naturales | Ya está | `protected.geojson` (inventario DRNA/PACAT 2024 con áreas privadas y municipales; PAD-US para los refugios del USFWS y el Servicio Forestal). |
| Experimentales agrícolas | Bloqueado | Terrenos de la UPR; sin fuente abierta. Fila `jp-mipr-layers`. |
| Mamíferos, Peces, Reptiles, Invertebrados, Pájaros | Ya está (aves) / en curso | Aves: `birds.json` (GBIF, eBird, ECOS). Las otras clases esperan la fila `gbif` (en construcción). Los puntos de especies sensibles no se dibujan. |
| Manantiales, Ríos y quebradas, Lagos, lagunas y embalses, Canal de riego | Ya está | `streams.geojson` y `catchments.geojson` (USGS NHDPlus HR), `reservoirs.geojson`. Manantiales: probados el 2026-12-15, el NHD tiene solo 1 en Puerto Rico y el GNIS solo 2 con nombre; ninguna fuente federal alcanza para una capa. Los de MiPR son de la JP, sin licencia (filas `nhd-springs` y `jp-mipr-layers`). |
| Pozos agua potable JCA, Pozo AAA | Fuera de alcance | Ubicación de fuentes de agua potable: infraestructura crítica. El observatorio publica pozos de observación del USGS (`groundwater.geojson`). |
| Sumideros | Bloqueado / candidato | Capa de la JP sin licencia. Fila `karst-sinkholes` (buscar una fuente del USGS). |
| Humedales | Ya está | USFWS NWI (`environment_series.json`). |
| Acuífero | Probado | Fila `usgs-aquifers`. Probado el 2026-12-15: el USGS tiene dos acuíferos de Puerto Rico (calizas de la costa norte y costa sur), sin restricciones de uso, a escala 1:2,500,000. Falta abrir el archivo y confirmar que trae los polígonos de Puerto Rico. |
| Cuencas hidrográficas | Ya está | `watersheds.geojson` (USGS WBD). |
| Coquí llanero, Hábitat crítico, Hábitat monensis | **Añadir (grupo A)** | USFWS, hábitat crítico final: coquí llanero, boa e iguana de Mona y nueve especies más. |
| Cuevas, Sistema de cuevas río Camuy | Fuera de alcance / ya está | La ubicación de cuevas se protege (fauna y arqueología). El Parque de las Cavernas está en Áreas protegidas. |
| Elementos críticos, Hábitat, Área prioritaria de conservación | Bloqueado | Programa de Patrimonio Natural del DRNA: sin licencia, y la ubicación de elementos críticos es sensible. Fila `drna-critical-wildlife-areas` (ya bloqueada). |
| Áreas naturales protegidas | Ya está | `protected.geojson`. |

### Geología

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Cuencas hidrográficas, Acuífero, Sumideros | Ver Valor ecológico | |
| Barrera costanera | Candidato | Sistema de Recursos de Barreras Costeras (CBRS) del USFWS. El servicio que se probó no tiene capas; fila `cbrs`. |
| Tipos de suelo NRCS, Geología | Ya está | `soils.geojson` (USDA NRCS SSURGO y mapa geológico del USGS). |
| Elevaciones, Modelo digital de elevación | Ya está | USGS 3DEP 10 m: pendiente, curvas de nivel, subida (`slope_*`, `climb_*`) y el terreno 3D. |

### Agrícola

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Empresas pecuarias | Bloqueado | Sin fuente abierta con ubicación; las granjas con permiso de descarga están en los conteos de la EPA (ECHO). |
| Canal de riego | Ya está | NHDPlus HR (`streams.geojson`). |
| Reservas agrícolas | Bloqueado | Capa de la JP sin licencia. Las clases del PUT 2015 están en `landuse.geojson`. |
| Fincas familiares ATPR, Propiedades ATPR | Bloqueado / fuera de alcance | Tenencia de la Autoridad de Tierras: sin licencia; las fincas pueden llevar nombres de personas. |
| Estación experimental | Bloqueado | Igual que Experimentales agrícolas. |
| Censo agrícola 2002 | Ya está (más nuevo) | `agriculture_series.json` (USDA NASS, censos de 2012 en adelante). |
| Suelo capacidad agrícola, Tierras agrícolas de primera | Ya está | La clase de tierra agrícola de cada unidad de suelo (`soils.geojson`, campo de NRCS `farmlndcl`). |
| Plantaciones de café activas y abandonadas | Bloqueado | Capa de la JP sin licencia ni fecha. |

### Calidad ambiental

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Tomas de agua superficiales, Pozos de agua potable, Estaciones de bomba de aguas usadas | Fuera de alcance | Infraestructura crítica de la AAA. |
| Empresas pecuarias | Ver Agrícola | |
| Permiso de descarga NPDES, Descarga a cuerpos de agua, Facilidad con permiso NPDES | Ya está | EPA ECHO (`infrastructure_series.json`, `infrastructure_barrio.json`). |
| Tanques de almacenamiento soterrado | Candidato | EPA UST Finder (fila `epa-ust`; sin probar). |
| Lavanderías, Canteras, Asfalteras, Facilidades de aire contaminado EPA | Ya está (como conteo) | Instalaciones con permiso de aire de la EPA (ECHO CAA) por municipio y barrio. La guía las separa por tipo; ECHO no da ese tipo de forma fiable. |
| Instalaciones RCRA | Ya está | EPA ECHO RCRA. |
| Sistema de relleno sanitario | Ya está | EPA LMOP (`conditions_*`). Los vertederos no municipales están en la fila `open-dumps` (bloqueada). |
| Instalaciones con permiso de neumáticos | Bloqueado | Permisos del DRNA; sin fuente abierta. |
| Superfund Sites, Lista Prioritaria Nacional EPA | Ya está | Sitios en la Lista Nacional de Prioridades (EPA FRS, `conditions_series.json`). |
| Inventario de Liberación de Tóxicos | Ya está | EPA TRI. |
| Incidentes ambientales | Candidato | Fila `nrc-incidents` (Centro Nacional de Respuesta de la Guardia Costera; sin probar). |
| Monitoría aguas superficiales USGS, Red de monitoría de lagos | Ya está | `river_gauges.geojson`, `reservoirs.geojson`, `rain_gauges.geojson`. |
| Programa monitoría de playas | Candidato | Fila `beach-water` (EPA BEACON). |
| Monitoría aguas costaneras | Ya está | Aguas con impedimentos (EPA ATTAINS) en `conditions_*`. |
| Monitoría aire | Revisado | Fila `air-quality` (8 de 78 municipios tienen monitores). |
| Monitoría ruido | Bloqueado | Red de la antigua Junta de Calidad Ambiental; sin fuente abierta. |
| Derrames en ríos, Derrames en costa | Fuera de alcance | Escenarios modelados sin fecha ni método publicado. |

### Riesgo

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Tsunami, Área de desalojo tsunami | Bloqueado | La JP sirve `Tsunami_flood_zones` sin licencia; la Red Sísmica no publica una copia con términos. Fila `tsunami-zones` (actualizada). |
| Zonas inundables, Áreas especiales de riesgo a inundación, Elevación base de inundación | Ya está | FEMA NFHL (`flood.geojson`). |
| Aumento en el nivel del mar | Ya está | NOAA (`lySlr`). Marejada ciclónica: NHC SLOSH en las series de exposición. |
| Aumento en los cuerpos de agua | Bloqueado | Modelo de la JP sin método ni licencia. |
| Barreras costaneras | Candidato | Fila `cbrs`. |
| Mayor concentración de lluvia, Fenómenos atmosféricos, Área de vientos más fuertes, Registro velocidad del viento (enero, primavera) | Ya está (en parte) | Huracanes (NOAA HURDAT2, `hurricanes.json`), eventos de tormenta (NOAA Storm Events, `hazard_series.json`), pluviómetros (USGS). Las rejillas de lluvia son la fila `rainfall-grid`. Los registros de viento de la JP no tienen fecha ni licencia. |
| Registro de sismos, Sismos históricos, Temblor | Ya está | USGS ComCat (`earthquakes.geojson`) y ShakeMap (`shakemap.geojson`). |
| Licuación, Deslizamiento por terremoto | Bloqueado | Servicios `Licuación` y `Deslizamiento_por_lluvia` de la JP sin licencia. Fila `jp-mipr-layers`. |
| Pendiente superior a 45° | Ya está | Pendiente (USGS 3DEP, `slope_*`), con clases de pendiente. |
| Sumidero | Candidato | Fila `karst-sinkholes`. |
| Deslizamiento | Ya está | USGS, susceptibilidad e inventario tras María (`landslide_*`). |

### Infraestructura

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Infraestructura ADS | Bloqueado | Fila `open-dumps`. |
| Represas | **Añadir (grupo D)** | USACE, National Inventory of Dams (36 represas). |
| Uso | Fuera de alcance | La guía no dice qué es. |
| Iglesias | Ya está | Lugares de culto de Overture (filtro de la capa Lugares turísticos). |
| Parque de bombas | Ya está | Estaciones de bomberos (USGS, `fire_stations.geojson`). |
| Comunidades Especiales, Delimitación Comunidades Especiales | Ya está | `comunidades.geojson` (JP, 2006). |
| Residenciales públicos | Ya está | HUD (`public_housing.geojson`). |
| Hospitales, Hospitales EMS | Ya está | CMS (`care_series.json`) y estaciones de emergencias médicas del USGS. |
| Universidades | Ya está | NCES IPEDS (`degrees_series.json`, `education_series.json`). |
| Escuelas | Ya está | NCES (`public_schools.geojson`). |
| Aeropuerto, Helipuertos | Ya está | FAA (`airports.geojson`). |
| Puertos | Candidato | Fila `ports` (USACE y BTS NTAD). |
| Rutas marítimas | Ya está | BTS (`ferry_routes.geojson`). |
| Servicio de banda ancha (instituciones, cable, carretera, bloque censal, inalámbrico) | Ya está (más nuevo) | FCC Broadband Data Collection (`broadband_*`). Las capas de la guía son del mapa de banda ancha de 2011-2014. |
| Peajes | Bloqueado | Capa de 2018 en gis.pr.gov sin licencia (fila `pr-geoserver-tourism-transport`). |
| Kilómetros, Salidas | Fuera de alcance | Mobiliario vial; no aporta a las preguntas del observatorio. |
| Alineación del tren, Ruta AMA | Ya está | GTFS de la ATI (`transit_routes.geojson`). |
| Plan 2040 | Bloqueado | Plan de transportación del DTOP, sin datos abiertos. Fila `jp-mipr-layers`. |
| Carreteras estatales, Sistema nacional de carreteras | Ya está | FHWA HPMS (`traffic_roads.geojson`) y OpenStreetMap; HPMS marca las vías del sistema nacional (NHS). |

### Telecomunicaciones, AAA y AEE

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Antena AM, Antena FM, Land Mobile Bcast, Land Mobile Commercial | Candidato | Fila `fcc-broadcast` (licencias de la FCC; quitar los datos de contacto). |
| Antena celular, Torres de comunicaciones | Revisado | Fila `towers` (FCC ASR, 764 torres; quitar contactos). |
| Cobertura señal de celular | Candidato | La FCC publica cobertura móvil en el mismo Broadband Data Collection; hoy el observatorio usa solo la fija. Fila `fcc-mobile`. |
| Comunidades non PRASA | Bloqueado / ya está como conteo | Conteo por municipio en `infrastructure_series.json`; las ubicaciones son la fila `non-prasa-locations`. |
| Agua potable y alcantarillado (hidrantes, pozos, bombas, válvulas, plantas, líneas, registros, tuberías) | Fuera de alcance | Infraestructura crítica de la AAA, sin licencia. Las plantas con permiso están en EPA ECHO. |
| Termoeléctrica | Ya está | EIA-860M (`power_plants.geojson`). |
| Subestación, Poste, Transformadores, Torres de transformadores, Líneas de conductividad (4 a 115 kV), Líneas de transmisión (38 y 230 kV) | Fuera de alcance / ya está | Las líneas de transmisión están de OpenStreetMap (`power_lines.geojson`). Postes, transformadores y la red de distribución son información de infraestructura crítica (LUMA lo pidió al Negociado de Energía en 2024; fila `grid-assets`). |

### Cultural y turismo

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Lugares con valor escénico, Lugares con valor cultural, Zona histórica, Vestigios del ferrocarril, Sitios históricos JP | Bloqueado | Capas de la JP sin licencia. Fila `jp-mipr-layers`. |
| Sitios históricos SHPO | Ya está (en parte) | Registro Nacional de Lugares Históricos (NPS, `historic_places.geojson`). La lista propia de la Oficina Estatal de Conservación Histórica no tiene fuente abierta. |
| Arqueología sensitivo, Recursos arqueológicos | Fuera de alcance | La ubicación de recursos arqueológicos se protege por ley. |
| Plaza pública | Candidato | OpenStreetMap; no se ha probado la cobertura. |
| Atractivos, Marinas turísticas, Marinas, Áreas de buceo, Centros comerciales, Gasolineras, Restaurantes, Casinos, Hoteles | Ya está | Lugares turísticos (Overture, `places.json`) y la economía del visitante. |
| Referencia geográfica | Ya está | Nomenclátor (`gazetteer.json`). |
| Mesones | Bloqueado | Lista de la Compañía de Turismo sin licencia. |
| Inventario | Bloqueado | Fila `lodging-rooms`. |

### Económico, Censo y estadísticas

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Educación 2005-2010 (matrícula, bajas, graduados) | Ya está (más nuevo) | NCES CCD y EDFacts (`education_series.json`, `proficiency_series.json`). |
| Censo 2010 (porciento de cambio, bloques) | Ya está (más nuevo) | Censo 2020 por bloque y series de población (`population_series.json`, `population_blocks.json`). |
| Censo 2000 y Censo 1990 por grupo de bloques, sector, barrio y municipio (población, sexo, familias, vivienda, ingreso, educación, empleos) | Fuera de alcance por ahora | Series de hace 25 a 35 años. El observatorio tiene el Censo 2020 y la ACS por municipio, barrio, sector y grupo de bloques (`acs_*`). Una serie histórica pediría NHGIS, que exige cuenta. |
| Censo 1999 (ingreso) | Fuera de alcance por ahora | Igual; el ingreso actual viene de la ACS. |
| Estadísticas demográficas 2010 (población, densidad, nacimientos, tasa) | Ya está (más nuevo) / candidato | Población y densidad: Censo y PEP. Nacimientos por municipio: fila `vital-components`. |
| Estadísticas vitales 2010 (causas de muerte) | Ya está (más nuevo) | Registro Demográfico (`deaths_cause_series.json`). |
| Profesionales de la salud 2010 | Ya está (más nuevo) | CMS NPPES (`providers_series.json`). |
| Criminalidad 2010 | Ya está (más nuevo) | Delitos Tipo I de la Policía (`economy_series.json`, fila `police-type1`). |

### Permisos, reglamentario, calificación y tenencia

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Consultas polígonos, Permisos SuperSIP, SIP y ARPE, Determinaciones JP | Bloqueado | Sistemas de la OGPe y la JP sin licencia; los casos pueden nombrar personas. Fila `permits`. |
| Zona de amortiguamiento reglamentada, Instrumento de planificación, Plan de ordenación (jerarquía, adopción, aprobado, fases) | Bloqueado | Servicios de la JP (`Planes_territoriales`, `JP_Reglamentario`) sin licencia. Fila `jp-mipr-layers`. |
| Proclama del Yunque | Ya está | Bosque Nacional El Yunque en PAD-US (`protected.geojson`). |
| Áreas especiales de riesgo a inundación | Ya está | FEMA NFHL. |
| Cuadrícula hojas de calificación, Calificación | Bloqueado | Fila `zoning` (revisada; sin licencia). |
| Tenencia (residenciales, Fideicomiso, Parques Nacionales, Guardia Nacional, Administración de Terrenos, PRIDCO, playas, bien patrimonial, zona marítimo-terrestre y terrenos de agencias) | Bloqueado / ya está en parte | Tenencia de la JP y el CRIM sin licencia. Residenciales (HUD) y áreas protegidas con su dueño (PAD-US, DRNA) ya están. Fila `jp-mipr-layers`. |

### Análisis PUT y otros

| Capas de la guía | Clase | En el observatorio / razón |
|---|---|---|
| Riesgo exponencial | Bloqueado | Índice de la JP sin método publicado. El Índice Nacional de Riesgo de FEMA ya está (`public_money_need.json`, `environment_series.json`). |
| Pérdidas repetitivas por inundación: total de pérdidas, total de eventos | **Añadir (grupo B)** | OpenFEMA NFIP: reclamaciones y montos pagados por municipio y año, y pólizas vigentes. FEMA no publica la lista de propiedades con pérdidas repetitivas (404), así que se publican reclamaciones, no propiedades. |
| Propiedades adquiridas por FEMA para conservación: Hazard Mitigation Program, New Secure Housing Program | Ya está (como dinero y proyectos) | El dinero y los proyectos de mitigación de FEMA por municipio y año ya están (`economy.hma_*`, revisión `compliance`). Los sitios por dirección no se publican. El programa de vivienda segura del Departamento de la Vivienda (CDBG-DR) no tiene datos abiertos por sitio. |
| Propiedades de dueños extranjeros (mundo, EE. UU., por municipio) | Fuera de alcance | Datos personales del CRIM. |
| Terrenos vacantes en áreas urbanas, por municipio | Bloqueado | Análisis de la JP sobre el CRIM; sin licencia. |
| Uso de suelo 1977, 1987, 2000, 2010 | Bloqueado | Capas de la JP sin licencia. Fila `jp-mipr-layers`. |
| Uso de suelo Gap 2006, Cobertura de suelo | Revisado | Filas `landcover`, `landcover-annual` y `esa-worldcover` (coberturas abiertas más nuevas). |
| CRIM parcelas | Fuera de alcance | Parcelas con dueño (datos personales); el CRIM no publica licencia. |
| PUT, clasificación de suelos | Ya está | `landuse.geojson` (PUT 2015). |
| GeoFotos | Fuera de alcance | Fotos del visor, no datos. |
| PICA, proyectos | Ya está | `spending_pica.json` (totales por municipio; los nombres de proyecto no se publican). |
| CEN: planes, calificación, municipios | Bloqueado | Plan del Corredor Ecológico del Noreste en servicios de la JP sin licencia. Fila `jp-mipr-layers`. |

### Resumen

| Clase | Temas de la guía (aprox.) |
|---|---|
| Ya está | La mayoría: límites, suelos, agua, protegidas, riesgos naturales, escuelas, salud, transporte, energía, Censo, turismo |
| Añadir | 4 conjuntos: hábitat crítico, reclamaciones y pólizas del NFIP, subbarrios, represas |
| Bloqueado | Capas propias de la JP, el DRNA, la OGPe y el CRIM (sin licencia) |
| Fuera de alcance | Infraestructura crítica de la AAA y la AEE, datos personales, arqueología, series de 1990 y 2000 |

## 4. Orden de trabajo

Cada grupo es una rama y un pull request, en este orden; cada uno sigue `docs/adding-data.md` de principio a fin (script con caché, `--refresh` y `--check`, archivo en `site/data/`, contrato, fuente con licencia, diccionario, español, capa en 2D y 3D cuando es capa, calendario de actualización y pruebas). Las ramas se apilan para no chocar en los archivos generados: cada una sale de la anterior.

| Orden | Grupo | Dominio | Qué añade | Por qué en este orden |
|---|---|---|---|---|
| 0 | Este plan | system | Este documento y las filas de `wanted.json` | Para revisar la clasificación antes que los datos. |
| 1 | **A. Hábitat crítico** (USFWS) | Ambiente y clima › Suelo y áreas protegidas | Capa de áreas en 2D y 3D (especie, estado, fecha de la regla) y área de hábitat crítico por municipio | Es lo que más falta: la guía tiene cuatro capas de hábitat y el observatorio ninguna. |
| 2 | **B. Seguro de inundación** (OpenFEMA NFIP) | Riesgos, con Vivienda | Por municipio y año: pólizas vigentes del NFIP el 30 de junio, reclamaciones y montos pagados por año de la pérdida | Responde "quién está asegurado". La mitigación de FEMA ya está (`economy.hma_*`). **Actualización del 2026-12-10:** mientras se hacía este plan, `main` recibió el NFIP por municipio (commit 3da4dbe, `flood_insurance.py`, `docs/flood-insurance.md`): pólizas, cobertura, primas, reclamaciones y pagos de 2009 a 2025, en `economy_series.json`. El grupo B lo duplica; solo añade las reclamaciones y los pagos de 1978 a 2008. Su PR queda como borrador para que se decida si eso vale la pena. |
| 3 | **C. Subbarrios** (Censo) | Referencia | Capa de límites de los subbarrios de 2020 | Completa los límites; es pequeña. |
| 4 | **D. Represas** (USACE NID) | Infraestructura, con Riesgos | Capa de puntos (altura, propósito, año, riesgo potencial y condición según el NID) | La fila `dams` estaba bloqueada por la API; la descarga nacional del NID responde. |
| — | Candidatos | varios | `cbrs`, `epa-ust`, `usgs-aquifers`, `karst-sinkholes`, `nhd-springs`, `fcc-broadcast`, `fcc-mobile`, `nrc-incidents` | Se prueban después; quedan en `wanted.json` como `candidate`. |

Lo que no se construye: las capas de la JP sin licencia. La pregunta para la JP está en la fila `jp-mipr-layers` de `wanted.json`. No se envía ninguna petición sin la palabra del líder del proyecto.

## 5. Lo que queda abierto

- **Licencia de la JP.** Si la JP declara una licencia abierta para MiPR, las filas bloqueadas pasan a candidatas, empezando por tsunami, licuación, calificación y tenencia pública.
- **Pérdidas repetitivas.** OpenFEMA lista `NfipMultipleLossProperties` pero la dirección no responde. Si vuelve, el grupo B puede contar propiedades con pérdidas repetitivas en vez de reclamaciones.
- **Federal grant content.** La mitigación de FEMA (HMGP, FMA, BRIC) es dinero de subvenciones federales; ya está en el observatorio con su revisión `compliance`. El NFIP es un seguro, no una subvención, así que el grupo B no lleva la marca `federal-grant`; el PR lo señala para que Finanzas y Cumplimiento decida.
