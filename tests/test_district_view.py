"""Public money by legislative district (spending_district.json, district_view.py, HANDOFF decision 127, step 4): every dollar placed in a municipio is in
exactly one representative district and one senatorial district, a whole municipio gives its district all its money, the exact part never exceeds the
total, and the legislators repeat the districts layer (no party)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import district_view as V  # noqa: E402

D = ROOT / "site" / "data"
OUT = D / "spending_district.json"


@unittest.skipUnless(OUT.exists(), "spending_district.json is not built")
class Published(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(OUT.read_text(encoding="utf-8"))
        self.sm = json.loads((D / "spending_municipio.json").read_text(encoding="utf-8"))
        self.ld = json.loads((D / "legislative_districts.geojson").read_text(encoding="utf-8"))

    def test_counts_and_measures(self):
        self.assertEqual([h["n"] for h in self.d["house"]], list(range(1, 41)))
        self.assertEqual([s["n"] for s in self.d["senate"]], list(range(1, 9)))
        self.assertEqual(self.d["measures"], ["plan", "cdbgdr", "fema", "fed"])
        self.assertEqual(sum(h["pop"] for h in self.d["house"]), self.d["residents"])

    def test_every_dollar_once(self):
        island = [sum(V.amounts(m)[i] for m in self.sm["municipios"]) for i in range(4)]
        self.assertEqual(self.d["island"], island)
        for i in range(4):
            self.assertLessEqual(abs(sum(h["v"][i] for h in self.d["house"]) - island[i]), 40)
            self.assertLessEqual(abs(sum(s["v"][i] for s in self.d["senate"]) - island[i]), 8)

    def test_whole_municipios_are_exact(self):
        money = {str(m["id"]): V.amounts(m) for m in self.sm["municipios"]}
        for h in self.d["house"]:
            for i in range(4):
                self.assertLessEqual(h["exact"][i], h["v"][i] + 1)
            for g, _name, share, _p, part in h["m"]:
                if share == 100:
                    self.assertEqual(part, money[g])
        aib = next(h for h in self.d["house"] if any(m[1] == "Aibonito" for m in h["m"]))   # Aibonito is wholly inside one district
        self.assertEqual(next(m for m in aib["m"] if m[1] == "Aibonito")[2], 100.0)

    def test_legislators_repeat_the_layer_without_party(self):
        mem = self.ld["members"]
        for h in self.d["house"]:
            self.assertEqual(h["who"], [[x["name"], x["url"], x.get("email")] for x in mem if x["c"] == "h" and x["d"] == h["n"]])
        self.assertNotIn("party", OUT.read_text(encoding="utf-8").lower())
        for s in self.d["senate"]:
            for w in s["who"]:
                self.assertTrue(w[2] is None or w[2].endswith("@senado.pr.gov"), w[2])

    def test_place_hints(self):
        """Each representative district has a short hint of where it is, for menus, and its places in full, for notes (a number alone says nothing)."""
        ds = {d["id"]: d for d in json.loads((D / "geo" / "districts.json").read_text(encoding="utf-8"))["districts"]}
        house = [d for d in ds.values() if d["kind"] == "house"]
        for lang in ("es", "en"):
            self.assertEqual(len({d["place"][lang] for d in house}), 40)
        self.assertEqual(ds["rd-1"]["place"], {"es": "San Juan (Santurce)", "en": "San Juan (Santurce)"})
        self.assertEqual(ds["rd-27"]["place"]["es"], "Coamo, Aibonito y 2 más")
        self.assertEqual(ds["rd-29"]["where"]["es"], "Cayey y Cidra")
        self.assertEqual(ds["rd-32"]["place"], {"es": "Caguas (pueblo)", "en": "Caguas (town center)"})
        self.assertTrue(ds["rd-1"]["where"]["es"].startswith("San Juan: Santurce, "))
        self.assertNotIn("place", ds["sd-1"])
        for d in house:   # the menu of the side panel shows the whole label, and "y 1 más" never stands for a name
            for lang, word in (("es", "Distrito"), ("en", "District")):
                self.assertLessEqual(len(f"{word} {d['n']} · {d['place'][lang]}"), V.ROOM, d["id"])
                self.assertNotRegex(d["place"][lang], r"1 (más|more)$")
        self.assertEqual(V.listed(["Isabela"], "es"), "Isabela")
        self.assertEqual(V.listed(["Moca", "Isabela"], "es"), "Moca e Isabela")
        self.assertEqual(V.listed(["Moca", "Hatillo"], "es"), "Moca y Hatillo")
        self.assertEqual(V.listed(["a", "b", "c"], "en"), "a, b and c")

    def test_the_file_is_current(self):
        self.assertTrue(V.build(check=True))
        self.assertTrue(V.weights(check=True))   # geo/districts.json, the weights of the district profile


if __name__ == "__main__":
    unittest.main()
