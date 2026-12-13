"""The clock on source terms (source_terms.py; docs/governance.md, rule 4.1; decision 134, step 3): a check counts for 12 months and the build
fails when one has run out; the daily watch compares each terms page with its reference and keeps a changed page in its report until a person
records a new reading; a new year of data needs a fresh check. No network: the pages are answered by a fake."""
import json
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import contract  # noqa: E402
import freshness  # noqa: E402
import governance  # noqa: E402
import source_terms as st  # noqa: E402

D = date(2026, 12, 12)
PAGE = "<html><head><title>t</title><script>var a = 1;</script><style>p{}</style></head><body><!-- note --><h1>Terms</h1><p>" + "You may use the data &amp; cite us. " * 30 + "</p></body></html>"


class Resp:
    def __init__(self, status=200, ctype="text/html; charset=utf-8", body="", headers=None):
        self.status_code, self.headers, self._body, self.encoding = status, {"Content-Type": ctype, **(headers or {})}, body.encode("utf-8"), "utf-8"

    def iter_content(self, n):
        yield self._body

    def close(self):
        pass


class Http:
    """Answers by address. A list is answered one item a call (the last one repeats); an Exception is raised; anything else is a 404."""
    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def request(self, method, url, **kw):
        self.calls.append(url)
        a = self.answers.get(url)
        if isinstance(a, list):
            a = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(a, Exception):
            raise a
        return a or Resp(404)


def src(**over):
    """A small source register: a federal source, one open with conditions, FPR's own, one with no terms page, and a library."""
    s = {
        "_aliases": {"acs": "a"},
        "a": {"kind": "data", "name": "Source A", "licence_class": "open", "licence_url": "https://a.example/terms#reuse", "verified": {"date": "2026-10-03", "status": "link-works"}},
        "b": {"kind": "data", "name": "Source B", "licence_class": "open-with-conditions", "licence_url": "https://b.example/licence", "verified": {"date": "2026-12-11", "status": "verified"}},
        "c": {"kind": "data", "name": "FPR", "licence_class": "own", "licence_url": "https://fpr.example/", "verified": {"date": "2026-11-01", "status": "verified"}},
        "d": {"kind": "data", "name": "Source D", "licence_class": "unstated", "licence_url": "", "verified": {"date": "2026-11-20", "status": "link-works-licence-unclear"}},
        "lib": {"kind": "software", "name": "A library", "licence_url": "https://lib.example/LICENSE"},
    }
    for k, v in over.items():
        s[k] = {**s[k], **v}
    return s


REG = {"licences": {"by": {"name": "A license", "url": "https://b.example/licence", "read": "2026-12-11"}, "x": {"name": "Other terms", "url": "https://x.example/t", "read": "2026-12-11"}}}


