"""How much of the tree height lost with Hurricane María had come back by 2023-2025, for the PR Data Observatory: the sample places of tree_height.py, measured in a
third lidar flight. Method, checks and limits in docs/tree-regrowth.md.

    pip install -r requirements-basedata.txt "laspy[lazrs]"
    python tree_regrowth.py --read    # read the raw points of the places (about an hour: the USGS server is slow); keeps each place in cache/treeregrowth/
    python tree_regrowth.py --collect # measure them: docs/analysis/tree-regrowth-2026-12/plots.json
    python tree_regrowth.py           # the figures, from docs/analysis/tree-regrowth-2026-12/plots.json

The source (public domain, USGS 3D Elevation Program): project PR_PuertoRicoUSVI_D24, flown from 27 December 2023 to 20 March 2025, only as plain LAZ files of
1 km2 (10,143 files of about 200 MB). A LAZ file is cut in pieces of 50,000 points and the first point of each piece is stored uncompressed, so this reads the list
of pieces, the first point of each, and then only the dozen pieces that lie over the place. The two earlier flights come from tree_height.py.
"""
import io
import json
import re
import struct
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import tree_height as th

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "treeregrowth"
OUT = ROOT / "docs" / "analysis" / "tree-regrowth-2026-12" / "plots.json"
LINKS = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PR_PuertoRicoUSVI_D24/PR_PuertoRicoUSVI_{n}_D24/0_file_download_links.txt"
STATE_PLANE, GPS = 32161, 315_964_800 + 1_000_000_000      # NAD83 / Puerto Rico, meters; the start of the "adjusted" GPS time of LAS files, in Unix seconds
REACH = (40, 150)                                          # m, north to south: how far from its first point a piece of a file can reach; the second, for a place left with holes
FLIGHTS = ("before", "after", "now")
WOODED, OPEN = 200, 20                                     # how many of the places are read, in the order chance drew them: with trees, and without them to check the heights
AT_ONCE, PACE = 6, 1.2                                     # connections to the USGS server, and seconds between requests


def ask(url, span, tries=12, lock=threading.Lock(), last=[0]):
    """The bytes of a span of a file (or all of it), never asking more than once every PACE seconds and waiting longer each time the server says it is too often."""
    import requests
    for k in range(tries):
        with lock:
            time.sleep(max(0, last[0] + PACE - time.time()))
            last[0] = time.time()
        try:
            r = requests.get(url, headers={"Range": "bytes=" + span} if span else None, timeout=120)
            if r.status_code == (206 if span else 200) and len(r.content) == int(r.headers.get("Content-Length", len(r.content))):
                return r.content
        except requests.RequestException:
            pass
        time.sleep(4 * (k + 1))
    raise OSError(f"no answer from {url}")


def tiles():
    """The files of the third flight by the corner of their km2."""
    f = CACHE / "files.json"
    if not f.exists():
        out = {}
        for n in range(1, 7):
            for u in ask(LINKS.format(n=n), None).decode().split():
                m = re.search(r"_(\d+)_(\d+)\.laz$", u)
                if m:
                    out.setdefault(f"{int(m[1]) // 1000},{int(m[2]) // 1000}", []).append(u)
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(out))
    return json.loads(f.read_text())


def spans(url, pairs):
    """Several spans of a file in one request: {where it begins: bytes}."""
    if len(pairs) == 1:
        return {pairs[0][0]: ask(url, "%d-%d" % pairs[0])}
    body, out, at = ask(url, ",".join(f"{a}-{b}" for a, b in pairs)), {}, 0
    while m := re.compile(rb"Content-Range: bytes (\d+)-(\d+)/\d+\r\n\r\n", re.I).search(body, at):
        a, b = int(m[1]), int(m[2])
        at = m.end() + b - a + 1
        out[a] = body[m.end():at]
    if len(out) < len(pairs):
        raise OSError(f"{len(pairs) - len(out)} spans missing from {url}")
    return out


