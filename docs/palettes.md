# Palettes of the data layers, and how they read for people with color-vision deficiency

Plan item 6 (2026-10-06). Every color that a data layer uses is defined once, in `site/js/core/palettes.js`, so a map, its legend and a chart agree. This page says where each palette comes from, what it is used for, and what a color-vision test found. **No palette was changed.** Changing one is a design decision (and changes the golden test of the Economy tab); the findings below are for the project lead and the design owner to decide on.

## The palettes

| Palette | Colors | Used for | Source |
|---|---|---|---|
| `RAMPS.blue` | `#BDE0F2 #8FCAE8 #5FAFDA #338CB3 #205D7B` | the second shaded layer by default (the first until 19 Dec 2026), Housing maps, the 3D columns | FPR design system, blue 100, 200, 300, 500, 700 |
| `RAMPS.green` | `#E4EFB8 #C2D85E #A6BF33 #79901E #47560F` | the third shaded layer by default; any layer from the Colors menu | green 100, 300, 400, 600, 800 |
| `RAMPS.gold` | `#FFE9A8 #FFD96E #FFC83C #FFA600 #B56D00` | the Colors menu | yellow 100, 200, 300, 500, 700 |
| `RAMPS.red` | `#FFD0C9 #FFAB9F #FF8270 #E03220 #8C180D` | the Colors menu | red 100, 200, 300, 600, 800 |
| `RAMPS.gray` | `#CCCCCC #A6A6A6 #808282 #575B5B #2A2E2E` | the Colors menu | even steps of gray down to the charcoal of the design system; since December 2026 it starts darker so its lightest class is not taken for "no value" (finding 1) |
| `RAMPS.teal` | `#D1EEEA #96D0D1 #5BA7B8 #3B7E9A #2A5674` | the Colors menu (since 25 Nov 2026) | not a brand color; a light-to-dark gradient in the manner of CARTO's sequential schemes |
| `RAMPS.purple` | `#F3E0F7 #D4B5E8 #B28FD6 #8B6BBE #5B3F94` | the Colors menu | as above |
| `RAMPS.sunset` | `#F3E79B #FAC484 #EB7F86 #B95E9A #5C53A5` | **the default since 19 Dec 2026** (`DEFAULT_RAMP`): the first shaded layer on the map and the Compare maps, and the fallback for a link with an unknown ramp; the next layers take blue, green, gold, red and gray in turn. Since 21 Dec 2026 also every sequential layer of `core/facilities.js` (tract, hexagon, ZIP and municipio layers such as home loans, businesses, CRECE, FEMA homes, public money, subbarrios, broadband gaps, and the school point measures); kinds, USGS shaking colors and the diverging school change keep their own | as above: yellow to purple, chosen as the default because it is the easiest to read (Francis) |
| `RAMPS.pinkteal` | `#F9C6DA #DBA1CE #A68BC6 #4F93B5 #0E7C86` | the Colors menu | as above: pink to turquoise |
| `RAMPS.yelblue` | `#F7FEAE #B7E6A5 #46AEA0 #089099 #045275` | the Colors menu | as above: yellow to blue |
| `RAMPS.greenred` | `#B7DD8F #F5CB52 #EE9A49 #D7301F #8C1010` | the Colors menu (since 19 Dec 2026) | green to red, for a layer where low is good and high is bad; lightness still falls class by class, so the order reads without telling red from green |
| `RAMPS.redgreen` | `#FAC0AE #EFBB48 #86B44A #3C8A39 #164F1E` | the Colors menu (since 19 Dec 2026) | red to green, for a layer where high is good; built the same way |
| `DIVERGING` | `#B82415 #FF8270 #F2F2F2 #8FCAE8 #205D7B` | scales around a center: index, difference from Puerto Rico, change, location quotient; below in red, above in blue | red 700 and 300, off-white, blue 200 and 700 |
| `DIVERGING_PUOR` | `#5E3C99 #B2ABD2 #F7F7F7 #FDB863 #E66101` | the same scales when the layer's color is purple (`diverging(ramp)`): below in purple, above in orange; the Home and work view uses it so the red road lines stay readable over the shading (decision 123) | ColorBrewer PuOr, five classes |
| `BIVARIATE` | 3 × 3 grid from `#e8e8e8` through orange (`#cf8829`, first layer, read to the right) and blue (`#4685f7`, second layer, read upward) to `#3e4e2c` | two shaded layers together | blue and orange, chosen in December 2026 to stay apart under all three color-vision deficiencies (finding 2; not a brand color) |
| `SYMBOLS` | `#B82415 #205D7B #B56D00 #8B6BBE #2A2E2E` | the color of a layer of sized symbols; decreases in a symbol layer of changes | the 700 and 800 steps of red, blue and yellow, the line palette's purple (finding 3), and charcoal |
| `LINES` | `#2A2E2E #3C8A39 #8B6BBE #B82415 #089099 #79901E #8C180D #E66101` | chart series colors, in order (`--ch-1` … `--ch-8` in `css/charts.css`; Puerto Rico and a comparison have their own colors) | charcoal, then green, purple, red, teal, olive, dark red and orange, chosen in December 2026 so every pair stays apart under the three color-vision deficiencies (finding 4) |
| `NOVAL` | `#EDEDED` | a municipality with no value | a neutral gray |

