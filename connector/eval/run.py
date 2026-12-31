"""Asks the model the questions of questions.json, with the function's own code and list, and scores the answers (docs/ask-ai.md, "Evaluation").

  bash connector/bundle_data.sh                                  # writes the list of layers and datasets
  python connector/eval/run.py                                   # the prompt in use, once
  python connector/eval/run.py --times 2 --prompt other.md       # another prompt, twice
  python connector/eval/run.py --score results.json              # score saved answers, without the model

It costs money: about $0.0008 a question, plus $0.006 when the list is not in the cache. It signs in as the Anthropic library does (`ant auth login`, or ANTHROPIC_API_KEY).
It never goes through the site, so it does not use the day's questions.
"""
import argparse
import fnmatch
import json
import pathlib
import sys
import time
import unicodedata

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import ask_ai  # noqa: E402


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower().strip()


def judge(key, r):
    """What is wrong with an answer; empty when it is right. `unclear` and `options` are about the other readings offered. `need` holds one list of accepted ids for each idea; with none, the right answer shows nothing or says that data are missing."""
    if r.get("error"):
        return ["error: " + r["error"]]
    shown = r["layers"] + r["datasets"]
    hit = lambda ids: any(fnmatch.filter(shown, p) for p in ids)
    if key.get("unclear"):   # nobody could tell what is asked: the answer is a choice of readings, and nothing on the map
        return [] if not shown and len(r["options"]) > 1 else ["shows %s with %d options" % (shown, len(r["options"]))]
    if key.get("options") and not r["options"]:
        return ["offers no other reading"]
    if not key["need"] and key.get("options"):
        return []
    if not key["need"]:
        return [] if not shown or r["missing"] else ["shows %s without saying that the data are missing" % shown]
    why = ["lacks " + " / ".join(ids[:3]) for ids in key["need"] if not hit(ids)]
    if key.get("no_missing") and r["missing"]:
        why.append("says that data are missing")
    if hit(key.get("not", [])):
        why.append("shows a rejected id")
    if key.get("place") and norm(r["place"]) != norm(key["place"]):
        why.append("place %s, expected %s" % (r["place"], key["place"]))
    if key.get("order") in ("highest", "lowest") and r["order"] != key["order"]:
        why.append("order %s, expected %s" % (r["order"], key["order"]))
    return why


def ask(question):
    start = time.time()
    try:
        r = ask_ai.clean(ask_ai.ask_model(question))
    except Exception as e:
        if type(e).__name__ in ("AuthenticationError", "PermissionDeniedError"):
            raise
        r = {"error": type(e).__name__}
    return {**r, "seconds": round(time.time() - start, 2)}


def report(keys, runs):
    for name in dict.fromkeys(k["set"] for k in keys):
        part = [k for k in keys if k["set"] == name]
        print("%s set: %s of %d" % (name, " and ".join(str(sum(not judge(k, run[k["id"]]) for k in part)) for run in runs), len(part)))
    given = [bool(run[k["id"]].get("options")) for run in runs for k in keys if k["set"] != "third"]
    if given:
        print("answers with other readings, without the third set: %d of %d" % (sum(given), len(given)))
    for k in keys:
        bad = [(run[k["id"]], judge(k, run[k["id"]])) for run in runs if judge(k, run[k["id"]])]
        if bad:
            r, why = bad[0]
            print("  %s %d/%d wrong | %s | %s | %s" % (k["id"], len(bad), len(runs), k["q"], (r.get("layers") or []) + (r.get("datasets") or []), "; ".join(why)))
    times = sorted(r["seconds"] for run in runs for r in run.values())
    print("median %.1f s, slowest %.1f s" % (times[len(times) // 2], times[-1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--times", type=int, default=1)
    ap.add_argument("--prompt", type=pathlib.Path)
    ap.add_argument("--save", type=pathlib.Path)
    ap.add_argument("--score", type=pathlib.Path)
    ap.add_argument("--only", help="one set of questions: first, second, third, fourth, fifth or sixth")
    a = ap.parse_args()
    keys = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    keys = [k for k in keys if a.only in (None, k["set"])]
    if a.score:
        return report(keys, json.loads(a.score.read_text(encoding="utf-8")))
    import anthropic
    ask_ai._client = anthropic.Anthropic(timeout=30, max_retries=2)
    if a.prompt:
        text, layers, datasets = ask_ai.catalog()
        listing = text[text.index("LAYERS\n"):]
        ask_ai._catalog = (a.prompt.read_text(encoding="utf-8") + "\n" + listing, layers, datasets)
    runs = [{k["id"]: ask(k["q"]) for k in keys} for _ in range(a.times)]
    if a.save:
        a.save.write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")
    report(keys, runs)


if __name__ == "__main__":
    main()
