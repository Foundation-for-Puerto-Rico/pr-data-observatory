"""The subjects that two or more sources measure, as dictionary entries (data standards, rule 12; decision 135, step 8).

dictionary_src/comparisons.json is the register: for each subject (residents, housing units, jobs, income, public money...) its sources, what
differs between them and which one the observatory uses for what, and the dictionary entries that hold its figures. This script writes one
dictionary entry for each subject (dictionary_src/entries/compare.json, group "Comparing sources" of the area "How the observatory works"), the
Spanish of their names and of "how to read it" (dictionary_src/es/entries/compare.json) and their summaries in both languages
(i18n_src/dictionary_plain.json). dictionary.py links each entry the register names back to its subject. The standards check
(node tests/data_standards.js) checks the register against the sources and the dictionary; the table in docs/data-standards.md, section 11,
is the register's (tests/test_comparisons.py).

    python comparisons.py           write the three files
    python comparisons.py --check   fail when one is not current
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"
REG = SRC / "comparisons.json"
OUT = SRC / "entries" / "compare.json"
OUT_ES = SRC / "es" / "entries" / "compare.json"
PLAIN_FILE = ROOT / "i18n_src" / "dictionary_plain.json"
ADDED = "2026-12-15"
GROUP = "Comparing sources"
PREFIX = "compare."
PLAIN = "How the sources that measure {name} differ, and which one the observatory uses for what."
# {name} is the subject's Spanish name in lower case, or its "es_in" when the sentence needs an article
PLAIN_ES = "En qué difieren las fuentes que miden {name} y cuál usa el observatorio para qué."
NAME = "{name}: how the sources differ"
NAME_ES = "{name}: en qué difieren las fuentes"
HOLD = re.compile(r"CDBG|LIHTC|WCRP|\bHUD\b", re.I)   # federal grant work: its Spanish waits for review (docs/i18n.md); the entry shows English
HOLD_IDS = {"public_money"}   # the public money entries and the USAspending and OpenFEMA source cards keep their Spanish for Finance and Compliance (dictionary_src/es/held_for_review.json)


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _dump(d):
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def _fp(v):
    sys.path.insert(0, str(ROOT))
    from dictionary import fingerprint
    return fingerprint(v)


def held(s):
    """A subject about federal grant work (WCRP, CDBG, LIHTC, HUD, public money): its Spanish waits for review and is not written here."""
    return s["id"] in HOLD_IDS or not s["differs"].get("es") or any(HOLD.search(t) for t in (s["name"]["en"], s["name"]["es"], s["differs"]["en"], s["differs"]["es"] or ""))


def _lower(name):
    """The subject's name inside a sentence: "Residents" -> "residents", but "OpenStreetMap" and acronyms keep their capitals."""
    return name[0].lower() + name[1:] if name[1:2].islower() else name


def entries(reg=None, sources=None):
    """One dictionary entry for each subject of the register."""
    reg = _load(REG) if reg is None else reg
    sources = _load(SRC / "sources.json") if sources is None else sources
    alias = sources.get("_aliases") or {}
    out = []
    for s in reg["subjects"]:
        ids = [alias.get(x, x) for x in s["sources"]]
        names = [str(sources[x].get("name") or x) for x in ids if isinstance(sources.get(x), dict)]
        out.append({
            "id": PREFIX + s["id"], "name": NAME.format(name=s["name"]["en"]), "domain": "system.docs", "domains": ["system.docs"], "group": GROUP,
            "kind": "method", "plain": PLAIN.format(name=_lower(s["name"]["en"])),
            "definition": f"{len(ids)} sources report {_lower(s['name']['en'])}: {'; '.join(names)}. Each source's record says which body has the authority "
                          f"over the figure and the path it took to the observatory (its lineage).",
            "unit": "not applicable", "value_type": "text", "geography": "As in each entry it links to",
            "coverage": {"timeline": "static", "frequency": "Updated when a source is added or replaced"},
            "method": "The figures of different sources are not mixed in one series. Each figure is shown and cited with its own source and period.",
            "sources": ids, "source_detail": "dictionary_src/comparisons.json", "how_to_read": s["differs"]["en"],
            "see_also": list(s["entries"]), "where": {"files": []}, "added": ADDED,
        })
    return out


def spanish(reg=None, en=None):
    """The Spanish of each entry's name and "how to read it", with the fingerprint of the English they were made from."""
    reg = _load(REG) if reg is None else reg
    en = {e["id"]: e for e in (entries(reg) if en is None else en)}
    out = {}
    for s in reg["subjects"]:
        e = en[PREFIX + s["id"]]
        if not held(s):
            out[e["id"]] = {"name": NAME_ES.format(name=s["name"]["es"]), "how_to_read": s["differs"]["es"],
                            "_en": {"name": _fp(e["name"]), "how_to_read": _fp(e["how_to_read"])}}
    return out


def plain_file(reg=None, current=None):
    """i18n_src/dictionary_plain.json with the summary of each subject in both languages (its other entries as they are)."""
    reg = _load(REG) if reg is None else reg
    current = _load(PLAIN_FILE) if current is None else current
    want = {PREFIX + s["id"]: {"en": PLAIN.format(name=_lower(s["name"]["en"])), "es": PLAIN_ES.format(name=s["name"].get("es_in") or s["name"]["es"][0].lower() + s["name"]["es"][1:])}
            for s in reg["subjects"] if not held(s)}
    out = {k: want.get(k, v) for k, v in current.items() if not k.startswith(PREFIX) or k in want}   # in place: classifications.py writes the same file
    out.update({k: v for k, v in want.items() if k not in out})
    return out


def main(argv):
    en = entries()
    want = {OUT: _dump(en), OUT_ES: _dump(spanish(en=en)), PLAIN_FILE: _dump(plain_file())}
    if "--check" in argv:
        bad = [p.name for p, t in want.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        if bad:
            print(f"comparisons: {', '.join(bad)} not current: run python comparisons.py")
            return 1
        print(f"comparisons: {len(en)} subjects, entries current")
        return 0
    for p, t in want.items():
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"comparisons: wrote {len(en)} entries ({OUT.relative_to(ROOT)}, {OUT_ES.relative_to(ROOT)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
