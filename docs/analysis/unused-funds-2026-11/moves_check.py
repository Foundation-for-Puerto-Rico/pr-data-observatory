"""A check of the reductions that taken_back.py leaves out as money moved between grants (review of 2026-12-01).

    python docs/analysis/unused-funds-2026-11/moves_check.py        # the 25 largest pairs; writes moves_check.json beside this file

taken_back.py pairs a reduction with an equal increase on another grant of the same listing and agency within 31 days. That is a sign, not a
confirmation. This script rebuilds the pairs from the same cache (cache/spending/taken_back), takes the N largest, and asks USAspending for each
grant of a pair: whether the two grants have the same recipient, and what the two transactions are called. Only counts are written: no recipient,
no grant number and no description is kept in the file. The answers are cached in cache/spending/moves_check.
"""
import json, sys, time
from datetime import date
from pathlib import Path
import requests
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import taken_back as TB

OUT = ROOT / "cache" / "spending" / "moves_check"
APART = {c for v in TB.APART.values() for c in v["listings"]}
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for fy in range(2019, 2027):
    for q in range(4):
        p = TB.CACHE / f"{fy}_q{q + 1}.json"
        if p.exists():
            rows += json.loads(p.read_text(encoding="utf-8"))
pos = {}
for k, r in enumerate(rows):
    if r[2] >= TB.MIN_USD:
        pos.setdefault((r[3], r[5], round(r[2])), []).append(k)
pairs, used = [], set()
for k, r in sorted(enumerate(rows), key=lambda kr: (kr[1][1], kr[1][0], kr[1][2])):
    if r[2] > -TB.MIN_USD:
        continue
    day = date.fromisoformat(r[1])
    for j in pos.get((r[3], r[5], round(-r[2])), []):
        q = rows[j]
        if j not in used and q[0] != r[0] and abs((date.fromisoformat(q[1]) - day).days) <= TB.MOVE_DAYS:
            used.add(j)
            pairs.append((r, q))
            break
tot = sum(-r[2] for r, _ in pairs)
print(len(pairs), round(tot))
pairs.sort(key=lambda p: p[0][2])
N = int(sys.argv[1]) if len(sys.argv) > 1 else 25
top = pairs[:N]
print("top", N, "cover", round(100 * sum(-r[2] for r, _ in top) / tot), "%")
same_day = sum(1 for r, q in pairs if r[1] == q[1])
print("same day:", same_day, "of", len(pairs), "; dollars same day:", round(100 * sum(-r[2] for r, q in pairs if r[1] == q[1]) / tot), "%")


def call(path, body=None):
    for a in range(5):
        try:
            r = requests.post("https://api.usaspending.gov/api/v2/" + path, json=body, timeout=120) if body else requests.get("https://api.usaspending.gov/api/v2/" + path, timeout=120)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(3 * (a + 1))
    raise RuntimeError(path)


def award(key):
    p = OUT / (key.replace("/", "_") + ".json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    a = call(f"awards/{key}/")
    tx, page = [], 1
    while True:
        j = call("transactions/", {"award_id": key, "limit": 100, "page": page, "sort": "action_date", "order": "asc"})
        tx += j["results"]
        if not j["page_metadata"].get("hasNext"):
            break
        page += 1
    d = {"recipient_hash": (a.get("recipient") or {}).get("recipient_hash"), "uei": (a.get("recipient") or {}).get("recipient_uei"),
         "tx": [[t.get("action_date"), t.get("federal_action_obligation"), t.get("action_type_description"), t.get("modification_number"), t.get("description")] for t in tx]}
    p.write_text(json.dumps(d), encoding="utf-8")
    return d


res = []
for r, q in top:
    A, B = award(r[0]), award(q[0])
    ta = [t for t in A["tx"] if t[0] == r[1] and t[1] is not None and round(t[1]) == round(r[2])]
    tb = [t for t in B["tx"] if t[0] == q[1] and t[1] is not None and round(t[1]) == round(q[2])]
    same = bool(A["uei"]) and A["uei"] == B["uei"]
    res.append({"listing": r[3], "usd": -r[2], "days": (date.fromisoformat(q[1]) - date.fromisoformat(r[1])).days, "same_recipient": same,
                "down": [(t[2], t[4]) for t in ta][:1], "up": [(t[2], t[4]) for t in tb][:1]})
doc = {"version": 1, "read": date.today().isoformat(), "source": "USAspending.gov: award and transactions of each grant of a pair", "window_days": TB.MOVE_DAYS,
       "pairs": len(pairs), "usd": round(tot), "same_day": same_day,
       "apart_pairs": sum(1 for r, _ in pairs if r[3] in APART), "apart_usd": round(sum(-r[2] for r, _ in pairs if r[3] in APART)),
       "checked": len(res), "checked_usd": round(sum(x["usd"] for x in res)),
       "same_recipient": sum(x["same_recipient"] for x in res), "same_recipient_usd": round(sum(x["usd"] for x in res if x["same_recipient"])),
       "rule": "a pair is confirmed when USAspending gives both grants the same recipient identifier; the names of the two transactions were read and are not kept",
       "no recipient": "no recipient, grant number or description is written to this file"}
(Path(__file__).with_name("moves_check.json")).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
print(doc)