class Clock(unittest.TestCase):
    def test_a_check_runs_out_the_same_day_twelve_months_later(self):
        self.assertEqual(st.runs_out(date(2026, 10, 3)), date(2027, 10, 3))
        self.assertEqual(st.runs_out(date(2028, 2, 29)), date(2029, 2, 28), "a day the month does not have becomes the 28th")
        self.assertEqual(st.runs_out(date(2026, 12, 31), 2), date(2027, 2, 28))
        self.assertEqual(st.runs_out(date(2026, 11, 30), 1), date(2026, 12, 30))
        self.assertEqual(st.MONTHS, 12)

    def test_the_states_of_a_check(self):
        row = lambda today: {r["id"]: r for r in st.clock(src(), REG, today)}["a"]
        self.assertEqual(row(D)["state"], "ok")
        self.assertEqual((row(D)["due"], row(D)["left"]), ("2027-10-03", 295))
        self.assertEqual(row(date(2027, 8, 3))["state"], "ok", "61 days before")
        self.assertEqual(row(date(2027, 8, 4))["state"], "soon", "60 days before")
        self.assertEqual(row(date(2027, 10, 3))["state"], "soon", "the last day it counts")
        self.assertEqual(row(date(2027, 10, 4))["state"], "out")
        none = {r["id"]: r for r in st.clock(src(a={"verified": {}}), REG, D)}["a"]
        self.assertEqual((none["state"], none["due"]), ("none", None))

    def test_the_clock_covers_every_data_source_and_every_license_of_the_register(self):
        rows = st.clock(src(), REG, D)
        self.assertEqual([(r["what"], r["id"]) for r in rows], [("source", "a"), ("source", "b"), ("source", "c"), ("source", "d"), ("licence", "by"), ("licence", "x")])

    def test_a_check_that_has_run_out_is_an_error_and_one_that_runs_out_soon_a_warning(self):
        self.assertEqual(st.clock_problems(src(), REG, D), [])
        soon = st.clock_problems(src(), REG, date(2027, 9, 1))
        self.assertEqual([(sev, i) for sev, f, i, m in soon], [("warn", "a")])
        self.assertIn("runs out on 2027-10-03 (32 days)", soon[0][3])
        out = st.clock_problems(src(), REG, date(2027, 12, 12))
        self.assertEqual(sorted((sev, f, i) for sev, f, i, m in out),
                         [("error", "licences.json", "by"), ("error", "licences.json", "x"), ("error", "sources.json", "a"), ("error", "sources.json", "b"), ("error", "sources.json", "c"), ("error", "sources.json", "d")])
        msg = {i: m for sev, f, i, m in out}
        self.assertIn("last checked on 2026-10-03, more than 12 months ago", msg["a"])
        self.assertIn("python source_terms.py --renew a --found", msg["a"])
        self.assertIn("python source_terms.py --read by", msg["by"])

    def test_a_source_with_no_check_a_date_in_the_future_or_an_unknown_status_is_an_error(self):
        p = st.clock_problems(src(a={"verified": None}), REG, D)
        self.assertEqual([(sev, i) for sev, f, i, m in p], [("error", "a")])
        self.assertIn("has no check", p[0][3])
        p = st.clock_problems(src(a={"verified": {"date": "2026-12-13", "status": "verified"}}), REG, D)
        self.assertIn("in the future", p[0][3])
        p = st.clock_problems(src(a={"verified": {"date": "2026-10-03", "status": "looked"}}), REG, D)
        self.assertIn("is not one of", p[0][3])
        p = st.clock_problems(src(a={"verified": {"date": "12/10/2026", "status": "verified"}}), REG, D)
        self.assertIn("has no check", p[0][3], "a date that is not a date is no check")

    def test_from_13_december_2026_a_check_says_what_the_reading_found(self):
        today = date(2027, 1, 20)
        self.assertEqual(st.clock_problems(src(a={"verified": {"date": "2026-12-12", "status": "link-works"}}), REG, today), [], "an older check may say only that the link worked")
        p = st.clock_problems(src(a={"verified": {"date": "2026-12-13", "status": "link-works"}}), REG, today)
        self.assertEqual([(sev, i) for sev, f, i, m in p], [("error", "a")])
        self.assertIn("not only that the link answers", p[0][3])
        for status in list(st.READINGS.values()) + ["unreachable"]:
            self.assertEqual(st.clock_problems(src(a={"verified": {"date": "2027-01-15", "status": status}}), REG, today), [], status)
        self.assertEqual(st.READ_FROM, "2026-12-13")
        for found, status in st.READINGS.items():
            self.assertIn(status, st.STATUSES, found)
            self.assertIn(status, governance.CHECKS, "the page has a label for it")


