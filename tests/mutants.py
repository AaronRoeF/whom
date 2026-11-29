"""Prove that each requirement's test can fail.

Run: python3 tests/mutants.py

For every requirement in README.md this script makes one small break in a
copy of whom.py (the guard removed, the order swapped) and runs the test of
the same number against the broken copy. The test must fail. A test that
still passes is not checking its requirement, and this script exits 1.
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_requirements  # noqa: E402

# requirement number -> (the text in whom.py to find, what to put in its place)
MUTANTS = {
    1: ('        if not sources:\n            say("%s: every claim ends',
        '        if False:\n            say("%s: every claim ends'),
    2: ('''if meta.get("tier") == "derived" and '"' in _body(served):''',
        "if False:"),
    3: ('        if record["sections"]:\n            say("a record for an unknown',
        '        if False:\n            say("a record for an unknown'),
    4: ('len(meta.get("candidates") or []) < 2',
        'len(meta.get("candidates") or []) < 0'),
    5: ('if entry["status"] in ("attested", "superseded") and len(sides) < 2:',
        'if entry["status"] in ("attested", "superseded") and len(sides) < 0:'),
    6: ('        if entry is None or entry["confirmed"]:\n            continue  # a program does not confirm',
        '        if entry is None:\n            continue  # a program does not confirm'),
    7: ('if entry is None or entry["status"] != "proposed" or match_code(',
        'if entry is None or match_code('),
    8: ('if entry["status"] == "superseded" and "superseded by" not in fields:',
        "if False:"),
    9: ('canonical = " ".join(statement.lower().split())',
        'canonical = " ".join(statement.split())'),
    10: ('            out.append((name, lines))  # private: exactly as written',
         '            pass'),
    11: ('record["meta"] = {k: v for k, v in record["meta"].items() if k in DEFINED_KEYS}',
         'record["meta"] = dict(record["meta"])'),
    12: ('            if name.lower() not in omitted:\n                omitted.append(name.lower())',
         '            pass'),
    13: ('        lambda: keep("History", upcoming, lambda item: item),\n'
         '        lambda: keep("Owed", lambda c: c is None or c["status"] == "open", read_owed),',
         '        lambda: keep("Owed", lambda c: c is None or c["status"] == "open", read_owed),\n'
         '        lambda: keep("History", upcoming, lambda item: item),'),
    14: ('    for key in ("query", "candidates", "budget", "omitted", "purpose"):',
         '    out["everything"] = dict(meta)\n    for key in ("query", "candidates", "budget", "omitted", "purpose"):'),
    15: ('    match = LABEL.match(text)\n    if match:\n        return {"label": match.group(1)',
         '    match = LABEL.match(text)\n    if False:\n        return {"label": match.group(1)'),
}


def run(directory, test):
    # -B: no bytecode cache. A break that keeps the file the same size, written within the same
    # second, would otherwise be masked by the cache of the unbroken reader.
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_requirements.Requirements." + test],
                          cwd=directory, capture_output=True, text=True)
    return done.returncode == 0


def main():
    source = open(os.path.join(ROOT, "whom.py"), encoding="utf-8").read()
    bound = test_requirements.tests()
    numbers = [n for n, _ in test_requirements.requirements()]
    problems = []
    if sorted(MUTANTS) != numbers:
        problems.append("the mutants cover %s, the README lists %s" % (sorted(MUTANTS), numbers))
    for number in sorted(MUTANTS):
        old, new = MUTANTS[number]
        test = bound.get(number, ["(no test)"])[0]
        if source.count(old) != 1:
            problems.append("R%d: the text to break was found %d times in whom.py, expected once" % (number, source.count(old)))
            continue
        with tempfile.TemporaryDirectory() as directory:
            for name in ("examples", "tests"):
                shutil.copytree(os.path.join(ROOT, name), os.path.join(directory, name),
                                ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copy(os.path.join(ROOT, "README.md"), directory)
            with open(os.path.join(directory, "whom.py"), "w", encoding="utf-8") as handle:
                handle.write(source)
            if not run(directory, test):
                problems.append("R%d: %s fails on the unbroken reader" % (number, test))
                continue
            with open(os.path.join(directory, "whom.py"), "w", encoding="utf-8") as handle:
                handle.write(source.replace(old, new))
            if run(directory, test):
                problems.append("R%d: %s still passes with the reader broken" % (number, test))
            else:
                print("R%-2d red on the broken reader, green on the real one: %s" % (number, test))
    for problem in problems:
        print("PROBLEM " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
