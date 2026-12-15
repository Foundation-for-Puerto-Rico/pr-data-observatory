"""Every shell script in a workflow parses (bash -n), so a quote slip fails the tests and not a scheduled run.

bash reads the body of an if lazily: a script can push a branch and only then fail on a line that runs in one case only.
The rebuild of 2026-12-15 stopped that way, on an apostrophe inside ${moved:+...} in rebuild.yml.
"""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLOWS = ROOT / ".github" / "workflows"
EXPR = re.compile(r"\$\{\{.*?\}\}")   # a GitHub expression, filled in before the shell runs


def scripts(text):
    """[(line, script)] for each run: step of a workflow, block (run: |) or one line."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        start, rest = i + 1, m.group(2).strip()
        if rest in ("|", ">", "|-", ">-"):
            ind, body, i = len(m.group(1)), [], i + 1
            while i < len(lines) and (not lines[i].strip() or len(lines[i]) - len(lines[i].lstrip()) > ind):
                body.append(lines[i])
                i += 1
            pad = min((len(b) - len(b.lstrip()) for b in body if b.strip()), default=0)
            out.append((start + 1, "\n".join(b[pad:] for b in body)))
        else:
            out.append((start, rest))
            i += 1
    return out


@unittest.skipUnless(shutil.which("bash"), "bash is not on this machine")
class WorkflowShell(unittest.TestCase):
    def test_every_run_step_parses(self):
        n = 0
        for wf in sorted(FLOWS.glob("*.yml")):
            for line, body in scripts(wf.read_text(encoding="utf-8")):
                n += 1
                r = subprocess.run(["bash", "-n"], input=EXPR.sub("X", body), capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, f"{wf.name}, run step at line {line}: {r.stderr.strip()}")
        self.assertGreater(n, 20, "the run steps were found")

    def test_an_apostrophe_inside_a_conditional_expansion_fails(self):
        body = scripts('    steps:\n      - run: |\n          note="a${moved:+ its source\'s terms}"\n')[0][1]
        r = subprocess.run(["bash", "-n"], input=body, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, "bash -n catches the slip of 2026-12-15")


if __name__ == "__main__":
    unittest.main()
