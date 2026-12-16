"""Tests for the catalog that other catalogs read (dcat.py, written by registry.py; docs/data-standards.md, "The catalog").

  python -m unittest tests.test_dcat
"""
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402
import dcat  # noqa: E402
import governance  # noqa: E402
import ledger  # noqa: E402
import registry  # noqa: E402

DATA = ROOT / "site" / "data"
SRC = ROOT / "dictionary_src"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


NAMES = {"health": {"en": "Health", "es": "Salud"}, "economy": {"en": "Economy", "es": "Economía"}}
SOURCES = {
    "_aliases": {"old_cdc": "cdc"},
    "cdc": {"name": "CDC survey", "publisher": "Centers for Disease Control and Prevention", "url": "https://example.gov/cdc", "kind": "data",
            "licence": "Public domain", "licence_url": "https://example.gov/terms"},
    "agency": {"name": "Agency register", "publisher": "An agency", "url": "https://example.pr/register", "kind": "data",
               "licence": "No license stated on the site", "licence_url": "none", "authority": "authoritative",
               "lineage": {"en": " The agency's own register, as the statistics office published it. "}},
    "bare": {"name": "A source with nothing stated", "kind": "data"},
}


def row(**over):
    r = {"file": "health.json", "title": "Health by municipio", "title_es": "Salud por municipio", "bytes": 5120, "domains": ["health", "unknown"],
         "kind": "data", "records": 78, "fields": 4, "years": [2019, 2024], "first_published": "2026-10-02", "last_updated": "2026-12-01", "versions": 3}
    r.update(over)
    return r


def rec(**over):
    r = {"id": "health", "file": "health.json", "sources": ["old_cdc", "cdc", "agency"], "cadence": "annual"}
    r.update(over)
    return r


def walk(node):
    yield node
    for v in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else []):
        yield from walk(v)


