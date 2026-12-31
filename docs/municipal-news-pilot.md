# Municipal news pilot, December 1 to 31, 2026

A local road test of "news about a community" inside the Observatory. It shows headlines about one municipio where people already explore that municipio: the map's Place panel and the area profile. It is **not published**, not a live feed and not a complete month. Nothing collects news on a schedule.

Status: pilot for review. FPR's legal counsel has not reviewed the news sources or the use of Google News, the hand check of about 200 articles that the concept document asks for has not been done, and the AI steps have not been through FPR's "Antes de construir con IA" form or the AI Council. Each of those comes before any publication.

## Where it is

| Place | What it shows |
|---|---|
| Map › Place › Municipality, under the municipio's name and profile link | "Local news", compact: the dates, an overview with sources, topic chips, the five newest stories and a link to the full list |
| Area profile (`profile.html?area=72113#news`), under the title block | The same component, full: every story of the selection, custom dates, named locations, "Load more" and a link to share |

Both draw with `site/js/news.js` from one selection engine, `site/js/core/news.js`. Scripts, styles (`site/css/news.css`), Spanish (`news` module of both pages) and data load the first time a municipio is opened. The pages' first load does not carry them, and if they fail the rest of the page works.

## Extended to December 23 (added 2026-12-23)

The pilot first held December 1 to 21. On 2026-12-23 the two daily scans that followed were added by hand, at a colleague's request: the archive files of December 22 and 23 (the second written at 9:19 AM, Puerto Rico time). It is still a frozen copy, not a feed: nothing was scheduled.

- **Window:** December 1 to 23. "Last 7 days" is now December 17 to 23 and "last 14 days" December 10 to 23.
- **Counts now:** 1,450 archive records, 1,385 stories. 214 are eligible (was 173), with 231 associations in 50 municipios (was 47). 754 wait in the review bucket and 417 are excluded (233 with no Observatory theme, 87 sensitive by the review and 13 by the rules, 51 not news, 28 sports, 5 not Puerto Rico).
- **The 92 new stories that a rule surfaced** each got a review decision, themes and a translation in one Claude Code session, from the headline alone, by the same prompts. 41 are shown. No person has checked them.
- **The scan's own email listed some stories under a wrong municipio** (a San Juan court case under Bayamón and Luquillo; a Barceloneta robbery under Canóvanas). Those are crime reports and are excluded anyway; a place the headline does not name is marked `mentions` and not shown.
- **Links checked on 2026-12-23:** the 18 new eligible stories with the outlet's own link all answered, and each page's title matched the headline. The other 23 are Google News links, which do not show the publisher's page to a plain request; they were not checked. No article text was read or kept.
- **Overviews:** the new dates made 51 saved overviews stale. They were dropped by the build, as designed. 41 were written again for the new selections by the same prompt, and the file now holds 128 (`ai/overviews.json`). Some of the new Spanish texts run a few words over the prompt's 60-word limit.
- **What stays from the first snapshot:** the range run and the brief of December 1 to 21 (`source/range_run`, `source/brief`), and the section below, which describes the first snapshot.

## Frozen again after the collector's rerun (added 2026-12-23, evening)

On the afternoon of 2026-12-23 the news project changed its rules and ran its whole December range again (2:57 PM, Puerto Rico time). That rewrote every archive day, so the copy taken that morning no longer matched its source. The pilot took a new frozen copy of all 23 archive days, the rules, `latest.json`, `status.json` and the investment ledger. The counts in the section above describe the morning copy; these describe the current one.

