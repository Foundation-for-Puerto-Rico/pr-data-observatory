"""The Data governance page (docs/governance.md; decision 134, step 1): the summary of the registers agrees with the registers and with the
published copy, the page and the guide carry the policy's version, the page stays marked as a draft while the policy is in review, its links
have somewhere to land, and its Spanish follows its English. No network."""
import copy
import hashlib
import json
from collections import Counter
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import governance  # noqa: E402

SITE = ROOT / "site"
read = lambda p: (ROOT / p).read_text(encoding="utf-8")
flat = lambda s: re.sub(r"\s+", " ", s)


class Summary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = json.loads(read("dictionary_src/sources.json"))
        cls.datasets = json.loads(read("dictionary_src/datasets.json"))
        cls.S = governance.summary()

    def test_every_data_source_is_counted_once_in_each_breakdown(self):
        data = [s for s in self.sources.values() if isinstance(s, dict) and s.get("kind") == "data"]
        so = self.S["sources"]
        self.assertEqual(so["data"], len(data))
        self.assertEqual(sum(so["by_class"].values()), len(data))
        self.assertEqual(sum(so["checks"].values()), len(data))
        dated = [s["verified"]["date"] for s in data if (s.get("verified") or {}).get("date")]
        self.assertEqual(sum(so["clock"]["by_day"].values()), len(dated))
        self.assertEqual(so["clock"]["none"], len(data) - len(dated))
        self.assertEqual((so["oldest_check"], so["latest_check"]), (min(dated), max(dated)))
        for d in so["clock"]["by_day"]:
            self.assertRegex(d, r"^\d{4}-\d{2}-\d{2}$")

    def test_the_classes_and_the_checks_are_known_words(self):
        """A new class or a new kind of check needs a label on the page (governance_page.js) before it is counted."""
        js = read("site/js/governance_page.js")
        for k in self.S["sources"]["checks"]:
            self.assertIn(k, governance.CHECKS)
            self.assertIn(f"'{k}'" if "-" in k else k, js, f"the page has no label for the check '{k}'")
        for k in list(self.S["sources"]["by_class"]) + list(self.S["files"]["by_class"]):
            self.assertIn(k, governance.LICENCE_CLASSES)

    def test_the_reviews_are_those_of_the_data_contract(self):
        files = [r for r in self.datasets["datasets"] if r["file"] != governance.INVENTORY]
        self.assertEqual(len(files), len(self.datasets["datasets"]) - 1, "the inventory has one record, and it is the only one left out")
        fi = self.S["files"]
        self.assertEqual(fi["records"], len(files))
        registry = json.loads(read("site/data/registry.json"))
        self.assertEqual(fi["records"], registry["totals"]["files"], "the page and the Data management page give the same number of files")
        self.assertEqual(fi["by_class"], {k: v for k, v in governance._ordered(Counter(f["licence_class"] for f in registry["files"]), governance.LICENCE_CLASSES).items()},
                         "and the same license classes")
        self.assertEqual(sum(fi["by_class"].values()), len(files))
        for state in ("open", "cleared"):
            n = sum(1 for r in files for x in r.get("review", []) if x.get("status") == state)
            self.assertEqual(sum(fi["reviews"][state].values()), n, state)
            for t in fi["reviews"][state]:
                self.assertIn(t, governance.REVIEW_TYPES)
        self.assertEqual(fi["flags"].get("federal-grant", 0), sum(1 for r in files if "federal-grant" in r.get("flags", [])))

    def test_a_small_register_is_counted_as_written(self):
        src = {"_aliases": {"x": "a"}, "a": {"kind": "data", "licence_class": "open", "verified": {"date": "2026-01-15", "status": "verified"}},
               "b": {"kind": "data", "licence_class": "unstated"}, "c": {"kind": "software"}}
        ds = {"datasets": [{"licence_class": "unstated", "review": [{"type": "licence", "status": "open"}, {"type": "pii", "status": "cleared"}], "flags": ["counts-only"]},
                           {"licence_class": "open", "review": []}]}
        s = governance.summary(src, ds)
        self.assertEqual(s["sources"], {"data": 2, "by_class": {"open": 1, "unstated": 1}, "checks": {"verified": 1, "none": 1},
                                        "oldest_check": "2026-01-15", "latest_check": "2026-01-15",
                                        "clock": {"months": 12, "warn_days": 60, "by_day": {"2026-01-15": 1}, "none": 1},
                                        "watch": {"pages": 0, "compared": 0, "not_compared": 0, "no_page": 2}})
        src["a"]["licence_url"] = "https://a.example/terms#x"
        pages = {"pages": {"https://a.example/terms": {"taken": "2026-01-15", "watch": False, "why": "refused"}}}
        self.assertEqual(governance.summary(src, ds, {}, pages)["sources"]["watch"], {"pages": 1, "compared": 0, "not_compared": 1, "no_page": 1})
        pages["pages"]["https://a.example/terms"] = {"taken": "2026-01-15", "kind": "text", "mark": "abc", "size": 900}
        self.assertEqual(governance.summary(src, ds, {}, pages)["sources"]["watch"], {"pages": 1, "compared": 1, "not_compared": 0, "no_page": 1})
        self.assertEqual(s["files"], {"records": 2, "by_class": {"open": 1, "unstated": 1}, "reviews": {"open": {"licence": 1}, "cleared": {"pii": 1}}, "flags": {"counts-only": 1}})

    def test_the_published_copy_is_current(self):
        pub = json.loads(read("site/data/dictionary_summary.json"))
        self.assertEqual(pub.get("governance"), self.S, "site/data/dictionary_summary.json is not current: run python dictionary.py and commit what it writes")


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = read("site/governance.html")
        cls.doc = read("docs/governance.md")

    def test_the_page_and_the_guide_carry_the_policys_version(self):
        v = governance.POLICY["version"]
        self.assertIn(f"Version {v}, 11 December 2026.", self.html)
        self.assertIn(f"**Version {v}, 11 December 2026.", self.doc)
        self.assertEqual(governance.POLICY["date"], "2026-12-11")

    def test_a_policy_in_review_is_marked_and_kept_out_of_search_engines(self):
        self.assertEqual(governance.POLICY["status"], "in-review")
        self.assertRegex(self.html, r'<p class="ws-draft" role="note">.*In review: Foundation for Puerto Rico has not adopted this policy yet\.</p>')
        self.assertIn('<meta name="robots" content="noindex, nofollow">', self.html)
        self.assertIn("has not adopted this policy yet", self.doc)

    def test_the_page_and_the_guide_name_roles_not_people(self):
        for text, where in ((self.html, "governance.html"), (self.doc, "docs/governance.md"), (read("i18n_src/es/governance.json"), "its Spanish")):
            self.assertNotIn("Francis", text, where)   # the same guard as the other public texts (tests/test_learn.py)
        for role in ("Data owner", "Data steward", "Compliance reviewer", "Legal reviewer", "Technical custodian", "Contributor", "Independent reviewer"):
            self.assertIn(f'<th scope="row">{role}</th>', self.html)
            self.assertIn(f"| {role} |", self.doc)

    def test_the_eight_principles_are_on_the_page_and_in_the_guide(self):
        on_page = re.findall(r"<li><b>([^<]+)</b>", self.html.split('id="principles"')[1].split("</section>")[0])
        self.assertEqual(len(on_page), 8)
        in_doc = re.findall(r"^\d\. \*\*([^*]+?)\*\*", self.doc.split("## 2. Principles")[1].split("## 3.")[0], re.M)
        self.assertEqual(len(in_doc), 8)
        for a, b in zip(on_page, in_doc):
            self.assertEqual(a.split()[0], b.split()[0], f"principle '{a}' on the page is '{b}' in the guide")

    def test_every_link_of_the_page_lands(self):
        for href in re.findall(r'<a [^>]*href="([^"]+)"', self.html.split("<main")[1]):
            if href.startswith("http"):
                self.assertTrue(href.startswith("https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/"), href)
                continue
            page, _, anchor = href.partition("#")
            target = read("site/" + (page or "governance.html"))   # "#principles" is a link within the page
            if anchor and page == "dictionary.html" and "." in anchor:   # an entry of the data dictionary, opened by its id (dictionary.js, openFromHash)
                entries = {e["id"] for e in json.loads(read("site/data/dictionary_list.json"))["entries"]}
                self.assertIn(anchor, entries, href)
            elif anchor:
                self.assertRegex(target, rf'id="{re.escape(anchor)}"', href)

    def test_about_and_data_management_link_to_the_page(self):
        about = read("site/about.html")
        self.assertIn('<a href="#governance">Data governance</a>', about)
        self.assertRegex(about, r'(?s)<section class="ws-sec" id="governance"[^>]*>.*?<a href="governance\.html">Data governance</a>')
        self.assertIn('<a href="governance.html">Data governance</a>', read("site/data-management.html"))

    def test_the_page_is_registered_for_spanish_and_for_the_budget(self):
        pages = json.loads(read("i18n_src/pages.json"))["pages"]
        self.assertEqual(pages["governance"]["file"], "governance.html")
        self.assertIn("governance_page.js", pages["governance"]["scripts"])
        route = json.loads(read("dictionary_src/routes.json"))["routes"]["governance"]
        self.assertEqual(route["first"], ["dictionary_summary.json"])
        self.assertIn("data_checks.json", route["later"])

    def test_every_spanish_text_still_has_its_english_on_the_page_or_in_its_script(self):
        """The Spanish is keyed by the English text: a sentence changed in the page and not in i18n_src/es/governance.json would show in English."""
        es = json.loads(read("i18n_src/es/governance.json"))
        page, js = flat(self.html), read("site/js/governance_page.js")
        for k in es:
            if k == "_about":
                continue
            in_page = k in page or k.replace("&", "&amp;") in page or k.replace("'", "&#39;") in page
            in_script = k in js or k.replace("'", "\\'") in js
            self.assertTrue(in_page or in_script, f"no longer on the page or in its script: {k[:80]}")

    def test_the_spanish_keeps_the_tags_and_the_placeholders(self):
        es = json.loads(read("i18n_src/es/governance.json"))
        for k, v in es.items():
            if k == "_about":
                continue
            for s in ([v] if isinstance(v, str) else v):
                self.assertEqual(re.findall(r"<[^>]+>", k), re.findall(r"<[^>]+>", s), k[:60])
                self.assertEqual(sorted(re.findall(r"\{\w+\}", k)), sorted(re.findall(r"\{\w+\}", s)), k[:60])


