# Simulations (`simulations.html`)

A page of the Knowledge Area for simulations: what could happen, step by step, on the map. The first one is storm surge. Built 2026-12-23.

## Rules for every simulation

1. It says "Simulation, not a forecast" beside the map, and what it assumes and leaves out on the same page.
2. A model of our own is published only after a check against real events, with the result shown, and a review by a specialist. A model run by an agency is named as theirs.
3. It points to the official source for emergencies and evacuation, and never replaces it.
4. Results are for areas, never for one house: the surge map stops at zoom 14.
5. It works in both languages, with the keyboard and on a phone. Nothing starts playing on its own.
6. It runs in the visitor's browser: no choice is sent anywhere.

## 1. Storm surge by hurricane category

**The model is NOAA's.** The National Hurricane Center's SLOSH "Maximum of MEOWs" maps for Puerto Rico (November 2018): the deepest water that surge may bring to each place, at high tide, over many simulated hurricanes of one category. They are the maps `exposure.py` already counts residents with (`docs/exposure.md`, section 9).

**`surge_surface.py`** draws them smaller:

- Cells of about 10 m are grouped in blocks of 6 by 6 (about 60 m). A block is wet when at least half of its cells are, with the median depth of the wet ones.
- Depth is kept in the four classes of NOAA's map: up to 3 ft, 3 to 6, 6 to 9, more than 9.
- The five categories go in one indexed PNG of 79 KB. The color of a pixel is a code (its class in each category), not a color to look at. The page reads it once and paints only the pixels on screen, so changing category loads nothing.

| Category | Land that may flood (NOAA's cells) | Drawn in blocks | Residents |
|---|---|---|---|
| 1 | 99.5 km² | 93.8 km² | 15,961 |
| 2 | 159.3 km² | 155.2 km² | 27,108 |
| 3 | 223.6 km² | 220.2 km² | 46,689 |
| 4 | 289.2 km² | 287.4 km² | 70,504 |
| 5 | 368.2 km² | 367.3 km² | 120,934 |

The residents and homes are those of `exposure_municipio.json`. The block drawing loses some narrow strips of coast, most in category 1 (6%).

**Rebuild.** `python surge_surface.py`, only when NOAA replaces the 2018 maps (refresh source `nhc_slosh`, with `python exposure.py --surge --refresh` first). `--check` builds again and compares. Text: edit `docs/analysis/simulations-2026-12/make_page.py`, run it, then `python i18n.py`.

## Adding a simulation

`js/sim_player.js` is the shared play control (numbered steps and a Play button). A new simulation gets its own section on the page, its own data file and a section here.
