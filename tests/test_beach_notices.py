"""Beach notices (beach_notices.py): the published copy of DRNA's notices and the rules of the build."""
import json
import unittest
from pathlib import Path

import beach_notices as B

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "beach_notices.json"
POINTS = {"RW-20A": {"municipio": "San Juan", "geoid": "72127", "wqp": "PR_BEACH_WQX-RW-20A"},
          "RW-30": {"municipio": "Yabucoa", "geoid": "72151", "wqp": "PR_BEACH_WQX-RW-30"}}


def page(rows, when="21 Dic 2026", words="14 y 15</strong> <strong>de diciembre de 2026,", tables=1):
    table = "<table><tbody><tr><td><strong>Estación</strong></td><td><strong>Nombre de la Playa</strong></td><td><strong>Municipio</strong></td></tr>" \
        + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>"
    return (f'<article><h2><span itemprop="dateCreated" class="date entry_date updated">{when}<meta/></span> Notificación</h2>'
            f"<p>A base de los resultados de los muestreos del <strong>{words}</strong> realizados en las playas, la(s) siguiente(s) playa(s) "
            "<strong>no son </strong>aptas para bañistas por exceder el “Beach Action Value” (BAV) para el parámetro de Enterococos (70 colonias/100 mL):</p>"
            + table * tables + "</article>")


class Rules(unittest.TestCase):
    def test_a_notice_is_read_as_written(self):
        n = B.notice(277, "u", page([("RW-20A", "Balneario El Escambrón", "San Juan")]), POINTS)
        self.assertEqual((n["posted"], n["sampled"], n["sampled_words"]), ("2026-12-21", ["2026-12-14", "2026-12-15"], "14 y 15 de diciembre de 2026"))
        self.assertEqual(n["beaches"], [{"station": "RW-20A", "name": "Balneario El Escambrón", "municipio": "San Juan", "geoid": "72127", "wqp": "PR_BEACH_WQX-RW-20A"}])

    def test_the_days_sampled(self):
        self.assertEqual(B.sampled("los muestreos del 7 de diciembre de 2026, realizados en")[1], ["2026-12-07"])
        self.assertEqual(B.sampled("los muestreos del 30 de noviembre y 1 de diciembre de 2026, realizados en")[1], ["2026-11-30", "2026-12-01"])

    def test_days_that_cannot_be_read_are_not_guessed(self):
        for words in ("14 al 16 de diciembre de 2026", "la semana pasada", "31 de febrero de 2026", "14 y 15 de diciembre"):
            got = B.sampled(f"los muestreos del {words}, realizados en")
            self.assertEqual(got, (words, None), words)
        self.assertEqual(B.sampled("no dice nada"), (None, None))

    def test_a_row_that_does_not_match_its_sampling_point_is_kept_and_not_placed(self):
        n = B.notice(271, "u", page([("RW-30", "Playa Cabullón", "Ponce"), ("RW-99", "Otra", "Ponce")]), POINTS)
        self.assertEqual([(b["name"], b["municipio"], b["differs"], b["geoid"], b["wqp"]) for b in n["beaches"]],
                         [("Playa Cabullón", "Ponce", "municipio", None, None), ("Otra", "Ponce", "station", None, None)])

    def test_the_build_stops_on_a_notice_it_cannot_read(self):
        ok = [("RW-20A", "X", "San Juan")]
        for bad in (page(ok, tables=0), page(ok, tables=2), page([]), page([("Escambrón", "X", "San Juan")]), page([("RW-20A", "X")]),
                    page(ok, when="hoy"), page(ok).replace("no son", "son"), page(ok).replace("70 colonias", "104 colonias")):
            with self.assertRaises(SystemExit):
                B.notice(1, "u", bad, POINTS)

    def test_too_few_notices_stop_the_build(self):
        with self.assertRaises(SystemExit):
            B.compute([(1, "u")], {1: page([("RW-20A", "X", "San Juan")])}, POINTS)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads(FILE.read_text(encoding="utf-8"))
        cls.P = B.points()

    def test_newest_first_and_as_of_is_the_newest(self):
        N = self.D["notices"]
        self.assertGreaterEqual(len(N), B.FLOOR)
        self.assertEqual([n["posted"] for n in N], sorted((n["posted"] for n in N), reverse=True))
        self.assertEqual(self.D["as_of"], N[0]["posted"])
        self.assertEqual(self.D["action_value"], 70)
        self.assertLessEqual(self.D["as_of"], self.D["built"])

    def test_every_notice_names_a_beach_and_links_to_drna(self):
        for n in self.D["notices"]:
            self.assertTrue(n["beaches"], n["id"])
            self.assertTrue(n["url"].startswith("https://www.drna.pr.gov/") and n["url"].rstrip("/").endswith(str(n["id"])), n["url"])
            for d in n["sampled"] or []:
                self.assertLess(d, n["posted"], f"notice {n['id']}: a sample is dated before the notice")

    def test_a_placed_row_is_the_sampling_point_of_its_code_and_a_row_that_differs_is_not_placed(self):
        for n in self.D["notices"]:
            for b in n["beaches"]:
                if "differs" in b:
                    self.assertIsNone(b["geoid"])
                    self.assertIsNone(b["wqp"])
                else:
                    p = self.P[b["station"]]
                    self.assertEqual((b["geoid"], b["wqp"]), (p["geoid"], p["wqp"]))
                    self.assertEqual(B.fold(b["municipio"]), B.fold(p["municipio"]))
        self.assertEqual(self.D["notes"]["differs"], [{"notice": n["id"], "station": b["station"], "name": b["name"], "municipio": b["municipio"], "differs": b["differs"]}
                                                      for n in self.D["notices"] for b in n["beaches"] if "differs" in b])

    def test_the_file_says_what_it_is_not(self):
        note = self.D["notes"]["note"]
        self.assertIn("is not shown to be safe", note)
        self.assertIn("a week with no notice is not a week with no beach above the value", note)
        text = json.dumps(self.D)
        for word in ('"safe":', '"status"', '"open"', '"closed"'):
            self.assertNotIn(word, text)

    @unittest.skipUnless((B.CACHE / "list.html").exists(), "DRNA's pages are not in the cache")
    def test_the_file_is_what_the_cache_gives(self):
        self.assertTrue(B.build(check=True))


if __name__ == "__main__":
    unittest.main()
