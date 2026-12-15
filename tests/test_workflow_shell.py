"""Every shell step of the workflows parses (docs/automation.md). A step bash cannot read fails only when it runs on GitHub, after the work
before it is done: on 2026-12-15 two data rebuilds pushed their branches and opened no pull request, because an apostrophe inside
"${moved:+ ...}" (a quoted default) began a quote that never closed. `bash -n` reads each `run:` block without running it."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"
EXPR = re.compile(r"\$\{\{.*?\}\}")   # a GitHub expression: filled in before bash reads the step


def run_blocks(text):
    """The shell steps of a workflow file: (line, script) for each `run:` key, a block (`run: |`) or a single line. Steps with another
    `shell:` than bash are rare here and still bash-like; the steps of this repository use bash."""
    lines, out, i = text.split("\n"), [], 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:- )?run:\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        start, rest = i + 1, m.group(2).strip()
        if rest in ("|", "|-", ">", ">-"):
            body, i = [], i + 1
            indent = None
            while i < len(lines):
                ln = lines[i]
                if ln.strip() and indent is None:
                    indent = len(ln) - len(ln.lstrip())
                if ln.strip() and indent is not None and len(ln) - len(ln.lstrip()) < indent:
                    break
                body.append(ln[indent:] if indent and len(ln) >= indent else ln.strip())
                i += 1
            out.append((start, "\n".join(body)))
        else:
            out.append((start, rest))
            i += 1
    return out


@unittest.skipIf(shutil.which("bash") is None, "bash is not on this machine")
class ShellSteps(unittest.TestCase):
    def test_every_run_step_parses(self):
        bad = []
        for f in sorted(WF.glob("*.yml")):
            for line, script in run_blocks(f.read_text(encoding="utf-8")):
                r = subprocess.run(["bash", "-n"], input=EXPR.sub("X", script), capture_output=True, text=True, encoding="utf-8")
                if r.returncode:
                    bad.append(f"{f.name}, step at line {line}: {r.stderr.strip()}")
        self.assertEqual(bad, [])

    def test_the_reader_finds_the_steps(self):
        steps = run_blocks((WF / "rebuild.yml").read_text(encoding="utf-8"))
        self.assertTrue(any("gh pr create" in s for _, s in steps), "the step that opens the pull request")
        bad = "  - run: |\n      x=1\n      echo \"${x:+it's}\"\n  - run: echo ok\n"
        self.assertEqual(len(run_blocks(bad)), 2)
        r = subprocess.run(["bash", "-n"], input=run_blocks(bad)[0][1], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, "the 2026-12-15 fault is caught")


if __name__ == "__main__":
    unittest.main()
