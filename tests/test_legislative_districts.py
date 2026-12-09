"""Tests for legislative_districts.py (the 40 representative and 8 senatorial districts, their legislators, municipios, barrios and residents; decision 127;
docs/legislative-districts.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import legislative_districts as M  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "site" / "data" / "legislative_districts.geojson"

CARD = ('<a class="card" href="https://www.camara.pr.gov/team/{slug}/"><h2>{name}</h2><p>Partido: Uno</p><p>Distrito:</p><p>{where}</p>'
        '<p>{email}</p><p>(787) 721-6040</p></a>')


def card(slug, name, where, email="pepe@camara.pr.gov"):
    return CARD.format(slug=slug, name=name, where=where, email=email)


class House(unittest.TestCase):
    def test_a_district_member_and_an_at_large_member(self):
        page = "<html>" + card("pepe", "Pepe P&eacute;rez", "12 – Vega Baja, Morovis") + card("ana", "Ana Ruiz", "Por Acumulación", "ana@camara.pr.gov") + "</html>"
        h = M.house_members(page)
        self.assertEqual([(x["d"], x["name"]) for x in h], [(12, "Pepe Pérez"), (None, "Ana Ruiz")])
        self.assertEqual(h[0]["tel"], "787-721-6040")
        self.assertEqual(h[0]["listed"], "Vega Baja, Morovis")
        self.assertEqual(h[0]["url"], "https://www.camara.pr.gov/team/pepe/")

    def test_party_is_never_kept(self):
        h = M.house_members(card("pepe", "Pepe", "3 – San Juan"))
        self.assertFalse(any("Uno" in str(v) for v in h[0].values()), "the party on the card is not read")

    def test_an_e_mail_off_the_chamber_domain_is_dropped(self):
        h = M.house_members(card("pepe", "Pepe", "3 – San Juan", "pepe@camara.pr.gv"))
        self.assertIsNone(h[0]["email"])

    def test_a_card_without_a_district_is_skipped(self):
        self.assertEqual(M.house_members(card("x", "Staff", "Oficina de prensa")), [])


class Senate(unittest.TestCase):
    def test_district_and_at_large(self):
        self.assertEqual(M.senate_district(["Inicio", "Senador del Distrito de Mayagüez-Aguadilla"]), 4)
        self.assertEqual(M.senate_district(["Senadora del Distrito de Humacao"]), 7)
        self.assertIsNone(M.senate_district(["Senador por Acumulación"]))
        self.assertEqual(M.senate_district(["Biografía"]), "?")

    def test_the_names_of_the_eight_districts(self):
        self.assertEqual(M.SENATE, {1: "San Juan", 2: "Bayamón", 3: "Arecibo", 4: "Mayagüez-Aguadilla", 5: "Ponce", 6: "Guayama", 7: "Humacao", 8: "Carolina"})


class Place(unittest.TestCase):
    SQ = {1: {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]]]},
          2: {"type": "Polygon", "coordinates": [[[1, 0], [2, 0], [2, 1], [1, 1], [1, 0]]]}}

    def test_inside_and_just_off_the_edge(self):
        blocks = [["a", 10, 4, 0, 0.5, 0.5], ["b", 5, 2, 0, 1.5, 0.5], ["c", 3, 1, 0, 2.001, 0.5], ["d", 0, 0, 0, -0.001, 0.5]]
        out, loose = M.place(blocks, self.SQ)
        self.assertEqual(out, [1, 2, 2, 1])
        self.assertEqual(loose, 1, "only a block with residents that falls in no district is counted")


@unittest.skipUnless(OUT.exists(), "legislative_districts.geojson is not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(OUT.read_text(encoding="utf-8"))

    def test_forty_districts_nest_five_in_each_of_eight(self):
        F = self.d["features"]
        self.assertEqual(sorted(f["properties"]["n"] for f in F), list(range(1, 41)))
        for f in F:
            p = f["properties"]
            self.assertEqual(p["s"], (p["n"] + 4) // 5, p["n"])
        self.assertEqual([s["house"] for s in self.d["senate"]], [list(range(5 * k + 1, 5 * k + 6)) for k in range(8)])

    def test_residents_add_up(self):
        F = self.d["features"]
        total = sum(f["properties"]["p"] for f in F)
        self.assertEqual(total, self.d["notes"]["residents"])
        self.assertEqual(sum(s["p"] for s in self.d["senate"]), total)
        for n, x in self.d["districts"].items():
            p = next(f["properties"]["p"] for f in F if f["properties"]["n"] == int(n))
            self.assertEqual(sum(m[2] for m in x["m"]), p, n)
            self.assertEqual(sum(b[2] for b in x["b"]), p, n)

    def test_members_have_no_party_and_only_official_e_mails(self):
        for m in self.d["members"]:
            self.assertEqual(set(m) - {"c", "d", "name", "email", "tel", "url"}, set(), m["name"])
            if m["email"]:
                self.assertTrue(m["email"].endswith("@camara.pr.gov" if m["c"] == "h" else "@senado.pr.gov"), m["name"])
        for c, top in (("h", 40), ("s", 8)):
            ds = [m["d"] for m in self.d["members"] if m["c"] == c and m["d"] is not None]
            self.assertTrue(all(1 <= x <= top for x in ds), c)


if __name__ == "__main__":
    unittest.main()
