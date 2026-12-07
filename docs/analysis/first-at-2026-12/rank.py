"""Each municipio is first at something (HANDOFF decision 124, idea 5): the ranking behind first-at.html.

  python docs/analysis/first-at-2026-12/rank.py      print each municipio's record and the coverage (make_page.py writes the page)

Reads the municipio series the map already publishes (site/data/*_series.json); writes nothing. A curated list of measures (MEASURES) where being
highest, or lowest for distances and times, reads as a distinction rather than a harm: deaths, disease, crime, poverty, hazard losses,
vacancy and shortages are left out on purpose. Counts are put per resident first, so a large municipio does not win by size alone.

The rules (docs/first-at.md):
  1. Each measure uses its latest year, and only if that year has a value for at least 70 of the 78 municipios. Counts are put per
     resident with the latest population estimate.
  2. Net migration and population growth give a first place only when the leader gained. Equal values share a place, and a place shared by more than MAX_TIE municipios is left out. A survey (ACS) measure counts a first place only when the leader's lead over the second is larger than the
     two margins of error combined (sqrt(moe1^2 + moe2^2), 90% confidence); otherwise the measure gives no first place to anyone.
  3. A municipio's record is a measure where it is first. Each measure is given to one municipio only, chosen so that as many municipios as
     possible get a first place (a maximum matching); among equals, the measure where the lead is largest in relative terms.
  4. A municipio with no first place gets its best place among the measures no one else holds, said as it is ("2nd", "3rd").
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MIN_COVER = 70
GAINS = ("netmig_", "pop_change_")
MAX_TIE = 3   # a place shared by more municipios than this is no distinction: it is left out

# (file, key, how, direction, English, Spanish). how: "as" the value as published; "k" per 1,000 residents; "d" dollars per resident;
# "j" % of the municipio's jobs; "f" % of its farms; "c" 100 minus the published share (the rest of the people it counts: same margin of error). The English and Spanish are the record, read after "First in": they name the measure, not the place.
MEASURES = [
    ("agriculture", "ag_coffee_farms", "k", "max", "coffee farms for its population", "fincas de café para su población"),
    ("agriculture", "ag_plantain_farms", "k", "max", "plantain farms for its population", "fincas de plátano para su población"),
    ("agriculture", "ag_banana_farms", "k", "max", "banana farms for its population", "fincas de guineo para su población"),
    ("agriculture", "ag_fruit_farms", "k", "max", "fruit and coconut farms for its population", "fincas de frutas o cocos para su población"),
    ("agriculture", "ag_vegetable_farms", "k", "max", "vegetable and melon farms for its population", "fincas de hortalizas o melones para su población"),
    ("agriculture", "ag_root_farms", "k", "max", "root crop farms for its population", "fincas de raíces y tubérculos para su población"),
    ("agriculture", "ag_cattle_farms", "k", "max", "cattle farms for its population", "fincas de ganado vacuno para su población"),
    ("agriculture", "ag_dairy_farms", "k", "max", "dairy farms for its population", "fincas lecheras para su población"),
    ("agriculture", "ag_poultry_farms", "k", "max", "poultry and egg farms for its population", "fincas de aves o huevos para su población"),
    ("agriculture", "ag_direct_sales", "k", "max", "farms selling straight to the public, for its population", "fincas que venden directo al público, para su población"),
    ("agriculture", "ag_avg_size", "as", "max", "largest average farm", "finca promedio más grande"),
    ("agriculture", "ag_sales", "d", "max", "farm sales per resident", "ventas agrícolas por residente"),
    ("agriculture", "ag_land", "k", "max", "farmland for its population", "tierra en fincas para su población"),
    ("broadband", "bb_served_pct", "as", "max", "share of places with 100/20 Mbps broadband", "proporción de lugares con banda ancha de 100/20 Mbps"),
    ("broadband", "bb_fiber_pct", "as", "max", "share of places where fiber is available", "proporción de lugares con fibra óptica disponible"),
    ("buildings", "bld_per_km2", "as", "max", "buildings per km² of land", "edificios por km² de tierra"),
    ("buildings", "bld_area_med", "as", "max", "largest typical building footprint", "huella típica de edificio más grande"),
    ("care", "hc_within_10km_pct", "as", "max", "share of residents within 10 km of a health center", "proporción de residentes a menos de 10 km de un centro de salud"),
    ("community", "nrhp_places", "k", "max", "places on the National Register of Historic Places, for its population", "lugares en el Registro Nacional de Lugares Históricos, para su población"),
    ("commuting", "daytime_change_pct", "as", "max", "daytime population gain from people coming to work", "aumento de población de día por quienes llegan a trabajar"),
    ("conditions", "street_intersection_density", "as", "max", "street intersections per square mile", "intersecciones de calles por milla cuadrada"),
    ("conditions", "hosp_drive_min", "as", "min", "shortest drive to a general hospital", "viaje en carro más corto a un hospital general"),
    ("credit", "bank_branches", "k", "max", "bank offices for its population", "oficinas bancarias para su población"),
    ("credit", "bank_deposits", "d", "max", "bank deposits per resident", "depósitos bancarios por residente"),
    ("credit", "hmda_purchase_loans", "k", "max", "home purchase loans for its population", "préstamos para comprar casa para su población"),
    ("degrees", "deg_total", "k", "max", "college degrees awarded for its population", "grados universitarios otorgados para su población"),
    ("degrees", "deg_field_stem", "k", "max", "science and engineering degrees for its population", "grados en ciencias e ingeniería para su población"),
    ("degrees", "deg_field_health", "k", "max", "health degrees for its population", "grados en salud para su población"),
    ("degrees", "deg_field_arts", "k", "max", "arts and humanities degrees for its population", "grados en artes y humanidades para su población"),
    ("economy", "qcew_jobs", "k", "max", "jobs for its population", "empleos para su población"),
    ("economy", "qcew_estabs", "k", "max", "employers for its population", "patronos para su población"),
    ("economy", "qcew_avg_pay", "as", "max", "highest average pay per job", "paga promedio por empleo más alta"),
    ("economy", "tourism_jobs", "k", "max", "tourism jobs for its population", "empleos turísticos para su población"),
    ("economy", "accommodation_jobs", "j", "max", "share of jobs in hotels and lodging", "proporción de empleos en hoteles y hospedaje"),
    ("economy", "food_service_jobs", "j", "max", "share of jobs in restaurants and bars", "proporción de empleos en restaurantes y barras"),
    ("economy", "jobs_naics_31_33", "j", "max", "share of jobs in manufacturing", "proporción de empleos en manufactura"),
    ("economy", "jobs_naics_11", "j", "max", "share of jobs in farming, forestry and fishing", "proporción de empleos en agricultura, silvicultura y pesca"),
    ("economy", "jobs_naics_23", "j", "max", "share of jobs in construction", "proporción de empleos en construcción"),
    ("economy", "jobs_naics_42", "j", "max", "share of jobs in wholesale trade", "proporción de empleos en comercio al por mayor"),
    ("economy", "jobs_naics_44_45", "j", "max", "share of jobs in retail", "proporción de empleos en comercio al detal"),
    ("economy", "jobs_naics_48_49", "j", "max", "share of jobs in transportation and warehousing", "proporción de empleos en transporte y almacenaje"),
    ("economy", "jobs_naics_51", "j", "max", "share of jobs in information and media", "proporción de empleos en información y medios"),
    ("economy", "jobs_naics_52", "j", "max", "share of jobs in finance and insurance", "proporción de empleos en finanzas y seguros"),
    ("economy", "jobs_naics_54", "j", "max", "share of jobs in professional and technical services", "proporción de empleos en servicios profesionales y técnicos"),
    ("economy", "jobs_naics_56", "j", "max", "share of jobs in administrative and support services", "proporción de empleos en servicios administrativos y de apoyo"),
    ("economy", "jobs_naics_61", "j", "max", "share of jobs in private education", "proporción de empleos en educación privada"),
    ("economy", "jobs_naics_62", "j", "max", "share of jobs in health care and social assistance", "proporción de empleos en salud y asistencia social"),
    ("economy", "jobs_naics_71", "j", "max", "share of jobs in arts, entertainment and recreation", "proporción de empleos en artes, entretenimiento y recreación"),
    ("economy", "jobs_naics_81", "j", "max", "share of jobs in other services", "proporción de empleos en otros servicios"),
    ("economy", "self_employed_pct", "as", "max", "share of workers who are self-employed", "proporción de trabajadores por cuenta propia"),
    ("economy", "nonprofit_worker_pct", "as", "max", "share of workers at nonprofits", "proporción de trabajadores en organizaciones sin fines de lucro"),
    ("economy", "commute_walk_pct", "as", "max", "share of workers who walk to work", "proporción de trabajadores que caminan al trabajo"),
    ("economy", "commute_transit_pct", "as", "max", "share of workers who take public transportation", "proporción de trabajadores que usan transporte público"),
    ("economy", "work_from_home_pct", "as", "max", "share of workers who work from home", "proporción de trabajadores que trabajan desde la casa"),
    ("economy", "internet_subscription_pct", "as", "max", "share of homes with an internet subscription", "proporción de hogares con suscripción de internet"),
    ("economy", "hh_income_75k_plus_pct", "as", "max", "share of households earning $75,000 or more", "proporción de hogares con ingresos de $75,000 o más"),
    ("education", "he_enroll", "k", "max", "college students for its population", "estudiantes universitarios para su población"),
    ("education", "sch_ptr", "as", "min", "fewest public school students per teacher", "menos estudiantes de escuela pública por maestro"),
    ("energy", "en_batteries", "k", "max", "home and business batteries for its population", "baterías en hogares y negocios para su población"),
    ("energy", "en_ami_pct", "as", "max", "share of customers with smart meters", "proporción de clientes con contadores inteligentes"),
    ("environment", "wetland_pct", "as", "max", "share of land in wetlands", "proporción de tierra en humedales"),
    ("environment", "mangrove_km2", "as", "max", "most mangroves", "más mangles"),
    ("essentials", "ess_library_km", "as", "min", "shortest road distance to a library", "distancia más corta por carretera a una biblioteca"),
    ("essentials", "ess_pharmacy_km", "as", "min", "shortest road distance to a pharmacy", "distancia más corta por carretera a una farmacia"),
    ("facility", "libraries", "k", "max", "public libraries for its population", "bibliotecas públicas para su población"),
    ("facility", "fire_stations", "k", "max", "fire and EMS stations for its population", "estaciones de bomberos y emergencias médicas para su población"),
    ("gateway", "air_passengers", "as", "max", "most air passengers", "más pasajeros aéreos"),
    ("gateway", "ferry_passengers", "as", "max", "most ferry passengers", "más pasajeros de lancha"),
    ("hazard", "cre_risk0_pct", "as", "max", "share of residents with no risk factors (Community Resilience Estimates)", "proporción de residentes sin factores de riesgo (Estimados de Resiliencia Comunitaria)"),
    ("health", "hc_sites", "k", "max", "health center sites for its population", "sedes de centros de salud para su población"),
    ("housing", "pop_change_since_2020_pct", "as", "max", "population growth since 2020", "crecimiento de población desde 2020"),
    ("housing", "owner_occupied_pct", "as", "max", "share of homes lived in by their owners", "proporción de viviendas ocupadas por sus dueños"),
    ("housing", "median_home_value", "as", "max", "highest median home value", "valor mediano de vivienda más alto"),
    ("housing", "median_year_built", "as", "max", "newest homes (median year built)", "viviendas más nuevas (año mediano de construcción)"),
    ("housing", "seasonal_pct", "as", "max", "share of homes for seasonal or vacation use", "proporción de viviendas de uso de temporada o vacaciones"),
    ("housing", "apartments_5plus_pct", "as", "max", "share of homes in buildings of 5 or more units", "proporción de viviendas en edificios de 5 unidades o más"),
    ("housing", "avg_household_size", "as", "max", "largest households", "hogares más grandes"),
    ("housing", "median_hh_income", "as", "max", "highest median household income", "ingreso mediano del hogar más alto"),
    ("housing", "bachelors_pct", "as", "max", "share of adults with a bachelor's degree", "proporción de adultos con bachillerato"),
    ("infrastructure", "power_renewable_mw", "as", "max", "most renewable generating capacity", "más capacidad de generación renovable"),
    ("infrastructure", "power_mw", "as", "max", "most generating capacity", "más capacidad de generación"),
    ("jobs_reach", "jobs_reach_30_pct", "as", "max", "share of Puerto Rico's jobs within 30 minutes by car", "proporción de los empleos de Puerto Rico a 30 minutos en carro"),
    ("labor_sex", "lfpr_women", "as", "max", "share of women in the labor force", "proporción de mujeres en la fuerza laboral"),
    ("netmig_age", "netmig_20_29_pct", "as", "max", "highest net migration, ages 20 to 29 (2010–2020)", "migración neta más alta, 20 a 29 años (2010–2020)"),
    ("netmig_age", "netmig_65_plus_pct", "as", "max", "highest net migration, ages 65 and over (2010–2020)", "migración neta más alta, 65 años o más (2010–2020)"),
    ("nightlights", "ntl_radiance", "as", "max", "brightest at night (from space)", "más brillante de noche (desde el espacio)"),
    ("nonprofit", "npo_all", "k", "max", "nonprofit organizations for its population", "organizaciones sin fines de lucro para su población"),
    ("nonprofit", "npo_arts", "k", "max", "arts and culture nonprofits for its population", "organizaciones de arte y cultura para su población"),
    ("nonprofit", "npo_environment", "k", "max", "environment and animal nonprofits for its population", "organizaciones de ambiente y animales para su población"),
    ("nonprofit", "npo_religion", "k", "max", "religious organizations for its population", "organizaciones religiosas para su población"),
    ("nonprofit", "npo_mutual", "k", "max", "mutual and membership organizations for its population", "organizaciones mutuas y de membresía para su población"),
    ("population", "acs_under18_pct", "as", "max", "share of people under 18", "proporción de personas menores de 18 años"),
    ("population", "acs_age18to24_pct", "as", "max", "share of people aged 18 to 24", "proporción de personas de 18 a 24 años"),
    ("population", "acs_age65plus_pct", "as", "max", "share of people 65 and older", "proporción de personas de 65 años o más"),
    ("population", "acs_veteran_pct", "as", "max", "share of adults who are veterans", "proporción de adultos que son veteranos"),
    ("population", "acs_family_households_pct", "as", "max", "share of family households", "proporción de hogares de familia"),
    ("proficiency", "prof_read_pct", "as", "max", "share of public school students proficient in reading", "proporción de estudiantes de escuela pública con dominio en lectura"),
    ("proficiency", "prof_math_pct", "as", "max", "share of public school students proficient in math", "proporción de estudiantes de escuela pública con dominio en matemáticas"),
    ("providers", "prov_primary_care", "k", "max", "primary care physicians for its population", "médicos de atención primaria para su población"),
    ("providers", "prov_dentists", "k", "max", "dentists for its population", "dentistas para su población"),
    ("providers", "prov_pharmacists", "k", "max", "pharmacists for its population", "farmacéuticos para su población"),
    ("providers", "prov_other_physicians", "k", "max", "medical specialists for its population", "médicos especialistas para su población"),
    ("school_conditions", "crdc_nurse_pct", "as", "max", "share of schools with a nurse", "proporción de escuelas con enfermera"),
    ("slope", "slope_mean", "as", "max", "steepest land", "terreno más empinado"),
    ("storm_recovery", "storm_months_back", "as", "min", "quickest return of night-time light after Hurricane María", "regreso más rápido de la luz nocturna tras el huracán María"),
    ("traffic", "traffic_max_aadt", "as", "max", "busiest road", "carretera más transitada"),
    ("turnout", "turnout_pct", "as", "max", "highest election turnout (2024)", "participación electoral más alta (2024)"),
    ("vegetation", "veg_ndvi_med", "as", "max", "greenest land in summer (from space)", "tierra más verde en verano (desde el espacio)"),
    ("vegetation", "veg_dense_pct", "as", "max", "share of land with dense vegetation", "proporción de tierra con vegetación densa"),
    ("agriculture", "ag_farms", "k", "max", "farms for its population", "fincas para su población"),
    ("agriculture", "ag_small_farms", "k", "max", "small farms (under 10 cuerdas) for its population", "fincas pequeñas (menos de 10 cuerdas) para su población"),
    ("agriculture", "ag_large_farms", "k", "max", "large farms (100 cuerdas or more) for its population", "fincas grandes (100 cuerdas o más) para su población"),
    ("agriculture", "ag_harvested", "k", "max", "harvested cropland for its population", "tierra cosechada para su población"),
    ("agriculture", "ag_pasture", "k", "max", "pasture for its population", "pastos para su población"),
    ("agriculture", "ag_sales_per_farm", "as", "max", "highest sales per farm", "ventas por finca más altas"),
    ("agriculture", "ag_sales_crops", "d", "max", "crop sales per resident", "ventas de cosechas por residente"),
    ("agriculture", "ag_sales_livestock", "d", "max", "livestock and poultry sales per resident", "ventas de ganado y aves por residente"),
    ("agriculture", "ag_farms_60k", "k", "max", "farms selling $60,000 or more, for its population", "fincas que venden $60,000 o más, para su población"),
    ("agriculture", "ag_operator_female", "f", "max", "share of farms run by women", "proporción de fincas dirigidas por mujeres"),
    ("agriculture", "ag_operator_age", "as", "min", "youngest farmers (average age)", "agricultores más jóvenes (edad promedio)"),
    ("bridges", "bridges", "k", "max", "highway bridges for its population", "puentes de carretera para su población"),
    ("bridges", "bridges_poor_pct", "as", "min", "smallest share of bridges in poor condition", "menor proporción de puentes en malas condiciones"),
    ("buildings", "bld_n", "as", "max", "most buildings", "más edificios"),
    ("buildings", "bld_per_km2", "as", "min", "most open land (fewest buildings per km²)", "más terreno abierto (menos edificios por km²)"),
    ("care", "cms_hospitals", "k", "max", "hospitals for its population", "hospitales para su población"),
    ("care", "cms_nursing_homes", "k", "max", "certified nursing homes for its population", "hogares de cuido certificados para su población"),
    ("care", "cms_home_health", "k", "max", "home health agencies for its population", "agencias de salud en el hogar para su población"),
    ("care", "cms_hospice", "k", "max", "hospice providers for its population", "proveedores de hospicio para su población"),
    ("care", "cms_dialysis", "k", "max", "dialysis centers for its population", "centros de diálisis para su población"),
    ("care", "hc_drive_min", "as", "min", "shortest drive to a health center", "viaje en carro más corto a un centro de salud"),
    ("commuting", "work_elsewhere_pct", "c", "max", "share of workers with a job in their own municipio", "proporción de trabajadores con empleo en su propio municipio"),
    ("community", "bh_all", "k", "max", "mental health and substance use treatment centers for its population", "centros de tratamiento de salud mental y uso de sustancias para su población"),
    ("credit", "hmda_loan_amount", "d", "max", "home loan dollars per resident", "dólares en préstamos de vivienda por residente"),
    ("degrees", "deg_associate", "k", "max", "associate degrees for its population", "grados asociados para su población"),
    ("degrees", "deg_bachelor", "k", "max", "bachelor's degrees awarded for its population", "bachilleratos otorgados para su población"),
    ("degrees", "deg_graduate", "k", "max", "master's and doctoral degrees for its population", "maestrías y doctorados para su población"),
    ("degrees", "deg_field_business", "k", "max", "business degrees for its population", "grados en administración de empresas para su población"),
    ("degrees", "deg_field_education", "k", "max", "education degrees for its population", "grados en educación para su población"),
    ("degrees", "deg_field_social", "k", "max", "social science degrees for its population", "grados en ciencias sociales para su población"),
    ("economy", "qcew_private_jobs", "k", "max", "private-sector jobs for its population", "empleos privados para su población"),
    ("economy", "qcew_wages", "d", "max", "wages paid per resident", "salarios pagados por residente"),
    ("economy", "jobs_per_employed_resident", "as", "max", "jobs per employed resident", "empleos por residente empleado"),
    ("economy", "industry_hhi", "as", "min", "most varied mix of industries", "mezcla de industrias más variada"),
    ("economy", "gini", "as", "min", "most even incomes (Gini index)", "ingresos más parejos (índice de Gini)"),
    ("education", "sch_open", "k", "max", "public schools for its population", "escuelas públicas para su población"),
    ("education", "he_inst", "k", "max", "colleges and universities for its population", "colegios y universidades para su población"),
    ("energy", "en_battery_mwh", "k", "max", "battery storage for its population", "almacenamiento en baterías para su población"),
    ("environment", "wetland_km2", "as", "max", "most wetlands", "más humedales"),
    ("essentials", "ess_supermarket_km", "as", "min", "shortest road distance to a supermarket", "distancia más corta por carretera a un supermercado"),
    ("essentials", "ess_grocery_km", "as", "min", "shortest road distance to a food store", "distancia más corta por carretera a una tienda de alimentos"),
    ("essentials", "ess_bank_km", "as", "min", "shortest road distance to a bank or cooperativa", "distancia más corta por carretera a un banco o cooperativa"),
    ("facility", "police_stations", "k", "max", "police stations for its population", "cuarteles de policía para su población"),
    ("health", "hc_vans", "as", "max", "most health center mobile vans", "más unidades móviles de centros de salud"),
    ("housing", "population", "as", "max", "largest population", "población más grande"),
    ("housing", "population", "as", "min", "smallest population", "población más pequeña"),
    ("housing", "pop_change_since_2010_pct", "as", "max", "population growth since 2010", "crecimiento de población desde 2010"),
    ("housing", "detached_house_pct", "as", "max", "share of single-family detached homes", "proporción de casas unifamiliares independientes"),
    ("housing", "median_gross_rent", "as", "min", "lowest median rent", "renta mediana más baja"),
    ("housing", "median_owner_costs_no_mortgage", "as", "min", "lowest monthly costs for owners without a mortgage", "costos mensuales más bajos para dueños sin hipoteca"),
    ("housing", "median_age", "as", "min", "youngest population (median age)", "población más joven (edad mediana)"),
    ("housing", "per_capita_income", "as", "max", "highest per capita income", "ingreso per cápita más alto"),
    ("housing", "employment_rate_pct", "as", "max", "highest employment rate", "tasa de empleo más alta"),
    ("infrastructure", "power_plants", "as", "max", "most power plants", "más plantas de energía"),
    ("jobs_reach", "jobs_reach_45_pct", "as", "max", "share of Puerto Rico's jobs within 45 minutes by car", "proporción de los empleos de Puerto Rico a 45 minutos en carro"),
    ("labor_sex", "lfpr_women_prime", "as", "max", "share of women aged 25 to 54 in the labor force", "proporción de mujeres de 25 a 54 años en la fuerza laboral"),
    ("labor_sex", "lfpr_men", "as", "max", "share of men in the labor force", "proporción de hombres en la fuerza laboral"),
    ("labor_sex", "lfpr_gap", "as", "min", "smallest gap between men and women in the labor force", "menor brecha entre hombres y mujeres en la fuerza laboral"),
    ("netmig_age", "netmig_10_19_pct", "as", "max", "highest net migration, ages 10 to 19 (2010–2020)", "migración neta más alta, 10 a 19 años (2010–2020)"),
    ("netmig_age", "netmig_30_44_pct", "as", "max", "highest net migration, ages 30 to 44 (2010–2020)", "migración neta más alta, 30 a 44 años (2010–2020)"),
    ("netmig_age", "netmig_45_64_pct", "as", "max", "highest net migration, ages 45 to 64 (2010–2020)", "migración neta más alta, 45 a 64 años (2010–2020)"),
    ("netmig_age", "netmig_10_plus_pct", "as", "max", "highest net migration, ages 10 and over (2010–2020)", "migración neta más alta, 10 años o más (2010–2020)"),
    ("nightlights", "ntl_radiance", "as", "min", "darkest night sky (from space)", "cielo nocturno más oscuro (desde el espacio)"),
    ("nonprofit", "npo_501c3", "k", "max", "501(c)(3) charities for its population", "entidades benéficas 501(c)(3) para su población"),
    ("nonprofit", "npo_education", "k", "max", "education nonprofits for its population", "organizaciones educativas sin fines de lucro para su población"),
    ("nonprofit", "npo_health", "k", "max", "health nonprofits for its population", "organizaciones de salud sin fines de lucro para su población"),
    ("nonprofit", "npo_human", "k", "max", "human services nonprofits for its population", "organizaciones de servicios humanos para su población"),
    ("nonprofit", "npo_international", "k", "max", "international affairs nonprofits for its population", "organizaciones de asuntos internacionales para su población"),
    ("nonprofit", "npo_public", "k", "max", "public and community benefit nonprofits for its population", "organizaciones de beneficio público y comunitario para su población"),
    ("population", "acs_age_under3_pct", "as", "max", "share of children under 3", "proporción de niños menores de 3 años"),
    ("population", "acs_age3to4_pct", "as", "max", "share of children aged 3 and 4", "proporción de niños de 3 y 4 años"),
    ("population", "acs_age5to17_pct", "as", "max", "share of people aged 5 to 17", "proporción de personas de 5 a 17 años"),
    ("population", "acs_age25to44_pct", "as", "max", "share of people aged 25 to 44", "proporción de personas de 25 a 44 años"),
    ("population", "acs_age45to64_pct", "as", "max", "share of people aged 45 to 64", "proporción de personas de 45 a 64 años"),
    ("population", "acs_female_pct", "as", "max", "share of women and girls", "proporción de mujeres y niñas"),
    ("population", "acs_living_alone_pct", "as", "max", "share of people living on their own", "proporción de personas que viven solas"),
    ("population", "acs_english_lt_very_well_pct", "c", "max", "share of people who speak English very well", "proporción de personas que hablan inglés muy bien"),
    ("providers", "prov_psychiatrists", "k", "max", "psychiatrists for its population", "psiquiatras para su población"),
    ("providers", "prov_np_pa", "k", "max", "nurse practitioners and physician assistants for its population", "enfermeros practicantes y asistentes médicos para su población"),
    ("providers", "prov_mental_other", "k", "max", "psychologists, counselors and social workers for its population", "psicólogos, consejeros y trabajadores sociales para su población"),
    ("school_conditions", "crdc_students_counselor", "as", "min", "fewest students per school counselor", "menos estudiantes por consejero escolar"),
    ("school_conditions", "crdc_absent_pct", "as", "min", "lowest chronic absence from school", "menor ausentismo escolar crónico"),
    ("slope", "slope_mean", "as", "min", "flattest land", "terreno más llano"),
    ("storm_recovery", "storm_low_light_pct", "as", "max", "most night-time light kept after Hurricane María", "más luz nocturna conservada tras el huracán María"),
    ("traffic", "traffic_main_km", "k", "max", "main roads for its population", "carreteras principales para su población"),
    ("traffic", "traffic_poor_pct", "as", "min", "smoothest main roads", "carreteras principales más lisas"),
    ("housing", "median_owner_income", "as", "max", "highest median income of homeowners", "ingreso mediano de dueños de vivienda más alto"),
    ("housing", "median_renter_income", "as", "max", "highest median income of renters", "ingreso mediano de inquilinos más alto"),
    ("turnout", "ballots_per_adult_pct", "as", "max", "most ballots cast per adult (2024)", "más papeletas emitidas por adulto (2024)"),
    ("care", "cms_hospitals_er", "k", "max", "hospitals with an emergency room, for its population", "hospitales con sala de emergencias, para su población"),
    ("agriculture", "ag_land", "as", "max", "most farmland", "más tierra en fincas"),
    ("agriculture", "ag_sales", "as", "max", "highest farm sales", "ventas agrícolas más altas"),
    ("population", "acs_age18to44_pct", "as", "max", "share of people aged 18 to 44", "proporción de personas de 18 a 44 años"),
    ("_geo", "area_km2", "as", "max", "largest land area", "mayor extensión de tierra"),
    ("_geo", "area_km2", "as", "min", "smallest land area", "menor extensión de tierra"),
]
SKIPPED = []   # measures with no year that covers MIN_COVER municipios (rank() fills it; make_page.py and the tests read it)
HOW_UNIT = {"k": ("per 1,000 residents", "por cada 1,000 residentes"), "d": ("per resident", "por residente"), "j": ("% of its jobs", "% de sus empleos"),
            "f": ("% of its farms", "% de sus fincas")}


def load():
    """{file: (geo ids, names, {key: var})} for the files MEASURES uses, plus the population of the latest year and the jobs by year."""
    files = {}
    for f in sorted({m[0] for m in MEASURES if m[0] != "_geo"} | {"housing", "economy"}):
        D = json.loads((ROOT / "site" / "data" / f"{f}_series.json").read_text(encoding="utf-8"))
        files[f] = (D["geo"]["ids"], D["geo"]["names"], {v["key"]: v for v in D["vars"]})
    G = json.loads((ROOT / "site" / "data" / "municipios.geojson").read_text(encoding="utf-8"))   # land area from the outlines (Census AREALAND, m²)
    files["_geo"] = ([ft["properties"]["GEOID"] for ft in G["features"]], [ft["properties"]["municipality"] for ft in G["features"]],
                     {"area_km2": {"key": "area_km2", "unit": "km²", "years": {"2020": [round(ft["properties"]["AREALAND"] / 1e6, 1) for ft in G["features"]]}}})
    return files


def series(files, f, key, how):
    """(year, values of the 78 municipios in the order of housing's geo ids, moe or None) for one measure."""
    ids, _, V = files[f]
    hids = files["housing"][0][:-1] if files["housing"][0][-1] == "72" else files["housing"][0]
    v = V[key]
    at = {g: i for i, g in enumerate(ids)}
    pop_v = files["housing"][2]["population"]
    py = sorted(pop_v["years"])[-1]
    pop = dict(zip(files["housing"][0], pop_v["years"][py]))
    jobs_v = files["economy"][2]["qcew_jobs"]
    for y in sorted(v.get("years", {}))[-1:]:   # the latest year only: an older year is not put next to newer ones
        row = v["years"][y]
        vals = [row[at[g]] if g in at and at[g] < len(row) else None for g in hids]
        if sum(x is not None for x in vals) < MIN_COVER:
            return None
        if how == "k":
            vals = [None if x is None or not pop.get(g) else 1000 * x / pop[g] for x, g in zip(vals, hids)]
        elif how == "d":
            vals = [None if x is None or not pop.get(g) else x / pop[g] for x, g in zip(vals, hids)]
        elif how == "j":
            jr = jobs_v["years"].get(y)
            if not jr:
                return None
            ej = {g: jr[i] for i, g in enumerate(files["economy"][0]) if i < len(jr)}
            vals = [None if x is None or not ej.get(g) else 100 * x / ej[g] for x, g in zip(vals, hids)]
        elif how == "c":
            vals = [None if x is None else 100 - x for x in vals]
        elif how == "f":
            fr = V["ag_farms"]["years"].get(y)
            vals = [None if x is None or not fr or not fr[at[g]] else 100 * x / fr[at[g]] for x, g in zip(vals, hids)]
        moe = None
        if v.get("moe") and how in ("as", "c") and y in v["moe"]:
            mrow = v["moe"][y]
            moe = [mrow[at[g]] if g in at and at[g] < len(mrow) else None for g in hids]
        return int(y), vals, moe
    return None


def places(vals, direction):
    """The place of each municipio (1 = first); equal values share a place; None stays None."""
    sign = -1 if direction == "max" else 1
    order = sorted((sign * x, i) for i, x in enumerate(vals) if x is not None)
    out, prev, place = [None] * len(vals), None, 0
    for n, (x, i) in enumerate(order, 1):
        if x != prev:
            place, prev = n, x
        out[i] = place
    return out


def clear_lead(vals, moe, direction, leader):
    """A survey measure's first place counts only when the lead is larger than the two margins combined (90% confidence)."""
    if moe is None:
        return True
    sign = 1 if direction == "max" else -1
    rest = [(sign * x, i) for i, x in enumerate(vals) if x is not None and i != leader]
    if not rest:
        return True
    _, second = max(rest)
    m1, m2 = moe[leader], moe[second]
    if m1 is None or m2 is None:
        return False
    return abs(vals[leader] - vals[second]) > math.sqrt(m1 * m1 + m2 * m2)


def rank():
    files = load()
    hids = [g for g in files["housing"][0] if g != "72"]
    names = dict(zip(files["housing"][0], files["housing"][1]))
    table = []   # one row per measure: dict with places, values, firsts (clear) and the lead
    for f, key, how, direction, en, es in MEASURES:
        s = series(files, f, key, how)
        if not s:
            SKIPPED.append(f"{f}.{key}")
            continue
        year, vals, moe = s
        pl = places(vals, direction)
        firsts = [i for i, p in enumerate(pl) if p == 1]
        if len(firsts) > MAX_TIE or (len(firsts) == 1 and not clear_lead(vals, moe, direction, firsts[0])):
            firsts = []
        if key.startswith(GAINS) and firsts and vals[firsts[0]] <= 0:   # the highest net migration or growth is no first place when it is a loss
            firsts = []
        ordered = sorted((x for x in vals if x is not None), reverse=direction == "max")
        lead = abs(ordered[0] - ordered[1]) / (abs(ordered[1]) or 1) if len(ordered) > 1 else 0
        table.append({"file": f, "key": key, "how": how, "direction": direction, "en": en, "es": es, "year": year,
                      "values": vals, "places": pl, "firsts": firsts, "lead": lead, "moe": moe is not None, "unit": files[f][2][key].get("unit", "")})
    # 3. a maximum matching of municipios to measures where they are first; among equals, the larger relative lead
    owner = {}   # measure index -> municipio index
    def augment(i, seen):
        opts = sorted((m for m, row in enumerate(table) if i in row["firsts"]), key=lambda m: -table[m]["lead"])
        for m in opts:
            if m in seen:
                continue
            seen.add(m)
            if m not in owner or augment(owner[m], seen):
                owner[m] = i
                return True
        return False
    for i in sorted(range(len(hids)), key=lambda i: sum(i in r["firsts"] for r in table)):   # the municipios with fewest options first
        augment(i, set())
    record = {i: (m, 1) for m, i in owner.items()}
    # 4. the rest: their best place among the measures no one holds
    free = [m for m in range(len(table)) if m not in owner]
    for i in range(len(hids)):
        if i in record:
            continue
        best = min(((table[m]["places"][i], -table[m]["lead"], m) for m in free if table[m]["places"][i] is not None
                    and table[m]["places"][i] > 1 and table[m]["places"].count(table[m]["places"][i]) <= MAX_TIE), default=None)
        if best:
            record[i] = (best[2], best[0])
            free.remove(best[2])
    return hids, names, table, record


if __name__ == "__main__":
    hids, names, table, record = rank()
    firsts = sum(1 for m, p in record.values() if p == 1)
    print("skipped (coverage):", SKIPPED)
    print(f"{len(table)} measures; {firsts} of {len(hids)} municipios first at something; places of the rest: {sorted(p for m, p in record.values() if p > 1)}")
    for i, g in enumerate(hids):
        m, p = record.get(i, (None, None))
        r = table[m] if m is not None else None
        print(f"{names[g]:<16} {p}  {r['en'] if r else '-'}  {r['values'][i]:.2f} ({r['year']})" if r else f"{names[g]} -")
