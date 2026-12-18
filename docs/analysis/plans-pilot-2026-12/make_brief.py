"""Write README.md, the brief of the plans pilot, from site/data/plan_items.json.

    python docs/analysis/plans-pilot-2026-12/make_brief.py

Every figure in the brief is read from the published file, and every item links to its page.
"""
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOC = json.loads((ROOT / "site/data/plan_items.json").read_text("utf8"))
PLANS = {p["id"]: p for p in DOC["plans"]}
V = DOC["vocab"]


def usd(v):
    if v is None:
        return "not stated"
    if v >= 1e9:
        return f"${v / 1e9:,.1f} billion"
    if v >= 1e6:
        return f"${v / 1e6:,.2f} million"
    return f"${v:,.0f}"


def link(r, text=None):
    return f"[{text or r['source_locator']}]({r['source']})"


def items(pid):
    return [r for r in DOC["items"] if r["plan"] == pid]


out = []
w = out.append
w("# What plans say they will do: a pilot")
w("")
w(f"PR Data Observatory | Roadmap area 2 pilot | built {DOC['built']} | [Download the items](../../../site/data/plan_items.json) | [Guide](../../plans.md)")
w("")
NUM_ES = {3: "tres", 4: "cuatro", 5: "cinco", 6: "seis", 7: "siete", 8: "ocho", 9: "nueve", 10: "diez"}
NUM_EN = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
N = len(DOC["plans"])
w(f"> **Resumen en español.** Este piloto toma {NUM_ES.get(N, N)} planes públicos y pone en la base de datos lo que cada uno dice que va a hacer: "
  f"{len(DOC['items'])} acciones, proyectos y programas, cada uno con su costo estimado, los fondos que se buscan, quién lo dirige, "
  "dónde y en qué estado estaba, y el enlace a la página del plan donde lo dice. Un programa encontró cada cita y cada costo en su página. "
  "Las partidas se redactaron con ayuda de IA y una persona todavía no las ha revisado contra la página. Los costos de planes distintos no se suman.")
w("")
w("**Drafted with AI assistance, not yet reviewed by a person.** Every quote and every stated cost below was found on its cited page by a program "
  "(`tools/plans/verify.py`). A person still has to read each item against its page. Each item is what the plan intended on the plan's date, not what happened since. "
  "Costs are the plans' own estimates in dollars of each plan's year: they are never added across plans.")
w("")
w(f"## The {NUM_EN.get(N, N)} plans")
w("")
w("| Plan | Date | Items | Items with a cost | Cost of those items, as estimated |")
w("|---|---|---:|---:|---:|")
for p in DOC["plans"]:
    if p["cost_usd_sum"]:
        cost = f"{usd(p['cost_usd_sum'])} ({p['dollars_of']} dollars)"
    elif p.get("cost_by_year"):   # costs in dollars of several years: one sum per year, no total
        cost = "; ".join(f"{usd(y['usd_sum'])} in {y['dollars_of']} dollars ({y['items']} item{'s' if y['items'] != 1 else ''})" for y in p["cost_by_year"])
    else:
        cost = "the plan gives no costs"
    w(f"| [{p['short']['en']}]({p['url']}) | {p['date']} | {p['items']} | {p['items_with_cost']} | {cost} |")
w("")