class Dataset(unittest.TestCase):
    def setUp(self):
        self.d = dcat.dataset(row(), rec(), SOURCES, NAMES)

    def test_a_file_is_one_dataset_with_its_identifier_and_both_languages(self):
        d = self.d
        self.assertEqual(d["@type"], "dcat:Dataset")
        self.assertEqual(d["@id"], dcat.SELF + "#health")
        self.assertEqual(d["identifier"], "health")
        self.assertEqual(d["title"], {"en": "Health by municipio", "es": "Salud por municipio"})

    def test_the_description_adds_the_counts_of_the_inventory(self):
        self.assertEqual(self.d["description"]["en"], "Health by municipio. 78 records and 4 fields.")
        self.assertEqual(self.d["description"]["es"], "Salud por municipio. 78 registros y 4 campos.")
        big = dcat.dataset(row(records=1234567, fields=12), rec(), SOURCES, NAMES)
        self.assertIn("1,234,567 records and 12 fields.", big["description"]["en"])

    def test_a_file_that_is_not_counted_has_its_title_as_description(self):
        for r in (row(records=None, fields=None), row(records=0, fields=0), row(records=78, fields=None)):
            self.assertEqual(dcat.dataset(r, rec(), SOURCES, NAMES)["description"]["en"], "Health by municipio")

    def test_a_title_with_no_spanish_falls_back_to_english_and_never_to_nothing(self):
        d = dcat.dataset(row(title_es=None), rec(), SOURCES, NAMES)
        self.assertEqual(d["title"]["es"], "Health by municipio")

    def test_keywords_are_the_names_of_the_domains_the_register_knows(self):
        self.assertEqual(self.d["keyword"], {"en": ["Health"], "es": ["Salud"]})
        self.assertNotIn("keyword", dcat.dataset(row(domains=["unknown"]), rec(), SOURCES, NAMES))

    def test_dates_and_version_come_from_the_ledger_rows(self):
        self.assertEqual((self.d["issued"], self.d["modified"], self.d["version"]), ("2026-10-02", "2026-12-01", "3"))
        d = dcat.dataset(row(first_published=None, last_updated=None, versions=None), rec(), SOURCES, NAMES)
        for k in ("issued", "modified", "version"):
            self.assertNotIn(k, d)

    def test_the_update_rhythm_uses_the_frequency_vocabulary_and_says_nothing_for_a_snapshot(self):
        want = {"daily": "daily", "weekly": "weekly", "monthly": "monthly", "annual": "annual", "as-needed": "irregular"}
        for cadence, term in want.items():
            self.assertEqual(dcat.dataset(row(), rec(cadence=cadence), SOURCES, NAMES)["accrualPeriodicity"], "http://purl.org/cld/freq/" + term)
        for cadence in ("snapshot", "static", "live", None):
            self.assertNotIn("accrualPeriodicity", dcat.dataset(row(), rec(cadence=cadence), SOURCES, NAMES))
        self.assertLessEqual(set(dcat.FREQUENCY), set(contract.CADENCES), "a rhythm the contract does not allow")

    def test_the_years_are_a_period_only_when_the_inventory_has_both(self):
        self.assertEqual(self.d["temporal"], {"@type": "dcterms:PeriodOfTime", "startDate": "2019", "endDate": "2024"})
        for years in (None, [], [2019], [None, 2024], ["2019", "2024"]):
            self.assertNotIn("temporal", dcat.dataset(row(years=years), rec(), SOURCES, NAMES))

    def test_one_distribution_with_the_address_the_type_and_the_size(self):
        dist = self.d["distribution"]
        self.assertEqual(len(dist), 1)
        self.assertEqual(dist[0], {"@type": "dcat:Distribution", "downloadURL": "https://observatory.foundationpr.org/data/health.json",
                                   "mediaType": "http://www.iana.org/assignments/media-types/application/json", "byteSize": 5120, "rights": dcat.SELF + "#rights"})

    def test_the_media_type_follows_the_extension_and_is_left_out_when_none_is_registered(self):
        kinds = {"a.geojson": "application/geo+json", "geo/b.json": "application/json", "c.png": "image/png"}
        for name, kind in kinds.items():
            d = dcat.dataset(row(file=name), rec(file=name), SOURCES, NAMES)
            self.assertEqual(d["distribution"][0]["mediaType"], dcat.MEDIA + kind)
            self.assertEqual(d["distribution"][0]["downloadURL"], dcat.BASE + "data/" + name)
        for name in ("roads.bin", "tiles.pmtiles"):
            self.assertNotIn("mediaType", dcat.dataset(row(file=name), rec(file=name), SOURCES, NAMES)["distribution"][0])

    def test_sources_are_the_records_of_the_register_once_each(self):
        self.assertEqual(self.d["wasDerivedFrom"], [dcat.source_id("cdc"), dcat.source_id("agency")], "an older id names its record, and a source is listed once")
        self.assertEqual(dcat.dataset(row(), rec(sources=["old_cdc"]), SOURCES, NAMES)["wasDerivedFrom"], [dcat.source_id("cdc")], "an older id alone still names its record")
        self.assertNotIn("wasDerivedFrom", dcat.dataset(row(), rec(sources=["not_in_the_register"]), SOURCES, NAMES))

    def test_every_dataset_names_the_contact_the_publisher_and_its_page(self):
        self.assertEqual(self.d["contactPoint"], dcat.SELF + "#contact")
        self.assertEqual(self.d["publisher"], dcat.SELF + "#publisher")
        self.assertEqual(self.d["landingPage"], "https://observatory.foundationpr.org/data-management.html")


