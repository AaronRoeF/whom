"""Run the WHOM.md conformance kit against a reader. Standard library only.

    python3 conformance/run.py --reader "python3 whom.py"
    python3 conformance/run.py --reader "node my-reader.js" --case example-sam-rivera
    python3 conformance/run.py --reader "python3 whom.py" --write
    python3 conformance/run.py --reader "node my-reader.js" --ops lint,lint-file,serve,json,trim-900,trim-400

Every operation runs on every case, in a temporary copy of the case folder as
the working directory, with relative file names. Output is compared byte for
byte, with two exceptions: json.out is compared by value, and lint.out and
lint-file.out by whether their first line says `input.whom.md: ok` or not,
since the count of problems and the wording of each are the reader's own. Each mismatch prints one
line, then a summary: N cases, M checks, K failed. With --ops the summary ends
`, P skipped` for the checks of the operations left out. Exit status: 0 when
everything matches, 1 on any mismatch, 2 when the kit cannot run (no cases, a
reader that cannot be started, a usage error). With --write, the reader's
output becomes the new expected/ folder of each case. See README.md next to
this file.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile

CASES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases")
TIMEOUT = 60  # seconds for one operation
VERDICT = ("lint", "lint-file")  # compared by exit code and ok or not: counts and messages are not part of the format

# Each operation: its name, which is also its file in expected/, and the arguments the reader gets.
OPERATIONS = [
    ("lint", ["lint", "input.whom.md"]),
    ("lint-file", ["lint", "--file", "input.whom.md"]),
    ("serve", ["serve", "input.whom.md"]),
    ("json", ["json", "input.whom.md"]),
    ("trim-900", ["trim", "input.whom.md", "--max-chars", "900"]),
    ("trim-400", ["trim", "input.whom.md", "--max-chars", "400"]),
]


ALL_OPERATIONS = [name for name, _ in OPERATIONS] + ["merge"]


def operations(here):
    """The operations a case has: all of them, and merge when it has a fresh record."""
    found = list(OPERATIONS)
    if os.path.exists(os.path.join(here, "fresh.whom.md")):
        merge = ["merge", "input.whom.md", "fresh.whom.md"]
        if os.path.exists(os.path.join(here, "last_seen.json")):
            merge += ["--last-seen", "last_seen.json"]
        found.append(("merge", merge))
    return found


def reader_command(text):
    """Split the reader command. A path in it is taken from where the kit runs, not from the case folder.
    Raises ValueError when the command cannot be split, such as a quotation mark that is never closed."""
    words = shlex.split(text)
    for n, word in enumerate(words):
        if n and words[n - 1] == "-m":
            continue  # `python3 -m NAME`: a module name, even when a folder here has the same name
        # The program itself is looked up on PATH unless it names a folder, as a shell would do.
        if any(sep and sep in word for sep in (os.sep, os.altsep)) if n == 0 else os.path.exists(word):
            words[n] = os.path.abspath(word)
    return words


def working_copy(here, parent):
    """Copy a case's inputs, and not its expected/ folder, into `parent`. Return the copy.
    The reader runs in the copy, so a reader that writes files cannot change the case."""
    work = os.path.join(parent, os.path.basename(here))
    shutil.copytree(here, work, ignore=lambda folder, names: ["expected"] if folder == here else [])
    return work


class CannotRun(Exception):
    """The reader command could not be started at all."""


def run(reader, args, here):
    """Run one operation. Return (stdout bytes, exit code, stderr bytes), or None if it timed out."""
    try:
        done = subprocess.run(reader + args, cwd=here, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return None
    except OSError as problem:
        raise CannotRun(problem)
    return done.stdout, done.returncode, done.stderr


def _excerpt(data, at):
    """The part of the line around byte `at`, enough to see the difference."""
    start = max(data.rfind(b"\n", 0, at) + 1, at - 30)
    end = data.find(b"\n", at)
    end = min(len(data) if end < 0 else end + 1, at + 30)
    return repr(data[start:end].decode("utf-8", "replace"))


def text_difference(want, got):
    """None when the bytes are the same, else where they first differ."""
    if want == got:
        return None
    at = 0
    while at < min(len(want), len(got)) and want[at] == got[at]:
        at += 1
    line = want.count(b"\n", 0, at) + 1
    return "output differs at line %d: expected %s, got %s" % (line, _excerpt(want, at), _excerpt(got, at))


def _kind(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    return type(value).__name__


def _short(value):
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


def value_difference(want, got, path="$"):
    """None when two JSON values are the same, else the first place they differ.
    Key order does not matter; true is not 1."""
    if isinstance(want, dict) and isinstance(got, dict):
        for key in list(want) + [k for k in got if k not in want]:
            if key not in got:
                return "%s: key %s is missing" % (path, json.dumps(key))
            if key not in want:
                return "%s: key %s is not expected" % (path, json.dumps(key))
            found = value_difference(want[key], got[key], "%s.%s" % (path, key))
            if found:
                return found
        return None
    if isinstance(want, list) and isinstance(got, list):
        for n, (a, b) in enumerate(zip(want, got)):
            found = value_difference(a, b, "%s[%d]" % (path, n))
            if found:
                return found
        if len(want) != len(got):
            return "%s: %d items, expected %d" % (path, len(got), len(want))
        return None
    if _kind(want) == _kind(got) and want == got:
        return None
    return "%s: expected %s, got %s" % (path, _short(want), _short(got))


class KeyTwice(ValueError):
    """A JSON object names one key more than once."""


def _no_key_twice(pairs):
    found = {}
    for key, value in pairs:
        if key in found:
            raise KeyTwice("the key %s is there twice" % json.dumps(key))
        found[key] = value
    return found


def load_json(data):
    """Parse JSON from UTF-8 bytes. An object that names a key twice is an error: parsers disagree on which
    value it has. So is a byte-order mark, and any encoding but UTF-8: json.loads would accept both from bytes."""
    return json.loads(data.decode("utf-8"), object_pairs_hook=_no_key_twice)


def first_line(data):
    """The first line of an output, with its line ending. All of it when there is no line ending."""
    return data[:data.find(b"\n") + 1] or data


def says_ok(data):
    """Whether lint's first line says the document conforms: it ends `: ok`."""
    return first_line(data).rstrip(b"\r\n").endswith(b": ok")