**Picking the colors of a facility layer (24 Dec 2026).** Every layer of `core/facilities.js` shaded in the default ramp has a "Colors" list in its legend with the same choices as the Colors menu, on the 2D map and in the 3D view. Sunset stays the default for the first one; a second area layer switched on beside it starts in blue, a third in green (`vary`), unless the person picked its colors. A measure drawn in reverse (the year homes were built) stays in reverse. Kinds, the diverging school change and USGS's shaking colors have no list, because their colors carry a meaning of their own. The pick is in the address (`fc=`, `docs/view-state.md`).

The brand rules for documents (no red on gray, white text on blue, and so on) are about print and slides; for a map the question is whether classes and series can be told apart, which is what the test below measures.

## The test

`docs/analysis/palettes-2026-10/colour_vision.py` reads the palettes from `palettes.js` (so the numbers are always those the pages draw) and:

1. simulates the three kinds of dichromacy at full severity (protanopia, deuteranopia, tritanopia; the Machado, Oliveira and Fernandes 2009 matrices, applied in linear sRGB), which is the worst case: partial deficiency is milder;
2. measures how far apart colors are with CIEDE2000, the standard color difference (checked in the script against four published test pairs);
3. compares what must stay apart: neighboring classes and the two ends of each ramp, every pair of colors of the symbol and line palettes, neighboring cells of the bivariate grid and its opposite corners, and the lightest class of each ramp against the no-value gray.

Rules of thumb used to read the numbers: about 2 is the smallest difference an observer notices side by side; **under 5 is hard to tell apart**; 5 to 10 can be told apart with care; 10 or more tells classes apart at a glance. Neighboring classes of an ordered ramp need not reach 10, because their order is carried by lightness and the legend gives the limits in words; two series of a chart or two symbol layers have nothing but color (and a name) to tell them apart, so they should.

```
python docs/analysis/palettes-2026-10/colour_vision.py        # prints the table and writes colour_vision.json beside it
```

## Results (smallest CIEDE2000 of any pair that must stay apart)

| Palette | Normal vision | Protan | Deutan | Tritan | Weakest pair under normal vision |
|---|---:|---:|---:|---:|---|
| ramp blue | 7.8 | 6.9 | 8.1 | 8.5 | classes 1 and 2 |
| ramp green | 6.8 | 6.9 | 6.8 | **4.4** | classes 2 and 3 (tritan: lightest class against no-value gray) |
| ramp gold | 6.0 | 5.8 | **4.7** | 5.1 | classes 2 and 3 |
| ramp red | 9.9 | 8.0 | 8.2 | 9.9 | classes 2 and 3 |
| ramp greenred | 16.7 | 8.7 | 8.3 | 11.8 | classes 4 and 5 |
| ramp redgreen | 16.6 | 5.8 | 10.7 | 5.1 | classes 3 and 4 |
| ramp gray | 7.5 | 7.5 | 7.5 | 7.5 | lightest class against the no-value gray |
| diverging | 20.0 | 16.2 | 19.5 | 24.2 | classes 3 and 4 |
| diverging purple-orange | 23.0 | 21.7 | 15.8 | 17.1 | classes 4 and 5 |
| bivariate grid | 15.2 | 14.3 | 13.9 | 14.5 | cells `[2][0]` and `[2][1]` |
| symbols | 20.5 | 14.6 | 10.5 | 15.1 | blue `#205D7B` and charcoal `#2A2E2E` |
| lines | 9.2 | 6.1 | 6.9 | 9.1 | red `#B82415` and dark red `#8C180D` |

