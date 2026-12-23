"""Checks the connector end to end over MCP stdio, against the repo's site/data.

Run from the repo root:
    uv run --with "mcp>=2.3,<3" python connector/test_observatory_mcp.py
Set OBSERVATORY_DATA="" to check against the live site instead, or pass a URL to check a
hosted connector over streamable HTTP:
    uv run --with "mcp>=2.3,<3" python connector/test_observatory_mcp.py https://observatory.foundationpr.org/api/mcp
"""

import asyncio
import base64
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = {**os.environ, "OBSERVATORY_DATA": os.environ.get("OBSERVATORY_DATA", os.path.join(HERE, "..", "site", "data"))}
if not ENV["OBSERVATORY_DATA"]:
    del ENV["OBSERVATORY_DATA"]


async def main():
    if len(sys.argv) > 1:
        transport = streamable_http_client(sys.argv[1])
    else:
        transport = stdio_client(StdioServerParameters(command=sys.executable, args=[os.path.join(HERE, "observatory_mcp.py")], env=ENV))
    async with transport as (r, w), ClientSession(r, w) as s:
        await s.initialize()

        async def call(name, **args):
            res = await s.call_tool(name, args)
            assert not res.is_error, (name, res.content)
            out = res.structured_content  # set for list and str results; a dict result comes as JSON text
            if out is None:
                return json.loads(res.content[0].text)
            return out["result"] if set(out) == {"result"} else out

        tools = {t.name for t in (await s.list_tools()).tools}
        assert tools == {"list_domains", "search_datasets", "describe_dataset", "get_values",
                         "get_trend", "municipality_profile", "map_link", "show_map"}, tools

        hits = await call("search_datasets", query="pobreza")
        assert any(h["id"] == "housing.poverty_pct" and h["has_values"] for h in hits), hits
        assert not any(h["id"] == "municipalities.poverty_pct" for h in hits), hits  # the copy with no values is left out
        assert all(h["name_es"] for h in hits), hits

        v = await call("get_values", dataset="housing.poverty_pct", year=2024)
        assert v["year"] == 2024 and len(v["rows"]) == 78 and v["rows"][0]["rank"] == 1
        assert v["rows"][0]["value"] >= v["rows"][1]["value"]
        assert v["sources"] and all(s["url"] for s in v["sources"]), v["sources"]  # falls back to the catalog's ACS 5-year
        alias = await call("get_values", dataset="municipalities.poverty_pct", year=2024)
        assert alias["key"] == "poverty_pct", alias["key"]

        tp = await call("get_trend", dataset="housing.poverty_pct", municipio="San Juan")
        assert tp["sources"] and tp["sources"][0]["url"], tp["sources"]

        nri = await call("search_datasets", query="nri_eal_coastal_flood")
        assert nri and nri[0]["name_es"], nri

        t = await call("get_trend", dataset="qcew_jobs", municipio="mayaguez")  # accents optional
        assert t["municipio"] == "Mayagüez" and len(t["series"]) > 5

        f = await call("get_values", dataset="exposure.pop_flood", municipios=["San Juan"])
        assert f["rows"][0]["municipio"] == "San Juan" and f["rows"][0]["value"] > 0

        assert f["unit"] == "residents" and f["puerto_rico"] > f["rows"][0]["value"], f  # counts summed

        per = await call("get_values", dataset="municipalities.assets_per_1000_residents")
        assert per["label"].endswith("per 1,000 residents"), per["label"]
        assert per["key"] == "assets_per_1000_residents" and per["unit"] and per["puerto_rico"], per

        sfha = await call("get_values", dataset="municipalities.sfha_pct")
        assert sfha["unit"].startswith("%") and 0 < sfha["puerto_rico"] < 100, sfha  # a share pooled over tourism places

        p = await call("municipality_profile", municipio="Loíza", domain="health")
        assert p["datasets"] and all(d["domain"].startswith("health") for d in p["datasets"])

        g = await call("municipality_profile", municipio="Guánica")
        assert all(d["unit"] and d["domain"] and d["id"] for d in g["datasets"]), [d for d in g["datasets"] if not (d["unit"] and d["domain"])]
        assert not any("." in d["key"] for d in g["datasets"]), [d["key"] for d in g["datasets"] if "." in d["key"]]
        snap = {d["key"]: d for d in g["datasets"]}
        assert all(snap[k]["puerto_rico"] is not None for k in ("sfha_pct", "transit_pct", "protected_land_pct", "exp_flood_sfha_hu", "tourism_places")), snap

        d = await call("describe_dataset", dataset="population.acs_veteran_pct")
        assert d["plain"] and d["sources"] and d["dictionary_url"].endswith("#population.acs_veteran_pct")

        link = await call("map_link", datasets=["housing.poverty_pct"], municipio="Ponce")
        assert link.endswith("/#Ponce&e=poverty_pct.f"), link

        bad = await s.call_tool("get_trend", {"dataset": "qcew_jobs", "municipio": "Atlantis"})
        assert bad.is_error and "Unknown municipio" in bad.content[0].text, bad.content  # the hint reaches Claude

        m = await s.call_tool("show_map", {"dataset": "housing.poverty_pct", "municipio": "maricao", "year": 2024})
        if m.is_error and len(sys.argv) < 2 and not os.path.exists(os.path.join(ENV.get("OBSERVATORY_DATA", ""), "map_data.json")):
            assert "bundle_data.sh" in m.content[0].text, m.content  # a copy without the map's data says how to get it
            print("ok (show_map not checked: run connector/bundle_data.sh)")
            return
        assert not m.is_error, m.content
        d, image = m.structured_content, base64.b64decode(m.content[1].data)
        assert d["period"] == "2020–2024" and d["focus"] == "Maricao" and len(d["rows"]) == 78, d["summary"]
        assert {r["municipio"]: r["value"] for r in d["rows"]} == {r["municipio"]: r["value"] for r in v["rows"]}  # the map and get_values agree
        assert sum(c["n"] for c in d["legend"]) + d["no_value"]["n"] == 78, d["legend"]
        assert d["map_link"].endswith("/#Maricao&e=poverty_pct.f&ey=2024") and "Maricao" in d["summary"] and d["source"] in d["summary"], d["summary"]
        assert m.content[1].mime_type == "image/png" and image.startswith(b"\x89PNG"), m.content[1].mime_type
        assert len(m.model_dump_json()) < 150_000, "over Claude's limit for a tool result"

        jobs = await call("show_map", dataset="qcew_jobs", lang="en")
        assert "per 1,000 residents" in jobs["title"] and jobs["rows"][0]["published"] and jobs["focus"] is None, jobs["title"]  # a count is shaded by its denominator
        area = await call("show_map", dataset="municipalities.assets_per_km2")
        assert "km²" in area["title"] and "ey=" not in area["map_link"], area["map_link"]  # a snapshot: no year in the link

        for args, hint in (({"dataset": "housing.poverty_pct", "year": 1950}, "No 1950"), ({"dataset": "qcew_jobs", "lang": "fr"}, "lang is"),
                           ({"dataset": "layers.income_tracts"}, "No values")):
            bad = await s.call_tool("show_map", args)
            assert bad.is_error and hint in bad.content[0].text, bad.content

        ui = next(t for t in (await s.list_tools()).tools if t.name == "show_map").meta["ui"]["resourceUri"]
        view = (await s.read_resource(ui)).contents[0]
        assert view.mime_type == "text/html;profile=mcp-app" and '"Maricao":"M' in view.text and "/*" + "EXT_APPS*/" not in view.text, view.mime_type
    print("ok")


asyncio.run(main())
