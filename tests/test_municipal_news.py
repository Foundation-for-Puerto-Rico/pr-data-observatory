"""The importer of the municipal news pilot (municipal_news.py; docs/municipal-news-pilot.md)."""
import json
import unittest
from datetime import date
from pathlib import Path

import municipal_news as mn

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "news_src" / "pilot-2026-12"

# The frozen inputs and the review files hold every collected headline, with the ones left out as sensitive. They are kept out of the
# public repository, so these two classes run only where the inputs are (docs/municipal-news-pilot.md).
HAVE = (PILOT / "source" / "SNAPSHOT.json").exists()
WHY = "the frozen inputs of the news pilot are not in this checkout"


class PublishedFile(unittest.TestCase):
    """What can be checked from the published file alone."""

    def test_the_published_file_stands_on_its_own(self):
        doc = json.loads((ROOT / "site" / "data" / "municipal_news_pilot.json").read_text(encoding="utf-8"))
        self.assertEqual(len(doc["by_municipio"]), 78)
        shown = {a["id"] for v in doc["by_municipio"].values() for a in v}
        self.assertEqual(shown, set(doc["stories"]))
        self.assertEqual(doc["counts"]["eligible_stories"], len(doc["stories"]))
        for s in doc["stories"].values():
            self.assertTrue(mn.safe_url(s["url"]))
            self.assertTrue(s["topics"] and set(s["topics"]) <= set(mn.TOPICS))
            self.assertEqual((s["evidence"], s["excerpt"]), ("headline", None))
            self.assertTrue(doc["window"]["start"] <= s["day"] <= doc["window"]["end"])
        self.assertTrue(all(a["relation"] in mn.SHOWN for v in doc["by_municipio"].values() for a in v))
        self.assertTrue(all(r["status"] == "candidate" for r in doc["investments"]["records"]))
        self.assertNotIn("weather_alerts", doc)