Bold: under 5. The full list of pairs is in `colour_vision.json`.

## Findings, and what each would take to fix

1. **The gray ramp (fixed in December 2026).** Its lightest class `#E6E6E6` was 1.5 from the no-value gray `#EDEDED`, so a municipality in the lowest class looked like one with no data. The ramp now starts at `#CCCCCC` (7.5 from no value) and runs in even steps to the charcoal (`#A6A6A6 #808282 #575B5B #2A2E2E`, neighbors 10.2 to 15.4 apart, where they used to run from 6.0 to 34.8). Grays measure the same for every kind of color vision. The other ramps keep at least 4.4 from the no-value gray.
2. **Bivariate grid (fixed in December 2026).** The old teal and purple grid had its steps along the first layer's axis at 3.5 to 4.6 apart under protanopia, so the cell color no longer said "low" or "medium" for that layer. The new grid mixes an orange ramp (first layer) with a blue one (second layer) by multiplying them over the same light gray corner, `#e8e8e8`. It was picked from 60,000 random pairs of end colors, keeping the high-high corner at a lightness of 30 or more so borders and labels stay visible, by the smallest difference of any neighboring cells or opposite corners under normal vision and the three deficiencies: 13.9 now (deutan), 3.5 before. The legend's axis bars and name chips use the grid's own colors on the dark theme and darker steps on the light one (`#a8650f`, `#2f6fe0`) to keep 3:1 against the legend (`css/economy.css`). The Economy tab's golden file and the two lessons on learn.html that draw the grid were updated with the same nine colors.
3. **Symbols (fixed in December 2026).** The fourth symbol color, olive `#47560F`, was 3.4 from the red `#B82415` under protanopia, so a fourth symbol layer could look like the first. It is now the purple `#8B6BBE` of the line palette (4.3:1 on white), at least 14.6 from every other symbol color under any of the three deficiencies; the closest pair of the five is now blue and charcoal under deuteranopia (10.5). Its name in the layer card's Color list is "Purple". Links store the color by its place in the list, so a saved link that used the fourth color now shows the purple.
4. **Lines (fixed in December 2026).** The old list had green `#79901E` and amber `#B56D00` at 2.9 apart under deuteranopia. The new list was picked from the site's ramps by testing every set of eight colors with at least 3:1 contrast on white: its closest pair is now 6.1 (red and dark red under protanopia), and every color is at least 10 from the Puerto Rico blue `#205D7B` and the comparison gray `#6B7177` that share a chart with them. No set of eight with that contrast keeps every pair at 10, so the chart module still dashes series four to eight and names each line. The dark theme's lighter steps (`css/charts.css`) keep their closest pair at 6.8 (the old ones: 3.2); the purple is the closest to the dark theme's Puerto Rico blue (5.1, under tritanopia).
5. **Ramps green and gold have one weak pair each (4.7 to 4.4)**, between the second and third classes (gold, deuteranopia) or the lightest class and the no-value gray (green, tritanopia). Acceptable for an ordered scale with limits in the legend; noted.

What already helps, and is not color: the legends give the limits and the counts in words; a hatched municipality and a dashed symbol outline mark less reliable values with a pattern (`docs/engine.md`, "Reliability"); symbols carry size; the Economy tab has a table view of every layer next to the map.

## Not covered

Contrast of text on these colors (the legend text is dark on white); the 3D view's lighting; the colors of the context layers (flood, protected land, land use, transit routes), which are outside this palette module; and people with partial or other deficiencies (the full-severity simulation is the worst case for the three kinds above).

## To change a palette

Edit `palettes.js`, run the script, update this page and `colour_vision.json`, and regenerate the golden file of the Economy tab (`tests/browser/make_golden.js`; the colors of 26 stacks are in it) in the same commit, so the change is visible in review. Do not change a palette without the design owner's approval.