def pieces(url):
    """The header of a LAZ file and its pieces: where each begins, its number of points and length, and the x and y of its first point."""
    import laspy
    import lazrs
    import numpy as np
    kept = CACHE / "pieces" / (url.rsplit("/", 1)[1] + ".npz")
    d = np.load(kept) if kept.exists() else None
    head = d["head"].tobytes() if d else ask(url, "0-3999")
    h = laspy.open(io.BytesIO(head)).header
    at = h.offset_to_point_data
    table = struct.unpack("<q", head[at:at + 8])[0]
    vlr = lazrs.LazVlr(next(v for v in h.vlrs if v.record_id == 22204).record_data)
    if d:
        return h, vlr, d["start"], d["rows"], d["xy"]
    rows = np.array(lazrs.read_chunk_table(io.BytesIO(struct.pack("<q", 8) + ask(url, f"{table}-{table + 60000}")), vlr), dtype=np.int64)
    rows[-1, 0] = h.point_count - rows[:-1, 0].sum()                                  # the table gives the last piece the size of the others
    start, n = at + 8 + np.r_[0, np.cumsum(rows[:, 1])][:-1], len(rows)
    xy = np.full((n, 2), np.nan)

    def look(i0, i1):
        got = spans(url, [(int(a), int(a) + 29) for a in start[i0:i1]])
        xy[i0:i1] = np.array([struct.unpack("<ii", got[int(a)][:8]) for a in start[i0:i1]]) * h.scales[:2] + h.offsets[:2]
    for i in range(0, n, 240):
        look(i, min(n, i + 240))
    kept.parent.mkdir(parents=True, exist_ok=True)
    np.savez(kept, head=np.frombuffer(head, np.uint8), start=start, rows=rows, xy=xy)
    return h, vlr, start, rows, xy


def over(xy, cx, cy, r, tall):
    """Which pieces can hold points within r of cx, cy, from the first point of each."""
    import numpy as np
    # The pieces follow strips from west to east, and the first point is anywhere inside its piece: a piece lies between the first points of the ones before and after
    # it. One at the end of a strip goes on into the beginning of the next, and its first point can be on either side of the turn.
    x, y = xy.T
    prev, after, above, below = np.r_[np.inf, x[:-1]], np.r_[x[1:], -np.inf], np.r_[np.inf, y[:-1]], np.r_[y[1:], np.inf]
    last = after <= x
    body = (np.abs(y - cy) < r + tall) & ((prev >= x) | (prev < cx + r)) & (last | (after > cx - r))
    tail = last & (np.abs(below - cy) < r + tall) & (after > cx - r)
    head = (prev >= x) & (np.abs(above - cy) < r + tall) & (prev < cx + r)
    return np.flatnonzero(body | tail | head)


def points(url, cx, cy, tall):
    """The points of the pieces of one file that can lie within half a place (and a margin) of cx, cy: x, y, z, return, class, time."""
    import laspy
    import lazrs
    import numpy as np
    h, vlr, start, rows, xy = pieces(url)
    r = th.SIDE * .55
    near = over(xy, cx, cy, r, tall)
    out = []
    if len(near):
        runs = np.split(near, np.flatnonzero(np.diff(near) > 1) + 1)
        raw = spans(url, [(int(start[q[0]]), int(start[q[-1]] + rows[q[-1], 1] - 1)) for q in runs])
        for q in runs:
            for i in q:
                a = int(start[i] - start[q[0]])
                buf = bytearray(int(rows[i, 0]) * vlr.item_size())
                lazrs.decompress_points_with_chunk_table(np.frombuffer(raw[int(start[q[0]])][a:a + rows[i, 1]], np.uint8), vlr.record_data(), np.frombuffer(buf, np.uint8),
                                                         [(int(rows[i, 0]), int(rows[i, 1]))])
                p = laspy.ScaleAwarePointRecord(np.frombuffer(buf, h.point_format.dtype()), h.point_format, h.scales, h.offsets)
                x, y = np.array(p.x), np.array(p.y)
                k = (np.abs(x - cx) < r) & (np.abs(y - cy) < r)
                out.append(np.c_[x[k], y[k], np.array(p.z)[k], np.array(p.return_number)[k], np.array(p.classification)[k], np.array(p.gps_time)[k]])
    return np.vstack(out) if out else np.zeros((0, 6))


def laspy_errors():
    import lazrs
    return lazrs.LazrsError