@unittest.skipUnless(HAVE, WHY)
class Importer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((PILOT / "manifest.json").read_text(encoding="utf-8"))
        cls.public = json.loads((ROOT / "site" / "data" / "municipal_news_pilot.json").read_text(encoding="utf-8"))
        cls.decisions = json.loads((PILOT / "reports" / "decisions.json").read_text(encoding="utf-8"))

    def test_published_file_is_what_the_frozen_inputs_give(self):
        mn.build(check=True)

    def test_counts_are_counted_not_typed(self):
        c = self.manifest["counts"]
        by, records, repeated = mn.read_archive()
        self.assertEqual(c["archive_records"], records)
        self.assertEqual(c["stories"], len(by))
        self.assertEqual(c["records_merged_as_duplicates"], records - len(by))
        self.assertEqual(c["stories_seen_on_more_than_one_day"], len(repeated))
        self.assertEqual(c["eligible_stories"] + c["review_stories"] + c["excluded_stories"], c["stories"])
        self.assertEqual(sum(c["review_by_reason"].values()), c["review_stories"])
        self.assertEqual(sum(c["excluded_by_reason"].values()), c["excluded_stories"])
        self.assertEqual(c["eligible_stories"], len(self.public["stories"]))
        self.assertEqual(c["eligible_associations"], sum(len(v) for v in self.public["by_municipio"].values()))
        self.assertEqual(c["eligible_source_articles"], sum(1 + len(s["also"]) for s in self.public["stories"].values()))
        self.assertGreaterEqual(c["eligible_associations"], c["eligible_stories"])
        self.assertGreaterEqual(c["eligible_source_articles"], c["eligible_stories"])

    def test_the_snapshot_is_the_archive_not_the_range_run(self):
        rr = self.manifest["range_run"]
        self.assertEqual((rr["surfaced"], rr["possible_mentions_to_check"]), (rr["stories_file"]["surfaced"], rr["stories_file"]["review"]))
        collector = {"surfaced": 0, "review": 0}
        for d in self.decisions:
            collector[d["collector_status"]] += 1
        self.assertGreater(collector["surfaced"], rr["surfaced"])   # the archive kept receiving records after the range run
        self.assertEqual(len(self.manifest["sources"]), 35)   # 24 files of the first snapshot, the archive days of December 22 and 23, the two feed files, and the seven archive days of December 24 to 31 (there is none for December 25)
        self.assertEqual(sum(1 for f in self.manifest["sources"] if f["file"].startswith("archive/")), 30)   # December 1 to 31 without December 25, for which the collector has no file

    def test_the_collectors_feed_files_agree_with_the_archive(self):
        """data/latest.json holds the same records as the archive, and data/status.json says when each source last worked."""
        latest = json.loads((PILOT / "source" / "feed" / "latest.json").read_text(encoding="utf-8"))
        status = json.loads((PILOT / "source" / "feed" / "status.json").read_text(encoding="utf-8"))
        known = {d["id"] for d in self.decisions}
        ids = {s["id"] for v in latest["by_municipio"].values() for k in ("items", "possible") for s in v.get(k, [])}
        self.assertTrue(ids and ids <= known)
        f = self.manifest["feed"]
        self.assertTrue(f["latest"]["all_in_archive"])
        self.assertEqual(f["latest"]["surfaced_stories"], len({s["id"] for v in latest["by_municipio"].values() for s in v["items"]}))
        shown = self.public["source_status"]
        self.assertEqual(shown["updated"], status["updated"])
        self.assertEqual([x["source"] for x in shown["sources"]], [x["source"] for x in status["sources"] if x["kind"] != "official_alert"])
        for x, y in zip(shown["sources"], [x for x in status["sources"] if x["kind"] != "official_alert"]):
            self.assertEqual((x["ok"], x["partial"], x["last_ok"]), (bool(y["ok"]), bool(y["ok"] and y["error"] and not y["error"].startswith("no items in the window")), y["last_ok"]))
            self.assertNotIn("error", x)                       # the collector's error text stays in the manifest
        self.assertNotIn("weather_alerts", self.public)        # alerts expire within hours; a frozen copy would mislead

    def test_window_and_days(self):
        self.assertEqual(self.public["window"], {"start": "2026-12-01", "end": "2026-12-31", "timezone": "America/Puerto_Rico"})
        self.assertEqual(mn.local_day("2026-12-02T03:30:00+00:00"), date(2026, 12, 1))   # 11:30 p.m. on December 1 in Puerto Rico
        self.assertEqual(mn.local_day("2026-12-02T04:00:00+00:00"), date(2026, 12, 2))
        self.assertEqual([d.isoformat() for d in mn.window_of("last7")], ["2026-12-25", "2026-12-31"])
        self.assertEqual([d.isoformat() for d in mn.window_of("last14")], ["2026-12-18", "2026-12-31"])

    def test_current_exclusion_rules_apply_to_older_records(self):
        rx = mn.rules()
        self.assertEqual(mn.rule_exclusion({"title": "Asesinan a hombre a tiros en Ponce", "outlet": "X"}, rx), "sensitive_crime")
        self.assertIsNone(mn.rule_exclusion({"title": "Alcalde de Ponce anuncia mejoras a la plaza", "outlet": "X"}, rx))
        left = [d for d in self.decisions if (d["reason"] or "").startswith(("sensitive", "review_sensitive", "sports", "review_sports", "junk"))]
        self.assertTrue(left)
        self.assertFalse([d["id"] for d in left if d["id"] in self.public["stories"]])

    def test_every_story_shown_ties_to_an_observatory_theme(self):
        themes = json.loads((PILOT / "ai" / "relevance.json").read_text(encoding="utf-8"))["stories"]
        for sid, s in self.public["stories"].items():
            self.assertTrue(s["topics"], sid)
            self.assertTrue(set(s["topics"]) <= set(mn.TOPICS), sid)
            self.assertEqual(s["topics"], themes[sid]["themes"])
            self.assertEqual(themes[sid]["source_title"], s["title"], "a decision is used only for the headline it was made for")
        self.assertEqual(self.public["topics"], mn.TOPICS)
        out = [d for d in self.decisions if d["reason"] == "no_observatory_theme"]
        self.assertEqual(len(out), self.manifest["counts"]["excluded_by_reason"]["no_observatory_theme"])
        self.assertFalse([d["id"] for d in out if d["id"] in self.public["stories"]])
        self.assertFalse([p for d in out for p in d["places"] if p["shown"]])
        titles = " | ".join(d["title"] for d in out)
        self.assertIn("Lucecita", titles, "a festival's dedication is not an Observatory theme")
        self.assertIn("Correo demanda", titles, "a lawsuit is not an Observatory theme")

    def test_nothing_unresolved_or_weak_is_shown(self):
        for d in self.decisions:
            for p in d["places"]:
                if p["shown"]:
                    self.assertEqual(d["bucket"], "eligible")
                    self.assertIn(p["relation"], ("occurred_here", "affects"))
                    self.assertGreaterEqual(p["confidence"], 0.6)
        self.assertTrue(all(d["bucket"] != "eligible" for d in self.decisions if d["collector_status"] == "review"))

    def test_links_and_provenance(self):
        self.assertIsNone(mn.safe_url("javascript:alert(1)"))
        self.assertIsNone(mn.safe_url("https://a.example/x y"))
        self.assertEqual(mn.route("https://news.google.com/rss/articles/abc"), "google_news_redirect")
        by, _, _ = mn.read_archive()
        for sid, s in self.public["stories"].items():
            src = by[sid]
            self.assertEqual((s["title"], s["url"], s["outlet"], s["published"]), (src["title"], src["url"], src["outlet"], src["published"]))
            self.assertEqual(len(s["also"]), len(src["also_reported_by"]))
        self.assertEqual(self.public["evidence_level"], "headline")

    def test_overviews_cite_their_evidence(self):
        n = 0
        for g, per in self.public["overviews"].items():
            mine = {a["id"] for a in self.public["by_municipio"][g]}
            for preset, o in per.items():
                n += 1
                a, b = self.public["presets"][preset]
                inside = {i for i in mine if a <= self.public["stories"][i]["day"] <= b}
                self.assertEqual(set(o["evidence"]), inside)
                for lang in ("en", "es"):
                    for part in o[lang]["sentences"] + o[lang]["highlights"]:
                        self.assertTrue(part["cite"] and set(part["cite"]) <= inside)
        self.assertEqual(n, self.manifest["counts"]["overviews"])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE, WHY)
