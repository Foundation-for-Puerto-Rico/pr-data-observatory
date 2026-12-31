/* PR Data Observatory core: the public facility layers of the 2D map and the 3D view, in one place. Public housing developments (HUD), tax credit housing projects
   (HUD's LIHTC database), fire and EMS stations (USGS), police stations (OpenStreetMap), city halls (OpenStreetMap), public libraries (USAC E-Rate) and historic
   places (NPS), each from its own file (data/<layer>.geojson, built by facilities.py and community_assets.py), and FPR's Eastern Region baseline (fpr_baseline.py): illegal dumping
   sites and the municipal routes FPR traced. The files hold only what may be drawn: what is counted
   and not drawn (HUD developments and LIHTC projects placed only at the center of an area, LIHTC projects for people who are homeless or living with HIV, NRHP private
   homes and haciendas, libraries with no sure place) is in each file's notes, never in its features.

     LAYERS[k]          { id (the switch), file, color, icon, label, source, attribution, line?, area? } for k in pubhousing, lihtc, fire, police, townhalls, libraries,
                        historic, reservoirs, rivers, groundwater, rain, dumping, fprroutes, publicos, links, traffic, bridges, airports, ferries, evcharge, broadband, oz, plants, powerlines, quakes, shaking; line: the file holds lines (FPR's traced routes, the público routes of the 2020 list, the simulated connections between municipios), drawn as lines, not circles, in one color or by class and width (lineStyle);
                        area: the file holds polygons filled by one property in classes ({ prop, breaks, colors, labels?, title? }: broadband, the FCC's H3 hexagons;
                        oz, the Opportunity Zones 2.0, rural or not; habitat, the USFWS critical habitat by kind of species), with a legend; labels: the classes' names when they are kinds, not ranges of a number
                        sized: points whose circle AREA is in proportion to a number and whose color is a category ({ prop, cat, k, min, cats, colors, labels, sizes, unit, title,
                        hollow }: plants, EIA's power plants by MW and main technology; bridges, FHWA's bridges by daily traffic and condition; evcharge, the charging
                        stations by ports); r instead of k: one radius for all (airports); rOf(p): a radius of its own (quakes, by magnitude); dflt: the category of a feature without one; hollow { prop, value, label, fill }: those features are drawn hollow, dashed in 2D
                        (a planned plant, a closed bridge, a station temporarily unavailable)
     areaClass(k, v)    the class (0..colors.length - 1) of a value of an area layer, -1 when there is none; legendHtml(k, d): its legend (area and sized layers), under the layer's note
     sizedStyle(k, p)   a sized layer's circle for a feature: { r (px), color, planned }; both renderers draw it the same way. A layer with sized.measures is colored by the measure
                        its picker chose (sizedSpec(k)); a point with no value is gray
     tip(k, p)          the 2D map's hover text of an area of an area layer
     popup(k, p, d)     the pop-up of a facility: its name, type, municipio, listing date (historic places), units and year placed in service (LIHTC) and source
                        line, nothing else (no contact fields, no address); for a layer with hazards: true, the hazard areas its point stands in (p.hz)
     HZ_FILE, attachHazards(k, d, hz)  facility_hazards.json (facility_exposure.py, decision 107 step 3): the flags of the flagged points of each tested layer, by
                        point; a renderer loads it once with the first tested layer and attaches each point's flags to its properties (p.hz: f flood, s sea level
                        rise, l landslide). The public schools (schools) carry their own flags in their file.
     noteText(k, d, where)  the note under the layer's switch: what is drawn, of how many, and what is counted but not drawn; where: where the view shows the counts by municipio
     addHelp(HELP)      the texts of the layers' help buttons (fac_<k>), translated when shown

   The renderers load this file first, on first use: js/facilities.js (2D, Leaflet; app.js facLoad) and js/facilities3d.js (3D, MapLibre; twin3d.js facLoad).
   Any renderer that reads Core.facilities draws every layer here, points, lines and areas alike, so a map added later gets them all (broadband included) by
   drawing the three kinds; a layer is added once, here.
   Their Spanish is the page's "facilities" module bundle (i18n_src/pages.json). */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('facilities', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { T, esc, num } = dep('text');
  const TK = (s) => s;
  // Every sequential layer here is shaded in the map's default ramp (sunset, Core.palettes.DEFAULT_RAMP; Francis, 2026-12-21), light to dark as the value rises;
  // SEQ_REV for a measure where the low value is the dark one (the year homes were built: older is darker). Kinds (Opportunity Zones, districts, habitat),
  // USGS's shaking colors and the diverging school change keep their own.
  const { ramp, DEFAULT_RAMP, RAMP_ORDER, RAMP_MENU } = dep('palettes'), SEQ = ramp(DEFAULT_RAMP), SEQ_REV = SEQ.slice().reverse();   // an English text translated where it is shown, with T() (the language tool reads it like T())
  const FPR_SOURCE = TK('FPR, Eastern Region baseline field survey ({date})');
  const LAYERS = {
    // decision 136, H1: the housing inventory, as a switch of its own in the Housing group. The same file and the same classes as the hexagon grid's "Housing units" measure (hexgrid.py).
    homes: { id: 'lyHomes', file: 'hex_grid.geojson', color: '#3182bd', icon: 'house', label: TK('Homes per km² (hexagons)'),
      area: { prop: 'h', breaks: [25, 100, 250, 800], colors: SEQ, labels: [TK('fewer than 25'), TK('25–99'), TK('100–249'), TK('250–799'), TK('800 or more')], title: TK('Housing units per km² (2020 Census)') },
      source: TK('Observatory hexagons of 1 km², all of equal area: housing units of the 2020 Census blocks'), attribution: TK('Homes: 2020 Census') },
    // decision 136, H2: persons per household by census tract, with people living alone (tract_layers.py: the published ACS tract values on the tracts' outlines).
    // A tract with no households is gray.
    hhsize: { id: 'lyHhSize', file: 'tract_layers.geojson', color: '#756bb1', icon: 'house', label: TK('Persons per household (census tracts)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'hs', d: 2, breaks: [2.2, 2.4, 2.6, 2.8], colors: SEQ, labels: [TK('under 2.20'), TK('2.20–2.39'), TK('2.40–2.59'), TK('2.60–2.79'), TK('2.80 or more')], title: TK('Persons per household (average)') },
        { prop: 'la', d: 1, breaks: [20, 27, 33, 40], colors: SEQ, labels: [TK('under 20%'), TK('20–26.9%'), TK('27–32.9%'), TK('33–39.9%'), TK('40% or more')], title: TK('People living alone (% of households)') }] },
      source: TK('Census Bureau, American Community Survey 5-year estimates {window}, by 2020 census tract'), attribution: TK('Households: Census Bureau ACS') },
    // decision 136, H4, H5, E1, E2 and D5: more measures of the same file, one switch per topic group. fmt says how a value is written: 'usd' in dollars, 'year' as a calendar year.
    // Only measures that are less reliable in under half of the tracts are here (tract_layers.py stops the build otherwise; docs/tract-layers.md lists the ones left out).
    tracthome: { id: 'lyTractHome', file: 'tract_layers.geojson', color: '#3182bd', icon: 'house', label: TK('Home value, rent and age of homes (census tracts)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'hv', d: 0, breaks: [100000, 120000, 140000, 170000], fmt: 'usd', colors: SEQ, labels: [TK('under $100,000'), TK('$100,000–$119,999'), TK('$120,000–$139,999'), TK('$140,000–$169,999'), TK('$170,000 or more')], title: TK('Median home value (owner-occupied homes)') },
        { prop: 'gr', d: 0, breaks: [450, 550, 650, 750], fmt: 'usd', colors: SEQ, labels: [TK('under $450'), TK('$450–$549'), TK('$550–$649'), TK('$650–$749'), TK('$750 or more')], title: TK('Median gross rent (per month)') },
        { prop: 'yb', d: 0, breaks: [1970, 1976, 1982, 1988], fmt: 'year', colors: SEQ_REV, labels: [TK('before 1970'), TK('1970–1975'), TK('1976–1981'), TK('1982–1987'), TK('1988 or later')], title: TK('Median year the homes were built') }] },
      source: TK('Census Bureau, American Community Survey 5-year estimates {window}, by 2020 census tract'), attribution: TK('Homes: Census Bureau ACS') },
    // hmda_tracts.py (decision 136, H8): home loans by census tract, the newest three years of HMDA together. Counts by tract; the average amount and the denial share
    // have no value under 10 loans or decided applications (decision 107). The legend's title names the measure in view.
    tractloans: { id: 'lyTractLoans', file: 'hmda_tracts.geojson', color: '#238b45', icon: 'account_balance', label: TK('Home loans (census tracts)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'ln', d: 1, breaks: [5, 8, 11, 16], colors: SEQ, labels: [TK('under 5'), TK('5–7.9'), TK('8–10.9'), TK('11–15.9'), TK('16 or more')], title: TK('Home loans made a year per 1,000 households') },
        { prop: 'pu', d: 1, breaks: [4.5, 7, 10, 14], colors: SEQ, labels: [TK('under 4.5'), TK('4.5–6.9'), TK('7–9.9'), TK('10–13.9'), TK('14 or more')], title: TK('Loans to buy a home a year per 1,000 households') },
        { prop: 'am', d: 0, breaks: [110000, 125000, 140000, 180000], fmt: 'usd', colors: SEQ, labels: [TK('under $110,000'), TK('$110,000–$124,999'), TK('$125,000–$139,999'), TK('$140,000–$179,999'), TK('$180,000 or more')], title: TK('Average amount of a home loan made') },
        { prop: 'dn', d: 1, breaks: [15, 19, 23, 27], colors: SEQ, labels: [TK('under 15%'), TK('15–18.9%'), TK('19–22.9%'), TK('23–26.9%'), TK('27% or more')], title: TK('Home loan applications denied (%)') }] },
      source: TK('Home Mortgage Disclosure Act data {years} (FFIEC and CFPB), by 2020 census tract; households: Census Bureau ACS {window}'), attribution: TK('Home loans: HMDA (FFIEC and CFPB)') },
    // businesses_hex.py (decision 136, E7): Overture's business listings counted in the 1 km² hexagons of hexgrid.py, counts only; a hexagon with fewer than 3
    // businesses is not drawn. The four groups share one set of classes, so a color means the same count in every group.
    businesses: { id: 'lyBusinesses', file: 'businesses_hex.geojson', color: '#d94801', icon: 'storefront', label: TK('Businesses per km² (hexagons)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'b', d: 0, breaks: [5, 10, 25, 75], colors: SEQ, labels: [TK('3–4'), TK('5–9'), TK('10–24'), TK('25–74'), TK('75 or more')], title: TK('Businesses per km²') },
        { prop: 'f', d: 0, breaks: [1, 3, 6, 15], colors: SEQ, labels: [TK('none'), TK('1–2'), TK('3–5'), TK('6–14'), TK('15 or more')], title: TK('Food and drink places per km²') },
        { prop: 's', d: 0, breaks: [1, 3, 6, 15], colors: SEQ, labels: [TK('none'), TK('1–2'), TK('3–5'), TK('6–14'), TK('15 or more')], title: TK('Shops per km²') },
        { prop: 'sv', d: 0, breaks: [1, 3, 6, 15], colors: SEQ, labels: [TK('none'), TK('1–2'), TK('3–5'), TK('6–14'), TK('15 or more')], title: TK('Services per km²') },
        { prop: 'hc', d: 0, breaks: [1, 3, 6, 15], colors: SEQ, labels: [TK('none'), TK('1–2'), TK('3–5'), TK('6–14'), TK('15 or more')], title: TK('Health care places per km²') }] },
      source: TK('Overture Maps Foundation, Places, release {release}: business listings counted in hexagons of 1 km²'), attribution: TK('Businesses: Overture Maps') },
    tractincome: { id: 'lyTractIncome', file: 'tract_layers.geojson', color: '#31a354', icon: 'work', label: TK('Income, poverty and work (census tracts)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'mi', d: 0, breaks: [19000, 22500, 27500, 36000], fmt: 'usd', colors: SEQ, labels: [TK('under $19,000'), TK('$19,000–$22,499'), TK('$22,500–$27,499'), TK('$27,500–$35,999'), TK('$36,000 or more')], title: TK('Median household income (per year)') },
        { prop: 'pv', d: 1, breaks: [28, 38, 46, 54], colors: SEQ, labels: [TK('under 28%'), TK('28–37.9%'), TK('38–45.9%'), TK('46–53.9%'), TK('54% or more')], title: TK('People below the poverty level (%)') },
        { prop: 'em', d: 1, breaks: [33, 38, 42, 48], colors: SEQ, labels: [TK('under 33%'), TK('33–37.9%'), TK('38–41.9%'), TK('42–47.9%'), TK('48% or more')], title: TK('Residents 16 and over who work (%)') }] },
      source: TK('Census Bureau, American Community Survey 5-year estimates {window}, by 2020 census tract'), attribution: TK('Income: Census Bureau ACS') },
    tractschool: { id: 'lyTractSchool', file: 'tract_layers.geojson', color: '#8856a7', icon: 'school', label: TK('Adults with a bachelor\'s degree (census tracts)'),
      area: { fill: .7, prop: 'ba', d: 1, breaks: [17, 23, 30, 38], colors: SEQ, labels: [TK('under 17%'), TK('17–22.9%'), TK('23–29.9%'), TK('30–37.9%'), TK('38% or more')], title: TK('Adults 25 and over with a bachelor\'s degree or higher (%)') },
      source: TK('Census Bureau, American Community Survey 5-year estimates {window}, by 2020 census tract'), attribution: TK('Schooling: Census Bureau ACS') },
    // crece_layers.py (decision 136, D6): the share of public school students at proficient or above on CRECE, by municipio; the menu under the layer picks the subject.
    // One set of classes for the four subjects, so that the colors mean the same share whichever subject is picked
    crece: { id: 'lyCrece', file: 'crece_munis.geojson', color: '#8856a7', icon: 'school', label: TK('Test results by municipio (CRECE)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'sp', d: 1, breaks: [35, 45, 55, 65], colors: SEQ, labels: [TK('under 35%'), TK('35–44.9%'), TK('45–54.9%'), TK('55–64.9%'), TK('65% or more')], title: TK('Students proficient in Spanish (CRECE, 2024-25)') },
        { prop: 'ma', d: 1, breaks: [35, 45, 55, 65], colors: SEQ, labels: [TK('under 35%'), TK('35–44.9%'), TK('45–54.9%'), TK('55–64.9%'), TK('65% or more')], title: TK('Students proficient in math (CRECE, 2024-25)') },
        { prop: 'en', d: 1, breaks: [35, 45, 55, 65], colors: SEQ, labels: [TK('under 35%'), TK('35–44.9%'), TK('45–54.9%'), TK('55–64.9%'), TK('65% or more')], title: TK('Students proficient in English (CRECE, 2024-25)') },
        { prop: 'sc', d: 1, breaks: [35, 45, 55, 65], colors: SEQ, labels: [TK('under 35%'), TK('35–44.9%'), TK('45–54.9%'), TK('55–64.9%'), TK('65% or more')], title: TK('Students proficient in science (CRECE, 2024-25)') }] },
      source: TK('Departamento de Educación de Puerto Rico, Perfil Escolar, standardized tests (CRECE), school year 2024-25, by municipio'), attribution: TK('Test results: Departamento de Educación (CRECE)') },
    pubhousing: { id: 'lyPubHousing', file: 'public_housing.geojson', hazards: true, color: '#6A3D9A', icon: 'home_work', label: TK('Public housing developments'),
      source: TK('HUD, Public Housing Developments (date of coverage {date})'), attribution: TK('Public housing: HUD') },
    lihtc: { id: 'lyLihtc', file: 'lihtc.geojson', color: '#AD1457', icon: 'house', label: TK('Tax credit housing projects'),
      source: TK('HUD, National LIHTC Database (release of {date})'), attribution: TK('Tax credit housing: HUD LIHTC Database') },
    // assisted_housing.py (decision 136, H6 and H7): rental buildings with a HUD rent subsidy and USDA Rural Development's rural rental projects, colored by program
    // (Okabe-Ito blue and orange). Only buildings for families that the source placed at the building are in the file; the notes count all of them
    assisted: { id: 'lyAssisted', file: 'assisted_housing.geojson', color: '#0072B2', icon: 'home_work', label: TK('Assisted rental housing'),
      sized: { cat: 'p', r: 6, cats: ['hud', 'usda'], colors: { hud: '#0072B2', usda: '#E69F00' }, labels: { hud: TK('HUD rent subsidy'), usda: TK('USDA rural rental loan') }, title: TK('Assisted rental buildings by program') },
      source: TK('HUD, Multifamily Properties - Assisted (coverage {hud}); USDA Rural Development, active rural rental projects (report of {usda})'), attribution: TK('Assisted housing: HUD, USDA Rural Development') },
    fire: { id: 'lyFire', file: 'fire_stations.geojson', hazards: true, color: '#C62828', icon: 'health_and_safety', label: TK('Fire and EMS stations'),
      source: TK('USGS, National Structures Dataset (loaded up to {date})'), attribution: TK('Fire stations: USGS The National Map') },
    police: { id: 'lyPolice', file: 'police_stations.geojson', hazards: true, color: '#1F3A93', icon: 'shield', label: TK('Police stations'),
      source: TK('© OpenStreetMap contributors, ODbL (data of {date})'), attribution: TK('Police stations © OpenStreetMap contributors (ODbL)') },
    libraries: { id: 'lyLibraries', file: 'libraries.geojson', hazards: true, color: '#0F7B6C', icon: 'menu_book', label: TK('Public libraries'),
      source: TK('USAC, E-Rate Supplemental Entity Information (updated {date}); location: Overture Maps Foundation'), attribution: TK('Libraries: USAC E-Rate; places © Overture Maps Foundation') },
    schools: { id: 'lySchools', file: 'public_schools.geojson', hazards: true, color: '#E65100', icon: 'school', label: TK('Public schools'),
      source: TK('NCES, Common Core of Data school directory, school year {date} (Urban Institute Education Data API)'), attribution: TK('Public schools: NCES Common Core of Data') },
    // colleges.py (decision 136, D1): the active campuses of NCES's IPEDS, the circle's area by fall students, the color by who controls the institution
    colleges: { id: 'lyColleges', file: 'colleges.geojson', color: '#009E73', icon: 'school', label: TK('Colleges and universities'),
      sized: { prop: 'students', cat: 'c', k: 0.14, min: 3, cats: ['pub', 'np', 'fp'], colors: { pub: '#0072B2', np: '#009E73', fp: '#D55E00' },
        labels: { pub: TK('Public'), np: TK('Private nonprofit'), fp: TK('Private for-profit') }, sizes: [500, 5000, 15000], unit: TK('students in the fall, by circle area'), title: TK('Colleges and universities by control and students') },
      source: TK('NCES, IPEDS directory and fall enrollment, {date} (Urban Institute Education Data API)'), attribution: TK('Colleges: NCES IPEDS') },
    // school_measures.py (decision 136, D4): the open public schools colored by one of three measures; the legend's picker chooses it, as in the hexagon grid
    schoolmeasures: { id: 'lySchoolMeasures', file: 'school_measures.geojson', color: '#D1495B', icon: 'school', label: TK('Public schools by a measure'),
      sized: { r: 5.5, pick: 0, title: TK('Public schools by a measure'), measures: [
        { prop: 'students', title: TK('Students'), breaks: [150, 250, 350, 500], colors: SEQ, labels: [TK('below 150'), '150–249', '250–349', '350–499', TK('500 or more')], none: TK('No count') },
        { prop: 'ratio', title: TK('Students per teacher'), breaks: [8, 9, 10, 12], colors: SEQ, labels: [TK('below 8'), '8–8.9', '9–9.9', '10–11.9', TK('12 or more')], none: TK('No count') },
        { prop: 'change', title: TK('Change in students over five years'), breaks: [-30, -20, -10, 0], colors: ['#b35806', '#e08214', '#fdb863', '#fee0b6', '#8073ac'], labels: [TK('fell more than 30%'), TK('fell over 20% to 30%'), TK('fell over 10% to 20%'), TK('fell 10% or less'), TK('the same or more')], none: TK('Other grades, or no earlier count') },
      ] },
      source: TK('NCES, Common Core of Data school directory, school year {date} (Urban Institute Education Data API)'), attribution: TK('Public schools: NCES Common Core of Data') },
    // closed_schools.py (decision 136, D2): public schools open in a year from 2010 and not open in the newest year; lighter where a school is open at the place today
    closedschools: { id: 'lyClosedSchools', file: 'closed_schools.geojson', color: '#6D4C41', icon: 'school', label: TK('Public schools closed since 2010'),
      sized: { cat: 'now', r: 4.5, dflt: 'n', cats: ['n', 'y'], colors: { n: '#6D4C41', y: '#BCAAA4' }, labels: { n: TK('No school open at the place today'), y: TK('A school is open at the place today') }, title: TK('Closed public schools by what stands at the place today') },
      source: TK('NCES, Common Core of Data school directory, school years 2010-11 to {date} (Urban Institute Education Data API)'), attribution: TK('Closed schools: NCES Common Core of Data') },
    // private_schools.py (decision 136, D3): private schools in a recent E-Rate request, at the Overture place of the same name; the ones with no sure place are only counted
    privateschools: { id: 'lyPrivateSchools', file: 'private_schools.geojson', color: '#6A1B9A', icon: 'school', label: TK('Private schools in the E-Rate program'),
      source: TK('USAC, E-Rate open data (read {date}); location: Overture Maps Foundation'), attribution: TK('Private schools: USAC E-Rate; places © Overture Maps Foundation') },
    historic: { id: 'lyHistoric', file: 'historic_places.geojson', color: '#8C4A12', icon: 'museum', label: TK('Historic places'),
      source: TK('NPS, National Register of Historic Places (edited up to {date})'), attribution: TK('Historic places: National Park Service') },
    townhalls: { id: 'lyTownhalls', file: 'town_halls.geojson', hazards: true, color: '#455A64', icon: 'account_balance', label: TK('City halls'),
      source: TK('© OpenStreetMap contributors, ODbL (data of {date})'), attribution: TK('City halls © OpenStreetMap contributors (ODbL)') },
    reservoirs: { id: 'lyReservoirs', file: 'reservoirs.geojson', color: '#1565C0', icon: 'water', label: TK('Reservoir levels'),
      source: TK('USGS Water Data: water-surface elevation (daily values to {date}; usual range from {years})'), attribution: TK('Reservoir levels: USGS Water Data') },
    rivers: { id: 'lyRivers', file: 'river_gauges.geojson', color: '#00838F', icon: 'water', label: TK('River flow'),
      source: TK('USGS Water Data: discharge (daily values to {date}; usual range from {years})'), attribution: TK('River flow: USGS Water Data') },
    groundwater: { id: 'lyGroundwater', file: 'groundwater.geojson', color: '#827717', icon: 'water', label: TK('Groundwater levels'),
      source: TK('USGS Water Data: depth to water (daily values to {date}; usual range from {years})'), attribution: TK('Groundwater levels: USGS Water Data') },
    rain: { id: 'lyRain', file: 'rain_gauges.geojson', color: '#EF6C00', icon: 'water', label: TK('Rainfall'),
      source: TK('USGS Water Data: precipitation (daily totals to {date}; usual range from {years})'), attribution: TK('Rainfall: USGS Water Data') },
    dumping: { id: 'lyDumping', file: 'illegal_dumping.geojson', color: '#6D4C41', icon: 'delete', label: TK('Illegal dumping sites'),
      source: FPR_SOURCE, attribution: TK('Illegal dumping sites: FPR') },
    fprroutes: { id: 'lyFprRoutes', file: 'fpr_routes.geojson', color: '#6A1B9A', icon: 'route', label: TK('Municipal routes mapped by FPR'), line: true,
      source: TK('FPR, routes traced in ArcGIS Pro for the Eastern Region baseline ({date})'), attribution: TK('Municipal routes mapped by FPR') },
    publicos: { id: 'lyPublicos', file: 'publicos.geojson', color: '#00695C', icon: 'directions_bus', label: TK('Público routes (2020 list)'), line: { weight: 2, opacity: .75 },
      source: TK('Instituto de Estadísticas de Puerto Rico and ACT, list of público routes published {date} (CC BY)'), attribution: TK('Público routes: Instituto de Estadísticas de Puerto Rico, ACT') },
    // ntm_stops.py (wanted row ntm-stops): the stops of the municipal services with no timetable feed, from the National Transit Map (1,050 in 8 services on 2026-12-28)
    ntmstops: { id: 'lyNtmStops', file: 'ntm_stops.geojson', color: '#6a3d9a', icon: 'directions_bus', label: TK('Municipal bus stops without a timetable'),
      source: TK('BTS National Transit Map, stops downloaded {date} (public domain)'), attribution: TK('Municipal bus stops: BTS National Transit Map') },
    traffic: { id: 'lyTraffic', file: 'traffic_roads.geojson', color: '#cc4c02', icon: 'directions_car', label: TK('Traffic on the main roads'),
      line: { prop: 'c', colors: { 1: '#fee391', 2: '#fec44f', 3: '#fe9929', 4: '#ec7014', 5: '#cc4c02', 6: '#8c2d04' },
        labels: { 1: TK('Fewer than 2,000 vehicles a day'), 2: TK('2,000 to 5,000'), 3: TK('5,000 to 10,000'), 4: TK('10,000 to 20,000'), 5: TK('20,000 to 40,000'), 6: TK('40,000 or more') },
        width: { prop: 'a', max: 80000, lo: 1.2, hi: 7 }, opacity: .9, title: TK('Annual average daily traffic, vehicles a day') },   // c: the class of the count (traffic.py CLASSES); yellow to dark brown, ColorBrewer YlOrBr
      source: TK('FHWA Highway Performance Monitoring System, Puerto Rico, data year {date}'), attribution: TK('Traffic: FHWA HPMS') },
    commute: { id: 'lyCommute', file: 'commute_roads.geojson', color: '#d7301f', icon: 'commute', label: TK('Workers on the roads (estimate)'),
      line: { prop: 'c', colors: { 1: '#fc8d59', 2: '#ef6548', 3: '#d7301f', 4: '#b30000', 5: '#990000', 6: '#7f0000' }, widths: { 1: 1, 2: 1.8, 3: 2.8, 4: 4, 5: 5.5, 6: 7.5 },
        labels: { 1: TK('Fewer than 500 workers'), 2: TK('500 to 1,000'), 3: TK('1,000 to 2,500'), 4: TK('2,500 to 5,000'), 5: TK('5,000 to 10,000'), 6: TK('10,000 or more') },
        opacity: .85, title: TK('Workers on their way to work on a weekday (estimate)') },   // c: the class of v (commute_roads.py CLASSES); wider and darker red with more workers, the dark half of ColorBrewer OrRd, readable over the daytime-change shading
      source: TK('FPR estimate from the Census Bureau\'s commuting flows ({date}), OpenStreetMap roads and Overture places'), attribution: TK('Workers on the roads: FPR estimate; Census Bureau, OpenStreetMap') },
    links: { id: 'lyLinks', file: 'simulated_links.geojson', color: '#e66101', icon: 'route', label: TK('Simulated connections between municipios'),
      line: { prop: 'c', colors: { 1: '#e66101', 2: '#5e3c99' }, labels: { 1: TK('No route listed'), 2: TK('Público route on the 2020 list') }, width: { prop: 'workers', max: 7500, lo: 2, hi: 9 }, dash: [6, 5], opacity: .8,
        title: TK('Simulated connections, by what is listed today') },   // c: 1 no route listed, 2 a público route on the 2020 list (transit_links.py); orange and purple as on transit-links.html
      source: TK('Simulated by FPR from Census commuting flows {date}, published timetables and OpenStreetMap roads; not a proposed route'), attribution: TK('Simulated connections: FPR; Census Bureau; © OpenStreetMap contributors') },
    bridges: { id: 'lyBridges', file: 'bridges.geojson', color: '#b2182b', icon: 'foundation', label: TK('Bridges and tunnels'),
      // c: FHWA's condition (the lowest of the deck, superstructure and substructure ratings, or the culvert's); red to blue (ColorBrewer RdBu, safe for color-vision deficiency)
      sized: { prop: 'a', cat: 'c', k: 0.024, min: 2.5, cats: ['P', 'F', 'G', 'T'], colors: { P: '#b2182b', F: '#f4a582', G: '#2166ac', T: '#424242' },
        labels: { P: TK('Poor condition'), F: TK('Fair condition'), G: TK('Good condition'), T: TK('Tunnel') }, sizes: [5000, 50000, 200000], unit: TK('vehicles a day, by circle area'),
        hollow: { prop: 'o', value: 'K', label: TK('closed'), fill: '#b2182b' }, title: TK('Bridges by condition; circle area by daily traffic') },
      source: TK('FHWA National Bridge Inventory {date} and National Tunnel Inventory'), attribution: TK('Bridges and tunnels: FHWA') },
    airports: { id: 'lyAirports', file: 'airports.geojson', hazards: true, color: '#0072B2', icon: 'flight', label: TK('Airports and heliports'),
      sized: { cat: 'cat', r: 6, cats: ['commercial', 'airport', 'heliport'], colors: { commercial: '#0072B2', airport: '#56B4E9', heliport: '#CC79A7' },
        labels: { commercial: TK('Airport certificated for airline service'), airport: TK('Public-use airport'), heliport: TK('Heliport owned by a public body') }, title: TK('Airports and heliports by kind') },
      source: TK('FAA airport data in effect {date} (through the National Transportation Atlas Database)'), attribution: TK('Airports: FAA') },
    ferries: { id: 'lyFerries', file: 'ferry_routes.geojson', color: '#0072B2', icon: 'directions_boat', label: TK('Ferry routes and passengers'),
      line: { width: { prop: 'pax', max: 650000, lo: 2.5, hi: 8 }, dash: [8, 5], opacity: .85 },
      source: TK('BTS National Census of Ferry Operators, data year {date}'), attribution: TK('Ferry routes: BTS') },
    evcharge: { id: 'lyEvCharge', file: 'ev_stations.geojson', color: '#009E73', icon: 'ev_station', label: TK('Public EV charging stations'),
      sized: { prop: 'ports', cat: 'kind', k: 3.7, min: 3.5, cats: ['dc', 'l2'], colors: { dc: '#009E73', l2: '#56B4E9' },
        labels: { dc: TK('With DC fast charging'), l2: TK('Level 2 only') }, sizes: [1, 3, 6], unit: TK('charging ports, by circle area'),
        hollow: { prop: 'status', value: 'unavailable', label: TK('temporarily unavailable'), fill: '#56B4E9' }, title: TK('Charging stations by the fastest charging; circle area by ports') },
      source: TK('US DOE Alternative Fuels Data Center, stations updated {date} (through the National Transportation Atlas Database)'), attribution: TK('EV charging: US DOE AFDC') },
    broadband: { id: 'lyBroadband', file: 'broadband_hex.geojson', color: '#c4452c', icon: 'wifi', label: TK('Broadband gaps (FCC hexagons)'),
      area: { prop: 'below_pct', breaks: [1, 5, 15, 35], colors: SEQ },   // the classes and colors of broadband.html's map (decision 99 (c))
      source: TK('FCC, Broadband Data Collection: fixed broadband availability as of {date}; tiers as NTIA\'s BEAD program defines them'), attribution: TK('Broadband: FCC Broadband Data Collection') },
    hexgrid: { id: 'lyHexgrid', file: 'hex_grid.geojson', color: '#3182bd', icon: 'hexagon', label: TK('Hexagon grid (1 km²)'),
      area: { pick: 0, measures: [   // one grid, several measures: the legend's picker chooses which shades the hexagons (hexgrid.py; every cell is 1 km², so a count is a density)
        { prop: 'p', breaks: [50, 200, 500, 1500], colors: SEQ, labels: [TK('fewer than 50'), TK('50–199'), TK('200–499'), TK('500–1,499'), TK('1,500 or more')], title: TK('Residents per km² (2020 Census)') },
        { prop: 'h', breaks: [25, 100, 250, 800], colors: SEQ, labels: [TK('fewer than 25'), TK('25–99'), TK('100–249'), TK('250–799'), TK('800 or more')], title: TK('Housing units per km² (2020 Census)') },
        { prop: 'b', breaks: [50, 150, 400, 1000], colors: SEQ, labels: [TK('fewer than 50'), TK('50–149'), TK('150–399'), TK('400–999'), TK('1,000 or more')], title: TK('Buildings per km²') },
        { prop: 'bf', breaks: [1, 2.5, 5, 15], colors: SEQ, labels: [TK('under 1%'), TK('1–2.4%'), TK('2.5–4.9%'), TK('5–14.9%'), TK('15% or more')], title: TK('Land under buildings (% of the hexagon)') },
        { prop: 'pf', breaks: [1, 10, 50, 90], colors: SEQ, labels: [TK('under 1%'), TK('1–9%'), TK('10–49%'), TK('50–89%'), TK('90% or more')], title: TK('Residents in FEMA\'s 1% flood area (%)') },
        { prop: 't', d: 1, breaks: [30, 33, 36, 40], colors: SEQ, labels: [TK('under 30 °C'), TK('30–32.9 °C'), TK('33–35.9 °C'), TK('36–39.9 °C'), TK('40 °C or more')], title: TK('Surface temperature, summer mornings (Landsat, °C, median)') },
        { prop: 'g', d: 2, breaks: [0.3, 0.5, 0.7, 0.8], colors: SEQ, labels: [TK('under 0.30'), TK('0.30–0.49'), TK('0.50–0.69'), TK('0.70–0.79'), TK('0.80 or more')], title: TK('Greenness, summer (NDVI, Sentinel-2, median)') },
        { prop: 's', d: 1, breaks: [5, 15, 30, 45], colors: SEQ, labels: [TK('under 5%'), TK('5–14.9%'), TK('15–29.9%'), TK('30–44.9%'), TK('45% or more')], title: TK('Slope of the land (%, mean)') }] },
      source: TK('Observatory hexagons of 1 km², all of equal area: 2020 Census blocks, building footprints (Overture, {release}), FEMA\'s flood hazard areas, Landsat surface temperature and Sentinel-2 greenness of the summers {summers}, and USGS 3DEP elevation. Contains modified Copernicus Sentinel data.'), attribution: TK('Hexagons: 2020 Census, Overture buildings, FEMA, USGS Landsat and 3DEP, Copernicus Sentinel-2') },
    birds: { id: 'lyBirds', file: 'birds_hex.geojson', color: '#31a354', icon: 'raven', label: TK('Birds reported (eBird, hexagons of 1 km²)'),
      area: { pick: 0, measures: [   // birds_hex.py: only hexagons with records from 3 or more eBird locations; listed species never counted (decision 130, step 2)
        { prop: 'sp', breaks: [15, 25, 35, 50], colors: SEQ, labels: [TK('fewer than 15'), TK('15–24'), TK('25–34'), TK('35–49'), TK('50 or more')], title: TK('Bird species reported, 2021–2025') },
        { prop: 'cl', breaks: [5, 10, 20, 50], colors: SEQ, labels: [TK('fewer than 5'), TK('5–9'), TK('10–19'), TK('20–49'), TK('50 or more')], title: TK('eBird checklists, 2021–2025') }] },
      source: TK('eBird Observation Dataset (Cornell Lab of Ornithology), through GBIF, CC BY 4.0: edition of {date}, records of {from} to {to}'), attribution: TK('Birds: eBird through GBIF') },
    oz: { id: 'lyOz', file: 'oz_tracts.geojson', color: '#5e3c99', icon: 'work', label: TK('Opportunity Zones 2.0'),
      area: { prop: 'c', breaks: [2], colors: ['#5e3c99', '#e66101'], labels: [TK('Zone, not rural'), TK('Zone, rural')], title: TK('Opportunity Zones 2.0, by rural status') },   // c: 1 not rural, 2 rural (opportunity_zones.py); purple and orange stay apart for color-blind readers, as on opportunity-zones.html
      source: TK('US Treasury, Qualified Opportunity Zones designated on {date} for {from} to {to}; 2020 census tracts'), attribution: TK('Opportunity Zones: US Treasury') },
    // program_areas.py (decision 136, P2 and E4): the census tracts two federal programs name. qct: HUD's Qualified Census Tracts (one class). nmtctracts: the
    // CDFI Fund's low-income communities for the New Markets Tax Credit, c 1 with no distress mark, 2 severe distress, 3 deep distress (classes 2, 4 and 5 of the default ramp)
    qct: { id: 'lyQct', file: 'qct_tracts.geojson', color: '#00796B', icon: 'home_work', label: TK('Qualified Census Tracts'),
      area: { prop: 'c', breaks: [], colors: ['#00796B'], labels: [TK('Qualified Census Tract')], title: TK('Qualified Census Tracts for the housing tax credit') },
      source: TK('HUD, Qualified Census Tracts for {date}; 2020 census tracts'), attribution: TK('Qualified Census Tracts: HUD') },
    nmtctracts: { id: 'lyNmtcTracts', file: 'nmtc_tracts.geojson', color: '#cc4c02', icon: 'work', label: TK('Low-income community tracts (New Markets Tax Credit)'),
      area: { prop: 'c', breaks: [2, 3], colors: [SEQ[1], SEQ[3], SEQ[4]], labels: [TK('Low-income community'), TK('Severe distress'), TK('Deep distress')], title: TK('Low-income communities for the New Markets Tax Credit') },
      source: TK('US Treasury, CDFI Fund, New Markets Tax Credit low-income communities and distress; American Community Survey {date}; 2020 census tracts'), attribution: TK('Low-income communities: CDFI Fund') },
    // money_layers.py (decision 136, P4): four sums the observatory holds by municipio, in dollars per resident; the menu under the layer picks one.
    // Only money a source places in one municipio is in the file; the note says how much of the whole that is
    munimoney: { id: 'lyMuniMoney', file: 'money_munis.geojson', color: '#e6550d', icon: 'account_balance', label: TK('Public money per resident (municipios)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'cp', d: 0, breaks: [1000, 2500, 3500, 5000], fmt: 'usd', colors: SEQ, labels: [TK('under $1,000'), TK('$1,000–$2,499'), TK('$2,500–$3,499'), TK('$3,500–$4,999'), TK('$5,000 or more')], title: TK('Capital plan, fiscal years 2026 to 2029 (dollars per resident)') },
        { prop: 'dr', d: 0, breaks: [15, 100, 300, 600], fmt: 'usd', colors: SEQ, labels: [TK('under $15'), TK('$15–$99'), TK('$100–$299'), TK('$300–$599'), TK('$600 or more')], title: TK('Disaster recovery grants (HUD CDBG-DR and CDBG-MIT), 2019 to 2025 (dollars per resident)') },
        { prop: 'pa', d: 0, breaks: [1200, 1700, 2400, 5000], fmt: 'usd', colors: SEQ, labels: [TK('under $1,200'), TK('$1,200–$1,699'), TK('$1,700–$2,399'), TK('$2,400–$4,999'), TK('$5,000 or more')], title: TK('FEMA Public Assistance, 2017 to 2025 (dollars per resident)') },
        { prop: 'cd', d: 0, breaks: [80, 95, 110, 130], fmt: 'usd', colors: SEQ, labels: [TK('under $80'), TK('$80–$94'), TK('$95–$109'), TK('$110–$129'), TK('$130 or more')], title: TK('Yearly community development grants (HUD CDBG), 2019 to 2025 (dollars per resident)') }] },
      source: TK('Puerto Rico Planning Board (PICA), USAspending and OpenFEMA, summed by municipio; residents: Census Bureau estimates of July 1, 2025'), attribution: TK('Public money: Planning Board, USAspending, OpenFEMA') },
    // fema_homes.py (decision 136, H9): homes where a FEMA inspector found damage after four disasters, by ZIP code area, per 100 housing units of the 2020 Census;
    // the menu under the layer picks the disaster. A count from 1 to 9 is never in the file (k_s: fewer than 10)
    femahomes: { id: 'lyFemaHomes', file: 'fema_homes_zip.geojson', color: '#de2d26', icon: 'house', label: TK('Homes FEMA inspected after disasters (ZIP codes)'),
      area: { pick: 0, fill: .7, measures: [
        { prop: 'ma', d: 1, breaks: [12, 17, 25, 33], colors: SEQ, labels: [TK('under 12'), TK('12 to under 17'), TK('17 to under 25'), TK('25 to under 33'), TK('33 or more')], title: TK('Hurricane María, 2017: homes with damage per 100 homes') },
        { prop: 'fi', d: 1, breaks: [2, 3, 4.5, 6.5], colors: SEQ, labels: [TK('under 2'), TK('2 to under 3'), TK('3 to under 4.5'), TK('4.5 to under 6.5'), TK('6.5 or more')], title: TK('Hurricane Fiona, 2022: homes with damage per 100 homes') },
        { prop: 'eq', d: 1, breaks: [1.5, 3, 6, 9], colors: SEQ, labels: [TK('under 1.5'), TK('1.5 to under 3'), TK('3 to under 6'), TK('6 to under 9'), TK('9 or more')], title: TK('Earthquakes, 2020: homes with damage per 100 homes') },
        { prop: 'ir', d: 1, breaks: [0.5, 1, 3, 6], colors: SEQ, labels: [TK('under 0.5'), TK('0.5 to under 1'), TK('1 to under 3'), TK('3 to under 6'), TK('6 or more')], title: TK('Hurricane Irene, 2011: homes with damage per 100 homes') }] },
      source: TK('FEMA, Housing Assistance Program Data for owners and renters (OpenFEMA), read {date}; ZIP code areas and housing units of the 2020 Census'), attribution: TK('Inspected homes: FEMA (OpenFEMA)') },
    plants: { id: 'lyPlants', file: 'power_plants.geojson', hazards: true, color: '#E69F00', icon: 'bolt', label: TK('Power plants'),
      // Okabe-Ito colors (safe for color-vision deficiency), in the groups of power_plants.py TECH; circle area in proportion to MW (r = k * sqrt(MW) px, at least min)
      sized: { prop: 'mw', cat: 'tech', k: 0.55, min: 3, cats: ['oil', 'gas', 'coal', 'solar', 'wind', 'hydro', 'battery', 'landfill'],
        colors: { oil: '#E69F00', gas: '#CC79A7', coal: '#000000', solar: '#F0E442', wind: '#56B4E9', hydro: '#009E73', battery: '#0072B2', landfill: '#D55E00' },
        labels: { oil: TK('Oil'), gas: TK('Natural gas'), coal: TK('Coal'), solar: TK('Solar'), wind: TK('Wind'), hydro: TK('Hydroelectric'), battery: TK('Batteries'), landfill: TK('Landfill gas') },
        sizes: [10, 100, 500, 1500], unit: TK('MW, by circle area'), hollow: { prop: 'status', value: 'planned', also: ['built'], label: TK('planned, under construction, or not yet in commercial operation'), fill: '#F0E442' },   // built: an added plant, power_plants.py
        title: TK('Power plants by main technology; circle area by capacity (MW)') },
      source: TK('US EIA, Form EIA-860M: plants of 1 MW or more, operating or planned, in the file of {date}'), attribution: TK('Power plants: US EIA (EIA-860M); built solar plants placed with © OpenStreetMap contributors') },
    powerlines: { id: 'lyPowerLines', file: 'power_lines.geojson', color: '#4a1486', icon: 'bolt', label: TK('Transmission lines'),
      // purples that stay apart from the plants' colors; width carries the voltage too, for readers who cannot tell the shades apart (decision 104 (c): shape only, no substations)
      line: { prop: 'kv', colors: { 230: '#4a1486', 115: '#7b6bb5', 38: '#a39fc9' }, widths: { 230: 3.4, 115: 2.2, 38: 1.3 }, order: ['230', '115', '38'], dashProp: 'cable', under: 'fac-plants',
        labels: { 230: TK('230 kV'), 115: TK('115 kV'), 38: TK('38 kV (about half mapped)') }, title: TK('Transmission lines by voltage') },
      source: TK('© OpenStreetMap contributors, ODbL: power lines and cables of 230, 115 and 38 kV, data of {date}, simplified to about 100 m'), attribution: TK('Transmission lines © OpenStreetMap contributors (ODbL)') },
    quakes: { id: 'lyQuakes', file: 'earthquakes.geojson', color: '#d7191c', icon: 'earthquake', label: TK('Earthquakes'),
      // earthquakes.py (decision 121): magnitude 2.5 or more since 2000; the last 30 days read live from USGS before the layer is drawn (GAUGE.quakes.first).
      // Color by when, from ColorBrewer RdYlBu (red, orange, blue stay apart for color-blind readers); radius by magnitude, 1.5 px at 2.5 to about 14 px at 6.4
      sized: { prop: 'm', cat: 'w', dflt: 'old', rOf: (p) => 1.5 + 2.2 * Math.pow(Math.max(0, (+p.m || 0) - 2.5), 1.25), cats: ['new', 'seq', 'old'], colors: { new: '#d7191c', seq: '#fdae61', old: '#4575b4' },
        labels: { new: TK('In the last 30 days'), seq: TK('The 2019-2020 southwest sequence'), old: TK('Other years since 2000') }, sizes: [3, 4, 5, 6], unit: TK('magnitude, by circle size'),
        title: TK('Earthquakes by when they happened; circle size by magnitude') },
      source: TK('USGS ComCat earthquake catalog, with the locations of the Puerto Rico Seismic Network: magnitude 2.5 or more since 2000, to {date}'), attribution: TK('Earthquakes: USGS ComCat, Puerto Rico Seismic Network') },
    shaking: { id: 'lyShaking', file: 'shakemap.geojson', color: '#ffc600', icon: 'earthquake', label: TK('Shaking of the strongest earthquakes'),
      // shakemap.py (decision 121): USGS ShakeMap intensity in bands of the Modified Mercalli scale for each earthquake of magnitude 5 or more with a ShakeMap;
      // area.events: the file holds several earthquakes (property e) and the legend's picker draws one (d.events; the first choice is d.notes.default).
      // The colors are USGS's own for intensity IV to IX, the scale readers know from its maps.
      area: { events: true, pick: null, prop: 'c', breaks: [5, 6, 7, 8, 9], colors: ['#80ffff', '#7cff90', '#ffff00', '#ffc600', '#ff9100', '#fd0000'],
        labels: [TK('IV, light'), TK('V, moderate'), TK('VI, strong'), TK('VII, very strong'), TK('VIII, severe'), TK('IX or more, violent')], title: TK('Shaking intensity (Modified Mercalli)'),
        felt: [TK('Light shaking'), TK('Moderate shaking'), TK('Strong shaking'), TK('Very strong shaking'), TK('Severe shaking'), TK('Violent shaking')] },
      source: TK('USGS ShakeMap: the shaking estimated from recordings and a model; the 1918, 1920 and 1943 earthquakes from USGS\'s ShakeMap Atlas, rebuilt from historical reports'), attribution: TK('Shaking: USGS ShakeMap') },
    // legislative_districts.py (decision 127): the 40 representative districts of the House, filled by the senatorial district that holds them (five each), with
    // a dark outline (area.outline) and a light fill (area.fill), so the base map stays readable; the picker under the layer shows one district (distParts, distCard).
    // Okabe-Ito colors, safe for color-vision deficiency; the light fill keeps neighbors apart by outline as well as color.
    districts: { id: 'lyDistricts', file: 'legislative_districts.geojson', color: '#1d2433', icon: 'account_balance', label: TK('Legislative districts'),
      area: { prop: 's', breaks: [2, 3, 4, 5, 6, 7, 8], colors: ['#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00', '#CC79A7', '#999999'], fill: .3, outline: '#1d2433',
        labels: [TK('I San Juan'), TK('II Bayamón'), TK('III Arecibo'), TK('IV Mayagüez-Aguadilla'), TK('V Ponce'), TK('VI Guayama'), TK('VII Humacao'), TK('VIII Carolina')],
        title: TK('Senatorial districts, each of five representative districts') },
      source: TK('Census Bureau, TIGER/Line 2024 state legislative districts (plan of {plan}) and 2020 Census blocks; legislators as the House and the Senate list them on their websites ({date})'),
      attribution: TK('Legislative districts: Census Bureau TIGER/Line; legislators: Cámara de Representantes and Senado de Puerto Rico') },
    // critical_habitat.py (geodatos MiPR plan, group A): the USFWS final critical habitat designations in Puerto Rico, one area per species, filled by the kind of
    // species (c: 1 amphibians, 2 reptiles, 3 sea turtles, 4 birds, 5 insects, 6 plants), Okabe-Ito colors with a dark outline; designations overlap (the Mona boa's
    // and the Mona iguana's are the same outline), so the fill is light.
    habitat: { id: 'lyHabitat', file: 'critical_habitat.geojson', color: '#009E73', icon: 'pets', label: TK('Critical habitat'),
      area: { prop: 'c', breaks: [2, 3, 4, 5, 6], colors: ['#009E73', '#D55E00', '#0072B2', '#E69F00', '#CC79A7', '#8C6D31'], fill: .35, outline: '#1d2433',
        labels: [TK('Amphibians'), TK('Reptiles'), TK('Sea turtles'), TK('Birds'), TK('Insects'), TK('Plants')], title: TK('Critical habitat, by kind of species') },
      source: TK('US Fish and Wildlife Service, critical habitat for threatened and endangered species (final designations, read {date})'),
      attribution: TK('Critical habitat: US Fish and Wildlife Service') },
    // dams.py (geodatos MiPR plan, group D): the dams of the US Army Corps of Engineers' National Inventory of Dams in Puerto Rico (36 on 2026-12-10), colored by
    // the last condition assessment (c: S satisfactory, F fair, P poor, U unsatisfactory, N not rated; ColorBrewer RdBu, as the bridges); owners' names are never in the file
    dams: { id: 'lyDams', file: 'dams.geojson', color: '#b2182b', icon: 'water_damage', label: TK('Dams'),
      sized: { cat: 'c', r: 7, cats: ['S', 'F', 'P', 'U', 'N'], colors: { S: '#2166ac', F: '#f4a582', P: '#d6604d', U: '#67001f', N: '#9e9e9e' }, dflt: 'N',
        labels: { S: TK('Satisfactory condition'), F: TK('Fair condition'), P: TK('Poor condition'), U: TK('Unsatisfactory condition'), N: TK('Condition not rated') }, gloss: 'condition-assessment-dam', title: TK('Dams by condition at the last assessment') },
      source: TK('US Army Corps of Engineers, National Inventory of Dams (updated {date})'), attribution: TK('Dams: US Army Corps of Engineers, National Inventory of Dams') },
    // beach_water.py (docs/beach-water.md): the points where the beach monitoring program sampled the water. One color for every point: the file is a record of past
    // samples, so no point is drawn as safe or unsafe; the pop-up leads with the date of the last sample
    beachwater: { id: 'lyBeachWater', file: 'beach_water.geojson', color: '#5E35B1', icon: 'water', label: TK('Beach water sampling points (past samples)'),
      source: TK('Puerto Rico beach monitoring program (DRNA), enterococci results from the Water Quality Portal (newest sample {date})'), attribution: TK('Beach water samples: DRNA beach monitoring program, Water Quality Portal') },
    // outdoor_trails.py (docs/outdoor-spots.md): trails as lines. s: 1 the Forest Service's trails of El Yunque (public domain), 2 OpenStreetMap's hiking routes and named paths (ODbL)
    trails: { id: 'lyTrails', file: 'outdoor_trails.geojson', color: '#2E7D32', icon: 'hiking', label: TK('Hiking trails: Forest Service and OpenStreetMap'),
      line: { prop: 's', colors: { 1: '#2E7D32', 2: '#7B1FA2' }, labels: { 1: TK('Forest Service trail (El Yunque)'), 2: TK('OpenStreetMap hiking route or named path') }, widths: { 1: 3, 2: 2 }, opacity: .9, title: TK('Trails by source') },
      source: TK('USDA Forest Service trails and OpenStreetMap hiking routes and named paths (read {date})'), attribution: TK('Trails: USDA Forest Service; © OpenStreetMap contributors') },
    // outdoor_spots.py (docs/outdoor-spots.md): the waterfalls, river pools (charcos), caves and trails that hikepr.com lists (101 on 2026-12-31). A private website's list with no stated
    // license: the pop-up carries the site's warning, says a pin is not a statement that a place is open or safe, and adds what the observatory's own layers say about the point
    outdoor: { id: 'lyOutdoor', file: 'outdoor_spots.geojson', color: '#00695C', icon: 'hiking', label: TK('Outdoor spots: waterfalls, river pools and trails (a website\'s list)'),
      sized: { cat: 'kind', r: 6, cats: ['waterfall', 'swimming_hole', 'cave', 'petroglyphs', 'coast', 'other'], colors: { waterfall: '#1565C0', swimming_hole: '#00838F', cave: '#6D4C41', petroglyphs: '#AD1457', coast: '#EF6C00', other: '#558B2F' }, dflt: 'other',
        labels: { waterfall: TK('Waterfall'), swimming_hole: TK('River pool or swimming hole'), cave: TK('Cave'), petroglyphs: TK('Petroglyphs'), coast: TK('Coast or beach'), other: TK('Trail, peak or other') }, title: TK('Outdoor spots by kind') },
      source: TK('hikepr.com, a private website\'s list (read {date}), cross-checked with OpenStreetMap and USGS place names'), attribution: TK('Outdoor spots: hikepr.com; © OpenStreetMap contributors; USGS GNIS') },
    // tide_gauges.py (wanted row tides): NOAA CO-OPS water-level stations in Puerto Rico (13 on 2026-12-19); the pop-up links to each station's live page
    tides: { id: 'lyTides', file: 'tide_gauges.geojson', color: '#2166ac', icon: 'waves', label: TK('Tide gauges'),
      sized: { cat: 'k', r: 7, cats: ['T', 'W'], colors: { T: '#2166ac', W: '#67a9cf' }, dflt: 'W',
        labels: { T: TK('With tide predictions'), W: TK('Water level only (newer station)') }, title: TK('Tide gauges by what NOAA publishes') },
      source: TK('NOAA Center for Operational Oceanographic Products and Services, water-level stations (list read {date})'), attribution: TK('Tide gauges: NOAA CO-OPS') },
    // air_quality.py (wanted row air-quality): EPA AirData monitoring sites in Puerto Rico that reported a criteria pollutant in the last five years
    // (16 in 12 municipios for 2021-2025), colored by what each measures; the pop-up gives the latest yearly figures and the municipio's AQI days
    air: { id: 'lyAir', file: 'air_monitors.geojson', color: '#7570b3', icon: 'air', label: TK('Air quality monitors'),
      sized: { cat: 'c', r: 7, cats: ['pm25', 'so2', 'other'], colors: { pm25: '#7570b3', so2: '#d95f02', other: '#9e9e9e' }, dflt: 'other',
        labels: { pm25: TK('Measures fine particles (PM2.5)'), so2: TK('Measures sulfur dioxide (SO2)'), other: TK('Measures other pollutants (lead, ozone, PM10, CO)') }, title: TK('Air quality monitors by what they measure') },
      source: TK('US EPA, AirData yearly summaries (years to {date})'), attribution: TK('Air quality monitors: US EPA AirData') },
    // antenna_towers.py (wanted row towers): the structures of the FCC's Antenna Structure Registration in Puerto Rico that are built (768 on 2026-12-13),
    // colored by the class of structure (Okabe-Ito); the owners' and contacts' names are never read
    towers: { id: 'lyTowers', file: 'antenna_towers.geojson', color: '#CC79A7', icon: 'cell_tower', label: TK('Antenna towers'),
      sized: { cat: 'type', r: 5, cats: ['monopole', 'lattice', 'guyed', 'tower', 'building', 'other'], colors: { monopole: '#0072B2', lattice: '#D55E00', guyed: '#009E73', tower: '#CC79A7', building: '#E69F00', other: '#9e9e9e' }, dflt: 'other',
        labels: { monopole: TK('Monopole'), lattice: TK('Lattice tower'), guyed: TK('Guyed tower'), tower: TK('Tower (kind not given)'), building: TK('On a building'), other: TK('Pole, mast or other') }, title: TK('Antenna towers by kind of structure') },
      source: TK('FCC Antenna Structure Registration, constructed structures (weekly file of {date})'), attribution: TK('Antenna towers: FCC Antenna Structure Registration') },
    // wind_turbines.py (wanted row uswtdb): every wind turbine of the US Wind Turbine Database in Puerto Rico (63 in 5 projects on 2026-12-19)
    turbines: { id: 'lyTurbines', file: 'wind_turbines.geojson', color: '#009E73', icon: 'wind_power', label: TK('Wind turbines'),
      source: TK('US Wind Turbine Database (USGS, Berkeley Lab, American Clean Power), read {date}'), attribution: TK('Wind turbines: US Wind Turbine Database') },
    // subbarrios.py (geodatos MiPR plan, group C): the Census Bureau's subbarrios (subdivisions of a barrio; 145 in 30 barrios of 23 municipios, 72 in San Juan),
    // filled by residents per km² of land in the 2020 Census (c: 1 under 1,000 ... 5 at 10,000 or more; ColorBrewer Purples, sequential)
    subbarrios: { id: 'lySubbarrios', file: 'subbarrios.geojson', color: '#54278f', icon: 'holiday_village', label: TK('Subbarrios'),
      area: { prop: 'c', breaks: [2, 3, 4, 5], colors: SEQ, fill: .55, outline: '#3f007d',
        labels: [TK('Under 1,000 residents per km²'), TK('1,000 to 2,499'), TK('2,500 to 4,999'), TK('5,000 to 9,999'), TK('10,000 or more')], title: TK('Subbarrios by residents per km² of land (2020 Census)') },
      source: TK('Census Bureau, TIGERweb subbarrios with 2020 Census counts (read {date})'),
      attribution: TK('Subbarrios: Census Bureau') },
  };
  const TYPES = [TK('Public housing development'), TK('Scattered-site public housing'), TK('Low-Income Housing Tax Credit project'),TK('Fire or EMS station'), TK('Municipal police'), TK('State police (Puerto Rico Police Bureau)'),
    TK('Police (agency not stated)'), TK('Main library'), TK('Library or branch'), TK('Library kiosk'), TK('Bookmobile'),
    TK('Historic building'), TK('Historic structure'), TK('Historic district'), TK('Historic site'), TK('Historic object'), TK('Listed place'), TK('City hall'), TK('City hall annex'), TK('Reservoir'), TK('River gauge'), TK('Groundwater well'), TK('Rain gauge'),
    TK('Illegal dumping site'), TK('Municipal route mapped by FPR'), TK('Público route between municipios'), TK('Público route within a municipio'),
    TK('Simulated connection, no route listed'), TK('Simulated connection, público route on the 2020 list'), TK('Power plant'),
    TK('Bridge'), TK('Tunnel'), TK('Public school'), TK('Airport'), TK('Heliport'), TK('Seaplane base'), TK('Ferry route'), TK('EV charging station'),
    TK('HUD-assisted rental building'), TK('USDA rural rental project'), TK('Closed public school'), TK('Public, four years or more'), TK('Public, two years'), TK('Public, less than two years'),
    TK('Private nonprofit, four years or more'), TK('Private nonprofit, two years'), TK('Private nonprofit, less than two years'), TK('Private for-profit, four years or more'), TK('Private for-profit, two years'), TK('Private for-profit, less than two years')];   // the types the files hold, for the language tool
  const WORDS = [TK('Small (about 13 gallons, a kitchen bag)'), TK('Medium (about 30 gallons, a yard bag)'), TK('Large (more than 50 gallons)'), TK('recyclables'), TK('organic'),
    TK('general waste'), TK('construction debris'), TK('appliances'), TK('hazardous materials')];   // the values the baseline files hold (fpr_baseline.py), for the language tool
  const HELP_TEXT = {
    fac_pubhousing: [TK('Public housing developments'), TK('Public housing developments in HUD\'s list, each at the building with the most units. HUD says to map only the developments it could place at the building or the ZIP+4 area; the others are counted in their municipio (a dataset in Home) but not drawn. The pop-up gives the name, type, municipio and source.')],
    fac_lihtc: [TK('Tax credit housing projects'), TK('Rental housing built or rehabilitated with Low-Income Housing Tax Credits (LIHTC), as the Puerto Rico Housing Finance Authority reports it to HUD: every project placed in service since 1987, including a few no longer monitored for the credit\'s rules. HUD placed only some projects at a point; the others are counted in their municipio (a dataset in Home) but not drawn. Projects for people who are homeless or living with HIV, and care homes for older adults, are counted, never drawn or named. The pop-up gives the name, municipio, units, low-income units, year placed in service and source, never the address.')],
    fac_fire: [TK('Fire and EMS stations'), TK('Fire stations and emergency medical service stations in the US Geological Survey\'s National Structures Dataset, which is collected for emergency planning. A station can be missing or closed. The pop-up gives the name, type, municipio and source.')],
    fac_police: [TK('Police stations'), TK('Police stations as volunteers mapped them in OpenStreetMap: state and municipal stations and a few other police facilities. Stations are likely missing; anyone can add one at openstreetmap.org. The pop-up gives the name, type, municipio and source.')],
    fac_historic: [TK('Historic places'), TK('Buildings, structures, sites, objects and historic districts listed on the National Register of Historic Places, as the National Park Service maps them. Sensitive listings, such as archaeological sites, are not public. A historic road or district can have a point in several municipios. Private homes and privately owned haciendas, and listings whose name gives a street address, are counted in their municipio (a dataset in Home) but not drawn. The pop-up gives the name, type, municipio, listing date and source.')],
    fac_townhalls: [TK('City halls'), TK('City halls (alcaldías) as volunteers mapped them in OpenStreetMap. Some municipios have none mapped yet; anyone can add one at openstreetmap.org. The pop-up gives the name, type, municipio and source.')],
    fac_libraries: [TK('Public libraries'), TK('Libraries registered as public libraries in the federal E-Rate program (USAC). In Puerto Rico most are community technology centers and community libraries, not only municipal libraries. Each library is drawn at the place of the same name in Overture Maps, because the program\'s own points are often hundreds of meters away or more. Most have no sure place: they are counted in their municipio, not drawn, so an area with no point can still have libraries. The pop-up gives both counts.')],
    fac_reservoirs: [TK('Reservoir levels'), TK('The water-surface elevation of every reservoir with a live US Geological Survey gauge: the 19 that the Aqueduct and Sewer Authority (AAA) reports every morning and a few irrigation and flood-control reservoirs. When you switch the layer on, your browser asks USGS for the latest readings (nothing you typed is sent). The pop-up compares the level with the same week in 2011-2025 and draws the last 120 days. A level is not a volume: sediment has filled part of several reservoirs. AAA\'s own alert levels (seguridad, observación, ajustes, control) are not shown here, because AAA does not say they may be republished; the pop-up links to AAA\'s page.')],
    fac_rivers: [TK('River flow'), TK('How much water is passing every river and stream gauge of the US Geological Survey that is reporting now, in cubic meters per second (m³/s). When you switch the layer on, your browser asks USGS for the latest readings (nothing you typed is sent). The pop-up compares the flow with the same week in 2011-2025 and draws the last 120 days. Where the gauge reports them, it also gives the water level on the gauge, the water temperature, and how far the water is from the flood reference levels USGS has surveyed there. For most gauges it also gives the flood stages the National Weather Service has set, and where the water stands against them. None of this is a flood warning: a river can leave its banks between two gauges. For warnings, follow the National Weather Service. Recent readings are provisional, and USGS can correct them. Some gauges are below a dam or a water intake, so their flow is what the operator lets through.')],
    fac_groundwater: [TK('Groundwater levels'), TK('How far below the ground the water stands in every well of the US Geological Survey that is reporting now, in meters. When you switch the layer on, your browser asks USGS for the latest readings (nothing you typed is sent). The pop-up compares the depth with the same week in 2011-2025 and draws the last 120 days. A well shows the water at one point of one aquifer: pumping nearby can lower it within hours, and the next well can read differently. The layer says nothing about the quality of the water or how much can be pumped. Recent readings are provisional, and USGS can correct them.')],
    fac_rain: [TK('Rainfall'), TK('How much rain fell at every rain gauge of the US Geological Survey that is reporting now, in millimeters (25.4 mm is one inch). When you switch the layer on, your browser asks USGS for the readings of the last 24 hours and the daily totals of the last week (nothing you typed is sent). The pop-up adds them up, compares the last 7 days with the same time of year in 2011-2025 and draws the rain of each of the last 120 days. Many of these gauges stand at a river or reservoir station. A gauge measures the rain at one spot: a shower can miss it and soak the next valley. This is not a flood warning or a forecast; for those, follow the National Weather Service. Recent readings are provisional, and a gauge can clog or stop reporting in a storm.')],
    fac_dumping: [TK('Illegal dumping sites'), TK('Illegal dumping sites that FPR staff found at or near natural and cultural assets of the Eastern Region during the 2025 baseline site visits. It is a sample, not a census: only the assets visited were checked. The pop-up gives the asset nearby, the estimated size of the waste, its kinds and whether there were signs of burning. FPR keeps this list by hand.')],
    fac_homes: [TK('Homes per km² (hexagons)'), TK('Where the homes are: the housing units of the 2020 Census in each hexagon of 1 km². Every hexagon has the same area, so the count is also a density. A housing unit is a house, an apartment or a room meant as separate living quarters, occupied or vacant. Each census block is counted whole in the hexagon of its center point, so rural hexagons look lumpy. The same measure is in the hexagon grid of the Reference group, with residents, buildings, flood, heat and slope.')],
    fac_hhsize: [TK('Persons per household (census tracts)'), TK('The average number of people in each occupied home, by census tract, from the American Community Survey. Choose what shades the tracts under the layer: persons per household or people living alone. These are survey estimates with a margin of error: in the 2020-2024 survey eight in ten tracts fall between 2.0 and 2.9 persons and the usual margin is about 0.3, so two neighboring tracts often differ by less than the margin. The pop-up gives each value with its margin and says when it is less reliable (a margin above 30% of the estimate), which is the case in about half the tracts for people living alone.')],
    fac_tracthome: [TK('Home value, rent and age of homes (census tracts)'), TK('Three measures of the homes of each census tract, from the American Community Survey. Choose what shades the tracts under the layer. Home value is what owners say their home would sell for; the survey asks only owners. Gross rent is the monthly rent plus utilities when the renter pays them, among renters who pay cash rent. Year built is the middle year in which the tract\'s homes were first built: half are older and half are newer. These are survey estimates with a margin of error. The pop-up gives each value with its margin and says when it is less reliable (a margin above 30% of the estimate), which is the case for rent in about four in ten tracts.')],
    fac_tractloans: [TK('Home loans (census tracts)'), TK('Home loans that lenders reported under the Home Mortgage Disclosure Act (HMDA), by the census tract of the home, for the four years 2022 to 2025 together. Choose what shades the tracts under the layer: home loans made a year per 1,000 households, loans to buy a home a year per 1,000 households, the average amount of a loan made, or the share of decided applications that lenders denied. The rows describe single borrowers, so the observatory publishes only counts and sums and nothing under 10: a tract with fewer than 10 loans made has no figure for its loans, and one with fewer than 10 decided applications has no denial share. Small lenders and cooperativas below HMDA\'s reporting thresholds are not in it, and loans bought from another lender are left out. A denial share does not say why: income, debts, credit and the home all count.')],
    fac_businesses: [TK('Businesses per km² (hexagons)'), TK('The business listings of Overture Maps\' places, counted in hexagons of 1 km², so a count is a count per km². Choose what shades the hexagons under the layer: all businesses, or food and drink, shops, services or health care. A business is a listing with Overture\'s confidence of 0.5 or more in one of those groups or in lodging; schools, churches, parks, government offices and homes are not counted. Counts only: no listing is drawn or named, and a hexagon with fewer than 3 businesses is not drawn. It is a directory, not a census: a business that closed may still be listed, one that opened may be missing, and a business listed twice counts twice.')],
    fac_tractincome: [TK('Income, poverty and work (census tracts)'), TK('Three measures of the people of each census tract, from the American Community Survey. Choose what shades the tracts under the layer. Household income is the middle income of the tract\'s households in a year, before taxes. The poverty level is the Census Bureau\'s: it depends on the size of the family and the ages of its members, not on local prices. Residents who work is the share of all residents aged 16 and over who have a job; it is not the unemployment rate, which the survey measures too loosely by tract to map. These are survey estimates with a margin of error. The pop-up gives each value with its margin and says when it is less reliable (a margin above 30% of the estimate), which is the case for income and for poverty in about one in three tracts.')],
    fac_tractschool: [TK('Adults with a bachelor\'s degree (census tracts)'), TK('The share of adults aged 25 and over, in each census tract, whose highest degree is a bachelor\'s degree or a higher one, from the American Community Survey. These are survey estimates with a margin of error. The pop-up gives the value with its margin and says when it is less reliable (a margin above 30% of the estimate), which is the case in about four in ten tracts.')],
    fac_hexgrid: [TK('Hexagon grid (1 km²)'), TK('One grid of equal hexagons of 1 km² over the island, to compare places below the barrio in the same unit. Choose what shades it under the layer: residents, housing units, buildings, land under buildings, residents in FEMA\'s 1% flood area, surface temperature, greenness or slope. Residents and housing units come from the 2020 Census blocks, each block counted whole in the hexagon of its center point, so rural hexagons look lumpy. Surface temperature is the ground\'s temperature on clear summer mornings (Landsat), not the air\'s; greenness is NDVI (Sentinel-2) for the same summers; both are the median of the hexagon\'s 60 m cells. Slope is the mean of its 10 m cells (USGS 3DEP). A hexagon mostly over the sea has no heat, greenness or slope. The hexagons are the observatory\'s own equal-area grid, not the FCC\'s H3 hexagons of the broadband layer.')],
    fac_birds: [TK('Birds reported (eBird, hexagons of 1 km²)'), TK('Where birdwatchers reported birds to eBird from 2021 to 2025, in the observatory\'s hexagons of 1 km². Choose what shades it under the layer: the bird species reported in the hexagon, or the checklists. A checklist is one outing of one or more birdwatchers who list the birds they saw or heard. The counts follow where people go to watch birds as much as where the birds are: a hexagon with few checklists can look poor in species and not be. A hexagon is drawn only when its records come from at least three different eBird locations, because a location can be someone\'s yard; the note counts the hexagons left out. The birds that the Endangered Species Act lists in Puerto Rico are never counted in a hexagon: the Birds of Puerto Rico page gives them for the island as a whole. No point, location or birdwatcher is published.')],
    fac_broadband: [TK('Broadband gaps (FCC hexagons)'), TK('Where home internet of 100/20 Mbps or more is missing, in the hexagons of about 0.74 km² (H3, resolution 8) in which the FCC places each broadband serviceable location. The shade is the share of the hexagon\'s locations that cannot get 100/20 Mbps over cable, fiber, copper or licensed fixed wireless with low latency: underserved (25/3 or more) or unserved. It is what providers report they can install, not what anyone subscribes to or the speed they get. Hexagons with fewer than 10 locations are not drawn, so no home is shown alone; they are counted in the note. The pop-up gives the locations, the shares below 100/20, unserved and with fiber, and the date of the FCC release. The Broadband gaps page has the same data by barrio and municipio.')],
    fac_qct: [TK('Qualified Census Tracts'), TK('The census tracts that HUD names each year for the Low-Income Housing Tax Credit: tracts where at least half of the households have an income below 60% of the median income of their area, or where the poverty rate is at least 25%. A tax credit housing project built in one of them can count 130% of its eligible costs when the credit is figured, so the same project earns a larger credit there. It is a rule of a tax incentive, not a grant: no public money is paid to the tract. The pop-up gives the tract and its municipio.')],
    fac_nmtctracts: [TK('Low-income community tracts (New Markets Tax Credit)'), TK('The census tracts where an investment can qualify for the New Markets Tax Credit, as the US Treasury\'s CDFI Fund lists them from the American Community Survey 2016-2020: tracts with a poverty rate of 20% or more, or a median family income at or below 80% of the area\'s. The darker tracts carry the CDFI Fund\'s distress marks. Severe distress: a poverty rate above 30%, a median family income at or below 60% of the area\'s, or an unemployment rate at least 1.5 times the national one. Deep distress: above 40%, at or below 40%, or at least 2.5 times. It is a tax incentive for private investment, not a grant. Tracts that are not low-income communities are not drawn. The pop-up gives the three figures the CDFI Fund used.')],
    fac_munimoney: [TK('Public money per resident (municipios)'), TK('Four sums of public money by municipio, each divided by the municipio\'s residents. Choose what shades the municipios under the layer: the Planning Board\'s four-year capital plan (money planned for fiscal years 2026 to 2029, not money spent), disaster recovery grants (subawards of the Department of Housing\'s HUD CDBG-DR and CDBG-MIT grants), FEMA Public Assistance (the federal share obligated) and the yearly HUD community development grants (CDBG). Only money that a source places in one municipio is counted. Much public money is recorded for the whole island or for an agency, so a low figure does not mean that little was spent there; the note gives the share placed for each measure. Small municipios can show high figures from one large project. The pop-up gives the dollars and the dollars per resident of all four.')],
    fac_femahomes: [TK('Homes FEMA inspected after disasters (ZIP codes)'), TK('After a disaster, households ask FEMA for help and FEMA inspects their homes. This layer shows, for each ZIP code, the homes where the inspector found damage, of owners and renters together, for each 100 homes the 2020 Census counted there. Choose the disaster under the layer: Hurricane María (2017), Hurricane Fiona (2022), the earthquakes of 2020 or Hurricane Irene (2011). It counts only households that asked FEMA for help and were inspected, so it is lower than the real damage where people did not or could not apply. FEMA records the ZIP code of the household\'s mail, which for a post office box is not where the home stands. A ZIP code with fewer than 10 homes is not shaded and its figures are not shown, to protect the households. The pop-up gives the registrations, the homes with damage and the aid approved for each disaster.')],
    fac_oz: [TK('Opportunity Zones 2.0'), TK('The 178 census tracts of Puerto Rico that the US Treasury designated on November 5, 2026 as Qualified Opportunity Zones for ten years from January 1, 2027. Investors who put capital gains into a Qualified Opportunity Fund that invests in these tracts can defer and reduce the federal tax on those gains; the benefits are larger in zones made entirely of rural area (orange). It is a tax incentive for private investment, not a grant: no public money is paid to the zone. Puerto Rico\'s government could nominate up to a quarter of the 712 tracts that were eligible as low-income communities, and nominated 178. The zones of the first round, which covered nearly all of Puerto Rico, end on December 31, 2027. The pop-up gives the tract, its municipio and main barrios, its 2020 Census residents and the poverty rate and median family income Treasury used. The Opportunity Zones page has every tract, eligible or not, and the residents in zones by municipio and barrio.')],
    fac_habitat: [TK('Critical habitat'), TK('The areas the US Fish and Wildlife Service designated as critical habitat for a threatened or endangered species under the Endangered Species Act: land and water essential to the species\' conservation, which may need special management. Puerto Rico has 12, among them the Llanero coquí in Toa Baja, the Mona boa and iguana on Isla de Mona, the elfin-woods warbler in the mountain forests and the Puerto Rican harlequin butterfly. The color is the kind of species. Critical habitat does not make land a reserve or close it to the public: it limits only actions that need a federal permit or federal money. The legal boundary is the one in the Federal Register rule; the outlines here are simplified to about 15 m. The pop-up gives the species, its status, the date of the rule and the municipios. Explore has the land in critical habitat by municipio and barrio.')],
    fac_dams: [TK('Dams'), TK('The dams of Puerto Rico in the US Army Corps of Engineers\' National Inventory of Dams, colored by the condition the state or federal agency gave each one at its last assessment. The hazard potential is what a failure would cost (high: probably lives), not how likely it is. The pop-up gives the river, height, storage, purposes, the kind of owner and whether there is an Emergency Action Plan.')],
    fac_air: [TK('Air quality monitors'), TK('The sites where the Departamento de Recursos Naturales y Ambientales measures air pollution for the EPA. Only 12 municipios had one in the last five years, so most of the island has no measurement. Each pop-up gives the latest yearly mean of fine particles (PM2.5) or the high hours of sulfur dioxide (SO2), and the days of the year the municipio\'s air was good, moderate or unhealthy by the Air Quality Index.')],
    fac_trails: [TK('Hiking trails: Forest Service and OpenStreetMap'), TK('Trails drawn as lines, from two open sources. Green: the trails the USDA Forest Service manages in El Yunque National Forest, with the agency\'s own name, length, trail class, surface and typical grade. Purple: the hiking routes and named footpaths that volunteers mapped in OpenStreetMap across the island, including mountain bike trails; their length is worked out from the line. A trail that is in both is drawn once, as the Forest Service\'s. A line does not show that a trail is open, maintained, legal to enter or safe: check with the place\'s manager before you go. OpenStreetMap is incomplete, so a place with no line may still have a trail.')],
    fac_outdoor: [TK('Outdoor spots: waterfalls, river pools and trails (a website\'s list)'), TK('The waterfalls, river pools (charcos), caves, petroglyph sites and trails that the website hikepr.com lists. It is a private website\'s list: the site states no license and does not name its sources beyond "local hiking groups and public maps". A pin does not show that a place is open, legal to enter or safe, and about a third of the pins are ones the site calls not yet scouted. Rivers rise fast after rain. The pop-up adds what the Observatory\'s own layers say about the point: its municipio, the protected area and the flood zone that hold it, the nearest river gauge, and whether OpenStreetMap or the federal list of place names has a feature close by. This layer is a draft that FPR has not reviewed.')],
    fac_beachwater: [TK('Beach water sampling points (past samples)'), TK('The points where Puerto Rico\'s beach monitoring program sampled the water in the years the file covers, and how many samples had more enterococci than 70 colonies per 100 mL, the value at which the program acts. Enterococci are bacteria that signal fecal contamination. This is a record of past samples, not a notice about the water today: the pop-up gives the date of each point\'s last sample, and few or no high results at a point do not show that the beach is safe today. Every point has the same color for that reason. A beach with no point was not sampled in the period, which says nothing about its water. For current notices, ask the beach monitoring program of the Department of Natural and Environmental Resources.')],
    fac_tides: [TK('Tide gauges'), TK('The stations where NOAA measures the level of the sea around Puerto Rico every few minutes. The older ones (San Juan since 1962, Magueyes Island in Lajas since 1954) have the long records from which NOAA computes how fast the sea is rising; the stations added since 2022 measure water level only, and NOAA does not predict tides there yet. The dot shows where the gauge is; the pop-up gives the year it was established and a link to NOAA\'s page for the station, with the water level now, the tide predictions and, where the record is long enough, the sea-level trend. Measured sea level is what the Sea level rise layer\'s scenarios start from: the scenarios are models, the gauges are measurements.')],
    fac_towers: [TK('Antenna towers'), TK('The antenna structures registered with the Federal Communications Commission (FCC) and built: towers, monopoles and antennas on buildings for cell phones, radio, television, two-way radio and other services. A structure must be registered when it is taller than 200 feet (61 m) above the ground or close to an airport, so many smaller cell sites on rooftops and poles are not here. The color is the kind of structure. The pop-up gives its height above the ground, the elevation of the ground and the year it was built. A tower is not radio coverage: what a tower serves depends on its antennas, which this list does not describe. Owners and contacts are not shown.')],
    fac_turbines: [TK('Wind turbines'), TK('Every wind turbine in Puerto Rico in the US Wind Turbine Database, which the US Geological Survey and Lawrence Berkeley National Laboratory keep with American Clean Power and check against aerial images. Most are in two wind farms: Santa Isabel (44 turbines, 101 MW) and Punta Lima in Naguabo (13 turbines, 26 MW, rebuilt in 2024 after Hurricane Maria). The pop-up gives the project, the turbine\'s capacity, hub height, rotor diameter and maker, and how sure the database is of its location. Capacity is what a turbine can produce in a strong wind, not what it produces.')],
    fac_subbarrios: [TK('Subbarrios'), TK('The Census Bureau\'s subdivisions of a barrio (subbarrios), with their residents and housing units in the 2020 Census. Only 30 barrios in 23 municipios have them: 72 are in San Juan (40 of them in Santurce), most of the others in the town-center barrio of their municipio. The color is residents per square kilometer of land.')],
    fac_powerlines: [TK('Transmission lines'), TK('The high-voltage lines that carry power from the plants to the substations near the towns: 230 kV, the backbone, 115 kV and 38 kV, as volunteers mapped them in OpenStreetMap. The 230 kV network is complete and the 115 kV nearly so; the 38 kV network is about half mapped, so a gap in it is not a gap on the ground. The lines are drawn simplified to about 100 m: the map shows where the network runs, not each tower. Substations are not drawn; the note says how many are mapped. The utility asks the Energy Bureau to treat the exact location of its lines as critical infrastructure information, so the layer keeps no name, operator or circuit number. The pop-up gives the voltage and the length mapped at that voltage.')],
    fac_plants: [TK('Power plants'), TK('Every power plant of 1 MW or more in the US Energy Information Administration\'s monthly inventory (EIA-860M): the utility\'s plants, the private wind, solar and gas plants that sell to the grid, and the generators of factories, hospitals and federal sites. The area of each circle is in proportion to the plant\'s nameplate capacity in megawatts (MW), and its color is the technology with the most capacity; a dashed circle is a plant planned, under construction, or built but not yet in commercial operation. The last are large solar plants that EIA does not list yet, added from Energy Bureau filings and the news; their pop-up names the source. Nameplate capacity is what the generators are built to produce, not what they produce. Generators on standby and out of service are included, as EIA lists them; the pop-up says how much. Rooftop solar systems are smaller than 1 MW and are not in this inventory. The pop-up gives the capacity by technology, the batteries, the years the generators entered service and EIA\'s plant number; owners are not shown.')],
    fac_fprroutes: [TK('Municipal routes mapped by FPR'), TK('Municipal bus and trolley routes of the Eastern Region that FPR traced in ArcGIS Pro for its 2025 baseline. Only the stretches the Transit routes layer does not already show are drawn (less than half within 75 m of a route there); when a municipio publishes a timetable feed, FPR takes its routes off this layer the next time it rebuilds it. FPR traced the path, not the schedule: there are no stops or trips here, and most stretches have no route name yet. FPR keeps this layer by hand.')],
    fac_publicos: [TK('Público routes (2020 list)'), TK('The público routes (shared vans and small buses with a fixed route and no timetable) that were listed as active when the Instituto de Estadísticas de Puerto Rico published the list of the Autoridad de Carreteras y Transportación on March 19, 2020. Each line has the code and name of its route. The list has no timetable or fares and has not been updated: a route drawn here may no longer run, and newer routes are missing. Use it as a record of where públicos were listed, not as a guide to the service of today.')],
    fac_ntmstops: [TK('Municipal bus stops without a timetable'), TK('Stops of the municipal bus and trolley services that publish no timetable feed of their own (Carolina, Mayagüez, Yauco, Barceloneta and eight more), as they appear in the National Transit Map of the US Bureau of Transportation Statistics, which gathers the files agencies give the Federal Transit Administration. The map says where a stop is, not when a bus comes or whether the service still runs, so these stops are not counted in the transit access measures. A stop can be outside the municipio that runs the service.')],
    fac_links: [TK('Simulated connections between municipios'), TK('A line for each pair of municipios with 500 or more workers traveling between them (American Community Survey 2016-2020) and no direct route in a published timetable. The line follows the fastest roads between the two town centers and is thicker where more workers travel. Orange: no route is listed at all. Purple: a público route joined the pair on the 2020 list. It is a simulation to show where a connection is missing. It is not a proposed route, a service plan or a demand forecast: públicos run without timetables, the counts are survey estimates with a margin of error, and only work trips are counted.')],
    fac_traffic: [TK('Traffic on the main roads'), TK('How many vehicles pass each stretch of the main roads on an average day (annual average daily traffic, both directions on a two-way road), as Puerto Rico reports it to the Federal Highway Administration. Wider and darker lines carry more traffic. Only freeways, arterials and major collectors with a count are drawn; local streets are left out because their figures are estimates. Each stretch gives the year of its count, which can be up to several years old, and, where reported, the share of trucks, the lanes and the speed limit. The municipio totals are in the Analysis tab (Traffic).')],
    fac_commute: [TK('Workers on the roads (estimate)'), TK('About how many workers travel each road on their way to work on a weekday, both directions added. An estimate by FPR: the Census Bureau\'s count of workers going from each municipio to each other (American Community Survey 2016-2020), put on the fastest road path from where residents live (2020 Census blocks) to where the work municipio\'s businesses are (Overture places). It counts people, not cars: some share a car or take the bus, and trips to school, shops and home are not in it. Every worker of a pair of places takes one path, so a road with a parallel route of about the same time may get all or none of them. Each stretch gives a range: the same model with work spread over where the work municipio\'s residents live. On the 2D map, pick a municipio under the layer to see the roads its residents take to work, or the roads its workers come in by.')],
    fac_bridges: [TK('Bridges and tunnels'), TK('Every bridge of 20 feet (6.1 m) or more on a public road in the Federal Highway Administration\'s National Bridge Inventory, and the four road tunnels of its National Tunnel Inventory. The color is the bridge\'s condition as FHWA classes it from the lowest rating of its deck, superstructure and substructure (or of the culvert): good, fair or poor. Poor does not mean unsafe: an unsafe bridge is closed, and a closed bridge is drawn hollow. The area of each circle is in proportion to the vehicles that cross it on an average day; many counts are from 2017. The pop-up also gives the year built, whether a load limit is posted, whether the foundations are scour critical (a flood could undermine them), the detour if it closed and the last inspection. The Analysis tab has the counts by municipio and year.')],
    fac_assisted: [TK('Assisted rental housing'), TK('Privately owned rental buildings where the federal government helps pay the rent or financed the building: buildings with a HUD rent subsidy contract, and rural rental projects with a USDA Rural Development loan. A point is drawn only for a building for families that the source placed at the building itself. HUD placed most of its buildings only at the center of a census tract; those, and housing for older adults or people with disabilities, are counted in the note and not drawn. The pop-up gives the units and how many have a subsidy.')],
    fac_colleges: [TK('Colleges and universities'), TK('The campuses that report to the National Center for Education Statistics (IPEDS), at the point it publishes. The circle\'s area follows the students enrolled in the fall, undergraduate and graduate together; the color tells public, private nonprofit and private for-profit institutions apart. A university with several campuses has one circle for each. Technical institutes that give certificates and no degrees are included.')],
    fac_crece: [TK('Test results by municipio (CRECE)'), TK('The share of public school students who reached the level \'proficient\' or higher on CRECE, Puerto Rico\'s standardized test, in the school year 2024-25, all tested grades together, as the Department of Education\'s school profile site gives it for the schools of each municipio. Choose the subject under the layer: Spanish, math, English or science. The four subjects share one set of classes. The site gives no count of students by municipio, so a small municipio\'s share can rest on few students. CRECE is a new test: do not compare it with the earlier META-PR results or with a state\'s test. Private schools are not in it.')],
    fac_schoolmeasures: [TK('Public schools by a measure'), TK('The public schools that are open now, colored by one of three measures. Choose it under the layer. Students is the number of students enrolled in the fall. Students per teacher divides them by the school\'s teachers, counted as full-time equivalents (two half-time teachers count as one). It is not the size of a class: special education teachers and other special teachers count too, so special education schools have low figures. Change in students compares the school with itself five school years before. Only schools that teach the same grades in both years have a change, because a school that gains or loses a grade gains or loses students for that reason alone. A fall in students does not measure the quality of the school. Source: the National Center for Education Statistics\' school directory.')],
    fac_closedschools: [TK('Public schools closed since 2010'), TK('Public schools that the National Center for Education Statistics\' directory lists as open in at least one school year from 2010-11 and does not list as open in the newest year, each at the last point the directory gave it. The lighter points are places where a school is open today, within 100 meters: the same school under a new number, or another school that moved in. The directory says where a school was, not what the building is today.')],
    fac_privateschools: [TK('Private schools in the E-Rate program'), TK('Private schools that a request for E-Rate discounts names in one of the two newest funding years. E-Rate is the federal program that discounts internet service for schools and libraries. It is not a list of every private school: one that does not take part is not here. Each school is drawn at the place of the same name in Overture Maps, because the program\'s own points are often hundreds of meters away or more. A school with no sure place, with fewer than 10 students, or of a sensitive kind is counted in its municipio, not drawn. The pop-up gives the students the school reported and how many private schools of the municipio have a point.')],
    fac_schools: [TK('Public schools'), TK('The public schools that were open in the newest school year of the National Center for Education Statistics\' directory (Common Core of Data), at the point NCES publishes, with their students and grades. The names are as NCES writes them, in capitals and without accents. The pop-up also says whether the school stands in FEMA\'s 1% flood area, in NOAA\'s 3 ft sea level rise area or on land the USGS rates highly susceptible to landslides: where the building stands, not that harm will come to it. Private schools are not in this directory.')],
    fac_airports: [TK('Airports and heliports'), TK('The airports open to the public and the heliports owned by a public body (hospitals, health centers, the water utility, the Army), as the Federal Aviation Administration lists them every 28 days. Dark blue: the three airports certificated for airline service (San Juan, Aguadilla and Ponce). Private airports, heliports and seaplane bases owned by private parties are counted in the note but not drawn or named: some are at private homes. The pop-up gives the FAA identifier, who owns and may use the facility, the elevation and whether it has a control tower.')],
    fac_ferries: [TK('Ferry routes and passengers'), TK('The ferry routes of Puerto Rico in the Bureau of Transportation Statistics\' National Census of Ferry Operators: San Juan to Cataño, and Ceiba to Vieques and to Culebra. The line is wider where more passengers travel; the count adds both directions over the census\'s data year (2024), so it shows a year of service, not today\'s timetable. The pop-up gives the passengers, vehicles, trips a year and the time of a crossing. The timetabled ferry trips of today are on the Transit routes layer.')],
    fac_shaking: [TK('Shaking of the strongest earthquakes'), TK('How hard the ground shook in each place, for the earthquakes of magnitude 5 or more around Puerto Rico that have a USGS ShakeMap, from 1918. Choose an earthquake under the layer. The colors are the intensity on the Modified Mercalli scale, from IV (light: felt indoors by many, dishes rattle) to IX or more (violent: heavy damage). ShakeMap combines the recordings of seismic stations and people\'s reports with a model of how shaking fades with distance and changes with the ground, so a band is an estimate, more certain near stations. The 1918, 1920 and 1943 earthquakes are from USGS\'s ShakeMap Atlas, rebuilt from historical accounts and a model. Intensity below IV is not drawn. This is not a forecast of future shaking.')],
    fac_districts: [TK('Legislative districts'), TK('The 40 representative districts of the House of Representatives of Puerto Rico, in the colors of the 8 senatorial districts that hold them, five each: the districts of the plan adopted in 2022 by the Junta Constitucional de Revisión de Distritos Electorales, used by the State Elections Commission in the 2024 general election (Census Bureau, TIGER/Line 2024). Each district elects one representative, and each senatorial district two senators; the representatives and senators at large (por acumulación) are elected by all of Puerto Rico. The pop-up gives the district\'s representative, its two senators with their official e-mail and telephone as each chamber lists them, its municipios and its 2020 Census residents. Choose a district under the layer to see it alone, with its barrios and figures. Residents and housing units come from the 2020 Census blocks, which the districts follow exactly. Party is not shown.')],
    fac_quakes: [TK('Earthquakes'),TK('Every earthquake of magnitude 2.5 or more since 2000 within about 100 km of Puerto Rico, from the US Geological Survey\'s catalog, which carries the locations of the Puerto Rico Seismic Network. When you switch the layer on, your browser asks USGS for the earthquakes of the last 30 days (nothing you typed is sent), drawn in red. Orange: the southwest sequence of December 2019 to 2020, with the magnitude 6.4 of January 7, 2020. Each circle is the epicenter; a larger circle is a larger magnitude. Magnitude measures the size of the earthquake, not the shaking at a place: a deep or distant earthquake can be felt little. Most earthquakes of magnitude 2.5 to 3.5 are felt little or not at all. The pop-up gives the magnitude, the depth, the date and time, the municipio that holds the epicenter or, offshore, the nearest within 25 km, and a link to the event\'s page at USGS. Magnitudes and locations can be revised for days after an earthquake. This is not a warning: for alerts follow the Puerto Rico Seismic Network and the National Weather Service.')],
    fac_evcharge: [TK('Public EV charging stations'), TK('The public electric vehicle charging stations in the US Department of Energy\'s Alternative Fuels Data Center, which networks and owners update and the Department confirms. The area of each circle is in proportion to the charging ports; green: the station has DC fast charging, blue: Level 2 only (several hours for a full charge). A hollow circle is a station reported temporarily unavailable. Private chargers at homes and workplaces are not in this list. The Taxi stands and EV charging layer shows the chargers volunteers mapped in OpenStreetMap, which can differ.')],
  };
  const meta = (s) => `<div class="meta">${esc(s)}</div>`;
  function extra(k, p) {   // what FPR recorded, for the baseline layers
    if (k === 'dumping') return meta(T('Size: {s}', { s: T(p.size) })) + meta(T('Waste: {w}', { w: (p.waste || []).map(w => T(w)).join(', ') })) + (p.burning ? meta(T('Signs of burning')) : '');
    if (k === 'fprroutes') return (p.operator ? meta(T('Operator: {o}', { o: p.operator })) : '') + meta(T('{km} km traced; {c}% of it is within 75 m of a route on the Transit routes layer.', { km: p.km < 0.05 ? '<0.1' : num(p.km, 1), c: p.covered_pct }));
    return '';
  }
  const ic = (k) => typeof icon === 'function' ? icon(LAYERS[k].icon, { size: 20, color: LAYERS[k].color }) : '';   // icons.js, on both pages

  // ── Reservoir levels (reservoirs.py): the latest reading, asked of USGS when the layer is switched on, against the usual level of the same week ──
  const LIVE = 'https://api.waterdata.usgs.gov/ogcapi/v1/collections/latest-continuous/items';
  const AAA_PAGE = 'https://www.acueductos.pr.gov/infraestructura/niveles-de-los-embalses';
  const prDate = (t) => new Date(t).toLocaleDateString('en-CA', { timeZone: 'America/Puerto_Rico' });   // YYYY-MM-DD in Puerto Rico
  const weekOf = (iso) => { const [y, m, dd] = iso.split('-').map(Number); return Math.min(Math.floor((Date.UTC(y, m - 1, dd) - Date.UTC(y, 0, 1)) / 6048e5), 52); };   // as reservoirs.py week()
  const when = (t) => new Date(t).toLocaleString(dep('text').lang() === 'es' ? 'es-PR' : 'en-US', { timeZone: 'America/Puerto_Rico', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
  // every reservoir's latest reading in one request (keyless; made by the visitor's browser), at most once every ten minutes; on failure the file's levels stand
  // GAUGE[k]: the USGS parameter the layer reads live and what turns its unit into the file's (reservoirs: meters already; rivers: cubic feet per second to m³/s; groundwater: feet below the ground to meters)
  // more: the other readings some gauges of the layer report, each asked only for the gauges that have it in the file ([parameter, the file's key, the factor])
  const GAUGE = { reservoirs: { code: '72376', k: 1 }, rivers: { code: '00060', k: 0.0283168, more: [['00065', 'stage', 0.3048], ['00010', 'temp', 1]] }, groundwater: { code: '72019', k: 0.3048 }, rain: { code: '00045', k: 25.4, sum: true }, airports: { file: 'data/air_airports.json' }, beachwater: { file: 'data/beach_notices.json', into: 'notices' }, quakes: { quakes: true, first: true } };   // sum: no single reading means much, so liveRain adds them up; file: not a gauge, a small file read when the layer is shown (the airports' passengers of the last 12 months, air_travel.py, decision 120);
  // first: read before the layer is drawn, because it adds points (the earthquakes of the last 30 days, decision 121); the renderers then draw the file with them
  const SIDE = {};   // the small file of a layer once read, by layer (GAUGE[k].file); into: the key of the layer's data it is handed to (beach_notices.json, beach_notices.py: d.notices)
  let AIR = null;   // data/air_airports.json once read: { from, latest, airports: { FAA code: [in, out, within Puerto Rico, in and out the 12 months before] } }
  async function live(k, d) {
    const g = GAUGE[k];
    if (!g || (d.liveAt && Date.now() - d.liveAt < 6e5)) return;
    if (g.file) { if (!SIDE[k]) try { const r = await fetch(g.file); if (r.ok) { SIDE[k] = await r.json(); if (k === 'airports') AIR = SIDE[k]; } } catch { /* the pop-up goes without the passengers, or without DRNA's notices */ } if (g.into) d[g.into] = SIDE[k] || null; d.liveAt = Date.now(); return; }
    if (g.sum) return liveRain(d, g);
    if (g.quakes) return liveQuakes(d);
    const ctl = typeof AbortController === 'function' ? new AbortController() : null, timer = ctl && setTimeout(() => ctl.abort(), 10000);
    const read = async (code, feats) => {   // {gauge: its latest reading of the parameter}
      const r = await fetch(`${LIVE}?f=json&parameter_code=${code}&limit=200&skipGeometry=true&properties=monitoring_location_id,time,value&monitoring_location_id=${feats.map(f => f.properties.usgs).join(',')}`, ctl ? { signal: ctl.signal } : {});
      if (!r.ok) throw new Error('USGS ' + r.status);
      const by = {};
      for (const f of (await r.json()).features || []) if (f.properties.value != null && isFinite(+f.properties.value)) by[f.properties.monitoring_location_id] = f.properties;
      return by;
    };
    try {
      const by = await read(g.code, d.features);
      for (const f of d.features) { const x = by[f.properties.usgs]; if (x) f.properties.live = { level: +x.value * g.k, time: x.time }; }   // level: the reading, a level in meters or a flow in m³/s
      d.liveAt = Date.now(); d.liveFailed = false;
      for (const [code, key, k] of g.more || []) {   // a failure here keeps the file's reading of that parameter; the flow above stands
        const has = d.features.filter(f => f.properties[key] != null);
        if (!has.length) continue;
        try { const m = await read(code, has); for (const f of has) { const x = m[f.properties.usgs]; if (x) (f.properties.liveMore = f.properties.liveMore || {})[key] = { v: +x.value * k, time: x.time }; } } catch { /* the file's reading stands */ }
      }
    } catch { d.liveFailed = true; } finally { if (timer) clearTimeout(timer); }
  }
  // Rainfall (rain_gauges.py): the 15-minute readings of the last 24 hours, added up for each gauge (asked as CSV, a twentieth of the JSON), then the daily totals of
  // the last 8 days. p.live = { level: mm in 24 hours, time: the last reading }; p.liveDays = { 'YYYY-MM-DD': mm }. A failure of the second request keeps the file's days.
  const COLL = LIVE.replace('latest-continuous/items', '');
  async function liveRain(d, g) {
    const ctl = typeof AbortController === 'function' ? new AbortController() : null, timer = ctl && setTimeout(() => ctl.abort(), 15000);
    const by = {}; for (const f of d.features) by[f.properties.usgs] = f.properties;
    const ask = async (coll, more) => { const r = await fetch(`${COLL}${coll}/items?parameter_code=${g.code}&skipGeometry=true&properties=monitoring_location_id,time,value&monitoring_location_id=${Object.keys(by).join(',')}${more}`, ctl ? { signal: ctl.signal } : {}); if (!r.ok) throw new Error('USGS ' + r.status); return r; };
    const iso = (t) => new Date(t).toISOString().slice(0, 19) + 'Z', now = Date.now();
    try {
      const rows = (await (await ask('continuous', `&f=csv&limit=10000&datetime=${iso(now - 864e5)}/${iso(now)}`)).text()).trim().split(/\r?\n/);
      const head = rows[0].split(','), ci = head.indexOf('monitoring_location_id'), ti = head.indexOf('time'), vi = head.indexOf('value');
      if (ci < 0 || ti < 0 || vi < 0) throw new Error('USGS: not the columns expected');
      const sum = {};
      for (const row of rows.slice(1)) {
        const c = row.split(','), v = +c[vi];
        if (!by[c[ci]] || c[vi] === '' || !isFinite(v)) continue;
        const s = sum[c[ci]] || (sum[c[ci]] = { level: 0, time: '', n: 0 }), t = c[ti].replace(' ', 'T');
        s.level += v * g.k; s.n++; if (t > s.time) s.time = t;
      }
      for (const [id, s] of Object.entries(sum)) by[id].live = s;
      d.liveAt = Date.now(); d.liveFailed = false;
      try {
        const j = await (await ask('daily', `&f=json&statistic_id=00006&limit=1000&datetime=${prDate(now - 8 * 864e5)}/..`)).json();
        for (const f of j.features || []) { const x = f.properties, p = by[x.monitoring_location_id]; if (p && x.value != null && isFinite(+x.value)) (p.liveDays = p.liveDays || {})[String(x.time).slice(0, 10)] = +x.value * g.k; }
      } catch { /* the file's days stand */ }
    } catch { d.liveFailed = true; } finally { if (timer) clearTimeout(timer); }
  }
  // Earthquakes (earthquakes.py): the last 30 days of USGS's catalog in the box of the file, magnitude 2.5 or more, in one request (keyless; made by the visitor's
  // browser; at most every ten minutes). A new event is added; one already in the file takes the catalog's newest magnitude and depth. Every event of the last
  // 30 days, live or in the file, is marked new (w). On failure the file stands, and its last 30 days are still marked.
  const QUAKES = 'https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&eventtype=earthquake&minmagnitude=2.5&minlatitude=17.4&maxlatitude=19&minlongitude=-68.4&maxlongitude=-64.9&orderby=time&limit=2000';
  async function liveQuakes(d) {
    const ctl = typeof AbortController === 'function' ? new AbortController() : null, timer = ctl && setTimeout(() => ctl.abort(), 10000);
    const since = Date.now() - 30 * 864e5, r1 = (v) => Math.round(v * 10) / 10;
    try {
      const r = await fetch(`${QUAKES}&starttime=${new Date(since).toISOString().slice(0, 19)}`, ctl ? { signal: ctl.signal } : {});
      if (!r.ok) throw new Error('USGS ' + r.status);
      const by = new Map(d.features.map(f => [f.properties.id, f.properties]));
      let added = 0;
      for (const f of (await r.json()).features || []) {
        const p = f.properties || {}, c = f.geometry && f.geometry.coordinates;
        if (!c || p.mag == null || !isFinite(+p.mag)) continue;
        const q = { m: r1(+p.mag), mt: p.magType || '', d: c[2] != null && isFinite(+c[2]) ? r1(+c[2]) : null, live: 1 };
        const old = by.get(f.id);
        if (old) Object.assign(old, q);
        else { d.features.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [Math.round(c[0] * 1e3) / 1e3, Math.round(c[1] * 1e3) / 1e3] }, properties: { id: f.id, ...q, t: new Date(p.time).toISOString().slice(0, 16) + 'Z', mu: null } }); added++; }
      }
      d.liveAt = Date.now(); d.liveFailed = false; d.liveAdded = added;
    } catch { d.liveFailed = true; } finally { if (timer) clearTimeout(timer); }
    for (const f of d.features) if (Date.parse(f.properties.t) >= since) f.properties.w = 'new';
    d.features.sort((a, b) => b.properties.m - a.properties.m);   // largest first, drawn underneath
  }
  function quakePopup(p, d) {
    const es = dep('text').lang() === 'es', at = new Date(p.t).toLocaleString(es ? 'es-PR' : 'en-US', { timeZone: 'America/Puerto_Rico', year: 'numeric', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    return `<div class="pop"><h4>${ic('quakes')}${esc(T('Magnitude {m} earthquake', { m: num(p.m, 1) }))}</h4>`
      + meta(T('{t}, Puerto Rico time', { t: at }))
      + (p.d != null ? meta(T('{d} km deep', { d: num(p.d, p.d < 10 ? 1 : 0) })) : '')
      + meta(p.mu ? T('Municipio: {m}', { m: p.mu }) : p.live ? T('Read live from USGS: not placed in a municipio') : T('More than 25 km from the coast of any municipio'))
      + (p.w === 'seq' ? meta(T('Part of the 2019-2020 southwest sequence')) : '')
      + `<div class="meta"><a href="https://earthquake.usgs.gov/earthquakes/eventpage/${encodeURIComponent(p.id)}" target="_blank" rel="noopener">${esc(T('The event at USGS'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.quakes.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // three bands, at the 10th and 90th percentiles: a finer cut flagged centimeters where a reservoir is usually kept full (its middle half can be 10 cm wide)
  const usual = (lvl, q) => q.p10 == null ? null : lvl < q.p10 ? TK('Lower than usual for this time of year') : lvl <= q.p90 ? TK('Usual for this time of year') : TK('Higher than usual for this time of year');
  // the last 120 days (line) over the usual range of each day's week (10th-90th percentile, and 25th-75th darker), with the live reading as a dot
  function spark(p, now, o) {
    const tr = o && o.log ? (v) => Math.log10(Math.max(v, 0.001)) : (v) => v;   // rivers: a storm's flow is hundreds of times a dry week's, so the scale is logarithmic
    const W = 260, H = 64, n = p.recent.length, start = Date.parse(p.recent_start + 'T12:00:00Z');
    const wk = (i) => weekOf(new Date(start + i * 864e5).toISOString().slice(0, 10));
    const pts = p.recent.map((v, i) => [i, v]).filter(([, v]) => v != null);
    const days = now ? Math.round((Date.parse(prDate(now.time) + 'T12:00:00Z') - start) / 864e5) : -1;
    const ys = [...pts.map(x => tr(x[1])), ...(now ? [tr(now.level)] : [])];
    for (let i = 0; i < n; i++) for (const q of ['p10', 'p90']) if (p[q][wk(i)] != null) ys.push(tr(p[q][wk(i)]));
    if (ys.length < 2) return '';
    const lo = Math.min(...ys), hi = Math.max(...ys), pad = (hi - lo) * 0.08 || 0.5, span = Math.max(n - 1, days);
    const x = (i) => (i / span * (W - 4) + 2).toFixed(1), y = (v0) => { const f = (tr(v0) - lo + pad) / (hi - lo + 2 * pad) * (H - 4); return (o && o.flip ? 2 + f : H - 2 - f).toFixed(1); };   // flip: a depth, drawn downward
    const band = (a, b) => { const up = [], dn = []; for (let i = 0; i < n; i++) { const q = wk(i); if (p[a][q] != null) { up.push(`${x(i)},${y(p[b][q])}`); dn.unshift(`${x(i)},${y(p[a][q])}`); } } return up.length ? `<polygon points="${up.concat(dn).join(' ')}"/>` : ''; };
    const line = pts.map(([i, v], j) => `${j ? 'L' : 'M'}${x(i)},${y(v)}`).join('');
    return `<svg class="res-spark" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T(o && o.label || TK('Level over the last 120 days, against the usual range of each week')))}"><g fill="#BBDEFB">${band('p10', 'p90')}</g><g fill="#90CAF9">${band('p25', 'p75')}</g><path d="${line}" fill="none" stroke="#0D47A1" stroke-width="1.6"/>${now && days >= 0 ? `<circle cx="${x(days)}" cy="${y(now.level)}" r="3" fill="#0D47A1"/>` : ''}</svg>`;
  }
  function resPopup(p0, d) {
    const p = (d.features.find(f => f.properties.usgs === p0.usgs) || {}).properties || p0;   // the file's feature: MapLibre hands the 3D view its arrays as text
    const now = p.live || { level: p.level, time: p.level_time }, day = prDate(now.time), w = weekOf(day), q = { p10: p.p10[w], p90: p.p90[w] };
    const back = Math.round((Date.parse(day + 'T12:00:00Z') - Date.parse(p.recent_start + 'T12:00:00Z')) / 864e5) - 7, then = back >= 0 && back < p.recent.length ? p.recent[back] : null;
    const st = usual(now.level, q), m = (v) => num(v, 2);
    return `<div class="pop"><h4>${ic('reservoirs')}${esc(p.name)}</h4><div class="meta">${esc(T('Reservoir'))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T('{v} m above mean sea level', { v: m(now.level) }))}</b></div><div class="meta">${esc(p.live ? T('Live reading, {t}', { t: when(now.time) }) : T('Reading of {t} (the live reading could not be loaded)', { t: when(now.time) }))}</div>`
      + (then != null ? `<div class="meta">${esc(T('{c} m in 7 days', { c: (now.level - then >= 0 ? '+' : '−') + m(Math.abs(now.level - then)) }))}</div>` : '')
      + (st ? `<div><b>${esc(T(st))}</b></div><div class="meta">${esc(T('In about 8 of every 10 years from 2011 to 2025, the level this week was between {a} and {b} m.', { a: m(q.p10), b: m(q.p90) }))}</div>` : `<div class="meta">${esc(T('No usual range for this week: fewer than 8 years of readings.'))}</div>`)
      + spark(p, p.live || null) + `<div class="meta">${esc(T('Line: the daily level. Shading: the usual range of each week (darker: the middle half).'))}</div>`
      + (p.aaa ? `<div class="meta"><a href="${AAA_PAGE}" target="_blank" rel="noopener">${esc(T('AAA\'s alert level for this reservoir'))}</a></div>` : '')
      + `<div class="src">${esc(T(LAYERS.reservoirs.source, { date: d.vintage || '—', years: (d.notes || {}).usual_years || '—' }))}</div></div>`;
  }
  // ── River flow (river_gauges.py): the same comparison for a flow, which has no flood level here ──
  const NWS_PAGE = 'https://www.weather.gov/sju/', USGS_SITE = 'https://waterdata.usgs.gov/monitoring-location/';
  const fl = (v) => num(v, v < 1 ? 2 : v < 100 ? 1 : 0);   // m³/s: a small stream needs its hundredths, a river in flood does not
  // A gauge's other readings (river_gauges.py): the live one when it loaded, otherwise the file's
  const moreOf = (p, key) => (p.liveMore && p.liveMore[key]) || (p[key] != null ? { v: p[key], time: p[key + '_time'] } : null);
  const REF = { bank: TK('Top of the riverbank'), chord: TK('Lowest beam of the bridge'), deck: TK('Deck of the bridge (the road)'), hwm: TK('High-water mark of a past flood'), other: TK('Reference level') };
  /** The flood reference levels of a gauge against the water's level now (both gauge heights, in meters): [{kind, label, level, gap}], lowest first; gap > 0: the level is above the water. */
  function floodRefs(p) {
    const s = moreOf(p, 'stage');
    return s && Array.isArray(p.refs) ? p.refs.map(r => ({ kind: REF[r.kind] ? r.kind : 'other', label: r.label || '', level: r.level, gap: Math.round((r.level - s.v) * 100) / 100 })) : [];
  }
  const NWS_STAGE = { action: TK('Action stage'), minor: TK('Minor flood stage'), moderate: TK('Moderate flood stage'), major: TK('Major flood stage') };
  const NWS_NOW = { none: TK('Now: below the action stage'), action: TK('Now: at or above the action stage'), minor: TK('Now: at or above the minor flood stage'), moderate: TK('Now: at or above the moderate flood stage'), major: TK('Now: at or above the major flood stage') };
  const NWS_GAUGE = 'https://water.noaa.gov/gauges/';
  /** The National Weather Service's flood stages of a gauge against the water's level now (gauge heights, in meters): { now: the highest stage reached or 'none',
      stages: [{kind, level, gap}] lowest first; gap > 0: the stage is above the water }; null when the gauge has none or no level. */
  function nwsStages(p) {
    const s = moreOf(p, 'stage');
    if (!s || !p.nws) return null;
    const stages = Object.keys(NWS_STAGE).filter(k => p.nws[k] != null).map(k => ({ kind: k, level: p.nws[k], gap: Math.round((p.nws[k] - s.v) * 100) / 100 }));
    return stages.length ? { now: stages.filter(x => x.gap <= 0).map(x => x.kind).pop() || 'none', stages } : null;
  }
  function nwsHtml(p) {
    const n = nwsStages(p);
    if (!n) return '';
    return `<div><b>${esc(T('Flood stages of the National Weather Service at this gauge'))}</b></div><div><b>${esc(T(NWS_NOW[n.now]))}</b></div>`
      + n.stages.map(r => `<div class="meta">${esc(T('{name} ({m} m on the gauge, {ft} ft)', { name: T(NWS_STAGE[r.kind]), m: num(r.level, 2), ft: num(r.level / 0.3048, 1) }))}: ${esc(r.gap > 0 ? T('{v} m above the water now', { v: num(r.gap, 2) }) : T('the water is at or above it, by {v} m', { v: num(-r.gap, 2) }))}</div>`).join('')
      + `<div class="meta">${esc(T('The stages are the National Weather Service\'s; the comparison with the water now is the observatory\'s, not an official warning.'))} <a href="${NWS_GAUGE}${encodeURIComponent(p.nws.lid)}" target="_blank" rel="noopener">${esc(T('This gauge at the National Weather Service: forecast and warnings'))}</a></div>`;
  }
  function moreHtml(p) {
    const s = moreOf(p, 'stage'), t = moreOf(p, 'temp'), refs = floodRefs(p);
    return (s ? `<div class="meta">${esc(T('Water level on the gauge: {v} m, {t}', { v: num(s.v, 2), t: when(s.time) }))}</div>` : '')
      + nwsHtml(p)
      + (refs.length ? `<div><b>${esc(T('Flood reference levels at this gauge'))}</b></div>` + refs.map(r => `<div class="meta">${esc(T(REF[r.kind]))}${r.label ? ` <span translate="no">(${esc(r.label)})</span>` : ''}: ${esc(r.gap > 0 ? T('{v} m above the water now', { v: num(r.gap, 2) }) : T('the water is at or above it, by {v} m', { v: num(-r.gap, 2) }))}</div>`).join('')
        + `<div class="meta">${esc(T('Levels surveyed by USGS. They do not replace a warning from the National Weather Service.'))}</div>` : '')
      + (t ? `<div class="meta">${esc(T('Water temperature: {v} °C, {t}', { v: num(t.v, 1), t: when(t.time) }))}</div>` : '');
  }
  function rivPopup(p0, d) {
    const p = (d.features.find(f => f.properties.usgs === p0.usgs) || {}).properties || p0;
    const now = p.live || { level: p.flow, time: p.flow_time }, day = prDate(now.time), w = weekOf(day), q = { p10: p.p10[w], p90: p.p90[w] };
    const back = Math.round((Date.parse(day + 'T12:00:00Z') - Date.parse(p.recent_start + 'T12:00:00Z')) / 864e5) - 7, then = back >= 0 && back < p.recent.length ? p.recent[back] : null;
    const st = usual(now.level, q);
    return `<div class="pop"><h4>${ic('rivers')}${esc(p.name)}</h4><div class="meta">${esc(T('River gauge'))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T('{v} m³/s (cubic meters of water per second)', { v: fl(now.level) }))}</b></div><div class="meta">${esc(p.live ? T('Live reading, {t}', { t: when(now.time) }) : T('Reading of {t} (the live reading could not be loaded)', { t: when(now.time) }))}</div>`
      + (then != null ? `<div class="meta">${esc(T('{v} m³/s seven days ago (the mean of that day)', { v: fl(then) }))}</div>` : '')
      + (st ? `<div><b>${esc(T(st))}</b></div><div class="meta">${esc(T('In about 8 of every 10 years from 2011 to 2025, the flow this week was between {a} and {b} m³/s.', { a: fl(q.p10), b: fl(q.p90) }))}</div>` : `<div class="meta">${esc(T('No usual range for this week: fewer than 8 years of readings.'))}</div>`)
      + spark(p, p.live || null, { log: true, label: TK('Flow over the last 120 days, against the usual range of each week') })
      + `<div class="meta">${esc(T('Line: the daily flow. Shading: the usual range of each week (darker: the middle half). The scale is stretched at the low end, so that low flows show.'))}</div>`
      + moreHtml(p)
      + `<div class="meta">${esc(T('A flow higher than usual is not a flood warning.'))} <a href="${NWS_PAGE}" target="_blank" rel="noopener">${esc(T('National Weather Service, San Juan'))}</a></div>`
      + `<div class="meta">${esc(T('USGS gauge:'))} <a href="${USGS_SITE}${encodeURIComponent(p.usgs)}/" target="_blank" rel="noopener" translate="no">${esc(p.station)}</a></div>`
      + `<div class="src">${esc(T(LAYERS.rivers.source, { date: d.vintage || '—', years: (d.notes || {}).usual_years || '—' }))}</div></div>`;
  }
  // ── Groundwater levels (groundwater.py): a depth below the ground, so a larger number is lower water ──
  function gwPopup(p0, d) {
    const p = (d.features.find(f => f.properties.usgs === p0.usgs) || {}).properties || p0;
    const now = p.live || { level: p.depth, time: p.depth_time }, day = prDate(now.time), w = weekOf(day), q = { p10: p.p10[w], p90: p.p90[w] }, m = (v) => num(v, 2);
    const back = Math.round((Date.parse(day + 'T12:00:00Z') - Date.parse(p.recent_start + 'T12:00:00Z')) / 864e5) - 7, then = back >= 0 && back < p.recent.length ? p.recent[back] : null;
    const st = q.p10 == null ? null : now.level > q.p90 ? TK('Water lower than usual for this time of year') : now.level >= q.p10 ? TK('Usual for this time of year') : TK('Water higher than usual for this time of year');
    const ch = then == null ? null : then - now.level;   // above zero: the water rose
    return `<div class="pop"><h4>${ic('groundwater')}${esc(p.name)}</h4><div class="meta">${esc(T('Groundwater well'))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T('Water {v} m below the ground', { v: m(now.level) }))}</b></div><div class="meta">${esc(p.live ? T('Live reading, {t}', { t: when(now.time) }) : T('Reading of {t} (the live reading could not be loaded)', { t: when(now.time) }))}</div>`
      + (ch != null ? `<div class="meta">${esc(Math.abs(ch) < 0.005 ? T('The water is where it was 7 days ago') : T(ch > 0 ? TK('The water rose {c} m in 7 days') : TK('The water fell {c} m in 7 days'), { c: m(Math.abs(ch)) }))}</div>` : '')
      + (st ? `<div><b>${esc(T(st))}</b></div><div class="meta">${esc(T('In about 8 of every 10 years from 2011 to 2025, the water this week was between {a} and {b} m below the ground.', { a: m(q.p10), b: m(q.p90) }))}</div>` : `<div class="meta">${esc(T('No usual range for this week: fewer than 8 years of readings.'))}</div>`)
      + spark(p, p.live || null, { flip: true, label: TK('Depth to water over the last 120 days, against the usual range of each week') })
      + `<div class="meta">${esc(T('Line: the daily depth to water (higher on the chart: nearer the ground). Shading: the usual range of each week (darker: the middle half).'))}</div>`
      + (p.well_depth ? `<div class="meta">${esc(T('The well is {v} m deep.', { v: num(p.well_depth, 1) }))}</div>` : '')
      + `<div class="meta">${esc(T('A well shows the water at one point of an aquifer. Pumping nearby can lower it within hours.'))}</div>`
      + `<div class="meta">${esc(T('USGS well:'))} <a href="${USGS_SITE}${encodeURIComponent(p.usgs)}/" target="_blank" rel="noopener" translate="no">${esc(p.station)}</a></div>`
      + `<div class="src">${esc(T(LAYERS.groundwater.source, { date: d.vintage || '—', years: (d.notes || {}).usual_years || '—' }))}</div></div>`;
  }
  // ── Rainfall (rain_gauges.py): totals, not a level: the last 24 hours, the last 7 whole days against the usual rain of a week, and a bar a day ──
  const dayBack = (iso, n) => new Date(Date.parse(iso + 'T12:00:00Z') - n * 864e5).toISOString().slice(0, 10);
  /** The rain of the last 7 whole days of a gauge: { mm, end, live }, from USGS's daily totals when they loaded, otherwise from the file; null when a day is missing.
      The last whole day is yesterday in Puerto Rico, or the day before while USGS has not yet posted yesterday's total. */
  function rainWeek(p, today) {
    const fileDay = (iso) => { const i = Math.round((Date.parse(iso + 'T12:00:00Z') - Date.parse(p.recent_start + 'T12:00:00Z')) / 864e5); return i >= 0 && i < p.recent.length ? p.recent[i] : null; };
    const total = (get, end) => { let mm = 0; for (let i = 0; i < 7; i++) { const v = get(dayBack(end, i)); if (v == null) return null; mm += v; } return mm; };
    if (p.liveDays) for (const end of [dayBack(today, 1), dayBack(today, 2)]) { const mm = total(day => p.liveDays[day] != null ? p.liveDays[day] : fileDay(day), end); if (mm != null) return { mm, end, live: true }; }
    const last = dayBack(p.recent_start, -(p.recent.length - 1));
    for (const end of [last, dayBack(last, 1), dayBack(last, 2)]) { const mm = total(fileDay, end); if (mm != null) return { mm, end, live: false }; }
    return null;
  }
  function rainBars(p) {   // one bar a day; the scale starts at 10 mm, so that a dry spell does not draw a drizzle as a storm
    const W = 260, H = 64, n = p.recent.length, top = Math.max(10, ...p.recent.map(v => v || 0)), bw = (W - 4) / n;
    const bars = p.recent.map((v, i) => v > 0 ? `<rect x="${(2 + i * bw).toFixed(1)}" y="${(H - 2 - v / top * (H - 4)).toFixed(1)}" width="${Math.max(bw - 0.4, 0.8).toFixed(1)}" height="${(v / top * (H - 4)).toFixed(1)}"/>` : '').join('');
    return `<svg class="res-spark" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Rain of each day over the last 120 days'))}"><line x1="2" y1="${H - 2}" x2="${W - 2}" y2="${H - 2}" stroke="#90CAF9"/><g fill="#0D47A1">${bars}</g></svg>`
      + `<div class="meta">${esc(T('Bars: the rain of each day in the 120 days to {date}. The tallest bar is {v} mm.', { date: dayBack(p.recent_start, -(n - 1)), v: num(Math.max(0, ...p.recent.map(v => v || 0)), 1) }))}</div>`;
  }
  function rainPopup(p0, d) {
    const p = (d.features.find(f => f.properties.usgs === p0.usgs) || {}).properties || p0, mm = (v) => num(v, 1);
    const wk = rainWeek(p, prDate(Date.now())), w = wk ? weekOf(wk.end) : 0, q = { p10: p.p10[w], p90: p.p90[w] };
    const st = !wk || q.p10 == null ? null : wk.mm < q.p10 ? TK('Drier than usual for this time of year') : wk.mm <= q.p90 ? TK('Usual for this time of year') : TK('Wetter than usual for this time of year');
    return `<div class="pop"><h4>${ic('rain')}${esc(p.name)}</h4><div class="meta">${esc(T('Rain gauge'))} · ${esc(p.municipio)}</div>`
      + (p.live ? `<div><b>${esc(T('{v} mm of rain in the last 24 hours', { v: mm(p.live.level) }))}</b></div><div class="meta">${esc(T('Live readings, the last at {t}', { t: when(p.live.time) }))}</div>` : `<div class="meta">${esc(T('The readings of the last 24 hours could not be loaded.'))}</div>`)
      + (wk ? `<div><b>${esc(T('{v} mm in the 7 days to {date}', { v: mm(wk.mm), date: wk.end }))}</b></div>` : `<div class="meta">${esc(T('No total for the last 7 days: a day is missing.'))}</div>`)
      + (st ? `<div><b>${esc(T(st))}</b></div><div class="meta">${esc(T('In about 8 of every 10 years from 2011 to 2025, a week at this time of year had between {a} and {b} mm of rain.', { a: mm(q.p10), b: mm(q.p90) }))}</div>` : wk ? `<div class="meta">${esc(T('No usual range for this week: fewer than 8 years of readings.'))}</div>` : '')
      + rainBars(p)
      + `<div class="meta">${esc(T('A gauge measures the rain at one spot. This is not a flood warning or a forecast.'))} <a href="${NWS_PAGE}" target="_blank" rel="noopener">${esc(T('National Weather Service, San Juan'))}</a></div>`
      + `<div class="meta">${esc(T('USGS gauge:'))} <a href="${USGS_SITE}${encodeURIComponent(p.usgs)}/" target="_blank" rel="noopener" translate="no">${esc(p.station)}</a></div>`
      + `<div class="src">${esc(T(LAYERS.rain.source, { date: d.vintage || '—', years: (d.notes || {}).usual_years || '—' }))}</div></div>`;
  }

  // ── Broadband gaps (broadband.py): an H3 hexagon's locations and shares; no address, no provider ──
  /** The measure an area layer is shaded by: its one `area`, or the one its picker chose (area.measures[area.pick], the hexagon grid). */
  /** The earthquake an area layer with events draws (area.events, the shaking): the one the picker chose, else the file's first choice; null for other layers. */
  function areaEvent(k, d) {
    const a = LAYERS[k].area; if (!a || !a.events || !d || !d.events) return null;
    const i = a.pick != null ? a.pick : Math.max(0, d.events.findIndex(e => e.id === (d.notes || {}).default));
    return d.events[i] ? d.events[i].id : null;
  }
  const areaKeep = (k, p, d) => { if (k === 'quakes') return quakeKeep(p); const e = areaEvent(k, d); return e == null || p.e === e; };   // Leaflet's filter; the earthquakes: the minimum magnitude chosen
  // ── The minimum magnitude of the Earthquakes layer: all (2.5, the file's floor, the default) or 3, 4, 5 or 6 and above (the legend's picker; qm= in the address,
  // core/viewstate.js QM). Both renderers draw, count and color only the earthquakes at or above it; the 3D view with a MapLibre filter (pointFilter). ──
  const QUAKE = { min: 2.5, mins: [2.5, ...((dep('viewstate') || {}).QM || [3, 4, 5, 6])] };
  /** The minimum magnitude: with v, sets it (a value not offered is all, 2.5); returns it. */
  function quakeMin(v) { if (v !== undefined) QUAKE.min = QUAKE.mins.includes(+v) ? +v : 2.5; return QUAKE.min; }
  const quakeKeep = (p) => (+p.m || 0) >= QUAKE.min - 1e-9;
  /** The earthquakes drawn at the minimum chosen (or at min): n, and r of the last 30 days. */
  function quakeCounts(d, min) { const m = min != null ? min : QUAKE.min, f = ((d || {}).features || []).filter(x => (+x.properties.m || 0) >= m - 1e-9); return { n: f.length, r: f.filter(x => x.properties.w === 'new').length }; }
  /** A MapLibre filter for a point layer: the earthquakes at or above the minimum; null when all are drawn or for other layers. */
  const pointFilter = (k) => (k === 'quakes' && QUAKE.min > 2.5 ? ['>=', ['to-number', ['get', 'm'], 0], QUAKE.min] : null);
  const magText = (m) => num(m, m % 1 ? 1 : 0);
  function quakePicker() {
    return `<label style="display:block;margin-top:4px">${esc(T('Magnitude shown'))} <select data-quake-min>${QUAKE.mins.map(m => `<option value="${m}"${m === QUAKE.min ? ' selected' : ''}>${esc(m === 2.5 ? T('All (2.5 and above)') : T('Magnitude {m} and above', { m: magText(m) }))}</option>`).join('')}</select></label>`;
  }
  const areaFilter = (k, d) => { const e = areaEvent(k, d); return e == null ? null : ['==', ['get', 'e'], e]; };   // MapLibre's
  const oldQuake = (e) => !!e.a && e.t < '1950';   // the Atlas rebuilt these from historical reports; its newer maps use recordings
  const quakeLabel = (e) => T(oldQuake(e) ? TK('Magnitude {m}, {date} (rebuilt from history)') : TK('Magnitude {m}, {date}'), { m: num(e.m, 1), date: e.t });
  // ── The colors a person picks for a layer shaded in the default ramp (the "Colors" list of its legend; fc= in the address, js/facilities.js and js/facilities3d.js).
  // One pick per layer, whatever measure shades it. Kinds, the diverging school change and USGS's shaking colors carry meaning of their own and have no list. ──
  const TINT = new Map(), RAMP_NAMES = { sunset: TK('Sunset: yellow to purple'), blue: TK('Blue'), green: TK('Green'), gold: TK('Gold'), red: TK('Red'), gray: TK('Gray'), teal: TK('Teal'), purple: TK('Purple'), pinkteal: TK('Pink to turquoise'), yelblue: TK('Yellow to blue'), greenred: TK('Green to red: low in green, high in red'), redgreen: TK('Red to green: low in red, high in green') };
  const steps = (a) => { const ix = ((a && a.colors && !a.cat && Array.isArray(a.colors)) ? a.colors : []).map(c => SEQ.indexOf(c)); return ix.length && !ix.includes(-1) ? ix : null; };   // where each color stands in the default ramp, or null
  function tint(k, a) { const r = TINT.get(k), ix = r && steps(a); return ix ? { ...a, colors: ix.map(i => ramp(r)[i]) } : a; }
  const measureOf = (o) => (o && o.measures ? o.measures[o.pick || 0] : o);
  /** Whether the layer, as shaded now, takes another ramp. */
  const canTint = (k) => !!steps(LAYERS[k].area ? measureOf(LAYERS[k].area) : (LAYERS[k].sized || {}).measures ? measureOf(LAYERS[k].sized) : null);
  /** The layer's ramp; with name, sets it first (an unknown name takes the pick away: the default). The last one set comes first in the address. */
  function rampOf(k, name) { if (name !== undefined) { TINT.delete(k); if (RAMP_MENU.includes(name)) TINT.set(k, name); } return TINT.get(k) || DEFAULT_RAMP; }
  /** Two area layers on together never start in the same colors: the layer k, just switched on with no colors picked, takes the first ramp the others do not use (blue after sunset).
   *  others: [{ k, drawn }], the area layers that are on. When a link switches several on at once, the earlier one in LAYERS keeps the default, whichever file arrives first. Returns whether k changed. */
  function vary(k, others) {
    if (TINT.has(k) || !LAYERS[k].area || !canTint(k)) return false;
    const keys = Object.keys(LAYERS), at = keys.indexOf(k), on = others.filter(o => o.k !== k && LAYERS[o.k].area && canTint(o.k) && (o.drawn || keys.indexOf(o.k) < at)), used = on.map(o => rampOf(o.k));
    if (!used.includes(DEFAULT_RAMP)) return false;
    const r = RAMP_ORDER.find(x => !used.includes(x)); if (!r) return false;
    rampOf(k, r); return true;
  }
  /** An address with the picks of these layers in it: the colors (fc=layer:ramp,…) and the measure that shades them when not the first (fm=layer:measure,…), each within the
   *  200 characters a view keeps of a key it does not know. A person who picks the default ramp has it written too, so it is not varied when the link opens. */
  const pack = (xs) => { let t = ''; for (const [k, v] of xs) { const n = (t ? t + ',' : '') + k + ':' + v; if (n.length <= 200) t = n; } return t || null; };
  const shades = (k) => { const L = LAYERS[k], o = L.area && L.area.measures ? L.area : L.sized && L.sized.measures ? L.sized : null; return o; };   // what holds the layer's measures, or null (the earthquake shown is not one)
  const propOf = (k) => { const o = shades(k); return o && o.pick ? o.measures[o.pick].prop : ''; };
  function picksWrite(hash) { return dep('viewstate').write('2d', hash, { fc: pack([...TINT].reverse()), fm: pack(Object.keys(LAYERS).map(k => [k, propOf(k)]).filter(x => x[1])) }); }
  /** Takes the picks of an address; returns the layers whose colors or measure changed. */
  function picksRead(hash) {
    const now = () => new Map(Object.keys(LAYERS).map(k => [k, rampOf(k) + ':' + propOf(k)])), was = now(), raw = dep('viewstate').parse(hash).raw;
    const read = (key) => { let t = raw[key] || ''; try { t = decodeURIComponent(t); } catch (e) { /* as it came */ } return t.split(',').map(x => x.split(':')).filter(x => Object.prototype.hasOwnProperty.call(LAYERS, x[0])); };
    TINT.clear(); read('fc').reverse().forEach(([k, r]) => rampOf(k, r));
    const m = new Map(read('fm')); Object.keys(LAYERS).forEach(k => { const o = shades(k); if (o) o.pick = Math.max(0, o.measures.findIndex(x => x.prop === m.get(k))); });
    const then = now(); return [...then.keys()].filter(k => was.get(k) !== then.get(k));
  }
  const rampPicker = (k) => (canTint(k) ? `<label style="display:block;margin-top:4px">${esc(T('Colors'))} <select data-fac-ramp="${k}">${RAMP_MENU.map(r => `<option value="${r}"${r === rampOf(k) ? ' selected' : ''}>${esc(T(RAMP_NAMES[r]))}</option>`).join('')}</select></label>` : '');
  function areaSpec(k) { return tint(k, measureOf(LAYERS[k].area)); }
  function areaClass(k, v) { const a = areaSpec(k); if (!a || v == null || !isFinite(+v)) return -1; let i = 0; while (i < a.breaks.length && +v >= a.breaks[i]) i++; return i; }
  // the look of a line layer: one color and width, or by class and by a number (line: { prop, colors, labels, width: { prop, max, lo, hi }, dash, weight, opacity });
  // widths: a width for each class (the transmission lines, by voltage); dashProp: the features with that property true are dashed (a cable); under: drawn under that layer
  function lineStyle(k, p) {
    const L0 = LAYERS[k], l = L0.line === true ? {} : L0.line || {}, w = l.width;
    return { color: l.colors && l.colors[p[l.prop]] || L0.color, weight: w ? w.lo + (w.hi - w.lo) * Math.sqrt(Math.min(1, Math.max(0, +p[w.prop] || 0) / w.max)) : l.widths && l.widths[p[l.prop]] || l.weight || 3.5,
      opacity: l.opacity || .9, dash: l.dashProp ? (p[l.dashProp] ? [5, 4] : null) : l.dash || null };
  }
  function legendHtml(k, d) {
    if (LAYERS[k].sized) return LAYERS[k].sized.measures ? measureLegend(k, d) : sizedLegend(k, d);
    const l = LAYERS[k].line;
    if (l && l.colors) return `<div class="fac-legend" role="img" aria-label="${esc(T(l.title))}" style="display:flex;flex-wrap:wrap;gap:2px 10px;margin-top:4px">${(l.order || Object.keys(l.colors)).map(c => `<span style="white-space:nowrap"><i style="display:inline-block;width:16px;height:0;margin-right:4px;vertical-align:3px;border-top:${l.widths ? l.widths[c] : 3}px ${l.dash ? 'dashed' : 'solid'} ${l.colors[c]}"></i>${esc(T(l.labels[c]))}</span>`).join('')}</div>`;
    const a = areaSpec(k); if (!a) return '';
    const ev = LAYERS[k].area.events && d && d.events, cur = ev ? areaEvent(k, d) : null;
    const ms = LAYERS[k].area.measures, pick = ev ? `<label style="display:block;margin-top:4px">${esc(T('Earthquake shown'))} <select data-fac-measure="${k}">${d.events.map((e, i) => `<option value="${i}"${e.id === cur ? ' selected' : ''}>${esc(quakeLabel(e))}</option>`).join('')}</select></label>` : ms ? `<label style="display:block;margin-top:4px">${esc(T('Shade by'))} <select data-fac-measure="${k}">${ms.map((m, i) => `<option value="${i}"${i === (LAYERS[k].area.pick || 0) ? ' selected' : ''}>${esc(T(m.title))}</option>`).join('')}</select></label>` : '';
    const b = a.breaks, lab = a.labels ? a.labels.map(x => T(x)) : [T('below {a}%', { a: num(b[0]) }), ...b.slice(1).map((x, i) => T('{a}–{b}%', { a: num(b[i]), b: num(x) })), T('{a}% or more', { a: num(b[b.length - 1]) })];
    return pick + `<div class="fac-legend" role="img" aria-label="${esc(a.title ? T(a.title) : T('Share of locations below 100/20 Mbps'))}" style="display:flex;flex-wrap:wrap;gap:2px 10px;margin-top:4px">${a.colors.map((c, i) => `<span style="white-space:nowrap"><i style="display:inline-block;width:11px;height:11px;margin-right:4px;vertical-align:-1px;border:1px solid #0002;background:${c}"></i>${esc(lab[i])}</span>`).join('')}</div>` + rampPicker(k) + (k === 'districts' && d ? distPicker(d) : '');   // inline styles: the pages share twin.css; the districts' picker under their legend
  }
  function measureLegend(k, d) {   // the points colored by a measure: its picker, its classes, and the points with no value when the file has some
    const s = LAYERS[k].sized, m = sizedSpec(k), none = !d || (d.features || []).some(f => f.properties[m.prop] == null);
    const sw = (c, t) => `<span style="white-space:nowrap"><i style="display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:4px;vertical-align:-1px;border:1px solid #424242;background:${c}"></i>${esc(T(t))}</span>`;
    return `<label style="display:block;margin-top:4px">${esc(T('Color by'))} <select data-fac-measure="${k}">${s.measures.map((x, i) => `<option value="${i}"${i === (s.pick || 0) ? ' selected' : ''}>${esc(T(x.title))}</option>`).join('')}</select></label>`
      + `<div class="fac-legend" role="img" aria-label="${esc(T(m.title))}" style="display:flex;flex-wrap:wrap;gap:2px 10px;margin-top:4px">${m.colors.map((c, i) => sw(c, m.labels[i])).join('')}${none ? sw(NO_VALUE, m.none) : ''}</div>` + rampPicker(k);
  }
  function sizedLegend(k, d) {   // the categories the file holds, in the layer's order; circles for a few sizes; the dashed circle of a planned plant
    const q = k === 'quakes', s = LAYERS[k].sized, have = new Set(((d || {}).features || []).filter(f => !q || quakeKeep(f.properties)).map(f => f.properties[s.cat] || s.dflt)), cats = s.cats.filter(c => !d || have.has(c));   // the earthquakes: the periods of those drawn
    const rad = (v) => s.rOf ? s.rOf({ [s.prop]: v }) : Math.max(s.min, s.k * Math.sqrt(v));   // the radius of a size in the legend, as on the map
    const sw = cats.map(c => `<span style="white-space:nowrap"${s.gloss ? ` data-gloss="${s.gloss}"` : ''}><i style="display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:4px;vertical-align:-1px;border:1px solid #424242;background:${s.colors[c]}"></i>${esc(T(s.labels[c]))}</span>`).join('');
    const sizes = (s.sizes || []).filter(v => !q || v >= QUAKE.min), big = sizes.length ? rad(sizes[sizes.length - 1]) : 0, H = Math.ceil(2 * big + 4);
    let x = 2; const circ = sizes.map(v => { const r = rad(v), cx = x + r; x += 2 * r + 34; return `<circle cx="${cx.toFixed(1)}" cy="${(H - 2 - r).toFixed(1)}" r="${r.toFixed(1)}" fill="none" stroke="#616161"/><text x="${(cx + r + 3).toFixed(1)}" y="${H - 3}" font-size="10" fill="currentColor">${esc(num(v))}</text>`; }).join('');
    const h = s.hollow, pr = 6, dash = h ? `<svg width="${2 * pr + 4}" height="${2 * pr + 4}" style="vertical-align:middle" aria-hidden="true"><circle cx="${pr + 2}" cy="${pr + 2}" r="${pr}" fill="${h.fill}" fill-opacity=".25" stroke="#616161" stroke-width="1.5" stroke-dasharray="3 2"/></svg>` : '';
    const foot = [s.unit ? esc(T(s.unit)) : '', h ? `${dash} ${esc(T(h.label))}` : ''].filter(Boolean).join(' · ');
    return (q ? quakePicker() : '') + `<div class="fac-legend" role="img" aria-label="${esc(T(s.title))}" style="margin-top:4px"><div style="display:flex;flex-wrap:wrap;gap:2px 10px">${sw}</div>`
      + (sizes.length ? `<svg width="${Math.ceil(x)}" height="${H}" style="display:block;margin-top:3px;max-width:100%" aria-hidden="true">${circ}</svg>` : '') + (foot ? `<div class="meta">${foot}</div>` : '') + '</div>';   // inline styles: the pages share twin.css
  }
  // ── Census tracts (tract_layers.py): a tract's ACS estimates with their margins of error; a value with a margin above 30% of it is marked less reliable ──
  const TRACT = { hhsize: 1, tracthome: 1, tractincome: 1, tractschool: 1 };   // the switches drawn from tract_layers.geojson
  const tractVal = (m, v) => m.fmt === 'usd' ? '$' + num(v, 0) : m.fmt === 'year' ? String(v) : num(v, m.d);   // a dollar amount, a calendar year (no thousands separator), or a number
  function tractPopup(k, p, d) {
    const n = d.notes || {}, a = LAYERS[k].area, ms = a.measures || [a];
    const row = (m) => { const v = p[m.prop], e = p[m.prop + '_m']; return `<div class="meta">${esc(T(m.title))}: <b>${v == null ? '—' : esc(tractVal(m, v))}</b>${v != null && e != null ? ' ' + esc(T('± {m}', { m: tractVal(m, e) })) : ''}${p[m.prop + '_u'] ? ` <i>(${esc(T('less reliable'))})</i>` : ''}</div>`; };
    return `<div class="pop"><h4>${ic(k)}${esc(T('Census tract {t}', { t: tractName(p.g) }))}</h4><div class="meta">${esc(p.m)}</div>`
      + (p.hh ? `<div><b>${esc(T('{n} households', { n: num(p.hh) }))}</b></div>` + ms.map(row).join('') : `<div class="meta">${esc(T('No households in the survey\'s estimate'))}</div>`)
      + `<div class="src">${esc(T(LAYERS[k].source, { window: n.window || '—' }))}</div></div>`;
  }
  // ── Businesses by hexagon (businesses_hex.py, decision 136, E7): the counts of one hexagon of 1 km² ──
  function businessPopup(p, d) {
    const n = d.notes || {}, row = (label, v) => `<div class="meta">${esc(T(label))}: <b>${esc(num(v))}</b></div>`;
    return `<div class="pop"><h4>${ic('businesses')}${esc(T('Hexagon of 1 km²'))}</h4>`
      + `<div><b>${esc(T('{n} businesses', { n: num(p.b) }))}</b></div>`
      + row('Food and drink', p.f) + row('Shops', p.s) + row('Services', p.sv) + row('Health care', p.hc) + row('Lodging', p.lo)
      + `<div class="src">${esc(T(LAYERS.businesses.source, { release: n.release || '—' }))}</div></div>`;
  }
  // ── Home loans by census tract (hmda_tracts.py, decision 136, H8): a tract's loans of the three years, its rates and Puerto Rico's beside them ──
  function loansPopup(p, d) {
    const n = d.notes || {}, isl = n.island || {}, ms = LAYERS.tractloans.area.measures;
    const val = (m, v) => v == null ? '—' : tractVal(m, v) + (m.prop === 'dn' ? '%' : '');
    return `<div class="pop"><h4>${ic('tractloans')}${esc(T('Census tract {t}', { t: tractName(p.g) }))}</h4><div class="meta">${esc(p.m)}</div>`
      + `<div><b>${esc(p.n == null ? T('Fewer than 10 home loans made in {years}', { years: n.years || '—' }) : p.np == null ? T('{n} home loans made in {years}', { n: num(p.n), years: n.years || '—' }) : T('{n} home loans made in {years}, {b} of them to buy a home', { n: num(p.n), years: n.years || '—', b: num(p.np) }))}</b></div>`
      + ms.map(m => `<div class="meta">${esc(T(m.title))}: <b>${esc(val(m, p[m.prop]))}</b> · ${esc(T('Puerto Rico {v}', { v: val(m, isl[m.prop]) }))}</div>`).join('')
      + (p.n == null || p.np == null || p.dn == null ? `<div class="meta">${esc(T('Nothing is shown under 10 loans made or 10 decided applications: the figures could describe a few borrowers.'))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.tractloans.source, { years: n.years || '—', window: n.households_window || '—' }))}</div></div>`;
  }
  const tractName = (g) => { const c = String(g).slice(5); return String(+c.slice(0, 4)) + (c.slice(4) !== '00' ? '.' + c.slice(4) : ''); };   // 72001956300 -> 9563; 72127001302 -> 13.02
  function hexPopup(p, d) {   // one hexagon of the grid: every measure it holds; a count per hexagon is a count per km²
    const row = (label, v, d1) => `<div class="meta">${esc(T(label))}: <b>${v == null ? '—' : esc(num(v, d1 || 0))}</b></div>`;
    return `<div class="pop"><h4>${esc(T('Hexagon of 1 km²'))}</h4>` + row('Residents (2020 Census)', p.p) + row('Housing units (2020 Census)', p.h) + row('Buildings', p.b)
      + row('Land under buildings (%)', p.bf, 1) + row('Residents in FEMA\'s 1% flood area (%)', p.pf, 1)
      + row('Surface temperature, summer mornings (Landsat, °C, median)', p.t, 1) + row('Greenness, summer (NDVI, Sentinel-2, median)', p.g, 2) + row('Slope of the land (%, mean)', p.s, 1)
      + `<div class="src">${esc(T(LAYERS.hexgrid.source, { release: (d.notes || {}).buildings_release || '—', summers: ((d.notes || {}).surfaces || {}).summers || '—' }))}</div></div>`;
  }
  function birdPopup(p, d) {   // one hexagon of birds_hex.geojson: its species and checklists, and the class of how many eBird locations they come from
    const n = d.notes || {}, yrs = n.years || [];
    return `<div class="pop"><h4>${ic('birds')}${esc(T('Birds in this hexagon'))}</h4>`
      + `<div><b>${esc(p.sp === 1 ? T('1 bird species reported') : T('{n} bird species reported', { n: num(p.sp) }))}</b></div>`
      + `<div class="meta">${esc(T(p.cl === 1 ? TK('in {n} eBird checklist, {a} to {b}') : TK('in {n} eBird checklists, {a} to {b}'), { n: num(p.cl), a: yrs[0] || '—', b: yrs[1] || '—' }))}</div>`
      + `<div class="meta">${esc(T('From {s} eBird locations', { s: p.sites === '10+' ? T('10 or more') : p.sites === '5-9' ? T('5 to 9') : T('3 or 4') }))}</div>`
      + `<div class="meta">${esc(T('Few checklists can mean few birdwatchers, not few birds. Listed species are not counted here.'))}</div>`
      + `<div class="meta"><a href="birds.html">${esc(T('Birds of Puerto Rico page'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.birds.source, { date: n.edition || '—', from: yrs[0] || '—', to: yrs[1] || '—' }))}</div></div>`;
  }
  function bbPopup(p, d) {
    const pct = (v) => T('{v}%', { v: num(v, 1) });
    return `<div class="pop"><h4>${ic('broadband')}${esc(T('Broadband in this hexagon'))}</h4><div class="meta">${esc(T('{n} broadband serviceable locations', { n: num(p.n) }))}</div>`
      + `<div><b>${esc(T('{v} cannot get 100/20 Mbps', { v: pct(p.below_pct) }))}</b></div>`
      + `<div class="meta">${esc(T('Unserved (below 25/3 Mbps): {v}', { v: pct(p.unserved_pct) }))}</div><div class="meta">${esc(T('Fiber available: {v}', { v: pct(p.fiber_pct) }))}</div>`
      + `<div class="meta"><a href="broadband.html">${esc(T('Broadband gaps page'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.broadband.source, { date: (d.notes || {}).as_of || '—' }))}</div></div>`;
  }
  // ── Opportunity Zones 2.0 (opportunity_zones.py): a designated census tract, rural or not, with what Treasury used to make it eligible ──
  const ozDay = (iso) => !iso ? '—' : new Date(iso + 'T12:00:00Z').toLocaleDateString(dep('text').lang() === 'es' ? 'es-PR' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
  const ozKind = (p) => T(p.c === 2 ? TK('Opportunity Zone 2.0, rural') : TK('Opportunity Zone 2.0, not rural'));
  function ozPopup(p, d) {
    const n = d.notes || {}, pct = (v) => v == null ? '—' : T('{v}%', { v: num(v, 1) });
    return `<div class="pop"><h4>${ic('oz')}${esc(ozKind(p))}</h4><div class="meta">${esc(T('Census tract {t}', { t: p.t }))} · ${esc(p.m)}</div>`
      + (p.b ? `<div class="meta">${esc(T(p.nb > 3 ? TK('Barrios: {b} and {n} more') : TK('Barrios: {b}'), { b: p.b, n: num(p.nb - 3) }))}</div>` : '')
      + `<div><b>${esc(T('{n} residents (2020 Census)', { n: num(p.p) }))}</b></div>`
      + `<div class="meta">${esc(T('Poverty rate: {v}', { v: pct(p.pv) }))}</div><div class="meta">${esc(T('Median family income: {v} of the area\'s', { v: pct(p.mr) }))}</div>`
      + `<div class="meta">${esc(T('In effect from {from} to {to}', { from: ozDay(n.starts), to: ozDay(n.ends) }))}</div>`
      + `<div class="meta"><a href="opportunity-zones.html">${esc(T('Opportunity Zones page'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.oz.source, { date: ozDay(n.designated_on), from: (n.starts || '').slice(0, 4), to: (n.ends || '').slice(0, 4) }))} · ${esc(T('American Community Survey {y}', { y: n.acs || '—' }))}</div></div>`;
  }
  // ── Critical habitat (critical_habitat.py): a USFWS final designation, one per species, with its status, the date of the rule and the municipios ──
  const HAB_STATUS = { Endangered: TK('Endangered'), Threatened: TK('Threatened') };
  const habName = (p) => (dep('text').lang() === 'es' ? p.es : p.en) || p.en || p.es || '';
  function habPopup(p, d) {
    const n = habName(p), km = (v) => num(v, v < 10 ? 2 : 1);
    return `<div class="pop"><h4>${ic('habitat')}${esc(T('Critical habitat'))}: ${n ? esc(n) + ' ' : ''}<i translate="no">${esc(n ? '(' + p.s + ')' : p.s)}</i></h4>`
      + `<div class="meta">${esc(T(LAYERS.habitat.area.labels[(p.c || 1) - 1]))} · ${esc(T(HAB_STATUS[p.st] || p.st || 'Status not stated'))}</div>`
      + `<div><b>${esc(T('{a} km², {l} km² of it on land', { a: km(p.km2), l: km(p.land_km2) }))}</b></div>`
      + (p.m ? `<div class="meta">${esc(T(p.nm > 4 ? TK('Municipios: {m} and {n} more') : TK('Municipios: {m}'), { m: p.m, n: num(p.nm - 4) }))}</div>` : '')
      + (p.pub ? `<div class="meta">${esc(T('Designated in a rule of {date}', { date: ozDay(p.pub) }))}${p.fr ? ` <span translate="no">(${esc(p.fr.split(' ')[0].replace('FR', ' FR '))})</span>` : ''}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.habitat.source, { date: ozDay(d.vintage) }))}</div></div>`;
  }
  // ── Subbarrios (subbarrios.py): a Census subbarrio with its barrio, municipio, 2020 residents and housing units, land and density ──
  function subPopup(p, d) {
    return `<div class="pop"><h4>${ic('subbarrios')}${esc(T('Subbarrio {n}', { n: p.n }))}</h4><div class="meta">${esc(p.b === p.m ? T('Barrio-pueblo of {m}', { m: p.m }) : T('Barrio {b}', { b: p.b }))} · ${esc(p.m)}</div>`
      + `<div><b>${esc(T('{n} residents (2020 Census)', { n: num(p.p) }))}</b></div>`
      + `<div class="meta">${esc(T('{n} housing units', { n: num(p.h) }))} · ${esc(T('{a} km² of land', { a: num(p.a, 2) }))}</div>`
      + `<div class="meta">${esc(T('{d} residents per km² of land', { d: num(p.d) }))}</div>`
      + `<div class="src">${esc(T(LAYERS.subbarrios.source, { date: ozDay((d.notes || {}).read) }))}</div></div>`;
  }
  // ── Dams (dams.py): a dam of the National Inventory of Dams with its condition, hazard potential, size, purposes and kind of owner ──
  const DAM_HZ = { High: TK('High hazard potential'), Significant: TK('Significant hazard potential'), Low: TK('Low hazard potential'), Undetermined: TK('Hazard potential undetermined') };
  const DAM_OWNER = { 'Public Utility': TK('Public utility'), State: TK('Government of Puerto Rico'), 'Local Government': TK('Municipal government'), Federal: TK('Federal government'), Private: TK('Private') };
  const DAM_USE = { Hydroelectric: TK('Hydroelectric'), Irrigation: TK('Irrigation'), 'Water Supply': TK('Water supply'), 'Flood Risk Reduction': TK('Flood risk reduction'), Recreation: TK('Recreational use'), 'Fish and Wildlife Pond': TK('Fish and wildlife'), Other: TK('Other purpose') };
  function damPopup(p, d) {
    const s = LAYERS.dams.sized, uses = String(p.purposes || p.purpose || '').split(';').filter(Boolean).map(u => T(DAM_USE[u] || u)).join(', ');
    return `<div class="pop"><h4>${ic('dams')}${esc(p.name)}</h4><div class="meta">${esc(T('Dam'))} · ${esc(p.municipio)}${p.river ? ' · ' + esc(p.river) : ''}</div>`
      + `<div><b data-gloss="condition-assessment-dam">${esc(T(s.labels[p.c] || s.labels.N))}</b>${p.cd ? ` <span class="meta">(${esc(T('assessed {date}', { date: ozDay(p.cd) }))})</span>` : ''}</div>`
      + `<div class="meta">${esc(T(DAM_HZ[p.hz] || DAM_HZ.Undetermined))}${p.eap === 'Yes' ? ' · ' + esc(T('Emergency Action Plan')) : p.eap === 'No' ? ' · ' + esc(T('No Emergency Action Plan')) : ''}</div>`
      + `<div class="meta">${esc(T('{h} feet high, {s} acre-feet of storage', { h: num(p.h), s: num(p.s) }))}${p.year ? ' · ' + esc(T('completed {y}', { y: p.year })) : ''}</div>`
      + (uses ? `<div class="meta">${esc(T('Purposes: {u}', { u: uses }))}</div>` : '')
      + (p.owner ? `<div class="meta">${esc(T('Owner: {o}', { o: T(DAM_OWNER[p.owner] || p.owner) }))}</div>` : '')
      + (p.insp ? `<div class="meta">${esc(T('Last inspection: {date}', { date: ozDay(p.insp) }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.dams.source, { date: ozDay(d.vintage) }))} · <span translate="no">${esc(p.nid)}</span></div></div>`;
  }
  // ── Tide gauges (tide_gauges.py), antenna towers (antenna_towers.py), wind turbines (wind_turbines.py) ──
  // Beach water (beach_water.py): the date of the last sample comes first, and the pop-up says it is not a notice, and gives the count of each year since 2020. A count that is missing is left out, never shown as 0
  // DRNA's notices (beach_notices.py, docs/beach-notices.md), newest first. The pop-up says whether the newest notice names this point, and how old that notice is.
  // A point the notice does not name is never called safe: the notice does not say which beaches were sampled. A row the build marked as different from the sampling
  // point (no wqp) is not attached to a point. After BEACH_OLD days the notice is called old, because DRNA posts about one a week
  const BEACH_NOTICES = 'https://www.drna.pr.gov/cat/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/', BEACH_OLD = 14;
  const prToday = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/Puerto_Rico' });
  function beachNotice(p, N, today) {
    const list = N && N.notices || [], top = list[0];
    if (!top || !top.posted) return null;
    const named = (x) => (x.beaches || []).some(b => b.wqp && b.wqp === p.wqp), is = named(top), times = list.filter(named).length;
    const age = Math.round((Date.parse((today || prToday()) + 'T12:00:00Z') - Date.parse(top.posted + 'T12:00:00Z')) / 864e5), old = !(age <= BEACH_OLD);
    const days = (top.sampled || []).map(ozDay).join(', '), all = top.finding === 'all_suitable';   // DRNA's notice that no beach of the program was above the value on the days sampled
    const html = `<div class="beach-notice">${all
      ? `<b>${esc(T('DRNA notice of {d}: the beaches of the program were suitable for bathers', { d: ozDay(top.posted) }))}</b>${days ? ' · ' + esc(T('samples of {d}', { d: days })) : ''}<div class="meta">${esc(T('That is DRNA\'s statement about the days sampled. The water can change after a sample.'))}</div>`
      : is
      ? `<b>${esc(T('DRNA notice of {d}: not suitable for bathers', { d: ozDay(top.posted) }))}</b>${days ? ' · ' + esc(T('samples of {d}', { d: days })) : ''}`
      : esc(T('DRNA\'s notice of {d} does not name this beach. That does not show the water is safe: the notice does not say which beaches were sampled.', { d: ozDay(top.posted) }))}</div>`
      + (old ? `<div class="meta"><b>${esc(T('That notice is {n} days old. Look for a newer one on DRNA\'s page.', { n: num(age) }))}</b></div>` : '')
      + `<div class="meta">${esc(T('Named in {k} of the last {n} notices, since {f}.', { k: num(times), n: num(list.length), f: ozDay(list[list.length - 1].posted) }))} <a href="${esc(N.page || BEACH_NOTICES)}" target="_blank" rel="noopener">${esc(T('Current notices (DRNA)'))}</a></div>`
      + `<div class="meta">${esc(T('The counts above are a record of past samples.'))}</div>`;
    return { is, all, old, age, times, html };
  }
  function beachPopup(p, d) {
    const n = d.notes || {}, v = n.action_value || 70;
    const nt = beachNotice(p, d.notices, d.today);
    const yrs = (p.by_year || []).filter(y => y && y.results != null && y.above != null);   // each year since 2020 with a sample at this point; a year with none is not listed, and is not 0
    return `<div class="pop"><h4>${ic('beachwater')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T('Beach water sampling point'))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T('Last sample: {d}', { d: ozDay(p.last) }))}</b>${p.last_value != null ? ' · ' + esc(T('{n} colonies per 100 mL', { n: num(p.last_value) })) : ''}</div>`
      + (p.results != null && p.above != null ? `<div>${esc(T('{a} of {n} samples from {f} to {l} were above {v} colonies per 100 mL', { a: num(p.above), n: num(p.results), f: ozDay(p.first), l: ozDay(p.last), v: num(v) }))}</div>` : '')
      + (p.highest != null ? `<div class="meta">${esc(T('Highest result: {n} colonies per 100 mL', { n: num(p.highest) }))}</div>` : '')
      + (yrs.length ? `<div class="meta">${esc(T('Samples above {v}, by year', { v: num(v) }))}: ${yrs.map(y => esc(T('{y}: {a} of {n}', { y: y.year, a: num(y.above), n: num(y.results) }))).join(' · ')}. ${esc(T('A year with fewer samples was sampled less. Fewer results above the value in that year do not show that the water was cleaner.'))}</div>` : '')
      + (nt ? nt.html : `<div class="meta">${esc(T('A record of past samples, not a notice about the water today.'))} <a href="${BEACH_NOTICES}" target="_blank" rel="noopener">${esc(T('Current notices (DRNA)'))}</a></div>`)
      + `<div class="src">${esc(T(LAYERS.beachwater.source, { date: ozDay(d.vintage) }))} · <span translate="no">${esc(p.wqp)}</span></div></div>`;
  }
  // Outdoor spots (outdoor_spots.py): what the site says first, then what the observatory's layers say about the point, then the warning. A cross-check that found nothing is not shown.
  const OUT_LEVEL = { easy: TK('Easy, by the site\'s rating'), moderate: TK('Moderate, by the site\'s rating'), challenging: TK('Challenging, by the site\'s rating'), unrated: TK('Not yet scouted: a pin from a shared map, with no trip report') };
  const OUT_OSM = { waterfall: TK('a waterfall'), cave_entrance: TK('a cave entrance'), swimming_area: TK('a swimming area'), bathing_place: TK('a bathing place'), archaeological_site: TK('an archaeological site'), trailhead: TK('a trailhead'), named: TK('a named feature') };
  function outPhoto(p) {   // a photo a person matched to the place by the photo's own text (outdoor_src/photos.json): never by closeness alone
    if (!p.photo) return '';
    const lic = p.photo_lic_url ? `<a href="${esc(p.photo_lic_url)}" target="_blank" rel="noopener license" translate="no">${esc(p.photo_lic)}</a>` : esc(T('public domain'));
    return `<a href="${esc(p.photo_page)}" target="_blank" rel="noopener"><img class="pop-photo" src="${esc(p.photo)}" alt="${esc(T('Photo of {name}', { name: p.name }))}" loading="lazy" referrerpolicy="no-referrer" width="${+p.photo_w || 500}" height="${+p.photo_h || 333}" style="display:block;max-width:100%;height:auto;border-radius:4px;margin:4px 0"></a>`
      + `<div class="meta">${esc(T('Photo:'))} <span translate="no">“${esc(p.photo_title)}”, ${esc(p.photo_by)}</span>, ${lic}, <a href="${esc(p.photo_page)}" target="_blank" rel="noopener" translate="no">Wikimedia Commons</a>. ${esc(T('It shows the place on another day, not how it is today.'))}</div>`;
  }
  const TRAIL_CLASS = { 1: TK('class 1, minimally developed'), 2: TK('class 2, moderately developed'), 3: TK('class 3, developed'), 4: TK('class 4, highly developed'), 5: TK('class 5, fully developed') };
  function trailPopup(p, d) {
    const fs = p.s === 1, n = d.notes || {};
    return `<div class="pop"><h4>${ic('trails')}<span translate="no">${esc(p.name)}</span></h4><div class="meta">${esc(T(LAYERS.trails.line.labels[p.s]))} · ${esc(p.municipio)}</div>`
      + outPhoto(p)
      + (fs ? `<div>${esc(T('{mi} miles ({km} km), by the Forest Service\'s figure', { mi: num(p.mi, 2), km: num(p.km, 1) }))}</div>` : `<div>${esc(T('{km} km as mapped, worked out from the line', { km: num(p.km, 1) }))}</div>`)
      + (fs && p.no ? `<div class="meta">${esc(T('Forest Service trail number {no}', { no: p.no }))}${TRAIL_CLASS[p.cls] ? ' · ' + esc(T(TRAIL_CLASS[p.cls])) : ''}</div>` : '')
      + (p.surface ? `<div class="meta">${esc(T('Surface, in the source\'s words:'))} <span translate="no">${esc(p.surface)}</span></div>` : '')
      + (fs && p.grade ? `<div class="meta">${esc(T('Typical grade: {g}', { g: p.grade }))}</div>` : '')
      + (!fs && p.sac_scale ? `<div class="meta">${esc(T('Difficulty tag in OpenStreetMap:'))} <span translate="no">${esc(p.sac_scale)}</span></div>` : '')
      + (!fs && p.operator ? `<div class="meta">${esc(T('Operator named in OpenStreetMap:'))} <span translate="no">${esc(p.operator)}</span></div>` : '')
      + (fs && p.osm ? `<div class="meta">${esc(T('Also mapped in OpenStreetMap as'))} <span translate="no">${esc(p.osm_name)}</span></div>` : '')
      + `<div class="meta">${esc(T('A line does not show that a trail is open, maintained, legal to enter or safe.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.trails.source, { date: ozDay(n.read || d.vintage) }))}${fs ? '' : ` · <a href="https://www.openstreetmap.org/${encodeURI(p.id)}" target="_blank" rel="noopener" translate="no">OpenStreetMap</a>`}</div></div>`;
  }
  function outdoorPopup(p, d) {
    const s = LAYERS.outdoor.sized, n = d.notes || {};
    return `<div class="pop"><h4>${ic('outdoor')}<span translate="no">${esc(p.name)}</span></h4><div class="meta">${esc(T(s.labels[p.kind] || s.labels.other))} · ${esc(p.municipio)}</div>`
      + outPhoto(p)
      + `<div>${esc(T(OUT_LEVEL[p.level] || OUT_LEVEL.unrated))}</div>`
      + ((p.tags || []).length ? `<div class="meta">${esc(T('The site\'s tags (in English):'))} <span translate="no">${esc(p.tags.join(', '))}</span></div>` : '')
      + (p.water_pin ? `<div class="meta">${esc(T('The pin marks the water, not the parking.'))}</div>` : '')
      + (p.prot ? `<div>${esc(T('Inside a protected area:'))} <span translate="no">${esc(p.prot)}</span></div>` : '')
      + (p.flood_zone ? `<div>${esc(T('Inside a FEMA special flood hazard area (zone {z}).', { z: p.flood_zone }))}</div>` : '')
      + (p.gauge ? `<div class="meta">${esc(T('Nearest USGS river gauge, {km} km away in a straight line (it may be on another river):', { km: num(p.gauge_km, 1) }))} <a href="${USGS_SITE}${encodeURIComponent(p.gauge)}/" target="_blank" rel="noopener" translate="no">${esc(p.gauge_name)}</a></div>` : '')
      + (p.osm ? `<div class="meta">${esc(T('OpenStreetMap has {what} {m} m away', { what: T(OUT_OSM[p.osm_kind] || OUT_OSM.named), m: num(p.osm_m) }))}${p.osm_name ? `: <span translate="no">${esc(p.osm_name)}</span>` : ''}</div>` : '')
      + (p.gnis ? `<div class="meta">${esc(T('The federal list of place names has a feature {m} m away:', { m: num(p.gnis_m) }))} <span translate="no">${esc(p.gnis_name)}</span></div>` : '')
      + (p.trail ? `<div class="meta">${esc(T(p.trail_src === 1 ? 'Nearest mapped trail, {m} m from the pin (Forest Service, {km} km long):' : 'Nearest mapped trail, {m} m from the pin (OpenStreetMap, {km} km long):', { m: num(p.trail_m), km: num(p.trail_km, 1) }))} <span translate="no">${esc(p.trail)}</span></div>` : '')
      + `<div><b>${esc(T('Rivers rise fast after rain. Stay out of the water when it turns brown or starts rising, even if the sky above you is clear.'))}</b></div>`
      + `<div class="meta">${esc(T('A pin is a website\'s report. It does not show that a place is open, legal to enter or safe.'))}</div>`
      + `<div class="meta"><a href="https://www.google.com/maps/search/?api=1&amp;query=${+p.lat},${+p.lon}" target="_blank" rel="noopener">${esc(T('See this point on Google Maps'))}</a> ${esc(T('(its photos are other people\'s and are not checked by the Observatory)'))}</div>`
      + `<div class="src">${esc(T(LAYERS.outdoor.source, { date: ozDay(n.read || d.vintage) }))} · <a href="https://hikepr.com/" target="_blank" rel="noopener" translate="no">hikepr.com</a></div></div>`;
  }
  function tidePopup(p, d) {
    const s = LAYERS.tides.sized, url = 'https://tidesandcurrents.noaa.gov/stationhome.html?id=' + encodeURIComponent(p.id);
    return `<div class="pop"><h4>${ic('tides')}${esc(p.name)}</h4><div class="meta">${esc(T('Tide gauge'))} · ${esc(p.municipio)}</div>`
      + `<div>${esc(T(s.labels[p.k] || s.labels.W))}</div>`
      + (p.est ? `<div class="meta">${esc(T('Established {y}', { y: p.est }))}</div>` : '')
      + `<div><a href="${url}" target="_blank" rel="noopener">${esc(T('Water level now and tide predictions (NOAA)'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.tides.source, { date: ozDay(d.vintage) }))} · <span translate="no">${esc(p.id)}</span></div></div>`;
  }
  const POL = { 'PM2.5': TK('fine particles (PM2.5)'), PM10: TK('coarse particles (PM10)'), SO2: TK('sulfur dioxide (SO2)'), O3: TK('ozone'), CO: TK('carbon monoxide'), NO2: TK('nitrogen dioxide'), Pb: TK('lead') };
  function airPopup(p, d) {
    const url = 'https://www.airnow.gov/state/?name=puerto-rico';
    return `<div class="pop"><h4>${ic('air')}${esc(T('Air quality monitor'))}</h4><div class="meta">${esc(p.municipio)} · ${esc(T('reported in {y}', { y: p.last }))}</div>`
      + `<div>${esc(T('Measures: {list}', { list: (p.pol || []).map(x => T(POL[x] || x)).join(', ') }))}</div>`
      + (p.pm25 != null ? `<div><b>${esc(T('PM2.5: {v} µg/m³ yearly mean in {y}', { v: num(p.pm25, 1), y: p.pm25y }))}</b>${p.pm25ok ? '' : ' <span class="meta">' + esc(T('(incomplete year)')) + '</span>'}</div><div class="meta">${esc(T('EPA\'s yearly standard is 9.0 µg/m³.'))}</div>` : '')
      + (p.so2 != null ? `<div><b>${esc(T('SO2: {v} ppb on the high hours of {y}', { v: num(p.so2, 1), y: p.so2y }))}</b>${p.so2ok ? '' : ' <span class="meta">' + esc(T('(incomplete year)')) + '</span>'}</div><div class="meta">${esc(T('The 99th percentile of each day\'s highest hour; EPA\'s one-hour standard is 75 ppb.'))}</div>` : '')
      + (p.days ? `<div>${esc(T('{m} in {y}: {d} days with an AQI, {g} good, {o} moderate, {u} unhealthy for sensitive groups or worse.', { m: p.municipio, y: p.aqiy, d: num(p.days), g: num(p.good), o: num(p.mod), u: num(p.usg) }))}</div>` : '')
      + `<div><a href="${url}" target="_blank" rel="noopener">${esc(T('Air quality today (AirNow)'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.air.source, { date: (d.notes || {}).years ? d.notes.years[1] : d.vintage }))} · <span translate="no">${esc(p.id)}</span></div></div>`;
  }
  function towerPopup(p, d) {
    const s = LAYERS.towers.sized;
    return `<div class="pop"><h4>${ic('towers')}${esc(T(s.labels[p.type] || s.labels.other))}</h4><div class="meta">${esc(T('Antenna structure'))} · ${esc(p.municipio)}</div>`
      + (p.h != null ? `<div><b>${esc(T('{h} m above the ground', { h: num(p.h, 1) }))}</b></div>` : '')
      + (p.elev != null ? `<div class="meta">${esc(T('Ground elevation {e} m', { e: num(p.elev, 1) }))}</div>` : '')
      + (p.built ? `<div class="meta">${esc(T('Built {y}', { y: p.built }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.towers.source, { date: ozDay(d.vintage) }))} · <span translate="no">${esc(T('Registration {n}', { n: p.reg }))}</span></div></div>`;
  }
  const LOC_SURE = { 1: TK('location not confirmed on an image'), 2: TK('location partly confirmed on an image'), 3: TK('location confirmed on an image') };
  function ntmStopPopup(p, d) {
    return `<div class="pop"><h4>${ic('ntmstops')}${esc(p.name || T('Bus stop'))}</h4><div class="meta">${esc(T('Bus stop of the municipal service of {op}', { op: p.op }))} · ${esc(p.municipio)}</div>`
      + (p.wc === 1 ? `<div class="meta">${esc(T('Wheelchair boarding possible (as the feed says)'))}</div>` : p.wc === 2 ? `<div class="meta">${esc(T('No wheelchair boarding (as the feed says)'))}</div>` : '')
      + `<div class="meta">${esc(T('No timetable: the service may not run every day, or at all.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.ntmstops.source, { date: ozDay(d.vintage) }))}</div></div>`;
  }
  function turbinePopup(p, d) {
    const size = [p.hh != null ? T('hub {h} m', { h: num(p.hh) }) : '', p.rd != null ? T('rotor {r} m', { r: num(p.rd) }) : ''].filter(Boolean).join(' · ');
    return `<div class="pop"><h4>${ic('turbines')}${esc(p.project || T('Wind turbine'))}</h4><div class="meta">${esc(T('Wind turbine'))} · ${esc(p.municipio)}</div>`
      + (p.kw ? `<div><b>${esc(T('{k} kW', { k: num(p.kw) }))}</b>${p.maker ? ' · ' + esc(p.maker) + (p.model ? ' ' + esc(p.model) : '') : ''}</div>` : '')
      + (size ? `<div class="meta">${esc(size)}</div>` : '')
      + (p.project && p.ptn ? `<div class="meta">${esc(T('Project: {n} turbines, {m} MW', { n: num(p.ptn), m: num(p.pmw, 1) }))}${p.year ? ' · ' + esc(T('online {y}', { y: p.year })) : ''}</div>` : '')
      + (p.retro ? `<div class="meta">${esc(T('Repowered {y}', { y: p.retro_yr || '' }))}</div>` : '')
      + (LOC_SURE[p.loc] ? `<div class="meta">${esc(T(LOC_SURE[p.loc]))}${p.img ? ' (' + esc(ozDay(p.img)) + ')' : ''}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.turbines.source, { date: ozDay(d.vintage) }))}</div></div>`;
  }
  // ── Power plants (power_plants.py): circle area in proportion to capacity, color by main technology; owners are never in the file ──
  const plantMw = (p) => p.mw || p.bat_mw || Object.values(p.plan || {}).reduce((a, b) => a + b, 0);   // a battery-only plant by its batteries, a planned one by what is planned
  // a sized layer's circle: the radius from the number (a plant's MW as plantMw counts it) or one radius (r), the color from the category; planned: drawn hollow (s.hollow)
  /** The measure the points are colored by (sized.measures[sized.pick]: the public schools), and the class of a value in it: -1 when the point has none. */
  const sizedSpec = (k) => { const s = LAYERS[k].sized; return s && s.measures ? tint(k, measureOf(s)) : null; };
  const sizedClass = (m, v) => v == null || !isFinite(+v) ? -1 : m.breaks.filter(b => +v >= b).length;
  const NO_VALUE = '#9e9e9e';
  function sizedStyle(k, p) { const s = LAYERS[k].sized, h = s.hollow, m = sizedSpec(k); if (m) return { r: s.r, color: m.colors[sizedClass(m, p[m.prop])] || NO_VALUE, planned: false }; return { r: s.rOf ? s.rOf(p) : s.r || Math.max(s.min, s.k * Math.sqrt(k === 'plants' ? plantMw(p) : Math.max(0, +p[s.prop] || 0))), color: s.colors[p[s.cat]] || s.colors[s.dflt] || '#9e9e9e', planned: !!h && (p[h.prop] === h.value || (h.also || []).includes(p[h.prop])) }; }
  const techName = (c) => T(LAYERS.plants.sized.labels[c] || c);
  const monthYear = (ym) => !ym ? '—' : new Date(ym + '-15T12:00:00Z').toLocaleDateString(dep('text').lang() === 'es' ? 'es-PR' : 'en-US', { year: 'numeric', month: 'long', timeZone: 'UTC' });
  const EIA_PLANT = 'https://www.eia.gov/electricity/data/browser/#/plant/';
  function plantPopup(p0, d) {
    const p = (d.features.find(f => f.properties.eia === p0.eia && f.properties.name === p0.name) || {}).properties || p0;   // the file's own feature: MapLibre hands the 3D click its nested values (by, plan) as text
    const s = LAYERS.plants.sized, mw = (v) => num(v, 1), dot = (c) => `<i style="display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;background:${s.colors[c] || '#9e9e9e'};border:1px solid #424242"></i>`;
    const by = Object.entries(p.by || {}).map(([c, v]) => `<div class="meta">${dot(c)}${esc(c === 'battery' ? T('{t}: {v} MW, {e} MWh', { t: techName(c), v: mw(v), e: mw(p.bat_mwh || 0) }) : T('{t}: {v} MW', { t: techName(c), v: mw(v) }))}</div>`).join('');
    const plan = Object.entries(p.plan || {}).map(([c, v]) => T('{t}: {v} MW', { t: techName(c), v: mw(v) })).join('; ');
    const yrs = p.y0 == null ? '' : p.units === 1 ? T('1 generator, in service since {y}', { y: p.y0 }) : p.y0 === p.y1 ? T('{n} generators, in service since {y}', { n: num(p.units), y: p.y0 }) : T('{n} generators, entered service from {a} to {b}', { n: num(p.units), a: p.y0, b: p.y1 });
    return `<div class="pop"><h4>${ic('plants')}${esc(p.name)}</h4><div class="meta">${esc(T(p.status === 'planned' ? TK('Planned power plant') : p.status === 'built' ? TK('Power plant not yet in commercial operation') : TK('Power plant')))} · ${esc(p.municipio)}</div>`
      + (p.stage ? `<div class="meta"><b>${esc(T(p.stage === 'connected' ? TK('Connected to the grid; commercial operation not yet declared ({when})') : TK('Construction complete; not yet connected to the grid ({when})'), { when: monthYear(p.as_of) }))}</b></div>` : '')
      + (p.mw ? `<div><b>${esc(T('{v} MW of generating capacity (nameplate)', { v: mw(p.mw) }))}</b></div>` : '')
      + by
      + (p.sb ? `<div class="meta">${esc(T('On standby: {v} MW', { v: mw(p.sb) }))}</div>` : '') + (p.out ? `<div class="meta">${esc(T('Out of service: {v} MW', { v: mw(p.out) }))}</div>` : '')
      + (yrs ? `<div class="meta">${esc(yrs)}</div>` : '')
      + (p.gen != null ? `<div>${esc(T('Generated {g} GWh in {y} (EIA-923)', { g: num(p.gen, 1), y: p.gen_y }))}${p.cf != null ? '<div class="meta">' + esc(T('{c}% of what its capacity would give running all year (capacity factor)', { c: num(p.cf, 1) })) + '</div>' : ''}</div>` : '')
      + (plan ? `<div class="meta"><b>${esc(T('Planned or under construction: {list}', { list: plan }))}</b>${p.plan_ym ? ' ' + esc(T('(expected {when})', { when: monthYear(p.plan_ym) })) : ''}</div>` : '')
      + (p.eia ? `<div class="meta">${esc(T('EIA plant'))} <a href="${EIA_PLANT}${encodeURIComponent(p.eia)}" target="_blank" rel="noopener" translate="no">${esc(p.eia)}</a></div>`
        + `<div class="src">${esc(T(LAYERS.plants.source, { date: monthYear(d.vintage) }))}</div></div>`
        : `<div class="src">${esc(T('Not yet in EIA\'s inventory. Source:'))} <a href="${esc(p.url)}" target="_blank" rel="noopener" translate="no">${esc(p.src)}</a>. ${esc(T('Place: the plant\'s outline in OpenStreetMap'))} (ODbL).</div></div>`);
  }
  /** The 2D map's hover text of a feature that has no name (an area of an area layer, a stretch of road) or of a point of a sized layer; null for the others. */
  function tip(k, p) {
    if (k === 'districts') return `${T('Representative district {n}', { n: p.n })} · ${T('Senatorial district {r}', { r: ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'][p.s] || p.s })}`;
    if (k === 'plants') return `${p.name} · ${T('{v} MW', { v: num(plantMw(p), 1) })}`;
    if (k === 'bridges') return p.type === 'Tunnel' ? p.name : `${p.name} · ${T(p.o === 'K' ? STATUS.K : COND[p.c] || TK('Condition not rated'))}`;
    if (k === 'airports') return p.name;
    if (k === 'assisted') return `${p.name} · ${T(LAYERS.assisted.sized.labels[p.p])}`;
    if (k === 'colleges') return p.students != null ? `${p.name} · ${T('{n} students', { n: num(p.students) })}` : p.name;
    if (k === 'privateschools') return p.name;
    if (k === 'schoolmeasures') { const m = sizedSpec(k), v = p[m.prop]; return `${p.name} · ${T(m.title)}: ${v == null ? T(m.none) : num(v, m.prop === 'students' ? 0 : 1) + (m.prop === 'change' ? '%' : '')}`; }
    if (k === 'closedschools') return `${p.name} · ${T('last open {y}', { y: schoolYear(p.last) })}`;
    if (k === 'dams') return `${p.name} · ${T(LAYERS.dams.sized.labels[p.c] || LAYERS.dams.sized.labels.N)}`;
    if (k === 'beachwater') return p.name;
    if (k === 'outdoor' || k === 'trails') return p.photo ? T('{name} (with photo)', { name: p.name }) : p.name;
    if (k === 'tides') return p.name;
    if (k === 'air') return `${p.municipio} · ${T(LAYERS.air.sized.labels[p.c] || LAYERS.air.sized.labels.other)}`;
    if (k === 'towers') return `${T(LAYERS.towers.sized.labels[p.type] || LAYERS.towers.sized.labels.other)}${p.h != null ? ' · ' + T('{h} m', { h: num(p.h, 1) }) : ''}`;
    if (k === 'ntmstops') return `${p.name || T('Bus stop')} · ${p.op}`;
    if (k === 'turbines') return `${p.project || T('Wind turbine')}${p.kw ? ' · ' + T('{k} kW', { k: num(p.kw) }) : ''}`;
    if (k === 'quakes') return T('Magnitude {m}, {date}', { m: num(p.m, 1), date: String(p.t).slice(0, 10) });
    if (k === 'shaking') return p.c >= 9 ? T('Intensity IX or more') : T('Intensity {r}', { r: ROMAN[p.c] || p.c });
    if (k === 'evcharge') return `${p.name} · ${T(p.ports === 1 ? TK('{n} port') : TK('{n} ports'), { n: num(p.ports) })}`;
    if (k === 'powerlines') return T(p.cable ? '{kv} kV cable (underground or submarine)' : '{kv} kV transmission line', { kv: p.kv });
    if (k === 'traffic') return T('{r}: {n} vehicles a day', { r: p.r, n: num(p.a) });
    if (k === 'commute') return T('About {n} workers on their way to work', { n: num(p.v) });
    if (!LAYERS[k].area) return null;
    if (k === 'oz') return `${ozKind(p)} · ${T('Census tract {t}', { t: p.t })}, ${p.m}`;
    if (k === 'crece') { const a = areaSpec(k); return `${p.m} · ${T(a.title)}: ${p[a.prop] == null ? '—' : num(p[a.prop], 1) + '%'}`; }
    if (k === 'munimoney') { const a = areaSpec(k); return `${p.m} · ${T(a.title)}: $${num(p[a.prop], 0)}`; }
    if (k === 'femahomes') { const a = areaSpec(k), v = p[a.prop]; return `${T('ZIP code {z}', { z: p.z })}${p.city ? ', ' + p.city : ''} · ${T(a.title)}: ${p[a.prop + '_s'] ? T('fewer than 10 homes; not shown') : v == null ? '—' : num(v, 1)}`; }
    if (k === 'qct') return `${T('Qualified Census Tract')} · ${T('Census tract {t}', { t: p.t })}, ${p.m}`;
    if (k === 'nmtctracts') return `${T(LAYERS.nmtctracts.area.labels[(p.c || 1) - 1])} · ${T('Census tract {t}', { t: p.t })}, ${p.m}`;
    if (k === 'birds') { const a = areaSpec(k); return `${T(a.title)}: ${num(p[a.prop])}`; }
    if (k === 'habitat') return `${T('Critical habitat')}: ${habName(p) || p.s}`;
    if (k === 'subbarrios') return p.b === p.m ? `${T('Subbarrio {n}', { n: p.n })} · ${T('Barrio-pueblo of {m}', { m: p.m })}` : `${T('Subbarrio {n}', { n: p.n })} · ${p.b}, ${p.m}`;
    if (k === 'businesses') { const a = areaSpec(k); return `${T(a.title)}: ${num(p[a.prop])}`; }
    if (k === 'tractloans') { const a = areaSpec(k), v = p[a.prop]; return `${T('Census tract {t}', { t: tractName(p.g) })}, ${p.m} · ${T(a.title)}: ${v == null ? '—' : tractVal(a, v) + (a.prop === 'dn' ? '%' : '')}`; }
    if (TRACT[k]) { const a = areaSpec(k), v = p[a.prop]; return `${T('Census tract {t}', { t: tractName(p.g) })}, ${p.m} · ${T(a.title)}: ${v == null ? '—' : tractVal(a, v)}`; }
    if (k === 'hexgrid' || k === 'homes') { const a = areaSpec(k), v = p[a.prop]; return `${T(a.title)}: ${v == null ? '—' : num(v, a.d != null ? a.d : a.prop === 'bf' || a.prop === 'pf' ? 1 : 0)}`; }
    return T('{v}% below 100/20 Mbps', { v: num(p[LAYERS[k].area.prop], 1) });
  }

  // name, type, municipio, the listing date of a historic place and the source line: the only fields the files keep (facilities.py, community_assets.py)
  // a simulated connection between two municipios (transit_links.py): the workers who travel between them, the road path and what is listed today
  function linkPopup(p, d) {
    const n = d.notes || {};
    return `<div class="pop"><h4>${ic('links')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))}</div>`
      + `<div><b>${esc(T('{n} workers travel between them (± {m})', { n: num(p.workers), m: num(p.moe) }))}</b></div>`
      + `<div class="meta">${esc(T('{km} km along the roads between the town centers, about {min} minutes by car without traffic', { km: num(p.km, 1), min: num(p.min) }))}</div>`
      + (p.publicos ? `<div class="meta">${esc(T(p.publicos === 1 ? TK('{n} público route on the 2020 list') : TK('{n} público routes on the 2020 list'), { n: num(p.publicos) }))}</div>` : '')
      + (p.via ? `<div class="meta">${esc(T('Timetabled routes join them with a transfer in another municipio.'))}</div>` : '')
      + (p.aadt_max ? `<div class="meta">${esc(T('The roads it follows carry {m} vehicles a day at the middle count and {x} on the busiest stretch (FHWA HPMS).', { m: num(p.aadt_med), x: num(p.aadt_max) }))}</div>` : '')
      + (p.deaths_5y != null ? `<div class="meta">${esc(T('{d} people were killed in crashes within 100 m of its roads in five years, {w} of them walking or cycling (NHTSA FARS).', { d: num(p.deaths_5y), w: num(p.walk_bike_5y) }))}</div>` : '')
      + (p.along_res != null ? `<div class="meta">${esc(T('{n} residents live within 1 km of its roads, {f} of them more than 400 m from a scheduled stop (2020 Census).', { n: num(p.along_res), f: num(p.along_far) }))}</div>` : '')
      + (p.bridges_poor ? `<div class="meta">${esc(T(p.bridges_poor === 1 ? TK('1 bridge in poor condition on its roads (FHWA).') : TK('{n} bridges in poor condition on its roads (FHWA).'), { n: num(p.bridges_poor) }))}</div>` : '')
      + (p.tt_best != null ? `<div class="meta">${esc(T('By the weekday timetables: {m} minutes from town center to town center, with transfers (fastest, leaving from 6 to 9 a.m.).', { m: num(p.tt_best) }))}</div>`
        : p.tt_why ? `<div class="meta">${esc(T(p.tt_why === 1 ? TK('No trip by the weekday timetables: a town center has no timetabled stop within 1 km.') : TK('No trip by the weekday timetables within 3 hours.')))}</div>` : '')
      + `<div class="meta">${esc(T('A simulation, not a proposed route.'))} <a href="transit-links.html">${esc(T('Connections between municipios page'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.links.source, { date: n.flows_period || d.vintage || '—' }))}</div></div>`;
  }
  function pubPopup(p, d) {
    return `<div class="pop"><h4>${ic('publicos')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))}</div>`
      + (p.code ? `<div class="meta">${esc(T('Route code: {c}', { c: p.code }))}</div>` : '') + `<div class="meta">${esc(p.municipio)}</div>`
      + `<div class="meta">${esc(T('Listed in 2020; it may no longer run.'))}</div><div class="src">${esc(T(LAYERS.publicos.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // a stretch of a main road (traffic.py): its count, the year of the count, trucks, lanes, speed limit and road class
  const FSYS = { 1: TK('Interstate'), 2: TK('Other freeway or expressway'), 3: TK('Other principal arterial'), 4: TK('Minor arterial'), 5: TK('Major collector') };
  function trafPopup(p, d) {
    return `<div class="pop"><h4>${ic('traffic')}${esc(p.r)}</h4><div class="meta">${esc(T(FSYS[p.f] || ''))}${p.o ? ' · ' + esc(T('one direction of a divided road')) : ''}</div>`
      + `<div><b>${esc(T('{n} vehicles a day', { n: num(p.a) }))}</b></div>`
      + `<div class="meta">${esc(T('Annual average daily traffic; count or estimate of {y}', { y: p.y || '—' }))}</div>`
      + (p.t != null ? `<div class="meta">${esc(T('Trucks: {v}% of vehicles', { v: num(p.t, 1) }))}</div>` : '')
      + `<div class="meta">${esc(T(p.l === 1 ? TK('{n} through lane') : TK('{n} through lanes'), { n: num(p.l) }))}${p.s ? ' · ' + esc(T('speed limit {mph} mph ({kmh} km/h)', { mph: num(p.s), kmh: num(Math.round(p.s * 1.609344)) })) : ''}</div>`
      + `<div class="src">${esc(T(LAYERS.traffic.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // a stretch of road with commuters (commute_roads.py): the workers on it and the range of the two models
  function commutePopup(p, d) {
    return `<div class="pop"><h4>${ic('commute')}${esc(T('About {n} workers', { n: num(p.v) }))}</h4>`
      + `<div class="meta">${esc(T('on their way to work on a weekday, both directions (estimate)'))}</div>`
      + (p.lo !== p.hi ? `<div class="meta">${esc(T('Range: {lo} to {hi}', { lo: num(p.lo), hi: num(p.hi) }))}</div>` : '')
      + `<div class="meta">${esc(T('People, not cars; trips to work only.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.commute.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // ── The federal transportation inventories (transport_inventories.py): bridges and tunnels, airports, ferry routes, EV charging ──
  const COND = { P: TK('Poor condition'), F: TK('Fair condition'), G: TK('Good condition') };
  const STATUS = { K: TK('Closed'), P: TK('Posted for load: a weight limit applies'), B: TK('Should be posted for load'), E: TK('Open with temporary support'), D: TK('Open with temporary support') };
  const OWNERS = { state: TK('the state highway agency'), toll: TK('the toll highway authority'), municipal: TK('the municipio'), federal: TK('a federal agency'), other: TK('another public or private owner') };
  const OWNED = { public: TK('publicly owned'), private: TK('privately owned'), military: TK('military'), other: TK('other owner') };
  function bridgePopup(p, d) {
    const n = d.notes || {}, tun = p.type === 'Tunnel';
    return `<div class="pop"><h4>${ic('bridges')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + (p.x ? `<div class="meta">${esc(T(tun ? TK('Carries {x}') : TK('Over {x}'), { x: p.x }))}</div>` : '')
      + (tun ? '' : `<div><b>${esc(T(COND[p.c] || TK('Condition not rated')))}</b>${p.lr != null ? ' ' + esc(T('(lowest rating {r} of 9)', { r: p.lr })) : ''}</div>`)
      + (STATUS[p.o] ? `<div class="meta"><b>${esc(T(STATUS[p.o]))}</b></div>` : '')
      + (p.s ? `<div class="meta"><b>${esc(T('Scour critical: a flood could undermine its foundations'))}</b></div>` : '')
      + (p.y ? `<div class="meta">${esc(p.yr ? T('Built {y}, rebuilt {r}', { y: p.y, r: p.yr }) : T('Built {y}', { y: p.y }))}</div>` : '')
      + (p.a != null ? `<div class="meta">${esc(T('{n} vehicles a day (count of {y})', { n: num(p.a), y: p.ay || '—' }))}${p.t ? ' · ' + esc(T('Trucks: {v}% of vehicles', { v: num(p.t) })) : ''}</div>` : '')
      + (p.l ? `<div class="meta">${esc(T('{m} m long', { m: num(p.l, tun ? 0 : 1) }))}${p.d ? ' · ' + esc(T('detour if closed: {km} km', { km: num(p.d) })) : ''}</div>` : '')
      + (p.i ? `<div class="meta">${esc(T('Last inspection: {when}', { when: monthYear(p.i) }))}</div>` : '')
      + (p.w ? `<div class="meta">${esc(T('Owner: {o}', { o: T(OWNERS[p.w]) }))}</div>` : '')
      + (p.sn ? `<div class="meta">${esc(T(tun ? TK('Tunnel number {n}') : TK('Structure number {n}'), { n: p.sn }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.bridges.source, { date: n.nbi_year || d.vintage || '—' }))}</div></div>`;
  }
  const HZ_WORDS = { f: TK('FEMA\'s 1% flood area'), s: TK('NOAA\'s 3 ft sea level rise area'), l: TK('land the USGS rates highly susceptible to landslides') };
  // the hazard areas a tested point stands in (facility_exposure.py): only what is flagged is said; no flag says nothing, rather than "safe"
  function hzLine(p) {
    const c = String(p.hz || '').split('').filter(x => HZ_WORDS[x]);
    return c.length ? `<div class="meta hz">${esc(T('Stands in: {areas}', { areas: c.map(x => T(HZ_WORDS[x])).join('; ') }))}</div>` : '';
  }
  const HZ_FILE = 'facility_hazards.json';
  const hzKey = (c) => `${(+c[0]).toFixed(5)},${(+c[1]).toFixed(5)}`;   // as facility_exposure.py point_key
  function attachHazards(k, d, hz) {   // each point's flags into its properties, once; a layer with no flagged point gets none
    const m = hz && hz.layers && hz.layers[k];
    if (!m || !d || !d.features || d.hzAttached) return;
    for (const f of d.features) { const g = f.geometry; if (g && g.type === 'Point') { const c = m[hzKey(g.coordinates)]; if (c) f.properties.hz = c; } }
    d.hzAttached = true;
  }
  function schoolPopup(p, d) {
    return `<div class="pop"><h4>${ic('schools')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T('Public school'))} · ${esc(p.municipio)}</div>`
      + (p.students != null ? `<div class="meta">${esc(T('{n} students', { n: num(p.students) }))}${p.grades ? ' · ' + esc(T('grades {g}', { g: p.grades })) : ''}</div>` : p.grades ? `<div class="meta">${esc(T('grades {g}', { g: p.grades }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.schools.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // ── The public schools by a measure (decision 136, D4: school_measures.py): the three measures, and why a school has no change ──
  function schoolMeasurePopup(p, d) {
    const n = d.notes || {}, y0 = schoolYear(n.year_before), kind = { special: TK('Special education school'), vocational: TK('Vocational school') }[p.kind];
    const why = { g: TK('No change given: the school taught other grades in {y} ({g}), so the two counts are not comparable.'), u: TK('No change given: the directory gives no grades for the school in one of the two years, so the two counts cannot be compared.'), n: TK('No change given: the school was not open in {y}.'), s: TK('No change given: the school has no student count in one of the two years.') }[p.why];
    return `<div class="pop"><h4>${ic('schoolmeasures')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T(kind || TK('Public school')))} · ${esc(p.municipio)}${p.grades ? ' · ' + esc(T('grades {g}', { g: p.grades })) : ''}</div>`
      + `<div><b>${esc(p.students != null ? T('{n} students', { n: num(p.students) }) : T('No student count'))}</b></div>`
      + (p.teachers != null ? `<div class="meta">${esc(T('{n} teachers (full-time equivalents)', { n: num(p.teachers, Number.isInteger(+p.teachers) ? 0 : 1) }))}${p.ratio != null ? ' · ' + esc(T('{n} students per teacher', { n: num(p.ratio, 1) })) : ''}</div>` : '')
      + `<div class="meta">${p.change != null ? esc(T('{a} students in {y}: a change of {c}%', { a: num(p.before), y: y0, c: (p.change > 0 ? '+' : '') + num(p.change, 1) })) : why ? esc(T(why, { y: y0, g: p.grades_before || '—' })) : ''}</div>`
      + `<div class="src">${esc(T(LAYERS.schoolmeasures.source, { date: schoolYear(n.year) }))}</div></div>`;
  }
  // ── Assisted housing, colleges, closed schools (decision 136: assisted_housing.py, colleges.py, closed_schools.py) ──
  const schoolYear = (y) => `${y}-${String((+y + 1) % 100).padStart(2, '0')}`;   // the directory's year 2016 is school year 2016-17
  function assistedPopup(p, d) {
    const n = d.notes || {}, hud = p.p === 'hud', s = LAYERS.assisted.sized;
    return `<div class="pop"><h4>${ic('assisted')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T(s.labels[p.p]))}</b>${p.farm ? ' · ' + esc(T('Farm labor housing')) : ''}</div>`
      + `<div class="meta">${esc(T(hud ? TK('{units} units, {a} with a HUD rent subsidy') : TK('{units} units, {a} with USDA rental assistance'), { units: num(p.units), a: num(p.assisted || 0) }))}${p.since ? ' · ' + esc(T('in operation since {y}', { y: p.since })) : ''}</div>`
      + `<div class="src">${esc(hud ? T('HUD, Multifamily Properties - Assisted (coverage {date})', { date: (n.hud || {}).coverage || '—' }) : T('USDA Rural Development, active rural rental projects (report of {date})', { date: ozDay((n.usda || {}).report_date) }))}</div></div>`;
  }
  function collegePopup(p, d) {
    return `<div class="pop"><h4>${ic('colleges')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + `<div class="meta">${esc(p.students != null ? T('{n} students in the fall of {y}', { n: num(p.students), y: (d.notes || {}).fall_year || '—' }) : T('No students reported for the fall of {y}', { y: (d.notes || {}).fall_year || '—' }))}${p.deg ? '' : ' · ' + esc(T('Gives certificates, not degrees'))}</div>`
      + (p.system ? `<div class="meta">${esc(T('Part of: {s}', { s: p.system }))}</div>` : '')
      + scorecardLines(p, d)
      + `<div class="src">${esc(T(LAYERS.colleges.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // scorecard.py (DX-4): the College Scorecard's outcomes and costs, when it has them for the campus
  function scorecardLines(p, d) {
    const usd = v => '$' + num(v);
    const L = [];
    if (p.comp != null) L.push(T('{c}% of first-time full-time students finished within 150% of the normal time', { c: num(p.comp, 1) }));
    if (p.ret != null) L.push(T('{r}% came back for a second year', { r: num(p.ret, 1) }));
    if (p.earn != null) L.push(T('Median earnings 10 years after starting: {v}', { v: usd(p.earn) }));
    if (p.np != null) L.push(T('Average net price per year, students with federal aid: {v}', { v: usd(p.np) }));
    if (p.debt != null) L.push(T('Median federal loan debt of those who finished: {v}', { v: usd(p.debt) }));
    if (p.pell != null) L.push(T('{p}% of undergraduates have a Pell grant', { p: num(p.pell, 1) }));
    if (!L.length) return '';
    return `<div><b>${esc(T('College Scorecard'))}</b>${L.map(x => `<div class="meta">${esc(x)}</div>`).join('')}`
      + `<div class="meta">${esc(T('US Department of Education, College Scorecard (release of {date})', { date: (d.notes || {}).scorecard || '—' }))} <a href="https://collegescorecard.ed.gov/school/?${encodeURIComponent(p.id)}" target="_blank" rel="noopener">${esc(T('See the campus on the College Scorecard'))}</a></div></div>`;
  }
  function closedPopup(p, d) {
    return `<div class="pop"><h4>${ic('closedschools')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T('Last open: school year {y}', { y: schoolYear(p.last) }))}</b></div>`
      + (p.students != null ? `<div class="meta">${esc(T('{n} students that year', { n: num(p.students) }))}${p.grades ? ' · ' + esc(T('grades {g}', { g: p.grades })) : ''}</div>` : p.grades ? `<div class="meta">${esc(T('grades {g}', { g: p.grades }))}</div>` : '')
      + (p.now ? `<div class="meta">${esc(T('A public school is open within 100 meters of this point in school year {y}.', { y: schoolYear(d.vintage) }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.closedschools.source, { date: schoolYear(d.vintage) }))}</div></div>`;
  }
  function libCounts(p, d) { const m = ((d.notes || {}).by_municipio || {})[p.municipio]; return m ? `<div class="meta">${esc(T('Libraries of the list in {m}: {n}, with a point on the map: {d}', { m: p.municipio, n: num(m[0]), d: num(m[1]) }))}</div>` : ''; }
  function privatePopup(p, d) {
    const n = d.notes || {}, m = (n.by_municipio || {})[p.municipio];
    return `<div class="pop"><h4>${ic('privateschools')}${esc(p.name || T('No name recorded'))}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + (p.students != null ? `<div>${esc(T('{n} students, as the school reported to the program', { n: num(p.students) }))}</div>` : '')
      + `<div class="meta">${esc(T('Named in an E-Rate request for funding year {y}', { y: p.year }))}${p.prek ? ' · ' + esc(T('has prekindergarten')) : ''}</div>`
      + (m ? `<div class="meta">${esc(T('Private schools in recent requests in {m}: {n}, with a point on the map: {d}', { m: p.municipio, n: num(m[0]), d: num(m[1]) }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.privateschools.source, { date: ozDay(d.vintage) }))}</div></div>`;
  }
  // ── Program areas (program_areas.py, decision 136): a Qualified Census Tract; a low-income community tract of the New Markets Tax Credit ──
  function qctPopup(p, d) {
    const n = d.notes || {};
    return `<div class="pop"><h4>${ic('qct')}${esc(T('Qualified Census Tract'))}</h4><div class="meta">${esc(T('Census tract {t}', { t: p.t }))} · ${esc(p.m)}</div>`
      + `<div class="src">${esc(T(LAYERS.qct.source, { date: n.year || d.vintage || '—' }))}</div></div>`;
  }
  function nmtcPopup(p, d) {
    const n = d.notes || {}, a = LAYERS.nmtctracts.area, pct = (v) => v == null ? '—' : T('{v}%', { v: num(v, 1) });
    return `<div class="pop"><h4>${ic('nmtctracts')}${esc(T(a.labels[(p.c || 1) - 1]))}</h4><div class="meta">${esc(T('Census tract {t}', { t: p.t }))} · ${esc(p.m)}</div>`
      + `<div class="meta">${esc(T('Poverty rate: {v}', { v: pct(p.pv) }))}</div><div class="meta">${esc(T('Median family income: {v} of the area\'s', { v: pct(p.mr) }))}</div>`
      + `<div class="meta">${esc(T('Unemployment rate: {v}', { v: pct(p.ur) }))}</div>`
      + (p.hm ? `<div class="meta">${esc(T('Qualifies as a tract of a rural county that lost residents'))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.nmtctracts.source, { date: n.acs || '—' }))}</div></div>`;
  }
  // ── Public money per resident (money_layers.py, decision 136): a municipio's four sums, in dollars and in dollars per resident ──
  // ── CRECE test results by municipio (crece_layers.py, decision 136): the four subjects of a municipio, beside Puerto Rico's share ──
  function crecePopup(p, d) {
    const ms = LAYERS.crece.area.measures, isl = (d.notes || {}).island_pct || {}, pct = (v) => v == null ? '—' : num(v, 1) + '%';
    return `<div class="pop"><h4>${ic('crece')}${esc(p.m)}</h4>`
      + ms.map(m => `<div class="meta">${esc(T(m.title))}: <b>${esc(pct(p[m.prop]))}</b> · ${esc(T('Puerto Rico {v}', { v: pct(isl[m.prop]) }))}</div>`).join('')
      + `<div class="meta">${esc(T('The site gives no count of students by municipio: in a small municipio a few students move the share.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.crece.source))}</div></div>`;
  }
  function moneyPopup(p, d) {
    const ms = LAYERS.munimoney.area.measures;
    return `<div class="pop"><h4>${ic('munimoney')}${esc(p.m)}</h4><div class="meta">${esc(T('{n} residents (estimate of July 1, 2025)', { n: num(p.pop) }))}</div>`
      + ms.map(m => `<div class="meta">${esc(T(m.title))}: <b>$${esc(num(p[m.prop], 0))}</b> · ${esc(T('${v} in all', { v: num(p[m.prop + '_usd'], 0) }))}</div>`).join('')
      + `<div class="src">${esc(T(LAYERS.munimoney.source))}</div></div>`;
  }
  // ── Homes FEMA inspected (fema_homes.py, decision 136): a ZIP code area's figures for each disaster; nothing from 1 to 9 is in the file ──
  function femaHomesPopup(p, d) {
    const n = d.notes || {}, ms = LAYERS.femahomes.area.measures;
    const row = (m) => { const k = m.prop, t = T(m.title).split(':')[0];
      if (p[k + '_s']) return `<div class="meta"><b>${esc(t)}</b>: ${esc(T('fewer than 10 homes; not shown'))}</div>`;
      if (p[k + '_dmg'] == null) return `<div class="meta"><b>${esc(t)}</b>: ${esc(T('no rows in FEMA\'s data'))}</div>`;
      return `<div class="meta"><b>${esc(t)}</b>: ${esc(T('{d} homes with damage of {r} registrations', { d: num(p[k + '_dmg']), r: num(p[k + '_reg']) }))}`
        + (p[k] != null ? ' · ' + esc(T('{v} per 100 homes', { v: num(p[k], 1) })) : '')
        + (p[k + '_own'] != null ? ' · ' + esc(T('{o} of owners, {r} of renters', { o: num(p[k + '_own']), r: num(p[k + '_rent']) })) : '')
        + ' · ' + esc(T('${v} approved', { v: num(p[k + '_usd'], 0) })) + '</div>'; };
    return `<div class="pop"><h4>${ic('femahomes')}${esc(T('ZIP code {z}', { z: p.z }))}</h4><div class="meta">${esc(p.city || '')}${p.city ? ' · ' : ''}${esc(T('{n} homes (2020 Census)', { n: num(p.hu) }))}</div>`
      + ms.map(row).join('') + `<div class="src">${esc(T(LAYERS.femahomes.source, { date: n.read || '—' }))}</div></div>`;
  }
  function airportPopup(p, d) {
    const s = LAYERS.airports.sized;
    return `<div class="pop"><h4>${ic('airports')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T(s.labels[p.cat] || p.type))}</b></div>`
      + `<div class="meta">${esc(T('FAA identifier: {id}', { id: p.faa }))}</div>`
      + `<div class="meta">${esc(T(p.use === 'public' ? TK('Open to public use') : TK('Private use')))} · ${esc(T(OWNED[p.own] || OWNED.other))}</div>`
      + (p.elev != null ? `<div class="meta">${esc(T('{f} feet above sea level', { f: num(p.elev) }))}</div>` : '') + (p.tower ? `<div class="meta">${esc(T('Control tower'))}</div>` : '')
      + airPax(p.faa) + `<div class="src">${esc(T(LAYERS.airports.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // The airline passengers of the last 12 months (BTS T-100, air_travel.py), when the file has the airport; a link to the Air travel page
  function airPax(id) {
    const r = AIR && AIR.airports[id];
    if (!r) return '';
    const mo = (ym) => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 15).toLocaleDateString(root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US', { month: 'short', year: 'numeric' });
    return `<div class="meta"><b>${esc(T('Airline passengers, {a} to {b}', { a: mo(AIR.from), b: mo(AIR.latest) }))}</b></div>`
      + (r[0] + r[1] ? `<div class="meta">${esc(T('{i} arriving from and {o} leaving for outside Puerto Rico', { i: num(r[0]), o: num(r[1]) }))}</div>` : '')
      + (r[2] ? `<div class="meta">${esc(T('{n} arriving on flights within Puerto Rico', { n: num(r[2]) }))}</div>` : '')
      + `<div class="meta"><a href="air-travel.html">${esc(T('Air travel, month by month'))}</a></div><div class="src">${esc(T('Passengers: BTS, T-100 Segment'))}</div>`;
  }
  function ferryPopup(p, d) {
    return `<div class="pop"><h4>${ic('ferries')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))}</div>`
      + `<div><b>${esc(T('{n} passengers in {y}, both directions', { n: num(p.pax), y: d.vintage || '—' }))}</b></div>`
      + (p.veh ? `<div class="meta">${esc(T('{n} vehicles', { n: num(p.veh) }))}</div>` : '')
      + `<div class="meta">${esc(T('{n} trips a year; about {m} minutes a crossing', { n: num(p.trips), m: num(p.min) }))}</div>`
      + `<div class="meta">${esc(T('Today\'s timetabled trips are on the Transit routes layer.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.ferries.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  function evPopup(p, d) {
    const parts = [p.dc ? T('{n} DC fast', { n: num(p.dc) }) : '', p.l2 ? T('{n} Level 2', { n: num(p.l2) }) : '', p.l1 ? T('{n} Level 1', { n: num(p.l1) }) : ''].filter(Boolean).join(', ');
    return `<div class="pop"><h4>${ic('evcharge')}${esc(p.name)}</h4><div class="meta">${esc(T(p.type))} · ${esc(p.municipio)}</div>`
      + `<div><b>${esc(T(p.ports === 1 ? TK('{n} charging port: {list}') : TK('{n} charging ports: {list}'), { n: num(p.ports), list: parts }))}</b></div>`
      + (p.status === 'unavailable' ? `<div class="meta"><b>${esc(T('Temporarily unavailable'))}</b></div>` : '')
      + (p.net ? `<div class="meta">${esc(T('Network: {n}', { n: p.net }))}</div>` : '') + (p.conn ? `<div class="meta">${esc(T('Connectors: {c}', { c: p.conn.join(', ') }))}</div>` : '')
      + (p.confirmed ? `<div class="meta">${esc(T('Last confirmed: {d}', { d: p.confirmed }))}</div>` : '')
      + `<div class="src">${esc(T(LAYERS.evcharge.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  // ── Transmission lines (power_lines.py): OpenStreetMap's lines by voltage, simplified; no name, operator, circuit or substation ──
  function linePopup(p, d) {
    const n = d.notes || {}, kind = p.cable ? TK('{kv} kV cable (underground or submarine)') : TK('{kv} kV transmission line');
    return `<div class="pop"><h4>${ic('powerlines')}${esc(T(kind, { kv: p.kv }))}</h4>`
      + `<div class="meta">${esc(T('{km} km at {kv} kV mapped in Puerto Rico', { km: num(((n.km_by_kv || {})[p.kv]) || p.km, 0), kv: p.kv }))}</div>`
      + (p.kv === 38 ? `<div class="meta">${esc(T('The 38 kV network is about half mapped in OpenStreetMap: {a} km against {b} km of circuits in the utility\'s 2019 plan.', { a: num((n.km_by_kv || {})['38'], 0), b: num((n.irp_2019_circuit_km || {})['38'], 0) }))}</div>` : '')
      + `<div class="meta">${esc(T('Drawn simplified to about 100 m: the route, not each tower.'))}</div>`
      + `<div class="src">${esc(T(LAYERS.powerlines.source, { date: d.vintage || '—' }))}</div></div>`;
  }
  const withHz = (k, html, p) => {   // the hazard line goes before the source line
    if (!LAYERS[k] || !LAYERS[k].hazards) return html;
    const h = hzLine(p), at = html.lastIndexOf('<div class="src">');
    return !h ? html : at < 0 ? html.replace(/<\/div>$/, h + '</div>') : html.slice(0, at) + h + html.slice(at);
  };
  const popup = (k, p, d) => withHz(k, popup0(k, p, d), p);
  const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX'];
  function shakePopup(p, d) {
    const a = LAYERS.shaking.area, e = (d.events || []).find(x => x.id === p.e) || {}, i = areaClass('shaking', p.c);
    return `<div class="pop"><h4>${ic('shaking')}${esc(T(p.c >= 9 ? TK('Intensity IX or more') : TK('Intensity {r}'), { r: ROMAN[p.c] || p.c }))}</h4>`
      + (a.felt[i] ? meta(T(a.felt[i])) : '')
      + meta(T('Earthquake of magnitude {m} on {date}', { m: num(e.m, 1), date: e.t || '—' }))
      + meta(T(oldQuake(e) ? TK('Rebuilt by USGS from historical reports and a model (ShakeMap Atlas)') : e.a ? TK('Rebuilt by USGS from recordings and a model (ShakeMap Atlas)') : TK('Estimated by USGS from recordings and a model')))
      + `<div class="meta"><a href="https://earthquake.usgs.gov/earthquakes/eventpage/${encodeURIComponent(p.e)}/shakemap/intensity" target="_blank" rel="noopener">${esc(T('The ShakeMap at USGS'))}</a></div>`
      + `<div class="src">${esc(T(LAYERS.shaking.source))}</div></div>`;
  }
  // ── Legislative districts (legislative_districts.py, decision 127): who represents a district, its municipios and barrios; the picker shows one district ──
  const DIST = { pick: '' };   // the district shown alone: '' (all), 'h<n>' a representative district, 's<n>' a senatorial district
  const HOUSE_LIST = 'https://www.camara.pr.gov/representante/', SENATE_LIST = 'https://senado.pr.gov/senadores';
  const dSenate = (d, s) => (d.senate || []).find(x => x.n === +s) || { roman: String(s), name: '' };
  const dMembers = (d, c, n) => (d.members || []).filter(m => m.c === c && m.d === n);
  const telHref = (t) => 'tel:+1' + String(t).replace(/\D/g, '');
  function dWho(m) {   // a legislator: name, the chamber's page, official e-mail and telephone (as the chamber lists them; nothing else is kept)
    return `<div class="meta" style="margin-top:2px"><b>${esc(m.name)}</b> · <a href="${esc(m.url)}" target="_blank" rel="noopener">${esc(T('Official page'))}</a>`
      + (m.email || m.tel ? `<br>${m.email ? `<a href="mailto:${esc(m.email)}" translate="no">${esc(m.email)}</a>` : ''}${m.email && m.tel ? ' · ' : ''}${m.tel ? `<a href="${telHref(m.tel)}" translate="no">${esc(m.tel)}</a>` : ''}` : '') + '</div>';
  }
  const dWhoList = (ms) => ms.length ? ms.map(dWho).join('') : meta(T('Not listed on the chamber\'s website'));
  const dMuni = (r) => r[4] >= 99.95 ? r[1] : T('{m} (part: {s} of its residents)', { m: r[1], s: T('{v}%', { v: num(r[4], 0) }) });
  const dName = (kind, n, d) => kind === 's' ? T('Senatorial district {r} ({name})', { r: dSenate(d, n).roman, name: dSenate(d, n).name }) : T('Representative district {n}', { n });
  const dAtLarge = (d) => meta(T('Also elected by all of Puerto Rico: {h} representatives and {s} senators at large (por acumulación).', { h: num(dMembers(d, 'h', null).length), s: num(dMembers(d, 's', null).length) }))
    + `<div class="meta"><a href="${HOUSE_LIST}" target="_blank" rel="noopener">${esc(T('Every representative'))}</a> · <a href="${SENATE_LIST}" target="_blank" rel="noopener">${esc(T('Every senator'))}</a></div>`;
  const dSource = (d) => `<div class="src">${esc(T(LAYERS.districts.source, { plan: (d.notes || {}).plan || '—', date: d.members_read || '—' }))}</div>`;
  function distPopup(p, d) {
    const s = dSenate(d, p.s), x = (d.districts || {})[p.n] || { m: [] };
    return `<div class="pop"><h4>${ic('districts')}${esc(dName('h', p.n, d))}</h4>`
      + meta(T('In senatorial district {r} ({name})', { r: s.roman, name: s.name })) + meta(T('{n} residents (2020 Census)', { n: num(p.p) }))
      + meta(T('Municipios: {list}', { list: x.m.map(dMuni).join('; ') }))
      + `<div style="margin-top:6px"><b>${esc(T('Representative of the district'))}</b></div>` + dWhoList(dMembers(d, 'h', p.n))
      + `<div style="margin-top:6px"><b>${esc(T('Senators of the district'))}</b></div>` + dWhoList(dMembers(d, 's', p.s))
      + `<div style="margin-top:6px"></div>` + dAtLarge(d)
      + dLinks('rd-' + p.n) + dSource(d) + '</div>';
  }
  /** The features of a pick: { inside, outside } of the file's representative districts ('h5': one; 's1': its five; '': none). */
  function distParts(d, pick) {
    const m = /^([hs])(\d{1,2})$/.exec(pick || ''), inside = [], outside = [];
    for (const f of (d && d.features) || []) (m && (m[1] === 'h' ? f.properties.n === +m[2] : f.properties.s === +m[2]) ? inside : outside).push(f);
    return m && inside.length ? { inside, outside } : null;
  }
  /** The card of the district shown alone: its figures, municipios, barrios and legislators. */
  function distCard(d, pick) {
    const parts = distParts(d, pick); if (!parts) return '';
    const kind = pick[0], n = +pick.slice(1), ds = parts.inside.map(f => f.properties), sum = (k) => ds.reduce((a, p) => a + (p[k] || 0), 0);
    const rows = {}, barrios = [];
    for (const p of ds) for (const r of ((d.districts || {})[p.n] || { m: [] }).m) { const o = rows[r[0]] || (rows[r[0]] = [r[0], r[1], 0, 0, 0]); o[2] += r[2]; o[3] += r[3]; o[4] += r[4]; }
    const bm = {};
    for (const p of ds) for (const b of (((d.districts || {})[p.n] || {}).b || [])) { const o = bm[b[0]] || (bm[b[0]] = [b[0], b[1], 0]); o[2] += b[2]; }
    barrios.push(...Object.values(bm).sort((a, b) => a[0].slice(0, 5).localeCompare(b[0].slice(0, 5)) || b[2] - a[2]));
    const munis = Object.values(rows).sort((a, b) => b[2] - a[2]);
    let h = `<div class="dist-card" style="margin-top:6px"><b>${esc(dName(kind, n, d))}</b>`
      + meta(T('{p} residents and {u} housing units (2020 Census)', { p: num(sum('p')), u: num(sum('hu')) }))
      + meta(T('{m} municipios and {b} barrios, whole or in part', { m: num(munis.length), b: num(barrios.length) }))
      + `<div class="meta">${munis.map(r => esc(dMuni(r)) + ': ' + esc(T('{n} residents', { n: num(r[2]) }))).join('<br>')}</div>`
      + `<details><summary class="meta">${esc(T('Barrios in the district'))}</summary><div class="meta">${barrios.map(b => `${esc(b[1])} (${esc((rows[b[0].slice(0, 5)] || [])[1] || '')}): ${esc(num(b[2]))}`).join('<br>')}</div></details>`;
    if (kind === 's') {
      h += `<div style="margin-top:6px"><b>${esc(T('Senators of the district'))}</b></div>` + dWhoList(dMembers(d, 's', n));
      h += `<div style="margin-top:6px"><b>${esc(T('Its representative districts'))}</b></div>` + ds.map(p => `<div class="meta">${esc(T('District {n}', { n: p.n }))}: ${dMembers(d, 'h', p.n).map(m => esc(m.name)).join(', ') || esc(T('Not listed on the chamber\'s website'))}</div>`).join('');
    } else {
      h += `<div style="margin-top:6px"><b>${esc(T('Representative of the district'))}</b></div>` + dWhoList(dMembers(d, 'h', n));
      h += `<div style="margin-top:6px"><b>${esc(T('Senators of the district'))}</b></div>` + dWhoList(dMembers(d, 's', ds[0].s));
    }
    return h + `<div style="margin-top:6px"></div>` + dAtLarge(d) + dLinks((kind === 's' ? 'sd-' : 'rd-') + n) + '</div>';
  }
  /** The district's public money (Public spending, section 10) and every dataset added up for it (the area profile); decision 127, step 4. */
  const dLinks = (id) => `<div class="meta"><a href="public-spending.html#pd=${id}">${esc(T('Public money in the district'))}</a></div>`
    + `<div class="meta"><a href="profile.html?district=${id}">${esc(T('Every dataset for the district'))}</a></div>`;
  function distPicker(d) {   // under the layer's legend: show one district alone (both views)
    const opt = (v, label) => `<option value="${v}"${DIST.pick === v ? ' selected' : ''}>${esc(label)}</option>`;
    const muniOf = (n) => (((d.districts || {})[n] || {}).m || []).map(r => r[1]).join(', ');
    return `<label style="display:block;margin-top:6px">${esc(T('Show one district'))} <select data-district-pick style="max-width:100%"><option value="">${esc(T('All of Puerto Rico'))}</option>`
      + `<optgroup label="${esc(T('Senatorial districts'))}">${(d.senate || []).map(s => opt('s' + s.n, `${s.roman} ${s.name}`)).join('')}</optgroup>`
      + `<optgroup label="${esc(T('Representative districts'))}">${(d.features || []).map(f => f.properties.n).sort((a, b) => a - b).map(n => opt('h' + n, `${n} · ${muniOf(n)}`)).join('')}</optgroup></select></label>`
      + `<div data-district-card aria-live="polite">${distCard(d, DIST.pick)}</div>`;
  }
  const popup0 = (k, p, d) => k === 'districts' ? distPopup(p, d) : k === 'quakes' ? quakePopup(p, d) : k === 'shaking' ? shakePopup(p, d) : k === 'hexgrid' || k === 'homes' ? hexPopup(p, d) : TRACT[k] ? tractPopup(k, p, d) : k === 'tractloans' ? loansPopup(p, d) : k === 'businesses' ? businessPopup(p, d) : k === 'munimoney' ? moneyPopup(p, d) : k === 'crece' ? crecePopup(p, d) : k === 'femahomes' ? femaHomesPopup(p, d) : k === 'privateschools' ? privatePopup(p, d) : k === 'qct' ? qctPopup(p, d) : k === 'nmtctracts' ? nmtcPopup(p, d) : k === 'birds' ? birdPopup(p, d) : k === 'schools' ? schoolPopup(p, d) : k === 'schoolmeasures' ? schoolMeasurePopup(p, d) : k === 'assisted' ? assistedPopup(p, d) : k === 'colleges' ? collegePopup(p, d) : k === 'closedschools' ? closedPopup(p, d) : k === 'bridges' ? bridgePopup(p, d) : k === 'airports' ? airportPopup(p, d) : k === 'ferries' ? ferryPopup(p, d) : k === 'evcharge' ? evPopup(p, d) : k === 'powerlines' ? linePopup(p, d) : k === 'traffic' ? trafPopup(p, d) : k === 'commute' ? commutePopup(p, d) : k === 'links' ? linkPopup(p, d) : k === 'publicos' ? pubPopup(p, d) : k === 'plants' ? plantPopup(p, d) : k === 'broadband' ? bbPopup(p, d) : k === 'oz' ? ozPopup(p, d) : k === 'habitat' ? habPopup(p, d) : k === 'dams' ? damPopup(p, d) : k === 'beachwater' ? beachPopup(p, d) : k === 'outdoor' ? outdoorPopup(p, d) : k === 'trails' ? trailPopup(p, d) : k === 'tides' ? tidePopup(p, d) : k === 'air' ? airPopup(p, d) : k === 'towers' ? towerPopup(p, d) : k === 'turbines' ? turbinePopup(p, d) : k === 'ntmstops' ? ntmStopPopup(p, d) : k === 'subbarrios' ? subPopup(p, d) : k === 'reservoirs' ? resPopup(p, d) : k === 'rivers' ? rivPopup(p, d) : k === 'groundwater' ? gwPopup(p, d) : k === 'rain' ? rainPopup(p, d) : `<div class="pop"><h4>${ic(k)}${esc(k === 'dumping' && p.name ? T('Near {name}', { name: p.name }) : p.name || (LAYERS[k].line ? T(p.type) : T('No name recorded')))}</h4><div class="meta">${p.name || !LAYERS[k].line ? esc(T(p.type)) + ' · ' : ''}${esc(p.municipio)}</div>${p.listed ? `<div class="meta">${esc(T('Listed: {date}', { date: p.listed }))}</div>` : ''}${k === 'lihtc' && p.units ? `<div class="meta">${esc(T('{units} units, {li} low-income', { units: num(p.units), li: num(p.li_units || 0) }))}${p.year ? ' · ' + esc(T('placed in service {year}', { year: p.year })) : ''}</div>` : ''}${extra(k, p)}${k === 'libraries' ? libCounts(p, d) : ''}<div class="src">${esc(T(LAYERS[k].source, { date: d.vintage || '—' }))}</div></div>`;

  function noteText(k, d, where) {   // what is drawn, of how many; the counted places that are not drawn, and where the counts are (the 2D map's Economy tab; the 3D columns' datasets)
    if (k === 'reservoirs') return T(d.liveFailed ? TK('{n} reservoirs, {a} of them in AAA\'s daily report. The latest readings could not be loaded from USGS: the levels are those of {date}.') : d.liveAt ? TK('{n} reservoirs, {a} of them in AAA\'s daily report; latest USGS readings loaded {t}') : TK('{n} reservoirs, {a} of them in AAA\'s daily report. Loading the latest readings from USGS…'), { n: num(d.features.length), a: num((d.notes || {}).aaa_monitored || 0), date: d.vintage || '—', t: d.liveAt ? when(d.liveAt) : '' });   // the reservoirs' note says whether the live readings came
    if (k === 'rivers') return T(d.liveFailed ? TK('{n} gauges on {r} rivers and streams. The latest readings could not be loaded from USGS: the flows are those of {date}.') : d.liveAt ? TK('{n} gauges on {r} rivers and streams; latest USGS readings loaded {t}') : TK('{n} gauges on {r} rivers and streams. Loading the latest readings from USGS…'), { n: num(d.features.length), r: num((d.notes || {}).rivers || 0), date: d.vintage || '—', t: d.liveAt ? when(d.liveAt) : '' });
    if (k === 'groundwater') return T(d.liveFailed ? TK('{n} wells in {m} municipios. The latest readings could not be loaded from USGS: the depths are those of {date}.') : d.liveAt ? TK('{n} wells in {m} municipios; latest USGS readings loaded {t}') : TK('{n} wells in {m} municipios. Loading the latest readings from USGS…'), { n: num(d.features.length), m: num((d.notes || {}).municipios || 0), date: d.vintage || '—', t: d.liveAt ? when(d.liveAt) : '' });
    if (k === 'rain') return T(d.liveFailed ? TK('{n} rain gauges in {m} municipios. The latest readings could not be loaded from USGS: the totals are those of {date}.') : d.liveAt ? TK('{n} rain gauges in {m} municipios; latest USGS readings loaded {t}') : TK('{n} rain gauges in {m} municipios. Loading the latest readings from USGS…'), { n: num(d.features.length), m: num((d.notes || {}).municipios || 0), date: d.vintage || '—', t: d.liveAt ? when(d.liveAt) : '' });
    if (k === 'quakes') { const c = quakeCounts(d);   // those drawn: at or above the minimum magnitude chosen
      const one = c.n === 1;   // 6 and above: the magnitude 6.4 of January 7, 2020 alone
      return T(d.liveFailed ? (one ? TK('1 earthquake of magnitude {m} or more since 2000, to {date}; {r} in the last 30 days. The newest could not be loaded from USGS.') : TK('{n} earthquakes of magnitude {m} or more since 2000, to {date}; {r} in the last 30 days. The newest could not be loaded from USGS.'))
        : d.liveAt ? (one ? TK('1 earthquake of magnitude {m} or more since 2000; {r} in the last 30 days, read live from USGS {t}') : TK('{n} earthquakes of magnitude {m} or more since 2000; {r} in the last 30 days, read live from USGS {t}'))
        : one ? TK('1 earthquake of magnitude {m} or more since 2000. Loading the last 30 days from USGS…') : TK('{n} earthquakes of magnitude {m} or more since 2000. Loading the last 30 days from USGS…'), { n: num(c.n), r: num(c.r), m: magText(QUAKE.min), date: d.vintage || '—', t: d.liveAt ? when(d.liveAt) : '' }); }
    if (k === 'shaking') { const ev = d.events || [], ys = ev.map(e => e.t.slice(0, 4)).sort(); return T('{n} earthquakes of magnitude 5 or more with a ShakeMap, {a} to {b}; intensity IV and above.', { n: num(ev.length), a: ys[0] || '—', b: ys[ys.length - 1] || '—' }); }
    if (k === 'homes') { const n = d.notes || {}; return T('{h} housing units of the 2020 Census in {n} hexagons of 1 km². Every hexagon has the same area, so a count is a density.', { h: num(d.features.reduce((s, f) => s + (f.properties.h || 0), 0)), n: num(n.cells || d.features.length) }); }
    if (TRACT[k]) { const n = d.notes || {}, a = areaSpec(k), u = (n.less_reliable || {})[a.prop], w = (n.with_value || {})[a.prop]; return T('{n} census tracts, survey of {window}. Estimates with a margin of error; this measure is less reliable in {u} of the {w} tracts with a value.', { n: num(n.tracts || d.features.length), window: n.window || '—', u: num(u), w: num(w) }); }
    if (k === 'hexgrid') { const n = d.notes || {}; return T('{n} hexagons of 1 km² over the land. Every hexagon has the same area, so a count is a density; a census block is counted whole in one hexagon. Heat and greenness are the median of the hexagon\'s 60 m cells; slope is the mean of its 10 m cells.', { n: num(n.cells) }); }
    if (k === 'birds') { const n = d.notes || {}; return T('{n} hexagons with records from 3 or more eBird locations, {a} to {b}: {c} of the {t} checklists. {h} hexagons with fewer locations are not drawn. Listed species are not counted in any hexagon.', { n: num(n.cells), a: (n.years || [])[0] || '—', b: (n.years || [])[1] || '—', c: num(n.checklists_in_cells), t: num(n.checklists), h: num((n.cells_with_records || 0) - (n.cells || 0)) }); }
    if (k === 'broadband') { const n = d.notes || {}; return T('{n} hexagons with 10 or more locations, as of {date}; {h} hexagons with fewer ({l} locations) are not drawn.', { n: num(n.hexes_drawn), date: n.as_of || '—', h: num(n.hexes_left_out), l: num(n.locations_left_out) }); }
    if (k === 'traffic') { const n = d.notes || {}, cy = n.count_years || []; return T('{n} stretches, {km} km of arterials and major collectors with a traffic count, data year {y}; the counts were taken from {a} to {b}.', { n: num(n.stretches), km: num(n.km), y: n.data_year || '—', a: cy[0] || '—', b: cy[1] || '—' }); }
    if (k === 'commute') { const n = d.notes || {}, ck = n.check || {}; return T('{n} stretches with {f} workers or more: {p} workers who live and work in Puerto Rico ({date}), about {km} km a trip. On the roads with a traffic count, the busier a road is in the count, the busier it tends to be in the model (rank correlation {r}; 1 would be the same order).', { n: num(n.stretches), f: num(n.floor), p: num(n.workers_placed), date: d.vintage || '—', km: num(n.km_per_trip, 1), r: num(ck.spearman, 2) }); }
    if (k === 'publicos') { const n = d.notes || {}; return T('{n} routes listed on {date}, {b} of them between municipios. No timetable; a route may no longer run.', { n: num(n.routes), date: n.as_of || '—', b: num(n.between_municipios) }); }
    if (k === 'links') { const n = d.notes || {}; return T('{n} pairs of municipios with {w} workers or more and no timetabled route: {a} with no route listed, {b} with a público route on the 2020 list. A simulation, not proposed routes.', { n: num(n.links), w: num(n.min_workers), a: num(n.none_listed), b: num(n.with_publico_2020) }); }
    if (k === 'powerlines') { const n = d.notes || {}, by = n.km_by_kv || {}; return T('{a} km at 230 kV, {b} km at 115 kV and {c} km at 38 kV mapped in OpenStreetMap ({date}), drawn simplified to about 100 m. The 38 kV network is about half mapped. The {s} substations mapped are not drawn.', { a: num(by['230'], 0), b: num(by['115'], 0), c: num(by['38'], 0), date: d.vintage || '—', s: num(n.substations) }); }
    if (k === 'plants') { const n = d.notes || {}; return T(n.planned_plants ? TK('{n} plants of 1 MW or more in {m} municipios: {mw} MW, {r} MW of it renewable, and {b} MW of batteries; {p} more planned or under construction (EIA, {date}). Rooftop solar systems are smaller than 1 MW and are not in this inventory.') : TK('{n} plants of 1 MW or more in {m} municipios: {mw} MW, {r} MW of it renewable, and {b} MW of batteries (EIA, {date}). Rooftop solar systems are smaller than 1 MW and are not in this inventory.'), { n: num(n.plants), m: num(n.municipios), mw: num(n.mw), r: num(n.renewable_mw), b: num(n.battery_mw, 1), p: num(n.planned_plants), date: monthYear(d.vintage) })
      + (n.built_plants ? ' ' + T('{a} large solar plants ({w} MW, and {b} MW of batteries) are built but not yet in commercial operation, so EIA does not list them yet: they are added from Energy Bureau filings and the news, drawn dashed.', { a: num(n.built_plants), w: num(n.built_mw, 1), b: num(n.built_battery_mw, 1) }) : ''); }
    if (k === 'bridges') { const n = d.notes || {}, ay = n.adt_years || []; return T('{b} bridges of 20 feet or more and {t} tunnels (FHWA, {y}): {p} in poor condition, {c} closed, {s} scour critical. The traffic counts are from {a} to {z}.', { b: num(n.bridges), t: num(n.tunnels), y: n.nbi_year || '—', p: num(n.poor), c: num(n.closed), s: num(n.scour_critical), a: ay[0] || '—', z: ay[1] || '—' }); }
    if (k === 'schools') { const n = d.notes || {}; return T('{n} open public schools with {s} students, school year {y}; {f} of them stand in at least one hazard area (see each pop-up).', { n: num(n.schools || d.features.length), s: num(n.students), y: d.vintage || '—', f: num(n.flagged) }); }
    if (k === 'assisted') { const n = d.notes || {}, h = n.hud || {}, u = n.usda || {};
      return T('HUD lists {h} buildings with {hu} units (coverage {hd}); {hn} are drawn. USDA lists {u} rural rental projects with {uu} units (report of {ud}); {un} are drawn. Not drawn: buildings HUD placed only at the center of a census tract or block group, housing for older adults or for people with disabilities, and points that fall outside their municipio.',
        { h: num(h.properties), hu: num(h.units), hd: h.coverage || '—', hn: num(h.drawn), u: num(u.properties), uu: num(u.units), ud: ozDay(u.report_date), un: num(u.drawn) }); }
    if (k === 'colleges') { const n = d.notes || {}; return T('{n} campuses in the directory of {y}, with {s} students in the fall of {fy}: {a} public, {b} private nonprofit and {c} private for-profit. Each campus that reports on its own is one circle.', { n: num(n.campuses || d.features.length), s: num(n.students), y: n.year || d.vintage || '—', fy: n.fall_year || '—', a: num(n.public || 0), b: num(n.private_nonprofit || 0), c: num(n.private_for_profit || 0) }); }
    if (k === 'privateschools') { const n = d.notes || {}, y = n.funding_years || []; return T('E-Rate requests for funding years {a} and {b} name {n} private schools. {d} have a point on the map; the other {x} are counted in their municipio.', { a: y[0], b: y[1], n: num(n.schools), d: num(n.drawn), x: num(n.schools - n.drawn) }); }
    if (k === 'schoolmeasures') { const n = d.notes || {}; return T('{n} public schools in school year {y}. {a} teach the same grades as in {b} and have a change in students; for the others the two counts are not comparable or one is missing.', { n: num(n.schools || d.features.length), y: schoolYear(n.year), a: num(n.with_change || 0), b: schoolYear(n.year_before) }); }
    if (k === 'closedschools') { const n = d.notes || {}; return T('{n} public schools were open in a school year from 2010-11 and are not open in {y}; {d} have a point. At {w} of them a school is open at the place today.', { n: num(n.closed), y: schoolYear(n.newest_year || d.vintage), d: num(n.drawn || d.features.length), w: num(n.school_open_at_the_place_now || 0) }); }
    if (k === 'airports') { const n = d.notes || {}; return T('{n} airports and heliports open to the public or owned by a public body (FAA, {date}); {h} private airports, heliports and seaplane bases owned privately are counted, not drawn.', { n: num(n.drawn), date: d.vintage || '—', h: num(n.private_not_drawn) }); }
    if (k === 'ferries') { const n = d.notes || {}; return T('{n} routes between {t} terminals with {p} passengers in {y}, both directions (BTS census of {c}).', { n: num(n.routes), t: num(n.terminals), p: num(n.passengers), y: n.data_year || '—', c: n.census_year || '—' }); }
    if (k === 'evcharge') { const n = d.notes || {}; return T('{n} public charging stations with {p} ports in {m} municipios, {f} of them with DC fast charging; {u} temporarily unavailable (AFDC, {date}).', { n: num(n.stations), p: num(n.ports), m: num(n.municipios), f: num(n.dc_fast_stations), u: num(n.unavailable), date: d.vintage || '—' }); }
    if (k === 'districts') { const n = d.notes || {}; return T('{h} representative districts in {s} senatorial districts, plan of {plan}; {m} municipios are split between districts.', { h: num(d.features.length), s: num((d.senate || []).length), plan: n.plan || '—', m: num(n.municipios_split) }); }
    if (k === 'businesses') { const n = d.notes || {}, a = areaSpec(k), b = n.businesses || {};
      return T('{c} hexagons with 3 businesses or more hold {i} of the {t} business listings of Overture\'s release {r}. {u} hexagons with fewer are not drawn.', { c: num(n.cells || d.features.length), i: num((n.in_cells_drawn || {}).b), t: num(b.b), r: n.release || '—', u: num(n.cells_under_floor) }); }
    if (k === 'tractloans') { const n = d.notes || {}, a = areaSpec(k);
      return T('{n} census tracts, HMDA {years}: {l} home loans made in a tract. {w} tracts have a value for this measure; the others have too few loans or applications, or no households.', { n: num(n.tracts || d.features.length), years: n.years || '—', l: num(n.loans_in_tracts), w: num((n.with_value || {})[a.prop]) }); }
    if (k === 'crece') { const a = areaSpec(k), n = d.notes || {}, v = (n.island_pct || {})[a.prop];
      return T('{n} municipios, school year {y}. Puerto Rico: {v}% of the students tested; {a} municipios are above it. Public schools only.', { n: num(n.municipios), y: n.school_year || '—', v: v == null ? '—' : num(v, 1), a: num((n.above_island || {})[a.prop] || 0) }); }
    if (k === 'munimoney') { const a = areaSpec(k), m = ((d.notes || {}).measures || {})[a.prop] || {}, bn = (v) => num(v / 1e9, 1);
      return T('Counted here: ${a} billion that the source places in a municipio, of ${b} billion for all of Puerto Rico ({p}%). The rest is recorded for the whole island or for an agency and is not on the map.', { a: bn(m.placed_usd || 0), b: bn(m.total_usd || 0), p: m.total_usd ? num(100 * m.placed_usd / m.total_usd, 0) : '—' }); }
    if (k === 'femahomes') { const a = areaSpec(k), m = ((d.notes || {}).disasters || {})[a.prop] || {};
      return T('FEMA inspectors found damage in {n} homes of households that registered. {z} are on the map, in {c} ZIP codes; {x} carry a ZIP code with no area on the map. ZIP codes with fewer than 10 homes, not shown: {s}.', { n: num(m.damaged || 0), z: num(m.damaged_drawn || 0), c: num(m.zip_codes || 0), x: num(m.damaged_no_zip_area || 0), s: num(m.zip_codes_fewer_than_10 || 0) }); }
    if (k === 'qct') { const n = d.notes || {}; return T('{n} of the {m} census tracts with land are Qualified Census Tracts for {y}, in {k} municipios.', { n: num(n.tracts), m: num(n.of_tracts_with_outline), y: n.year || '—', k: num(n.municipios) }); }
    if (k === 'nmtctracts') { const n = d.notes || {}; return T('{n} of the {m} census tracts in the list are low-income communities: {a} with no distress mark, {b} in severe distress and {c} in deep distress. The other {x} tracts are not drawn.', { n: num(n.low_income_community), m: num(n.tracts_in_file), a: num(n.no_distress_mark || 0), b: num(n.severe_distress_only || 0), c: num(n.deep_distress || 0), x: num(n.not_low_income_community || 0) }); }
    if (k === 'oz') { const n = d.notes || {}; return T('{n} census tracts designated for {from} to {to}: {u} not rural, {r} rural, of {e} eligible. The Opportunity Zones page shows the eligible tracts that were not designated.', { n: num(n.designated), from: (n.starts || '').slice(0, 4), to: (n.ends || '').slice(0, 4), u: num(n.non_rural), r: num(n.rural), e: num(n.eligible) }); }
    if (k === 'habitat') { const n = d.notes || {}; return T('{n} species with final critical habitat in Puerto Rico, read {date}: {l} km² of land ({p}% of the island\'s) and {w} km² of water. Explore has the land in critical habitat by municipio and barrio.', { n: num(n.species || d.features.length), date: ozDay(d.vintage), l: num(n.habitat_land_km2, 0), p: num(n.habitat_land_pct, 1), w: num(n.habitat_water_km2, 0) }); }
    if (k === 'trails') { const n = d.notes || {}; return T('{f} Forest Service trails in El Yunque ({mi} miles) and {o} hiking routes and named paths from OpenStreetMap ({km} km as mapped), read {d}. A line does not show that a trail is open or safe, and OpenStreetMap is incomplete.', { f: num(n.usfs), mi: num(n.usfs_mi, 1), o: num(n.osm), km: num(n.osm_km, 0), d: ozDay(n.read) }); }
    if (k === 'outdoor') { const n = d.notes || {}; return T('{n} spots in {m} municipios, as hikepr.com listed them on {d}; the site calls {u} of them not yet scouted. A private website\'s list, not reviewed by FPR: a pin does not show that a place is open or safe. {p} are inside a protected area and {f} inside a FEMA special flood hazard area.', { n: num(n.spots || d.features.length), m: num(n.municipios), d: ozDay(n.read), u: num((n.levels || {}).unrated || 0), p: num(n.in_protected || 0), f: num(n.in_flood_zone || 0) }); }
    if (k === 'beachwater') { const n = d.notes || {}, pd = n.period || []; return T('{p} sampling points in {m} municipios, with {r} results from {f} to {l}; {a} were above {v} colonies per 100 mL. Past samples, not a notice about the water today.', { p: num(n.points || d.features.length), m: num(n.municipios), r: num(n.results), f: ozDay(pd[0]), l: ozDay(pd[1]), a: num(n.above), v: num(n.action_value || 70) }) + (d.notices && d.notices.notices && d.notices.notices[0] ? ' ' + (d.notices.notices[0].finding === 'all_suitable' ? T('DRNA\'s newest notice in this copy, of {d}, says the beaches of the program were suitable for bathers on the days sampled.', { d: ozDay(d.notices.notices[0].posted) }) : T('DRNA\'s newest notice in this copy, of {d}, names {n} beaches; a beach it does not name is not shown to be safe.', { d: ozDay(d.notices.notices[0].posted), n: num(d.notices.notices[0].beaches.length) })) : ''); }
    if (k === 'tides') { const n = d.notes || {}; return T('{n} water-level stations of NOAA, {t} with tide predictions. The oldest record starts in {y}.', { n: num(n.stations || d.features.length), t: num(n.tidal || 0), y: n.oldest || '—' }); }
    if (k === 'air') { const n = d.notes || {}; return T('{n} monitoring sites in {m} municipios reported to the EPA in {a} to {b}: {p} with a yearly mean of fine particles (PM2.5), {s} with a figure for sulfur dioxide (SO2).', { n: num(n.sites || d.features.length), m: num(n.municipios), a: (n.years || [])[0] || '—', b: (n.years || [])[1] || '—', p: num(n.with_pm25 || 0), s: num(n.with_so2 || 0) }); }
    if (k === 'towers') { const n = d.notes || {}; return T('{n} constructed antenna structures registered with the FCC (file of {date}). Half are taller than {m} m; the tallest is {t} m.', { n: num(n.structures || d.features.length), date: ozDay(n.asr_made || d.vintage), m: num(n.median_height_m, 0), t: num(n.tallest_m, 0) }); }
    if (k === 'ntmstops') { const n = d.notes || {}; return T('{n} stops of {o} municipal services that publish no timetable feed, in {m} municipios. With no timetable, they are not counted in the transit access measures.', { n: num(n.stops || d.features.length), o: num(n.operators), m: num(n.municipios) }); }
    if (k === 'turbines') { const n = d.notes || {}; return T('{n} wind turbines in {p} projects, {mw} MW in all.', { n: num(n.turbines || d.features.length), p: num(n.projects), mw: num(n.mw, 1) }); }
    if (k === 'dams') { const n = d.notes || {}, cond = [['satisfactory', TK('{n} satisfactory')], ['fair', TK('{n} fair')], ['poor', TK('{n} poor')], ['unsatisfactory', TK('{n} unsatisfactory')], ['not_rated', TK('{n} not rated')]].filter(([key]) => n[key]).map(([key, t]) => T(t, { n: num(n[key]) })).join(', ');   // only the classes the file holds (no '0 fair')
      return T('{n} dams in the National Inventory of Dams, updated {date}. At their last assessment: {list}. {h} of high hazard potential.', { n: num(n.dams || d.features.length), date: ozDay(n.nid_updated || d.vintage), list: cond, h: num(n.high_hazard || 0) }); }
    if (k === 'subbarrios') { const n = d.notes || {}; return T('{n} subbarrios of the 2020 Census in {b} barrios of {m} municipios ({s} in San Juan): {p} residents and {h} housing units. Most barrios have none.', { n: num(n.subbarrios || d.features.length), b: num(n.barrios), m: num(n.municipios), s: num(n.san_juan), p: num(n.residents_2020), h: num(n.housing_units_2020) }); }
    const n = d.notes || {}, drawn = d.features.length, all = n.developments || n.projects || n.libraries || n.stations || drawn;
    return n.counted_not_drawn ? T('{n} points for {drawn} of {all} listings; {r} private homes and haciendas are counted by municipio ({where}) but not drawn.', { n: num(drawn), drawn: num(n.listings_drawn), all: num(n.listings), r: num(n.counted_not_drawn), where })
      : n.listings ? T('{n} points for {all} listings.', { n: num(drawn), all: num(n.listings) })
      : n.traced ? T('{n} stretches, {km} km; {c} more are on the Transit routes layer already.', { n: num(drawn), km: num(n.km, 1), c: num(n.covered_left_out) })
      : n.municipios_without_a_city_hall_mapped ? T('{n} drawn; {g} municipios have none mapped.', { n: num(drawn), g: num(n.municipios_without_a_city_hall_mapped.length) })
      : drawn < all ? T('{drawn} of {all} drawn; the counts by municipio ({where}) include all.', { drawn: num(drawn), all: num(all), where }) : T('{n} drawn.', { n: num(drawn) });
  }
  // the note's element, made under the layer's row the first time
  function noteEl(k, doc) {
    const id = `facNote-${k}`; let el = doc.getElementById(id);
    if (!el) { const row = doc.getElementById(LAYERS[k].id).closest('.layer'); row.insertAdjacentHTML('afterend', `<div class="note fac-note" id="${id}"></div>`); el = doc.getElementById(id); }
    const s = LAYERS[k].area && canTint(k) && doc.getElementById(LAYERS[k].id).closest('.layer').querySelector('.sw'), c = s && areaSpec(k).colors;
    if (c) s.style.background = `linear-gradient(90deg,${c[0]},${c[c.length >> 1]},${c[c.length - 1]})`;   // the switch's swatch shows the colors on the map
    return el;
  }
  // the help buttons of these layers: the page loads this file on the first click of one (translated when shown, after the Spanish has arrived)
  function addHelp(HELP) { for (const [k, [t, b]] of Object.entries(HELP_TEXT)) Object.defineProperty(HELP, k, { get: () => [T(t), T(b)], enumerable: true, configurable: true }); }

  return { LAYERS, TYPES, WORDS, HELP_TEXT, KEYS: Object.keys(LAYERS), popup, noteText, HZ_FILE, attachHazards, hzKey, noteEl, addHelp, live, usual, weekOf, GAUGE, floodRefs, nwsStages, rainWeek, areaClass, areaSpec, areaKeep, areaFilter, pointFilter, quakeMin, quakeKeep, quakeCounts, legendHtml, sizedSpec, sizedClass, tip, lineStyle, sizedStyle, canTint, rampOf, vary, picksRead, picksWrite, tractName, DIST, distParts, distCard, distPicker };
});
