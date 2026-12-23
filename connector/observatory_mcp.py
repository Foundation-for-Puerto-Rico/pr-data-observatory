# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=2.3,<3", "pillow>=11"]
# ///
"""MCP server for the PR Data Observatory.

Gives Claude read access to the observatory's published data: the catalog, the
data dictionary and every per-municipio series, plus links that open the map
with the right layers on. It reads the same public JSON files the site serves,
so it needs no key and holds no data of its own.

Run it locally (Claude Desktop or Claude Code, stdio):
    uv run --script connector/observatory_mcp.py
Serve it over HTTP for claude.ai (streamable HTTP on /mcp):
    uv run --script connector/observatory_mcp.py --http --port 8000

Environment:
    OBSERVATORY_URL   site to read and link to (default https://observatory.foundationpr.org)
    OBSERVATORY_DATA  a local site/data folder to read instead of the site (tests, offline)
"""

import base64
import json
import logging
import os
import sys
import unicodedata
import urllib.parse
import urllib.request
from functools import lru_cache

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations

import show_map as drawing

SITE = os.environ.get("OBSERVATORY_URL", "https://observatory.foundationpr.org").rstrip("/")
DATA = os.environ.get("OBSERVATORY_DATA")
PR_ID = "72"  # the Puerto Rico total row in every series file
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=False)

mcp = MCPServer(
    "observatorio-pr",
    instructions=(
        "PR Data Observatory (Foundation for Puerto Rico): open public data on Puerto Rico's "
        "78 municipios, by field (population, economy, housing, health, hazards, environment, "
        "infrastructure, public money and more). Start with search_datasets, then get_values, "
        "get_trend or municipality_profile. Before you report a number, read describe_dataset "
        "for its definition and cautions. State the year, the unit and the source of every "
        "figure, and say patterns, not causes. When the person asks for a map, or when the answer "
        "compares places, call show_map; otherwise give a map_link so readers can see the data. "
        "Reply in the user's language (Spanish when mixed)."
    ),
)