class Source(unittest.TestCase):
    def test_a_source_carries_what_its_publisher_states(self):
        s = dcat.source("cdc", SOURCES["cdc"])
        self.assertEqual(s["@id"], "https://observatory.foundationpr.org/dictionary.html#src-cdc")
        self.assertEqual(s["@type"], "prov:Entity")
        self.assertEqual(s["title"], {"en": "CDC survey"})
        self.assertEqual(s["publisherName"], "Centers for Disease Control and Prevention")
        self.assertEqual(s["page"], "https://example.gov/cdc")
        self.assertEqual(s["rights"], {"@type": "dcterms:RightsStatement", "label": {"en": "Public domain"}, "page": "https://example.gov/terms"})

    def test_a_license_address_that_is_not_an_address_is_left_out(self):
        s = dcat.source("agency", SOURCES["agency"])
        self.assertEqual(s["rights"], {"@type": "dcterms:RightsStatement", "label": {"en": "No license stated on the site"}})

    def test_nothing_is_said_for_what_the_register_does_not_state(self):
        s = dcat.source("bare", SOURCES["bare"])
        self.assertEqual(sorted(s), ["@id", "@type", "title"])
        for empty in ({}, {"en": ""}, {"en": "   "}, {"es": "Solo en español"}, "a text, not an object", None):
            self.assertNotIn("provenance", dcat.source("bare", dict(SOURCES["bare"], lineage=empty)), repr(empty))

    def test_a_source_carries_its_lineage_as_a_provenance_statement(self):
        s = dcat.source("agency", SOURCES["agency"])
        self.assertEqual(s["provenance"], {"@type": "dcterms:ProvenanceStatement", "label": {"en": "The agency's own register, as the statistics office published it."}})
        self.assertEqual(dcat.CONTEXT["provenance"], "dcterms:provenance")
        self.assertEqual(dcat.CONTEXT["dcterms"], "http://purl.org/dc/terms/")
        self.assertNotIn("provenance", dcat.source("cdc", SOURCES["cdc"]), "a source with no lineage in the register gets none")
        self.assertNotIn("authority", s, "the catalog has no term for it, so it says nothing")