- **What changed in the collector:** its crime rule gained words (vandalism, disappearances, detentions, charges, sentences and more), "fraude" no longer counts as public interest on its own, and two listing patterns were added. It also searches more outlets: the status file lists 54 sources, up from 19.
- **Archive:** 1,650 records, 1,645 stories. 524 stories are new, 264 that were in the morning copy are gone (the collector dropped them, mostly crime reports), and 20 of the 214 stories shown that morning are among those gone.
- **Review:** 371 surfaced stories had no current decision (350 new, 21 with a changed headline). Each got a place decision, themes and a translation from Claude subagents in one Claude Code session, from the headline alone, by the same two prompts. Three answers were changed by hand to the strict reading the prompts ask for (a photo caption with no amount, a festival with "thousands" of visitors and no count, and a power plant named after San Juan). No person has checked the rest.
- **Counts now:** 301 stories are shown, with 323 associations in 56 municipios and 399 source articles. 797 wait in the review bucket (704 weak place matches, 93 with no supported municipio) and 547 are excluded (343 with no Observatory theme, 83 sensitive, 61 not news, 54 sports, 6 not Puerto Rico).
- **Overviews:** the new selections made most saved overviews stale. 72 were written again by the same prompt and the file holds 149, one for each municipio and window with stories. In San Juan's two widest windows the word limit left some stories uncited (17 of 35 and five of 16); they are still listed under the overview.
- **Investment ledger:** 192 records (one new: a year-end total from the Department of Economic Development and Commerce, DDEC, left out as a total like the others). 162 announcements are shown, as before.
- **Source status on this copy:** all 54 sources answered. The Google News search answered only in part (a "too many requests" reply for Aguas Buenas). Twelve outlet searches found nothing in the window; the collector marks those as quiet, not failed, and the panel does not count them as partial.
- **Links checked on 2026-12-23 (evening):** 31 of the 301 shown stories carry the outlet's own link. The 25 not checked before all answered, and each page's title matched the headline. The other 270 are Google News links, which do not show the publisher's page to a plain request; they were not checked. No article text was read or kept.

## Extended to December 31 (added 2026-12-31)

On 2026-12-31 the pilot took the daily scans the collector had made since December 23. The news project stayed read-only: its scanner was not run, and nothing in it was changed.

- **What was added.** Seven archive files, for December 24, 26, 27, 28, 29, 30 and 31, with 752 records. **There is no scan file for December 25**, and **the scan of December 31 was written at 10:21 AM (Puerto Rico time), so it holds that morning only.** Headlines published on December 25 that later scans found are in the pilot (four are shown). The files of December 1 to 23 and the collector's rules had not changed since the frozen copy of December 23.
- **Not a complete month, not a feed.** The window now reads December 1 to 31, and the page says under it that nothing published after the last read is in the file and that a day without a scan can be missing headlines. Nothing is collected on a schedule.
- **Window:** "Last 7 days" is now December 25 to 31 and "last 14 days" December 18 to 31.
- **Review.** 396 stories went through the same headline-only review and the same theme filter (PROMPT-review.md, PROMPT-relevance.md): the 381 new ones and 15 whose headline the collector had changed. Three corrections were made by hand for consistency with the earlier passes: five automated earthquake pages of one outlet were marked not news, as before; one story placed in Carolina only by a museum's name became a mention; and two headlines about an expected attendance lost the visitor-economy theme, because an expected count is not a reported one.
- **Counts now:** 381 stories are shown, with 413 associations in 63 municipios and 503 source articles. 72 of them were published from December 24 on. 1,246 wait in the review list and 770 are excluded.
- **Overviews.** Every "last 7 days" and "last 14 days" window moved, so its overview was written again from its own headlines; 121 were written by the same prompt, each from the headlines of its own window, and the few whose headlines had not changed were kept. The file holds 146, one for each municipio and window with stories.
- **Investment announcements.** The collector's ledger grew from 191 to 200 records. Of the eight new or changed ones, five are shown and three left out (a total over six manufacturers, a total over 22 municipal projects, and money that goes to another country). 167 announcements are shown; 160 state an amount, 25 state jobs and 94 name a municipio.
- **Links checked on 2026-12-31:** 49 of the 72 newly shown stories carry the outlet's own link. 48 answered; one outlet refused the automated request (too many requests). 46 page titles matched the headline closely and two matched in part, on pages whose address carries the headline's words. The other 23 are Google News links, which do not show the publisher's address.
- **Still true.** No article was opened, no person has checked the AI decisions, and the publication blockers below stand.

## What is in the public repository, and what is not (added 2026-12-23)