@lru_cache(maxsize=None)  # ponytail: cached for the life of the process; restart after a site build, or add a TTL if hosted long-running
def load(name: str):
    """Returns one published data file, parsed."""
    if DATA:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(f"{SITE}/data/{name}", headers={"User-Agent": "observatorio-pr-mcp"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fold(s: str) -> str:
    """Lowercase without accents, so "Mayaguez" finds "Mayagüez"."""
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=None)
def dictionary():
    """Data dictionary entries by catalog id (unit, domain, ...)."""
    return {e["id"]: e for e in load("dictionary_list.json")["entries"]}


@lru_cache(maxsize=None)
def catalog():
    """Catalog rows as dicts, with the Spanish name added.

    Where the dictionary has no Spanish name yet, name_es is the English name and
    name_lang is "en", as on the dictionary page."""
    idx = load("catalog_index.json")["index"]
    es = load("dictionary_list_es.json").get("names", {})
    rows = [dict(zip(idx["fields"], r)) for r in idx["rows"]]
    for r in rows:
        r["name_es"] = es.get(r["id"]) or r["name"]
        r["name_lang"] = "es" if es.get(r["id"]) else "en"
    return rows


def econ_key(r):
    """The series key of a catalog row shaded on the map's economy layer, or None."""
    return r["map"][1] if r["map"] and r["map"][0] == "econ" else None


# Weights that pool a municipio snapshot share into a Puerto Rico value: field -> weight field
# (a share of tourism places, of residents, of land). A field that is not here and holds counts is summed.
POOL = {
    "sfha_pct": "assets", "transit_pct": "assets",
    "assets_per_1000_residents": "population_2020", "assets_per_km2": "land_km2",
    "pop_served_pct": "population_2020", "pop_served_active_pct": "population_2020",
    "pop_walk_pct": "population_2020", "pop_walk_active_pct": "population_2020",
    "protected_land_pct": "landuse_km2", "urban_pct": "landuse_km2",
}
NO_TOTAL = {"gross_rent_change_pct", "uber_listed"}  # a change in medians and a yes/no: no Puerto Rico value to compute


def weight(m, w):
    x = m.get(w)
    return sum(x.values()) if isinstance(x, dict) else x


def pr_value(field, munis, names):
    """A Puerto Rico value for one municipalities.json field: counts summed, shares pooled; None when it can't be computed."""
    if field in NO_TOTAL:
        return None
    rows = [munis.get(n) for n in names if n in munis]
    vals = [m.get(field) for m in rows]
    if not rows or any(v is None or isinstance(v, bool) or not isinstance(v, (int, float)) for v in vals):
        return None
    w = POOL.get(field) or ("access_n" if field.startswith("acc_") else None)
    if w is None:  # only whole counts are summed; a share, median or average with no known weight has no total
        return sum(vals) if not field.endswith("_pct") and all(isinstance(v, int) for v in vals) else None
    ws = [weight(m, w) or 0 for m in rows]
    places = max(len(repr(float(v)).split(".")[1].rstrip("0")) for v in vals)  # as many decimals as the municipio values
    return round(sum(v * x for v, x in zip(vals, ws)) / sum(ws), places) if sum(ws) else None


@lru_cache(maxsize=None)
def series():
    """Every per-municipio dataset with values: series key -> (var, geo, file)."""
    files = [f["file"] for f in load("registry.json")["files"] if f["file"].endswith("_series.json")]
    out = {}
    for name in files:
        d = load(name)
        for v in d["vars"]:
            if v.get("years") and v["key"] not in out:  # a var marked "from" another file may come without values
                out[v["key"]] = (v, d["geo"], name)
    # Catalog datasets kept outside the series files: municipio snapshot fields
    # (flood, transit access, tourism places) and census-block exposure counts.
    geo = load("economy_series.json")["geo"]
    munis = load("municipalities.json")
    expo = load("exposure_municipio.json")
    exp_at = {g: i for i, g in enumerate(expo["geo"]["ids"])}
    in_files = set(out)
    for r in catalog():
        if not (r["map"] and r["map"][0] == "econ") or r["map"][1] in in_files:
            continue
        key, field = r["map"][1], r["id"].split(".", 1)[1]
        year = str(r["years"][1]) if r["years"] else "2020"
        var = {"key": key, "id": r["id"], "map_key": key, "label": r["name"], "unit": "", "sources": r["sources"] or [], "years": {}}
        if r["id"].startswith("municipalities.") and any(field in m for m in munis.values()):
            var["years"][year] = [munis.get(n, {}).get(field) if g != PR_ID else pr_value(field, munis, geo["names"])
                                  for g, n in zip(geo["ids"], geo["names"])]
            if key not in out:
                out[key] = (var, geo, "municipalities.json")
            else:  # several ids share one map key (count, per 1,000, per km²): the others go by their field name
                var["key"] = field if field not in out else r["id"]
                out[var["key"]] = (var, geo, "municipalities.json")
            out[r["id"]] = out[var["key"]]
        elif key.startswith("exp_"):
            name, measure = key[4:].rsplit("_", 1)
            vals = expo["vars"].get(name, {}).get(measure)
            if vals:
                var["years"]["2020"] = [vals[exp_at[g]] if g in exp_at else None for g in geo["ids"]]
                if PR_ID in geo["ids"]:
                    var["years"]["2020"][geo["ids"].index(PR_ID)] = sum(vals)  # counts of residents or housing units
                out[key] = (var, geo, "exposure_municipio.json")
    # Fill what a series file leaves out from the catalog and the dictionary: the catalog id,
    # domain, sources and unit (in English and Spanish).
    dic, labels_es = dictionary(), load("dictionary_list_es.json").get("labels", {})
    row_of = {}
    for r in catalog():
        k = econ_key(r)
        if k:
            row_of.setdefault(k, r)
        row_of.setdefault(r["id"], r)
    for v, _geo, _file in {id(e[0]): e for e in out.values()}.values():
        r = row_of.get(v.get("id") or v["key"])
        if r is None:
            continue
        v["id"], v["domain"] = r["id"], r["domain"]
        v["catalog_sources"] = r["sources"] or []
        if not v.get("unit"):
            v["unit"] = (dic.get(r["id"]) or {}).get("unit") or ""
        v["unit_es"] = labels_es.get(v["unit"], v["unit"])
    return out


@lru_cache(maxsize=None)
def aliases():
    """Municipio snapshot ids with no values -> the id of a series with values that holds the same measure
    ("municipalities.poverty_pct" -> "housing.poverty_pct"). Map layers ("layers.*") keep their own rows."""
    s, rows = series(), catalog()
    by_field = {}
    for r in rows:
        if econ_key(r) in s or r["id"] in s:
            by_field.setdefault(r["id"].split(".", 1)[-1], r["id"])
            by_field.setdefault(econ_key(r) or r["id"], r["id"])
    return {r["id"]: by_field[f] for r in rows
            if r["id"].startswith("municipalities.") and not (econ_key(r) in s or r["id"] in s)
            and (f := r["id"].split(".", 1)[-1]) in by_field}


def resolve(dataset: str):
    """Finds a series by its catalog id ("population.acs_veteran_pct") or its key ("acs_veteran_pct")."""
    s = series()
    dataset = aliases().get(dataset, dataset)
    if dataset in s:
        return s[dataset][0]["key"], s[dataset]
    for r in catalog():
        if r["id"] == dataset and econ_key(r) in s:
            return s[econ_key(r)][0]["key"], s[econ_key(r)]
    raise ToolError(f"No values for '{dataset}'. Use search_datasets and pick a result with has_values=true.")


def muni_index(geo, municipio: str) -> int:
    want = fold(municipio)
    for i, n in enumerate(geo["names"]):
        if fold(n) == want or geo["ids"][i] == municipio:
            return i
    raise ToolError(f"Unknown municipio '{municipio}'. Use one of the 78 names, such as 'Mayagüez' or 'Puerto Rico'.")


def pick_year(v, year):
    years = sorted(v["years"], key=int)
    if year is None:
        return years[-1], years
    if str(year) not in v["years"]:
        raise ToolError(f"No {year} for {v['key']}. Years: {', '.join(years)}.")
    return str(year), years


def at(table, year, i):
    row = (table or {}).get(year)
    return row[i] if row and i < len(row) else None


def source_cards(ids, own=None):
    """Name, URL and licence of each source id, from a series file's own list or the dictionary's."""
    own, dic, cat = own or {}, load("dictionary_list.json").get("sources", {}), load("catalog_index.json").get("sources", {})
    out = []
    for k in ids or []:
        s = own.get(k) or dic.get(k) or cat.get(k) or {}
        out.append({"id": k, "name": s.get("name", k), "url": s.get("url"),
                    "license": s.get("license") or s.get("licence") or s.get("licence_class")})
    return out


def sources_of(v, file):
    """The sources of a series: its own where they resolve to a link, else its catalog row's."""
    own = [s for s in source_cards(v.get("sources"), load(file).get("sources")) if s["url"]]
    return own or source_cards(v.get("catalog_sources"))


def link(keys=(), municipio=None, year=None):
    parts = [urllib.parse.quote(municipio)] if municipio else []
    if keys:
        parts.append("e=" + urllib.parse.quote(",".join(f"{k}.f" for k in keys)))
    if year:
        parts.append(f"ey={year}")
    return f"{SITE}/" + ("#" + "&".join(parts) if parts else "")


@mcp.tool(annotations=READ_ONLY)
def list_domains() -> list[dict]:
    """Lists the observatory's fields of information (domains), in Spanish and English, with how many datasets each holds."""
    reg = load("dictionary_list.json")["domain_registry"]
    counts = {}
    for r in catalog():
        counts[r["domain"]] = counts.get(r["domain"], 0) + 1
    return [{"id": k, "name_es": d["name"]["es"], "name_en": d["name"]["en"],
             "description_es": d["description"]["es"], "datasets": counts.get(k, 0)}
            for k, d in sorted(reg.items(), key=lambda x: x[1].get("order", 0))]


@mcp.tool(annotations=READ_ONLY)
def search_datasets(query: str, domain: str | None = None, limit: int = 25) -> list[dict]:
    """Finds datasets by words in their Spanish or English name.

    Args:
        query: words to look for, in Spanish or English ("pobreza", "flood", "empleos turismo").
        domain: optional domain id from list_domains ("housing", "hazards").
        limit: maximum results.

    Results with has_values=true can be read with get_values, get_trend and
    municipality_profile, and show_map and map_link can put them on a map. The others
    are map layers, points or barrio-level data: describe_dataset explains them.
    """
    words = fold(query).split()
    s, alias = series(), aliases()
    hits = []
    for r in catalog():
        if r["id"] in alias:  # a copy with no values of a dataset that has them: list only that one
            continue
        if domain and r["domain"] != domain and domain not in (r["domains"] or []):
            continue
        ask = r.get("ask") or {}
        text = fold(" ".join([r["id"], r["name"], r["name_es"] or "", *ask.get("en", []), *ask.get("es", [])]))
        score = sum(w in text for w in words)
        if score:
            hits.append((score, {"id": r["id"], "name_es": r["name_es"], "name_en": r["name"], "name_lang": r["name_lang"],
                                 "domain": r["domain"], "levels": r["levels"], "years": r["years"], "licence": r["licence"],
                                 "has_values": econ_key(r) in s or r["id"] in s}))
    hits.sort(key=lambda h: -h[0])
    return [h[1] for h in hits[:limit]]


@mcp.tool(annotations=READ_ONLY)
def describe_dataset(dataset: str) -> dict:
    """Returns the data dictionary entry for a dataset: plain meaning (es/en), exact definition, method, unit, years, cautions and sources.

    Args:
        dataset: a catalog id from search_datasets ("housing.median_rent").
    """
    row = next((r for r in catalog() if r["id"] == dataset), None)
    if row and row["id"] in aliases():
        row = next(r for r in catalog() if r["id"] == aliases()[row["id"]])
    if not row:
        raise ToolError(f"Unknown dataset '{dataset}'. Use search_datasets.")
    file = f"dictionary_detail_{row['domain'].split('.')[0]}"
    entry = {**load(f"{file}.json")["entries"].get(row["id"], {}), **load(f"{file}_es.json")["entries"].get(row["id"], {})}
    keep = ("plain", "definition", "method", "value_type", "how_to_read", "caveats", "values", "geography", "source_detail")
    out = {k: v for k, v in entry.items() if k.removesuffix("_es") in keep}  # Spanish text where the dictionary has it
    unit = (dictionary().get(row["id"]) or {}).get("unit")
    out.update(id=row["id"], name_en=row["name"], name_es=row["name_es"], name_lang=row["name_lang"], domain=row["domain"],
               unit=unit, unit_es=load("dictionary_list_es.json").get("labels", {}).get(unit, unit),
               levels=row["levels"], licence=row["licence"], dictionary_url=f"{SITE}/dictionary.html#{row['id']}")
    if row["id"] != dataset:
        out["alias_of"] = row["id"]
    out["sources"] = source_cards(row["sources"])
    return out


@mcp.tool(annotations=READ_ONLY)
def get_values(dataset: str, year: int | None = None, municipios: list[str] | None = None) -> dict:
    """Returns one dataset's value for every municipio in one year, ranked from highest, with the Puerto Rico total.

    Args:
        dataset: catalog id or series key with has_values=true.
        year: the year (survey windows go by their last year); latest when left out.
        municipios: optional names to keep; all 78 when left out.
    """
    key, (v, geo, file) = resolve(dataset)
    y, years = pick_year(v, year)
    vals, moe = v["years"][y], v.get("moe")
    rows = [{"municipio": n, "value": vals[i], **({"moe90": at(moe, y, i)} if moe else {})}
            for i, n in enumerate(geo["names"]) if geo["ids"][i] != PR_ID]
    ranked = sorted([r for r in rows if r["value"] is not None], key=lambda r: -r["value"])
    for rank, r in enumerate(ranked, 1):
        r["rank"] = rank
    if municipios:
        want = {fold(m) for m in municipios}
        rows = [r for r in rows if fold(r["municipio"]) in want]
        ranked = [r for r in ranked if fold(r["municipio"]) in want]
    pr = geo["ids"].index(PR_ID) if PR_ID in geo["ids"] else None
    return {"key": key, "id": v.get("id"), "label": v["label"], "unit": v.get("unit", ""), "unit_es": v.get("unit_es"),
            "type": v.get("type"), "year": int(y),
            "years_available": [int(x) for x in years], "definition": v.get("definition"),
            "puerto_rico": vals[pr] if pr is not None else None,
            "rows": ranked + [r for r in rows if r["value"] is None],
            "sources": sources_of(v, file), "map_link": link([v.get("map_key", key)], year=y)}


@mcp.tool(annotations=READ_ONLY)
def get_trend(dataset: str, municipio: str) -> dict:
    """Returns every year of one dataset for one municipio, next to the Puerto Rico total.

    Args:
        dataset: catalog id or series key with has_values=true.
        municipio: municipio name (accents optional) or "Puerto Rico".
    """
    key, (v, geo, file) = resolve(dataset)
    i = muni_index(geo, municipio)
    pr = geo["ids"].index(PR_ID) if PR_ID in geo["ids"] else None
    moe = v.get("moe")
    return {"key": key, "id": v.get("id"), "label": v["label"], "unit": v.get("unit", ""), "unit_es": v.get("unit_es"),
            "municipio": geo["names"][i],
            "series": [{"year": int(y), "value": at(v["years"], y, i),
                        **({"moe90": at(moe, y, i)} if moe else {}),
                        "puerto_rico": at(v["years"], y, pr) if pr is not None else None}
                       for y in sorted(v["years"], key=int)],
            "sources": sources_of(v, file), "map_link": link([v.get("map_key", key)], geo["names"][i])}


@mcp.tool(annotations=READ_ONLY)
def municipality_profile(municipio: str, domain: str | None = None) -> dict:
    """Returns the latest value of every dataset for one municipio, with its rank among the 78 and the Puerto Rico total.

    Args:
        municipio: municipio name (accents optional).
        domain: optional domain id from list_domains to narrow the profile ("health").
    """
    out, name, seen = [], None, set()
    for key, (v, geo, _file) in series().items():
        if id(v) in seen:
            continue
        seen.add(id(v))
        key, d = v["key"], v.get("domain", "")
        if domain and d != domain and not d.startswith(domain + "."):
            continue
        i = muni_index(geo, municipio)
        name = geo["names"][i]
        y = max(v["years"], key=int)
        val = at(v["years"], y, i)
        if val is None:
            continue
        pr = geo["ids"].index(PR_ID) if PR_ID in geo["ids"] else None
        others = [x for j, x in enumerate(v["years"][y]) if x is not None and geo["ids"][j] != PR_ID]
        out.append({"key": key, "id": v.get("id"), "label": v["label"], "domain": d, "unit": v.get("unit", ""),
                    "unit_es": v.get("unit_es"), "year": int(y),
                    "value": val, "rank": 1 + sum(x > val for x in others), "of": len(others),
                    "puerto_rico": at(v["years"], y, pr) if pr is not None else None})
    if name is None:
        raise ToolError(f"No datasets for domain '{domain}'. Use list_domains.")
    return {"municipio": name, "rank_note": "rank 1 = highest value", "datasets": out, "map_link": link(municipio=name)}


@mcp.tool(annotations=READ_ONLY)
def map_link(datasets: list[str] | None = None, municipio: str | None = None, year: int | None = None) -> str:
    """Builds a link that opens the observatory's map with these datasets shaded, zoomed to a municipio.

    Args:
        datasets: up to two catalog ids or series keys with has_values=true (two make a bivariate map).
        municipio: optional municipio to select.
        year: optional year; latest when left out.
    """
    return link([(lambda k, e: e[0].get("map_key", k))(*resolve(d)) for d in (datasets or [])[:2]], municipio, year)


VIEW = "ui://observatorio-pr/show_map.html"  # the interactive view, for the Claude apps that show MCP Apps


@lru_cache(maxsize=None)
def map_data():
    """What the map shades, written by map_data.js at each publish. It isn't on the site, only beside a bundled copy of the data."""
    try:
        with open(os.path.join(DATA or "", "map_data.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise ToolError("This copy of the connector has no map data. Run connector/bundle_data.sh and set OBSERVATORY_DATA to connector/data, "
                        "or use the hosted connector. map_link still works.") from None


@mcp.resource(VIEW, name="show_map view", mime_type="text/html;profile=mcp-app", meta={"ui": {"prefersBorder": True}})
def show_map_view() -> str:
    """The page that draws the result of show_map."""
    return drawing.page(map_data())


@mcp.tool(annotations=READ_ONLY, meta={"ui": {"resourceUri": VIEW}, "ui/resourceUri": VIEW})
def show_map(dataset: str, municipio: str | None = None, year: int | None = None, lang: str = "es") -> CallToolResult:
    """Shows a map of one dataset for the 78 municipios, shaded as the observatory's own map shades it, with its legend, period and source.

    Args:
        dataset: catalog id or series key with has_values=true.
        municipio: optional municipio to outline.
        year: optional year (survey windows go by their last year); latest when left out.
        lang: "es" or "en", the language of the conversation.

    A count is shaded by its fair denominator, such as per 1,000 residents: the title says which. Each row gives
    that value and, when it differs, the published figure. The person sees an interactive map in the Claude apps
    that show one. Where none appears, such as Claude Code, the map is the PNG in the result: give the person the
    path of the saved file. Municipios marked less_reliable are hatched; say so when you name one.
    """
    if lang not in drawing.WORDS:
        raise ToolError("lang is 'es' or 'en'.")
    key, (v, geo, file) = resolve(dataset)
    data = map_data()
    layer = data["layers"].get(key) or data["layers"].get(v.get("map_key"))
    if not layer:
        raise ToolError(f"'{dataset}' has no map by municipio. Use get_values.")
    years = list(layer["years"])
    y = years[-1] if year is None or not layer["dated"] else str(year)  # a snapshot has one date, whatever year is asked
    if y not in layer["years"]:
        raise ToolError(f"No {year} for {key}. Years: {', '.join(years)}.")
    focus = None
    if municipio and fold(municipio) != "puerto rico":
        focus = data["ids"].index(geo["ids"][muni_index(geo, municipio)])
    url = f"{SITE}/#" + "&".join([*([urllib.parse.quote(data["names"][focus])] if focus is not None else []),
                                  f"e={layer['link']}", *([f"ey={y}"] if layer["dated"] else [])])
    d = drawing.describe(data, layer, y, sources_of(v, file), url, focus, lang)
    content = [TextContent(type="text", text=d["summary"])]
    try:
        content.append(ImageContent(type="image", mime_type="image/png", data=base64.b64encode(drawing.png(data, d)).decode()))
    except Exception:  # the figures and the interactive map don't need the image
        logging.exception("show_map: no image")
    return CallToolResult(content=content, structured_content=d)


if __name__ == "__main__":
    if "--http" in sys.argv:
        port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8000
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port, stateless_http=True)
    else:
        mcp.run()
