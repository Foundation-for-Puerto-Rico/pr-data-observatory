"""What the small series builders share (cbp.py, building_permits.py, va_gdx.py, energy_burden.py): the 78 municipios in the order of the other series
files, the download into cache/, and writing or checking a file of site/data/ in the shape of economy_series.json."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
UA = {"User-Agent": "pr-digital-twin/1.0 (open-data build)"}
PR = "72"   # the last place of every file: Puerto Rico


def places():
    """(names, ids) of the 78 municipios, in the order of the other series files."""
    import housing_series as hs
    return hs.municipalities()


def download(url, path, refresh=False):
    """The cached file, downloaded when it is missing or when refresh is asked for."""
    if refresh or not path.exists():
        import requests
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)
        print(f"  downloaded {path.name}: {len(r.content) / 1024:,.0f} KB", flush=True)
    return path


def series(ids, values):
    """{year: {geoid: value}} -> {"year": [the 78 municipios, then Puerto Rico]}."""
    return {str(y): [v.get(g) for g in [*ids, PR]] for y, v in sorted(values.items())}


def finish(name, doc, check):
    """Write site/data/<name>, or with check compare it with what the cache gives (nothing written). The exit code."""
    path = DATA / name
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if check:
        cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        same = cur is not None and {k: v for k, v in cur.items() if k not in ("built", "source_ids")} == json.loads(text)
        print(f"{name} matches the cache" if same else f"{name} is not what the cache gives: rebuild it")
        return 0 if same else 1
    path.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"wrote {name}: {path.stat().st_size / 1024:.1f} KB", flush=True)
    return 0


def main(build):
    """The command line of a builder: --refresh downloads again, --check writes nothing."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    raise SystemExit(build(refresh="--refresh" in a and "--check" not in a, check="--check" in a))
