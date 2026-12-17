"""header.py: the header of every published data file (decision 135, step 9)."""
import json
import tempfile
import unittest
from pathlib import Path

import freshness
import header
import ledger

REC = {"file": "a.json", "domains": ["economy.jobs"], "sources": ["acs5", "osm"]}


class Header(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)

    def run_on(self, text, rec=REC, led=None, today="2026-12-15"):
        p = self.dir / rec["file"]
        p.write_bytes(text.encode("utf-8"))
        done = header.apply(log=lambda *_: None, data_dir=self.dir, records=[rec], led=led or {}, today=today)
        return done, p.read_bytes().decode("utf-8")

    def test_adds_what_is_missing_and_leaves_the_rest_byte_for_byte(self):
        body = '"years": [2020, 2.50],\n "name":"Loíza"}\n'
        done, out = self.run_on("{" + body)
        self.assertEqual(done, ["a.json"])
        self.assertEqual(out, '{"built":"2026-12-15","source_ids":["acs5","osm"],' + body)
        self.assertEqual(self.run_on(out)[0], [], "a second run changes nothing")

    def test_keeps_what_the_builder_wrote(self):
        self.assertEqual(self.run_on('{"built":"2026-01-02","sources":{"acs":{}},"v":1}')[0], [])
        out = json.loads(self.run_on('{"built":"2026-01-02","v":1}')[1])
        self.assertEqual((out["built"], out["source_ids"]), ("2026-01-02", ["acs5", "osm"]))

    def test_a_column_called_source_is_not_a_statement(self):
        self.assertIn("source_ids", json.loads(self.run_on('{"built":"2026-01-02","source":[0,0,1]}')[1]))

    def test_source_ids_follow_the_contract(self):
        for text in ('{"built":"2026-01-02","source_ids":["acs5"],"v":1}', '{"source_ids":["acs5"],"built":"2026-01-02","v":1}'):
            done, out = self.run_on(text)
            self.assertEqual(done, ["a.json"])
            self.assertEqual(out.count("source_ids"), 1, out)
            self.assertEqual(json.loads(out), {"built": "2026-01-02", "source_ids": ["acs5", "osm"], "v": 1})

    def test_built_is_the_day_the_content_last_changed(self):
        text = '{"v":1}'
        same = {"files": {"a.json": {"hash": ledger.content_hash("a.json", text.encode()), "last_updated": "2026-10-03"}}}
        self.assertEqual(json.loads(self.run_on(text, led=same)[1])["built"], "2026-10-03")
        self.assertEqual(json.loads(self.run_on('{"v":2}', led=same)[1])["built"], "2026-12-15", "new content: the day of the build")

    def test_lists_tables_keyed_by_place_and_documentation_stay_as_they_are(self):
        self.assertEqual(self.run_on('[{"v":1}]')[0], [])
        self.assertEqual(self.run_on('{"Ponce":{"v":1}}', {**REC, "file": "municipalities.json"})[0], [])
        self.assertEqual(self.run_on('{"v":1}', {**REC, "domains": ["system.docs"]})[0], [])

    def test_a_header_is_not_a_change_of_content(self):
        a, b = '{"v":1}', '{"built":"2026-12-15","source_ids":["acs5"],"v":1}'
        self.assertEqual(ledger.content_hash("a.json", a.encode()), ledger.content_hash("a.json", b.encode()))
        self.assertEqual(freshness.strip_stamps(json.loads(a)), freshness.strip_stamps(json.loads(b)))

    def test_a_published_file_compares_with_a_fresh_build(self):
        new = '{"years":[1],"v":2}'
        for old in (new, '{"built":"2026-12-15","source_ids":["acs5"],"years":[1],"v":2}'):
            self.assertTrue(header.same_text(old, new))
            self.assertEqual(header.bare(json.loads(old), like=json.loads(new)), json.loads(new))
        self.assertFalse(header.same_text('{"built":"2026-12-15","years":[1],"v":3}', new))
        self.assertFalse(header.same_text('{"built":"2026-12-15","v":1}', '{"built":"2026-12-14","v":1}'), "a builder's own date is compared")
        self.assertEqual(header.bare({"built": "a", "source_ids": [], "v": 1}), {"built": "a", "v": 1})

    def test_every_published_file_has_its_header(self):
        self.assertEqual([r["file"] for _, r, _, _ in header.pending()], [], "run python registry.py")


if __name__ == "__main__":
    unittest.main()