class Catalog(unittest.TestCase):
    def setUp(self):
        self.reg = {"domain_names": NAMES, "files": [
            row(),
            row(file="jobs.json", title="Jobs", title_es="Empleos", domains=["economy"], last_updated="2026-12-09"),
            row(file="dictionary.json", title="The dictionary", kind="documentation"),
            row(file="registry_index.json", title="An index", kind="index"),
            row(file="orphan.json", title="No contract record"),
        ]}
        self.records = {"health.json": rec(), "jobs.json": rec(id="jobs", file="jobs.json", sources=["agency"], cadence="monthly"),
                        "dictionary.json": rec(id="dictionary", file="dictionary.json")}
        self.doc = dcat.build(self.reg, self.records, SOURCES)
        self.cat = self.doc["@graph"][0]

    def test_only_files_of_figures_and_layers_are_datasets(self):
        self.assertEqual([d["identifier"] for d in self.cat["dataset"]], ["health", "jobs"])

    def test_the_catalog_names_its_standard_its_languages_and_its_last_change(self):
        c = self.cat
        self.assertEqual((c["@id"], c["@type"]), (dcat.SELF, "dcat:Catalog"))
        self.assertEqual(c["conformsTo"], "https://www.w3.org/TR/vocab-dcat-3/")
        self.assertEqual(c["language"], ["http://id.loc.gov/vocabulary/iso639-1/en", "http://id.loc.gov/vocabulary/iso639-1/es"])
        self.assertEqual(c["modified"], "2026-12-09", "the latest change of a dataset, not the day of the build")
        self.assertEqual(sorted(c["title"]), ["en", "es"])
        self.assertEqual(sorted(c["description"]), ["en", "es"])
        self.assertNotIn("modified", dcat.build({"files": []}, {}, SOURCES)["@graph"][0])

    def test_each_source_in_use_is_described_once_and_no_other(self):
        srcs = [n["@id"] for n in self.doc["@graph"] if n.get("@type") == "prov:Entity"]
        self.assertEqual(srcs, sorted([dcat.source_id("agency"), dcat.source_id("cdc")]))

    def test_every_reference_points_to_a_node_of_the_file(self):
        ids = {n["@id"] for n in self.doc["@graph"]}
        for d in self.cat["dataset"]:
            for ref in [d["contactPoint"], d["publisher"], d["distribution"][0]["rights"], *d["wasDerivedFrom"]]:
                self.assertIn(ref, ids)
        self.assertIn(self.cat["publisher"], ids)
        self.assertIn(self.cat["spatial"], ids)

    def test_every_name_in_the_file_is_defined_by_its_context(self):
        ctx = self.doc["@context"]
        prefixes = {k for k, v in ctx.items() if isinstance(v, str) and v.startswith("http")}
        for term, v in ctx.items():
            iri = v if isinstance(v, str) else v["@id"]
            if not iri.startswith("http"):
                self.assertIn(iri.split(":")[0], prefixes, f"{term}: prefix not declared")
        for node in walk(self.doc["@graph"]):
            if not isinstance(node, dict):
                continue
            for k, v in node.items():
                if k == "@type":
                    self.assertIn(v.split(":")[0], prefixes, v)
                elif not k.startswith("@") and k not in ("en", "es"):
                    self.assertIn(k, ctx, f"'{k}' is not a term of the context: a reader of the catalog would drop it")

    def test_the_names_are_those_of_the_standards(self):
        ctx = dcat.CONTEXT
        iri = lambda t: ctx[t] if isinstance(ctx[t], str) else ctx[t]["@id"]   # noqa: E731
        want = {"dataset": "dcat:dataset", "distribution": "dcat:distribution", "downloadURL": "dcat:downloadURL", "mediaType": "dcat:mediaType",
                "byteSize": "dcat:byteSize", "contactPoint": "dcat:contactPoint", "landingPage": "dcat:landingPage", "keyword": "dcat:keyword",
                "version": "dcat:version", "startDate": "dcat:startDate", "endDate": "dcat:endDate", "title": "dcterms:title",
                "description": "dcterms:description", "identifier": "dcterms:identifier", "issued": "dcterms:issued", "modified": "dcterms:modified",
                "publisher": "dcterms:publisher", "rights": "dcterms:rights", "accrualPeriodicity": "dcterms:accrualPeriodicity",
                "temporal": "dcterms:temporal", "spatial": "dcterms:spatial", "language": "dcterms:language", "conformsTo": "dcterms:conformsTo",
                "wasDerivedFrom": "prov:wasDerivedFrom", "fn": "vcard:fn", "hasURL": "vcard:hasURL", "homepage": "foaf:homepage"}
        for term, name in want.items():
            self.assertEqual(iri(term), name)
        self.assertEqual(ctx["dcat"], "http://www.w3.org/ns/dcat#")
        self.assertEqual(ctx["dcterms"], "http://purl.org/dc/terms/")
        self.assertEqual(ctx["prov"], "http://www.w3.org/ns/prov#")
        self.assertEqual(ctx["vcard"], "http://www.w3.org/2006/vcard/ns#")
        self.assertEqual(ctx["foaf"], "http://xmlns.com/foaf/0.1/")

    def test_the_catalog_claims_no_license_and_gives_no_e_mail_address(self):
        text = dcat.text(self.doc)
        for word in ("dcterms:license", "mailto:", "hasEmail", "schema.org"):
            self.assertNotIn(word, text)
        self.assertNotIn("license", dcat.CONTEXT)
        contact = next(n for n in self.doc["@graph"] if n["@id"] == dcat.SELF + "#contact")
        self.assertEqual(sorted(contact), ["@id", "@type", "fn", "hasURL"])
        self.assertEqual(contact["hasURL"], dcat.REPORT)

    def test_the_rights_statement_says_whose_license_applies_in_both_languages(self):
        rights = next(n for n in self.doc["@graph"] if n["@id"] == dcat.SELF + "#rights")
        self.assertEqual(rights["@type"], "dcterms:RightsStatement")
        self.assertIn("The license or terms that each source states apply to its data.", rights["label"]["en"])
        self.assertIn("Foundation for Puerto Rico has not stated a license for its own figures and text.", rights["label"]["en"])
        self.assertIn("Foundation for Puerto Rico no ha indicado una licencia", rights["label"]["es"])

    def test_the_text_is_stable_and_ends_with_one_new_line(self):
        a, b = dcat.text(self.doc), dcat.text(dcat.build(self.reg, self.records, SOURCES))
        self.assertEqual(a, b)
        self.assertTrue(a.endswith("}\n") and "\r" not in a)
        self.assertEqual(json.loads(a), self.doc)


