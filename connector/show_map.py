"""What show_map draws: one dataset by municipio, as the site's 2D map shades it (README.md, "show_map").

The values, classes, colors and flags come from map_data.json, which map_data.js writes with the site's own engine.
This module turns one dataset and one year of it into the figures Claude reads, a PNG and the page of the interactive view.
"""

import io
import json
import os
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTED = "#2A2E2E", "#5B6060"
WORDS = {
    "es": {"source": "Fuente", "highest": "Más alto", "lowest": "Más bajo", "rank": "puesto {r} de {n}", "less": "menos confiable",
           "site": "Observatorio de Datos de Puerto Rico"},
    "en": {"source": "Source", "highest": "Highest", "lowest": "Lowest", "rank": "rank {r} of {n}", "less": "less reliable",
           "site": "PR Data Observatory"},
}


def number(x, fmt, lang="es", plain=False):
    """A value as the site writes it: halves round up, thousands take a comma, and the unit goes with it."""
    if x is None:
        return "—"
    places = 0 if plain else fmt["decimals"]
    d = Decimal(repr(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    unit, sign = fmt["unit"], "−" if d < 0 else ""
    body = f"{abs(d):.{places}f}" if plain else f"{abs(d):,.{places}f}"
    return f"{sign}{'$' if unit == '$' else ''}{body}{unit if unit != '$' else ''}{fmt.get('suffix', {}).get(lang, '')}"


def describe(data, layer, year, sources, map_link, focus=None, lang="es"):
    """The figures of the map: what Claude reads and what the image and the interactive view draw. `focus` is the index of a municipio."""
    w, y, names = WORDS[lang], layer["years"][year], data["names"]
    flagged, published = set(y["flagged"]), y.get("published")
    say = lambda x: number(x, layer["format"], lang, layer["plain"])  # noqa: E731
    have = [v for v in y["values"][:len(names)] if v is not None]
    rows = []
    for i, name in enumerate(names):
        v = y["values"][i]
        row = {"municipio": name, "value": v, "text": say(v) if v is not None else layer["no_value"][lang], "class": y["classes"][i],
               "rank": None if v is None else 1 + sum(x > v for x in have)}
        if published:
            row["published"] = number(published[i], layer["published_format"], lang, layer["plain"])
        if i in flagged:
            row["less_reliable"] = True
        rows.append(row)
    ranked = sorted((r for r in rows if r["rank"]), key=lambda r: r["rank"])
    pr = y["values"][len(names)]
    source = "; ".join(s["name"] for s in sources)
    parts = [f"{layer['title'][lang]}, {y['period'][lang]}."]
    if pr is not None:
        parts.append(f"Puerto Rico: {say(pr)}.")
    if focus is not None:
        r = rows[focus]
        parts.append(f"{r['municipio']}: {r['text']}" + (f" ({w['rank'].format(r=r['rank'], n=len(have))})" if r["rank"] else "")
                     + (f", {w['less']}" if r.get("less_reliable") else "") + ".")
    if len(ranked) > 7 and ranked[0]["value"] != ranked[-1]["value"]:
        parts.append(f"{w['highest']}: " + "; ".join(f"{r['municipio']} {r['text']}" for r in ranked[:5]) + ".")
        parts.append(f"{w['lowest']}: " + "; ".join(f"{r['municipio']} {r['text']}" for r in ranked[-3:]) + ".")
    parts.append(f"{w['source']}: {source}. {map_link}")
    return {
        "summary": " ".join(parts), "title": layer["title"][lang], "period": y["period"][lang], "year": int(year),
        "years_available": [int(x) for x in layer["years"]], "puerto_rico": None if pr is None else say(pr),
        "focus": None if focus is None else names[focus], "with_value": len(have),
        "legend": [{"class": c["class"], "color": c["color"], "label": c[lang], "n": y["classes"].count(c["class"])} for c in layer["legend"]],
        "no_value": {"color": data["no_value_color"], "label": layer["no_value"][lang], "n": len(names) - len(have)},
        "notes": y["notes"][lang], "cautions": layer["cautions"][lang], "source": source, "sources": sources, "map_link": map_link, "lang": lang,
        "rows": rows,
    }


@lru_cache(maxsize=None)
def font(size):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(HERE, "vendor", "DejaVuSans.ttf"), size)


def wrap(draw, text, size, width):
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if lines[-1] and draw.textlength(longer, font=font(size)) > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def png(data, d):
    """The map as a PNG 1,000 pixels wide, with its title, period, legend and source, so that it can be read alone in a report."""
    from PIL import Image, ImageChops, ImageDraw
    s, width, left = 2, 1000, 28  # drawn at twice the size, then reduced: Pillow doesn't smooth the edges of a polygon
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines = lambda text, size: wrap(probe, text, size * s, (width - 2 * left) * s)  # noqa: E731
    title, notes, foot = lines(d["title"], 21), [x for n in d["notes"] for x in lines(n, 12)], lines(f"{WORDS[d['lang']]['source']}: {d['source']}. {WORDS[d['lang']]['site']}.", 12)
    keys = [(c["color"], c["label"]) for c in d["legend"]] + ([(d["no_value"]["color"], d["no_value"]["label"])] if d["no_value"]["n"] else [])
    x, row, spots = left, 0, []
    for _color, label in keys:
        w = 24 + probe.textlength(label, font=font(13 * s)) / s + 22
        if x > left and x + w > width - left:
            x, row = left, row + 1
        spots.append((x, row))
        x += w
    top = 16 + 28 * len(title) + 26
    legend = top + data["shapes"]["height"] + 14
    height = legend + 24 * (row + 1) + 17 * (len(notes) + len(foot)) + 18
    im = Image.new("RGB", (width * s, height * s), "white")
    dr = ImageDraw.Draw(im)
    text = lambda at, t, size, fill=INK: dr.text((at[0] * s, at[1] * s), t, font=font(size * s), fill=fill)  # noqa: E731
    for i, t in enumerate(title):
        text((left, 16 + 28 * i), t, 21)
    text((left, 16 + 28 * len(title)), d["period"] + (f" · Puerto Rico: {d['puerto_rico']}" if d["puerto_rico"] else ""), 14, MUTED)
    colors = {c["class"]: c["color"] for c in d["legend"]}
    dx = (width - data["shapes"]["width"]) / 2
    places = [([[((px + dx) * s, (py + top) * s) for px, py in ring] for ring in rings], r) for rings, r in zip(data["shapes"]["rings"], d["rows"])]
    hatch = Image.new("L", im.size, 0)
    for rings, r in places:
        for ring in rings:
            dr.polygon(ring, fill=colors.get(r["class"], d["no_value"]["color"]))
            if r.get("less_reliable"):
                ImageDraw.Draw(hatch).polygon(ring, fill=255)
    if hatch.getbbox():
        stripes = Image.new("L", im.size, 0)
        sd = ImageDraw.Draw(stripes)
        for x0 in range(-im.height, im.width, 7 * s):
            sd.line([(x0, im.height), (x0 + im.height, 0)], fill=255, width=s)
        im.paste(INK, mask=ImageChops.multiply(hatch, stripes))
    for rings, _r in places:
        for ring in rings:
            dr.line(ring + ring[:2], fill="white", width=2)
    for rings, r in places:
        if r["municipio"] == d["focus"]:
            for ring in rings:
                dr.line(ring + ring[:2], fill=INK, width=3 * s, joint="curve")
    for (x, r), (color, label) in zip(spots, keys):
        dr.rectangle([x * s, (legend + 24 * r) * s, (x + 17) * s, (legend + 24 * r + 15) * s], fill=color, outline="#9AA0A0")
        text((x + 24, legend + 24 * r - 1), label, 13)
    for i, t in enumerate(notes + foot):
        text((left, legend + 24 * (row + 1) + 6 + 17 * i), t, 12, MUTED)
    out = io.BytesIO()
    im.resize((width, height), Image.Resampling.LANCZOS).quantize(64).save(out, "PNG")
    return out.getvalue()


def page(data):
    """The interactive view (an MCP App): one page with everything inside, because Claude's frame loads nothing from other sites."""
    def read(*name):
        with open(os.path.join(HERE, *name), encoding="utf-8") as f:
            return f.read()
    paths = {n: "".join("M" + "L".join(f"{x:g} {y:g}" for x, y in ring) + "Z" for ring in rings) for n, rings in zip(data["names"], data["shapes"]["rings"])}
    outlines = json.dumps({"width": data["shapes"]["width"], "height": data["shapes"]["height"], "paths": paths}, ensure_ascii=False, separators=(",", ":"))
    return read("show_map.html").replace("/*OUTLINES*/", outlines).replace("/*EXT_APPS*/", read("vendor", "ext-apps.min.js").replace("</script", "<\\/script"))