class Investments(unittest.TestCase):
    """The candidate investment announcements (municipal_news.investments): the frozen ledger, the review and today's rules."""

    @classmethod
    def setUpClass(cls):
        import municipal_news as MN
        cls.MN = MN
        cls.block, cls.counts = MN.investments(MN.municipios(), MN.rules())
        cls.ledger = MN.load(MN.INV / "ledger.json")["records"]
        cls.review = MN.load(MN.PILOT / "ai" / "investments_review.json")["records"]

    def test_every_ledger_record_is_shown_merged_or_left_out_with_a_reason(self):
        c = self.counts
        self.assertEqual(c["ledger_records"], len(self.ledger))
        self.assertEqual(c["announcements"] + c["records_merged_as_the_same_announcement"] + sum(c["left_out_by_reason"].values()), len(self.ledger))
        self.assertEqual(set(self.review), {x["id"] for x in self.ledger})

    def test_an_amount_is_the_headlines_own_words(self):
        by = {x["id"]: x for x in self.ledger}
        for r in self.block["records"]:
            group = [by[r["id"]]] + [x for x in self.ledger if self.review[x["id"]].get("same_as") == r["id"]]
            titles = " ".join(h["title"] for g in group for h in g["headlines"]) + " " + " ".join(g["title"] for g in group)
            for a in r["amount_text"]:
                self.assertIn(a.lower(), titles.lower(), r["id"])
            self.assertNotIn("amount_usd", r)

    def test_nothing_sensitive_and_nothing_the_review_dropped(self):
        rx = self.MN.rules()
        for r in self.block["records"]:
            self.assertIsNone(self.MN.rule_exclusion({"title": r["title"], "outlet": r["outlet"]}, rx), r["title"])
            self.assertTrue(self.review[r["id"]]["keep"])

    def test_a_changed_headline_is_not_shown_until_it_is_reviewed_again(self):
        MN = self.MN
        led = MN.load(MN.INV / "ledger.json")
        self.assertTrue(all(self.review[x["id"]]["source_title"] == x["title"] for x in led["records"]))

    def test_the_frozen_ledger_is_the_one_recorded(self):
        snap = self.MN.load(self.MN.INV / "SNAPSHOT.json")
        for f in snap["files"]:
            self.assertEqual(self.MN.sha(self.MN.INV / f["file"]), f["sha256"])
