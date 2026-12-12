"""The Overture places follow their licences, and a reader can follow them too (places_refresh.py, docs/overture-licences.md).

    python -m unittest tests.test_places_refresh
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import places_refresh as M  # noqa: E402

DATA = ROOT / "site" / "data"
LIC = ROOT / "site" / "licenses"


def raw(*licences):
    return {"features": [{"properties": {"sources": [{"dataset": f"d{i}", "license": lic}, {"dataset": "Overture", "license": "CDLA-Permissive-2.0"}]}}
                         for i, lic in enumerate(licences)]}


class Rules(unittest.TestCase):
    DOC = {"release": "2026-11-18.0", "accessed": "2026-12-11",
           "by_source": [["meta", "CDLA-Permissive-2.0", 1200], ["Foursquare", "Apache-2.0", 30], ["AllThePlaces", "CC0-1.0", 4]]}

    def test_a_licence_that_is_not_on_the_list_stops_the_refresh(self):
        self.assertEqual(M.licence_problems(raw("CDLA-Permissive-2.0", "Apache-2.0", "CC0-1.0")), [])
        bad = M.licence_problems(raw("CDLA-Permissive-2.0", "ODbL-1.0"))
        self.assertEqual(len(bad), 1)
        self.assertIn("ODbL-1.0", bad[0])
        self.assertEqual(len(M.licence_problems(raw(None))), 1, "a record with no licence is not published unread")

    def test_every_licence_on_the_list_has_its_text_and_its_name(self):
        self.assertEqual(set(M.LICENCES), set(M.LICENCE_NAMES))
        self.assertEqual(set(M.LICENCES), set(M.LICENCE_NAMES_ES))
        for lic in M.LICENCES:
            self.assertIn(f"{lic}.txt", M.LICENCE_TEXTS)

    def test_the_listings_by_source_are_counted_with_their_licence(self):
        rows = M.published_sources([{"source": "meta", "source_license": "CDLA-Permissive-2.0"}] * 3 + [{"source": "Foursquare", "source_license": "Apache-2.0"}])
        self.assertEqual(rows, [["meta", "CDLA-Permissive-2.0", 3], ["Foursquare", "Apache-2.0", 1]])

    def test_the_notice_says_who_what_and_how_in_both_languages(self):
        text = M.notice(self.DOC)
        en, es = text.split("=" * 70)
        for part in (en, es):
            self.assertIn("2026-11-18.0", part)
            self.assertIn("2026-12-11", part)
            self.assertIn("1,234", part, "the listings published")
            for name in ("Meta", "Foursquare", "AllThePlaces", "Apache License, Version 2.0", "Community Data License Agreement"):
                self.assertIn(name, part)
            for f in ("CDLA-Permissive-2.0.txt", "Apache-2.0.txt", "CC0-1.0.txt", "FOURSQUARE-NOTICE.txt", "data/places.json", "data/tourism_places.json"):
                self.assertIn(f, part)
            self.assertIn("Foursquare Labs, Inc.", part)
        self.assertIn("Say what you changed", en)
        self.assertIn("Indique qué cambió", es)
        self.assertIn("not legal advice", en)
        self.assertIn("No es asesoría legal", es)
        self.assertNotIn(" tú ", es)   # external Spanish uses usted

    def test_the_check_names_what_is_wrong(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, lic = Path(tmp) / "data", Path(tmp) / "licenses"
            data.mkdir()
            shutil.copytree(LIC, lic)
            places = [{"source": "meta"}] * 1200 + [{"source": "Foursquare"}] * 30 + [{"source": "AllThePlaces"}] * 4
            (data / "places.json").write_text(json.dumps(places), encoding="utf-8")
            (data / "meta.json").write_text(json.dumps({"places": self.DOC}), encoding="utf-8")
            (lic / M.NOTICE).write_text(M.notice(self.DOC), encoding="utf-8", newline="\n")
            self.assertEqual(M.problems(data, lic), [])

            (lic / "CDLA-Permissive-2.0.txt").write_text("another text", encoding="utf-8")
            self.assertTrue(any("CDLA-Permissive-2.0.txt is not the official text" in b for b in M.problems(data, lic)))
            shutil.copy(LIC / "CDLA-Permissive-2.0.txt", lic / "CDLA-Permissive-2.0.txt")

            (lic / "Apache-2.0.txt").unlink()
            self.assertTrue(any("Apache-2.0.txt is missing" in b for b in M.problems(data, lic)))
            shutil.copy(LIC / "Apache-2.0.txt", lic / "Apache-2.0.txt")

            (lic / "FOURSQUARE-NOTICE.txt").unlink()
            self.assertTrue(any("FOURSQUARE-NOTICE.txt is missing" in b for b in M.problems(data, lic)))
            shutil.copy(LIC / "FOURSQUARE-NOTICE.txt", lic / "FOURSQUARE-NOTICE.txt")

            (data / "places.json").write_text(json.dumps(places + [{"source": "meta"}]), encoding="utf-8")
            self.assertTrue(any("listings by source" in b for b in M.problems(data, lic)))
            (data / "places.json").write_text(json.dumps(places), encoding="utf-8")

            other = {**self.DOC, "by_source": [["meta", "CDLA-Permissive-2.0", 1200], ["Foursquare", "Apache-2.0", 30], ["AllThePlaces", "ODbL-1.0", 4]]}
            (data / "meta.json").write_text(json.dumps({"places": other}), encoding="utf-8")
            bad = M.problems(data, lic)
            self.assertTrue(any("ODbL-1.0" in b for b in bad))
            self.assertTrue(any("no longer says" in b for b in bad), "the notice follows meta.json")

            (data / "meta.json").write_text(json.dumps({"places": {**self.DOC, "release": None}}), encoding="utf-8")
            self.assertTrue(any("release" in b for b in M.problems(data, lic)))
            (data / "meta.json").write_text(json.dumps({}), encoding="utf-8")
            self.assertTrue(any("no `places` block" in b for b in M.problems(data, lic)))

    def test_a_source_without_a_name_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            data, lic = Path(tmp) / "data", Path(tmp) / "licenses"
            data.mkdir()
            shutil.copytree(LIC, lic)
            doc = {**self.DOC, "by_source": [["NewCo", "CDLA-Permissive-2.0", 2]]}
            (data / "places.json").write_text(json.dumps([{"source": "NewCo"}] * 2), encoding="utf-8")
            (data / "meta.json").write_text(json.dumps({"places": doc}), encoding="utf-8")
            (lic / M.NOTICE).write_text(M.notice(doc), encoding="utf-8", newline="\n")
            self.assertTrue(any("NewCo" in b and "no name" in b for b in M.problems(data, lic)))


class Published(unittest.TestCase):
    """The site as committed: the texts, the notice and every pointer to them."""

    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))

    def test_the_published_site_passes_the_check(self):
        self.assertEqual(M.problems(), [])

    def test_the_texts_are_whole(self):
        cdla = (LIC / "CDLA-Permissive-2.0.txt").read_text(encoding="utf-8")
        self.assertIn("Community Data License Agreement - Permissive - Version 2.0", cdla)
        self.assertIn("2.1. A Data Recipient may share Data", cdla)
        apache = (LIC / "Apache-2.0.txt").read_text(encoding="utf-8")
        self.assertIn("Version 2.0, January 2004", apache)
        self.assertIn("END OF TERMS AND CONDITIONS", apache)
        self.assertIn("CC0 1.0 Universal", (LIC / "CC0-1.0.txt").read_text(encoding="utf-8"))
        for f in LIC.glob("*.txt"):
            self.assertNotIn(b"\r\n", f.read_bytes(), f.name)

    def test_the_foursquare_notice_is_whole_and_says_what_fpr_changed(self):
        text = (LIC / "FOURSQUARE-NOTICE.txt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Foursquare OS Places Notice"))
        self.assertIn("Foursquare Labs, Inc. All rights reserved.", text)
        self.assertIn("preserve attribution to Foursquare, including preserving the full content of this NOTICE.txt file", text)
        own = text.split("Notice of changes, added by Foundation for Puerto Rico", 1)[1]
        for word in ("Overture", "duplicate", "telephone", "private homes", "Apache-2.0.txt"):
            self.assertIn(word, own)

    def test_the_data_files_point_to_the_licences(self):
        doc = self.meta["places"]
        self.assertRegex(doc["release"], r"^\d{4}-\d{2}-\d{2}\.\d+$")
        self.assertRegex(doc["accessed"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue((ROOT / "site" / doc["notice"]).exists())
        self.assertIn("Foursquare Labs, Inc.", self.meta["sources"]["overture"]["credit"])
        for lic in ("CDLA-Permissive-2.0", "Apache 2.0", "CC0 1.0"):
            self.assertIn(lic, self.meta["sources"]["overture"]["license"])
        for name in ("tourism_supply.json", "tourism_places.json"):
            src = json.loads((DATA / name).read_text(encoding="utf-8"))["sources"]["overture"]
            self.assertEqual((src["release"], src["accessed"]), (doc["release"], doc["accessed"]), name)
            self.assertTrue((ROOT / "site" / src["notice"]).exists(), name)
            for f in M.LICENCE_TEXTS:
                self.assertTrue((ROOT / "site" / src["licence_texts"] / f).exists(), f)

    def test_the_page_links_to_the_notice_and_to_every_text(self):
        html = (ROOT / "site" / "tourism-supply.html").read_text(encoding="utf-8")
        for f in (M.NOTICE, *M.LICENCE_TEXTS):
            self.assertIn(f'href="licenses/{f}"', html)
        self.assertIn(self.meta["places"]["release"], html)
        self.assertIn("Foursquare Labs, Inc.", html)

    def test_the_source_card_carries_the_release_and_the_links(self):
        card = json.loads((ROOT / "dictionary_src" / "sources.json").read_text(encoding="utf-8"))["overture"]
        doc = self.meta["places"]
        self.assertIn(doc["release"], card["credit"])
        self.assertIn(doc["release"], card["access"])
        self.assertIn("Foursquare Labs, Inc.", card["credit"])
        links = " ".join(link["url"] for link in card["more_links"])
        for f in (M.NOTICE, *M.LICENCE_TEXTS):
            self.assertIn(f"licenses/{f}", links)
        total = sum(r[2] for r in doc["by_source"])
        self.assertIn(f"{total:,}", card["terms_note"], "the listings published, as the notice counts them")

    def test_text_files_are_served_as_utf8(self):
        cfg = json.loads((ROOT / "site" / "staticwebapp.config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["mimeTypes"][".txt"], "text/plain; charset=utf-8")

    def test_the_places_a_reader_downloads_from_the_map_carry_their_licence(self):
        """The municipio download is a copy of the list: each row names its licence, the credit and where the notice is."""
        app = (ROOT / "site" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("placeDrawn(p)), placeTerms());", app)
        self.assertIn("saveFile({ name: `${name}_places.csv`, rows: t, from: ['places.json'] });", app, "the file also names the sources of the list (js/download.js)")
        fn = app[app.index("function placeTerms()"):app.index("function csvTable(")]
        for word in ("pl.by_source", "pl.release", "pl.notice", "license: lic[p.source]", "credit", "terms_of_reuse"):
            self.assertIn(word, fn)
        doc = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))["places"]
        named = {r[0] for r in doc["by_source"]}
        sources = {p["source"] for p in json.loads((DATA / "places.json").read_text(encoding="utf-8"))}
        self.assertEqual(sources - named, set(), "every source of a published place has a licence in meta.json")


if __name__ == "__main__":
    unittest.main()