class Written(unittest.TestCase):
    """The file is written only when it differs, and a stale file is reported."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out, dcat.OUT = dcat.OUT, Path(self.tmp.name) / dcat.NAME
        self.addCleanup(lambda: setattr(dcat, "OUT", self.out))
        self.reg = load(DATA / "registry.json")

    def test_a_missing_file_is_written_and_a_current_one_is_left_alone(self):
        self.assertFalse(dcat.current(self.reg))
        self.assertTrue(dcat.write(self.reg))
        self.assertTrue(dcat.current(self.reg))
        raw = dcat.OUT.read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertFalse(dcat.write(self.reg), "written again with nothing changed")

    def test_a_stale_file_is_not_current(self):
        dcat.write(self.reg)
        doc = load(dcat.OUT)
        doc["@graph"][0]["dataset"].pop()
        dcat.OUT.write_text(dcat.text(doc), encoding="utf-8", newline="\n")
        self.assertFalse(dcat.current(self.reg))
        self.assertTrue(dcat.write(self.reg))

    def test_the_inventory_script_writes_the_catalog_with_the_inventory(self):
        # nothing of the repository is written here: the ledger and the inventory are held back, and the catalog goes to a folder of its own
        keep = ledger.dump, registry.write
        ledger.dump, registry.write = (lambda *a, **k: None), (lambda reg, day: reg)
        self.addCleanup(lambda: (setattr(ledger, "dump", keep[0]), setattr(registry, "write", keep[1])))
        said = []
        registry.apply(log=said.append)
        self.assertTrue(dcat.OUT.is_file(), "python registry.py did not write the catalog")
        self.assertTrue(any(line.startswith("dcat.jsonld: ") and line.endswith(" datasets") for line in said), said)
        self.assertEqual(load(dcat.OUT), load(self.out), "the catalog written from the files as they are is the committed one")

    def test_the_inventory_check_fails_when_the_catalog_is_stale(self):
        dcat.OUT.write_text("{}\n", encoding="utf-8", newline="\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = registry.check()
        self.assertEqual(code, 1)
        self.assertIn("dcat.jsonld is not what the inventory gives", out.getvalue())
        self.assertIn("site/data/dcat.jsonld", out.getvalue(), "the message says which file to commit")


class Published(unittest.TestCase):
    """The committed catalog says what the committed registers say."""

    @classmethod
    def setUpClass(cls):
        cls.reg = load(DATA / "registry.json")
        cls.doc = load(dcat.OUT)
        cls.cat = cls.doc["@graph"][0]
        cls.records = {r["file"]: r for r in load(SRC / "datasets.json")["datasets"]}
        cls.sources = load(SRC / "sources.json")

    def test_the_catalog_is_current(self):
        self.assertTrue(dcat.current(self.reg), "run python registry.py and commit site/data/dcat.jsonld")

    def test_the_inventory_check_passes_on_the_committed_files(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(registry.check(), 0)

    def test_one_dataset_for_each_counted_data_file(self):
        files = [f["file"] for f in self.reg["files"] if f["kind"] == "data"]
        self.assertEqual(len(self.cat["dataset"]), self.reg["totals"]["counted_files"])
        self.assertEqual([d["distribution"][0]["downloadURL"] for d in self.cat["dataset"]], [dcat.BASE + "data/" + f for f in files])
        self.assertEqual(len({d["@id"] for d in self.cat["dataset"]}), len(files))

    def test_no_file_that_describes_the_site_is_a_dataset(self):
        names = {d["distribution"][0]["downloadURL"].rsplit("/data/", 1)[1] for d in self.cat["dataset"]}
        for name in ("registry.json", "dcat.jsonld", "dictionary.json", "catalog.json", "licences.json", "credits.json", "data_standards.json"):
            self.assertNotIn(name, names)

    def test_every_download_is_a_published_file_with_its_size(self):
        size = {f["file"]: f["bytes"] for f in self.reg["files"]}
        for d in self.cat["dataset"]:
            dist = d["distribution"][0]
            name = dist["downloadURL"].rsplit("/data/", 1)[1]
            self.assertTrue((DATA / name).is_file(), name)
            self.assertEqual(dist["byteSize"], size[name])

    def test_the_sources_of_each_dataset_are_those_of_its_contract_record(self):
        alias = self.sources["_aliases"]
        for d in self.cat["dataset"]:
            r = self.records[d["distribution"][0]["downloadURL"].rsplit("/data/", 1)[1]]
            want = []
            for sid in r["sources"]:
                k = sid if sid in self.sources else alias.get(sid, sid)
                if dcat.source_id(k) not in want:
                    want.append(dcat.source_id(k))
            self.assertEqual(d.get("wasDerivedFrom"), want, d["identifier"])
            self.assertTrue(want, f"{d['identifier']} names no source")

    def test_each_source_says_what_the_register_says_about_its_license(self):
        nodes = {n["@id"]: n for n in self.doc["@graph"] if n.get("@type") == "prov:Entity"}
        used = {i for d in self.cat["dataset"] for i in d["wasDerivedFrom"]}
        self.assertEqual(set(nodes), used)
        for sid, s in self.sources.items():
            n = nodes.get(dcat.source_id(sid))
            if n is None or sid.startswith("_"):
                continue
            self.assertEqual(n["title"]["en"], s["name"])
            self.assertEqual(n["rights"]["label"]["en"], s["licence"], sid)

    def test_titles_and_descriptions_are_in_both_languages(self):
        for d in self.cat["dataset"]:
            for k in ("title", "description"):
                self.assertTrue(d[k]["en"] and d[k]["es"], d["identifier"])
            self.assertGreaterEqual(len(d["description"]["en"]), 16)

    def test_dates_are_iso_and_in_order(self):
        day = re.compile(r"^\d{4}-\d{2}-\d{2}$")
        for d in self.cat["dataset"]:
            self.assertRegex(d["issued"], day)
            self.assertRegex(d["modified"], day)
            self.assertLessEqual(d["issued"], d["modified"])
            if "temporal" in d:
                self.assertLessEqual(int(d["temporal"]["startDate"]), int(d["temporal"]["endDate"]))
        self.assertEqual(self.cat["modified"], max(d["modified"] for d in self.cat["dataset"]))

    def test_the_file_holds_no_e_mail_address_and_no_personal_data(self):
        raw = dcat.OUT.read_text(encoding="utf-8")
        self.assertNotRegex(raw, r"[\w.+-]+@[\w-]+\.[a-z]{2,}")
        self.assertNotIn("mailto:", raw)

    def test_the_file_is_in_its_size_tier_and_has_unix_line_ends(self):
        raw = dcat.OUT.read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertLess(len(raw), contract.TIERS[self.records[dcat.NAME]["tier"]])


class Wiring(unittest.TestCase):
    """The catalog is treated like the inventory it restates."""

    def test_it_is_written_where_the_refresh_jobs_commit(self):
        self.assertEqual(dcat.OUT.parent, DATA)
        for wf in ("rebuild.yml", "refresh-transit.yml"):
            text = (ROOT / ".github" / "workflows" / wf).read_text(encoding="utf-8")
            self.assertRegex(text, r"git add [^\n]*site/data(\s|$)", f"{wf} must commit the whole of site/data, or a refresh would leave the catalog stale")

    def test_it_is_not_listed_in_the_inventory_or_counted_as_a_published_file(self):
        self.assertIn(dcat.NAME, ledger.NOT_LISTED)
        self.assertIn("registry.json", ledger.NOT_LISTED)
        self.assertEqual(set(governance.INVENTORY), {"registry.json", dcat.NAME, "datapackage.json"})
        self.assertNotIn(dcat.NAME, {f["file"] for f in load(DATA / "registry.json")["files"]})

    def test_it_has_a_contract_record_as_a_generated_file_of_the_site(self):
        r = {x["file"]: x for x in load(SRC / "datasets.json")["datasets"]}[dcat.NAME]
        self.assertEqual((r["id"], r["domains"], r["licence_class"], r["generated"]), ("dcat", ["system.docs"], "own", True))
        self.assertTrue(r["title"]["en"] and r["title"]["es"])

    def test_the_site_serves_it_as_json_ld(self):
        cfg = load(ROOT / "site" / "staticwebapp.config.json")
        self.assertEqual(cfg["mimeTypes"][".jsonld"], "application/ld+json")
        self.assertEqual(cfg["mimeTypes"][".geojson"], "application/geo+json")

    def test_the_guide_and_the_page_point_to_it(self):
        guide = (ROOT / "docs" / "data-standards.md").read_text(encoding="utf-8")
        self.assertIn("site/data/dcat.jsonld", guide)
        self.assertIn("https://www.w3.org/TR/vocab-dcat-3/", guide)
        page = (ROOT / "site" / "governance.html").read_text(encoding="utf-8")
        self.assertIn('<a href="data/dcat.jsonld">The catalog in DCAT</a>', page)


if __name__ == "__main__":
    unittest.main()
