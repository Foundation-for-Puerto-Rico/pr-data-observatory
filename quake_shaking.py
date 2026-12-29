"""The shaking of five earthquakes, from magnitude 5.4 to 8.5, and the residents in each zone, for the Simulations page (site/simulations.html; docs/simulations.md).

    python quake_shaking.py            # writes site/data/quake_shaking.json
    python quake_shaking.py --check    # builds again from cache/shakemap and compares with the published file (no network once the files are cached)

The maps are the USGS's ShakeMaps (public domain), not ours. Four are earthquakes that happened, read as shakemap.py reads them (2 May 2020, 7 January 2020, 1918 and 1943). The
fifth is a scenario, an earthquake that has not happened: "Puerto Rico Trench M 8.5", the only one for Puerto Rico in the USGS catalog of scenarios in December 2026.

For each earthquake: the zones of equal intensity (Modified Mercalli; shakemap.bands, cut to the box of the map) and the residents of the 2020 Census in each one, by municipio.
A census block counts whole, with the intensity of the USGS's grid (about 1.8 km, interpolated) at one point inside it, rounded to the nearest whole number.
"""
import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

import shakemap as S

OUT = Path(__file__).resolve().parent / "site" / "data"
FILE = OUT / "quake_shaking.json"
SCENARIOS = "https://earthquake.usgs.gov/fdsnws/scenario/1/query"
STEPS = ("pr2020123010", "pr2020007007", "iscgem913306", "iscgem899944", "caribe25puertorico_2_se")   # by magnitude
SCENARIO = "caribe25puertorico_2_se"
HIGH = "download/coverage_mmi_high_res.covjson"
BOX = (-68.85, 16.4, -64.0, 19.9)      # what the page's map can show: Puerto Rico and the sea around it
LOW, TOP = 4, 9                        # IV or less is one class; IX or more is another (as on the map's layer)
log = print


def product(eid, offline=False):
    """(what the catalog says of the earthquake, its ShakeMap)."""
    if eid != SCENARIO:
        sm = S.product(eid, offline=offline)
        return json.loads((S.CACHE / f"{eid}_detail.json").read_bytes())["properties"], sm
    d = json.loads(S.cached(S.CACHE / f"{eid}_detail.json", lambda: S.get(SCENARIOS, {"eventid": eid, "format": "geojson"}, binary=True), offline=offline))
    return d["properties"], d["properties"]["products"]["shakemap-scenario"][0]


def info(eid, sm, offline=False):
    v = sm["properties"].get("version", "")
    return json.loads(S.cached(S.CACHE / f"{eid}_v{v}_info.json", lambda: S.get(sm["contents"]["download/info.json"]["url"], binary=True), offline=offline))["input"]["event_information"]


def fine_grid(eid, sm, offline=False):
    """The full grid of intensity (shakemap.grid reads the one of half its detail): latitudes, longitudes, values."""
    v = sm["properties"].get("version", "")
    c = json.loads(S.cached(S.CACHE / f"{eid}_v{v}_mmi_high.covjson", lambda: S.get(sm["contents"][HIGH]["url"], binary=True), offline=offline))
    ax = c["domain"]["axes"]
    y, x = (np.linspace(ax[k]["start"], ax[k]["stop"], ax[k]["num"]) for k in "yx")
    return y, x, np.array(c["ranges"]["MMI"]["values"], float).reshape(len(y), len(x))


def at(y, x, g, lon, lat):
    """The grid at many points, by bilinear interpolation (shakemap.grid_value goes point by point)."""
    if y[0] > y[-1]:
        y, g = y[::-1], g[::-1]
    fx, fy = np.interp(lon, x, np.arange(len(x))), np.interp(lat, y, np.arange(len(y)))
    j, i = np.minimum(fx.astype(int), len(x) - 2), np.minimum(fy.astype(int), len(y) - 2)
    a, b = fx - j, fy - i
    return (g[i, j] * (1 - a) + g[i, j + 1] * a) * (1 - b) + (g[i + 1, j] * (1 - a) + g[i + 1, j + 1] * a) * b