class Licences(unittest.TestCase):
    """Rule 4.1 (data governance plan, step 2): every source that is open with conditions says what its license asks, where the Observatory meets it
    and what a person who reuses its data must do; the build fails otherwise."""
    # the official plain texts of creativecommons.org (legalcode.txt), by SHA-256 of the file with LF line ends
    TEXTS = {"CC-BY-4.0.txt": "9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411",
             "CC-BY-SA-4.0.txt": "28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5"}

    @classmethod
    def setUpClass(cls):
        cls.sources = json.loads(read("dictionary_src/sources.json"))
        cls.reg = json.loads(read("dictionary_src/licences.json"))

    def problems(self, change):
        reg = copy.deepcopy(self.reg)
        change(reg)
        return governance.licence_problems(self.sources, reg)

    def test_the_committed_register_lacks_nothing(self):
        self.assertEqual(governance.licence_problems(), [])

    def test_every_source_with_conditions_is_listed_once(self):
        t, need = governance.licences(), governance.conditional(self.sources)
        listed = [s["id"] for lic in t["licences"] for s in lic["sources"]]
        self.assertEqual(sorted(listed), sorted(need))
        self.assertEqual(t["sources"], len(need))
        self.assertEqual(t["sources"], governance.summary()["sources"]["by_class"]["open-with-conditions"])
        for lic in t["licences"]:
            self.assertTrue(lic["sources"], lic["id"])
            for s in lic["sources"]:
                self.assertEqual(s["credit"], self.sources[s["id"]]["credit"])

    def test_a_source_without_its_record_is_a_problem(self):
        gone = next(iter(self.reg["sources"]))
        bad = self.problems(lambda r: r["sources"].pop(gone))
        self.assertTrue(any(i == gone and "no record" in m for i, m in bad), bad)

    def test_a_new_source_with_conditions_fails_the_contract(self):
        import contract
        src = dict(self.sources, new_source={"id": "new_source", "kind": "data", "licence_class": "open-with-conditions", "credit": "Source: someone"})
        bad = contract.validate_licences(src)
        self.assertEqual([(sev, f, i) for sev, f, i, _ in bad], [("error", "licences.json", "new_source")])
        self.assertEqual(contract.validate_licences(self.sources), [])

    def test_a_record_needs_both_languages_a_date_and_a_known_license(self):
        sid = next(iter(self.reg["sources"]))
        lid = self.reg["sources"][sid]["licence"]
        cases = {"met": lambda r: r["sources"][sid].__setitem__("met", {"en": "only English"}),
                 "open": lambda r: r["sources"][sid].__setitem__("open", {"en": "x", "es": " "}),
                 "asks": lambda r: r["licences"][lid]["asks"].pop("es"),
                 "reuse": lambda r: r["licences"][lid].pop("reuse"),
                 "read": lambda r: r["licences"][lid].__setitem__("read", "December 2026"),
                 "url": lambda r: r["licences"][lid].__setitem__("url", "opendatacommons.org"),
                 "is not a file": lambda r: r["licences"][lid].__setitem__("text", "NOT-THERE.txt"),
                 "is not a record": lambda r: r["sources"][sid].__setitem__("licence", "no-such-license")}
        for word, change in cases.items():
            bad = self.problems(change)
            self.assertTrue(any(word in m for _, m in bad), (word, bad))

    def test_a_record_nothing_needs_is_a_problem(self):
        plain = next(k for k, s in self.sources.items() if isinstance(s, dict) and s.get("kind") == "data" and s.get("licence_class") == "open")
        lid = next(iter(self.reg["licences"]))
        bad = self.problems(lambda r: r["sources"].__setitem__(plain, {"licence": lid, "met": {"en": "x", "es": "x"}}))
        self.assertTrue(any(i == plain and "not a data source that is open with conditions" in m for i, m in bad), bad)
        bad = self.problems(lambda r: r["licences"].__setitem__("spare", dict(r["licences"][lid])))
        self.assertTrue(any(i == "spare" and "no source uses" in m for i, m in bad), bad)

    def test_the_published_copy_is_current(self):
        self.assertEqual(json.loads(read("site/data/licences.json")), governance.licences(), "run python dictionary.py")

    def test_the_texts_kept_with_the_site_are_the_official_ones(self):
        kept = {r["text"] for r in self.reg["licences"].values() if r.get("text")}
        self.assertTrue(set(self.TEXTS) <= kept)
        for name, sha in self.TEXTS.items():
            got = hashlib.sha256((SITE / "licenses" / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            self.assertEqual(got, sha, f"site/licenses/{name} is not the official text")

    def test_the_page_shows_the_list_and_the_contract_knows_the_file(self):
        html = read("site/governance.html")
        for needle in ('id="licenses"', 'id="govLic"', 'href="#licenses"'):
            self.assertIn(needle, html)
        route = json.loads(read("dictionary_src/routes.json"))["routes"]["governance"]
        self.assertIn("licences.json", route["later"])
        files = [r["file"] for r in json.loads(read("dictionary_src/datasets.json"))["datasets"]]
        self.assertIn("licences.json", files)

    def test_the_register_names_no_person(self):
        blob = read("dictionary_src/licences.json")
        self.assertNotRegex(blob, r"@[A-Za-z0-9.-]+\.[a-z]{2,}")   # no e-mail address: the register is public


class Credits(unittest.TestCase):
    """What a saved file says about its sources (site/data/credits.json, site/js/download.js; decision 134, step 2)."""

    @classmethod
    def setUpClass(cls):
        cls.sources = json.loads(read("dictionary_src/sources.json"))
        cls.datasets = json.loads(read("dictionary_src/datasets.json"))
        cls.reg = json.loads(read("dictionary_src/licences.json"))

    def problems(self, sources=None, datasets=None, reg=None):
        return governance.credit_problems(sources or self.sources, datasets or self.datasets, reg or self.reg)

    def test_the_committed_registers_lack_nothing(self):
        self.assertEqual(governance.credit_problems(), [])

    def test_the_published_copy_is_current(self):
        self.assertEqual(json.loads(read("site/data/credits.json")), governance.credits(), "run python dictionary.py")

    def test_every_published_file_names_sources_the_register_has(self):
        c = governance.credits()
        files = [r["file"] for r in self.datasets["datasets"]]
        self.assertEqual(sorted(c["files"]), sorted(files))
        self.assertIn("credits.json", files)
        named = 0
        for f, ids in c["files"].items():
            for sid in ids:
                self.assertIn(sid, c["sources"], f)
                named += 1
        self.assertGreater(named, len(files))
        for sid, x in c["sources"].items():
            self.assertTrue(x["n"].strip() and x["l"].strip(), sid)
            self.assertEqual(x["l"], self.sources[sid]["licence"], sid)
            self.assertEqual(x.get("c"), self.sources[sid].get("credit") or None, sid)
        self.assertEqual(sorted(c["labels"]), ["en", "es"])
        for lang in ("en", "es"):
            self.assertEqual(sorted(c["labels"][lang]), sorted(governance.DOWNLOAD_LABELS))

    def test_an_id_the_pages_use_stands_for_its_sources(self):
        c = governance.credits()
        self.assertEqual(c["alias"]["acs"], "acs5")
        self.assertEqual(c["groups"]["exp_protected"], ["drna_anp", "padus"])
        want = set(c["files"]["fire_stations.geojson"]) | set(c["files"]["traffic_roads.geojson"])
        self.assertTrue(want <= set(c["groups"]["fx_layers"]), "a group that lists files takes the sources of those files")
        for g, ids in c["groups"].items():
            self.assertTrue(ids and all(i in c["sources"] for i in ids), g)
            self.assertNotIn(g, c["sources"])

    def test_a_file_whose_source_is_not_in_the_register_is_a_problem(self):
        ds = copy.deepcopy(self.datasets)
        ds["datasets"][0]["sources"] = ds["datasets"][0]["sources"] + ["nobody_knows"]
        bad = self.problems(datasets=ds)
        self.assertEqual([i for i, _ in bad], [ds["datasets"][0]["file"]])
        self.assertIn("nobody_knows", bad[0][1])

    def test_a_source_with_no_license_text_or_no_name_is_a_problem(self):
        used = next(sid for r in self.datasets["datasets"] for sid in r["sources"] if sid in self.sources)
        for field, word in (("licence", "no licence"), ("name", "no name")):
            src = copy.deepcopy(self.sources)
            src[used][field] = " "
            bad = self.problems(sources=src)
            self.assertTrue(any(i == used and word in m for i, m in bad), bad)

    def test_a_word_missing_in_a_language_is_a_problem(self):
        reg = copy.deepcopy(self.reg)
        del reg["download"]["es"]["credit"]
        bad = self.problems(reg=reg)
        self.assertEqual(bad, [("download", bad[0][1])])
        self.assertIn("'credit'", bad[0][1])
        self.assertIn("'es'", bad[0][1])

    def test_a_group_must_name_files_or_sources_and_have_an_id_of_its_own(self):
        reg = copy.deepcopy(self.reg)
        reg["download"]["groups"]["exp_flood"] = ["fema_nfhl", "no_such_thing"]
        reg["download"]["groups"]["acs5"] = ["acs5"]
        bad = self.problems(reg=reg)
        self.assertEqual(sorted(i for i, _ in bad), ["acs5", "exp_flood"])

    def test_the_contract_fails_with_the_same_words(self):
        import contract
        self.assertEqual(contract.validate_credits(), [])
        ds = copy.deepcopy(self.datasets)
        ds["datasets"][0]["sources"] = ["nobody_knows"]
        bad = contract.validate_credits(copy.deepcopy(self.sources), ds)
        self.assertEqual([(sev, f, i) for sev, f, i, _ in bad], [("error", "credits.json", ds["datasets"][0]["file"])])

    def test_the_dictionary_build_writes_the_file(self):
        self.assertRegex(read("dictionary.py"), r'"credits\.json"\)\.write_text\(json\.dumps\(governance\.credits\(\)')


class Glossary(unittest.TestCase):
    def test_the_words_of_the_page_are_defined_with_a_source(self):
        terms = {t["id"]: t for t in json.loads(read("dictionary_src/glossary.json"))}
        for tid in ("data-governance", "data-steward"):
            t = terms[tid]
            self.assertTrue(t["plain"] and t["plain_es"] and t["term_es"], tid)
            self.assertTrue(t["source"]["url"].startswith("https://csrc.nist.gov/glossary/term/"), tid)
            self.assertRegex(t["source"]["checked"], r"^\d{4}-\d{2}-\d{2}$")


if __name__ == "__main__":
    unittest.main()