def verdict_difference(want, got):
    """Compare what lint says of a document: ok or not. How many problems it counts, and how it words them, is
    each reader's own."""
    if says_ok(want) == says_ok(got):
        return None
    return "lint says %s, expected %s" % tuple(repr(first_line(data).decode("utf-8", "replace")) for data in (got, want))


def json_difference(want, got):
    """Compare by value. If the expected output is not JSON (an operation that failed), compare bytes."""
    try:
        want_value = load_json(want)
    except KeyTwice as problem:
        return "expected/json.out is not usable (%s)" % problem
    except ValueError:
        return text_difference(want, got)
    try:
        got_value = load_json(got)
    except ValueError as problem:
        return "output is not valid JSON (%s)" % problem
    found = value_difference(want_value, got_value)
    return None if found is None else "JSON differs at " + found


def _read(path):
    with open(path, "rb") as handle:
        return handle.read()


def compare(name, result, want, want_code):
    """The problems with one operation's result, or an empty list."""
    if result is None:
        return ["timed out after %d seconds" % TIMEOUT]
    got, code, err = result
    problems = []
    if code != want_code:
        problems.append("exit code %d, expected %s" % (code, json.dumps(want_code)))
    found = (json_difference if name == "json" else verdict_difference if name in VERDICT else text_difference)(want, got)
    if found:
        problems.append(found)
    if problems and err.strip():
        problems.append("stderr: " + err.strip().splitlines()[-1].decode("utf-8", "replace"))
    return problems


def orphans(case, here, ops, codes):
    """A line for each expected output that no operation of the case checks: an .out file, or a key of exit.json."""
    names = {name for name, _ in ops}
    expected = os.path.join(here, "expected")
    found = os.listdir(expected) if os.path.isdir(expected) else []
    lines = ["%s: expected/%s has no operation to check it" % (case, old)
             for old in sorted(found) if old.endswith(".out") and old[:-len(".out")] not in names]
    lines += ["%s: expected/exit.json has an exit code for %s, which is not an operation of this case" % (case, key)
              for key in sorted(codes) if key not in names]
    if "merge" not in names and os.path.exists(os.path.join(here, "last_seen.json")):
        lines.append("%s: last_seen.json is not used: the case has no fresh.whom.md" % case)
    return lines


def check(case, here, work, reader, selected=ALL_OPERATIONS):
    """Run a case in its working copy and compare with expected/. Return (number of checks, list of mismatch lines,
    number of checks skipped because their operation is not in `selected`).
    An expected output with no operation to check it counts as one failed check."""
    every = operations(here)
    ops = [op for op in every if op[0] in selected]
    expected = os.path.join(here, "expected")
    codes, codes_problem = {}, None
    try:
        codes = load_json(_read(os.path.join(expected, "exit.json")))
        if not isinstance(codes, dict):
            codes, codes_problem = {}, "expected/exit.json is not a JSON object"
    except FileNotFoundError:
        codes_problem = "expected/exit.json is missing"
    except ValueError as problem:
        codes_problem = "expected/exit.json is not valid JSON (%s)" % problem
    lines = []
    for name, args in ops:
        problems = []
        want_path = os.path.join(expected, name + ".out")
        want = _read(want_path) if os.path.exists(want_path) else None
        if want is None:
            problems.append("expected/%s.out is missing" % name)
        if codes_problem:
            problems.append(codes_problem)
        elif name not in codes:
            problems.append("expected/exit.json has no exit code for %s" % name)
        elif type(codes[name]) is not int:  # true is not 1, though Python says they are equal
            problems.append("expected/exit.json's exit code for %s is not an integer" % name)
        if not problems:
            problems = compare(name, run(reader, args, work), want, codes[name])
        if problems:
            lines.append("%s %s: %s" % (case, name, "; ".join(problems)))
    extra = orphans(case, here, every, codes)  # an operation that is skipped still owns its expected output
    return len(ops) + len(extra), lines + extra, len(every) - len(ops)


