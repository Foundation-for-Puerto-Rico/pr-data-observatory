# What plans say they will do: a pilot

PR Data Observatory | Roadmap area 2 pilot | built 2026-12-18 | [Download the items](../../../site/data/plan_items.json) | [Guide](../../plans.md)

> **Resumen en español.** Este piloto toma seis planes públicos y pone en la base de datos lo que cada uno dice que va a hacer: 344 acciones, proyectos y programas, cada uno con su costo estimado, los fondos que se buscan, quién lo dirige, dónde y en qué estado estaba, y el enlace a la página del plan donde lo dice. Un programa encontró cada cita y cada costo en su página. Las partidas se redactaron con ayuda de IA y una persona todavía no las ha revisado contra la página. Los costos de planes distintos no se suman.

**Drafted with AI assistance, not yet reviewed by a person.** Every quote and every stated cost below was found on its cited page by a program (`tools/plans/verify.py`). A person still has to read each item against its page. Each item is what the plan intended on the plan's date, not what happened since. Costs are the plans' own estimates in dollars of each plan's year: they are never added across plans.

## The six plans

| Plan | Date | Items | Items with a cost | Cost of those items, as estimated |
|---|---|---:|---:|---:|
| [Trujillo Alto hazard mitigation plan, 2021](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf) | 2021 | 61 | 54 | $208.00 million (2021 dollars) |
| [Puerto Rico state hazard mitigation plan, 2021](https://docs.pr.gov/files/DSP/Avisos%20Publicos/2021%20PR%20State%20Hazard%20Mitigation%20Plan%20Aug%202021.pdf) | 2021-08 | 42 | 0 | the plan gives no costs |
| [Economic and disaster recovery plan, 2018](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf) | 2018-08-08 | 40 | 32 | $6.3 billion (2018 dollars) |
| [Aguadilla hazard mitigation plan, 2024](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Agll-ApprovedHMP.pdf) | 2024 | 50 | 32 | $109.95 million (2023 dollars) |
| [Naguabo hazard mitigation plan, 2021](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Nagu-Approved-HMP.pdf) | 2021 | 46 | 17 | $336,567 in 2015 dollars (11 items); $5.42 million in 2020 dollars (5 items); $5.20 million in 2021 dollars (1 item) |
| [Guaynabo hazard mitigation plan, 2022](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf) | 2022 | 105 | 82 | $802.92 million (2022 dollars) |

## Four municipal hazard mitigation plans side by side

The municipal plans share one table layout (chapter 6, "Plan de Acción de Mitigación"), so one reader takes them all (`tools/plans/hmp_tables.py`). Each plan reports the state of its actions on its own date; the words differ from plan to plan, and the common status below is a reading of those words. Costs are each plan's own estimates and are not added across plans.

| Plan | Items | Proposed | Under evaluation | Prioritized | In progress | Funding approved | Done (as the plan states) | Dropped | Not stated | Items in a named barrio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Trujillo Alto hazard mitigation plan, 2021 | 61 | 36 | 13 |  | 2 | 1 | 8 | 1 |  | 9 |
| Aguadilla hazard mitigation plan, 2024 | 50 | 23 | 4 |  | 19 | 1 | 1 |  | 2 | 20 |
| Naguabo hazard mitigation plan, 2021 | 46 | 11 | 7 |  | 10 |  | 2 | 2 | 14 | 7 |
| Guaynabo hazard mitigation plan, 2022 | 105 | 37 | 30 | 13 | 16 |  |  |  | 9 | 65 |

Hazards the actions address (an action can address several):

| Plan | All hazards | Coastal erosion | Drought | Earthquakes | Fires | Flooding | Landslides | Other | Sea level rise | Storm surge | Tsunami | Strong winds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Trujillo Alto hazard mitigation plan, 2021 | 4 | 0 | 1 | 0 | 0 | 35 | 23 | 0 | 0 | 0 | 0 | 1 |
| Aguadilla hazard mitigation plan, 2024 | 9 | 2 | 0 | 4 | 1 | 32 | 4 | 0 | 3 | 1 | 6 | 2 |
| Naguabo hazard mitigation plan, 2021 | 12 | 4 | 0 | 2 | 0 | 24 | 3 | 1 | 0 | 2 | 4 | 3 |
| Guaynabo hazard mitigation plan, 2022 | 14 | 0 | 1 | 26 | 3 | 32 | 31 | 0 | 3 | 7 | 3 | 32 |

The ten largest cost estimates of the municipal plans, each in dollars of the year its plan states:

| Plan | Item | Status | Cost, as estimated | Where it says so |
|---|---|---|---:|---|
| Guaynabo hazard mitigation plan, 2022 | Coastal relocation, breakwater and wall in Pueblo Viejo | Under evaluation | $90.00 million (2022) | [Tabla 76, PP-33](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=367) |
| Trujillo Alto hazard mitigation plan, 2021 | Secondary weir downstream of the Carraízo dam | Proposed | $80.00 million (2021) | [Tabla 73, PE-34](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=263) |
| Guaynabo hazard mitigation plan, 2022 | Relocation, maintenance and outreach in eleven barrios | Under evaluation | $80.00 million (2022) | [Tabla 76, PP-35](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=368) |
| Guaynabo hazard mitigation plan, 2022 | Relocate families from the coastal zone of Pueblo Viejo | In progress | $50.00 million (2022) | [Tabla 76, PP-17](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=363) |
| Guaynabo hazard mitigation plan, 2022 | Bring structures in the traditional town center up to code | Under evaluation | $50.00 million (2022) | [Tabla 76, PP-28](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=365) |
| Guaynabo hazard mitigation plan, 2022 | Strengthen structures in Santa Rosa III | Under evaluation | $35.00 million (2022) | [Tabla 78, PE-18](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=379) |
| Guaynabo hazard mitigation plan, 2022 | Strengthen structures in Camarones (PR-835) | Under evaluation | $35.00 million (2022) | [Tabla 78, PE-19](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=379) |
| Guaynabo hazard mitigation plan, 2022 | Strengthen and rebuild homes in Pueblo Viejo | Not stated | $30.25 million (2022) | [Tabla 76, PP-3](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=360) |
| Aguadilla hazard mitigation plan, 2024 | Connector from Calle Burns to PR-110 | Not stated | $30.00 million (2023) | [Tabla 84, PE-1](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Agll-ApprovedHMP.pdf#page=331) |
| Guaynabo hazard mitigation plan, 2022 | Elevate more than 200 properties in Pueblo Viejo | In progress | $30.00 million (2022) | [Tabla 76, PP-18](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Guay-Approved-HMP.pdf#page=363) |

## Trujillo Alto: 61 mitigation actions and projects

The plan reports where each item stood in 2021:

| Status in 2021 (the plan's words) | Items | Cost of those items, as estimated |
|---|---:|---:|
| **Proposed** (Estrategia del plan anterior, no completada; Estrategia nueva) | 36 | $182.19 million |
| **Under evaluation** (Bajo evaluación con COR-3; Bajo evaluación con COR3; Bajo proceso de evaluación de área; …) | 13 | $8.75 million |
| **In progress** (En diseño) | 2 | $3.32 million |
| **Funding approved** (Proyecto aprobado por FEMA para Espacio Abierto, actualmente el Municipio está evaluando como implementar el uso para mitigar el riesgo del peligro de inundación de la quebrada Negrito) | 1 | not stated |
| **Done (as the plan states)** (Completado; Completado. Se destinaron fondos para los arreglos pertinentes; Completado. Se dieron fondos para tres (3) casas) | 8 | $11.74 million |
| **Dropped** (No se trabajará, no fue aprobado) | 1 | $2.00 million |

**What still needed money in 2021.** 45 items not reported as done, funded or dropped carry a cost estimate, together $194.26 million. The plan names possible sources, not awards. The same storm drain study is listed twice (P-7 and PE-20), so this total counts it twice.

| Possible source the plan names | Items | Cost of those items (an item can name several sources) |
|---|---:|---:|
| FEMA Hazard Mitigation Grant Program (section 404 of the Stafford Act) | 20 | $110.79 million |
| HUD Community Development Block Grant for Disaster Recovery (CDBG-DR) | 6 | $36.73 million |
| CDBG-DR City Revitalization program (the plans write "City Rev.") | 12 | $34.49 million |
| Municipal funds | 12 | $25.37 million |
| U.S. Environmental Protection Agency | 1 | $8.83 million |
| Federal funds, agency not named | 8 | $4.60 million |
| "Rural" funds, program not named | 2 | $2.44 million |

The ten largest of them:

| Item | Where the plan places it | Cost (2021 $) | Possible sources | Status in 2021 | Page |
|---|---|---:|---|---|---|
| PE-34: Secondary weir downstream of the Carraízo dam | Trujillo Alto | $80.00 million | Fondos 404 (FEMA) | Estrategia nueva | [p. 263](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=263) |
| PP-1: Relocation of families on the stream banks, Betania/Las Cruces | Betania/Las Cruces | $22.07 million | Fondos CDBG-DR | Estrategia del plan anterior, no completada | [p. 251](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=251) |
| P-2: Design of a shelter for hazard events | Trujillo Alto | $11.04 million | Fondos CDBG-DR | Estrategia del plan anterior, no completada | [p. 246](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=246) |
| PE-4: Clean the Rohena stream and build gabions in Antigua Vía | Antigua Vía | $11.04 million | Fondos City Rev. | Estrategia del plan anterior, no completada | [p. 254](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=254) |
| PRN-1: Restore the Los Guanos/Variante stream | Trujillo Alto | $8.83 million | Fondos Operacionales (Municipio), Fondos HMGP (FEMA) | Estrategia del plan anterior, no completada | [p. 252](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=252) |
| PRN-2: Restore the Blasina stream and relocate homes built over it | Trujillo Alto | $8.83 million | Fondos EPA | Estrategia del plan anterior, no completada | [p. 252](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=252) |
| P-3: Storm drain cleaning program (Public Works) | Trujillo Alto | $7.73 million | Fondos Operacionales (Municipio), Fondos HMGP (FEMA) | Estrategia del plan anterior, no completada | [p. 246](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=246) |
| PE-5: Sanitary sewer in the La PRRA community | La PRRA | $5.52 million | Fondos City Rev. | Estrategia del plan anterior, no completada | [p. 254](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=254) |
| PE-6: Gabions against landslides in González II | González II | $5.52 million | Fondos City Rev. | Evaluación del área | [p. 254](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=254) |
| PE-11: Sanitary sewer and septic tanks in Betania/Las Cruces | Betania/Las Cruces | $5.52 million | Fondos City Rev. | Estrategia del plan anterior, no completada | [p. 255](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=255) |

**Where.** 9 items name a Census barrio; 46 name a community, urbanization or sector, which the file keeps as written until community outlines are agreed.

| Barrio | Items | Codes |
|---|---:|---|
| St. Just | 4 | [PE-26](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=258), [PE-27](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=259), [PE-31](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=261), [SE-1](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=266) |
| Quebrada Negrito | 3 | [P-10](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=250), [PE-22](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=257), [PE-44](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=266) |
| Carraízo | 2 | [PE-42](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=265), [PE-43](https://docs.pr.gov/files/JP-Junta%20de%20Planificacion/Planes%20de%20Mitigaci%C3%B3n%20Aprobados/Actualizados%20por%20los%20municipios/Truj-Plan-ApprovedHMP.pdf#page=265) |

## The state plan: 42 island-wide actions

Table 6-3 names the agencies, the possible funding sources and the period of each action, but no cost and no priority level. 17 of the 42 actions are marked (*): partially or not completed in the 2016 plan and carried into the 2021 update ([the note under the table, p. 388](https://docs.pr.gov/files/DSP/Avisos%20Publicos/2021%20PR%20State%20Hazard%20Mitigation%20Plan%20Aug%202021.pdf#page=388)).

| Agency named | Actions |
|---|---:|
| PREMB | 28 |
| PRDoH (Vivienda) | 25 |
| COR3 | 17 |
| PRPB | 12 |
| DNER | 12 |
| EPA | 9 |
| PREPA | 4 |
| Local Government (Municipalities) | 4 |

Possible funding sources named most often: Government of Puerto Rico funds (38); HUD Community Development Block Grant for Mitigation (CDBG-MIT) (30); FEMA Emergency Management Performance Grants (29); FEMA Hazard Mitigation Grant Program (section 404 of the Stafford Act) (29); Municipal funds (11).

## The 2018 recovery plan: 40 economic actions

The plan gives a total cost for 32 of the 40 courses of action of the Economic sector, together $6.3 billion in 2018 dollars (one is a range; the lower end is counted). The plan does not track progress: every item is a proposal of August 2018.

| Item | Total cost (2018 $) | Possible funders | Page |
|---|---:|---|---|
| ECN 14: Direct Small Business Investment | $2.7 billion | CDBG-DR, DOC EDA, DOL, SBA, private insurance | [p. 388](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=388) |
| ECN 9: Invest in Agricultural Recovery Assistance | $1.8 billion | USDA, CDBG-DR, private insurance | [p. 386](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=386) |
| ECN 15: Redevelop Former Roosevelt Roads Naval Station | $500.00 million | PA, CDBG-DR, PRIDCO | [p. 389](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=389) |
| ECN 18: Compensate Farmers for Crop Losses | $250.00 million | USDA, private insurance | [p. 390](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=390) |
| ECN 10: BLUEtide INITIATIVE | $200.00 million to $300.00 million | CDBG-DR, FEMA, DOC EDA, NOAA, DOI, EPA, USDA, nongovernment sources | [p. 387](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=387) |
| ECN 7: Create Research Centers and Partnerships | $110.00 million | Multiple federal agencies | [p. 385](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=385) |
| ECN 37: PRIDCO Agriculture Parks | $100.00 million | CDBG-DR, USDA, DOC EDA | [p. 396](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=396) |
| ECN 23: Implement Job Creation Initiative | $80.00 million | DOC EDA, CDBG-DR, DOL, USDA | [p. 390](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=390) |
| ECN 2: Implement Workforce Development Programs | $68.00 million | CDBG-DR, DOL, DOC EDA, U.S. Department of Education, FEMA Dislocated Workers Program, nongovernment sources | [p. 235](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=235) |
| ECN 29: Design Puerto Rico “Open for Business” Campaign | $67.00 million | DOC EDA | [p. 393](https://prsciencetrust.org/wp-content/uploads/2019/01/pr-transformation-innovation-plan.pdf#page=393) |

7 name a place: ECN 15 Redevelop Former Roosevelt Roads Naval Station (Ceiba, inferred); ECN 16 Revitalize the Santurce Neighborhood of San Juan Through Business Development Activities (San Juan); ECN 17 Construct the Puerto Rico Science, Technology, and Research Trust’s Research and Development Center at Science City (San Juan, inferred); ECN 20 Rehabilitate Plaza Dársenas (San Juan); ECN 22 Rehabilitate Paseo de la Princesa and Princesa Building (San Juan); ECN 24 Revitalize the PR-127 Petrochemical Corridor in Guyanilla-Peñuelas (Guayanilla, Peñuelas); ECN 27 Rehabilitate Esperanza Boardwalk and Waterfront (Vieques).

## How to read this

- A **status** is what the plan said on its date. "Done" means the plan reported it done.
- A **possible source** of money is what the plan hoped to use. It is not an award.
- **Costs** are each plan's estimates. Plans estimate in different ways and in dollars of different years, so the brief never adds two plans.
- A place marked **inferred** is one the plan describes without naming its municipio.
- Method, rules and next steps: [docs/plans.md](../../plans.md).