The Observatory's repository is public. The pilot's inputs hold every headline the collector matched, with the crime reports and the other stories that are left out as sensitive, so they are **not** in the repository. They stay on the computer where the pilot was built.

| Kept out of the repository | Why |
|---|---|
| `news_src/pilot-2026-12/source/` (the frozen archive, the rules, `latest.json`, `status.json`, the brief, the investment ledger) | Every collected headline, including the ones left out |
| `news_src/pilot-2026-12/reports/` (`decisions.json`, `review-report.md`) | Lists each story left out, with its headline and the reason |
| `news_src/pilot-2026-12/work/` | The inputs and answers of the AI passes, with the same headlines |
| `news_src/pilot-2026-12/ai/review.json`, `text.json`, `relevance.json`, `investments_review.json` | Decisions and translations keyed to those headlines |

In the repository: the code, the published pilot file (`site/data/municipal_news_pilot.json`, only the stories that are shown), `manifest.json` (counts and the checksums of the inputs), the prompts (`ai/PROMPT-*.md`) and the saved overviews (`ai/overviews.json`, which cite only shown stories).

What follows from that:

- `python municipal_news.py` cannot rebuild the file from a clone of the repository. `--check` says so and checks nothing. Wherever this document names one of the files in the table, it means the copy held outside the repository.
- The tests that compare the published file with the inputs are skipped where the inputs are absent, and say why. One test checks the published file on its own. On the computer that holds the inputs, every test runs.
- Whether a redacted copy of the inputs belongs in the repository is a decision for FPR, with the legal review of the sources.

## The snapshot, and how the counts reconcile

The pilot imports **the December archive of the news project** (`data/archive/2026/2026-12-01.json` to `2026-12-21.json`), frozen into `news_src/pilot-2026-12/source/` with a checksum per file (`SNAPSHOT.json`). The range run's `run.json`, the brief and the rules file are kept beside it as provenance. `python municipal_news.py` builds everything from that folder and stops if a file is not the one frozen.

Three snapshots of the same collection exist. They differ because the archive kept receiving records:

| Snapshot | When (Puerto Rico time, December 21) | Matched to a municipio | Possible mentions | Source |
|---|---|---|---|---|
| Saved range run | 2:46 p.m. | 590 | 551 | `runs/range-2026-12-01_to_2026-12-21/run.json` and `stories.json` |
| Brief (the pasted report) | 2:47 p.m. | 610 | 570 | `briefs/2026-12-01_to_2026-12-21-all-of-puerto-rico.md`, "built from the archive" |
| **Archive as frozen (the pilot)** | last written 2:50 p.m. | **620** | **578** | the 21 archive files |

The brief was built from the archive one minute after the range run, when the archive already held the day's ordinary scan as well. The archive was written once more after the brief, which added 10 matched stories and 8 possible mentions. The pilot uses the last and fullest state. `data/latest.json` is not used: it holds seven days and drops fields.

Counts of the pilot (`news_src/pilot-2026-12/manifest.json`, written by the importer, never typed):

