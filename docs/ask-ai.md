# The model step of Ask

"Ask the observatory" reads questions with rules ([ask.md](ask.md)). This document specifies an optional step in which a language model reads the question and chooses the map layers and datasets. The observatory still computes every figure.

**Status (2026-12-22): on in the page for everyone, through Anthropic's API.** The function calls the model only while its settings are present on the server. See [Turn it on](#turn-it-on) and [Turn it off](#turn-it-off).

## Why

The rules find a dataset when the question uses its name or a listed synonym. They miss everyday words and questions with two ideas. For example, "comunidades WCRP con riesgo de deslizamientos" turned on the communities but not the landslide susceptibility layer.

In a test of 50 questions, the rules alone answered 30. Claude Haiku 5.5 chose the right layers and datasets in 48. See [Evaluation](#evaluation).

## How it works

1. A visitor writes a question. The page reads it with the rules first.
2. If the model step is on and the question may be sent, the page posts it to `/api/ask`, a function of this site.
3. The function checks the limits, then sends the question and the list of what the map can show to the model.
4. The model returns ids from that list. The function drops any id that is not in the list.
5. The page shows those layers and datasets, and computes the answer with the same code as before. A note says that an AI model chose the data.

If any step fails, the visitor gets the answer of the rules. There is no error message, because the rules' answer is complete.

### What the model decides, and what it doesn't

| The model chooses | The observatory's code does |
|---|---|
| Up to 3 layers and 2 datasets, by id | Every figure, year, unit, source and caution |
| A place, when the visitor's own words didn't match one | Finds the place among its municipios, or ignores it |
| Highest or lowest | The ranking |
| Whether something asked for is missing | The words that say so |
| Up to 3 other readings of the question, by id | The buttons, with the observatory's own names |

No text written by the model reaches the page.

### Other readings of a question

A question such as "which communities have the best agricultural land?" can be read in several ways. The page answers at once with the model's best reading, and then offers up to three others as buttons ("Did you mean something else?"). A clear question has no buttons.

When the model can't tell what the question asks, it returns nothing to show and the three readings it thinks most likely. The page then asks the visitor to choose one, and puts nothing on the map.

The other readings come in the same answer of the model. A button shows its reading without calling the model again, so it adds no wait and doesn't count against the limits. A dataset replaces the answer's datasets. A layer is added to its layers.

### Regions

The page itself reads the names of the regions in `site/data/geo/regions.json`: the Eastern Region and the seven tourism regions ([regions.md](regions.md)). The model isn't asked about them.

- A question about a region alone ("tell me about the Eastern Region") isn't sent. The answer has the region's municipios, its residents and a link to its profile, and the 2D map outlines it.
- A question about data in a region ("poverty in Porta Caribe") is sent. The model chooses the data, and the page lists the values of the region's municipios. It gives the region's own figure only when it's an exact sum. For a rate or a median, the answer links to the regional profile, which has the rules for it.
- A question that says "region" and names none gets the list, to choose one.

### Layers that must be compared

The page draws several layers and a dataset together, but it doesn't calculate where they coincide. When an answer has more than one, the page says so and asks the visitor to compare them on the map. The page adds this sentence by itself, so it doesn't depend on the model.

### Money by disaster

In the FEMA datasets of assistance and mitigation, each year is the year that a disaster was declared, or the year of the grant. The latest year is only the latest disaster, which can be a small one. When the question names no year:

- A question about one municipio gets the sum of all its years, the amount per resident, and the amount of each year.
- The map and the ranks use the year with the most money for Puerto Rico (2017), and the answer says so.
- "Maria", "Irma" and "Fiona" choose their year. "Latest" keeps the latest one.

### What is never sent

The page keeps these questions on the visitor's device:

- A crisis, a question about a person, an address, or "near me" (the rules in `chat.js` that already handle them).
- A question with an email address, a telephone number, a Social Security number, or a number of seven or more digits.
- Comparisons, profiles, sources, help, and commands, which the rules already answer.
- Every question from a visitor who selects **Answer without AI** under the box. The choice is kept in that browser.

These patterns reduce the risk. They can't catch every personal detail, such as a name, so the page also asks visitors not to write personal information.

## The endpoint

`POST /api/ask` with `Content-Type: application/json`.

```json
{"q": "Where is poverty highest?"}
```

```json
{"layers": [], "datasets": ["poverty_pct"], "place": null, "order": "highest", "missing": false, "options": []}
```

| Status | `error` | Meaning |
|---|---|---|
| 400 | `question` | No question, or more than 400 characters |
| 415 | `type` | Not JSON. This also stops other websites from using the function from a browser. |
| 429 | `pace`, `visitor` or `cap` | One of the [limits](#limits-and-spending) was reached |
| 502 | `model` | The model or the counter failed, or took more than 8 seconds. The page waits 15 seconds, because the function takes several more to start after a time without use. |
| 503 | `off` | The step is off |

The code is in `connector/ask_ai.py`. The instructions for the model are in `connector/ask_ai_prompt.md`. The list of layers and datasets is written at publish time from the site's own registry (`connector/ask_catalog.js`), so a new dataset is included when it's published. Two layers, soils and the land use plan, carry a few words on what they show, because their names don't say it.

## Limits and spending

| Limit | Value | Where |
|---|---|---|
| Length of a question | 400 characters | The page and the function |
| Questions from one visitor | 10 a minute and 40 a day | The function, in memory |
| Questions for the whole site | 120 a day | The function, in a table |
| Spending | US$50 a month | A Claude Console workspace that only this key uses |

At the highest estimated price, 120 questions a day cost about US$24 in a month of 31 days. The limit in the Console is a second stop, in case that estimate is wrong.

When a limit is reached, the visitor gets the answer of the rules, with no error message.

The limits of one visitor are approximate. Each copy of the function counts on its own, the count restarts when the function restarts, and people who share an internet connection share the limit. The limit for the whole site doesn't depend on them.

## Settings

Set these in the Static Web App's environment variables. Never write them in the repository.

| Setting | Required | Purpose |
|---|---|---|
| `ASK_AI_ENABLED` | Yes | `1` turns the function on. Any other value turns it off. |
| `ANTHROPIC_API_KEY` | One of the two | A key of the Claude API. If it's present, the function uses it and not Foundry. Questions are processed in the United States. |
| `ANTHROPIC_FOUNDRY_RESOURCE` and `ANTHROPIC_FOUNDRY_API_KEY` | One of the two | The name and the key of the Microsoft Foundry resource |
| `ASK_AI_COUNTER_URL` | Yes | A shared access signature (SAS) URL for one table in Azure Table Storage, with permission to read, add and update entities only |
| `ASK_AI_DEPLOYMENT` | No | The deployment's name. Default: `claude-haiku-5-5` |
| `ASK_AI_DAILY_CAP` | No | Questions a day for the whole site. Default: 120 |

## The model in Microsoft Foundry (not in use)

The function can use Foundry instead of Anthropic's API. Before a change of provider, repeat the evaluation and change the privacy texts.

- **Model:** Claude Haiku 5.5 (`claude-haiku-5-5`), version 2, which runs on Azure.
- **Deployment type:** Data Zone Standard (US), which processes the questions in the United States. It costs 10% more than Global Standard.
- **Requirements:** a paid subscription that can buy from Azure Marketplace. Microsoft lists subscription types that can't, such as those from a Cloud Solution Provider and those that only have credits. The first deployment needs Marketplace permissions on the subscription.
- **Quota:** one question uses about 45,000 input tokens. The default quota of a pay-as-you-go subscription is 40,000 input tokens a minute, which isn't enough for one question. Before a pilot, confirm the subscription's quota. If it's too low, request an increase. The other way is to shorten the list below the quota and repeat the evaluation. The function caches the list for five minutes, and Microsoft doesn't count cached tokens in the quota, so a list that fits once also serves the questions that follow.

Sources: [Claude in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/foundry-models/how-to/use-foundry-models-claude), [Claude prices](https://platform.claude.com/docs/en/about-claude/pricing).

## Cost

In the test, a question used about 41,500 input tokens and 290 output tokens, or US$0.0047 with processing in the United States. The published list is about 8% longer than the one tested, so expect up to US$0.0064, which includes the price of caching the list. A question that reuses the cached list costs about US$0.0007.

| Questions a day | Highest estimate for a month of 31 days |
|---|---|
| 120 (the default limit) | About $24 |
| 500 | About $98 |

The deployment is billed by tokens and reserves no capacity. We found no fixed charge.

The limit is counted on the server. When it's reached, or when the count can't be saved, the function stops calling the model and the rules answer. A question that fails after it's counted still uses one of the day's questions.

## Why the instructions and the list go in the prompt

Measured on 2026-12-23 with the token counter of the API: the text sent with each question has 48,304 tokens. Nearly all of them are the list of 848 layers and datasets, which includes the names of the 76 WCRP communities. The layer of low spots was added after this count. The instructions don't list combinations. They say how to combine by kind of question, so they don't grow when data are added. The list does, by about 54 tokens for each item.

| Option | For | Against |
|---|---|---|
| Everything in the prompt (in use) | One call. The model sees every item. The list is cached for five minutes at a tenth of the price. | Grows with the list. |
| An [Agent Skill](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) in the API | The model opens the instructions only when it needs them. | Every question needs them. It requires the code execution tool, whose container the model uses to read the file, so there is at least one more step before the answer. Not tested. |
| The site searches first and sends only the closest items | A smaller prompt. | An item that the search misses can't be chosen. A plain word search left out something necessary in 17 of 99 questions, even when it sent 60 items or more. It needs a search by meaning, which is another service. |

Change to the third option when the text approaches 100,000 tokens, about 1,800 items. Claude Haiku 5.5 accepts more, but above 100,000 tokens its price is five times higher ([prices](https://platform.claude.com/docs/en/about-claude/pricing)). Review it sooner if the evaluation starts to fail as the list grows.

## Privacy

The visitor sees a notice under the box before writing, with the button **Answer without AI** and a link to the Privacy section of the About page. These texts say what happens to a question, and must change in the same pull request as the code:

- `site/js/chat.js` (`footAi`): the notice under the box, in English and Spanish.
- `site/about.html` and `i18n_src/es/map.json`: the Privacy section.
- `dictionary_src/entries/views_layers.json` and `i18n_src/dictionary_plain.json`: the entries on the chat.

What they state, and where it comes from:

- **Anthropic deletes a question within 30 days**, with exceptions: a legal requirement, or a question that its systems mark as against its usage policy, which it can keep for up to 2 years. Source: [How long do you store my organization's data](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data), read 2026-12-22.
- **It isn't used to train models.** This is Anthropic's default for its commercial products.
- **The observatory doesn't save it.** The function doesn't log or save questions. When something fails, it logs the kind of error only. The counter table holds a date and a number.
- **Addresses are counted in memory only.** The function turns each address into a code with a key that changes when it starts, and forgets the codes the next day.

## Evaluation

143 questions with the layers or datasets that a correct answer must include, in `connector/eval/questions.json`. `connector/eval/run.py` asks them with the function's own code and the published list, and scores the answers.

The rules alone answered 30 of the first 50. That set was chosen in part from questions the rules fail, so it doesn't measure ordinary use.

Results of 2026-12-23. Each cell has the right answers of each run:

| Set | Previous instructions, five runs | These instructions, three runs |
|---|---|---|
| First, 50 questions | 49, 47, 50, 49 and 48 | 49, 50 and 50 |
| Second, 30 questions | 29, 28, 29, 30 and 30 | 29, 29 and 28 |
| Third, 14: farmland, regions, and questions that can be read in several ways | 14 in all five | 14 in all three |
| Fourth, 20: other kinds of question | 20, 19, 19, 19 and 19 | 19 in all three |
| Fifth, 4: FEMA money, and layers to compare | 4, 4, 3, 3 and 4 | 4 in all three |
| The first five, 118 questions | 116, 112, 115, 115 and 115 | 115, 116 and 115 |
| Sixth, 25: questions of a person who uses the map, and four controls | Not run | 24, 25 and 24 |
| All, 143 questions | Not run | 139, 141 and 139 |

The two columns don't use the same answer key. The key of "Zonas donde sube el mar y hay hoteles" now accepts lodging listings, which are a reasonable answer. That question failed in four of the five earlier runs, so the first five sets show that nothing got worse overall, not that the answers improved.

The median time was 1 second, and the slowest answer took 6.

What still fails, in three runs:

- "niños sin internet" failed in all three: it took children under 5.
- "hospitales en zonas inundables" and "Where would solar panels help the most?" failed in two each. In one, the first of them came back with nothing chosen, although the instructions forbid it. The page then uses its rules.
- "Quiero ver los mayores que viven lejos de un hospital", "¿Qué comunidades WCRP están en zona inundable y lejos de un hospital?" and "¿Qué terrenos agrícolas se inundan?" failed in one each: a layer or dataset was missing.
- The model says that data are missing in about 27 of the 143 answers, and some of them look complete.

Limits of this test:

- An AI assistant wrote most of the questions and nearly every expected answer. Real questions could give another result.
- The instructions have examples close to some questions of the third, fourth, fifth and sixth sets, so those sets don't show how well they work with new questions.
- The model doesn't always give the same answer. The previous instructions gave from 112 to 116 of 118, so a small difference between two versions can be chance.
- A question about something the observatory doesn't have passes if the answer says that data are missing, whatever else it shows.
- The test measures the model's choices, not what the page then draws.

A correct choice of layers doesn't mean that the map answers the whole question. For example, the map shows communities over landslide susceptibility, but it doesn't compute which communities are inside a zone.

## Turn it on

You need an administrator of the Claude Console organization and the Contributor role on the site's resource group. Never write the key or the table's URL in the repository, an issue, or a chat.

1. **Claude Console.** Create a workspace for this use only, set its monthly spend limit (US$50 now), and create an API key in it.
2. **Azure Storage.** Create the table `askcounter` in the site's storage account, and a shared access signature for that table only, with permission to read, add and update, HTTPS only, and an expiry date. When it expires, the rules answer every question.
3. **Static Web App > Environment variables.** Add `ANTHROPIC_API_KEY`, `ASK_AI_COUNTER_URL` and `ASK_AI_ENABLED` with the value `1`.
4. **Publish** the page with `CH_AI.all` set to `true` and the privacy texts. Without the settings, the page works and the rules answer.
5. **Check it.** Ask "comunidades WCRP con riesgo de deslizamientos" on the map. The answer must say that an AI model chose the data. Then run the [evaluation](#evaluation).

## Turn it off

Set `ASK_AI_ENABLED` to `0`. The function answers `503` and the rules answer every question. No publication is needed. The page still sends the question to the site's function, which discards it. To stop that too, set `CH_AI.all` to `false` in `site/js/chat.js` and restore the earlier privacy texts.

## Tests

- `python connector/test_ask_ai.py`: the settings, the limits, the ids, and that a question is never logged. `connector/bundle_data.sh` runs it.
- `node --test tests/ask_ai.test.js`: that nothing is sent when the visitor turns the step off, what is never sent, and that any failure leaves the answer of the rules.

## Open decisions

- Whether to use a managed identity instead of a key. The site's managed functions don't support one. It needs a separate Function App, which would also have to serve `/api/mcp`.
- Whether to move to Microsoft Foundry.