class Pages(unittest.TestCase):
    def test_the_addresses_on_watch(self):
        want = st.pages(src(), REG)
        self.assertEqual(want, {"https://a.example/terms": ["a"], "https://b.example/licence": ["b", "licence:by"], "https://x.example/t": ["licence:x"]},
                         "the part after # is left out, FPR's own page and a library's are not watched, a license of the register is")
        self.assertEqual(st.no_page(src()), ["d"])

    def test_every_address_needs_its_record(self):
        ok = {"pages": {"https://a.example/terms": {"taken": "2026-12-12", "kind": "text", "mark": "abc", "size": 900},
                        "https://b.example/licence": {"taken": "2026-12-12", "watch": False, "why": "The server refuses programs."},
                        "https://x.example/t": {"taken": "2026-12-12", "kind": "file", "mark": "120 bytes", "size": 120}}}
        self.assertEqual(st.page_problems(src(), REG, ok), [])
        bad = json.loads(json.dumps(ok))
        del bad["pages"]["https://a.example/terms"]
        bad["pages"]["https://b.example/licence"].pop("why")
        bad["pages"]["https://x.example/t"]["size"] = "120"
        bad["pages"]["https://gone.example/"] = {"taken": "2026-12-12", "kind": "text", "mark": "x", "size": 700}
        msgs = dict(st.page_problems(src(), REG, bad))
        self.assertIn("has no reference", msgs["https://a.example/terms"])
        self.assertIn("gives no reason", msgs["https://b.example/licence"])
        self.assertIn("needs 'kind'", msgs["https://x.example/t"])
        self.assertIn("no data source or license names this address", msgs["https://gone.example/"])
        self.assertTrue(st.page_problems(src(), REG, {}))
        ok["pages"]["https://a.example/terms"]["taken"] = "yesterday"
        self.assertIn("needs 'taken'", dict(st.page_problems(src(), REG, ok))["https://a.example/terms"])

    def test_the_words_of_a_page_not_its_markup(self):
        a = st.readable("<html><head><title>x</title><script>var t = Date.now();</script></head><body><h1>Terms</h1>\n<p>Use   it &amp; cite us.</p><!-- 12:00 --></body></html>")
        self.assertEqual(a, "Terms Use it & cite us.")
        b = st.readable("<body><div class='n' data-t='77'><h1>Terms</h1><p>Use it &amp; cite us.</p></div><script>x=2</script><style>h1{color:red}</style></body>")
        self.assertEqual(st.mark_of(a), st.mark_of(b), "a new script, style or attribute is not a change of the terms")
        self.assertNotEqual(st.mark_of(a), st.mark_of(a.replace("cite", "credit")))
        self.assertEqual(len(st.mark_of(a)), 16)

    def test_what_a_page_says_now(self):
        h = Http({"https://a.example/terms": Resp(body=PAGE), "https://pdf.example/t.pdf": Resp(ctype="application/pdf", headers={"Content-Length": "200827"}),
                  "https://pdf.example/nosize.pdf": Resp(ctype="application/pdf"), "https://app.example/": Resp(body="<html><body><div id=app></div><script>go()</script></body></html>"),
                  "https://no.example/": Resp(403, body="Access Denied")})
        kind, mark, size = st.look(h, "https://a.example/terms")
        self.assertEqual((kind, mark, size), ("text", st.mark_of(st.readable(PAGE)), len(st.readable(PAGE))))
        self.assertEqual(st.look(h, "https://pdf.example/t.pdf"), ("file", "200827 bytes", 200827))
        for u, word in (("https://pdf.example/nosize.pdf", "whose size the server does not give"), ("https://app.example/", "too little text"), ("https://no.example/", "HTTP 403"), ("https://none.example/", "HTTP 404")):
            with self.assertRaises(st.PageError) as e:
                st.look(h, u)
            self.assertIn(word, str(e.exception))

    def test_why_a_page_cannot_be_compared(self):
        self.assertIn("refuses programs (HTTP 403)", st.why_not(st.PageError("HTTP 403")))
        self.assertIn("answered HTTP 404", st.why_not(st.PageError("HTTP 404")))
        self.assertIn("too little text", st.why_not(st.PageError("too little text (0 characters): a script draws the page")))
        self.assertIn("size the server does not give", st.why_not(st.PageError("a file (application/pdf) whose size the server does not give")))
        self.assertIn("certificate", st.why_not(Exception("ProbeError: SSLError: certificate verify failed")))
        self.assertIsNone(st.why_not(Exception("ReadTimeout: timed out")), "a server that is slow today may answer tomorrow")
        self.assertIsNone(st.why_not(st.PageError("HTTP 503")))

    def test_a_reference_is_taken_from_two_readings_that_agree(self):
        h = Http({"u": Resp(body=PAGE)})
        r = st.take(h, "u", D, pause=0)
        self.assertEqual(r, {"taken": "2026-12-12", "kind": "text", "mark": st.mark_of(st.readable(PAGE)), "size": len(st.readable(PAGE))})
        self.assertEqual(len(h.calls), 2)
        h = Http({"u": [Resp(body=PAGE), Resp(body=PAGE.replace("cite", "CITE"))]})
        r = st.take(h, "u", D, pause=0)
        self.assertEqual((r["watch"], "changes between two readings" in r["why"]), (False, True))
        self.assertEqual(st.take(Http({"u": Resp(403)}), "u", D, pause=0)["watch"], False)
        with self.assertRaises(Exception):
            st.take(Http({"u": Exception("ReadTimeout")}), "u", D, pause=0)


def ref_of(body=PAGE):
    t = st.readable(body)
    return {"taken": "2026-12-12", "kind": "text", "mark": st.mark_of(t), "size": len(t)}