# ── Reading the places ───────────────────────────────────────────────────────
def holes(x, y, step=5):
    """How many squares of 5 m of a place have no point."""
    import numpy as np
    n = th.SIDE // step
    return n * n - len(np.unique((x // step).astype(int).clip(0, n - 1) + n * (y // step).astype(int).clip(0, n - 1)))


def place(job):
    """Keeps the points of the three flights over one place: x, y, z, return number and class, and when the third flight passed."""
    import numpy as np
    from pyproj import Transformer
    p, near, files = job
    f = CACHE / f"{p['row']}_{p['col']}.npz"
    if f.exists():
        return 1
    x, y = th.X0 + p["col"] * th.CELL, th.Y1 - p["row"] * th.CELL - th.SIDE
    to, back = Transformer.from_crs(th.EPSG, STATE_PLANE, always_xy=True), Transformer.from_crs(STATE_PLANE, th.EPSG, always_xy=True)
    try:
        cx, cy = to.transform(x + th.SIDE / 2, y + th.SIDE / 2)
        half, urls = th.SIDE * .55, []
        for e in {int((cx - half) // 1000), int((cx + half) // 1000)}:
            for n in {int((cy - half) // 1000), int((cy + half) // 1000)}:
                urls += files.get(f"{e},{n}", [])
        got = {k: th.flown(near(p["row"], p["col"]), token(), k, x, y) for k in th.FLIGHTS}
        if any(v is None for v in got.values()):
            raise OSError("no answer for the earlier flights")
        for tall in REACH:
            now = np.vstack([np.zeros((0, 6))] + [points(u, cx, cy, tall) for u in urls])
            now[:, 0], now[:, 1] = back.transform(now[:, 0], now[:, 1])
            now = now[(now[:, 0] >= x) & (now[:, 0] < x + th.SIDE) & (now[:, 1] >= y) & (now[:, 1] < y + th.SIDE)]
            if holes(now[:, 0] - x, now[:, 1] - y) == 0:
                break
        if not len(now):
            print("no points", p["row"], p["col"], flush=True)
            return 0
        small = lambda a: np.c_[np.round(a[:, :2] - [x, y], 2), np.round(a[:, 2:5], 2)].astype(np.float32)
        tmp = f.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, now=small(now), when=np.unique(np.round(now[:, 5] / 86400)) * 86400 + GPS, **{k: small(v) for k, v in got.items()})
        tmp.rename(f)
        return 1
    except (OSError, KeyError, ValueError, RuntimeError, laspy_errors()) as e:             # an answer cut short: run --read again
        print("failed", p["row"], p["col"], repr(e)[:200], flush=True)
        return 0


def token(kept={}):
    """The Planetary Computer's token for the earlier flights, asked again every 20 minutes (it lasts under an hour)."""
    if time.time() - kept.get("at", 0) > 1200:
        kept.update(token="?" + json.loads(ask(th.TOKEN + "3dep-lidar-copc", None))["token"], at=time.time())
    return kept["token"]


def wooded():
    """The places of tree_height.py that are at least half wooded land: the ones that set its figures."""
    import conditions
    import numpy as np
    was, now, base = th.surface("before", True), th.surface("after", True), th.ground(True)
    height, change = was - base, now - was
    good = (th.zones(conditions.Barrios().ids) > 0) & ~th.buildings(True)[0] & (height >= th.WOOD) & (height < 60) & (change <= th.SPIKE) & (change > -height - th.SPIKE)
    n, places = th.SIDE // th.CELL, json.loads(th.PLOTS_FILE.read_text(encoding="utf-8"))["plots"]
    share = [good[p["row"]:p["row"] + n, p["col"]:p["col"] + n].mean() for p in places]
    return [p for p, s in zip(places, share) if s >= .5 and abs(p["change"]) < 40], [p for p, s in zip(places, share) if s < .1]


def read():
    woods, open_land = wooded()
    todo, files = open_land[:OPEN] + woods[:WOODED], tiles()
    near, _ = th.finder()
    print(len(todo), "places", flush=True)
    done, t = 0, time.time()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for i, ok in enumerate(pool.map(place, [(p, near, files) for p in todo])):
            done += ok
            if i % 10 == 9:
                print(i + 1, done, round(time.time() - t), "s", flush=True)
    return 0 if done == len(todo) else 1


# ── The figures ──────────────────────────────────────────────────────────────
def measure(p, base):
    """One place: the mean of the highest first return in cells of 2 m for each flight, all thinned to the pulses of the thinnest, over the mean of the bare ground."""
    import numpy as np
    d = np.load(CACHE / f"{p['row']}_{p['col']}.npz")
    first = {k: th.firsts(d[k].astype(float)) for k in FLIGHTS}
    n, rng, side = min(map(len, first.values())), np.random.default_rng([th.SEED, p["row"], p["col"]]), th.SIDE // th.CELL
    top = np.array([th.tops(v[rng.choice(len(v), n, replace=False)], 0, 0) for v in first.values()])
    seen = np.isfinite(top).all(0)

    def soil(k):                                                                      # the median of the ground points, in cells of 2 m
        g = d[k][d[k][:, 4] == 2].astype(float)
        i = (g[:, 0] // 2).astype(int).clip(0, 29) + 30 * (g[:, 1] // 2).astype(int).clip(0, 29)
        m = np.bincount(i, minlength=900)
        return np.where(m > 0, np.bincount(i, g[:, 2], 900) / np.maximum(m, 1), np.nan)
    ground = [soil(k) for k in FLIGHTS]
    both = np.isfinite(ground).all(0)
    low = float(np.nanmean(base[p["row"]:p["row"] + side, p["col"]:p["col"] + side]))
    return {"row": p["row"], "col": p["col"], **{k: round(float(t[seen].mean()) - low, 2) for k, t in zip(FLIGHTS, top)}, "cells": int(seen.sum()), "pulses_m2": round(n / th.SIDE ** 2, 1),
            "ground": [round(float(np.median(g[both] - ground[0][both])), 2) for g in ground[1:]] if both.sum() >= 100 else None,
            "flown": time.strftime("%Y-%m-%d", time.gmtime(float(np.median(d["when"]))))}


def collect():
    import numpy as np
    woods, open_land = wooded()
    base = th.ground(True)
    have = lambda ps: [measure(p, base) for p in ps if (CACHE / f"{p['row']}_{p['col']}.npz").exists()]
    out = {"what": "The wooded sample places of tree_height.py (60 x 60 m, chosen at random) in three lidar flights: height of the top of the trees over the ground, in m "
                   "(tree_regrowth.py)", "grid": {"epsg": th.EPSG, "west": th.X0, "north": th.Y1, "cell_m": th.CELL}, "asked": {"wooded": WOODED, "open": OPEN},
           "sources": ["usgs_3dep_lidar", "usgs_3dep_1m"], "wooded": have(woods[:WOODED]), "open": have(open_land[:OPEN])}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, separators=(",", ":")).replace('},{"row"', '},\n{"row"') + "\n", encoding="utf-8", newline="\n")
    return out


def summary(places, draws=4000):
    """Mean heights, loss, regrowth and the share recovered, with 95% ranges from drawing the places again."""
    import numpy as np
    v = np.array([[p[k] for k in FLIGHTS] for p in places])
    pick = np.random.default_rng(th.SEED).integers(0, len(v), (draws, len(v)))
    m = v[pick].mean(1)
    what = lambda a: np.c_[a, a[:, 0] - a[:, 1], a[:, 2] - a[:, 1], 100 * (a[:, 2] - a[:, 1]) / (a[:, 0] - a[:, 1]), 100 * a[:, 2] / a[:, 0]]
    names = ("before_m", "after_m", "now_m", "lost_m", "regrown_m", "recovered_pct", "of_before_pct")
    low, high = np.percentile(what(m), (2.5, 97.5), axis=0)
    return {"places": len(v), **{n: [round(float(x), 1) for x in t] for n, *t in zip(names, what(v.mean(0)[None])[0], low, high)}}


def figures():
    import numpy as np
    d = json.loads(OUT.read_text(encoding="utf-8"))
    w = d["wooded"]
    print("Puerto Rico", summary(w))
    cut = np.percentile([p["before"] - p["after"] for p in w], (100 / 3, 200 / 3))
    third = lambda p: int(np.searchsorted(cut, p["before"] - p["after"]))
    for i, name in enumerate(("lost least", "lost some", "lost most")):
        print(name, summary([p for p in w if third(p) == i]))
    for name, a, b in (("west", 0, 7000), ("center", 7000, 13000), ("east", 13000, 99999)):    # split at 750 and 810 km east (UTM 19N), near Ponce and San Juan
        print(name, summary([p for p in w if a <= p["col"] < b]))
    up = [p["now"] >= p["before"] for p in w]
    print("as tall as before or taller:", sum(up), "of", len(up), "| lower than after María:", sum(p["now"] < p["after"] for p in w))
    for name in ("open", "wooded"):
        g = np.array([p["ground"] for p in d[name] if p["ground"]])
        print(name, "ground against the first flight, median:", np.round(np.median(g, 0), 2), "n", len(g))
    print("flown", min(p["flown"] for p in w), "to", max(p["flown"] for p in w))
    return 0


if __name__ == "__main__":
    if "--read" in sys.argv:
        raise SystemExit(read())
    if "--collect" in sys.argv:
        collect()
    raise SystemExit(figures())
