"""Prove that each requirement's test can fail.

Run: python3 tests/mutants.py

For every requirement in README.md this script makes one small break in a
copy of whom.py (the guard removed, the order swapped) and runs the test of
the same number against the broken copy. The test must fail. A test that
still passes is not checking its requirement, and this script exits 1.

It also runs the conformance kit (conformance/run.py) against each broken
copy. The kit must fail too: it is how another reader proves it agrees with
this one, so a break in any requirement that the kit passes is a hole in the
kit. The fix for one is a new case (conformance/tools/make_cases.py).
"""
import concurrent.futures
import os
import shlex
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
    2: ('''if meta.get("quotes") == "no" and _quoted(_body(handed)):''',
        "if False:"),
    3: ('        if record["sections"]:\n            say("a record for an unknown',
        '        if False:\n            say("a record for an unknown'),
    4: ('len(meta.get("candidates") or []) < 2',
        'len(meta.get("candidates") or []) < 0'),
    5: ('if status in ("agreed", "done", "superseded") and len(sides) < 2:',
        'if status in ("agreed", "done", "superseded") and len(sides) < 0:'),
    6: ('        if entry is None or entry["confirmed"] or entry["state"] != "open":\n            continue  # a program does not confirm',
        '        if entry is None or entry["state"] != "open":\n            continue  # a program does not confirm'),
    7: ('if entry is None or entry["status"] != "proposed" or match_code(',
        'if entry is None or match_code('),
    8: ('if status == "superseded" and "superseded by" not in fields:',
        "if False:"),
    9: ('canonical = " ".join(statement.lower().split())',
        'canonical = " ".join(statement.split())'),
    10: ('            out.append((name, lines))  # private: exactly as written',
         '            pass'),
    11: ('record["meta"] = {k: v for k, v in record["meta"].items() if k in DEFINED_KEYS}',
         'record["meta"] = dict(record["meta"])'),
    12: ('            if name.lower() not in omitted:\n                omitted.append(name.lower())',
         '            pass'),
    13: ('del sections["History"][-min(log)[2]]',
         'del sections["History"][-max(log)[2]]'),
    14: ('    for key in ("since", "fresh_until", "query", "candidates", "max_chars", "omitted", "purpose", "pinned"):',
         '    out["everything"] = dict(meta)\n'
         '    for key in ("since", "fresh_until", "query", "candidates", "max_chars", "omitted", "purpose", "pinned"):'),
    15: ('    match = LABEL.match(text)\n    if match:\n        return match.group(1), match.group(2)',
         '    match = LABEL.match(text)\n    if False:\n        return match.group(1), match.group(2)'),
    16: ('        if entry is not None and entry["state"] != "open":\n            # The owner marked this line.',
         '        if False:\n            # The owner marked this line.'),
    17: ('                settled.add(_same(entry["text"]))  # a kept or dropped promise is not found again',
         '                pass'),
    18: ('            if entry["date"] <= today:  # the log: a refresh never removes an entry',
         '            if False:  # the log: a refresh never removes an entry'),
    19: ('if status == "done" and not _split_sources(fields.get("done", ""))[1]:',
         "if False:"),
    20: ('    marked = UNCONFIRMED.search(text)',
         '    marked = None'),
    21: ('    if proof and (empty or not dated or proof["date"] > dated):',
         '    if proof:'),
    22: ('    pinned = {str(key).strip() for key in old["meta"].get("pinned") or []}',
         '    pinned = set()'),
    23: ('        record["meta"]["private"] = "yes"',
         '        pass'),
    24: ('        out["person"]["labels"] = labels',
         '        pass'),
    25: ('        if _private_leak(item):\n            say(',
         '        if False:\n            say('),
    26: ('key, kind, held, offered, proof["sources"] or refresh)',
         'key, kind, proof["old"], offered, proof["sources"] or refresh)'),
    27: ('    if not proof and empty:',
         '    if not proof:'),
    28: ('        return None, entries  # a fresh record that lacks the key never removes it',
         '        return "", entries'),
    29: ('log = [(read_change(entry) is None, entry["date"]',
         'log = [(True, entry["date"]'),
    30: ('lines = ["---"] + [_meta_line(k, v) for k, v in record["meta"].items()] + ["---", "", "# %s" % record["title"]]',
         'lines = ["---"] + [_meta_line(k, v) for k, v in record["meta"].items()] + ["---", "# %s" % record["title"]]'),
}


def run(directory, test):
    # -B: no bytecode cache. A break that keeps the file the same size, written within the same
    # second, would otherwise be masked by the cache of the unbroken reader.
    done = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_requirements.Requirements." + test],
                          cwd=directory, capture_output=True, text=True)
    return done.returncode == 0


def kit(directory):
    """Run the conformance kit against the whom.py in `directory`. Return (it passed, its summary line)."""
    done = subprocess.run([sys.executable, "-B", os.path.join("conformance", "run.py"), "--reader",
                           shlex.join([sys.executable, "-B", "whom.py"])], cwd=directory, capture_output=True, text=True)
    return done.returncode == 0, (done.stdout.strip().splitlines() or [done.stderr.strip()])[-1]


def check(number, source, test):
    """Break the reader for one requirement. Return (lines to print, problems)."""
    old, new = MUTANTS[number]
    if source.count(old) != 1:
        return [], ["R%d: the text to break was found %d times in whom.py, expected once" % (number, source.count(old))]
    lines, problems = [], []
    with tempfile.TemporaryDirectory() as directory:
        for name in ("examples", "tests", "conformance"):
            shutil.copytree(os.path.join(ROOT, name), os.path.join(directory, name),
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(os.path.join(ROOT, "README.md"), directory)
        with open(os.path.join(directory, "whom.py"), "w", encoding="utf-8") as handle:
            handle.write(source)
        if not run(directory, test):
            return [], ["R%d: %s fails on the unbroken reader" % (number, test)]
        with open(os.path.join(directory, "whom.py"), "w", encoding="utf-8") as handle:
            handle.write(source.replace(old, new))
        if run(directory, test):
            problems.append("R%d: %s still passes with the reader broken" % (number, test))
        else:
            lines.append("R%-2d red on the broken reader, green on the real one: %s" % (number, test))
        passed, summary = kit(directory)
        if passed:
            problems.append("R%d: the conformance kit passes the broken reader (%s)" % (number, summary))
        else:
            lines.append("R%-2d the conformance kit fails the broken reader: %s" % (number, summary))
    return lines, problems


def main():
    source = open(os.path.join(ROOT, "whom.py"), encoding="utf-8").read()
    bound = test_requirements.tests()
    numbers = [n for n, _ in test_requirements.requirements()]
    problems = []
    if sorted(MUTANTS) != numbers:
        problems.append("the mutants cover %s, the README lists %s" % (sorted(MUTANTS), numbers))
    with tempfile.TemporaryDirectory() as directory:  # the kit must pass the reader as it is, or its failures mean nothing
        shutil.copytree(os.path.join(ROOT, "conformance"), os.path.join(directory, "conformance"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(os.path.join(ROOT, "whom.py"), directory)
        passed, summary = kit(directory)
        if not passed:
            problems.append("the conformance kit fails the unbroken reader (%s)" % summary)
    # Each mutant has its own scratch folder, and the work is all in child processes, so they run side by side.
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
        found = list(pool.map(lambda n: check(n, source, bound.get(n, ["(no test)"])[0]), sorted(MUTANTS)))
    for lines, more in found:
        for line in lines:
            print(line)
        problems += more
    for problem in problems:
        print("PROBLEM " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
