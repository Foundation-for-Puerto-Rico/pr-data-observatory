"""The version stamps of the site's scripts and styles (`js/app.js?v=12`), set from the content of the files.

    python stamps.py site             write the stamps into the published copy (pages.yml, right before the upload)
    python stamps.py site --check     say whether every stamped file exists; writes nothing (tests.yml)

A stamp makes a browser fetch a file again after the file changes. Nobody raises a number by hand: publishing replaces
every `?v=<number>` in the pages and scripts with a number worked out from the file it names and every file that file
loads. The stored numbers mean nothing and stay as they are (docs/generated-files.md, "Version stamps").
The Spanish bundles take the stamp of js/i18n.js on their page, so there it covers the bundles of that page too.
"""
import hashlib
import re
import sys
from pathlib import Path

REF = re.compile(r"([\w./-]+\.(?:js|css))\?v=(\d+)")
SCRIPT = re.compile(r"<script\b[^>]*\bsrc=\"js/i18n\.js\?v=\d+\"[^>]*>")
PAGE = re.compile(r"data-page=\"(\w+)\"")
FOLDERS = ("", "js", "js/core")   # a page names js/x.js; a script may name x.js or core/x.js and add the folder itself


def sources(site):
    return sorted(site.glob("*.html")) + sorted((site / "js").rglob("*.js"))


def resolve(site, name):
    """The one file that a reference names, from the site's folder."""
    found = [p for p in ((site / d / name) for d in FOLDERS) if p.is_file()]
    if len(found) != 1:
        raise ValueError(f"{name}?v= names {len(found)} files of the site")
    return found[0]


def number(parts):
    h = hashlib.sha256()
    for name, body in parts:
        h.update(f"{name}\0{len(body)}\0".encode() + body)
    return str(10 ** 8 + int(h.hexdigest(), 16) % (9 * 10 ** 8))   # always nine digits


class Stamps:
    def __init__(self, site):
        self.site = Path(site)
        self.text = {p: p.read_bytes() for p in sources(self.site)}
        self.names, self.done, errors = {}, {}, []
        for p, body in self.text.items():
            self.names[p] = {}
            for m in REF.finditer(body.decode("utf-8")):
                try:
                    self.names[p][m.group(1)] = resolve(self.site, m.group(1))
                except ValueError as e:
                    errors.append(f"{p.relative_to(self.site)}: {e}")
        if errors:
            raise SystemExit("\n".join(sorted(set(errors))))

    def reached(self, path):
        """The file and every file it loads, directly or not (two files may load each other)."""
        seen, todo = {path}, [path]
        while todo:
            for q in self.names.get(todo.pop(), {}).values():
                if q not in seen:
                    seen.add(q)
                    todo.append(q)
        return seen

    def body(self, path):
        raw = self.text[path] if path in self.text else path.read_bytes()
        return REF.sub(r"\1?v=", raw.decode("utf-8")).encode()   # the stored numbers do not count

    def of(self, path, page=None):
        key = (path, page)
        if key not in self.done:
            files = self.reached(path)
            if page:
                files = files | set((self.site / "i18n").glob(f"*.{page}.js")) | set((self.site / "i18n").glob(f"*.{page}.*.js"))
            self.done[key] = number([(p.relative_to(self.site).as_posix(), self.body(p)) for p in sorted(files)])
        return self.done[key]

    def stamped(self, path):
        names = self.names[path]
        text = self.text[path].decode("utf-8")

        def i18n(m):
            page = PAGE.search(m.group())
            v = self.of(self.site / "js" / "i18n.js", page and page.group(1))
            return re.sub(r"js/i18n\.js\?v=\d+", f"js/i18n.js?v={v}", m.group())

        text = REF.sub(lambda m: f"{m.group(1)}?v={self.of(names[m.group(1)])}", text)
        return SCRIPT.sub(i18n, text)


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if a != "--check"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    s = Stamps(args[0])
    out = {p: s.stamped(p) for p in s.text}
    if not check:
        for p, text in out.items():
            p.write_bytes(text.encode("utf-8"))
    print(f"{sum(len(REF.findall(t)) for t in out.values()):,} version stamps in {sum(bool(n) for n in s.names.values())} files "
          + ("can be set" if check else "set from the content of the files"))


if __name__ == "__main__":
    main(sys.argv[1:])
