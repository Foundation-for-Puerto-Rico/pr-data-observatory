# Rainfall by municipio, 1981-2025

Three series by municipio, built by `rainfall.py` into `rainfall_series.json`, added on 2026-12-30:

- the rain of each year, in mm;
- the same as a percent of the place's 1991-2020 average;
- that average.

The source is CHIRPS version 3, of the Climate Hazards Center at UC Santa Barbara (CHC). It joins satellite estimates with rain gauges. **The figures are estimates, not measurements.** No key is needed. The Center's page says that the data are in the public domain and also under CC BY 4.0, so the site credits the Center.

## Figures to check a rebuild against

| Series | Puerto Rico | San Juan | Ponce |
|---|---|---|---|
| Rain of 2025, mm | 1,780 | 1,688 | 1,393 |
| Percent of the 1991-2020 average, 2025 | 96% | 94% | 98% |
| Average 1991-2020, mm a year | 1,848 | 1,800 | 1,421 |

`python rainfall.py --check` rebuilds in memory and fails if the published file would change. `tests/test_rainfall.py` holds the Puerto Rico figure of every year and a digest of the 78 municipios, worked out apart from `rainfall.py`.

## How a figure is made

The source gives the total of each year on cells of 0.05 degrees, about 5.5 km. A municipio's figure is the mean of the cells its land touches, each weighted by the land of the municipio in it. Puerto Rico's figure does the same with all the land. The build reads the files cut to Latin America (4 MB a year). Over Puerto Rico they are equal to the global ones (checked for 1981 and 2025).

**Mona, Monito and Desecheo are left out.** They belong to Mayagüez but have no residents and are far drier. With them Mayagüez would read 1,870 mm a year and not 2,190.

**Few cells.** Cataño has less land than half a cell. Culebra and Hormigueros have about one. Arroyo, Barceloneta, Florida, Loíza, Maunabo, Rincón and Trujillo Alto have less than two. Their figures are close to those of the area around them. The file gives the size of each in cells (`few`): the map's window about the dataset names them, and the chat says it when it gives the figure of one.

**Barrios are not published.** Most are smaller than a cell.

## Comparison with NOAA's rain gauges

`python rainfall.py --gauges` compares the cell over each gauge with the gauge, from NOAA's daily files (GHCN-Daily, no key). A year of a gauge counts when it has at least 360 daily readings that passed NOAA's checks. A day with NOAA's measurement flag P ("missing presumed zero") was not read, so it counts as missing. The missing days are not filled in, so a gauge's total can be a little low. Five gauges lie on the line between two cells: the build takes the cell to the south or east. The last column is the average size of the difference in one year, up or down.

| Area | NOAA gauge (height) | Full years | Gauge, mm a year | Cell, mm a year | Difference | Typical difference in one year |
|---|---|---|---|---|---|---|
| North coast | San Juan airport (3 m) | 45, 1981-2025 | 1,500 | 1,589 | +6% | 13% |
| North coast | Manati 2 E (76 m) | 21, 1986-2014 | 1,639 | 1,734 | +6% | 11% |
| North coast | Mora Camp (125 m) | 28, 1981-2025 | 1,484 | 1,633 | +10% | 16% |
| West | Coloso (12 m) | 30, 1986-2025 | 1,994 | 2,125 | +7% | 12% |
| West | Maricao Fish Hatchery (457 m) | 22, 1981-2008 | 2,559 | 2,688 | +5% | 10% |
| Southwest | Lajas Substation (27 m) | 16, 1981-2002 | 1,171 | 1,194 | +2% | 13% |
| Southwest | Ensenada 1 W (18 m) | 32, 1985-2021 | 817 | 920 | +13% | 19% |
| Southwest | Santa Rita (23 m) | 19, 1981-2016 | 867 | 1,045 | +21% | 25% |
| South coast | Ponce 4 E (21 m) | 31, 1981-2013 | 950 | 987 | +4% | 9% |
| South coast | Coamo 2 SW (111 m) | 13, 1986-2001 | 1,099 | 889 | -19% | 18% |
| South coast | Guayama 1 SW (42 m) | 25, 1994-2024 | 1,384 | 1,370 | -1% | 12% |
| Mountains | Adjuntas Substation (558 m) | 26, 1982-2014 | 1,940 | 2,174 | +12% | 14% |
| Mountains | Toro Negro Forest (868 m) | 15, 1983-2003 | 2,258 | 2,179 | -4% | 10% |
| Mountains | Jajome Alto (719 m) | 33, 1981-2023 | 1,901 | 1,867 | -2% | 7% |
| Mountains | Aibonito 1 S (710 m) | 24, 1994-2025 | 1,532 | 1,503 | -2% | 11% |
| East | Juncos 1 SE (65 m) | 32, 1981-2025 | 1,721 | 1,860 | +8% | 11% |
| East | Fajardo (19 m) | 14, 1982-1995 | 1,562 | 2,083 | +33% | 34% |
| East | Roosevelt Roads (10 m) | 22, 1981-2021 | 1,327 | 1,540 | +16% | 18% |
| El Yunque | Paraiso (110 m) | 35, 1981-2025 | 2,611 | 2,902 | +11% | 17% |
| El Yunque | Rio Blanco Lower (34 m) | 22, 1991-2020 | 2,687 | 3,217 | +20% | 20% |
| Culebra | Culebra Hill (71 m) | 7, 2012-2020 | 878 | 838 | -5% | 10% |

