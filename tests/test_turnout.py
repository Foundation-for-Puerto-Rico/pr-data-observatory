"""Tests for turnout.py (election turnout by municipio, general elections of 2016 to 2024, Comisión Estatal de Elecciones; decision 119; docs/turnout.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import turnout as M  # noqa: E402

FILE = ('<?xml version="1.0" encoding="ISO-8859-1"?><default type="default"><title><es>GOBERNADOR</es><en>GOVERNOR</en></title>'
        '<option><name><es>Candidata Uno</es></name><votes>5000</votes></option><option><name><es>Candidato Dos</es></name><votes>3000</votes></option>'
        '<table1><title><es>*OTROS VOTOS</es><en>*OTHER VOTES</en></title><row><desc><es>EN BLANCO</es><en>BLANK BALLOTS</en></desc><qty>41</qty></row>'
        '<row><desc><es>TOTAL DE PAPELETAS</es><en>TOTAL BALLOTS</en></desc><qty>8754</qty></row></table1>'
        '<table2><title><es>PARTICIPACIÓN</es><en>TURNOUT</en></title><row><desc><es>INSCRITOS EN COLEGIOS REPORTADOS</es><en>REGISTERED VOTERS IN REPORTED VOTING PLACES</en></desc><qty>12592</qty></row>'
        '<row><desc><es>TOTAL DE PAPELETAS</es><en>TOTAL BALLOTS</en></desc><qty>8754</qty></row><rowp><desc><es>PARTICIPACIÓN</es><en>TURNOUT</en></desc><qty>69.52</qty></rowp></table2>'
        '<table3><row><desc><es>TOTAL DE INSCRITOS</es><en>TOTAL ENROLLED</en></desc><qty>12592</qty></row>'
        '<row><desc><es>PARTICIPACIÓN ELECTORAL</es><en>ELECTORAL PARTICIPATION</en></desc><qty>9700</qty></row></table3></default>')


class Parse(unittest.TestCase):
    def test_the_three_figures_and_nothing_of_a_candidate(self):
        self.assertEqual(M.figures(FILE), (12592, 8754, 69.52))
        r = M.rows(FILE)
        self.assertNotIn("Candidata Uno", " ".join(r))
        self.assertFalse(any(v in ("5000", "3000") for v in r.values()), "the votes of a candidate are not among the rows read")

    def test_the_turnout_is_the_rate_not_the_count_called_electoral_participation(self):
        self.assertEqual(M.figures(FILE)[2], 69.52)   # not 9700, the count the commission labels PARTICIPACIÓN ELECTORAL

    def test_a_file_with_a_figure_missing_is_refused(self):
        with self.assertRaises(ValueError):
            M.figures(FILE.replace("INSCRITOS EN COLEGIOS REPORTADOS", "OTRA COSA"))
        with self.assertRaises(ValueError):
            M.figures("<default></default>")

    def test_the_list_of_municipio_files(self):
        x = ('<demarcationlist><listoption><value>GOBERNADOR_Adjuntas.xml</value><desc><es>Adjuntas</es><en>Adjuntas</en></desc></listoption>'
             '<listoption><value>GOBERNADOR_Anasco.xml</value><desc><es>Añasco</es><en>Añasco</en></desc></listoption></demarcationlist>')
        self.assertEqual(M.municipio_files(x), [("GOBERNADOR_Adjuntas.xml", "Adjuntas"), ("GOBERNADOR_Anasco.xml", "Añasco")])

    def test_every_election_has_an_address_with_a_certificate_and_a_page_for_people(self):
        self.assertEqual(sorted(M.EVENTS), [2016, 2020, 2024])
        for y, (base, page) in M.EVENTS.items():
            self.assertTrue(base.startswith("https://") and page.startswith("https://") and "ceepur.org" in page, y)
        self.assertEqual(sorted(M.POP), sorted(M.EVENTS))


class Assemble(unittest.TestCase):
    IDS, NAMES = ["72001", "72011", "72"], ["Adjuntas", "Añasco", "Puerto Rico"]

    def raw(self):
        return {"read": "2026-12-04",
                "years": {"2020": {"island": [3000, 1500, 50.0], "municipios": {"Adjuntas": [1000, 600, 60.0], "Añasco": [2000, 900, 45.0]}},
                          "2024": {"island": [2400, 1500, 62.5], "municipios": {"Adjuntas": [800, 600, 75.0], "Añasco": [1600, 900, 56.25]}}},
                "adults": {"2020": {"72001": 1200, "72011": 1800}, "2024": {"72001": 1200, "72011": 1800}}}

    def test_four_series_with_the_island_last(self):
        d = M.assemble(self.raw(), self.IDS, self.NAMES)
        V = {v["key"]: v["years"] for v in d["vars"]}
        self.assertEqual(list(V), ["turnout_pct", "ballots_per_adult_pct", "voters_registered", "ballots_cast"])
        self.assertEqual(V["turnout_pct"]["2024"], [75.0, 56.2, 62.5])
        self.assertEqual(V["voters_registered"]["2020"], [1000, 2000, 3000])
        self.assertEqual(V["ballots_per_adult_pct"]["2024"], [50.0, 50.0, 50.0])
        # the list shrank, the ballots did not: the turnout of registered voters rose, the ballots for each 100 adults did not
        self.assertGreater(V["turnout_pct"]["2024"][-1], V["turnout_pct"]["2020"][-1])
        self.assertEqual(V["ballots_per_adult_pct"]["2024"], V["ballots_per_adult_pct"]["2020"])
        self.assertEqual(d["notes"]["island"]["2024"]["registered_per_100_adults"], 80.0)

    def test_a_rate_that_is_not_the_commissions_stops_the_build(self):
        raw = self.raw()
        raw["years"]["2024"]["municipios"]["Adjuntas"] = [800, 600, 70.0]
        with self.assertRaises(SystemExit):
            M.assemble(raw, self.IDS, self.NAMES)

    def test_an_unknown_or_missing_municipio_stops_the_build(self):
        raw = self.raw()
        raw["years"]["2024"]["municipios"]["Atlantis"] = raw["years"]["2024"]["municipios"].pop("Añasco")
        with self.assertRaises(SystemExit):
            M.assemble(raw, self.IDS, self.NAMES)
        raw = self.raw()
        del raw["years"]["2020"]["municipios"]["Adjuntas"]
        with self.assertRaises(SystemExit):
            M.assemble(raw, self.IDS, self.NAMES)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not M.OUT.exists():
            raise unittest.SkipTest("turnout_series.json not built")
        cls.text = M.OUT.read_text(encoding="utf-8")
        cls.d = json.loads(cls.text)
        cls.V = {v["key"]: v["years"] for v in cls.d["vars"]}

    def test_shape(self):
        self.assertEqual(self.d["years"], [2016, 2020, 2024])
        self.assertEqual(len(self.d["geo"]["ids"]), 79)
        for k, ys in self.V.items():
            self.assertEqual(sorted(ys), ["2016", "2020", "2024"], k)
            for a in ys.values():
                self.assertEqual(len(a), 79, k)
                self.assertTrue(all(x is not None and x > 0 for x in a), k)

    def test_the_municipios_add_up_to_the_island_to_the_voter(self):
        for k in ("voters_registered", "ballots_cast"):
            for y, a in self.V[k].items():
                self.assertEqual(sum(a[:78]), a[78], (k, y))

    def test_turnout_is_ballots_over_registered_and_under_100(self):
        for y in self.V["turnout_pct"]:
            for t, b, r in zip(self.V["turnout_pct"][y], self.V["ballots_cast"][y], self.V["voters_registered"][y]):
                self.assertAlmostEqual(t, b / r * 100, delta=0.06)
                self.assertTrue(30 < t < 100, (y, t))

    def test_no_party_or_candidate_is_in_the_file(self):
        low = self.text.lower()
        for word in ("pnp", "ppd", "pip", "partido nuevo", "partido popular", "proyecto dignidad", "victoria ciudadana", "<votes>"):
            self.assertNotIn(word, low)
        self.assertEqual(low.count("candidate"), low.count("party or candidate") + low.count("party and candidate"), "the word candidate appears only where the file says none is published")
        self.assertEqual(self.d["notes"]["not_read"], "votes by party and candidate (decision 119)")

    def test_the_figures_the_docs_quote(self):
        i = self.d["notes"]["island"]
        self.assertEqual((i["2016"]["registered"], i["2016"]["ballots"], i["2024"]["registered"], i["2024"]["ballots"]), (2867557, 1589991, 1987317, 1283402))
        self.assertEqual((i["2016"]["turnout_pct"], i["2020"]["turnout_pct"], i["2024"]["turnout_pct"]), (55.4, 55.0, 64.6))
        self.assertEqual((i["2016"]["ballots_per_100_adults"], i["2020"]["ballots_per_100_adults"], i["2024"]["ballots_per_100_adults"]), (57.2, 47.5, 47.0))
        self.assertEqual((i["2016"]["registered_per_100_adults"], i["2024"]["registered_per_100_adults"]), (103.1, 72.7))


if __name__ == "__main__":
    unittest.main()
