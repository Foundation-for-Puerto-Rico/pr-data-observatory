"""The subjects that more than one source reports, as dictionary entries (data standards, rule 12; decision 135, step 8).

dictionary_src/comparability.json is the register: for each subject (residents, jobs, income, public money...) the sources of
dictionary_src/sources.json that report it and what to know when reading them together. Each of those sources states in its record which
one to rely on for what (its `lineage`, and its `authority` where the figures are its own or a copy). This script writes one dictionary
entry of kind "method" for each subject (dictionary_src/entries/comparability.json, group "Same subject, several sources" of the area "How
the observatory works"), the Spanish of their names and of "how to read it" (dictionary_src/es/entries/comparability.json), their
summaries in both languages (i18n_src/dictionary_plain.json), and the table of docs/data-standards.md, section 11.

    python comparability.py           write the files
    python comparability.py --check   fail when one is not current
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"
REG = SRC / "comparability.json"
OUT = SRC / "entries" / "comparability.json"
OUT_ES = SRC / "es" / "entries" / "comparability.json"
PLAIN_FILE = ROOT / "i18n_src" / "dictionary_plain.json"
GUIDE = ROOT / "docs" / "data-standards.md"
TABLE_START = "<!-- comparability.py: the table below is written from dictionary_src/comparability.json -->"
TABLE_END = "<!-- comparability.py: end of the table -->"
ADDED = "2026-12-15"
GROUP = "Same subject, several sources"
PREFIX = "compare."
HOW = ("Read figures from these sources side by side only with what differs in mind: another date, another method or another thing counted "
       "gives another number for what looks like the same subject. The method says what each source is and which one the observatory "
       "relies on for what.")
HOW_ES = ("Lea las cifras de estas fuentes lado a lado solo teniendo en cuenta lo que difiere: otra fecha, otro método u otra cosa contada "
          "da otro número para lo que parece el mismo tema. El método indica qué es cada fuente y en cuál se apoya el observatorio para cada cosa.")
PLAIN = "What differs between the sources that report “{name}”, and which one the observatory relies on for what."
PLAIN_ES = "Qué difiere entre las fuentes que informan sobre «{name}», y en cuál se apoya el observatorio para cada cosa."


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _dump(d):
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def _fp(v):
    sys.path.insert(0, str(ROOT))
    from dictionary import fingerprint
    return fingerprint(v)


def entries(reg=None, sources=None):
    """One dictionary entry for each subject of the register."""
    reg = _load(REG) if reg is None else reg
    sources = _load(SRC / "sources.json") if sources is None else sources
    out = []
    for s in reg["subjects"]:
        recs = [sources[i] for i in s["sources"]]
        names = [str(r.get("name") or r["id"]) for r in recs]
        method = " ".join(f"{n}: {r['lineage']['en']}" for n, r in zip(names, recs))
        out.append({
            "id": PREFIX + s["id"], "name": s["name"]["en"], "domain": "system.docs", "domains": ["system.docs"], "group": GROUP, "kind": "method",
            "plain": PLAIN.format(name=s["name"]["en"]),
            "definition": f"{len(recs)} sources of the observatory report {s['name']['en'].lower()}. {s['know']}",
            "unit": "Rule (no unit)", "value_type": "text", "geography": "As in each source",
            "coverage": {"timeline": "static", "frequency": "Follows the sources' releases"},
            "method": method, "sources": list(s["sources"]), "source_detail": "dictionary_src/comparability.json", "how_to_read": HOW,
            "see_also": ["methods.std_overview"], "where": {"files": []}, "added": ADDED,
        })
    return out


def spanish(reg=None, en=None):
    """The Spanish of each entry's name and "how to read it", with the fingerprint of the English they were made from."""
    reg = _load(REG) if reg is None else reg
    en = entries(reg) if en is None else en
    names = {PREFIX + s["id"]: s["name"]["es"] for s in reg["subjects"]}
    return {e["id"]: {"name": names[e["id"]], "how_to_read": HOW_ES, "_en": {"name": _fp(e["name"]), "how_to_read": _fp(HOW)}} for e in en}


def plain_file(reg=None, current=None):
    """i18n_src/dictionary_plain.json with the summary of each subject in both languages (its other entries as they are)."""
    reg = _load(REG) if reg is None else reg
    current = _load(PLAIN_FILE) if current is None else current
    mine = {PREFIX + s["id"]: {"en": PLAIN.format(name=s["name"]["en"]), "es": PLAIN_ES.format(name=s["name"]["es"])} for s in reg["subjects"]}
    out, put = {}, False
    for k, v in current.items():   # the subjects go just before the lists of classes, which classifications.py writes last: each script keeps the other's place
        if not put and (k.startswith(PREFIX) or k.startswith("classes.")):
            out.update(mine)
            put = True
        if not k.startswith(PREFIX):
            out[k] = v
    if not put:
        out.update(mine)
    return out


def table(reg=None):
    """The table of the guide, section 11."""
    reg = _load(REG) if reg is None else reg
    rows = ["| Subject | Sources | What to know |", "|---|---|---|"]
    rows += [f"| {s['name']['en']} | {', '.join(f'`{i}`' for i in s['sources'])} | {s['know']} |" for s in reg["subjects"]]
    return "\n".join(rows)


def guide(text=None, reg=None):
    """docs/data-standards.md with the table between its two markers written again."""
    text = GUIDE.read_text(encoding="utf-8") if text is None else text
    a, b = text.index(TABLE_START) + len(TABLE_START), text.index(TABLE_END)
    return text[:a] + "\n" + table(reg) + "\n" + text[b:]


def problems(reg=None, sources=None):
    """What is wrong with the register: an unknown source, a source that is not data or has no lineage, a subject named twice or with one source."""
    reg = _load(REG) if reg is None else reg
    sources = _load(SRC / "sources.json") if sources is None else sources
    out, seen = [], set()
    for s in reg["subjects"]:
        if s["id"] in seen:
            out.append(f"{s['id']}: named twice")
        seen.add(s["id"])
        if len(set(s["sources"])) < 2:
            out.append(f"{s['id']}: fewer than two sources")
        if not s["know"].strip().endswith("."):
            out.append(f"{s['id']}: what to know is not a sentence")
        for i in s["sources"]:
            r = sources.get(i)
            if not (isinstance(r, dict) and r.get("id")):
                out.append(f"{s['id']}: {i} is not in the register of sources")
            elif r.get("kind") != "data" or not ((r.get("lineage") or {}).get("en") or "").strip():
                out.append(f"{s['id']}: {i} is not a data source with a lineage")
    return out


def main(argv):
    bad = problems()
    if bad:
        print("comparability: " + "; ".join(bad))
        return 1
    en = entries()
    want = {OUT: _dump(en), OUT_ES: _dump(spanish(en=en)), PLAIN_FILE: _dump(plain_file()), GUIDE: guide()}
    if "--check" in argv:
        stale = [p.name for p, t in want.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        if stale:
            print(f"comparability: {', '.join(stale)} not current: run python comparability.py")
            return 1
        print(f"comparability: {len(en)} subjects, entries current")
        return 0
    for p, t in want.items():
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"comparability: wrote {len(en)} entries ({OUT.relative_to(ROOT)}, {OUT_ES.relative_to(ROOT)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
