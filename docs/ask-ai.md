# The model step of Ask

"Ask the observatory" reads questions with rules ([ask.md](ask.md)). This document specifies an optional step in which a language model reads the question and chooses the map layers and datasets. The observatory still computes every figure.

**Status (2026-12-22): built, off.** Nothing is sent to a model until someone with access adds the settings on the server and a pull request turns the step on in the page. See [Turn it on](#turn-it-on).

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

No text written by the model reaches the page.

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
{"layers": [], "datasets": ["poverty_pct"], "place": null, "order": "highest", "missing": false}
```

| Status | `error` | Meaning |
|---|---|---|
| 400 | `question` | No question, or more than 400 characters |
| 415 | `type` | Not JSON. This also stops other websites from using the function from a browser. |
| 429 | `pace` or `cap` | More than 10 questions in a minute from one address, or the day's limit reached |
| 502 | `model` | The model or the counter failed, or took more than 8 seconds |
| 503 | `off` | The step is off |

The code is in `connector/ask_ai.py`. The instructions for the model are in `connector/ask_ai_prompt.md`. The list of layers and datasets is written at publish time from the site's own registry (`connector/ask_catalog.js`), so a new dataset is included when it's published.

## Settings

Set these in the Static Web App's environment variables. Never write them in the repository.

| Setting | Required | Purpose |
|---|---|---|
| `ASK_AI_ENABLED` | Yes | `1` turns the function on. Any other value turns it off. |
| `ANTHROPIC_FOUNDRY_RESOURCE` | Yes | The name of the Microsoft Foundry resource |
| `ANTHROPIC_FOUNDRY_API_KEY` | Yes | The key of that resource |
| `ASK_AI_COUNTER_URL` | Yes | A shared access signature (SAS) URL for one table in Azure Table Storage, with permission to read, add and update entities only |
| `ASK_AI_DEPLOYMENT` | No | The deployment's name. Default: `claude-haiku-5-5` |
| `ASK_AI_DAILY_CAP` | No | Questions a day for the whole site. Default: 120 |

## The model in Microsoft Foundry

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

## Privacy

**The site currently promises that what a visitor writes in the chat stays in the browser.** Turning this step on for everyone breaks that promise unless the text changes in the same pull request. Three places say it: `site/about.html` (Privacy), the description of the chat in `i18n_src/es/map.json` with its page text, and `i18n_src/dictionary_plain.json`.

Proposed text for the About page. It needs FPR's approval:

> When you ask the chat a question, the question is sent to an artificial intelligence model (Claude, by Anthropic, on Microsoft Azure) that chooses which data to show. The observatory computes the figures. We don't save your question. Don't write personal information. To keep your questions in your browser, select "Answer without AI" under the box.

> Cuando usted hace una pregunta en el chat, la pregunta se envía a un modelo de inteligencia artificial (Claude, de Anthropic, en Microsoft Azure) que escoge los datos que se muestran. El observatorio calcula las cifras. No guardamos su pregunta. No escriba información personal. Para que sus preguntas se queden en su navegador, seleccione «Contestar sin IA» debajo del cuadro.

The function doesn't log or save questions. When something fails, it logs the kind of error only. It keeps visitors' addresses in memory for one minute to apply the limit. The counter table holds a date and a number.

Before launch, confirm in writing how long the provider keeps questions for this subscription, and add it to the text.

## Evaluation

50 questions (35 in Spanish, 15 in English), each with the layers or datasets that a correct answer must include:

| | Right | Time |
|---|---|---|
| Rules alone | 30 of 50 | Immediate |
| Claude Haiku 5.5, its choices | 48 of 50 | 1.9 s (median) |
| Claude Haiku 5.5, what the page then shows | 48 of 50 | Not measured |

The last row passes the model's recorded answers through this code. The two misses are "more older people living alone and less public transportation" (shows transportation only) and "where sea level rises and there are hotels" (shows lodging listings, which the answer key didn't list).

Limits of this test:

- An AI assistant wrote 49 of the 50 questions and every expected answer. Five were chosen because the rules fail them. Real questions from the team could give another result.
- The test called the model through Anthropic's API. **Nothing has been tested with a live model through Foundry yet.** The browser check of this code also used recorded answers.
- The list tested has the same 830 ids as the published one, but 141 lines had other names. Repeat the test with the published list before turning the step on. It costs about $0.32.

A correct choice of layers doesn't mean that the map answers the whole question. For example, the map shows communities over landslide susceptibility, but it doesn't compute which communities are inside a zone.

## Turn it on

1. **Approvals.** FPR's AI approval, the monthly budget, and the privacy text.
2. **Azure.** Create the Foundry resource, the deployment and the counter table. Add the settings above. The public page doesn't change.
3. **Repeat the evaluation** against the deployment.
4. **Pilot.** The team opens the site with `?ai=1` in the address (for example, `/index.html?ai=1`). Only those pages use the model. The parameter isn't a password: anyone who knows it can use the step, within the daily limit.
5. **Review the pilot.** Compare the answers with what the team expected, and add the misses to the evaluation.
6. **Everyone.** In one pull request, set `CH_AI.all` to `true` in `site/js/chat.js` and change the three privacy texts.

## Turn it off

Set `ASK_AI_ENABLED` to `0`. The function answers `503` and the rules answer every question. No publication is needed.

## Tests

- `python connector/test_ask_ai.py`: the settings, the limits, the ids, and that a question is never logged. `connector/bundle_data.sh` runs it.
- `node --test tests/ask_ai.test.js`: that nothing is sent as published, what is never sent, and that any failure leaves the answer of the rules.

## Open decisions

- Who approves the use of AI, the budget, and the privacy text.
- The quota.
- How long the provider keeps questions.
- Whether to use a managed identity instead of a key. The site's managed functions don't support one. It needs a separate Function App, which would also have to serve `/api/mcp`.
