# Visitor economy: the results of FPR's VEP model

The Knowledge Area page `visitor-economy.html` shows the results of Foundation for Puerto Rico's Visitor Economy Performance (VEP) model. The model runs in
Microsoft Fabric and is refreshed every month. `visitor_economy.py` copies its results into `site/data/visitor_economy.json`; the page reads that file.
HANDOFF decision 116.

## What the page shows

The page has the tabs of the model's report "VE Output", without its two notes tabs.

| Report tab | Page section | Result tables read |
|---|---|---|
| VE Annual | Headline figures; 2 · Where visitors stay | `lodging_model_yoy` |
| Visitors & Spend Trend | 1 · Visitors and spending over time | `visitor_arrivals_spend_trend`, `growth_option_visitors`, `growth_option_spend` |
| VE Annual by Region | 3 · The East region | `ve_region_yoy` |
| Job Impact | 4 · The jobs that spending supports | `job_impact_summary_txt`, `job_impact_table`, `job_impact_multipliers_txt` |
| GDP and GNI | 5 · Contribution to GDP and GNI (held) | `gdp_gni_summary_txt`, `gdp_gni_table` |

The page adds only arithmetic the reader can check: each group's share, the change from the year before, spending per overnight visitor per day (the year's
spending without cruise passengers and day visitors, divided by visitor nights), and the projection the model defines (the current year grown by one of the
model's growth rates).

## What is published, and what is not

The rule: **results are published; inputs are not.**

- **Published.** Totals by year and lodging type for Puerto Rico and for the East region, the yearly trend, and the workers supported by spending category.
  These are FPR's own estimates. The file has a few hundred figures and no record of any hotel, listing, flight or price.
- **Not published: the model's inputs.** Advertised room rates by hotel (collected through the Xotelo API), short-term rental figures (AirDNA, received through
  Discover Puerto Rico), hotel demand files (Discover Puerto Rico) and price observations. Their terms do not allow republishing, and FPR decided that visitors
  to the observatory see them only inside the model's totals.
- **Held: GDP and GNI.** The model team marks that tab "not for external use". The script does not read its tables unless `--include-held` is given, and that
  flag is for a local preview. The page keeps the section hidden when the file does not carry it.

How the rule is enforced:

1. `visitor_economy.py` holds an allowed list (`ALLOWED`): ten result tables and, for each, the columns it may read. Its reader refuses any other table.
2. It keeps only the lodging types and figures it knows (`CATEGORIES`, `METRICS`), so a new column in the model is not published by accident.
3. `check()` refuses a file where the lodging types do not add to the total, where the series are empty, or where a held section is present.
4. `tests/test_visitor_economy.py` checks the allowed list against the names of the input tables, checks the published file for input field names, and checks
   that no workspace or dataset id is in the script.

A stronger separation, recommended (see "Connecting the refresh"): the identity that the refresh uses can read only the semantic model "VEP Final Output
Model", not the workspace, so the inputs are out of its reach even if this script were changed.

## Running it

```
set FABRIC_WORKSPACE_ID=<id of the workspace VEP Model>
set FABRIC_DATASET_ID=<id of the semantic model VEP Final Output Model>
python visitor_economy.py
python docs/analysis/visitor-economy-2026-12/make_page.py
python i18n.py
```

The script signs in with a service principal when `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID` and `FABRIC_CLIENT_SECRET` are set; otherwise with the Fabric CLI
(`fab auth login`) of the person running it. It sends one DAX query per table to the Power BI REST API (`executeQueries`). If Fabric cannot be reached, it keeps
the file it has and exits 0.

Run it after the model's final monthly run (the 10th). The model also runs on the 1st (automatic inputs) and mid-month (air passengers).

## Connecting the refresh

Until the steps below are done, a staff member runs the script each month. To make the refresh automatic:

1. **An identity for the refresh.** An app registration (service principal) in FPR's Microsoft Entra tenant, with no other permissions.
2. **Fabric tenant settings** (a Fabric administrator): allow service principals to use Fabric and Power BI APIs, and allow the "Dataset Execute Queries REST
   API", for a security group that holds that identity.
3. **Access to the results only.** Share the semantic model "VEP Final Output Model" with the identity (Read and Build). Do not add it to the workspace. Because
   the model is Direct Lake, bind it to a fixed-identity connection so the identity needs no access to the lakehouse.
4. **Secrets in this repository** (GitHub Actions): `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID`, `FABRIC_CLIENT_SECRET`, and the variables `FABRIC_WORKSPACE_ID` and
   `FABRIC_DATASET_ID`.
5. **The schedule.** Move the source `fpr_vep` in `refresh/sources.json` from `static` to a unit with `where: "ci"`, add the unit to `rebuild.yml`, and pass the
   secrets to that unit only. The pull request the refresh opens waits for a person (`review: "human"`): a new month changes the headline figures.
6. **The capacity.** The Fabric capacity must be running when the refresh runs. If it is paused, the script keeps the old file and the page does not change.

## Reading the figures

- Estimates, not counts. The model starts from measured nights and rates and adds assumptions (people per room, length of stay, spending per day).
- The latest year is a projection until its twelve months are measured: measured months, then the same months of the year before raised by 3%.
- Up to 2023 the trend uses earlier estimates (spending from Tourism Economics). From 2024 it uses the model, which also counts stays with family or friends
  and short-term rentals. Part of the rise between 2023 and 2024 is the change of method.
- The total of visitors and of visitor nights counts visitors who stay at least one night. Cruise passengers have their own column and are in the spending
  total.
- Jobs are workers on a payroll, from sales per worker in the 2022 Economic Census of Island Areas. Self-employed people and contractors are not counted. Jobs
  supported by residents' spending are held at an earlier estimate.
- The East region is the only region the model covers. Its latest year scales the East's previous year by the island's change for each lodging type.
