"""Our count of the residents by intensity against the USGS's own (PAGER), for four real earthquakes (docs/simulations.md, section 5).

  python docs/analysis/simulations-2026-12/quake_check.py   print both counts for Puerto Rico. Downloads about 5 MB from the USGS, once, to cache/shakemap.

PAGER estimates the population in each zone minutes after an earthquake, with another source of population. Each one is compared on the version of the ShakeMap that PAGER used,
which can be older than the one the page shows. Prepared with Claude (AI) for FPR, 2026-12-29.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import numpy as np   # noqa: E402

import quake_shaking as Q   # noqa: E402
import shakemap as S   # noqa: E402

EVENTS = ("pr2020123010", "pr2020006006", "pr2020011010", "pr2020007007")


def main():
    b, _, _ = Q.blocks()
    for eid in EVENTS:
        prod = json.loads(S.cached(S.CACHE / f"{eid}_detail.json", lambda: S.get(S.URL, {"eventid": eid, "format": "geojson"}, binary=True)))["properties"]["products"]
        pager = prod["losspager"][0]["contents"]
        event = S.get(pager["json/event.json"]["url"])
        want = str(event["shakemap"]["shake_version"])
        sm = next((s for s in prod["shakemap"] if s["source"] == event["shakemap"]["shake_source"] and s["properties"].get("version") == want), None)
        if not sm:
            print(f"{eid}: the ShakeMap that PAGER used (version {want}) is not in the catalog")
            continue
        theirs = next(c["exposure"] for c in S.get(pager["json/exposures.json"]["url"])["population_exposure"]["country_exposures"] if c["country_code"] == "PR")
        y, x, g = Q.fine_grid(f"{eid}_pager", sm)
        ours = np.bincount(np.floor(Q.at(y, x, g, b[:, 0], b[:, 1]) + .5).astype(int), b[:, 2], 11)[1:]
        print(f"{eid}, magnitude {event['event']['mag']}, ShakeMap version {want}\n  intensity  ours  PAGER")
        for i, (o, t) in enumerate(zip(ours, theirs), 1):
            if o or t:
                print(f"  {i:9d}  {o:,.0f}  {t:,}")


if __name__ == "__main__":
    main()