# --- The municipal hazard mitigation plans side by side
MUNI = [p for p in DOC["plans"] if p["kind"] == "hazard_mitigation" and p["covers"]["level"] == "municipio"]
if len(MUNI) > 1:
    w(f"## {NUM_EN.get(len(MUNI), len(MUNI)).capitalize()} municipal hazard mitigation plans side by side")
    w("")
    w("The municipal plans share one table layout (chapter 6, \"Plan de Acción de Mitigación\"), so one reader takes them all "
      "(`tools/plans/hmp_tables.py`). Each plan reports the state of its actions on its own date; the words differ from plan to plan, "
      "and the common status below is a reading of those words. Costs are each plan's own estimates and are not added across plans.")
    w("")
    order = ("proposed", "under_evaluation", "prioritized", "in_progress", "funded", "done", "dropped", "unknown")
    w("| Plan | Items | " + " | ".join(V["statuses"][s]["en"] for s in order) + " | Items in a named barrio |")
    w("|---|---:|" + "---:|" * len(order) + "---:|")
    for p in MUNI:
        rs = items(p["id"])
        counts = [sum(1 for r in rs if r["status"] == s) for s in order]
        w(f"| {p['short']['en']} | {len(rs)} | " + " | ".join(str(c) if c else "" for c in counts)
          + f" | {sum(1 for r in rs if r['barrio_geoids'])} |")
    w("")
    w("Hazards the actions address (an action can address several):")
    w("")
    hz = sorted({h for p in MUNI for r in items(p["id"]) for h in r["hazards"]})
    w("| Plan | " + " | ".join(V["hazards"][h]["en"] for h in hz) + " |")
    w("|---|" + "---:|" * len(hz))
    for p in MUNI:
        rs = items(p["id"])
        w(f"| {p['short']['en']} | " + " | ".join(str(sum(1 for r in rs if h in r["hazards"])) or "" for h in hz) + " |")
    w("")
    w("The ten largest cost estimates of the municipal plans, each in dollars of the year its plan states:")
    w("")
    w("| Plan | Item | Status | Cost, as estimated | Where it says so |")
    w("|---|---|---|---:|---|")
    big = sorted((r for p in MUNI for r in items(p["id"]) if r["cost_usd"]), key=lambda r: -r["cost_usd"])[:10]
    for r in big:
        w(f"| {PLANS[r['plan']]['short']['en']} | {r['title_en']} | {V['statuses'][r['status']]['en']} | "
          f"{usd(r['cost_usd'])} ({r['cost_dollars_of']}) | {link(r)} |")
    w("")

# --- Trujillo Alto
pid = "trujillo_alto_hmp_2021"
T = items(pid)
w(f"## Trujillo Alto: {len(T)} mitigation actions and projects")
w("")
by_status = defaultdict(list)
for r in T:
    by_status[r["status"]].append(r)
w("The plan reports where each item stood in 2021:")
w("")
w("| Status in 2021 (the plan's words) | Items | Cost of those items, as estimated |")
w("|---|---:|---:|")
for s in ("proposed", "under_evaluation", "in_progress", "funded", "done", "dropped"):
    rs = by_status.get(s, [])
    if rs:
        words = sorted({r["status_as_stated"].rstrip(".") for r in rs})
        shown = "; ".join(words[:3]) + ("; …" if len(words) > 3 else "")
        w(f"| **{V['statuses'][s]['en']}** ({shown}) | {len(rs)} | {usd(sum(r['cost_usd'] or 0 for r in rs) or None)} |")
w("")
open_rs = [r for r in T if r["status"] in ("proposed", "under_evaluation", "in_progress") and r["cost_usd"]]
w(f"**What still needed money in 2021.** {len(open_rs)} items not reported as done, funded or dropped carry a cost estimate, "
  f"together {usd(sum(r['cost_usd'] for r in open_rs))}. The plan names possible sources, not awards. "
  "The same storm drain study is listed twice (P-7 and PE-20), so this total counts it twice.")
w("")
progs = defaultdict(lambda: [0, 0])
for r in open_rs:
    for g in r["funding_programs"] or ["none"]:
        progs[g][0] += 1
        progs[g][1] += r["cost_usd"]
w("| Possible source the plan names | Items | Cost of those items (an item can name several sources) |")
w("|---|---:|---:|")
for g, (n, c) in sorted(progs.items(), key=lambda x: -x[1][1]):
    w(f"| {V['programs'].get(g, g)} | {n} | {usd(c)} |")
w("")
w("The ten largest of them:")
w("")
w("| Item | Where the plan places it | Cost (2021 $) | Possible sources | Status in 2021 | Page |")
w("|---|---|---:|---|---|---|")
for r in sorted(open_rs, key=lambda r: -r["cost_usd"])[:10]:
    where = ", ".join(r["named_places"]) or "Trujillo Alto"
    w(f"| {r['code']}: {r['title_en']} | {where} | {usd(r['cost_usd'])} | {r['funding_as_stated']} | {r['status_as_stated'].rstrip('.')} | {link(r, 'p. ' + str(r['page']))} |")
