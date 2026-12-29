# How much of the trees came back after Hurricane María

Code: `tree_regrowth.py`. Measurements: `docs/analysis/tree-regrowth-2026-12/plots.json`. It continues `docs/tree-height.md`, which measures the loss.

**The answer.** By 2024 Puerto Rico's trees had grown back about 55% of the height they lost (50% to 60% with 95% confidence). Their tops stood 13.6 m over the ground before the hurricane, 9.8 m after it and 11.8 m six to seven years after it: 87% of the height before (86% to 89%).

| 200 random wooded places | Before (2016-2017) | After (2018-2019) | 2023-2025 | Lost | Grown back | Share grown back (95% range) |
|---|---|---|---|---|---|---|
| All | 13.6 m | 9.8 m | 11.8 m | 3.8 m | 2.1 m | 55% (50 to 60) |
| The third that lost least | 10.5 m | 9.3 m | 10.2 m | 1.2 m | 0.9 m | 78% (54 to 103) |
| The third in the middle | 12.7 m | 9.3 m | 11.1 m | 3.4 m | 1.8 m | 52% (40 to 62) |
| The third that lost most | 17.5 m | 10.7 m | 14.2 m | 6.7 m | 3.5 m | 52% (47 to 57) |

- 38 of the 200 places were as tall as before or taller. 14 were lower than after the hurricane.
- West, center and east do not differ clearly: 57% (49 to 65), 55% (47 to 62) and 52% (38 to 64). The limits are 66.6 and 66.1 degrees west.

## The third flight

Project `PR_PuertoRicoUSVI_D24`, flown from 27 December 2023 to 20 March 2025 (USGS's list of lidar projects, WESM). Most of the 200 places were flown in 2024. María crossed on 20 September 2017.

USGS publishes this flight only as 10,143 plain LAZ files of about 200 MB, one for each km2. No surface heights are published, so it cannot yet be compared cell by cell as the first two were. That is why this is a sample and not a map.

## Method

1. The places are the ones of `tree_height.py`: 60 x 60 m, chosen at random. The first 200 that are at least half wooded land were read, in the order chance drew them, and the first 20 with almost no trees, to check the heights. The number was set by the time the USGS server takes, not by the results.
2. A LAZ file is cut in pieces of 50,000 points, and the first point of each piece is stored uncompressed. The program reads the list of pieces and those first points, and then only the pieces over the place: about 5 MB instead of 200.
3. A place left with an empty square of 5 m is read again with a wider margin. After that, 5 of the 220 still had from 2 to 7 empty squares of 144; only the cells that all three flights saw count.
4. In each place the three flights are thinned to the same number of pulses. The top is the mean of the highest first return in cells of 2 m. The bare ground of the 2023-2025 lidar goes under all three.
5. The ranges come from drawing the 200 places again 4,000 times.

## Checks

- **Ground that should not change.** In the 20 open places the ground of the second flight is 0.08 m higher than that of the first, and the third is 0.05 m higher. The heights of the three flights agree to better than 0.1 m, against 2.1 m of regrowth.
- **The loss again.** These 200 places give 3.8 m of loss, the figure `tree_height.py` publishes for Puerto Rico.

## What it does not say

- **Nothing about one barrio or municipio.** There are two or three places for each municipio. The figures are for Puerto Rico and large parts of it.
- **Not the same trees.** New trees that fill a gap count as height that came back. Height is not the kind of forest, its wood or its health.
- **Not new woods.** Land that had no trees before the hurricane and has them now is not in the sample.
- **Not only María.** Cutting, fire, landslides and Hurricane Fiona (2022) between the flights count too.
- **The third with the smallest loss is uncertain**, because a share of a small loss moves a lot.

## Rebuild

```
pip install -r requirements-basedata.txt "laspy[lazrs]"
python tree_height.py             # only if cache/treeheight/ is empty
python tree_regrowth.py --read    # one to two hours; run it again if a place failed
python tree_regrowth.py --collect
python tree_regrowth.py           # the figures of this page
```

The program asks the USGS server for something at most every 1.2 seconds, because it refuses more. If USGS or Planetary Computer publishes the surface heights of this flight, the comparison can become a map by barrio.