All the gauges with five full years or more:

| Period | Gauges | Median difference | Within 10% | Within 20% | Lowest and highest | Typical difference in one year | Correlation between places |
|---|---|---|---|---|---|---|---|
| 1981-2025 | 83 | +6% | 56 | 80 | -19% to +34% | 12% | 0.95 |
| 2016-2025 | 19 | -1% | 16 | 18 | -13% to +31% | 10% | 0.96 |

**What it says.** The estimates put the wet and dry places in the right order, so a figure by municipio is published. They have three limits:

1. **El Yunque.** Pico del Este, on the summit, has no year with 360 readings once the presumed zeros are left out, so it is not in the tables. In its four years with 350 readings or more (1996 and 1999 to 2001) the cell reads 17% less than the gauge (3,598 mm and 4,339 mm). Lower down it reads more: 11% in Paraíso and 20% in Río Blanco. On the east coast, in Fajardo, it reads 33% more. A cell of 5.5 km averages the summit and the slopes. The figures of Río Grande, Luquillo, Naguabo, Ceiba and Fajardo are rougher than the others.
2. **The dry south.** Here the difference goes from 19% less than the gauge (Coamo) to 21% more (Santa Rita, in Guánica). It is 4% more in Ponce, 2% more in Lajas and 13% more in Ensenada. The rain changes quickly between the coast and the hills. The highest difference of all, 34% more, is one gauge in the city of Mayagüez with five full years.
3. **Change over time.** See below.

**Few gauges remain.** CHC publishes the list of stations each month's estimate uses and [a chart of how many there are by country](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/diagnostics/stations-perMonth-byCountry/Puerto_Rico.143.station.count.CHIRPS-v3.0.png). In its lists, Puerto Rico has about 76 stations a month in 1981-1989, 29 in 2024 and 23 in 2025. September and October 2025 have 8 (counted 2026-12-30). The latest years rest more on the satellites than the first ones did.

**The comparison is not independent.** CHIRPS uses many of the same gauges. Its lists of stations name San Juan, Ponce, Guayama, Coloso, Pico del Este and others. A place with no gauge can have a larger error than the table shows.

**Part of the difference is by design.** A gauge catches less rain than falls, because the wind blows some of it past. CHC raises the gauges' figures for that before it uses them, by 6% to 8% on average in Puerto Rico (its correction files). NOAA's figures here are as measured.

## Do not use it for long-term change

The difference between the estimates and the gauges gets smaller over the years:

| Years | Gauges with 3 full years or more | Median difference |
|---|---|---|
| 1981-1985 | 52 | +9% |
| 1986-1990 | 56 | +5% |
| 1991-1995 | 45 | +9% |
| 1996-2000 | 40 | +4% |
| 2001-2005 | 31 | +7% |
| 2006-2010 | 24 | +3% |
| 2011-2015 | 19 | +5% |
| 2016-2020 | 18 | +2% |
| 2021-2025 | 19 | 0% |

The gauges of each period are not all the same ones, but most of the gauges with long records show it too (San Juan airport: +19% in 1981-1990 and -1% in 2016-2025). The number of stations behind the estimate also fell from about 76 a month to fewer than 30 (see above). A comparison of the first years with the last would mix a change in the rain with a change in the estimate. The site makes no claim about long-term change, and its texts say not to use the series for it. The chat does not work out a change between two years: it gives each year asked against the average of 1991-2020 (`against` in the file), with this warning (`trend_note`). The map's legend shows the warning under a shading of the change. Comparing one year with the years around it is safer.

## What it must not be joined to

- **USGS's rain gauges** (`rain_gauges.geojson`): daily rain at 54 spots, for the last hours and days.
- **The Drought Monitor** (`drought_series.json`): a judgment that also weighs soil, rivers and reservoirs. A year with less rain than the average is not always a year of drought.

A question to the chat about the rain of today or of the last days, about rain gauges, about one storm, or about floods caused by rain never gets a year's total (`CH_RAIN_NOW` and `CH_RAIN_EVENT` in `site/js/chat.js`).

## Next year's data

`refresh/sources.json` looks for the file of 2026 every 30 days, and daily in February. Then raise `LAST` in `rainfall.py`, run it with `--refresh`, run `--gauges` and compare with this page. The Center may also correct earlier years.
