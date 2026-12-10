# Legislative districts map layer (decision 127)

The **Legislative districts** layer of the 2D map and the 3D view (Layers tab, Public money): the 40 representative districts of the House of Representatives, colored by the 8 senatorial districts that hold them, with each district's legislators, municipios, barrios and residents. Under the layer, **Show one district** picks one representative or senatorial district: the map frames it, grays out the rest and lists its figures. It is the first way to look at the observatory's data by the districts from which the legislature, which approves the budget, is elected.

## Sources

- **Boundaries.** Census Bureau, TIGER/Line 2024 state legislative districts for Puerto Rico (state 72): `tl_2024_72_sldl` (lower chamber, the 40 representative districts) and `tl_2024_72_sldu` (upper chamber, the 8 senatorial districts) at full resolution, and the cartographic boundary file `cb_2024_72_sldl_500k` (generalized, shoreline-clipped) for drawing. They are the districts of the plan adopted in 2022 after the 2020 Census, used by the State Elections Commission in the 2024 general election. Code `ZZZ` is water and is left out. US Government work.
- **Residents and housing units.** The 2020 Census blocks the observatory already keeps (`network.load_block_table`), with the barrio of each block (`geo.block_barrios`).
- **Legislators.** The House's list of representatives (`camara.pr.gov/representante/`) and the Senate's list of senators (its public data service and each senator's public page on `senado.pr.gov`). No key. The pages state no license; they are public information of the Government of Puerto Rico.

The Constitution (Article III, Section 3) sets 8 senatorial districts that elect two senators each and 40 representative districts that elect one representative each, plus eleven senators and eleven representatives at large (por acumulación); Section 7 adds seats for minority parties, which is why the chambers list more than eleven at large.

## How it is built

`legislative_districts.py` (refresh unit `legislative_districts`, run by a person: `python legislative_districts.py --refresh`; `build.py` runs it from the cache only and builds nothing when `cache/legdist` is missing).

1. Each 2020 Census block goes to the district that holds its internal point (a block in no district would go to the nearest; on 2026-12-09 none did). Residents and housing units are added by district, municipio and barrio.
2. Checks that stop the build: 40 and 8 districts; representative district *n* is in senatorial district *n*/5 rounded up (I San Juan 1-5, II Bayamón 6-10, III Arecibo 11-15, IV Mayagüez-Aguadilla 16-20, V Ponce 21-25, VI Guayama 26-30, VII Humacao 31-35, VIII Carolina 36-40), checked block by block; every resident counted once; the city each senatorial district is named for is inside it; the chambers' pages still read (at least 36 representative districts filled and 8 at large; at least 6 senatorial districts with two senators and 8 at large); at most 6 differences.
3. The legislators are matched to districts from the text of the chambers' pages. An e-mail is kept only at the chamber's own domain (`camara.pr.gov`, `senado.pr.gov`); a telephone is normalized to 787-xxx-xxxx. **Party is not kept** (as decision 119 does for election results).
4. Differences between the chambers' pages and the boundaries are listed in `notes.differences` and printed by the build, for a person to read.

`python legislative_districts.py --check` rebuilds from the cache and compares with the published file, dates aside.

## What is published

`site/data/legislative_districts.geojson` (about 300 KB, 75 KB compressed; it loads only when the layer is switched on):

- `features`: one polygon per representative district, coordinates to 4 decimals; `n` (district), `s` (senatorial district), `p` (residents, 2020 Census), `hu` (housing units).
- `senate`: the 8 senatorial districts: `n`, `roman`, `name`, `house` (its representative districts), `p`, `hu`.
- `districts`: for each representative district, `m` (municipios: id, name, residents and housing units inside the district, and the share of the municipio's residents) and `b` (barrios: id, name, residents, housing units).
- `members`: chamber (`h` or `s`), district (`null` at large), name, official e-mail, telephone, official page.
- `notes`: plan, boundaries, residents, counts of split municipios and barrios, members, differences.
- `built`, `members_read`: when the file was built and the chambers read.

## On the map

`core/facilities.js`, layer `districts` (an `area` layer with a light fill and a dark outline; Okabe-Ito colors for the 8 senatorial districts). The pop-up gives the district, its senatorial district, its residents and municipios (with the share of a split municipio), the representative and the two senators with links to their official pages, e-mail and telephone, the count of legislators at large with links to each chamber's list, and a link to public money by municipio. **Show one district** (`distPicker`, `distCard`) draws a veil over the other districts and a dark line around the one picked (`facilities.js` and `facilities3d.js`, `distShow`), frames it, and lists residents, housing units, municipios and barrios, and its legislators; a senatorial district also lists its five representative districts.

## In the Region menu

The **Region** menu of the Layers tab (Reference, 2D and 3D; `core/regionfilter.js`, `docs/regions.md`) lists the 8 senatorial and 40 representative districts after the regions, each representative district with a short hint of where it is: its municipio and the barrio with the most of its residents when it lies in one municipio ("Distrito 1 · San Juan (Santurce)"), all its municipios when it has up to three ("Distrito 29 · Cayey y Cidra"), else the two with the most residents and how many more ("Distrito 27 · Coamo, Aibonito y 2 más"). The area profile's selector shows the same hints. Picking one frames the map on it and fades the rest of the island, like a region, with any data layer switched on; the address keeps it as `rg=sd-<k>` or `rg=rd-<n>`. The data layers are not cut.

## Checks

- 2026-12-09: 3,285,874 residents; representative districts from 80,278 to 85,735 residents; senatorial districts from 403,309 (II Bayamón) to 421,536 (IV Mayagüez-Aguadilla); 29 municipios and 84 barrios split between representative districts; 53 representatives (40 by district, 13 at large) and 28 senators (16 by district, 12 at large) on the chambers' pages.
- Differences on 2026-12-09: the House's page names Salinas for district 27, but no Salinas resident lives in it (Salinas is in district 30); a representative at large and a senator of district VII have no valid official e-mail on their chamber's page (none listed, and one at a misspelled domain), so none is shown for them.

## Public money and every dataset by district (decision 127, step 4)

- **Public money:** section 10 of the Public spending page, My legislative district (`public-spending.html#pd=rd-27`; `docs/spending.md`).
- **Every dataset:** the area profile of a district (`profile.html?district=rd-27`; `docs/regions.md`), with the datasets added up from its municipios, each split municipio counted by its share of residents in the district.
- The layer's pop-up and the card under its picker link to both.
