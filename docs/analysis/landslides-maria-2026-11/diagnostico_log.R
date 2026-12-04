# Saca los valores ajustados y los residuos del modelo log (el mismo de analisis_paso_a_paso.R, paso 4)
# para las gráficas de método del ejemplo de página. No cambia nada de tus scripts.
suppressPackageStartupMessages({library(readr); library(dplyr); library(tidyr)})
setwd("docs/analysis/landslides-maria-2026-11")   # run from the root of the repository
barrios <- read_csv("barrios.csv", show_col_types = FALSE)
y_tasa <- "deslizamientos_maria_por_km2"; y_conteo <- "deslizamientos_maria"; area <- "km2_mapeado_deslizamientos"
x_continuas <- c("pendiente_promedio_pct", "lluvia_anual_promedio_mm", "caudal_max_anual_promedio_m3s")
x_permeabilidad <- setdiff(grep("^pct_permeabilidad_", names(barrios), value = TRUE), c("pct_permeabilidad_moderadamente_alta", "pct_permeabilidad_muy_baja"))
x_ordenes <- setdiff(grep("^pct_orden_", names(barrios), value = TRUE), "pct_orden_inceptisols")
x_todas <- c(x_continuas, x_permeabilidad, x_ordenes)
datos <- barrios |> select(geoid_barrio, barrio, municipio, lluvia_estacion, all_of(c(y_tasa, y_conteo, area, x_todas))) |> drop_na() |> filter(.data[[area]] > 0)
datos_std <- datos |> mutate(across(all_of(x_todas), ~ as.numeric(scale(.x))))
m_log <- lm(reformulate(x_todas, response = paste0("log1p(", y_tasa, ")")), data = datos_std)
write_csv(data.frame(geoid_barrio = datos$geoid_barrio, ajustado = fitted(m_log), residuo = residuals(m_log)), "diagnostico_log.csv")
cat(nrow(datos), "barrios\n")