def classes(v):
    """The class of an intensity: the nearest whole number (6.5 is VII), from IV or less to IX or more."""
    return np.clip(np.floor(np.asarray(v) + .5).astype(int), LOW, TOP)


def by_class(cls, muni, pop, n):
    """Residents by municipio (rows) and class (columns IV to IX)."""
    out = np.zeros((n, TOP - LOW + 1), int)
    np.add.at(out, (muni, cls - LOW), pop)
    return out


def blocks():
    """The 2020 census blocks (longitude, latitude, residents) and the municipio of each one."""
    import shapely
    from shapely.geometry import shape
    b = np.array([r[:3] for r in json.loads((OUT / "population_blocks.json").read_text(encoding="utf-8"))], float)
    fc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))["features"]
    order = sorted(fc, key=lambda f: f["properties"]["GEOID"])
    muni = shapely.STRtree([shape(f["geometry"]) for f in order]).query_nearest(shapely.points(b[:, 0], b[:, 1]), all_matches=False)[1]
    return b, muni, [(f["properties"]["GEOID"], f["properties"]["municipality"], shape(f["geometry"]).bounds) for f in order]


def compute(offline=False):
    from shapely.geometry import box, mapping
    b, muni, names = blocks()
    pop, cut = b[:, 2].astype(int), box(*BOX)
    events, feats, table = [], [], []
    for eid in STEPS:
        p, sm = product(eid, offline)
        i = info(eid, sm, offline)
        y, x, g = fine_grid(eid, sm, offline)
        v = at(y, x, g, b[:, 0], b[:, 1])
        t = by_class(classes(v), muni, pop, len(names))
        zones = S.bands(y, x, g, S.contours(eid, sm, offline))
        for c in sorted(zones):
            z = zones[c].intersection(cut)
            if not z.is_empty:
                feats.append({"type": "Feature", "geometry": S.rounded(mapping(z), 3), "properties": {"e": eid, "c": c}})
        when = None if eid == SCENARIO else (datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=p["time"])).strftime("%Y-%m-%d")
        q = sm["properties"]
        events.append({"id": eid, "m": round(float(i["magnitude"]), 1), "t": when, "lat": round(float(i["latitude"]), 3), "lon": round(float(i["longitude"]), 3), "depth": round(float(i["depth"])),
                       "max": round(float(v.max()), 1), "reports": int(i["intensity_observations"]), "stations": int(i["seismic_stations"]), "source": sm["source"], "v": q.get("version", ""),
                       "url": p["url"], "pop": t.sum(0).tolist()})
        table.append(t)
        log(f"  {eid}: M{i['magnitude']}, residents from IV to IX {t.sum(0).tolist()}, strongest {v.max():.1f}")
    return {"built": str(date.today()), "as_of": max(e["t"] for e in events if e["t"]),
            "what": "The shaking of five earthquakes by magnitude (USGS ShakeMap): zones of equal intensity and the 2020 residents in each one, by municipio",
            "source_ids": ["usgs_shakemap", "census_tiger"], "classes": list(range(LOW, TOP + 1)), "residents": int(pop.sum()), "events": events,
            "geo": {"ids": [n[0] for n in names], "names": [n[1] for n in names], "boxes": [[round(float(k), 3) for k in n[2]] for n in names]},
            "pop": [[t[m].tolist() for t in table] for m in range(len(names))],   # municipio, earthquake, class
            "zones": {"type": "FeatureCollection", "features": feats}}


def build(check=False):
    meta = json.loads(json.dumps(compute(offline=check)))
    if check:
        if {**json.loads(FILE.read_text(encoding="utf-8")), "built": 0} != {**meta, "built": 0}:
            raise SystemExit("quake_shaking: the published file differs from a new build")
        log("quake_shaking: the published file is current")
        return
    FILE.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    log(f"wrote {FILE.name}: {FILE.stat().st_size // 1024} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    build(ap.parse_args().check)