def collect(case, here, work, reader):
    """Run every operation of a case in its working copy. Return ({operation: result}, problem line or None)."""
    results = {}
    for name, args in operations(here):
        result = run(reader, args, work)
        if result is None:
            return None, "%s %s: timed out after %d seconds; nothing written for this case" % (case, name, TIMEOUT)
        results[name] = result
    if all(code == 2 for _, code, _ in results.values()):
        # A reader that was not found or does not know its arguments: its empty outputs are not expectations.
        return None, "%s: the reader exited 2 on every operation; nothing written for this case%s" % (
            case, _last_stderr(results))
    return results, None


def _last_stderr(results):
    last = [err.strip().splitlines()[-1].decode("utf-8", "replace") for _, _, err in results.values() if err.strip()]
    return "; stderr: " + last[-1] if last else ""


def store(here, results):
    """Replace a case's expected/ folder with what the reader printed."""
    expected = os.path.join(here, "expected")
    os.makedirs(expected, exist_ok=True)
    for old in os.listdir(expected):
        if old.endswith(".out") and old[:-len(".out")] not in results:
            os.remove(os.path.join(expected, old))
    for name, (got, _, _) in results.items():
        with open(os.path.join(expected, name + ".out"), "wb") as handle:
            handle.write(first_line(got) if name in VERDICT else got)  # no reader's wording becomes an expectation
    with open(os.path.join(expected, "exit.json"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({name: code for name, (_, code, _) in results.items()}, indent=2) + "\n")


def operation_names(text):
    """The operations a comma-separated --ops names. An unknown name is a usage error."""
    names = [name.strip() for name in text.split(",")]
    for name in names:
        if name not in ALL_OPERATIONS:
            raise argparse.ArgumentTypeError("unknown operation %r (the operations are %s)"
                                             % (name, ",".join(ALL_OPERATIONS)))
    return names


def main(argv):
    parser = argparse.ArgumentParser(description="Run the WHOM.md conformance kit against a reader.")
    parser.add_argument("--reader", required=True, help='the command that runs your reader, e.g. "python3 whom.py"')
    parser.add_argument("--case", help="run only the case with this folder name")
    parser.add_argument("--write", action="store_true", help="write each case's expected/ folder from this reader")
    parser.add_argument("--ops", default=",".join(ALL_OPERATIONS), type=operation_names,
                        help="comma-separated operations to run (default: all of %s); the rest are skipped"
                        % ",".join(ALL_OPERATIONS))
    options = parser.parse_args(argv)
    if options.write and options.ops != ALL_OPERATIONS:
        parser.error("--write writes every operation, so it cannot be combined with --ops")
    try:
        reader = reader_command(options.reader)
    except ValueError as problem:
        parser.error("--reader %r cannot be split into words: %s" % (options.reader, problem))
    if not reader:
        parser.error("--reader is empty")
    found = os.listdir(CASES) if os.path.isdir(CASES) else []
    cases = sorted(d for d in found if not d.startswith(".") and os.path.isdir(os.path.join(CASES, d)))
    if options.case is not None:
        if options.case not in cases:
            parser.error("no case named %r in %s" % (options.case, CASES))
        cases = [options.case]
    if not cases:
        print("no cases in %s" % CASES, file=sys.stderr)
        return 2
    total, skipped, lines, collected = 0, 0, [], {}
    try:
        for case in cases:
            here = os.path.join(CASES, case)
            if not os.path.exists(os.path.join(here, "input.whom.md")):
                total += 1
                lines.append("%s: input.whom.md is missing" % case)
                print(lines[-1])
                continue
            with tempfile.TemporaryDirectory() as scratch:
                work = working_copy(here, scratch)
                if options.write:
                    results, found = collect(case, here, work, reader)
                    total += 1
                    if found:
                        lines.append(found)
                        print(found)
                    else:
                        collected[here] = results
                    continue
                checks, found, left_out = check(case, here, work, reader, options.ops)
            total += checks
            skipped += left_out
            lines += found
            for line in found:
                print(line)
    except CannotRun as problem:
        print("cannot run the reader %r: %s" % (options.reader, problem), file=sys.stderr)
        return 2
    if options.write:
        # Nothing is written until every case has run. A reader that fails on everything (a crash, exit 1 each
        # time) would leave empty outputs that the same broken reader then passes, so none of it is written.
        everything = [result for results in collected.values() for result in results.values()]
        if everything and all(code != 0 for _, code, _ in everything):
            lines.append("the reader exited with an error on every operation of every case; nothing written%s"
                         % _last_stderr({n: r for n, r in enumerate(everything)}))
            print(lines[-1])
            collected = {}
        for here, results in collected.items():
            store(here, results)
        print("wrote expected/ for %d of %d cases" % (len(collected), len(cases)))
    else:
        print("%d cases, %d checks, %d failed%s" % (len(cases), total, len(lines),
                                                    ", %d skipped" % skipped if skipped else ""))
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