class Watch(unittest.TestCase):
    WANT = {"https://a.example/terms": ["a"], "https://b.example/licence": ["b", "licence:by"], "https://x.example/t": ["licence:x"], "https://n.example/": ["n"]}

    def have(self):
        return {"https://a.example/terms": ref_of(), "https://b.example/licence": ref_of(), "https://x.example/t": {"taken": "2026-12-12", "watch": False, "why": "refused"}}

    def test_a_page_that_says_the_same_is_not_reported(self):
        h, state = Http({"https://a.example/terms": Resp(body=PAGE), "https://b.example/licence": Resp(body=PAGE)}), {}
        res = st.watch(self.WANT, self.have(), h, state, D)
        self.assertEqual((res["same"], res["changed"], res["failed"], res["unwatched"], res["missing"], res["left"]), (2, [], [], 1, 1, 0))
        self.assertEqual(sorted(h.calls), ["https://a.example/terms", "https://b.example/licence"], "a page that is not compared is not asked for")
        self.assertEqual(state["https://a.example/terms"], {"checked": "2026-12-12"})

    def test_a_changed_page_stays_in_the_report_until_its_reference_is_taken_again(self):
        new = PAGE.replace("cite us", "ask us first")
        h, state, have = Http({"https://a.example/terms": Resp(body=new), "https://b.example/licence": Resp(body=PAGE)}), {}, self.have()
        res = st.watch(self.WANT, have, h, state, D)
        self.assertEqual(len(res["changed"]), 1)
        c = res["changed"][0]
        self.assertEqual((c["address"], c["ids"], c["taken"], c["new"]), ("https://a.example/terms", ["a"], "2026-12-12", True))
        self.assertIn(st.mark_of(st.readable(new)), c["now"])
        res2 = st.watch(self.WANT, have, h, state, date(2026, 12, 13))
        self.assertEqual([(c["address"], c["new"]) for c in res2["changed"]], [("https://a.example/terms", False)], "the next day it is still listed, and is no longer news")
        newer = new.replace("ask us first", "pay us first")
        h.answers["https://a.example/terms"] = Resp(body=newer)
        self.assertTrue(st.watch(self.WANT, have, h, state, date(2026, 12, 14))["changed"][0]["new"], "a second change is news again")
        have["https://a.example/terms"] = ref_of(newer)   # a person read it and took the reference again
        res4 = st.watch(self.WANT, have, h, state, date(2026, 12, 15))
        self.assertEqual((res4["changed"], res4["same"]), ([], 2))
        self.assertNotIn("seen", state["https://a.example/terms"])

    def test_a_page_that_cannot_be_read_is_tried_again_and_is_news_once(self):
        h, state = Http({"https://a.example/terms": Resp(503), "https://b.example/licence": Exception("ReadTimeout")}), {}
        res = st.watch(self.WANT, self.have(), h, state, D)
        self.assertEqual(sorted((f["address"], f["error"], f["since"], f["new"]) for f in res["failed"]),
                         [("https://a.example/terms", "HTTP 503", "2026-12-12", True), ("https://b.example/licence", "ReadTimeout", "2026-12-12", True)])
        self.assertEqual(res["changed"], [], "a server that is down has not changed its terms")
        res2 = st.watch(self.WANT, self.have(), h, state, date(2026, 12, 13))
        self.assertEqual([(f["since"], f["new"]) for f in res2["failed"]], [("2026-12-12", False)] * 2)
        h.answers = {"https://a.example/terms": Resp(body=PAGE), "https://b.example/licence": Resp(body=PAGE)}
        res3 = st.watch(self.WANT, self.have(), h, state, date(2026, 12, 14))
        self.assertEqual((res3["failed"], res3["same"]), ([], 2))
        self.assertNotIn("failing_since", state["https://a.example/terms"])

    def test_a_notice_in_place_of_the_page_is_a_failure_not_a_change(self):
        h = Http({"https://a.example/terms": Resp(body="<html><body>Access Denied</body></html>"), "https://b.example/licence": Resp(body=PAGE)})
        res = st.watch(self.WANT, self.have(), h, {}, D)
        self.assertEqual((len(res["failed"]), res["changed"]), (1, []))
        self.assertIn("too little text", res["failed"][0]["error"])

    def test_the_run_stops_at_its_time_budget_and_starts_with_the_pages_checked_longest_ago(self):
        h = Http({"https://a.example/terms": Resp(body=PAGE), "https://b.example/licence": Resp(body=PAGE)})
        state = {"https://a.example/terms": {"checked": "2026-12-11"}, "https://b.example/licence": {"checked": "2026-12-10"}, "https://old.example/": {"checked": "2026-01-01"}}
        ticks = iter([0, 0, 500, 500, 500])
        res = st.watch(self.WANT, self.have(), h, state, D, budget_s=480, now=lambda: next(ticks))
        self.assertEqual(h.calls, ["https://b.example/licence"], "the page checked longest ago goes first")
        self.assertEqual((res["same"], res["left"]), (1, 1))
        self.assertNotIn("https://old.example/", state, "what is kept of an address nobody names any more is dropped")
        h2 = Http(h.answers)
        st.watch(self.WANT, self.have(), h2, state, date(2026, 12, 13))
        self.assertEqual(h2.calls[0], "https://a.example/terms", "the page left out is first the next day")