w("")
by_b = defaultdict(list)
xw = json.loads((ROOT / "site/data/geo/crosswalk.json").read_text("utf8"))
bname = {r[0]: r[2] for r in xw["units"]["barrio"]}
for r in T:
    for g in r["barrio_geoids"]:
        by_b[g].append(r)
w(f"**Where.** {sum(1 for r in T if r['barrio_geoids'])} items name a Census barrio; "
  f"{sum(1 for r in T if r['named_places'])} name a community, urbanization or sector, which the file keeps as written until community outlines are agreed.")
w("")
w("| Barrio | Items | Codes |")
w("|---|---:|---|")
for g, rs in sorted(by_b.items(), key=lambda x: -len(x[1])):
    w(f"| {bname[g]} | {len(rs)} | {', '.join(link(r, r['code']) for r in rs)} |")
w("")

# --- State plan
pid = "pr_state_hmp_2021"
S = items(pid)
w(f"## The state plan: {len(S)} island-wide actions")
w("")
carried = [r for r in S if r["status_as_stated"].startswith("Marked (*)")]
w(f"Table 6-3 names the agencies, the possible funding sources and the period of each action, but no cost and no priority level. "
  f"{len(carried)} of the {len(S)} actions are marked (*): partially or not completed in the 2016 plan and carried into the 2021 update "
  f"([the note under the table, p. 388]({PLANS[pid]['url']}#page=388)).")
w("")
lead = defaultdict(int)
for r in S:
    for a in (r["lead"] or "").split("; "):
        if a:
            lead[a] += 1
w("| Agency named | Actions |")
w("|---|---:|")
for a, n in sorted(lead.items(), key=lambda x: -x[1])[:8]:
    w(f"| {a} | {n} |")
w("")
fp = defaultdict(int)
for r in S:
    for g in r["funding_programs"]:
        fp[g] += 1
w("Possible funding sources named most often: " + "; ".join(f"{V['programs'][g]} ({n})" for g, n in sorted(fp.items(), key=lambda x: -x[1])[:5]) + ".")
w("")

# --- Recovery plan
pid = "pr_recovery_plan_2018"
R = items(pid)
w(f"## The 2018 recovery plan: {len(R)} economic actions")
w("")
rc = [r for r in R if r["cost_usd"]]
w(f"The plan gives a total cost for {len(rc)} of the {len(R)} courses of action of the Economic sector, together {usd(sum(r['cost_usd'] for r in rc))} in 2018 dollars "
  "(one is a range; the lower end is counted). The plan does not track progress: every item is a proposal of August 2018.")
w("")
w("| Item | Total cost (2018 $) | Possible funders | Page |")
w("|---|---:|---|---|")
for r in sorted(rc, key=lambda r: -r["cost_usd"])[:10]:
    rng = f" to {usd(r['cost_usd_high'])}" if r["cost_usd_high"] else ""
    w(f"| {r['code']}: {r['title_en']} | {usd(r['cost_usd'])}{rng} | {r['funding_as_stated'] or 'not stated'} | {link(r, 'p. ' + str(r['page']))} |")
w("")
placed = [r for r in R if r["muni_geoids"]]
w(f"{len(placed)} name a place: " + "; ".join(
    f"{r['code']} {r['title_en']} ({', '.join(next(m['municipio'] for m in DOC['by_municipio'] if m['geoid'] == g) for g in r['muni_geoids'])}"
    + (", inferred" if r["place_inferred"] else "") + ")" for r in placed) + ".")
w("")
w("## How to read this")
w("")
w("- A **status** is what the plan said on its date. \"Done\" means the plan reported it done.")
w("- A **possible source** of money is what the plan hoped to use. It is not an award.")
w("- **Costs** are each plan's estimates. Plans estimate in different ways and in dollars of different years, so the brief never adds two plans.")
w("- A place marked **inferred** is one the plan describes without naming its municipio.")
w("- Method, rules and next steps: [docs/plans.md](../../plans.md).")
w("")
(HERE / "README.md").write_text("\n".join(out), "utf8")
print(f"wrote {HERE.relative_to(ROOT)}/README.md")
