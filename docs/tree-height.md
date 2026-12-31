# Trees before and after Hurricane María

Code: `tree_height.py`. Published: `site/data/tree_height_series.json` (78 municipios and Puerto Rico) and `site/data/tree_height_barrio.json` (901 barrios). On the map: Analysis tab, group "Environment · Trees before and after María (USGS lidar)".

**The answer.** On average over Puerto Rico's wooded land, the top of the trees was 13.5 m high before the hurricane and 3.8 m lower 7 to 19 months after it: a loss of 28% of the height. Naguabo (38%) and Corozal (37%) lost the most. The dry forest of the southwest lost the least: Guánica 9%, Lajas 15%.

## The two flights

| | Project | Flown |
|---|---|---|
| Before | `PR_PuertoRico_2015` | 26 January 2016 to 16 March 2017 |
| After | `PR_PuertoRico_VirginIslands_2018_D18` | 17 April 2018 to 19 April 2019 |

The dates come from USGS's own list of lidar projects (WESM). María crossed on 20 September 2017. Both flights are read from Microsoft's Planetary Computer, which needs no account.

## Method

1. The 2 m surface heights of each flight are averaged in cells of 10 m. The bare ground of the 2023-2025 lidar goes under both, so an error in the ground cancels out of the change.
2. Wooded land: cells with no building whose surface was 3 m or more above the ground before the hurricane.
3. Cells that rose more than 4 m are left out (0.7% of them). Trees do not grow that fast; they are birds, haze and noise, mostly of the 2019 flights over the center and east.
4. The surface is not the top of the trees: it averages what the laser met inside the canopy. So 640 places of 60 x 60 m were chosen at random and measured from the raw laser points: the highest first return in each 2 m cell, with the denser flight thinned to the pulses of the other. Two lines fitted on the 329 places with enough trees turn the surface into the height of the top before, and its change into the change of the top. The places are in `docs/analysis/tree-height-2026-12/plots.json`.
5. Barrios are the mean of their wooded cells. Municipios and Puerto Rico pool their barrios.

## Checks

- **Roofs.** Large flat roofs should not move. Their median change is 0.06 m, so the two flights share one height reference.
- **Raw points.** The surface and the sample places agree with a correlation of 0.90; one place differs from the corrected surface by about 1.1 m. The places alone give 3.79 m of loss, give or take 0.28 m (95%).
- **No lean by region.** In the 16 municipios with six or more places, the mean error varies by 0.33 m, what chance alone would give (0.32 m).
- **Another source.** Barrios that lost more tree cover in 2017 in the Hansen satellite maps (`docs/tree-cover-loss.md`) also tend to lose more height here (rank correlation 0.36 over 798 barrios). The two measure different things: Hansen counts pixels that lost their cover, this one how much lower the trees stand.

**A map that was not used.** Planetary Computer also publishes a ready-made height above ground (`3dep-lidar-hag`). In 159 test places it showed about twice the loss of the raw points, because the denser later flight met more leaves and branches below the top. An analysis that subtracts those two maps overstates the damage.

## What it does not say

- **Not the loss right after the storm.** The later flights came 7 to 19 months after it, with regrowth already in them, and not at the same time everywhere.
- **Not only María.** Irma, cutting, fire and landslides between the flights count too.
- **Not dead trees.** A tree that lost its crown and lives counts as height lost.
- **Not a ranking of neighbors.** Differences of a few points between two barrios are within the error.
- **Not recovery.** By 2024 the trees had grown back about 55% of the height they lost, measured in 200 of the sample places (`docs/tree-regrowth.md`). There is no map of it: the 2023-2025 flight has points but no surface heights yet.

102 barrios have no value: 65 have fewer than 25 hectares of trees, 22 were not flown in both dates, and 15 have more than 10% of their cells left out as noise.

## Rebuild

```
pip install -r requirements-basedata.txt "laspy[lazrs]" overturemaps
python tree_height.py             # about 10 minutes the first time, seconds from the cache
python tree_height.py --plots     # only to measure the sample places again, about 10 minutes
python tree_height.py --check
```

Both collections are finished, so there is nothing to refresh.