class Report(unittest.TestCase):
    def test_the_report_names_what_to_read_again(self):
        res = {"changed": [{"address": "https://a.example/terms", "ids": ["a", "licence:by"], "taken": "2026-12-12", "was": "abc (900)", "now": "def (950)", "new": True}],
               "failed": [{"address": "https://x.example/t", "ids": ["licence:x"], "error": "HTTP 503", "since": "2027-01-02", "new": False}], "same": 60, "left": 2, "unwatched": 18, "missing": 0}
        md = st.report(res, st.clock(src(), REG, date(2027, 9, 1)), src(), REG)
        for part in ("## Source terms", "### Terms pages that changed: read them again", "| https://a.example/terms | Source A (`a`); A license (license) | 2026-12-12 | abc (900) | def (950) |",
                     "python source_terms.py --renew ID --found verified|stated|unclear", "### Terms pages that could not be read (tried again next time)",
                     "- https://x.example/t (Other terms (license)), failing since 2027-01-02: HTTP 503", "### Checks that have run out or run out within 60 days",
                     "- Source A (`a`, source): checked 2026-10-03, runs out on 2027-10-03",
                     "Terms pages: 60 unchanged, 1 changed, 1 could not be read, 2 left for the next run, 18 not compared by a program"):
            self.assertIn(part, md)
        quiet = st.report({"changed": [], "failed": [], "same": 66, "left": 0, "unwatched": 18, "missing": 0}, st.clock(src(), REG, D), src(), REG)
        self.assertEqual(quiet.count("###"), 0)
        self.assertIn("Terms pages: 66 unchanged, 0 changed", quiet)
        late = st.report({"changed": [], "failed": [], "same": 0, "left": 0, "unwatched": 0, "missing": 0}, st.clock(src(), REG, date(2027, 10, 4)), src(), REG)
        self.assertIn("**ran out on 2027-10-03**: the build fails", late)


