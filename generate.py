"""The generated files: what the site publishes that is worked out from other files of this repository, and the one place that lists them.

Each is written by its own script (the dictionary, the catalog, the inventory and the Spanish bundles). They hold totals, sizes and dates of the whole
site, so nearly every pull request rewrites the same lines of them and conflicts with the next one. The plan is to build them when the site is tested
and published instead of storing them (docs/generated-files.md). Until then this script rehearses that: the Publish site workflow runs --rehearse, which
changes nothing that is published.

  python generate.py              build every generated file, in the order they need each other
  python generate.py --list       the generated files on disk
  python generate.py --rehearse   delete them, build them again and compare with the copies that were stored; exit 1 when they say something else, and
                                  put the stored copies back

Not here: dictionary_src/data_ledger.json (the dates each file was first published and last changed, which its content cannot give back), and
data_checks.json, data_facts.json and data_standards.json (they keep the date their results last changed).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEDGER = "dictionary_src/data_ledger.json"
PATTERNS = ["site/i18n/es.*.js", "site/data/dictionary.json", "site/data/dictionary_*.json", "site/data/licences.json", "site/data/credits.json",
            "site/data/catalog.json", "site/data/catalog_*.json", "site/data/registry.json", "site/data/dcat.jsonld", "site/data/datapackage.json"]
# The dictionary documents the catalog files and the inventory, and those are made from the dictionary. When they don't exist yet its first run writes the
# dictionary and exits with an error that names them, so that one run may fail; the second, once they exist, may not.
STEPS = ["i18n.py", "dictionary.py", "catalog.py", "registry.py", "dictionary.py", "catalog.py", "registry.py"]
# What a rebuild may change without the file saying something else: the build day, the ledger's dates and counts of versions (the rehearsal starts
# without the files, so the ledger sees them come back), and compressed sizes, which differ by a few bytes between zlib versions.
VOLATILE = {"built", "last_updated", "versions", "gz", "gzip_bytes"}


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


def differences(old, new, at=""):
    """Where two parsed files say different things, as 'path: old, new' lines; VOLATILE keys are left out."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for k in sorted(set(old) | set(new)):
            if k in VOLATILE:
                continue
            if k not in old or k not in new:
                out.append(f"{at}/{k}: only in the {'rebuilt' if k not in old else 'stored'} file")
            else:
                out += differences(old[k], new[k], f"{at}/{k}")
        return out
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        return [d for i, (a, b) in enumerate(zip(old, new)) for d in differences(a, b, f"{at}/{i}")]
    return [] if old == new and type(old) is type(new) else [f"{at or '/'}: {str(old)[:80]!r}, {str(new)[:80]!r}"]


def compare(name, old, new):
    """The differences between two versions of one file (bytes): JSON by what it says, anything else byte by byte."""
    if old == new:
        return []
    if name.endswith((".json", ".jsonld")):
        return differences(json.loads(old), json.loads(new))
    return ["the text differs"]


def rehearse(root=ROOT, log=print):
    root = Path(root)
    keep = {f: (root / f).read_bytes() for f in [*files(root), LEDGER]}
    try:
        for f in keep:
            if f != LEDGER:
                (root / f).unlink()
        build(root, log)
        made, bad = set(files(root)), []
        for f in sorted((set(keep) - {LEDGER}) | made):
            if f not in made:
                bad.append(f"{f}: stored, but the rebuild does not write it")
            elif f not in keep:
                bad.append(f"{f}: the rebuild writes it, but it is not stored")
            else:
                bad += [f"{f} {d}" for d in compare(f, keep[f], (root / f).read_bytes())[:5]]
    finally:
        for f in set(files(root)) - set(keep):
            (root / f).unlink()
        for f, raw in keep.items():
            (root / f).write_bytes(raw)
    for b in bad[:40]:
        log("  " + b)
    log(f"rehearsal: {len(keep) - 1} generated files, " + (f"{len(bad)} difference(s)" if bad else "all rebuilt as stored"))
    return 1 if bad else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--list" in argv:
        print("\n".join(files()))
        return 0
    if "--rehearse" in argv:
        return rehearse()
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
