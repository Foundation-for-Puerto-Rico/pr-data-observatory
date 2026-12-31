# Forest cover pilot

Use the public municipal boundaries in this folder for Salinas, six municipalities or all 78. They preserve the geometry and five-digit GEOID of the Observatory's municipal layer. The files contain no observations. No service connection is required for validation.

Normalize reviewed forest area estimates to the CSV header in forest_template.csv. Use hectares and a common valid observation mask across years for each municipality. Record the source version, forest definition, boundary version and mask identifier. Tree cover includes orchards and plantations in the existing 2017–2024 layer and cannot be substituted for forest here.

Run from the repository root with Python 3.

    python check_forest_pilot.py observations.csv --scope salinas
    python check_forest_pilot.py observations.csv --scope piloto
    python check_forest_pilot.py observations.csv --scope municipios --annual

The default comparison requires 2018 and 2025. Annual mode requires 2018 through 2025 inclusive. Passing validation only confirms internal consistency. Before publication, verify actual mask geometry, classification accuracy, source licensing and export rights.
