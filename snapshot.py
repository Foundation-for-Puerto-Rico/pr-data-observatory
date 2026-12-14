"""The quarterly snapshot of the published data (docs/governance.md, rule 4.9; docs/withdrawals.md, section 6; decision 134, step 7).

    python snapshot.py                 print the name this quarter's snapshot would have, and what it would hold
    python snapshot.py --write DIR     write into DIR the ZIP file of site/data and, for the Snapshot workflow, its tag, title and notes

The Snapshot workflow (.github/workflows/snapshot.yml) runs it on the first day of each quarter and makes a GitHub release named for the
quarter, data-YYYY-qN, with the ZIP file. The day is Puerto Rico's (UTC-4), like the ledger's. The ZIP file is the same for the same files:
its entries are sorted and carry one fixed time, so two snapshots of unchanged data have the same SHA-256, which the notes give.
"""
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
LEDGER = ROOT / "dictionary_src" / "data_ledger.json"
PR_TIME = timezone(timedelta(hours=-4))
FIXED = (2026, 1, 1, 0, 0, 0)   # the time every entry of the ZIP file carries, so that the file depends only on the data
SITE = "https://observatory.foundationpr.org"


def today():
    return datetime.now(PR_TIME).date()


def tag(day):
    """data-YYYY-qN: the quarter of `day`."""
    return f"data-{day.year}-q{(day.month - 1) // 3 + 1}"


def files(data=DATA):
    return sorted(p for p in Path(data).rglob("*") if p.is_file())


def write_zip(path, data=DATA):
    """The ZIP file of `data`, its entries sorted and dated FIXED. Returns (number of files, bytes before compression)."""
    n = size = 0
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files(data):
            info = zipfile.ZipInfo("data/" + p.relative_to(data).as_posix(), date_time=FIXED)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            b = p.read_bytes()
            z.writestr(info, b, compresslevel=9)
            n += 1
            size += len(b)
    return n, size


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def notes(name, day, n, size, digest, ledger=None):
    """The release notes: what the snapshot holds and how to cite it. `ledger` gives the published records and files (its last history row)."""
    led = ledger if ledger is not None else (json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {})
    last = (led.get("history") or [{}])[-1]
    removed = len(led.get("removed") or {})
    lines = [
        f"Snapshot of the published data of the PR Data Observatory on {day.isoformat()} (`{name}`).",
        "",
        f"- `{name}.zip`: the folder `site/data` of the published branch, {n} files, {size:,} bytes before compression.",
        f"- SHA-256 of the ZIP file: `{digest}`.",
    ]
    if last:
        lines.append(f"- {last.get('files', 0):,} published files with {last.get('records', 0):,} records, as the ledger counted them on {last.get('date')}.")
    lines += [
        f"- Files withdrawn before this day: {removed}. The register of withdrawals says why (`dictionary_src/withdrawals.json`).",
        "",
        "Each file keeps the license and terms of its sources: the data dictionary lists them (" + SITE + "/dictionary.html#sources).",
        "",
        "How to cite: Foundation for Puerto Rico. PR Data Observatory, snapshot " + name + " (" + day.isoformat() + "). " + SITE + ".",
        "",
        "A snapshot is never changed after it is made, except to remove data under the privacy procedure (docs/withdrawals.md, section 3).",
    ]
    return "\n".join(lines) + "\n"


def main(argv):
    day = today()
    name = tag(day)
    if "--write" in argv:
        out = Path(argv[argv.index("--write") + 1])
        out.mkdir(parents=True, exist_ok=True)
        z = out / f"{name}.zip"
        n, size = write_zip(z)
        digest = sha256(z)
        (out / "tag").write_text(name, encoding="utf-8")
        (out / "zip").write_text(z.name, encoding="utf-8")
        (out / "title").write_text(f"Data snapshot {name} ({day.isoformat()})", encoding="utf-8")
        (out / "notes.md").write_text(notes(name, day, n, size, digest), encoding="utf-8")
        print(f"{name}: {n} files, {size:,} bytes, ZIP {z.stat().st_size:,} bytes, sha256 {digest}")
        return 0
    fs = files()
    print(f"{name}: {len(fs)} files, {sum(p.stat().st_size for p in fs):,} bytes (python snapshot.py --write DIR makes the ZIP file)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