| What | Number |
|---|---|
| Archive records (one line of a day's file) | 1,263 |
| Distinct stories (one id; the newest record kept) | 1,198 |
| Records merged as duplicates | 65 (61 stories were seen on more than one day) |
| Stories that pass the place review | 387 |
| **Eligible stories** (shown: they also tie to an Observatory theme) | **173** |
| Municipio associations of those stories | 189, in 47 of the 78 municipios |
| Source articles (each story's link plus each "also carried by" link) | 210 |
| Stories left for review (not shown) | 651: 578 weak place matches, 73 with no supported municipio |
| Stories excluded | 374: 214 with no Observatory theme, 83 sensitive, 48 not news, 24 sports, 5 not Puerto Rico |
| Developments reported by several stories | 32 |
| AI overviews saved | 116 |

Stories, associations and source articles are three different counts. Thirty-one municipios have no eligible story; that is a fact about press coverage and this collection, not about the municipio.

## What makes a story eligible

1. **The collector surfaced it**: its rule-based place match is 0.6 or more (`config/rules.json`, `thresholds.surface`). The 578 weaker matches stay out.
2. **Today's rules of the news project do not exclude it.** The importer runs the current junk, sports and sensitive rules on every headline, because older archive days were written under earlier rules. This caught five more.
3. **A review decision supports the municipio** (`news_src/pilot-2026-12/ai/review.json`). For each municipio of a story the decision is one of: *occurred here*, *affects*, *mentions*, *false match*, *unresolved*. Only the first two are shown. A hotel, team, campus or company named after a municipio is a mention ("Fairmont El San Juan Hotel" is not a San Juan story; "Las Adjuntas" in Caracas is not Adjuntas). The same review excludes crime reports and the deaths or injuries of private individuals that the rules missed, sports, pages that are not news, and stories about places outside Puerto Rico.
4. **It ties to an Observatory theme** (`ai/relevance.json`, added 2026-12-22 after a colleague's review of the first preview). The section is for news that the map or the data can be read against: water and power, roads and transport, public works and buildings, the environment, hazards, the economy and jobs, the visitor economy, housing, health, education, and public money. A festival's dedication, a celebration, a lawsuit, a court or immigration case, party politics and personal stories have no theme and are left out: 214 of the 387. The themes also replace the collector's topic tags as the chips and the topic filter. Rules: `ai/PROMPT-relevance.md`.
5. **It was published inside the window**, by the date in Puerto Rico (UTC−4, no daylight saving time), and has an http or https link.

The review and the theme decisions were made by Claude from the headline, outlet and date alone (prompts: `ai/PROMPT-review.md`, `ai/PROMPT-relevance.md`). It is a filter, not verification. **Confidence in the place is separate from the truth of the report.** Investment, opening, outage and public-funds flags are shown as "Reported, not confirmed" and feed no indicator or event dataset.

`news_src/pilot-2026-12/reports/review-report.md` and `decisions.json` list every story with its bucket and reason. They are not published: they hold the excluded headlines.

**Overrides.** Edit a story's entry in `ai/review.json` by hand: change a relation, set `"exclude"`, or add `"override": "include"` to keep a story a rule excludes. Edit its `themes` in `ai/relevance.json` to bring a story in or take it out by theme. Then run `python municipal_news.py`. No override is in use.

## Geography

- Municipios are the Observatory's own five-digit codes (`site/data/geo/crosswalk.json`); the importer stops on any other code.
- One story record can be listed under several municipios, each with its confidence, where the match was found and why.
- A named location (a barrio, neighborhood, landmark, road or facility) is kept only when the headline itself names it: 36 stories. It is a name and a kind, used as a chip and a filter inside its municipio. **No story has coordinates**, and nothing is drawn at a municipio's center. The collector's own barrio field is not shown: it attached barrios the headlines do not name.
- "Show location" on the map is not built. No location in the pilot is tied to a map feature reliably enough.

## Dates

- Filters use the **publication date in Puerto Rico** (`day`), not the collection date (`collected`) and not the event's date (`event_date`, unknown for every story, so null).
- Windows are closed at both ends. Presets: all (December 1 to 21), the last 14 days (December 8 to 21) and the last 7 (December 15 to 21), anchored to the pilot's last day, not to today. The profile adds a custom start and end.
- Cards show a date and no time. "Collected through" is the last time the collector wrote the archive.
- News dates are independent of the map's yearly timeline.

## The address

| Key | Value | Where |
|---|---|---|
| `nw=` | `last7`, `last14`, or `2026-12-05_2026-12-12`; absent means all | map hash and profile query |
| `nt=` | a theme id (`utilities`) | both |
| `nl=` | a location's name | both |

On the map they follow the existing hash (`#Ponce&c=…&nw=last7`); `core/viewstate.js` keeps keys it does not own, so layers, focus and the 3D link are untouched. On the profile they are query parameters beside `area=`, with `#news` to land on the section. A value that does not read is ignored. A topic or location that the current municipio and dates do not have is dropped, so a filter can never be stuck on with no chip to turn it off.

## The overview

- **AI-generated overview**: written by Claude for each municipio and each of the three windows (116), in English and Spanish with the same sentences and citations (prompt: `ai/PROMPT-overview.md`). Every sentence cites the stories it rests on; a citation opens the source. The importer drops an overview whose evidence is no longer exactly the eligible stories of that municipio and window, and both pages check again before showing it.
- **Highlights for these filters**: any other selection (a topic, a location, custom dates) gets up to three developments in their headlines' own words, the most widely carried first, each with its sources. No narrative is claimed, and a broader overview is never reused.
- Stories of one development are grouped; several outlets carrying one report are counted as carriers, not as confirmation.
- Everything says "Based on collected headlines". No article was read, so there are no excerpts and no article summaries: `evidence` is `headline` and `excerpt` is null for every story.
- No model runs in the browser and no key is in the site. Nothing calls a model when a municipio is clicked.

## Languages

Each headline keeps its original text and language. The other language is a machine translation (`ai/text.json`), labeled on the card, with "View original". A translation is used only while the headline it translated is unchanged; otherwise the card shows the original and says no translation is saved. The interface strings are in `i18n_src/es/news.json`. The publisher's page stays in its own language, and the section says so.

## Links and the preview

The headline opens the collected link in a new tab. 157 of the 173 are Google News links, because that is what the collector stored; they are labeled as such and `resolved_url` is null. Resolving them means calling Google for each, which the pilot does not do. The source preview (hover or keyboard focus on a desktop, the "Preview source" button everywhere, Escape to close) shows the original headline, the outlet, the date, the link and the translation, with the source's text set apart from the AI's. It says that no excerpt is available. No publisher page is embedded.

## Investment announcements (added 2026-12-22)

A colleague asked to keep track of investments in Puerto Rico, with a Johnson & Johnson press release as the example. The municipal scan searches by municipio name, so it misses an announcement that names Puerto Rico and no town. The news project now has a second search for that (`investments.py` there): Google News searches for all of Puerto Rico, in Spanish and English, whose keyword rules read the amount, the jobs and the municipio from each headline and keep a ledger.

The pilot takes a frozen copy of that ledger (`news_src/pilot-2026-12/source/investments/`; first 189 records, ledger of 2026-12-22T18:05Z; taken again on 2026-12-23 with 191 records) and shows it under the local news of each municipio, as **candidates**:

- **What is shown.** 162 announcements with headlines published from 2026-01-12 to 2026-12-23. 155 state an amount, 25 state jobs, and 91 name a municipio (42 municipios). The other 71 name Puerto Rico only: they are listed apart, on the area profile, and counted for no municipio.
- **A row is what a headline says.** The amount and the jobs are the headline's words. The file holds no number to add up (`amount_usd` is not published), and the page never totals them. Nobody has opened the articles or confirmed a company, an amount or the share that is for Puerto Rico.
- **The review.** An AI review of the 191 headlines (`ai/investments_review.json`, rules in `ai/PROMPT-investments.md`) left out 17: eight totals or statistics (an agency's yearly results, jobs created in the economy), six that are not an investment (a donation, a job fair, a yearly budget) and three where the money goes elsewhere. It merged 12 records that repeat another announcement, and marked which rows are public funds. No person has checked these decisions.
- **Two figures for one company stay two rows.** Johnson & Johnson appears with $850 million "in California and Puerto Rico" (flagged: the amount may cover other places) and with $750 million. The pilot does not decide which is Puerto Rico's share.
- **Earlier months are thinner.** January to November come from Google News history, which returns fewer old stories. A month with few rows was not a slower month.
- **The same exclusions apply.** Today's rules for crime, deaths and injuries are run on every headline; none was left out by them.
- **Not official data.** Nothing from the ledger is written into an indicator, an event dataset or a map layer. A municipio is not colored or ranked by it.

To take a newer ledger: delete `source/investments/`, copy the two files again with a new `SNAPSHOT.json`, review the new headlines (a record whose headline changed since its review is not shown), and run `python municipal_news.py`.

Before publication, on top of the known limits below: a person confirms or rejects each row in the news project's ledger (its `status` field), and FPR decides whether confirmed rows become a dataset of their own.

## The collector's own files (added 2026-12-23)

The news project names four things in its `data` folder for the Observatory to read. The pilot now holds a frozen copy of each.

| File | What it is | How the pilot uses it |
|---|---|---|
| `archive/2026/<date>.json` | One file per day, every matched story | The source of every story (`source/archive/`) |
| `latest.json` | The last seven days, grouped by municipio | A check, not a second source (`source/feed/latest.json`). It holds the same records as the archive: 342 surfaced and 287 possible stories in the evening copy of December 23, all found in the archive. A story in it that the archive lacks stops the build |
| `status.json` | When each source last worked | Shown under "About this coverage" (`source/feed/status.json`): the time of the last read and how many sources answered |
| `investments.json`, `investments.csv` | The investment ledger | The investment announcements (`source/investments/`) |

On the morning read of December 23 all 19 sources answered (the evening copy is described under "Frozen again" above). The Google News search answered only in part: it returned "too many requests" for Aguadilla, Añasco, Salinas and Toa Baja, so headlines for those four municipios may be missing from that read. The panel says a source answered in part; the collector's error text stays in `manifest.json` and is not published.

Not copied on: the weather alerts in `latest.json`. They are official National Weather Service alerts that expire within hours, so a frozen copy would show alerts that are over. The panel leaves the alert source out of its count because the alert source is left out with them.

### Different amounts across outlets (added 2026-12-23)

The ledger keeps every amount its rules read from the headlines of one announcement (`amounts_reported_usd`). When those differ at three significant figures, the row carries the warning "Outlets report different amounts". Nine announcements do, among them Boston Scientific in Dorado ($24 million, $50 million and $50.8 million) and the Dorado del Mar golf club ($12 million, next to a $700 million headline about a resort in the Bahamas). The other amounts are not published: the row shows the lead headline's own words and tells the reader to check. The ledger's guess at the company name is not published either, because it is a keyword guess and is often wrong.

## Refreshing later

Nothing is scheduled. To import a newer archive: delete `news_src/pilot-2026-12/source`, run `--freeze` on the news project, `--batches`, the review prompt on each batch, `--merge-review`, a build, the theme decisions for the new stories in `ai/relevance.json` (a new story with none is held as `themes_not_reviewed`), a build, `--overview-inputs`, the overview prompt, `--merge-overviews`, and a last build. Stories already reviewed keep their decisions if the earlier `review.json` is merged first; that step is not written yet. A real feed would need the legal review, the hand check, a resolved-link step and a decision on who reviews AI output.

## Known limits

- **The themes are AI decisions from headlines.** They replaced the collector's topic tags, which were word rules and often wrong. A borderline story (a store opening with no amount, a nuisance complaint) can fall on either side.
- The review and the translations are AI output that no person has checked.
- Coverage is uneven: Manatí has 17 eligible stories (all about one whale stranding), San Juan 15, eight municipios have one, 31 have none.
- Four days of the range scan hit Google's result cap, so some stories may be missing (`run.json`).
- The same development can sit in two groups when its stories fell in different review batches.
- The data file is one download of about 0.3 MB (about 90 KB compressed) on first use. A feed would be split by municipio.

## Files

| File | What |
|---|---|
| `municipal_news.py` | Importer: freeze, build, check, and the merge steps of the AI passes |
| `news_src/pilot-2026-12/source/` | The frozen inputs and `SNAPSHOT.json` |
| `news_src/pilot-2026-12/ai/` | Review decisions, theme decisions, translations, overviews and the prompts |
| `news_src/pilot-2026-12/work/` | The batches given to Claude and its raw answers |
| `news_src/pilot-2026-12/manifest.json`, `reports/` | Counts, provenance and the review report |
| `site/data/municipal_news_pilot.json` | The public file: eligible stories only |
| `site/js/core/news.js`, `site/js/news.js`, `site/css/news.css` | Selection engine, component, styles |
| `tests/news.test.js`, `tests/test_municipal_news.py` | Tests |
