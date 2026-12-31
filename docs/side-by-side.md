# Side by side on the map (decision 132, step 4, 2026-12-10)

With two datasets or more on the 2D map, "Side by side" shows each one as its own map of Puerto Rico, one beside the other. It answers "where is each of these high?" for three or four datasets, which one map cannot: a map shades two datasets together (the two-dataset grid, cut in thirds), and a third color scale on top would hide the first two.

- **Code:** `site/js/sidebyside.js`, with `core/minimap.js` for the small maps. `economy.js` loads both, and their Spanish (`es.map.sidebyside.js`), the first time it opens (`ecSideLib`). The map's first load does not grow.
- **Opened from:** the map legend ("See them side by side", under the blocks), the On the map panel ("Side by side", a button that stays pressed while it is open), a layer card that is shaded but not on the map ("See it side by side"), the notice shown when a third shaded dataset is added, the chat's answer for three or four datasets ("See them side by side") and a link with `sv=1`.
- **Closed by:** "Back to the map", the same panel button, Escape, or turning datasets off until fewer than two are on.

## What it shows

- **Up to four maps**, one for each dataset on the map, in the order of the layer cards (the first two are the ones the map shades together).
- **Each map shows its dataset alone**, the way the map would show it by itself: a shaded dataset with its own five classes and colors, a dataset of symbols as its circles at each municipio's center. Its size key is drawn at the small map's scale, so a circle in the key is as big as a circle of the same value in the map beside it (the map's own key is for the map's larger pixels). A less reliable value is hatched (shaded) or dashed (circles), as on the map (`core/reliability.js`).
- **Each map has its own legend**: the block the map's legend shows for that dataset alone (`Core.stack.blocks`).
- **A note says the classes differ**: compare where values are high or low, not one map's colors with another's.
- **The year, the base year and every setting** of a layer (rescaling, classes, colors, opacity) follow the map: changing them redraws the maps.
- **A dataset with no value for the year shown** is left out, as on the map (each layer shows the year on the year bar), and the note names it.
- **A fifth to eighth dataset** is not drawn here; the note says how many are left out and points to the workbench's Small multiples, which show up to eight, and one dataset across the years.

## One place in every map

A click on a municipio in any small map, or the Place menu, picks it out in every map with a dark outline and gives its value under each map. It is also selected on the map below, so "Back to the map" returns to it.

## Where all conditions hold (decision 132, step 5)

Each map has a **Condition** menu. When at least one map has a condition, one more map, above the others, shades only the municipalities that meet every condition, in one color, and lists them; a name in the list picks it out in every map. It answers "where do all of these hold?" in one map and one color, as PolicyMap's multi-layer maps do [13].

