"""The height of the ground along one line across Puerto Rico, for the Learn page's lesson "The 3D view" (docs/learn.md; HANDOFF decision 137, step 6).

    python learn_profile.py            # read the heights from USGS 3DEP and write learn_src/profile.json (network: a few small reads of the elevation tiles)
    python learn_profile.py --check    # exit 1 when the kept file is not the line and the spacing this script asks for (no network)

The line runs from the south coast to the north coast along one meridian, through the highest mountain of the island. The heights are the ones climb.py
and slope.py read (USGS 3D Elevation Program, 1/3 arc-second, about 10 m; public domain), one every STEP_M meters, rounded to a meter. The file is kept in
the repository because the elevation tiles are not: learn_src/do_more.js reads it and nothing reads the network when the site is built.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "learn_src" / "profile.json"
LNG = -66.5919                 # the meridian of Cerro de Punta, the highest point of Puerto Rico
LAT0, LAT1 = 17.90, 18.52      # from the sea south of the island to the sea north of it
STEP_M, M_LAT = 250, 110574    # meters between two heights, and meters in a degree of latitude (as Core.study.ring measures)


def build():
    import numpy as np
    import climb
    climb.CACHE = ROOT / "cache"
    tiles = climb.dem_tiles()
    lat = np.arange(LAT0, LAT1, STEP_M / M_LAT)
    z = climb.Dem(tiles).heights(np.full(len(lat), LNG), lat)
    land = np.flatnonzero(~np.isnan(z) & (z > 0.5))
    a, b = int(land[0]), int(land[-1])
    z = z[a:b + 1]
    if np.isnan(z).any():
        raise SystemExit("learn_profile: the line has a height missing between the two coasts")
    version = sorted(u.rsplit("_", 1)[-1].split(".")[0] for u in tiles.values())[-1]
    return {"what": "Height of the ground (m) along one meridian of Puerto Rico, from the south coast to the north coast, for the Learn page's lesson on the 3D view (learn_profile.py)",
            "source": "USGS 3D Elevation Program (3DEP), 1/3 arc-second (about 10 m) seamless digital elevation model; public domain", "source_id": "usgs_3dep_13", "version": version,
            "lng": LNG, "lat0": round(float(lat[a]), 6), "step_m": STEP_M, "m_lat": M_LAT, "z": [max(0, int(round(float(v)))) for v in z]}


def problems(p):
    """What is wrong with the kept file, as text (tests/test_learn.py)."""
    P = []
    if (p.get("lng"), p.get("step_m"), p.get("m_lat")) != (LNG, STEP_M, M_LAT):
        P.append("learn_src/profile.json is not the line or the spacing of learn_profile.py: run python learn_profile.py")
    z = p.get("z") or []
    if not 150 < len(z) < 300 or any(not isinstance(v, int) or v < 0 or v > 1400 for v in z):
        P.append("learn_src/profile.json holds heights that are not those of Puerto Rico from coast to coast")
    return P


if __name__ == "__main__":
    if "--check" in sys.argv:
        bad = problems(json.loads(OUT.read_text(encoding="utf-8")))
        print("\n".join(bad) or "learn_src/profile.json is the line learn_profile.py asks for")
        sys.exit(1 if bad else 0)
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=1).replace(",\n  ", ", ") + "\n", encoding="utf-8", newline="\n")
    print("wrote", OUT.relative_to(ROOT).as_posix())