class Registers(unittest.TestCase):
    """--renew, --read, --record and --accept on a copy of the registers."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "dictionary_src").mkdir()
        st._save(self.tmp / "dictionary_src" / "sources.json", src())
        st._save(self.tmp / "dictionary_src" / "licences.json", REG)
        self.http = Http({"https://a.example/terms": Resp(body=PAGE), "https://b.example/licence": Resp(body=PAGE.replace("cite", "credit")), "https://x.example/t": Resp(403)})
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self._sleep, st.time.sleep = st.time.sleep, lambda s: None
        self.addCleanup(setattr, st.time, "sleep", self._sleep)
        self.load = lambda f: json.loads((self.tmp / "dictionary_src" / f).read_text(encoding="utf-8"))

    def test_record_takes_what_is_missing_and_says_why_a_page_is_not_compared(self):
        self.assertEqual(st.record([], D, self.http, self.tmp, log=lambda s: None), 0)
        ref = self.load("terms_pages.json")
        self.assertEqual(sorted(ref["pages"]), ["https://a.example/terms", "https://b.example/licence", "https://x.example/t"])
        self.assertEqual(ref["pages"]["https://a.example/terms"], ref_of())
        self.assertEqual(ref["pages"]["https://x.example/t"]["watch"], False)
        self.assertEqual(st.page_problems(self.load("sources.json"), self.load("licences.json"), ref), [])
        self.assertTrue(ref["_about"])
        n = len(self.http.calls)
        st.record([], D, self.http, self.tmp, log=lambda s: None)
        self.assertEqual(len(self.http.calls), n, "nothing is missing, so nothing is read")
        with self.assertRaises(SystemExit):
            st.record(["https://other.example/"], D, self.http, self.tmp, log=lambda s: None)

    def test_renew_dates_the_check_says_what_was_found_and_takes_the_reference_again(self):
        st.record([], D, self.http, self.tmp, log=lambda s: None)
        self.http.answers["https://a.example/terms"] = Resp(body=PAGE.replace("cite us", "ask us first"))
        day = date(2027, 3, 5)
        self.assertEqual(st.renew(["a"], "unclear", day, self.http, self.tmp, log=lambda s: None), 0)
        s, ref = self.load("sources.json"), self.load("terms_pages.json")
        self.assertEqual(s["a"]["verified"], {"date": "2027-03-05", "status": "link-works-licence-unclear"})
        self.assertEqual(s["b"]["verified"], {"date": "2026-12-11", "status": "verified"}, "the other sources keep their checks")
        self.assertEqual(ref["pages"]["https://a.example/terms"], ref_of(PAGE.replace("cite us", "ask us first")) | {"taken": "2027-03-05"})
        self.assertEqual(ref["pages"]["https://b.example/licence"]["taken"], "2026-12-12")
        raw = (self.tmp / "dictionary_src" / "sources.json").read_bytes()
        self.assertTrue(raw.endswith(b"}\n") and b"\r" not in raw and raw.startswith(b"{\n \""), "the register keeps its format")
        for bad in ((["a"], "link-works"), (["a"], None), (["lib"], "verified"), (["nobody"], "verified")):
            with self.assertRaises(SystemExit):
                st.renew(*bad, day, self.http, self.tmp, log=lambda s: None)
        st.renew(["c", "d"], "verified", day, self.http, self.tmp, log=lambda s: None)   # FPR's own, and a source with no terms page: dated, nothing to take
        self.assertEqual(self.load("sources.json")["d"]["verified"], {"date": "2027-03-05", "status": "verified"})

    def test_read_dates_a_license_of_the_register(self):
        st.record([], D, self.http, self.tmp, log=lambda s: None)
        day = date(2027, 6, 1)
        st.read_again(["by"], day, self.http, self.tmp, log=lambda s: None)
        self.assertEqual(self.load("licences.json")["licences"]["by"]["read"], "2027-06-01")
        self.assertEqual(self.load("licences.json")["licences"]["x"]["read"], "2026-12-11")
        self.assertEqual(self.load("terms_pages.json")["pages"]["https://b.example/licence"]["taken"], "2027-06-01")
        with self.assertRaises(SystemExit):
            st.read_again(["nothing"], day, self.http, self.tmp, log=lambda s: None)

    def test_a_page_that_refuses_this_computer_keeps_its_record_and_accept_copies_the_daily_checks_reading(self):
        st.record([], D, self.http, self.tmp, log=lambda s: None)
        st.accept("https://x.example/t", "0123456789abcdef", "8137", D, self.tmp, log=lambda s: None)
        rec = self.load("terms_pages.json")["pages"]["https://x.example/t"]
        self.assertEqual((rec["kind"], rec["mark"], rec["size"], rec["note"]), ("text", "0123456789abcdef", 8137, st.BY_THE_CHECK))
        said = []
        self.assertEqual(st.record(["https://x.example/t"], date(2027, 1, 1), self.http, self.tmp, log=said.append), 0)   # 403 here: not a failure
        self.assertEqual(self.load("terms_pages.json")["pages"]["https://x.example/t"], rec, "the daily check's reference is not replaced by 'not compared'")
        self.assertIn("--accept ADDRESS MARK SIZE", said[0])
        sources = self.load("sources.json")
        sources["a"]["licence_url"] = "https://x.example/t"
        st._save(self.tmp / "dictionary_src" / "sources.json", sources)
        st.renew(["a"], "verified", date(2027, 1, 1), self.http, self.tmp, log=lambda s: None)
        self.assertEqual(self.load("sources.json")["a"]["verified"]["date"], "2027-01-01", "the reading is recorded")
        self.assertEqual(self.load("terms_pages.json")["pages"]["https://x.example/t"], rec, "and the reference waits for --accept")
        self.assertNotIn("https://a.example/terms", self.load("terms_pages.json")["pages"], "the record of an address no source names any more is removed")
        self.http.answers["https://x.example/t"] = Exception("ReadTimeout")
        self.assertEqual(st.record(["https://x.example/t"], date(2027, 1, 2), self.http, self.tmp, log=lambda s: None), 1, "a timeout is a failure")
        self.assertEqual(self.load("terms_pages.json")["pages"]["https://x.example/t"]["mark"], "0123456789abcdef", "and the record stays as it was")
        self.http.answers["https://x.example/t"] = Resp(body=PAGE)   # the server answers this computer again: the reference is this computer's reading
        st.record(["https://x.example/t"], date(2027, 1, 3), self.http, self.tmp, log=lambda s: None)
        self.assertEqual(self.load("terms_pages.json")["pages"]["https://x.example/t"], ref_of() | {"taken": "2027-01-03"})
        for bad in (("https://other.example/", "abc", "10"), ("https://x.example/t", "abc", "ten")):
            with self.assertRaises(SystemExit):
                st.accept(*bad, D, self.tmp, log=lambda s: None)

    def test_the_daily_run_counts_what_is_new_today(self):
        st.record([], D, self.http, self.tmp, log=lambda s: None)
        state = {}
        md, news, res = st.daily(self.http, state, D, self.tmp)
        self.assertEqual((news, res["same"], res["unwatched"]), (0, 2, 1))
        self.assertIn("Terms pages: 2 unchanged", md)
        self.http.answers["https://a.example/terms"] = Resp(body=PAGE.replace("cite us", "ask us first"))
        self.http.answers["https://b.example/licence"] = Resp(500)
        self.assertEqual(st.daily(self.http, state, date(2026, 12, 13), self.tmp)[1], 2, "a page that changed and a page that started failing")
        self.assertEqual(st.daily(self.http, state, date(2026, 12, 14), self.tmp)[1], 0, "the same two the next day are not news")
        md, news, _ = st.daily(self.http, state, date(2027, 8, 4), self.tmp)
        self.assertEqual(news, 1, "source a enters the 60 days before its check runs out")
        self.assertIn("Source A (`a`, source): checked 2026-10-03, runs out on 2027-10-03", md)
        self.assertEqual(st.daily(self.http, state, date(2027, 8, 5), self.tmp)[1], 0)
        self.assertEqual(state["due"], ["source:a"])


class NewYear(unittest.TestCase):
    OLD = {"datasets": [{"file": "f.json", "time": {"last": 2024}, "sources": ["acs", "c"]}, {"file": "g.json", "time": {"last": 2024}, "sources": ["c"]},
                        {"file": "h.json", "time": {"last": None}, "sources": ["b"]}, {"file": "k.json", "time": {"last": 2025}, "sources": ["b"]}]}

    def new(self, **last):
        d = json.loads(json.dumps(self.OLD))
        for r in d["datasets"]:
            if r["file"][0] in last:
                r["time"]["last"] = last[r["file"][0]]
        return d

    def test_a_year_moves_only_forward_and_a_new_file_has_not_moved(self):
        new = self.new(f=2025, k=2024, h=2026)
        new["datasets"].append({"file": "new.json", "time": {"last": 2026}, "sources": ["a"]})
        self.assertEqual(st.moved(self.OLD, new), {"f.json": (2024, 2025)})
        self.assertEqual(st.moved(self.OLD, self.OLD), {})

    def test_a_new_year_needs_a_reading_of_a_sources_terms_from_the_last_30_days(self):
        new = self.new(f=2025)
        p = st.vintage_problems(self.OLD, new, src(), D)
        self.assertEqual([f for f, m in p], ["f.json"])
        self.assertIn("now reaches 2025 (was 2024)", p[0][1])
        self.assertIn("a (2026-10-03)", p[0][1], "the source is found through its alias, and FPR's own source is not asked for")
        self.assertNotIn("c (", p[0][1])
        fresh = src(a={"verified": {"date": "2026-11-12", "status": "verified"}})
        self.assertEqual(st.vintage_problems(self.OLD, new, fresh, D), [], "30 days before")
        self.assertTrue(st.vintage_problems(self.OLD, new, src(a={"verified": {"date": "2026-11-11", "status": "verified"}}), D), "31 days before")
        self.assertTrue(st.vintage_problems(self.OLD, new, src(a={"verified": {"date": "2026-12-12", "status": "link-works"}}), D), "a link that answers is not a reading")
        self.assertEqual(st.VINTAGE_DAYS, 30)

    def test_a_file_of_fprs_own_work_needs_nothing_and_no_move_needs_nothing(self):
        self.assertEqual(st.vintage_problems(self.OLD, self.new(g=2025), src(), D), [])
        self.assertEqual(st.vintage_problems(self.OLD, self.OLD, src(), D), [])

    def test_the_tests_workflow_runs_the_check_against_main(self):
        yml = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn("git fetch --no-tags --depth=1 origin main", yml)
        self.assertIn("python source_terms.py --vintage FETCH_HEAD", yml)
        self.assertNotIn("TEMPORARY", yml)
        self.assertIn("python source_terms.py --renew ID", (ROOT / ".github" / "workflows" / "rebuild.yml").read_text(encoding="utf-8"))


class TheRegisters(unittest.TestCase):
    """The Observatory's own registers. Nothing here depends on today's date: contract.py runs the clock itself."""
    @classmethod
    def setUpClass(cls):
        cls.sources = json.loads((ROOT / "dictionary_src" / "sources.json").read_text(encoding="utf-8"))
        cls.reg = json.loads((ROOT / "dictionary_src" / "licences.json").read_text(encoding="utf-8"))
        cls.ref = json.loads(st.PAGES.read_text(encoding="utf-8"))

    def test_every_terms_page_has_its_record_and_no_record_is_left_over(self):
        self.assertEqual(st.page_problems(self.sources, self.reg, self.ref), [])
        want = st.pages(self.sources, self.reg)
        self.assertEqual(sorted(self.ref["pages"]), sorted(want))
        self.assertEqual(list(self.ref["pages"]), sorted(self.ref["pages"]), "the records are kept in the order of their addresses")
        for u, r in self.ref["pages"].items():
            if r.get("watch") is not False and r["kind"] == "text":
                self.assertGreaterEqual(r["size"], st.MIN_CHARS, u)
                self.assertRegex(r["mark"], r"^[0-9a-f]{16}$", u)

    def test_every_data_source_has_a_dated_check_with_a_known_status(self):
        for sid, s in st.data_sources(self.sources).items():
            v = s.get("verified") or {}
            self.assertRegex(v.get("date") or "", r"^\d{4}-\d{2}-\d{2}$", sid)
            self.assertIn(v.get("status"), st.STATUSES, sid)
            if v["date"] >= st.READ_FROM:
                self.assertIn(v["status"], list(st.READINGS.values()) + ["unreachable"], f"{sid}: a check from {st.READ_FROM} on says what the reading found")

    def test_the_contract_runs_the_clock(self):
        src_ = {k: v for k, v in self.sources.items() if k != "_aliases"}
        latest = max(s["verified"]["date"] for s in st.data_sources(src_).values())
        on = lambda day: [p for p in contract.validate_terms(src_, today=day) if p[0] == "error"]
        self.assertEqual(on(date.fromisoformat(latest)), [], "on the day of the latest check nothing has run out")
        oldest = min(s["verified"]["date"] for s in st.data_sources(src_).values())
        late = on(st.runs_out(date.fromisoformat(oldest)).replace(day=28) if False else date.fromordinal(st.runs_out(date.fromisoformat(oldest)).toordinal() + 1))
        self.assertTrue(any(f == "sources.json" and "more than 12 months ago" in m for sev, f, i, m in late), "the day after the oldest check runs out, the build fails")
        missing = contract.validate_terms(src_, today=date.fromisoformat(latest), ref={"pages": {}})
        self.assertEqual(sum(1 for p in missing if p[1] == "terms_pages.json"), len(st.pages(src_, self.reg)))
        self.assertIn("validate_terms(src)", (ROOT / "contract.py").read_text(encoding="utf-8").split("def validate_all")[1])

    def test_the_summary_for_the_page_counts_the_clock_and_the_watch(self):
        so = governance.summary()["sources"]
        self.assertEqual(so["clock"]["months"], st.MONTHS)
        self.assertEqual(so["clock"]["warn_days"], st.WARN_DAYS)
        self.assertEqual(sum(so["clock"]["by_day"].values()) + so["clock"]["none"], so["data"])
        self.assertEqual(list(so["clock"]["by_day"]), sorted(so["clock"]["by_day"]))
        w, pg = so["watch"], self.ref["pages"]
        self.assertEqual(w["pages"], len(pg))
        self.assertEqual(w["not_compared"], sum(1 for r in pg.values() if r.get("watch") is False))
        self.assertEqual(w["compared"] + w["not_compared"], w["pages"])
        self.assertEqual(w["no_page"], len(st.no_page(self.sources)))


class Daily(unittest.TestCase):
    """freshness.py runs the check of source terms each morning and adds it to its report."""
    def test_the_part_is_left_out_on_request_and_a_failure_does_not_stop_the_run(self):
        self.assertEqual(freshness.source_terms_part({}, D, skip=True), ("", 0, None))

        class Broken:
            def request(self, *a, **k):
                raise RuntimeError("no network")
        state = {}
        md, news, res = freshness.source_terms_part(state, D, http=Broken())
        self.assertIn("## Source terms", md)
        self.assertIn("_terms", state)
        self.assertEqual(res["same"], 0)
        self.assertEqual(len(res["failed"]) + res["left"], sum(1 for r in json.loads(st.PAGES.read_text(encoding="utf-8"))["pages"].values() if r.get("watch") is not False))
        real, st.daily = st.daily, lambda *a, **k: (_ for _ in ()).throw(ValueError("a register does not parse"))
        try:
            md, news, res = freshness.source_terms_part({}, D, http=Broken())
        finally:
            st.daily = real
        self.assertEqual((news, res), (0, None))
        self.assertIn("could not run: ValueError", md)

    def test_the_freshness_program_and_its_guide_name_the_part(self):
        code = (ROOT / "freshness.py").read_text(encoding="utf-8")
        self.assertIn("terms_md, terms_news, terms = source_terms_part(state, today", code)
        self.assertIn("+ terms_news", code, "a changed terms page notifies whoever watches the issue")
        doc = (ROOT / "docs" / "automation.md").read_text(encoding="utf-8")
        for word in ("source_terms.py", "dictionary_src/terms_pages.json", "terms page"):
            self.assertIn(word, doc)


if __name__ == "__main__":
    unittest.main()
