"""The Learn registry, the figures the lessons quote and the Learn link of every page (learn_src/lessons.json, learn.py; docs/learn.md, HANDOFF decision 106)."""
import copy
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import learn  # noqa: E402

SITE = ROOT / "site"
REG = learn.load_json(learn.SRC)
GLOSSARY = {t["id"] for t in learn.load_json(ROOT / "dictionary_src" / "glossary.json")}
TOOLS, LAYERS, ES = learn.map_tools(), learn.layer_keys(), learn.spanish()
PAGE = learn.PAGE.read_text(encoding="utf-8")


def probs(reg, page=PAGE):
    return learn.problems(reg, GLOSSARY, TOOLS, LAYERS, ES, page)


def written():
    js = learn.ITEMS_JS.read_text(encoding="utf-8")
    return json.loads(js[js.index("{"):js.rindex("}") + 1])


_COMPUTED = []


def computed():
    """Every figure learn.py computes by itself, worked out once. None is in the page's file: they check the values of the lessons, each in a file of its own."""
    if not _COMPUTED:
        F = learn.figures(REG)
        F.pop("_do"), F.pop("_map")
        _COMPUTED.append(F)
    return _COMPUTED[0]


def done(lesson):
    """What a lesson the visitor does loads when it is opened: its values and right answers (site/js/learn_do_<lesson>_data.js)."""
    js = learn.do_js(lesson).read_text(encoding="utf-8")
    start = f"window.LEARN_DO.{lesson} = "
    return json.loads(js[js.index(start) + len(start):js.rindex(";")])


class Registry(unittest.TestCase):
    def test_sound_and_written(self):
        self.assertEqual(probs(REG), [])
        self.assertEqual(learn.main(["--check"]), 0, "run python learn.py: site/js/learn_items.js is out of date")

    def test_only_built_lessons_reach_the_site(self):
        data = written()
        built = [l["id"] for l in REG["lessons"] if l["status"] == "built"]
        self.assertEqual(sorted(l["id"] for l in data["lessons"]), sorted(built))
        self.assertEqual(data["planned"], len(REG["lessons"]) - len(built))
        text = learn.ITEMS_JS.read_text(encoding="utf-8")
        for l in REG["lessons"]:
            if l["status"] == "planned":
                self.assertNotIn(f'"id":"{l["id"]}"', text, "a planned lesson is not published")
                self.assertNotIn(f'id="lesson-{l["id"]}"', PAGE)

    def test_the_map_has_the_tools_and_layers_the_lessons_name(self):
        self.assertGreaterEqual(len(TOOLS), 25)
        for l in written()["lessons"]:
            for t in l["tools"]:
                self.assertEqual(TOOLS[t["mt"]], t["en"], "the tool's name is the map's own")
                self.assertTrue(t["es"])
            for k in l["layers"]:
                self.assertIn(k, LAYERS)

    def test_the_rules_catch_a_broken_registry(self):
        def broken(change):
            reg = copy.deepcopy(REG)
            change(reg)
            return probs(reg)
        first = next(i for i, l in enumerate(REG["lessons"]) if l["status"] == "built")
        self.assertTrue(any("no tool" in p for p in broken(lambda r: r["lessons"][first]["tools"].append("b:nothing"))))
        self.assertTrue(any("no layer key" in p for p in broken(lambda r: r["lessons"][first]["layers"].append("nolayer"))))
        self.assertTrue(any("no glossary term" in p for p in broken(lambda r: r["lessons"][first]["glossary"].append("no-such-term"))))
        self.assertTrue(any("used twice" in p for p in broken(lambda r: r["lessons"].append(copy.deepcopy(r["lessons"][first])))))
        self.assertTrue(any("English and Spanish" in p for p in broken(lambda r: r["lessons"][first]["title"].pop("es"))))
        self.assertTrue(any("does not start with its part's letter" in p for p in broken(lambda r: r["lessons"][first].update(code="Z9"))))
        self.assertTrue(any("goal" in p and "English and Spanish" in p for p in broken(lambda r: r["parts"][0]["goal"].pop("es"))), "the line under a part's name on the lesson list")
        # the page and the registry must agree: a lesson marked built with no section, and a section the registry does not call built
        extra = lambda r: r["lessons"].append(dict(copy.deepcopy(r["lessons"][first]), id="nosuch", code="D9", part="further", status="built"))   # every lesson is built: a made-up one stands in
        self.assertTrue(any("has no section" in p for p in broken(extra)))
        self.assertTrue(any("does not say it is built" in p for p in broken(lambda r: r["lessons"][first].update(status="planned"))))

    def test_a_figure_never_reads_a_file_an_automated_rebuild_writes(self):
        units = learn.load_json(ROOT / "refresh" / "sources.json")["units"]
        by_bot = {f for u in units.values() if u.get("where") == "ci" for f in (u.get("files") or [])}
        inputs = REG["figures"]["inputs"]
        self.assertEqual(sorted(set(inputs) & by_bot), [], "a rebuild on a runner commits site/data only: a figure read from its files would go stale (docs/learn.md)")
        src = (ROOT / "learn.py").read_text(encoding="utf-8")
        read = set(re.findall(r'data / "([a-z_]+\.(?:json|geojson|bin))"', src))
        helper = (ROOT / "learn_src" / "figures.js").read_text(encoding="utf-8")
        by_helper = set(re.findall(r"'data', '([a-z_]+\.(?:json|geojson|bin))'", helper))
        self.assertLessEqual(by_helper, read, "learn.py names every file its Node helper reads")
        # the helper of the lessons the visitor does (learn_src/do_read.js): the files it names, the layers the registry gives it to sort, and the heat image
        do = (ROOT / "learn_src" / "do_read.js").read_text(encoding="utf-8")
        by_do = set(re.findall(r"\bJ\('([a-z_]+\.(?:json|geojson))'\)", do)) | {f for _, f in REG["figures"]["read"]["shapes"]["sort"]}
        self.assertIn("png8(path.join(site, 'data', heat.image))", do)
        by_do.add(learn.load_json(SITE / "data" / "heat_surface.json")["image"])
        self.assertNotRegex(do.replace("path.join(site, 'data', f)", "").replace("path.join(site, 'data', heat.image)", ""), r"'data'", "do_read.js reads site/data through J() and png8() alone")
        # the helper of the lessons of "Ask a question" (learn_src/do_ask.js): it is handed the places, the barrios, the blocks and the walks, and reads the rest by name
        ask = (ROOT / "learn_src" / "do_ask.js").read_text(encoding="utf-8")
        by_ask = set(re.findall(r"\bJ\('([a-z_]+\.(?:json|geojson))'\)", ask))
        self.assertEqual(by_ask, {"flood.geojson", "protected.geojson", "municipios.geojson", "heat_surface.json", "slope_surface.json"})
        self.assertNotIn("'data'", ask.replace("path.join(site, 'data', f)", ""), "do_ask.js reads site/data through J() alone")
        self.assertEqual(ask.count("readFileSync("), 1)
        # the helper of the last five lessons (learn_src/do_judge.js): it is handed everything else
        judge = (ROOT / "learn_src" / "do_judge.js").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"readFileSync\(|\bJ\('[^']+'\)", judge), [], "do_judge.js reads no file: figures.js hands it what it needs")
        # the helper of the six lessons of step 6 (learn_src/do_more.js): the files it names, the same heat image, and two files of this repository that are not in site/data
        more = (ROOT / "learn_src" / "do_more.js").read_text(encoding="utf-8")
        by_more = set(re.findall(r"\bJ\('([a-z_/]+\.(?:json|geojson))'\)", more))
        self.assertEqual(by_more, {"heat_surface.json", "economy_series.json", "geo/regions.json", "geo/districts.json"})
        self.assertNotRegex(more.replace("path.join(site, 'data', f)", "").replace("path.join(site, 'data', heat.image)", ""), r"'data'")
        self.assertEqual(re.findall(r"readFileSync\(path\.join\((.+?)\), 'utf8'", more), ["site, 'data', f", "__dirname, 'profile.json'", "site, '3d.html'", "__dirname, '..', 'dictionary_src', 'sources.json'"])
        # lesson D3 (learn_src/do_flow.js): the Workflows page's own code asks for its files by name, and gets these and no other
        flow = (ROOT / "learn_src" / "do_flow.js").read_text(encoding="utf-8")
        self.assertEqual(flow.count("'data'"), 1, "do_flow.js reads site/data in one place")
        by_flow = set(re.findall(r"'([a-z_]+\.geojson)'", flow))
        self.assertEqual(by_flow, {"public_schools.geojson", "flood.geojson", "municipios.geojson"})
        self.assertLessEqual(by_flow, set(inputs))
        self.assertEqual(read | by_do | by_ask | by_more, set(inputs), "the registry lists exactly the files learn.py and its Node helpers read")
        # lesson B5 is the exception that proves the rule: the rain gauges are a file a rebuild writes, so no figure is built from it: the lesson reads it in the browser
        self.assertIn("rain_gauges.geojson", by_bot)
        self.assertNotIn("rain_gauges", ask + src + helper + do + judge + more)
        for l in REG["lessons"]:
            if l.get("do"):
                self.assertNotIn("Gauge", learn.do_js(l["id"]).read_text(encoding="utf-8")[:0] + json.dumps(done(l["id"]).get("gauges", "")), l["id"])


class Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = computed()

    def test_distance_is_the_map_tools_own(self):
        # the flat projection of Core.study.ring: 110,574 m to a degree of latitude, 111,320 m x cos(latitude) to a degree of longitude
        self.assertAlmostEqual(learn.metres(18.0, -66.0, 18.01, -66.0), 1105.74, places=2)
        self.assertAlmostEqual(learn.metres(18.0, -66.0, 18.0, -66.01), 1113.2 * math.cos(math.radians(18.0)), places=2)
        js = (SITE / "js" / "core" / "study.js").read_text(encoding="utf-8")
        self.assertIn("kx = 111320 * Math.cos(lat * Math.PI / 180), ky = 110574", js, "learn.py measures as the Area around a point tool draws")

    def test_rings_grow_and_cover_a_circles_area(self):
        n = self.F["near"]
        self.assertEqual([r["m"] for r in n["rings"]], REG["figures"]["near"]["metres"])
        for a, b in zip(n["rings"], n["rings"][1:]):
            self.assertLessEqual(a["places"], b["places"])
            self.assertLessEqual(a["residents"], b["residents"])
        for r in n["rings"]:
            self.assertAlmostEqual(r["km2"], math.pi * r["m"] ** 2 / 1e6, places=2)
        self.assertGreaterEqual(n["rings"][0]["places"], 1, "the plaza itself is a listed place")
        self.assertEqual(n["place"], REG["figures"]["near"]["place"])

    def test_rings_count_what_the_tool_counts(self):
        # every listing with a point and not withheld, as site/js/studyareas.js loads "Tourism places" for a study area
        js = (SITE / "js" / "studyareas.js").read_text(encoding="utf-8")
        self.assertIn("filter(p => !p.withheld && isFinite(p.lng) && isFinite(p.lat))", js)
        places = learn.load_json(SITE / "data" / "places.json")
        self.assertTrue(all("lat" in p and not p.get("withheld") for p in learn.listed(places)))
        self.assertGreater(len(learn.listed(places)), len(learn.drawn(places)))

    def test_counts_and_rates_agree_with_the_municipio_file(self):
        r, s = self.F["rates"], self.F["shapes"]
        muni = learn.load_json(SITE / "data" / "municipalities.json")
        self.assertEqual(len(r["rows"]), 78)
        self.assertEqual(r["total"], s["counted"], "the municipios' places add to the places the map counts")
        self.assertLess(s["points"], s["counted"], "some counted places are not drawn (docs/places-privacy.md)")
        for name, count, pop, rate in r["rows"]:
            self.assertEqual((count, pop, rate), (muni[name]["assets"], muni[name]["population_2020"], muni[name]["assets_per_1000_residents"]))
        by_count = sorted(r["rows"], key=lambda x: (-x[1], x[0]))
        by_rate = sorted(r["rows"], key=lambda x: (-x[3], x[0]))
        self.assertEqual(r["top_count"]["name"], by_count[0][0])
        self.assertEqual(r["top_rate"]["name"], by_rate[0][0])
        self.assertEqual(r["top_count"]["rank_by_rate"], [x[0] for x in by_rate].index(r["top_count"]["name"]) + 1)
        self.assertEqual(r["top_rate"]["rank_by_count"], [x[0] for x in by_count].index(r["top_rate"]["name"]) + 1)

    def test_shapes_count_the_published_layers(self):
        s = self.F["shapes"]
        self.assertEqual(s["barrios"], 901)
        self.assertEqual(s["municipios"], 78)
        self.assertEqual(s["lines"], len(learn.load_json(SITE / "data" / "streams.geojson")["features"]))
        heat = learn.load_json(SITE / "data" / "heat_surface.json")
        self.assertEqual((s["cell_m"], s["cells_across"], s["cells_down"]), (round(heat["pixel_m"]), heat["size"][0], heat["size"][1]))


class StepTwoFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = computed()

    def test_count_describes_the_barrios(self):
        import statistics
        c = self.F["count"]
        n = [f["properties"]["assets"] for f in learn.load_json(SITE / "data" / "barrios.geojson")["features"]]
        self.assertEqual((c["barrios"], c["total"], c["max"], c["none"]), (len(n), sum(n), max(n), n.count(0)))
        self.assertEqual((c["mean"], c["median"]), (round(statistics.mean(n), 1), statistics.median(n)))
        self.assertEqual(sum(c["hist"]), len(n), "every barrio is in one class of the chart")
        self.assertEqual(len(c["hist"]), len(c["bins"]))
        self.assertGreater(c["mean"], c["median"], "the lesson's point: a few large barrios pull the mean up")

    def test_overlay_adds_the_municipios(self):
        o = self.F["overlay"]
        muni = learn.load_json(SITE / "data" / "municipalities.json")
        self.assertEqual(o["flood"]["inside"], sum(m["in_sfha"] for m in muni.values()))
        self.assertEqual(o["protected"]["inside"], sum(m["in_protected"] for m in muni.values()))
        for k in ("flood", "protected"):
            self.assertEqual(len(o[k]["top"]), 5)
            self.assertEqual(o[k]["top"], sorted(o[k]["top"], key=lambda r: (-r[3], r[0])))
            self.assertAlmostEqual(o[k]["pct"], o[k]["inside"] / o["places"] * 100, places=1)

    def test_a_walk_is_never_more_than_its_ring(self):
        w = self.F["walk"]
        self.assertEqual([s["min"] for s in w["steps"]], REG["figures"]["walk_minutes"])
        for s in w["steps"]:
            self.assertEqual(s["m"], s["min"] * 80, "4.8 km an hour, the tool's pace")
            self.assertLessEqual(s["residents"], s["ring_residents"])
            self.assertLess(s["km2"], s["ring_km2"])
        for a, b in zip(w["steps"], w["steps"][1:]):
            self.assertLess(a["residents"], b["residents"])
        ring800 = next(r for r in self.F["near"]["rings"] if r["m"] == 800)
        self.assertEqual(next(s for s in w["steps"] if s["m"] == 800)["ring_residents"], ring800["residents"], "the ring beside the walk is lesson B3's ring")
        js = (SITE / "js" / "studyareas.js").read_text(encoding="utf-8")
        self.assertIn("const WALK_MPM = 80, WALK_MIN = [5, 10, 15, 20];", js, "the helper walks at the tool's pace and the lesson offers the tool's minutes")

    def test_hexagons_hold_the_places_the_map_draws(self):
        h = self.F["hex"]
        self.assertEqual(h["places"], self.F["shapes"]["points"])
        self.assertEqual(h["km2"], 10)
        self.assertLess(h["half_cells"], h["cells"] / 2, "half of the places are in far fewer than half of the hexagons")
        self.assertLessEqual(h["max"], h["top10"])
        self.assertNotIn("land_km2", self.F, "the land of lesson B5 is in the lesson's own file")


class StepThreeFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = computed()

    def test_attributes_read_one_barrio_and_its_join(self):
        a = self.F["attributes"]
        feats = learn.load_json(SITE / "data" / "barrios.geojson")["features"]
        top = max(feats, key=lambda f: f["properties"]["assets"])["properties"]
        self.assertEqual((a["barrio"], a["assets"], a["geoid"], a["fields"]), (top["barrio"], top["assets"], top["geoid"], len(top)))
        self.assertEqual(a["joined"], a["barrios"], "every barrio of the map has a row in the survey file")
        names = [f["properties"]["barrio"] for f in feats]
        self.assertEqual(a["top_name"]["n"], max(names.count(n) for n in set(names)))
        self.assertGreater(a["shared_names"], 0, "the lesson's point: a name is a poor key")

    def test_relations_add_up(self):
        r = self.F["relations"]
        places = learn.basis(learn.load_json(SITE / "data" / "places.json"))
        with_point = [p for p in places if "lat" in p]
        self.assertEqual(r["loose"], sum(1 for p in with_point if not p.get("barrio")))
        self.assertEqual(r["in_barrio"] + r["loose"] + r["no_point_no_barrio"], r["places"], "every counted place is in a barrio, a point in none, or neither")
        self.assertLessEqual(r["off_island"], r["loose"])
        self.assertEqual(r["barrios"], self.F["shapes"]["barrios"])

    def test_classes_are_the_maps_own(self):
        """Lesson A4, the part the visitor does (decision 137): its values and every right answer, computed from the published files."""
        c = done("classes")
        series = learn.load_json(SITE / "data" / "housing_series.json")
        pov = next(v for v in series["vars"] if v["key"] == "poverty_pct")["years"][str(series["latest"]["acs"])]
        self.assertEqual((c["n"], c["year"]), (78, series["latest"]["acs"]))
        self.assertEqual(c["values"], pov[:78], "the newest poverty rate of the municipios, as the map shades it")
        self.assertEqual(c["names"], series["geo"]["names"][:78])
        palettes = (SITE / "js" / "core" / "palettes.js").read_text(encoding="utf-8")
        self.assertEqual(c["ramp"], re.findall(r"#[0-9A-F]{6}", re.search(r"blue: \[([^\]]*)\]", palettes).group(1)), "the colors of the layer the lesson's links open")
        # equal intervals, worked out here on its own: five equal steps of the range of values
        lo, hi = min(c["values"]), max(c["values"])
        top = lo + (hi - lo) * 4 / 5
        g, b = c["guess"], c["back"]
        self.assertEqual(g["equal"], sum(1 for v in c["values"] if v > top))
        self.assertEqual(b["answer"], round(top, 1))
        self.assertEqual(b["answer"], b["by"]["equal"], "the lesson's links open the map in equal intervals: its legend shows this limit")
        self.assertEqual(b["options"], sorted(set(b["by"].values())))
        self.assertEqual(len(b["options"]), 3, "three different limits to choose from")
        # quantiles of five classes: about a fifth of the municipios in each
        self.assertEqual(g["options"], sorted(set(g["options"])))
        self.assertIn(g["answer"], g["options"])
        self.assertIn(g["equal"], g["options"])
        self.assertTrue(g["per"][0] <= g["answer"] <= g["per"][1] and c["n"] // 5 - 1 <= g["per"][0] and g["per"][1] <= c["n"] // 5 + 2)
        self.assertLess(c["goals"]["few"], g["answer"], "the figure does not start with a goal of the challenge reached")
        self.assertGreater(c["goals"]["many"], g["answer"])
        spec = REG["figures"]["classes"]
        self.assertEqual((c["k_min"], c["k_max"], c["goals"]["few"], c["goals"]["many"]), (spec["k_min"], spec["k_max"], spec["few"], spec["many"]))
        # the practice questions
        f, s = c["practice"]["fifth"], c["practice"]["skew"]
        self.assertEqual(f["n"], len(learn.load_json(SITE / "data" / "barrios.geojson")["features"]))
        self.assertEqual(f["answer"], round(f["n"] / 5 / 10) * 10)
        muni = learn.load_json(SITE / "data" / "municipalities.json")
        ranked = sorted(c["names"], key=lambda n: -muni[n]["assets"])
        self.assertEqual((s["name"], s["max"], s["next_name"], s["next"]), (ranked[0], muni[ranked[0]]["assets"], ranked[1], muni[ranked[1]]["assets"]))
        self.assertEqual(s["by"][s["answer"]], max(s["by"].values()))
        self.assertEqual(len(set(s["by"].values())), 3)
        small = min(m["assets"] for n, m in muni.items() if n in c["names"])
        self.assertEqual(s["by"]["equal"], sum(1 for n in c["names"] if muni[n]["assets"] <= small + (s["max"] - small) / 5), "the first of five equal steps, worked out here on its own")
        html = (SITE / "learn.html").read_text(encoding="utf-8")
        for m in "qej":   # the links cut the classes from the newest year alone, as the figure does ("Same classes in every year" off)
            self.assertIn(f'index.html#e=poverty_pct.f.value.blue.{m}.1.0"', html)

    def test_the_small_map_has_every_municipio(self):
        js = learn.MAP_JS.read_text(encoding="utf-8")
        m = json.loads(js[js.index("{"):js.rindex("}") + 1])
        self.assertEqual(m["names"], done("classes")["names"])
        self.assertEqual(len(m["d"]), 78)
        self.assertTrue(all(d.startswith("M") and d.endswith("Z") for d in m["d"]), "an outline for each municipio")
        self.assertEqual(m["w"], 200)

    def test_no_answer_is_typed_by_hand(self):
        """Decision 137: a right answer is computed by learn.py. A lesson's script marks the right option by comparing with its data, and its sentences carry no number."""
        lessons = [l["id"] for l in REG["lessons"] if l.get("do")]
        self.assertEqual(lessons, ["shapes", "attributes", "relations", "classes", "rates", "sure", "stack", "pair", "relief", "count", "overlay", "near", "network", "between", "concentrate", "conditions", "regions", "years", "areasize", "cause", "leftout", "source", "owndata", "qgis", "workflow"],
                         "every lesson")
        for l in lessons:
            js = (SITE / "js" / f"learn_do_{l}.js").read_text(encoding="utf-8")
            rights = re.findall(r"\bright: ([^,}]+)", js)
            self.assertGreaterEqual(len(rights), 2)
            if l == "between":   # its first question is about the rain gauges, read when the lesson opens: the municipio farthest from one is worked out there
                self.assertIn("ORDER = NM.map((_, i) => i).sort((p, q) => NEAR[q][0][0] - NEAR[p][0][0] || (NM[p] < NM[q] ? -1 : 1));", js)
                self.assertIn("const far = ORDER[0],", js)
                rights.remove("i === far")
            for r in rights:
                self.assertRegex(r, r"=== (\w+\.)+answer$", "the right option is the one the data file names")
            for a in re.findall(r"\banswer: ([^,}]+)", js):
                self.assertRegex(a, r"^\w+\.answer$", "a typed number or an ordered list is checked against the data file")
            es = learn.load_json(ROOT / "i18n_src" / "es" / f"learn_do_{l}.json")
            for k, v in es.items():
                if k != "_about":
                    bare = lambda s: re.sub(r"\{\w+\}|\b3D\b", "", s)   # a value's name may end in a digit ({a0}: the value before); the sentence around it may not hold one
                    self.assertNotRegex(bare(k), r"\d", f"a number typed into a sentence: {k[:60]}")
                    self.assertNotRegex(bare(v), r"\d", f"a number typed into a Spanish sentence: {v[:60]}")
                    self.assertNotRegex(v, r"\b(tú|tu|tus|te|ti)\b", "formal usted")
            self.assertTrue(learn.do_js(l).exists())

    def test_sure_counts_the_maps_flags(self):
        s = self.F["sure"]
        self.assertLess(s["muni"]["pct"], s["barrio"]["pct"], "the lesson's point: smaller areas, wider margins")
        self.assertGreater(s["big"]["residents"], s["small"]["residents"])
        self.assertLess(s["big"]["moe"], s["small"]["moe"])
        self.assertTrue(learn.unreliable(0, 1) and learn.unreliable(10, 3.1) and not learn.unreliable(10, 3) and not learn.unreliable(10, 0))
        self.assertTrue(learn.whole_share(100, None) and learn.whole_share(100, 0) and not learn.whole_share(100, 2) and not learn.whole_share(99.9, None))
        self.assertGreater(s["barrio"]["whole"], 0)
        self.assertEqual(s["muni"]["whole"], 0, "the lesson says only barrios have a rate of exactly 100% with no margin")
        js = (SITE / "js" / "core" / "reliability.js").read_text(encoding="utf-8")
        self.assertIn(f"const MOE_SHARE = {learn.MOE_SHARE}, ", js, "the lesson flags what the map flags")


class LessonsYouDo(unittest.TestCase):
    """Decision 137, step 3: the six other lessons of "Read a map" that the visitor does. Each right answer is worked out here again, in Python, from the
    published files or from the figures learn.py computes on its own; the lessons' data come from the map's code run with Node (learn_src/do_read.js)."""
    @classmethod
    def setUpClass(cls):
        cls.F = computed()
        cls.muni = learn.load_json(SITE / "data" / "municipalities.json")
        cls.series = learn.load_json(SITE / "data" / "housing_series.json")
        cls.barrios = [f["properties"] for f in learn.load_json(SITE / "data" / "barrios.geojson")["features"]]
        cls.html = (SITE / "learn.html").read_text(encoding="utf-8")

    def var(self, key, year):
        return next(v for v in self.series["vars"] if v["key"] == key)["years"][str(year)][:78]

    def test_the_pages_file_holds_no_figure(self):
        """Every lesson carries its values in a file of its own, loaded when it is opened: the file the page loads first holds the parts and the lessons alone."""
        self.assertEqual(list(written()), ["parts", "lessons", "planned"])
        self.assertFalse((SITE / "js" / "learn_figs.js").exists())
        self.assertFalse(hasattr(learn, "page_figures"))

    def test_a1_layers_and_shapes(self):
        s, F = done("shapes"), self.F["shapes"]
        n = {l["key"]: l["n"] for l in s["layers"]}
        heat = learn.load_json(SITE / "data" / "heat_surface.json")
        self.assertEqual(n, {"places": F["points"], "streams": F["lines"], "barrios": F["barrios"], "surfheat": heat["cells_drawn"]}, "each layer's pieces, as learn.py and the heat build count them")
        self.assertEqual({l["key"]: l["kind"] for l in s["layers"]}, {"places": "point", "streams": "line", "barrios": "area", "surfheat": "grid"}, "one layer of each kind")
        self.assertEqual(s["guess"]["answer"], max(n, key=n.get))
        self.assertEqual(s["guess"]["times"], round(n["surfheat"] / n["places"]))
        self.assertEqual((s["cells"]["across"], s["cells"]["down"], s["cells"]["m"]), (heat["size"][0], heat["size"][1], round(heat["pixel_m"])))
        # the drawing order: the panes of the map (site/js/app.js), the grid at the bottom
        self.assertEqual(sorted(s["order"]), sorted(n))
        self.assertEqual(s["back"]["answer"], s["order"][0])
        panes = dict(kv.split(":") for kv in re.search(r"const panes = \{([^}]*)\}", (SITE / "js" / "app.js").read_text(encoding="utf-8")).group(1).replace(" ", "").split(","))
        self.assertLess(int(panes["surfheat"]), int(panes["barrios"]))
        self.assertEqual(min(("surfheat", "barrios"), key=lambda k: int(panes[k])), s["back"]["answer"])
        self.assertLess(int(panes["barrios"]), 400, "under Leaflet's own pane for lines and areas, where the streams are drawn")
        # the practice: each layer's kind, read here from its file
        def kind(f):
            g = learn.load_json(SITE / "data" / f)
            if "features" not in g:
                return "grid" if "pixel_m" in g else None
            return {"Point": "point", "LineString": "line", "Polygon": "area"}[g["features"][0]["geometry"]["type"].replace("Multi", "")]
        sort = s["practice"]["sort"]
        self.assertEqual(sort["answer"], {k: kind(f) for k, f in REG["figures"]["read"]["shapes"]["sort"]})
        self.assertEqual(sort["items"], [k for k, _ in REG["figures"]["read"]["shapes"]["sort"]])
        self.assertEqual(set(sort["answer"].values()), {"point", "line", "area", "grid"}, "the six layers to sort cover the four kinds")
        self.assertEqual(s["practice"]["river"]["answer"], "line")
        # the piece of the map is around the plaza of lesson B3, and its link opens there with the four layers
        self.assertEqual(s["at"], {k: self.F["near"][k] for k in ("place", "municipality", "lat", "lng")})
        m = s["map"]
        self.assertEqual(len(m["grid"]["cls"]), m["grid"]["cols"] * m["grid"]["rows"])
        self.assertTrue(m["areas"] and m["lines"] and m["points"], "the piece shows the four layers")
        for k in ("places", "watersheds", "barrios", "surfheat"):
            self.assertIn(k, LAYERS)
        self.assertIn("&l=places,watersheds,barrios,surfheat", (SITE / "js" / "learn_do_shapes.js").read_text(encoding="utf-8"))

    def test_a2_attributes_and_joins(self):
        a, B = done("attributes"), self.barrios
        names = [b["barrio"] for b in B]
        count = {n: names.count(n) for n in set(names)}
        self.assertEqual(a["barrios"], len(B))
        self.assertEqual(a["names"]["shared"], sum(1 for c in count.values() if c > 1))
        self.assertEqual(a["names"]["barrios"], sum(c for c in count.values() if c > 1))
        self.assertEqual((a["names"]["top_n"], count[a["names"]["top"]]), (max(count.values()),) * 2)
        self.assertEqual(a["names"]["municipios"], len({b["municipality"] for b in B}))
        g = a["guess"]
        self.assertEqual(g["answer"], a["names"]["shared"])
        self.assertEqual(sorted(g["options"]), sorted({a["names"]["top_n"], a["names"]["municipios"], a["names"]["shared"], a["names"]["barrios"]}))
        self.assertEqual(len(set(g["options"])), 4)
        # the rows of the figure: the barrios of one municipio, as the map's layer has them
        mine = {b["barrio"]: b for b in B if b["municipality"] == a["municipality"]}
        self.assertEqual(sorted(r["name"] for r in a["rows"]), sorted(mine))
        for r in a["rows"]:
            b = mine[r["name"]]
            self.assertEqual((r["geoid"], r["assets"], r["sfha"], r["lodging"]), (b["geoid"], b["assets"], b["sfha"], b["lodging"]))
            self.assertEqual(r["same"], count[r["name"]], "how many barrios of Puerto Rico have this name")
            self.assertEqual(sorted(r["where"]), sorted(x["municipality"] for x in B if x["barrio"] == r["name"] and x["municipality"] != a["municipality"]))
        self.assertTrue(any(r["same"] > 1 for r in a["rows"]) and any(r["same"] == 1 for r in a["rows"]), "the challenge can be met: a shared name and a name of its own")
        top = max(mine.values(), key=lambda b: b["assets"])
        self.assertEqual(a["top"], top["barrio"])
        k = a["back"]
        self.assertEqual((k["answer"], k["assets"], k["lodging"], k["per_km2"]), (top["sfha"], top["assets"], top["lodging"], round(top["assets_per_km2"])))
        self.assertEqual(len(set(k["options"])), 4)
        self.assertIn(k["answer"], k["options"])
        # the practice
        key, rows = a["practice"]["key"], a["practice"]["rows"]
        self.assertEqual(key["different"]["geoid"], len({b["geoid"] for b in B}))
        self.assertEqual(key["different"]["barrio"], len(count))
        self.assertEqual(key["different"]["municipality"], a["names"]["municipios"])
        self.assertEqual([c for c, d in key["different"].items() if d == len(B)], [key["answer"]], "one column alone names one barrio only")
        self.assertEqual((rows["answer"], rows["fields"], rows["stacked"]), (len(B), len(B[0]), 2 * len(B)))
        self.assertEqual(rows["columns"], rows["fields"] + rows["acs"])
        self.assertEqual(rows["acs"], len(learn.acs_barrios()[2]), "the columns of the survey file of the barrios")
        self.assertIn('id="lnAttributesTry"', self.html)

    def test_a3_spatial_relations(self):
        r, F = done("relations"), self.F["relations"]
        p = r["places"]
        self.assertEqual((p["counted"], p["in_barrio"], p["loose"], p["no_point"], p["median_m"]), (F["places"], F["in_barrio"], F["loose"], F["no_point_no_barrio"], F["median_m"]), "as learn.py counts them on its own")
        g = r["guess"]
        self.assertEqual(g["answer"], F["loose"])
        self.assertEqual(g["share"], round(F["loose"] / F["places"] * 100, 1))
        self.assertEqual(sorted(g["options"]), sorted({0, F["no_point_no_barrio"], F["loose"], round(F["places"] / 10)}))
        # the line the point moves on: inside a barrio, across the edge two barrios share, over the drawn coast and out
        kinds = [s["s"] for s in r["stops"]]
        self.assertEqual(kinds[0], "in")
        self.assertEqual((kinds.count("edge"), kinds.count("coast")), (1, 1))
        self.assertLess(kinds.index("edge"), kinds.index("coast"))
        self.assertTrue(all(k == "out" for k in kinds[kinds.index("coast") + 1:]) and kinds[-1] == "out")
        edge = r["stops"][kinds.index("edge")]
        self.assertEqual({r["names"][edge["a"]], r["names"][edge["b"]]}, {r["first"], r["second"]})
        self.assertTrue(all(s["near"] > 0 for s in r["stops"] if s["s"] == "out"))
        # the municipios that touch one: worked out here from the outlines, as shared corners
        feats = learn.load_json(SITE / "data" / "municipios.geojson")["features"]
        def corners(geom):
            polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            return {(round(x, 5), round(y, 5)) for poly in polys for ring in poly for x, y in ring}
        by = {f["properties"]["municipality"]: corners(f["geometry"]) for f in feats}
        k = r["back"]
        touching = sorted(n for n, c in by.items() if n != k["name"] and len(c & by[k["name"]]) >= 2)
        self.assertEqual(k["list"], touching)
        self.assertEqual(k["answer"], len(touching))
        self.assertIn(k["answer"], k["options"])
        # the practice: a region's rate counts each municipio by its residents, as Build my region does
        reg = r["practice"]["region"]
        self.assertEqual(reg["names"][0], k["name"])
        self.assertLessEqual(set(reg["names"][1:]), set(k["list"]), "a region of municipios that touch")
        whole = sum(a * b for a, b in zip(reg["rates"], reg["residents"])) / sum(reg["residents"])
        self.assertEqual(reg["answer"], round(whole, 1))
        self.assertEqual(reg["plain"], round(sum(reg["rates"]) / 3, 1))
        self.assertEqual(reg["highest"], round(max(reg["rates"]), 1))
        self.assertEqual(len(set(reg["options"])), 3)
        self.assertGreater(abs(reg["plain"] - reg["answer"]), 1, "the plain average is a different answer")
        left = r["practice"]["left"]
        self.assertEqual(left["count"], self.muni[left["name"]]["assets"])
        self.assertEqual(left["in_barrios"], sum(b["assets"] for b in self.barrios if b["municipality"] == left["name"]))
        self.assertEqual(left["answer"], left["count"] - left["in_barrios"])
        self.assertGreater(left["answer"], 0)

    def test_a5_counts_and_rates(self):
        t = done("rates")
        pop = self.var("population", t["residents_year"])
        self.assertEqual(t["residents_year"], self.series["latest"]["pop"], "the newest estimate of residents: the one the map divides by")
        self.assertEqual(t["names"], self.series["geo"]["names"][:78])
        for name, (count, people, rate, km2, dens), res in zip(t["names"], t["rows"], pop):
            self.assertEqual((count, people), (self.muni[name]["assets"], res))
            self.assertAlmostEqual(rate, count / people * t["per"], places=3)
            self.assertAlmostEqual(dens, count / km2, places=2)
        rate = [r[2] for r in t["rows"]]
        count = [r[0] for r in t["rows"]]
        g = t["guess"]
        self.assertEqual(g["answer"], rate.index(max(rate)))
        self.assertIn(count.index(max(count)), g["options"], "the municipio with the most places is one of the choices")
        self.assertEqual(len(set(g["options"])), 4)
        # the map's classes: five with about the same number of municipios, and no municipio in a class under a lower rate's
        for mode, col in (("count", 0), ("per1000", 2), ("perkm2", 4)):
            cls = [int(c) for c in t["cls"][mode]]
            self.assertEqual(sorted(set(cls)), [0, 1, 2, 3, 4])
            self.assertTrue(all(14 <= cls.count(c) <= 17 for c in range(5)))
            ranked = sorted(range(78), key=lambda i: t["rows"][i][col])
            self.assertEqual([cls[i] for i in ranked], sorted(cls))
        k = t["back"]
        rank = lambda vals, i: sorted(vals, reverse=True).index(vals[i]) + 1
        self.assertLessEqual(rank(count, k["i"]), t["top"])
        self.assertEqual(rank(rate, k["i"]), max(rank(rate, i) for i in range(78) if rank(count, i) <= t["top"]), "of the ten with the most places, the one that falls furthest per 1,000 residents")
        self.assertEqual(k["answer"], int(t["cls"]["per1000"][k["i"]]))
        self.assertEqual(k["classes"], 5)
        w = t["practice"]["work"]
        self.assertEqual(w["answer"], round(count[w["i"]] / t["rows"][w["i"]][1] * t["per"], 1))
        # the challenge can be met both ways
        top = lambda vals: {i for i in range(78) if rank(vals, i) <= t["top"]}
        self.assertTrue(top(count) - top(rate) and top(rate) - top(count))
        # the practice: a count of older residents follows the residents, not their share
        o = t["practice"]["older"]
        share = self.var("age65_pct", t["residents_year"])
        self.assertTrue(re.search(r"\b65\b", next(v for v in self.series["vars"] if v["key"] == "age65_pct")["label"]) and o["age"] == 65)
        older = [p * s / 100 for p, s in zip(pop, share)]
        land = [r[3] for r in t["rows"]]
        self.assertEqual((o["with_people"], o["with_share"], o["with_land"]), (len(top(older) & top(pop)), len(top(older) & top(share)), len(top(older) & top(land))))
        self.assertEqual(o["answer"], "people")
        self.assertGreater(o["with_people"], max(o["with_share"], o["with_land"]))
        for link in ('index.html#s=assets"', 'index.html#s=assets_per_1000_residents"', 'index.html#s=assets_per_km2"'):
            self.assertIn(link, self.html, "the three maps the lesson compares")

    def test_a6_how_sure(self):
        s, F = done("sure"), self.F["sure"]
        self.assertEqual((s["window"], s["year"], s["rule"]), (F["window"], F["year"], round(learn.MOE_SHARE * 100)))
        self.assertEqual(s["n"], {"muni": F["muni"]["n"], "barrio": F["barrio"]["n"], "whole": F["barrio"]["whole"]})
        g, k = s["guess"], s["back"]
        self.assertEqual((g["answer"], g["muni"]), (F["barrio"]["flagged"], F["muni"]["flagged"]), "as learn.py counts them on its own, with the map's rule")
        self.assertEqual(g["as_muni"], round(F["muni"]["flagged"] / F["muni"]["n"] * F["barrio"]["n"]))
        self.assertEqual(g["quarter"], round(F["barrio"]["n"] / 4))
        self.assertEqual((k["answer"], k["barrio"], k["none"], k["income"]), (F["muni"]["flagged"], F["barrio"]["flagged"], F["barrio"]["none"], F["income_barrio"]["flagged"]))
        for q in (g, k):
            self.assertEqual(len(set(q["options"])), 4)
            self.assertIn(q["answer"], q["options"])
        # the slider: each limit keeps what is at or under it; the map's own limit keeps what the map does not mark
        mv, mm = self.var("poverty_pct", s["year"]), next(v for v in self.series["vars"] if v["key"] == "poverty_pct")["moe"][str(s["year"])][:78]
        self.assertEqual((s["rate"], s["moe"]), (mv, mm))
        spec = REG["figures"]["read"]["sure"]
        self.assertEqual([l["pct"] for l in s["limits"]], list(range(spec["min"], spec["max"] + 1, spec["step"])))
        for l in s["limits"]:
            self.assertEqual(l["muni"], sum(1 for v, m in zip(mv, mm) if v is not None and m is not None and (m == 0 or (v and m / abs(v) * 100 <= l["pct"]))))
        at = {l["pct"]: l for l in s["limits"]}
        self.assertEqual((at[s["rule"]]["muni"], at[s["rule"]]["barrio"]), (F["muni"]["n"] - F["muni"]["flagged"], F["barrio"]["n"] - F["barrio"]["flagged"]))
        self.assertTrue(all(a["barrio"] <= b["barrio"] and a["muni"] <= b["muni"] for a, b in zip(s["limits"], s["limits"][1:])))
        # the challenge: not reached where the figure starts (the map's own limit), reached one step on
        self.assertEqual(s["goal"]["more_than"], F["barrio"]["n"] // 2)
        self.assertLessEqual(at[s["rule"]]["barrio"], s["goal"]["more_than"])
        self.assertEqual(s["goal"]["at"], min(p for p, l in at.items() if l["barrio"] > s["goal"]["more_than"]))
        gap = lambda i, j: abs(mv[i] - mv[j]) - math.hypot(mm[i], mm[j])
        self.assertGreater(gap(s["first"], s["last"]), 0, "the two municipios the figure opens with can be told apart")
        self.assertTrue(any(gap(i, j) <= 0 for i in range(78) for j in range(i)), "and some pair cannot")
        low = s["practice"]["low"]
        self.assertEqual(low["answer"], round(low["rate"] - low["moe"], 1))
        self.assertEqual(low["high"], min(100, round(low["rate"] + low["moe"], 1)))
        self.assertTrue(learn.unreliable(low["rate"], low["moe"]))
        why = s["practice"]["why"]
        self.assertGreater(why["muni"], why["barrio"])
        for link in ('index.html#e=poverty_pct.f"', 'index.html#e=poverty_pct.b"'):
            self.assertIn(link, self.html)

    def test_a7_several_datasets(self):
        k = done("stack")
        self.assertEqual(k["names"], self.series["geo"]["names"][:78])
        self.assertEqual((k["poverty"], k["degrees"]), (self.var("poverty_pct", k["year"]), self.var("bachelors_pct", k["year"])))
        self.assertEqual(k["residents"], [self.muni[n]["population_2020"] for n in k["names"]])
        self.assertEqual((k["year"], k["census"]), (self.series["latest"]["acs"], 2020))
        a, b = [int(c) for c in k["a"]], [int(c) for c in k["b"]]
        G = k["guess"]["groups"]
        counts = [[sum(1 for i in range(78) if b[i] == y and a[i] == x) for x in range(G)] for y in range(G)]
        self.assertEqual(k["counts"], counts, "counts[degrees group][poverty group], counted here from the groups")
        for groups, vals in ((a, k["poverty"]), (b, k["degrees"])):   # three groups of about the same number, none under a lower value's
            self.assertTrue(all(24 <= groups.count(g) <= 28 for g in range(G)))
            ranked = sorted(range(78), key=lambda i: vals[i])
            self.assertEqual([groups[i] for i in ranked], sorted(groups))
        flat = [c for row in counts for c in row]
        self.assertEqual((k["max"], k["min"]), (max(flat), min(flat)))
        self.assertEqual(flat.count(k["max"]), 1, "one box holds the most: the first goal of the challenge names it")
        self.assertEqual(k["guess"]["answer"], G * G)
        self.assertEqual(sorted(k["guess"]["options"]), sorted({G, 2 * G, G * G, k["guess"]["classes"] ** 2}))
        back = k["back"]
        self.assertEqual(back["answer"], counts[0][G - 1], "low in degrees, high in poverty: the bottom right box of the map's legend")
        self.assertEqual(back["counts"], {"poor_few": counts[0][G - 1], "rich_many": counts[G - 1][0], "poor_many": counts[G - 1][G - 1], "rich_few": counts[0][0]})
        self.assertEqual(len(set(back["options"])), 3)
        self.assertGreater(min(counts[0][G - 1], counts[G - 1][0]), 2 * max(counts[0][0], counts[G - 1][G - 1]), "the lesson's point: two corners full, two almost empty")
        nine = k["practice"]["ninth"]
        self.assertEqual(nine["answer"], round(78 / (G * G)))
        hollow = k["practice"]["hollow"]
        self.assertEqual(hollow["answer"], "cover")
        self.assertGreater(hollow["hidden"], 0)
        spec = REG["figures"]["read"]["stack"]
        self.assertAlmostEqual(max(k["r"]), spec["r_max"], places=1)
        self.assertEqual(k["residents"].index(max(k["residents"])), k["r"].index(max(k["r"])), "the area of a circle grows with the residents")
        self.assertIn('index.html#e=poverty_pct.f.value.blue.q.1.0.0.85.0,bachelors_pct.f.value.green.q.1.0.0.85.0"', self.html, "the link the lesson reads the nine boxes from")
        grid = re.search(r"const BIVARIATE = (\[\[.*?\]\]);", (SITE / "js" / "core" / "palettes.js").read_text(encoding="utf-8")).group(1)
        self.assertEqual(k["grid"], json.loads(grid.replace("'", '"')), "the nine colors of the map's own legend")


class AskAQuestion(unittest.TestCase):
    """Decision 137, step 4: the six lessons of "Ask a question" that the visitor does. Their values come from the map's code run with Node
    (learn_src/do_ask.js). Here each is worked out again in Python, from the published files or from the figures learn.py counts on its own."""
    @classmethod
    def setUpClass(cls):
        cls.F = computed()
        cls.muni = learn.load_json(SITE / "data" / "municipalities.json")
        cls.barrios = [f["properties"] for f in learn.load_json(SITE / "data" / "barrios.geojson")["features"]]

    def test_b1_the_mean_and_the_median(self):
        import statistics
        t, v = done("count"), sorted(b["assets"] for b in self.barrios)
        self.assertEqual((t["n"], t["total"]), (len(v), sum(v)))
        self.assertEqual(len(t["means"]), REG["figures"]["ask"]["count"]["max_drop"] + 1)
        for k, (mean, median) in enumerate(zip(t["means"], t["medians"])):
            left = v[:len(v) - k]
            self.assertAlmostEqual(mean, sum(left) / len(left), delta=0.05 + 1e-9, msg=f"the mean without the {k} largest")
            self.assertEqual(median, statistics.median(left), f"the median without the {k} largest")
        self.assertEqual(t["largest"], v[::-1][:len(t["largest"])])
        moves = next(k for k, m in enumerate(t["medians"]) if m != t["medians"][0])
        self.assertEqual(t["goals"], {"one": 1, "moves": moves})
        self.assertGreater(moves, 1, "one barrio moves the mean and not the median: the lesson's point")
        self.assertEqual(t["below"], sum(1 for x in v if x < sum(v) / len(v)))
        top = sorted(self.barrios, key=lambda b: -b["assets"])
        self.assertEqual((t["top"]["barrio"], t["top"]["count"], t["back"]["barrio"], t["back"]["municipality"], t["back"]["answer"]),
                         (top[0]["barrio"], top[0]["assets"], top[1]["barrio"], top[1]["municipality"], top[1]["assets"]))
        self.assertEqual(t["guess"]["answer"], statistics.median(v))
        for q in (t["guess"], t["back"]):
            self.assertEqual(q["options"].count(q["answer"]), 1)
            self.assertEqual(len(set(q["options"])), len(q["options"]))
        p = t["practice"]["list"]
        own = sorted(b["assets"] for b in self.barrios if b["municipality"] == p["name"])
        self.assertEqual((p["values"], p["answer"], len(own) % 2), (own, statistics.median(own), 0))
        self.assertAlmostEqual(p["mean"], sum(own) / len(own), delta=0.05 + 1e-9)
        self.assertGreater(p["mean"], p["answer"], "a municipio where the mean is above the median too")

    def test_b2_two_layers_over_the_places(self):
        t, o = done("overlay"), self.F["overlay"]
        i = t["inside"]
        groups = {k: len(v) // 2 for k, v in t["pts"].items()}
        self.assertEqual(sum(groups.values()), t["n"])
        self.assertEqual((i["flood"], i["prot"], i["both"], i["either"]), (groups["flood"] + groups["both"], groups["prot"] + groups["both"], groups["both"], t["n"] - groups["none"]))
        self.assertEqual(i["either"], i["flood"] + i["prot"] - i["both"], "the places in both layers are counted once")
        self.assertEqual((t["island"]["places"], t["island"]["inside"], t["island"]["pct"]), (o["places"], o["flood"]["inside"], o["flood"]["pct"]))
        self.assertEqual(t["guess"]["answer"], i["flood"])
        b = next(x for x in self.barrios if x["barrio"] == t["back"]["barrio"] and x["municipality"] == t["back"]["municipality"])
        self.assertEqual((t["back"]["places"], t["back"]["inside"], t["back"]["answer"]), (b["assets"], b["sfha"], b["assets"] - b["sfha"]))
        self.assertEqual(t["back"]["options"].count(t["back"]["answer"]), 1)
        share = max((m for m in self.muni if self.muni[m]["assets"]), key=lambda m: self.muni[m]["in_sfha"] / self.muni[m]["assets"])
        most = max(self.muni, key=lambda m: self.muni[m]["in_sfha"])
        s, two = t["practice"]["share"], t["practice"]["two"]
        self.assertEqual((s["name"], s["inside"], s["places"], s["answer"]), (share, self.muni[share]["in_sfha"], self.muni[share]["assets"], round(self.muni[share]["in_sfha"] / self.muni[share]["assets"] * 100)))
        self.assertEqual((two["a"]["name"], two["b"]["name"], two["answer"]), (share, most, "each"))
        self.assertNotEqual(share, most, "one has the largest share, the other the most places inside")
        # the piece of the map is around the same municipio's middle, and its outlines are whole numbers of the drawing
        self.assertRegex(t["d"]["flood"], r"^[MLZ0-9 -]+$")
        self.assertRegex(t["d"]["prot"], r"^[MLZ0-9 -]+$")

    def test_b3_a_ring_around_the_plaza(self):
        t, n = done("near"), self.F["near"]
        self.assertEqual((t["place"], t["municipality"], t["lat"], t["lng"]), (n["place"], n["municipality"], n["lat"], n["lng"]), "the plaza of the registry, as the links give it to the tools")
        spec = REG["figures"]["ask"]["near"]
        self.assertEqual([r["m"] for r in t["rings"]], list(range(spec["min"], spec["max"] + 1, spec["step"])))
        by_m = {r["m"]: r for r in n["rings"]}
        shared = [r for r in t["rings"] if r["m"] in by_m]
        self.assertGreaterEqual(len(shared), 3)
        for r in shared:
            self.assertEqual(r, by_m[r["m"]], f"the ring of {r['m']} m, as learn.py counts it")
        for r in t["rings"]:
            self.assertAlmostEqual(r["km2"], math.pi * r["m"] ** 2 / 1e6, delta=0.005 + 1e-9)
        last = t["rings"][-1]
        half = lambda k: next(i for i, r in enumerate(t["rings"]) if r[k] * 2 > last[k])
        self.assertEqual(t["goals"], {"places": half("places"), "residents": half("residents")})
        g = t["guess"]
        self.assertEqual((t["rings"][g["b"]]["m"], g["answer"]), (2 * t["rings"][g["a"]]["m"], 4))
        self.assertEqual(t["back"]["answer"], t["rings"][t["back"]["i"]]["residents"])
        self.assertIn(t["rings"][t["back"]["i"]]["m"], by_m, "a distance the tool offers")
        self.assertEqual(t["census"], max(int(k.split("_")[1]) for k in next(iter(self.muni.values())) if re.fullmatch(r"population_\d{4}", k)))
        w = next(s for s in self.F["walk"]["steps"] if s["m"] == t["rings"][t["practice"]["bridge"]["i"]]["m"])
        self.assertEqual((t["practice"]["bridge"]["walk"], t["practice"]["bridge"]["ring"], t["practice"]["bridge"]["answer"]), (w["residents"], w["ring_residents"], "line"))

    def test_b4_a_walk_beside_its_ring(self):
        t, w = done("network"), self.F["walk"]
        self.assertEqual(len(t["steps"]), len(w["steps"]))
        for s, own in zip(t["steps"], w["steps"]):
            self.assertEqual({k: s[k] for k in own}, own, f"the walk of {own['min']} minutes, as learn.py has it")
            self.assertEqual(len(s["rects"]) % 4, 0)
            self.assertLess(s["km2"], s["ring_km2"])
        pct = [s["residents"] / s["ring_residents"] for s in t["steps"]]
        start = t["start"]
        self.assertEqual(t["goals"], {"low": pct.index(min(pct)), "promise": next(i for i, s in enumerate(t["steps"]) if s["residents"] >= t["steps"][start]["ring_residents"])})
        self.assertEqual((t["guess"]["answer"], t["back"]["answer"]), (t["steps"][t["guess"]["i"]]["residents"], t["steps"][t["back"]["i"]]["residents"]))
        p = t["practice"]["share"]
        self.assertEqual(p["answer"], round(t["steps"][p["i"]]["residents"] / t["steps"][p["i"]]["ring_residents"] * 100))
        self.assertEqual(t["practice"]["larger"]["answer"], "no")
        self.assertEqual(t["mpm"], 80)

    def test_b5_what_the_build_knows_without_the_gauges(self):
        t = done("between")
        self.assertEqual(t["names"], done("rates")["names"])
        self.assertEqual(t["land_km2"], round(sum(self.muni[n]["land_km2"] for n in t["names"])))
        heat, slope = learn.load_json(SITE / "data" / "heat_surface.json"), learn.load_json(SITE / "data" / "slope_surface.json")
        self.assertEqual((t["cell_m"], t["practice"]["cells"]["answer"], t["practice"]["trust"]["cells"]), (round(heat["pixel_m"]), round(1e6 / heat["pixel_m"] ** 2), heat["cells_drawn"]))
        self.assertEqual(t["back"], {"answer": "slope", "cells": slope["cells_drawn"]})
        self.assertEqual((t["nearest"], t["far"]), (REG["figures"]["ask"]["between"]["nearest"], REG["figures"]["ask"]["between"]["far"]))
        m = learn.load_json(SITE / "data" / "municipios.geojson")
        for name, (lng, lat) in zip(t["names"], t["mid"]):
            f = next(x for x in m["features"] if x["properties"]["municipality"] == name)
            pts = [p for poly in (f["geometry"]["coordinates"] if f["geometry"]["type"] == "MultiPolygon" else [f["geometry"]["coordinates"]]) for ring in poly for p in ring]
            self.assertAlmostEqual(lng, (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2, places=3, msg=name)
            self.assertAlmostEqual(lat, (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2, places=3, msg=name)
        self.assertEqual(set(t), {"names", "mid", "proj", "land_km2", "cell_m", "nearest", "far", "back", "practice"}, "no gauge, and no answer that needs one")
        js = (SITE / "js" / "learn_do_between.js").read_text(encoding="utf-8")
        for drawn in ("<image", "<rect", "Gradient", "interpol", "ramp"):
            self.assertNotIn(drawn, js, "the lesson draws points and lines: no surface between the gauges (decision 93 (c))")

    def test_b6_the_same_places_in_three_sizes_of_hexagon(self):
        t, h = done("concentrate"), self.F["hex"]
        self.assertEqual([s["km2"] for s in t["sizes"]], REG["figures"]["ask"]["concentrate"]["sizes"])
        self.assertEqual([f"hex{s['km2']}" for s in t["sizes"]], re.findall(r'<option value="(hex\d+)">', (SITE / "index.html").read_text(encoding="utf-8")), "the sizes the map offers")
        s = t["sizes"][t["start"]]
        self.assertEqual((s["km2"], s["cells"], s["places"], s["max"], s["half"], s["one"]), (h["km2"], h["cells"], h["places"], h["max"], h["half_cells"], h["one"]), "the size the figure opens on, as learn.py has it")
        for s in t["sizes"]:
            marks = "".join(s["rows"]).replace(".", "")
            self.assertEqual((len(marks), sum(1 for c in marks if c in "56789")), (s["cells"], s["half"]), f"{s['km2']} km²: one mark for each hexagon")
            self.assertEqual(s["places"], h["places"], "the places do not move")
            self.assertGreaterEqual(s["max"], s["second"])
        share = [s["half"] / s["cells"] for s in t["sizes"]]
        alone = [i for i, s in enumerate(t["sizes"]) if s["max"] >= t["times"] * s["second"]]
        self.assertEqual((t["goals"]["tight"], [t["goals"]["alone"]]), (share.index(min(share)), alone))
        self.assertEqual((t["guess"]["answer"], t["back"]["answer"]), (t["sizes"][t["start"]]["half"], t["sizes"][t["back"]["i"]]["cells"]))
        self.assertEqual(t["practice"]["density"]["answer"], round(t["sizes"][t["start"]]["max"] / t["sizes"][t["start"]]["km2"], 1))
        q = t["practice"]["people"]
        self.assertEqual(q["answer"], t["sizes"][q["i"]]["people"])
        self.assertEqual(q["options"].count(q["answer"]), 1)

    def test_the_two_counts_must_agree_or_the_build_stops(self):
        """learn.py counts the barrios, the overlay, the rings, the walks, the hexagons, the poverty rates and the listings withheld by itself; do_ask.js and
        do_judge.js count them for the lessons. learn.agree() stops the build when they differ: each change below is one it must catch."""
        ask = lambda: {l: done(l) for l in ("count", "overlay", "near", "network", "concentrate", "areasize", "leftout")}
        learn.agree(self.F, ask(), ask())
        def one(a): a["count"]["means"][0] = round(a["count"]["means"][0] + 0.1, 1)
        def two(a): a["count"]["top"]["barrio"] = "Otro"
        def three(a): a["overlay"]["island"]["inside"] += 1
        def four(a): a["near"]["rings"][next(i for i, r in enumerate(a["near"]["rings"]) if r["m"] == 800)]["residents"] += 1
        def five(a): a["network"]["steps"][2]["ring_residents"] -= 79   # what a point not rounded as the tools round it gave
        def six(a): next(s for s in a["concentrate"]["sizes"] if s["km2"] == self.F["hex"]["km2"])["half"] += 1
        def seven(a): a["areasize"]["above"] += 1
        def eight(a): a["leftout"]["all"]["none"] -= 1
        said = set()
        for change in (one, two, three, four, five, six, seven, eight):
            a = ask()
            change(a)
            with self.assertRaises(ValueError) as e:
                learn.agree(self.F, a, a)
            said.add(str(e.exception).split(":")[0])
        self.assertEqual(len(said), 8, "each difference is named for its lesson and its figure")


class JudgeAndFurther(unittest.TestCase):
    """Decision 137, step 5: the lessons of "Judge a map" and "Take it further". Their values come from the map's code run with Node
    (learn_src/do_judge.js). Here each is worked out again in Python, from the published files."""
    @classmethod
    def setUpClass(cls):
        data = SITE / "data"
        cls.muni = learn.load_json(data / "municipalities.json")
        cls.series = learn.load_json(data / "housing_series.json")
        cls.names = cls.series["geo"]["names"][:78]
        cls.year = str(cls.series["latest"]["acs"])
        cls.barrios = [f["properties"] for f in learn.load_json(data / "barrios.geojson")["features"]]
        cls.acs = learn.load_json(data / "acs_barrio.json")
        cls.places = learn.load_json(data / "places.json")

    def var(self, key):
        return next(v for v in self.series["vars"] if v["key"] == key)["years"][self.year][:78]

    def by_barrio(self, key, what="years"):
        v = next(v for v in self.acs["vars"] if v["key"] == key)[what][self.year]
        return dict(zip(self.acs["geo"]["ids"], v))

    def test_c1_the_size_of_the_area(self):
        import statistics
        t, pov = done("areasize"), self.var("poverty_pct")
        v, m = self.by_barrio("poverty_pct"), self.by_barrio("poverty_pct", "moe")
        sure = lambda g: v.get(g) is not None and m[g] is not None and not learn.unreliable(v[g], m[g])
        by = [sorted(v[b["geoid"]] for b in self.barrios if b["municipality"] == n and sure(b["geoid"])) for n in self.names]
        self.assertEqual((t["names"], t["rates"], t["by"]), (self.names, pov, by))
        flat = [x for a in by for x in a]
        self.assertTrue(any(v[g] == 100 and m[g] is None for g in v), "a rate of 100% has no margin of error: such a barrio is not drawn as a sure one")
        self.assertLess(t["high"], 100)
        self.assertEqual((t["kept"], t["blank"], t["above"], t["below"]), (len(flat), len(self.barrios) - len(flat), sum(x > max(pov) for x in flat), sum(x < min(pov) for x in flat)))
        mid = statistics.median(pov)
        self.assertAlmostEqual(t["middle"], mid, delta=0.051)
        self.assertEqual(t["goals"]["hides"], [i for i, a in enumerate(by) if pov[i] < mid and a and a[-1] > max(pov)])
        self.assertEqual(t["goals"]["even"], [i for i, a in enumerate(by) if len(a) >= t["even_n"] and a[-1] - a[0] <= t["even"]])
        muni = sorted(self.names, key=lambda n: -self.muni[n]["assets_per_km2"])[:3]
        barrio = sorted(self.barrios, key=lambda b: -b["assets_per_km2"])[:3]
        self.assertEqual([x["name"] for x in t["tops"]["muni"]], muni)
        self.assertEqual([(x["name"], x["of"], x["n"]) for x in t["tops"]["barrio"]], [(b["barrio"], b["municipality"], b["assets"]) for b in barrio])
        self.assertEqual(t["tops"]["hex"][0]["n"], max(s["max"] for s in done("concentrate")["sizes"] if s["km2"] == t["hex"]), "the fullest hexagon of lesson B6")
        # no barrio is named with its poverty rate
        s = computed()["areasize"]["spread"]
        listed = {x["name"] for x in t["tops"]["barrio"]} | {x["of"] for x in t["tops"]["barrio"]}
        for b in (s["low"]["barrio"], s["high"]["barrio"]):
            self.assertTrue(b in listed or b in self.names or b not in json.dumps(t, ensure_ascii=False))
        self.assertEqual(t["guess"]["answer"], t["above"])
        self.assertIn(t["back"]["i"], t["goals"]["hides"])
        self.assertEqual(t["back"]["answer"], done("rates") and sum(1 for e in self.fifths(pov) if pov[t["back"]["i"]] > e), "its class of five, about the same number of municipios in each")

    @staticmethod
    def fifths(vals):
        s = sorted(vals)
        return [s[len(s) * k // 5] for k in (1, 2, 3, 4)]   # the highest value of each of the four lower groups, as the map cuts quantiles

    def test_c2_two_patterns_that_match(self):
        import statistics
        t, deg, pov = done("cause"), self.var("bachelors_pct"), self.var("poverty_pct")
        self.assertEqual((t["deg"], t["pov"]), (deg, pov))
        self.assertAlmostEqual(t["r"], statistics.correlation(deg, pov), delta=0.0051)
        for i in range(78):
            self.assertAlmostEqual(t["without"][i], statistics.correlation(deg[:i] + deg[i + 1:], pov[:i] + pov[i + 1:]), delta=0.0051, msg=self.names[i])
        d, p = self.by_barrio("bachelors_pct"), self.by_barrio("poverty_pct")
        both = [(d[g], p[g]) for g in d if d[g] is not None and p[g] is not None]
        self.assertEqual((t["barrio"]["n"], len(t["barrio"]["pts"])), (len(both), 2 * len(both)))
        self.assertAlmostEqual(t["barrio"]["r"], statistics.correlation(*zip(*both)), delta=0.0051)
        third = lambda vals: (sorted(vals)[78 // 3], sorted(vals)[78 * 2 // 3])   # the highest value of each of the two lower thirds, as the map cuts quantiles
        (_, ph), (dl, dh) = third(pov), third(deg)
        self.assertEqual(t["back"]["answer"], sum(1 for x, y in zip(deg, pov) if x > dh and y > ph))
        self.assertEqual(t["back"]["corner"], sum(1 for x, y in zip(deg, pov) if x <= dl and y > ph))

    def test_c3_what_is_left_out_and_no_small_count(self):
        t = done("leftout")
        base = [p for p in self.places if (p.get("confidence") or 0) >= 0.5 and p["type"] != "Places of Worship"]
        off = {n: sum(1 for p in base if p["municipality"] == n and "lat" not in p) for n in self.names}
        self.assertEqual(t["total"], [self.muni[n]["assets"] for n in self.names])
        self.assertEqual(t["off"], [v if v == 0 or v >= t["least"] else -1 for v in off.values()], "a count under the tool's own limit is not given")
        inc = self.by_barrio("median_hh_income")
        none = [sum(1 for b in self.barrios if b["municipality"] == n and inc.get(b["geoid"]) is None) for n in self.names]
        self.assertEqual((t["none"], t["barrios"]), (none, [sum(1 for b in self.barrios if b["municipality"] == n) for n in self.names]))
        self.assertEqual((t["all"]["off"], t["all"]["counted"], t["all"]["whole"]), (sum(off.values()), len(base), sum(1 for v in off.values() if not v)))
        held = [p for p in self.places if p.get("withheld")]
        self.assertEqual((t["all"]["withheld"], t["all"]["rentals"] + t["all"]["address"]), (len(held), len(held)), "the two reasons the lesson names are all of them")
        self.assertEqual(t["goals"]["privacy"], [i for i, n in enumerate(self.names) if off[n] * t["goals"]["one_in_places"] >= self.muni[n]["assets"]])
        self.assertEqual(t["goals"]["blank"], [i for i in range(78) if none[i] * t["goals"]["one_in_barrios"] >= t["barrios"][i]])
        self.assertNotRegex(json.dumps(t), r'"(lat|lng|id|barrio|name)"', "no place, no point and no barrio")

    def test_d1_the_files_are_three_barrios_and_the_limits_the_tools(self):
        t = done("owndata")
        self.assertEqual(t["limits"], computed()["owndata"])
        top = sorted(self.barrios, key=lambda b: -b["assets"])[:3]
        rows = t["states"]["named minus right"]["text"].split("\n")
        self.assertEqual([r.split(",")[0] for r in rows[1:]], [b["barrio"] for b in top], "the rows are barrios, not places")
        self.assertEqual([k for k, s in t["states"].items() if s.get("points")], ["named minus right"], "one file of the eight is right")
        self.assertEqual(sum(1 for s in t["states"].values() if s.get("error") == "columns"), 4)

    def test_d2_codes_and_degrees(self):
        import math
        t = done("qgis")
        ids = [b["geoid"] for b in self.barrios]
        for n, (barrio, gid, k) in zip(t["names"], t["barrios"]):
            own = [b for b in self.barrios if b["municipality"] == n]
            self.assertEqual((len(own), sum(1 for g in ids if g[:5] == gid[:5])), (k, k))
            most = max(b["assets"] for b in own)
            self.assertIn((barrio, gid), [(b["barrio"], b["geoid"]) for b in own if b["assets"] == most], "its barrio with the most tourism places")
        self.assertEqual(t["practice"]["join"]["answer"], len({g[:5] for g in ids} & set(ids)))
        g = t["practice"]["degree"]
        self.assertAlmostEqual(g["lng"] / g["lat"], 111320 * math.cos(math.radians(18.2)) / 110574, delta=0.003)
        self.assertEqual(g["answer"], "shorter" if g["lng"] < g["lat"] else "longer")
        st = (SITE / "js" / "core" / "study.js").read_text(encoding="utf-8")
        for k in ("lat_m", "lng_m"):
            self.assertIn(str(REG["figures"]["judge"]["qgis"][k]), st, "a degree, as the map's own tools measure it")


    def test_d3_the_steps_counted_again(self):
        """Lesson D3 comes from the Workflows page's own code. Here the schools are counted again from the files: kept by their students, and inside by
        another point-in-polygon test (shapely), with the municipio the school's own file gives it."""
        from shapely import STRtree
        from shapely.geometry import Point, shape
        t = done("workflow")
        load = lambda f: learn.load_json(SITE / "data" / f)["features"]
        schools = load("public_schools.geojson")
        name = {f["properties"]["GEOID"]: f["properties"]["municipality"] for f in load("municipios.geojson")}
        zones = [(f["properties"], shape(f["geometry"])) for f in load("flood.geojson")]
        wide = lambda p: p["FLD_ZONE"] != "X" or "0.2" in (p.get("ZONE_SUBTY") or "")
        tests = {"flood:sfha": lambda p: p["SFHA_TF"] == "T", "flood:all": wide}
        inside = {}
        for area, test in tests.items():
            shapes = [g for p, g in zones if test(p)]
            tree = STRtree(shapes)
            inside[area] = [len(tree.query(Point(s["geometry"]["coordinates"]), predicate="within")) > 0 for s in schools]
        self.assertEqual(sorted(t["areas"]), sorted(tests))
        self.assertEqual(len(t["states"]), len(t["sizes"]) * len(t["areas"]))
        def table(keep, area):
            by = {}
            for s, i in zip(schools, inside[area]):
                if keep(s["properties"]):
                    o = by.setdefault(name[s["properties"]["geoid"]], [0, 0])
                    o[0] += 1
                    o[1] += i
            return by
        for size in t["sizes"]:
            for area in t["areas"]:
                x, by = t["states"][f"{size} {area}"], table(lambda p: (p["students"] or 0) > size, area)
                self.assertEqual((x["all"], x["kept"], x["inside"], x["municipios"]), (len(schools), sum(o[0] for o in by.values()), sum(o[1] for o in by.values()), len(by)), f"{size} {area}")
                for n, all_, in_ in x["top"]:
                    self.assertEqual([all_, in_], by[n])
                self.assertGreaterEqual(min(r[2] for r in x["top"]), sorted((o[1] for o in by.values()), reverse=True)[len(x["top"]) - 1], "the municipios with the most inside")
        by = table(lambda p: True, "flood:sfha")
        rank = sorted(by, key=lambda n: -by[n][1])
        self.assertEqual((t["back"]["first"], t["back"]["municipality"], t["back"]["all"], t["back"]["answer"]), (rank[0], rank[1], *by[rank[1]]))
        self.assertEqual(t["practice"]["order"]["answer"], ["source", "within", "group", "output"])


class StepFourFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = computed()

    def test_areasize_compares_two_sizes_of_the_same_figure(self):
        a = self.F["areasize"]
        self.assertEqual(a["muni"]["n"], 78)
        self.assertLessEqual(a["barrio"]["lo"], a["muni"]["lo"], "smaller areas spread wider")
        self.assertGreaterEqual(a["barrio"]["hi"], a["muni"]["hi"])
        self.assertLessEqual(a["barrio"]["n"], self.F["sure"]["barrio"]["n"] - self.F["sure"]["barrio"]["flagged"], "only the estimates the map does not flag")
        s = a["spread"]
        self.assertLessEqual(s["low"]["rate"], s["high"]["rate"])

    def test_cause_correlations_are_the_maps_own(self):
        import statistics
        c = self.F["cause"]
        pts = [p for p in c["muni"]["points"] if None not in p]
        self.assertEqual(len(pts), c["muni"]["n"])
        self.assertAlmostEqual(statistics.correlation([p[0] for p in pts], [p[1] for p in pts]), c["muni"]["r"], places=2)
        self.assertLess(c["muni"]["r"], 0)
        self.assertLess(abs(c["barrio"]["r"]), abs(c["muni"]["r"]), "the lesson's point: the same relation, weaker by barrio")
        html = (SITE / "learn.html").read_text(encoding="utf-8")
        self.assertIn('index.html#e=bachelors_pct.f,poverty_pct.f"', html)

    def test_leftout_counts_the_privacy_rule(self):
        o = self.F["leftout"]
        places = learn.load_json(SITE / "data" / "places.json")
        w = [p for p in places if p.get("withheld")]
        self.assertEqual(o["withheld"], len(w))
        self.assertEqual(sum(o["reasons"].values()), o["withheld"])
        self.assertFalse(any("lat" in p or "name" in p for p in w), "a withheld listing has no point and no name")
        self.assertEqual(o["counted_not_drawn"], self.F["shapes"]["counted"] - self.F["shapes"]["points"])
        self.assertEqual(o["no_income"], self.F["sure"]["income_barrio"]["none"])


class StepFiveFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = computed()

    def test_owndata_quotes_the_tools_own_limits(self):
        o = self.F["owndata"]
        sa = (SITE / "js" / "studyareas.js").read_text(encoding="utf-8")
        self.assertIn(f"MAX_PTS = {o['max_points']}", sa.replace("200000", str(o["max_points"])))
        self.assertIn(f"up to {o['max_points']:,} points, {o['max_mb']} MB", sa, "the tool's own note says the same limits")
        st = (SITE / "js" / "core" / "study.js").read_text(encoding="utf-8")
        self.assertIn(f"MAX_AREAS = {o['max_areas']}", st)

    def test_qgis_reads_the_published_layers(self):
        q = self.F["qgis"]
        self.assertEqual(q["barrios"]["features"], self.F["shapes"]["barrios"])
        self.assertEqual(q["municipios"]["features"], self.F["shapes"]["municipios"])
        g = q["geoid"]
        self.assertEqual(g["state"] + g["county"] + g["subdivision"], g["full"])
        self.assertEqual(g["state"], "72", "Puerto Rico's code")

    def test_every_lesson_is_built_and_the_guide_prints_alone(self):
        self.assertEqual({l["status"] for l in REG["lessons"]}, {"built"})
        self.assertEqual(written()["planned"], 0)
        html = (SITE / "learn.html").read_text(encoding="utf-8")
        self.assertIn('id="guide"', html)
        self.assertIn('id="lnPrintGuide"', html)
        self.assertIn('id="lnHandout"', html)
        css = (SITE / "css" / "learn.css").read_text(encoding="utf-8")
        self.assertIn("body.ln-print-guide main > :not(#guide)", css)

    def test_one_lesson_at_a_time_and_the_whole_page_on_request(self):
        """Decision 137, step 2: the page's own HTML is the lesson list, so nothing jumps when its script runs; a lesson opens alone; the whole
        page stays one link away; and a browser without scripts still gets every lesson."""
        html = (SITE / "learn.html").read_text(encoding="utf-8")
        css = (SITE / "css" / "learn.css").read_text(encoding="utf-8")
        self.assertIn('<main class="page ln-page" id="lnMain" data-view="home">', html)
        self.assertIn('html:not(.ln-all) .ln-page[data-view="home"] > .lesson:not(:target), html:not(.ln-all) .ln-page[data-view="home"] > #guide:not(:target) { display: none; }', css,
                      "the list first, and a link straight to a lesson shows that lesson before the script runs")
        self.assertIn('html:not(.ln-all) .ln-page[data-view="home"]:has(> .lesson:target, > #guide:target) > :is(#lnHero, #lessons, #about) { display: none; }', css,
                      "a link straight to a lesson shows it alone from the first paint")
        # the whole page is whole from the first paint: the head marks <html> with the same test of the address that learn_page.js uses
        test = "/(^|[?&])view=all(&|$)/.test(location.search"
        self.assertIn("<script>if (" + test + ")) document.documentElement.classList.add('ln-all');</script>", html)
        self.assertIn("ALL = " + test + " || '')", (SITE / "js" / "learn_page.js").read_text(encoding="utf-8"))
        self.assertIn('<noscript><style>.ln-page[data-view] > section { display: block !important; }</style></noscript>', html, "without scripts: every lesson")
        kids = re.findall(r"\n  <(\w+)[ >]", html[html.index("<main"):html.index("</main>")])   # the children of <main>, by the page's own indent
        self.assertEqual(kids.count("section"), 3 + len(REG["lessons"]) + 1, "the list, each lesson, the guide and the notes below are sections: the rule for a browser without scripts shows them all")
        self.assertEqual(sorted(set(kids)), ["div", "nav", "section"])
        for part in ('<nav class="ln-nav ln-noprint" id="lnBar" data-t="skip" hidden></nav>', '<div class="ln-end ln-noprint" id="lnEnd" data-t="skip" hidden></div>',
                     '<p class="ln-try" id="lnStart" data-t="skip"></p>', '<div class="ln-path" id="lnCards" data-t="skip"></div>',
                     '<div class="ln-progress ln-noprint" id="lnProgress" role="status" data-t="skip"></div>', '<p class="ln-small ln-noprint" id="lnAll" data-t="skip"></p>'):
            self.assertIn(part, html)
        self.assertEqual(len(re.findall(r'<section class="hero" id="lnHero">', html)), 1)
        self.assertIn("@media print { .ln-nav, .ln-end, .ln-progress, #lnAll { display: none !important; } }", css, "a printed lesson carries no buttons")
        self.assertIn("  body.research .topbar, .toc, .skip, .ln-try, .ln-switch, #chatFab, .chat-fab { display: none !important; }", css,
                      "the site's top bar and menu stay off the printed page: css/ws.css shows them on a narrow screen with !important, so this rule must be the more specific one")
        # the bar's part names: without scripts each goes to its part's first lesson; the script points them at the part on the list
        for p in REG["parts"]:
            first = min((l for l in REG["lessons"] if l["part"] == p["id"] and l["status"] == "built"), key=lambda l: int(l["code"][1:]))
            self.assertIn(f'<a id="lnToc-{p["id"]}" href="#lesson-{first["id"]}">{p["name"]["en"]}</a>', html)
        js = (SITE / "js" / "learn_page.js").read_text(encoding="utf-8")
        self.assertIn("const a = $('lnToc-' + p.id); if (a) a.href = '#part-' + p.id;", js)
        # the page says what it keeps, and no longer says it keeps nothing
        self.assertNotIn("Nothing is stored", html)
        self.assertIn("The marks are kept only in this browser, with no name, and nothing is sent.", html)
        self.assertEqual([p["goal"]["en"] for p in written()["parts"]], [p["goal"]["en"] for p in REG["parts"]], "the line under each part's name comes from the registry")


class Links(unittest.TestCase):
    def test_the_link_map_names_built_lessons_and_real_tools_layers_and_terms(self):
        js = learn.LINKS_JS.read_text(encoding="utf-8")
        L = json.loads(js[js.index("{"):js.rindex("}") + 1])
        built = {l["id"]: l for l in REG["lessons"] if l["status"] == "built"}
        helps = set()   # the help buttons of the 2D map and the 3D view
        for page in ("index.html", "3d.html"):
            helps |= set(re.findall(r'data-help="([a-z0-9_]+)"', (SITE / page).read_text(encoding="utf-8")))
        for mt, (lesson, title) in L["tools"].items():
            self.assertIn(mt, TOOLS); self.assertIn(lesson, built); self.assertEqual(title, built[lesson]["title"])
        for key, (lesson, _) in L["layers"].items():
            self.assertIn(key, helps, "a layer link is keyed by a help button of the map or the 3D view"); self.assertIn(lesson, built)
        for term, (lesson, _) in L["terms"].items():
            self.assertIn(term, GLOSSARY); self.assertIn(lesson, built)
        self.assertEqual(L["tools"]["b:study:saAroundH"][0], "near")
        self.assertEqual(L["terms"]["buffer"][0], "near")
        self.assertIn("walk", L["layers"], "the 400 m rings' help button is 'walk', not the layer key 'rings'")
        for l in built.values():   # a lesson's own tools point back to a lesson (its own, or an earlier one that names the tool first)
            for t in l["tools"]:
                self.assertIn(t, L["tools"])

    def test_the_map_and_the_glossary_use_the_link_map(self):
        app = (SITE / "js" / "app.js").read_text(encoding="utf-8")
        v = re.findall(r"addJs\('js/learn_links\.js\?v=(\d+)'\)", app)
        self.assertEqual(len(v), 1, "the map asks for the link map once, with a version")
        self.assertIn(f"learn_links.js?v={v[0]}", (SITE / "js" / "core" / "glossary.js").read_text(encoding="utf-8"), "the glossary asks for the same version")
        self.assertIn('id="helpLearn"', (SITE / "index.html").read_text(encoding="utf-8"))
        self.assertIn("learnLinks().then((L) => {", (SITE / "js" / "maptools.js").read_text(encoding="utf-8"))
        g = (SITE / "js" / "core" / "glossary.js").read_text(encoding="utf-8")
        self.assertIn("lesson: lessonOf(id)", g)
        self.assertIn("s.onload = s.onerror = () => ok()", g, "a pop-up opens without the lesson link when the file does not come")
        index = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("learn_links.js", index, "the link map is never part of the map's first load")

    def test_the_3d_view_links_a_layers_help_to_its_lesson(self):
        three = (SITE / "3d.html").read_text(encoding="utf-8")
        self.assertIn('id="helpLearn"', three)
        self.assertNotIn("learn_links.js", three, "never part of the 3D view's first load")
        js = (SITE / "js" / "twin3d.js").read_text(encoding="utf-8")
        app = (SITE / "js" / "app.js").read_text(encoding="utf-8")
        v = re.search(r"learn_links\.js\?v=(\d+)", app).group(1)
        self.assertIn(f"addJs('js/learn_links.js?v={v}')", js, "the 2D map and the 3D view load the same version")
        links = learn.links(REG)
        helps3d = set(re.findall(r'data-help="([a-z0-9_]+)"', three))
        self.assertIn("places3d", links["layers"], "the 3D view's tourism places have their own help key")
        self.assertTrue({k for k in links["layers"] if k in helps3d} >= {"barrios", "flood", "places3d"})

    def test_the_section_is_called_aprende(self):
        import glob
        for f in glob.glob(str(ROOT / "i18n_src" / "es" / "*.json")):
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            if "Learn" in d:
                self.assertEqual(d["Learn"], "Aprende", f"{Path(f).name}: the project lead 2026-11-16")


class Page(unittest.TestCase):
    def test_every_lesson_has_its_parts(self):
        for l in written()["lessons"]:
            m = re.search(rf'<section class="block lesson" id="lesson-{l["id"]}".*?</section>', PAGE, re.S)
            self.assertTrue(m, l["id"])
            sec = m.group(0)
            self.assertIn("<h3>Try it on the Workflows page</h3>" if l["id"] == "workflow" else "<h3>Try it on the map</h3>", sec)
            self.assertTrue(l.get("do"), l["id"])
            if l.get("do"):   # a lesson the visitor does (decision 137): guess, change the figure, the idea, a challenge, the map, practice
                cap = l["id"].capitalize()
                self.assertIn(f'data-do="{l["id"]}"', sec)
                for h in ("Guess first", "The idea", "Challenge"):
                    self.assertIn(f"<h3>{h}</h3>", sec)
                for part in ("Guess", "Fig", "Goal", "Back"):
                    self.assertRegex(sec, rf'<div class="[^"]*ln-do" id="ln{cap}{part}" data-t="skip"></div>', "drawn by the lesson's script: no figure or answer is typed into the page")
                self.assertGreaterEqual(sec.count('<div class="ln-part" hidden>'), 4, "the parts the script draws stay out of sight until it has drawn them")
                self.assertRegex(sec, rf'<div class="ln-do" id="ln{cap}Check">\s*<details class="ln-check">', "the two questions are on the page until the lesson's own replace them, and print with their answers")
                self.assertIn("<b>Watch out.</b>", sec)
                self.assertIn("<b>Go further.</b>", sec)
        self.assertNotIn("In the observatory", PAGE, "every lesson is one the visitor does")

    def test_the_page_is_marked_as_decision_106_asks(self):
        self.assertIn('<meta name="robots" content="noindex, nofollow">', PAGE)
        self.assertIn("<b>In review.</b>", PAGE)
        self.assertIn("Draft prepared with the help of Claude (artificial intelligence).", PAGE)
        js = (SITE / "js" / "learn_page.js").read_text(encoding="utf-8")
        # what the page keeps (decision 137, choice b): the ids of the lessons the visitor marked as done, under one name, in this browser. Nothing else.
        self.assertEqual(js.count("localStorage"), 1, "one place reads the browser's store")
        self.assertIn("const store = (() => { try { return window.localStorage; } catch (e) { return null; } })();", js, "a browser that keeps nothing must not stop the page")
        self.assertIn("const KEY = 'twin.learn'", js)
        self.assertEqual(re.findall(r"\bstore\.(\w+)\(([^,)]*)", js), [("getItem", "KEY"), ("setItem", "KEY"), ("removeItem", "KEY")], "one name, read once, written or removed in one place")
        self.assertIn("store.setItem(KEY, path.filter(l => done.has(l.id)).map(l => l.id).join(','))", js, "what is kept: the ids of lessons, with no date, score or answer")
        self.assertIn(".filter(id => path.some(l => l.id === id))", js, "what is read back is kept only when it is a lesson's id")
        for word in ("sessionStorage", "indexedDB", "document.cookie"):
            self.assertNotIn(word, js)
        self.assertNotIn("fetchJson", js, "the page script reads no file")
        for word in (" fetch(", "sendBeacon", "XMLHttpRequest", "method:", "cookie"):
            self.assertNotIn(word, js)
        for f in ["learn_kit.js"] + [f"learn_do_{l['id']}.js" for l in REG["lessons"] if l.get("do")]:   # the lessons the visitor does (decision 137, step 1): nothing stored, nothing read, nothing sent
            js = (SITE / "js" / f).read_text(encoding="utf-8")
            if f == "learn_do_between.js":   # lesson B5 reads one published file, the layer's own (docs/learn.md): it sends nothing and keeps nothing
                self.assertEqual(re.findall(r"fetchJson\(([^)]*)\)", js), ["'data/rain_gauges.geojson'"])
                js = js.replace("fetchJson('data/rain_gauges.geojson')", "")
            for word in ("localStorage", "sessionStorage", "indexedDB", "fetch(", "fetchJson", "sendBeacon", "XMLHttpRequest", "cookie", "WebSocket"):
                self.assertNotIn(word, js, f)

    def test_every_page_has_the_learn_link_and_its_icon(self):
        pages = sorted(SITE.glob("*.html"))
        self.assertGreaterEqual(len(pages), 22)
        for p in pages:
            html = p.read_text(encoding="utf-8")
            nav = re.search(r'<nav class="views"[^>]*>(.*?)</nav>', html, re.S)
            self.assertTrue(nav, p.name)
            links = re.findall(r'<a class="btn" href="learn\.html"[^>]*>', nav.group(1))
            self.assertEqual(len(links), 1, f"{p.name}: one Learn link in the top bar")
            self.assertEqual("aria-current" in links[0], p.name == "learn.html", p.name)
            self.assertLess(nav.group(1).index('href="dictionary.html"'), nav.group(1).index('href="learn.html"'), f"{p.name}: Learn comes last")
            for names in re.findall(r"icon_names=([a-z0-9_,]+)", html):
                self.assertIn("school", names.split(","), f"{p.name}: the icon font holds the Learn icon")

    def test_the_generators_write_the_learn_link(self):
        gens = sorted((ROOT / "docs" / "analysis").glob("*/make_page.py"))
        made = [g for g in gens if 'href="dictionary.html"' in g.read_text(encoding="utf-8")]
        self.assertGreaterEqual(len(made), 11)
        for g in made:
            src = g.read_text(encoding="utf-8")
            self.assertEqual(src.count('<a class="btn" href="learn.html"'), 1, f"{g.parent.name}: a page made again keeps the Learn link")
            self.assertIn("school", src, g.parent.name)


class SixLessons(unittest.TestCase):
    """The six lessons added in step 6 of decision 137: their values and answers worked out again in Python from the published files, without the map's code."""

    @classmethod
    def setUpClass(cls):
        hs = learn.load_json(SITE / "data" / "housing_series.json")
        cls.hs, cls.names = hs, [n for n in hs["geo"]["names"]][:78]
        cls.V = {v["key"]: v["years"]["2024"] for v in hs["vars"] if "2024" in v["years"]}

    def test_the_boxes_hold_about_a_third_each_way_and_their_counts_add_up(self):
        D = done("pair")
        a, b = self.V["median_gross_rent"][:78], self.V["vacancy_pct"][:78]
        self.assertEqual([D["a"], D["b"]], [a, b])
        box = [sum(v > x for x in D["lim"]["b"]) * 3 + sum(u > x for x in D["lim"]["a"]) for u, v in zip(a, b)]
        self.assertEqual(box, D["box"])
        self.assertEqual([box.count(k) for k in range(9)], D["n"])
        self.assertEqual(sum(D["n"]), 78)
        for k in range(3):
            self.assertTrue(24 <= sum(D["n"][k::3]) <= 28 and 24 <= sum(D["n"][3 * k:3 * k + 3]) <= 28, "about a third in each group of each dataset")
        self.assertEqual(D["back"]["answer"], box.count(8))
        self.assertEqual(D["guess"]["answer"], round(78 / 9))
        n, ma, mb = 78, sum(a) / 78, sum(b) / 78
        r = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
        self.assertEqual(round(r, 2), D["r"])
        self.assertEqual(D["practice"]["dots"]["answer"], "down" if r < 0 else "up")

    def test_the_line_of_ground_is_the_one_the_elevation_files_gave(self):
        import learn_profile
        p = learn.load_json(ROOT / "learn_src" / "profile.json")
        self.assertEqual(learn_profile.problems(p), [])
        D = done("relief")
        self.assertEqual(D["z"], p["z"])
        self.assertTrue(1250 < max(D["z"]) < 1345, "under Cerro de Punta, 1,338 m, and near it: the points are 250 m apart")
        self.assertEqual(D["guess"]["answer"], round(max(p["z"]) / 1000 / ((len(p["z"]) - 1) * .25) * 60, 1))
        self.assertIn(p["source_id"], learn.load_json(ROOT / "dictionary_src" / "sources.json"))
        for i in D["goals"]["hot"]:
            self.assertGreaterEqual(round(D["t"][i] - D["cool"], 1), D["goals"]["hotter"])
        self.assertNotIn("barrio", json.dumps(D))

    def test_the_conditions_are_counted_again(self):
        D = done("conditions")
        for d, k in enumerate(D["keys"]):
            self.assertEqual(D["vals"][d], self.V[k][:78]); self.assertEqual(D["pr"][d], self.V[k][78])
        self.assertEqual(D["back"]["answer"], sum(all(D["vals"][d][i] > D["pr"][d] for d in range(3)) for i in range(78)))
        self.assertEqual(D["guess"]["answer"], sum(all(D["vals"][d][i] > D["lim"][d][1] for d in range(3)) for i in range(78)))
        i = D["practice"]["dark"]["i"]
        for d in (0, 1):
            self.assertGreaterEqual(sum(v < D["vals"][d][i] for v in D["vals"][d]), 62, "the darkest fifth")

    def test_a_region_is_its_empty_homes_over_all_its_homes(self):
        D = done("regions"); u, t = self.V["vacant_units"], self.V["housing_units"]
        regs = learn.load_json(SITE / "data" / "geo" / "regions.json")["regions"]
        self.assertEqual(len(D["regs"]), len(regs))
        for g, r in zip(D["regs"], regs):
            ids = [self.names.index(n) for n in r["names"]]
            self.assertEqual(g["v"], round(100 * sum(u[i] for i in ids) / sum(t[i] for i in ids), 2), r["id"])
        tour = [g for g in D["regs"] if g["kind"] == "tourism"]
        self.assertEqual(sum(len(g["ids"]) for g in tour), 78, "each municipio is in one tourism region")
        self.assertEqual(D["back"]["answer"], max(tour, key=lambda g: g["v"])["name"]["en"])
        both = {(k, i) for k, g in enumerate(D["regs"]) for i in g["ids"]}
        low = [[k, i] for k, i in sorted(both) if D["regs"][k]["v"] < D["rate"][i] < D["pr"]]
        high = [[k, i] for k, i in sorted(both) if D["pr"] < D["rate"][i] < D["regs"][k]["v"]]
        self.assertEqual([low, high], [sorted(D["goals"]["low"]), sorted(D["goals"]["high"])])
        e = D["practice"]["pool"]
        self.assertEqual(e["answer"], round(100 * sum(e["empty"]) / sum(e["homes"]), 1))
        ds = learn.load_json(SITE / "data" / "geo" / "districts.json")["districts"]
        for kind in ("senate", "house"):
            self.assertEqual(D["practice"]["kinds"]["answer"][kind], "split" if any(w < 1 for d in ds if d["kind"] == kind for w in d["w"]) else "whole")

    def test_the_average_of_five_years_and_the_last_year_both_have(self):
        D = done("years"); es = learn.load_json(SITE / "data" / "economy_series.json")
        v = next(x for x in es["vars"] if x["key"] == "qcew_jobs")["years"]; ys = sorted(map(int, v))
        self.assertEqual(D["years"], ys)
        for i in range(79):
            self.assertEqual(D["jobs"][i], [v[str(y)][i] for y in ys])
        pr = D["jobs"][78]; k = ys.index(D["guess"]["year"]); m = lambda j: sum(pr[j - 4:j + 1]) / 5
        self.assertEqual(round(100 * (pr[k] / pr[k - 1] - 1), 1), D["guess"]["fell"])
        self.assertEqual(round(100 * (m(k) / m(k - 1) - 1), 1), D["guess"]["answer"])
        pov = {int(y) for x in self.hs["vars"] if x["key"] == "poverty_pct" for y in x["years"]}
        self.assertEqual(D["back"]["answer"], max(pov & set(ys)))
        a, b = D["practice"]["apart"]["of"], D["practice"]["apart"]["answer"]
        self.assertEqual(int(a[:4]) - 1, int(b[-4:]), "the newest window that shares no year ends the year before the other starts")

    def test_the_licenses_are_the_list_of_sources_own(self):
        D = done("source"); S = learn.load_json(ROOT / "dictionary_src" / "sources.json")
        self.assertEqual({s["key"]: s["licence"] for s in D["sets"]}, {k: S[i]["licence"] for k, i in REG["figures"]["more"]["source"]["sets"]})
        self.assertEqual([s["key"] for s in D["sets"] if not s["free"]], [D["asks"]])
        self.assertEqual(S["osm"]["licence_class"], "open-with-conditions")
        pov = next(x for x in self.hs["vars"] if x["key"] == "poverty_pct")["years"]
        self.assertEqual([D["guess"]["a"]["v"], D["guess"]["b"]["v"]], [round(pov[min(pov)][78], 1), round(pov[max(pov)][78], 1)])
        dic = {e["id"]: e for e in learn.load_json(SITE / "data" / "dictionary.json")["entries"]}
        self.assertIn("acs5", dic["housing.poverty_pct"]["sources"], "the page the lesson opens gives this source")

    def test_no_held_dataset_is_used(self):
        held = json.dumps(learn.load_json(ROOT / "i18n_src" / "held_for_review.json"))
        for k in ("median_gross_rent", "vacancy_pct", "poverty_pct", "median_age", "qcew_jobs"):
            self.assertNotIn(f'"{k}"', held)


if __name__ == "__main__":
    unittest.main()
