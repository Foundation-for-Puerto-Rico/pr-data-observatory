"""The one guide of data standards says what the code does (docs/data-standards.md; decision 134, step 5).

The guide adds no rule: it states the rules the code keeps. These tests read each number and each list from the code and fail when the guide
says something else, so the guide cannot fall behind.

  python -m unittest tests.test_data_standards_guide
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402
import spending  # noqa: E402

GUIDE = (ROOT / "docs" / "data-standards.md").read_text(encoding="utf-8")
FLAT = re.sub(r"\s+", " ", GUIDE)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def number(name, pattern):
    m = re.search(pattern, read(name))
    assert m, f"{name}: {pattern} not found"
    return m.groups() if len(m.groups()) > 1 else m.group(1)


def section(title):
    start = GUIDE.index(f"\n## {title}")
    end = GUIDE.find("\n## ", start + 4)
    return re.sub(r"\s+", " ", GUIDE[start:end if end > 0 else len(GUIDE)])


class Numbers(unittest.TestCase):
    def test_the_share_of_a_margin_that_marks_an_estimate(self):
        share, small = number("site/js/core/reliability.js", r"MOE_SHARE = ([\d.]+), SMALL_COUNT = (\d+)")
        self.assertIn(f"its margin is above {float(share) * 100:.0f}% of its value", section("5. Margins of error"))
        self.assertIn(f"built on fewer than {small} counted", section("7. Small numbers"))

    def test_the_floors_of_the_datasets_with_counts_of_people(self):
        s = section("7. Small numbers")
        floor, rate = number("deaths_cause.py", r"(?m)^FLOOR, RATE_FLOOR = (\d+), (\d+)")
        self.assertIn(f"No count under {floor}. No rate from fewer than {rate} deaths.", s)
        self.assertIn("FLOOR, RATE_FLOOR = DC.FLOOR, DC.RATE_FLOOR", read("substance_deaths.py"), "deaths from substance use keep the floors of deaths by cause")
        people = number("health_conditions.py", r"(?m)^FLOOR = (\d+)")
        self.assertIn(f"No number of respondents under {people}.", s)
        loans = number("credit.py", r"(?m)^MIN_LOANS = (\d+)")
        self.assertIn(f"fewer than {loans} loans has no amount, and with fewer than {loans} decided applications no denial share", s)
        self.assertIn("fewer than 16 cases or deaths", read("cancer_types.py"))
        self.assertIn("fewer than 16 cases or deaths", s)
        self.assertIn(f"where the Observatory sets the floor itself the floor is {people}", s)
        self.assertEqual({floor, people, loans}, {"10"}, "the floors differ: the guide's sentence on the Observatory's own floor is no longer true")

    def test_the_share_of_codes_without_a_match_that_stops_the_build(self):
        self.assertIn(f"more than {contract.UNMATCHED_FAIL * 100:.0f}% of a file's area codes have no match", section("1. Identifiers"))

    def test_the_size_tiers(self):
        mb = {k: v // contract.MB for k, v in contract.TIERS.items()}
        self.assertIn(f"`small` up to {mb['small']} MB, `medium` up to {mb['medium']} MB, `large` up to {mb['large']} MB", section("9. Names of files and fields"))

    def test_the_counts_of_areas_are_those_of_the_crosswalk(self):
        units, text = json.loads(read("site/data/geo/crosswalk.json"))["units"], section("2. Geography")
        for level, word in (("municipio", "municipios"), ("barrio", "barrios"), ("tract", "census tracts"), ("block-group", "block groups")):
            self.assertIn(f"{len(units[level]):,} {word}", text)


class Lists(unittest.TestCase):
    def test_the_levels_and_the_time_types_are_those_of_the_contract(self):
        geo, time = section("2. Geography"), section("3. Time")
        for level in contract.LEVELS:
            self.assertIn(f"`{level}`", geo)
        for level in contract.KEYED_LEVELS:
            self.assertIn(f"`{level}`", geo.split("For ")[1].split(" it also says")[0])
        for t in contract.TIME_TYPES:
            self.assertIn(f"`{t}`", time)

    def test_the_value_types_are_those_the_check_accepts(self):
        types = re.findall(r"'([^']+)'", re.search(r"const VALUE_TYPES = new Set\(\[([^\]]+)\]\)", read("tests/data_standards.js")).group(1))
        self.assertEqual(len(types), 6)
        for t in types:
            self.assertIn(f"`{t}`", section("4. Units and kinds of figure"))

    def test_the_bases_and_stages_of_public_spending(self):
        money = section("8. Money")
        for word in spending.FISCAL_YEAR_BASES + spending.STAGES:
            self.assertIn(f"`{word}`", money)
        self.assertTrue(spending.DEDUP_GROUPS)

    def test_the_two_values_of_authority(self):
        for word in contract.AUTHORITY:
            self.assertIn(f"`{word}`", section("11. When two sources report the same thing"))

    def test_the_update_rhythms_of_the_catalog(self):
        import dcat
        s = section("12. The catalog")
        self.assertIn("daily, weekly, monthly, annual, or irregular for \"as needed\"", s)
        self.assertEqual(sorted(dcat.FREQUENCY.values()), ["annual", "daily", "irregular", "monthly", "weekly"])
        for term in ("dcterms:identifier", "dcterms:title", "dcat:keyword", "dcterms:issued", "dcterms:modified", "dcat:version", "dcterms:accrualPeriodicity",
                     "dcterms:temporal", "dcat:distribution", "dcat:downloadURL", "dcat:mediaType", "dcat:byteSize", "prov:wasDerivedFrom", "dcterms:rights",
                     "dcat:contactPoint"):
            self.assertIn(f"`{term}`", s)
            prefix, name = term.split(":")
            self.assertIn(dcat.CONTEXT[prefix] + name, {dcat.CONTEXT[p] + n for p, n in (v.split(":") for v in (
                x if isinstance(x, str) else x["@id"] for x in dcat.CONTEXT.values()) if ":" in v and not v.startswith("http"))}, term)


class TwelveStandards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = json.loads(read("site/data/data_standards.json"))["rules"]
        cls.table = GUIDE[GUIDE.index("\n## 13. The twelve measured standards"):]

    def test_each_measured_standard_is_in_the_guide_with_its_number_name_and_kind(self):
        self.assertEqual(len(self.rules), 12)
        for r in self.rules:
            kind = "required" if r["checked"] else "counted"
            self.assertIn(f"| {r['n']} | {r['name']['en']} | {kind} |", self.table, f"standard {r['n']} is {kind} in the check")

    def test_the_text_calls_a_standard_required_or_counted_as_the_check_does(self):
        found = re.findall(r"\*\*(required|counted)\*\*[^.|\n]*?standard (\d+)", GUIDE)
        self.assertGreaterEqual(len(found), 10)
        kinds = {r["n"]: "required" if r["checked"] else "counted" for r in self.rules}
        for kind, n in found:
            self.assertEqual(kind, kinds[int(n)], f"standard {n}")


class Paths(unittest.TestCase):
    def test_every_file_the_guide_names_exists(self):
        names = set(re.findall(r"`([\w./-]+\.(?:py|js|json|md|yml|jsonld|bin))`", GUIDE))
        self.assertGreater(len(names), 40)
        for name in sorted(names):
            where = [ROOT / name, ROOT / "site" / "js" / "core" / name, ROOT / "site" / "data" / name]
            self.assertTrue(any(p.is_file() for p in where), f"{name} is named in the guide and is not in the repository")

    def test_every_dictionary_entry_the_guide_names_exists(self):
        ids = {e["id"] for p in (ROOT / "dictionary_src" / "entries").glob("*.json") for e in json.loads(p.read_text(encoding="utf-8"))}
        for name in ("methods.std_places", "methods.std_units", "hazards.flood_zones_layer"):
            self.assertIn(f"`{name}`", GUIDE)
            self.assertIn(name, ids)

    def test_the_guides_that_send_readers_here(self):
        for name in ("docs/governance.md", "docs/data-management.md", "docs/adding-data.md", "README.md"):
            text = read(name)
            self.assertIn("docs/data-standards.md", text, name)
            for guide in sorted(set(re.findall(r"\bdocs/[\w./-]+\.md\b", text))):   # a guide named with a wrong address sends the reader nowhere
                self.assertTrue((ROOT / guide).is_file(), f"{name} names {guide}, which is not in the repository")

    def test_the_guide_names_no_person(self):
        self.assertNotRegex(GUIDE, r"[\w.+-]+@[\w-]+\.[a-z]{2,}")


if __name__ == "__main__":
    unittest.main()
