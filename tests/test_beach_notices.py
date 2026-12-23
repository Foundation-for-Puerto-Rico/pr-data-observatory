"""Beach notices (beach_notices.py): the published copy of DRNA's notices and the rules of the build."""
import json
import unittest
from pathlib import Path

import beach_notices as B

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "beach_notices.json"
HIST = ROOT / "site" / "data" / "beach_notices_history.json"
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
        self.assertEqual(n["finding"], "not_suitable")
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
            B.compute([("n-1", "u")], {"n-1": page([("RW-20A", "X", "San Juan")])}, POINTS)

    def test_a_station_code_in_another_spelling_is_the_same_code(self):
        n = B.notice(1, "u", page([("Rw-30", "Playa Guayanés", "Yabucoa"), ("RW20A", "Balneario El Escambrón", "San Juan")]), POINTS)
        self.assertEqual([(b["station"], b["wqp"]) for b in n["beaches"]], [("RW-30", "PR_BEACH_WQX-RW-30"), ("RW-20A", "PR_BEACH_WQX-RW-20A")])
        with self.assertRaises(SystemExit):
            B.notice(1, "u", page([("RWW-28", "X", "San Juan")]), POINTS)

    def test_a_notice_that_every_beach_was_suitable_names_no_beach(self):
        clear = ('<article><h2><span itemprop="dateCreated" class="date entry_date updated">19 Ago 2026<meta/></span> Notificación</h2><p>A base de los resultados de los '
                 "muestreos del 17 de agosto de 2026, las playas que son parte del Programa de Playas se encuentran aptas para bañistas.</p></article>")
        n = B.notice(265, "u", clear, POINTS)
        self.assertEqual((n["finding"], n["beaches"], n["posted"], n["sampled"]), ("all_suitable", [], "2026-08-19", ["2026-08-17"]))
        for bad in (clear.replace("</p>", "</p><table></table>"), clear.replace("se encuentran aptas", "no son aptas")):   # a table, or the other wording: not this kind
            with self.assertRaises(SystemExit):
                B.notice(265, "u", bad, POINTS)

    def test_an_old_notice_that_cannot_be_read_is_listed_and_not_counted_and_a_new_one_stops_the_build(self):
        ok, bad = page([("RW-20A", "X", "San Juan")]), page([("Escambrón", "X", "San Juan")])
        listing = [(f"n-{k}", f"https://x/n-{k}/") for k in range(B.NEWEST + 2, 0, -1)]
        pages = {slug: ok for slug, _ in listing}
        pages[listing[-1][0]] = bad
        newest, history = B.compute(listing, pages, POINTS)
        self.assertEqual((len(newest["notices"]), len(history["notices"])), (B.NEWEST, B.NEWEST + 1))
        self.assertEqual([u["url"] for u in history["notes"]["unread"]], [listing[-1][1]])
        self.assertEqual(history["notes"]["by_point"], [{"wqp": "PR_BEACH_WQX-RW-20A", "notices": B.NEWEST + 1, "first": "2026-12-21", "last": "2026-12-21"}])
        self.assertEqual(history["notes"]["by_year"], [{"year": 2026, "notices": B.NEWEST + 1, "naming_no_beach": 0, "beaches_named": B.NEWEST + 1}])
        pages[listing[-1][0]], pages[listing[0][0]] = ok, bad
        with self.assertRaises(SystemExit):
            B.compute(listing, pages, POINTS)

    def test_the_list_gives_each_notice_once_and_not_its_feed(self):
        base = "https://www.drna.pr.gov/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/"
        html = f'<a href="{base}notificacion-monitoria-de-playas-277/">a</a><a href="{base}notificacion-monitoria-de-playas-277/">b</a><a href="{base}feed/">f</a><a href="{base}notificaciojn-monitoria-de-playas/">c</a>'
        self.assertEqual([s for s, _ in B.links(html)], ["notificacion-monitoria-de-playas-277", "notificaciojn-monitoria-de-playas"])
        self.assertEqual((B.number_of("notificacion-monitoria-de-playas-277"), B.number_of("notificaciojn-monitoria-de-playas")), (277, None))


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads(FILE.read_text(encoding="utf-8"))
        cls.H = json.loads(HIST.read_text(encoding="utf-8"))
        cls.P = B.points()

    def test_newest_first_and_as_of_is_the_newest(self):
        N = self.D["notices"]
        self.assertGreaterEqual(len(N), B.FLOOR)
        self.assertEqual([n["posted"] for n in N], sorted((n["posted"] for n in N), reverse=True))
        self.assertEqual(self.D["as_of"], N[0]["posted"])
        self.assertEqual(self.D["action_value"], 70)
        self.assertLessEqual(self.D["as_of"], self.D["built"])

    def test_every_notice_names_a_beach_or_says_all_were_suitable_and_links_to_drna(self):
        for n in self.D["notices"] + self.H["notices"]:
            self.assertEqual(bool(n["beaches"]), n["finding"] == "not_suitable", n["id"])
            self.assertIn(n["finding"], ("not_suitable", "all_suitable"))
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
        self.assertIn("it says nothing about later days", note)
        self.assertIn("week with no notice is not a week with no beach above the value", note)
        text = json.dumps(self.D)
        for word in ('"safe":', '"status"', '"open"', '"closed"'):
            self.assertNotIn(word, text)

    def test_the_history_holds_the_newest_file_and_its_counts_add_up_from_its_notices(self):
        H, n = self.H["notices"], self.H["notes"]
        self.assertEqual(H[:len(self.D["notices"])], self.D["notices"])
        self.assertEqual([x["posted"] for x in H], sorted((x["posted"] for x in H), reverse=True))
        self.assertEqual(len({x["url"] for x in H}), len(H))
        self.assertEqual(sum(y["notices"] for y in n["by_year"]), len(H))
        self.assertEqual(sum(y["naming_no_beach"] for y in n["by_year"]), sum(x["finding"] == "all_suitable" for x in H))
        self.assertEqual(sum(y["beaches_named"] for y in n["by_year"]), sum(len(x["beaches"]) for x in H))
        for t in n["by_point"]:
            named = [x["posted"] for x in H if any(b["wqp"] == t["wqp"] for b in x["beaches"])]
            self.assertEqual((t["notices"], t["first"], t["last"]), (len(named), min(named), max(named)), t["wqp"])
            self.assertIn(t["wqp"].split("-", 1)[1], self.P)
        self.assertFalse({u["url"] for u in n["unread"]} & {x["url"] for x in H})
        self.assertIn("in no count", n["history_note"])
        self.assertIn("not a finding about its water", n["history_note"])

    @unittest.skipUnless((B.CACHE / "index.json").exists(), "DRNA's pages are not in the cache")
    def test_the_file_is_what_the_cache_gives(self):
        self.assertTrue(B.build(check=True))


if __name__ == "__main__":
    unittest.main()
