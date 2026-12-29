"""The lists of classes the published data use, as dictionary entries (data standards, rule 9; decision 135, step 7).

dictionary_src/classifications.json is the register: for each list of classes (industry codes, causes of death, flood zones, land uses...) its
sources, its revision as the source states it and where, the published files and fields that hold it, how the observatory groups it, and the
table that moves one revision or grouping to another. This script writes one dictionary entry of kind "category" for each list
(dictionary_src/entries/classes.json, group "Lists of classes" of the area "How the observatory works") and the Spanish of their names and of
"how to read it" (dictionary_src/es/entries/classes.json) and the summaries in both languages (i18n_src/dictionary_plain.json), so the dictionary page lists every one. The standards check
(node tests/data_standards.js) checks the register against the repository.

    python classifications.py           write both files
    python classifications.py --check   fail when either is not current
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "dictionary_src"
REG = SRC / "classifications.json"
OUT = SRC / "entries" / "classes.json"
OUT_ES = SRC / "es" / "entries" / "classes.json"
ADDED = "2026-12-14"
GROUP = "Lists of classes"
HOW = ("The revision says which edition of the codes a file uses. When two files use different editions of a list, the same code can stand for "
       "different things in each, so compare them only class by class through a table that moves one edition to the other.")
HOW_ES = ("La revisión indica qué edición de los códigos usa un archivo. Cuando dos archivos usan ediciones distintas de una lista, el mismo código "
          "puede significar cosas distintas en cada uno; compárelos solo clase por clase, mediante una tabla que convierta los códigos de una edición a la otra.")
NO_REVISION = ("The source names no edition of these codes: the list is the one in the release each file was read from, and the file states the "
               "date of that release.")
OWN = "The observatory groups the source's codes into its own list in the script that builds the file; that script is the list's revision."


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _dump(d):
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def _fp(v):
    sys.path.insert(0, str(ROOT))
    from dictionary import fingerprint
    return fingerprint(v)


PLAIN = "Which edition of the list “{name}” the observatory uses, where it comes from and which files hold it."
PLAIN_ES = "Qué edición de la lista «{name}» usa el observatorio, de dónde viene y qué archivos la contienen."
PLAIN_FILE = ROOT / "i18n_src" / "dictionary_plain.json"
HOLD = re.compile(r"CDBG|LIHTC|WCRP|\bHUD\b", re.I)   # federal grant work: its Spanish waits for review (docs/i18n.md); the entry shows English


def plain(name, es=False):
    return (PLAIN_ES if es else PLAIN).format(name=name)


def plain_file(reg=None, en=None, current=None):
    """i18n_src/dictionary_plain.json with the summary of each list in both languages (its other entries as they are)."""
    reg = _load(REG) if reg is None else reg
    current = _load(PLAIN_FILE) if current is None else current
    want = {f"classes.{c['id']}": {"en": plain(c["name"]["en"]), "es": plain(c["name"]["es"], es=True)} for c in reg["lists"] if not held(c)}
    out = {k: want.get(k, v) for k, v in current.items() if not k.startswith("classes.") or k in want}   # in place: comparisons.py writes the same file
    out.update({k: v for k, v in want.items() if k not in out})
    return out


def entries(reg=None, sources=None, own=None):
    """One dictionary entry for each list of the register."""
    reg = _load(REG) if reg is None else reg
    sources = _load(SRC / "sources.json") if sources is None else sources
    alias = sources.get("_aliases") or {}
    own = set(own if own is not None else _own())
    out = []
    for c in reg["lists"]:
        ids = [alias.get(s, s) for s in c["sources"]]
        names = [str(sources[s].get("name") or s) for s in ids if isinstance(sources.get(s), dict)]
        held = "; ".join(f"{u['file']} ({', '.join(u['fields'])})" if u["fields"] else u["file"] for u in c["uses"])
        if c.get("revision"):
            rev = f"Revision: {c['revision']}, as {c['revision_from']['file']} states it."
        else:
            rev = OWN if c["id"] in own else NO_REVISION
        definition = " ".join(x for x in (
            f"A list of classes the published data use: {c['name']['en']}.",
            f"Source: {'; '.join(names)}." if names else "",
            rev,
            f"Held in {held}.",
            f"Crosswalk: {c['crosswalk']}." if c.get("crosswalk") else "",
        ) if x)
        e = {
            "id": f"classes.{c['id']}", "name": c["name"]["en"], "domain": "system.docs", "domains": ["system.docs"], "group": GROUP, "kind": "category",
            "plain": plain(c["name"]["en"]),
            "definition": definition, "unit": "class", "value_type": "code", "geography": "As in each file that uses the list",
            "coverage": {"timeline": "static", "frequency": "Follows the source's releases"},
            "method": (c["recoded"] + ".") if c.get("recoded") else "The observatory keeps the source's codes as they are.",
            "sources": ids, "source_detail": "dictionary_src/classifications.json", "how_to_read": HOW,
            "where": {"files": []}, "added": ADDED,
        }
        if c.get("entry"):
            e["see_also"] = [c["entry"]]
        out.append(e)
    return out


def spanish(reg=None, en=None):
    """The Spanish of each entry's name and "how to read it", with the fingerprint of the English they were made from."""
    reg = _load(REG) if reg is None else reg
    en = entries(reg) if en is None else en
    names = {f"classes.{c['id']}": c["name"]["es"] for c in reg["lists"] if not held(c)}
    return {e["id"]: {"name": names[e["id"]], "how_to_read": HOW_ES, "_en": {"name": _fp(e["name"]), "how_to_read": _fp(HOW)}} for e in en if e["id"] in names}


def held(c):
    """A list about federal grant work (WCRP, CDBG, LIHTC, HUD): its Spanish name and summary wait for review and are not written here."""
    return bool(HOLD.search(c["name"]["en"]) or HOLD.search(c["name"]["es"]))


def _own():
    """The lists the observatory groups into its own (standards_exceptions.json: the group whose reason is OWN's)."""
    for g in _load(SRC / "standards_exceptions.json")["groups"]:
        if g.get("rule") == "classes" and (g.get("reason") or {}).get("en", "").startswith("The observatory groups"):
            return [i.split(":")[0] for i in g["items"]]
    return []


def main(argv):
    en = entries()
    want = {OUT: _dump(en), OUT_ES: _dump(spanish(en=en)), PLAIN_FILE: _dump(plain_file())}
    if "--check" in argv:
        bad = [p.name for p, t in want.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        if bad:
            print(f"classifications: {', '.join(bad)} not current: run python classifications.py")
            return 1
        print(f"classifications: {len(en)} lists of classes, entries current")
        return 0
    for p, t in want.items():
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"classifications: wrote {len(en)} entries ({OUT.relative_to(ROOT)}, {OUT_ES.relative_to(ROOT)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
