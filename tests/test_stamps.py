"""The version stamps set at publishing (stamps.py): a changed file, or a file it loads, gets a new number; nothing else does."""
import re
import tempfile
import unittest
from pathlib import Path

import stamps

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "a.html": '<link rel="stylesheet" href="css/a.css?v=3"><script src="js/i18n.js?v=7" data-page="a"></script><script src="js/app.js?v=1"></script>',
    "b.html": '<script src="js/i18n.js?v=9" data-page="b"></script><script src="js/other.js?v=1"></script>',
    "css/a.css": "a{}",
    "js/i18n.js": "// words",
    "js/app.js": "add('js/core/lazy.js?v=2'); ['part.js?v=5'].map(f => 'js/' + f);",
    "js/other.js": "1",
    "js/part.js": "add('js/app.js?v=1')",   # loads the file that loads it
    "js/core/lazy.js": "2",
    "i18n/es.a.js": "uno", "i18n/es.a.more.js": "dos", "i18n/es.b.js": "tres",
}


class Stamps(unittest.TestCase):
    def publish(self, **changed):
        """Every stamp of the published copy, by the file that holds it and the file it names."""
        with tempfile.TemporaryDirectory() as d:
            for name, text in {**FILES, **{k.replace("__", "/").replace("_js", ".js").replace("_css", ".css"): v for k, v in changed.items()}}.items():
                p = Path(d) / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
            s = stamps.Stamps(d)
            return {(p.relative_to(d).as_posix(), n): v for p in s.text for n, v in stamps.REF.findall(s.stamped(p))}

    def moved(self, **changed):
        a, b = self.publish(), self.publish(**changed)
        return {k for k in a if a[k] != b[k]}

    def test_the_stored_numbers_do_not_count(self):
        self.assertEqual(self.moved(js__part_js="add('js/app.js?v=99')"), set())

    def test_a_changed_file_gets_a_new_number_wherever_it_is_named(self):
        self.assertEqual(self.moved(css__a_css="b{}"), {("a.html", "css/a.css")})
        self.assertEqual(self.moved(js__other_js="3"), {("b.html", "js/other.js")})

    def test_so_does_every_file_that_loads_it(self):
        self.assertEqual(self.moved(js__core__lazy_js="3"),
                         {("a.html", "js/app.js"), ("js/app.js", "js/core/lazy.js"), ("js/app.js", "part.js"), ("js/part.js", "js/app.js")})

    def test_a_changed_translation_moves_only_its_page(self):
        self.assertEqual(self.moved(**{"i18n__es.a.more_js": "otro"}), {("a.html", "js/i18n.js")})
        self.assertEqual(self.moved(**{"i18n__es.b_js": "otro"}), {("b.html", "js/i18n.js")})

    def test_a_name_without_a_file_stops_it(self):
        with self.assertRaises(SystemExit):
            self.publish(js__other_js="add('js/gone.js?v=1')")


class TheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = stamps.Stamps(ROOT / "site")
        cls.out = {p.relative_to(ROOT / "site").as_posix(): cls.s.stamped(p) for p in cls.s.text}

    def test_only_the_numbers_change(self):
        plain = lambda t: re.sub(r"\?v=\d+", "?v=", t)
        for p, text in self.s.text.items():
            self.assertEqual(plain(text.decode("utf-8")), plain(self.out[p.relative_to(ROOT / "site").as_posix()]))

    def test_each_file_has_one_number_on_the_whole_site(self):
        """So no page loads a file twice. js/i18n.js has one for each page, for that page's Spanish."""
        seen = {}
        for text in self.out.values():
            for name, v in stamps.REF.findall(text):
                if name != "js/i18n.js":
                    seen.setdefault(stamps.resolve(ROOT / "site", name), set()).add(v)
        self.assertEqual([p.name for p, v in seen.items() if len(v) > 1], [])

    def test_no_stamp_is_put_together_from_variables(self):
        for p, text in self.s.text.items():
            self.assertNotRegex(stamps.REF.sub("", text.decode("utf-8")), r"\?v=['\"`$]|\.(js|css)\?v=", f"{p.name}: write the whole name, 'js/x.js?v=1'")

    def test_publishing_sets_them_after_the_page_weights_and_before_the_upload(self):
        t = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertLess(t.index("python budget.py"), t.index("python stamps.py site"))
        self.assertLess(t.index("python stamps.py site"), t.index("static-web-apps-deploy"))


if __name__ == "__main__":
    unittest.main()
