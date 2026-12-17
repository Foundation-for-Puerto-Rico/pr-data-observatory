# Overture places: licences and how the site follows them

The tourism places of the site come from the Places theme of the Overture Maps Foundation. This page says which licences apply, what each one asks,
where the site meets each condition, and what the refresh checks. Code: `places_refresh.py`. Texts and notices: `site/licenses/`. Tests:
`tests/test_places_refresh.py`. The policy this rule belongs to is `docs/governance.md` (principle 1).

The rule of the project: read the terms of a source before using it. If the terms do not allow the use, the data are not used. If they allow it with
conditions, the site meets them and gives its readers what they need to meet them too.

## The licences

Overture lists the contributors of each theme and their licences on its [attribution page](https://docs.overturemaps.org/attribution/) (read on
2026-12-11). For Places:

| Contributor | Licence |
|---|---|
| Meta, Microsoft, PinMeTo, Krick, RenderSEO, DAC, BrightQuery, Birdeye, Uberall, OpenTravel Alliance | [CDLA-Permissive-2.0](https://cdla.dev/permissive-2-0/) |
| Foursquare | [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0), with Foursquare's [notice](https://opensource.foursquare.com/places-notice-txt/) |
| AllThePlaces | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

Every record of the download names its sources and the licence of each (`sources[].dataset`, `sources[].license`). `places_refresh.py` reads them and
stops when a record carries a licence that is not one of these three, so a change of terms cannot reach the site unread.

Overture's other themes (Buildings, Transportation, Divisions) hold OpenStreetMap data under the ODbL. The site uses Buildings under its own source
card (`overture_buildings`, `docs/buildings.md`). Nothing on this page covers them.

## What each licence asks, and where the site does it

All three allow use, changes and publication, also by a nonprofit and also for the public. None asks for payment or registration.

**CDLA-Permissive-2.0.** Whoever shares the data must make the text of the agreement available with it (section 2.1). Results of an analysis carry
no conditions (section 3.1). The data come with no warranty (section 4).

- The text is at `site/licenses/CDLA-Permissive-2.0.txt`.
- The lists of the Tourism supply page (`js/tourism_supply_list.js`) save their rows with the contributor of each listing, the license of that row, the credit line and the address of the notice; the window of a list links to the notice. `tourism_places.json` holds the contributor and license of each place for this (`contributors`, `source`).
- The files that share records (`places.json`, `tourism_places.json`) point to the folder: `meta.json` (`places.licence_texts`, `places.notice`) and
  the `sources.overture` block of `tourism_places.json` and `tourism_supply.json`.
- The file a reader downloads from the map (the places of a municipio, CSV) carries three columns for it: `license` (the licence of the contributor
  of the row, from `meta.json`), `credit` (Overture and the release) and `terms_of_reuse` (the address of the notice). `site/js/app.js`, `placeTerms`.
- `private_schools.geojson` takes the point of one record for each private school: its fields `by` and `lic` name the contributor and the license, and its notes point to the notice (`private_schools.py`, `docs/private-schools.md`). `libraries.geojson` does the same for each public library (`library_points.py`, `docs/library-points.md`).
- Counts, shares, densities and maps of counts are results.

**Apache License 2.0 (Foursquare).** Whoever distributes the data must give a copy of the licence, say what was changed, and keep the attribution to
Foursquare, with the full text of its notice (the licence's section 4 and Foursquare's notice).

- The licence is at `site/licenses/Apache-2.0.txt`.
- Foursquare's notice is at `site/licenses/FOURSQUARE-NOTICE.txt`, whole, followed by FPR's notice of changes.
- The credit of the source card and of `meta.json` carries "© Foursquare Labs, Inc., Apache License 2.0".
- In `places.json` the field `source` names the records that come from Foursquare.

**CC0 1.0 (AllThePlaces).** No conditions. The site credits it with the others.

**Overture's own request.** Overture suggests the citation "Overture Maps Foundation, overturemaps.org" with the date the data were accessed. The
source card and the Knowledge Area page carry it with the release and the day of the download; the maps credit "Places © Overture Maps Foundation"
with a link, and the downloaded file names the release.

## What a reader needs to reuse the list

`site/licenses/OVERTURE-PLACES-NOTICE.txt` says it in plain language, in English and in Spanish: where the records come from, how many listings come
from each contributor and under which licence, what FPR changed, and the three things to do when copying or sharing the list (give credit, pass on the
folder of licences or a link to it, say what was changed). `places_refresh.py` writes the notice from `meta.json`, so its figures follow the data.

The Knowledge Area page "Tourism supply" links to the notice under its sources. The source card of the Data Dictionary links to the notice and to
each text.

The site's own rule is stricter than the licences in one way: it never publishes contact details, nor the name or the location of private homes,
holiday rentals and sensitive sites (`docs/places-privacy.md`). The licences allow publishing them; the owner's rule does not.

## What the refresh checks

`python places_refresh.py --check` exits 1 when:

- a licence text is missing from `site/licenses/` or is not the official text (SHA-256 of the file);
- the notice is missing or no longer says what `meta.json` holds;
- `meta.json` lacks the Overture release or the day of the download;
- the listings by source of `meta.json` are not those of `places.json`;
- a source carries a licence that is not on the list above, or has no name for the notice.

The tests run the same check.

## The steps of a refresh

1. Read Overture's attribution page (https://docs.overturemaps.org/attribution/) against this document. A new licence or a changed notice comes first.
2. `python places_refresh.py --download --dry`: the counts, and the licence of every record. Read the new places against `docs/places-privacy.md`
   and add the reviews to `places_review.json`.
3. `python places_refresh.py`: the place files, the two Tourism supply files and the notice. It takes about 45 minutes on a computer with 16 GB.
4. `python places_privacy.py --check`, `python places_refresh.py --check`, `python tourism_supply.py --check`.
5. `node tests/browser/golden_places.js` (the place counts by municipio in the golden file of the map engine), `python learn.py` (the figures of
   the lessons), `python docs/analysis/tourism-supply-2026-12/make_page.py`, `python i18n.py` (a new Overture category needs its Spanish label in
   `i18n_src/es/map.json`), `python dictionary.py`, `python catalog.py`, `python registry.py`.
6. Update the release, the day and the counts of the source card (`dictionary_src/sources.json`, and its Spanish), and the count tables of the
   place entries (`dictionary_src/entries/places.json`).
7. The tests. `tests/test_places_privacy.py` reports a withheld listing whose name is written in a tracked file: a listing named after public
   geography is recorded there by its Overture id; anything else is a name to remove.

## When Overture changes its terms

1. Read the attribution page and the licence of every new contributor.
2. If the licence is one of the three above, add the contributor's name to `SOURCE_NAMES` in `places_refresh.py`.
3. If it is another licence, read it. When it allows the use, add its text to `site/licenses/`, its name to `LICENCES` and `LICENCE_NAMES`, its
   conditions to this page and to the notice. When it does not, leave those records out of the build (`build.parse_places`) and say so on the source
   card.
4. Run the refresh and the check.