- **High** and **Low** are the top and bottom thirds that the map uses when two datasets are shaded together (`E.gridBreaks`: the year shown, unless "Same classes in every year" is chosen; the lowest value alone when it fills a third or more). So "high" here is "high" in the two-dataset legend. A value on a limit is in the lower group, as in the grid. The menu gives the limit: "High: above 51.8%", "Low: up to 45.0%".
- **Above Puerto Rico** and **Below Puerto Rico** compare with the value for the whole island, which the menu gives. A value equal to it is neither. A dataset without a value for the whole island (`noIsland`, such as the property tax rates) offers neither.
- **Above and below the region** (decision 133, step 3a): with a region of whole municipios picked (the legend's "Groups within" or the Region menu of Reference), each menu also offers above or below the region's value, made as the regional profile makes it (`docs/regions.md`): exact for a sum over a sum or a pooled rate, an estimate marked ≈ for an average weighted by residents, land or what the figure is about. A count or a total itself offers neither, and neither can be chosen when a municipio of the region has no value. With the groups cut within the region, only its municipios are compared: the rest are shown and counted as outside it, and the total is the region's.
- **Counts:** how many meet every condition, how many do not, and how many have no value for one of the datasets (left out, in white).
- **Hatched:** a municipality that meets every condition but where at least one of its values is less reliable (`core/reliability.js`).
- **The link** keeps the conditions: `sw=` with one code per map, in their order (`hi`, `lo`, `gt`, `lt`, or `-` for none), for example `sw=hi.-.lt`. Above and below the region are `rg` and `rl`; their region is the link's `rg=`.
- **With no condition**, a line says how to start, and nothing else changes.

## See the relation (decision 132, step 6)

With two datasets shaded together, the map legend offers **"See the relation (scatter plot)"** beside "See them side by side". It opens the workbench's Scatter view of those two datasets (`economy.js` `ecRelation`): the first across and the second up, as the arrows of the two-dataset legend place them (→ and ↑). A click on a dot already selects its municipality on the map (`workbench.js`) [20, 21]. If side by side is open, it closes first.

## On a phone

One map at a time (below 640 px wide), with a tab for each dataset. The arrow keys, Home and End move between tabs.

## Layout

The view covers the map (`#map`), under the On the map panel (z-index 860 against the panel's 870), so the panel and its button stay usable. With the panel pinned open on a wide screen, the view leaves room for it on the right. While it is open, the map's own legend, hover box and zoom buttons are hidden.

## A third and fourth shaded dataset

Before this step, a third shaded dataset was refused ("A map can shade two datasets together"), and the chat turned a third dataset into circles. Now:

- **The engine allows four shaded layers** (`E.MAX_FILLS = 4`, `docs/engine.md`). A fifth is refused, with "Four datasets are shaded already, the most side by side can show".
- **The map shades the first two** (`E.fillColors` uses the first two shaded layers). The others are listed in the legend ("Also shaded, not on this map") and their cards say so, each with a button to the side-by-side view.
- **The chat shades up to four datasets** (`chPlan`), rates first, and its answer marks the third and fourth "shaded, side by side" and offers "See them side by side" first. The 3D view still shows two datasets, as height and color.

## Sources

The plan, `VIEWPR/MULTI_DATASET_MAP_PLAN_2026-12-10.md` (steps 4 and 5), gives the reasons: beyond two datasets, put the maps side by side or filter, rather than stack more marks [11]; readers without training in maps prefer one dataset per map [8]; small multiples stay for many maps and for years; and for many datasets, a map of the places where every condition holds [13]; a scatter plot linked to the map shows how strongly two datasets are related [20, 21]. The numbers are those of the plan's list of sources.

- [8] Korycka-Skorupa, J. (2025). *Abstracts of the ICA* 10:151. https://doi.org/10.5194/ica-abs-10-151-2025
- [11] Gleicher, M. et al. (2011). Visual comparison for information visualization. *Information Visualization* 10(4). https://doi.org/10.1177/1473871611416549
- [13] PolicyMap. Making a Multi-Layer Map. https://policymap.helpdocs.io/multi-layer-map/making-a-multi-map
- [20] Anselin, L., Syabri, I. and Kho, Y. (2006). GeoDa. *Geographical Analysis* 38(1).
- [21] Monmonier, M. (1989). Geographic brushing. *Geographical Analysis* 21. https://doi.org/10.1111/j.1538-4632.1989.tb00879.x

## Tests

- `tests/core.test.js`: the small map gives every place its index (`data-i`), the place picked out an outline on top, hatching and circles at their place; the engine keeps four shaded layers from a link and drops a fifth; a layer card that is shaded but not on the map says so and offers side by side.
- `tests/ask_review.test.js`: three datasets in an answer are all shaded, the third is marked "shaded, side by side", and the answer offers side by side first; two datasets offer the scatter first; the 3D view offers no side by side.
- `tests/activelayers.test.js`: the On the map panel shows the Economy tab's buttons, none before it loads.
- `tests/sidebyside.test.js` (step 5): for 300 random sets of two to four datasets, each with a condition or none, the municipalities named are exactly those a direct comparison finds, and the counts, colors and link codes agree; each condition gives its limit; a value equal to Puerto Rico's is neither above nor below, and a value on the upper limit is not high; no Puerto Rico condition without an island value. Three deliberately broken versions of the rules each fail it.
- `tests/sidebyside.test.js` (decision 133, step 3a): the region's value of nine datasets in each of the 8 regions against the sum over the sum, the pooled rate and the weighted average written apart, with ≈ on the estimates; a value equal to the region's is neither above nor below it; for 300 random sets of conditions with a random region, cut within it or not, the municipalities named are those a direct comparison finds, and the rest of the island is outside the region when the groups are cut within it.
