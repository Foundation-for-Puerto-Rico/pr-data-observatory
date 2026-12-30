"""The generated files: what the site publishes that is worked out from other files of this repository, and the one place that lists them.

Each is written by its own script (the dictionary, the catalog, the inventory and the Spanish bundles). They hold totals, sizes and dates of the whole
site, so stored copies made nearly every pull request conflict with the next one. They are not in the repository (.gitignore): the Tests and Publish site
workflows build them with this script, and so does anyone who opens the site or runs the tests on their computer (docs/generated-files.md).

  python generate.py          build every generated file, in the order they need each other
  python generate.py --list   the generated files on disk

Not here: dictionary_src/data_ledger.json (the dates each file was first published and last changed, which its content cannot give back), and
data_checks.json, data_facts.json and data_standards.json (they keep the date their results last changed).
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERNS = ["site/i18n/es.*.js", "site/data/dictionary.json", "site/data/dictionary_*.json", "site/data/licences.json", "site/data/credits.json",
            "site/data/catalog.json", "site/data/catalog_*.json", "site/data/registry.json", "site/data/dcat.jsonld", "site/data/datapackage.json"]
# The dictionary documents the catalog files and the inventory, and those are made from the dictionary. When they don't exist yet its first run writes the
# dictionary and exits with an error that names them, so that one run may fail; the second, once they exist, may not.
STEPS = ["i18n.py", "dictionary.py", "catalog.py", "registry.py", "dictionary.py", "catalog.py", "registry.py"]


def files(root=ROOT):
    """The generated files on disk, as sorted paths from the root."""
    return sorted({p.relative_to(root).as_posix() for pat in PATTERNS for p in Path(root).glob(pat)})


def build(root=ROOT, log=print):
    for n, step in enumerate(STEPS):
        t = time.time()
        r = subprocess.run([sys.executable, step], cwd=root, capture_output=True, text=True, encoding="utf-8")
        if r.returncode and not (step == "dictionary.py" and step in STEPS[n + 1:]):
            log(r.stdout[-4000:] + r.stderr[-4000:])
            raise SystemExit(f"generate.py: {step} failed (exit {r.returncode})")
        log(f"  {step}: {time.time() - t:.0f} s")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--list" in argv:
        print("\n".join(files()))
        return 0
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
