"""Tests for the conformance runner. Run from the repository root:

    python3 -B -m unittest conformance.test_run -q

Each test builds a throwaway kit in a temporary folder: a copy of run.py, a few
cases and a fake reader. The fake reader prints the arguments it was given and
then the input file, so a passing run proves the runner passed the right
arguments, from the case folder, with relative file names.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

READER = r'''
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
if sys.argv[1] == "crash":
    raise RuntimeError("this reader fails on everything")  # exit 1, nothing on standard output
if sys.argv[1] == "usage":
    print("usage: reader OPERATION FILE", file=sys.stderr)
    sys.exit(2)
mode, args = sys.argv[1], sys.argv[2:]
if mode == "serve-only" and args[0] != "serve":  # a reader that only serves
    print("this reader does not do " + args[0], file=sys.stderr)
    sys.exit(2)
path = [a for a in args if a.endswith(".whom.md")][0]
with open(path, encoding="utf-8") as handle:
    text = handle.read()
if mode == "noisy":
    print("warning: this reader talks on standard error", file=sys.stderr)
if mode == "scribbler":  # a reader that writes where it runs
    os.makedirs("expected", exist_ok=True)
    for name in ("expected/lint.out", "expected/scribble.out", "notes.cache"):
        with open(name, "w") as handle:
            handle.write("scribbled\n")
if args[0] == "json":
    view = {"args": args, "text": text, "flag": True, "count": 1}
    if mode == "reordered":
        print(json.dumps(dict(reversed(list(view.items()))), separators=(",", ":")))
    elif mode == "one-for-true":
        view["flag"] = 1
        print(json.dumps(view, indent=2))
    elif mode == "float":
        view["count"] = 1.0
        print(json.dumps(view, indent=2))
    elif mode == "byte-order-mark":
        sys.stdout.write("\ufeff" + json.dumps(view, indent=2) + "\n")
    elif mode == "duplicate-key":
        print(json.dumps(view)[:-1] + ', "flag": false, "flag": true}')
    else:
        print(json.dumps(view, indent=2))
    sys.exit(0)
out = " ".join(args) + "\n" + text
if args[0] == "lint":  # the verdict on the first line, as whom.py prints it; then the arguments and the text
    bad = "problem" in text
    if mode == "other-verdict":
        bad = not bad
    count = 7 if mode == "other-words" else 1  # another count of problems, each worded another way
    out = "%s: %s\n" % (path, "%d problem(s)" % count if bad else "ok") + (out.upper() if mode == "other-words" else out)
if args[0] == "serve" and mode == "one-byte-off":
    out = out.replace("Dana", "Dina", 1)
if args[0] == "serve" and mode == "no-final-newline":
    out = out[:-1]
sys.stdout.write(out)
sys.exit(1 if args[0] == "lint" and "problem" in text and mode != "lenient" else 0)
'''

# Each case: its input, whether it has fresh.whom.md and last_seen.json.
CASES = {
    "one": ("name: Dana Okafor\nthere is a problem here\n", False, False),
    "two": ("name: Dana Okafor\n", True, False),
    "three": ("name: Dana Okafor\nnote: three\n", True, True),
}
CHECKS = 6 + 7 + 7


def expected(text, fresh, last_seen):
    """What the fake reader prints for each operation, written out by hand."""
    lint_exit = 1 if "problem" in text else 0
    out = {
        "lint.out": "input.whom.md: %s\n" % ("1 problem(s)" if lint_exit else "ok"),  # the first line only
        "lint-file.out": "input.whom.md: %s\n" % ("1 problem(s)" if lint_exit else "ok"),
        "serve.out": "serve input.whom.md\n" + text,
        "json.out": json.dumps({"args": ["json", "input.whom.md"], "text": text, "flag": True, "count": 1},
                               indent=2) + "\n",
        "trim-900.out": "trim input.whom.md --max-chars 900\n" + text,
        "trim-400.out": "trim input.whom.md --max-chars 400\n" + text,
    }
    codes = {"lint": lint_exit, "lint-file": lint_exit, "serve": 0, "json": 0, "trim-900": 0, "trim-400": 0}
    if fresh:
        merge = "merge input.whom.md fresh.whom.md" + (" --last-seen last_seen.json" if last_seen else "")
        out["merge.out"] = merge + "\n" + text
        codes["merge"] = 0
    out["exit.json"] = json.dumps(codes, indent=2) + "\n"
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


class RunnerTest(unittest.TestCase):

    def setUp(self):
        self.kit = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.kit)
        shutil.copy(os.path.join(HERE, "run.py"), self.kit)
        write(os.path.join(self.kit, "reader.py"), READER)
        for case, (text, fresh, last_seen) in CASES.items():
            here = os.path.join(self.kit, "cases", case)
            write(os.path.join(here, "input.whom.md"), text)
            if fresh:
                write(os.path.join(here, "fresh.whom.md"), "fresh\n")
            if last_seen:
                write(os.path.join(here, "last_seen.json"), "{}\n")

    def expect_by_hand(self):
        for case, spec in CASES.items():
            for name, text in expected(*spec).items():
                write(os.path.join(self.kit, "cases", case, "expected", name), text)

    def kit_run(self, *args, mode="normal", reader=None, env=None):
        if reader is None:
            reader = shlex.join([sys.executable, os.path.join(self.kit, "reader.py"), mode])
        done = subprocess.run([sys.executable, os.path.join(self.kit, "run.py"), "--reader", reader] + list(args),
                              cwd=self.kit, capture_output=True, text=True, env=env)
        self.assertNotIn("Traceback", done.stdout + done.stderr)
        return done

    def snapshot(self):
        """Every file under cases/ with its bytes."""
        found = {}
        for folder, _, names in os.walk(os.path.join(self.kit, "cases")):
            for name in names:
                with open(os.path.join(folder, name), "rb") as handle:
                    found[os.path.relpath(os.path.join(folder, name), self.kit)] = handle.read()
        return found

    def passes(self, done):
        self.assertEqual(done.stdout, "3 cases, %d checks, 0 failed\n" % CHECKS, done.stderr)
        self.assertEqual(done.returncode, 0)

    def test_a_reader_that_matches_passes(self):
        self.expect_by_hand()
        done = self.kit_run()
        self.assertEqual(done.stdout, "3 cases, %d checks, 0 failed\n" % CHECKS)
        self.assertEqual(done.returncode, 0)

    def test_a_relative_reader_path_is_taken_from_where_the_kit_is_run(self):
        self.expect_by_hand()
        done = self.kit_run(reader=shlex.join([sys.executable, "reader.py", "normal"]))
        self.assertEqual(done.stdout, "3 cases, %d checks, 0 failed\n" % CHECKS)
        self.assertEqual(done.returncode, 0)

    def test_serve_output_one_byte_off_fails_with_a_line_per_mismatch(self):
        self.expect_by_hand()
        done = self.kit_run(mode="one-byte-off")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 3 failed" % CHECKS)
        self.assertEqual([line.split(":")[0] for line in lines[:-1]], ["one serve", "three serve", "two serve"])
        self.assertIn("line 2", lines[0])
        self.assertIn("Dana", lines[0])
        self.assertIn("Dina", lines[0])
        self.assertEqual(done.returncode, 1)

    def test_lint_is_compared_by_ok_or_not_and_not_by_its_count_or_its_messages(self):
        self.expect_by_hand()
        self.passes(self.kit_run(mode="other-words"))  # 7 problems where 1 is expected: still not ok, so it matches
        done = self.kit_run(mode="other-verdict")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 6 failed" % CHECKS)
        self.assertEqual(sorted({line.split(":")[0].split()[1] for line in lines[:-1]}), ["lint", "lint-file"])
        self.assertEqual(done.returncode, 1)

    def test_write_keeps_the_first_line_of_lint_and_none_of_its_messages(self):
        self.assertEqual(self.kit_run("--write").returncode, 0)
        for name in ("lint.out", "lint-file.out"):
            with open(os.path.join(self.kit, "cases", "one", "expected", name), encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "input.whom.md: 1 problem(s)\n")
        self.passes(self.kit_run())
        self.passes(self.kit_run(mode="other-words"))

    def test_json_with_another_key_order_and_spacing_passes(self):
        self.expect_by_hand()
        done = self.kit_run(mode="reordered")
        self.assertEqual(done.stdout, "3 cases, %d checks, 0 failed\n" % CHECKS)
        self.assertEqual(done.returncode, 0)

    def test_json_true_and_one_are_different_values(self):
        self.expect_by_hand()
        done = self.kit_run(mode="one-for-true")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 3 failed" % CHECKS)
        self.assertTrue(all(line.split(":")[0].endswith(" json") and "flag" in line for line in lines[:-1]), lines)
        self.assertEqual(done.returncode, 1)

    def test_an_exit_code_that_differs_fails(self):
        self.expect_by_hand()
        done = self.kit_run(mode="lenient")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 2 failed" % CHECKS)
        self.assertEqual([line.split(":")[0] for line in lines[:-1]], ["one lint", "one lint-file"])
        self.assertIn("exit code 0, expected 1", lines[0])
        self.assertEqual(done.returncode, 1)

    def test_a_missing_expected_file_fails_cleanly(self):
        self.expect_by_hand()
        os.remove(os.path.join(self.kit, "cases", "two", "expected", "merge.out"))
        os.remove(os.path.join(self.kit, "cases", "one", "expected", "trim-400.out"))
        done = self.kit_run()
        self.assertEqual(done.stdout.splitlines(), [
            "one trim-400: expected/trim-400.out is missing",
            "two merge: expected/merge.out is missing",
            "3 cases, %d checks, 2 failed" % CHECKS,
        ])
        self.assertEqual(done.returncode, 1)

    def test_write_then_a_plain_run_passes(self):
        stale = os.path.join(self.kit, "cases", "one", "expected", "merge.out")
        write(stale, "left over from when the case had a fresh record\n")
        done = self.kit_run("--write")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertFalse(os.path.exists(stale))
        for case, spec in CASES.items():
            folder = os.path.join(self.kit, "cases", case, "expected")
            self.assertEqual(sorted(os.listdir(folder)), sorted(expected(*spec)), case)
            for name, text in expected(*spec).items():
                with open(os.path.join(folder, name), encoding="utf-8", newline="") as handle:
                    got = handle.read()
                if name.endswith(".json"):
                    self.assertEqual(json.loads(got), json.loads(text), (case, name))
                else:
                    self.assertEqual(got, text, (case, name))
        done = self.kit_run()
        self.assertEqual(done.stdout, "3 cases, %d checks, 0 failed\n" % CHECKS)
        self.assertEqual(done.returncode, 0)

    def test_case_runs_one_case(self):
        self.expect_by_hand()
        done = self.kit_run("--case", "two", mode="one-byte-off")
        self.assertEqual(done.stdout.splitlines()[-1], "1 cases, 7 checks, 1 failed")
        self.assertEqual(done.returncode, 1)
        done = self.kit_run("--case", "four")
        self.assertIn("four", done.stderr)
        self.assertEqual(done.returncode, 2)

    def test_a_right_reader_that_writes_to_standard_error_passes(self):
        self.expect_by_hand()
        self.passes(self.kit_run(mode="noisy"))

    def test_a_reader_that_cannot_start_exits_2(self):
        self.expect_by_hand()
        done = self.kit_run(reader="no-such-reader-anywhere --flag")
        self.assertEqual(done.returncode, 2)
        self.assertIn("no-such-reader-anywhere", done.stderr)
        self.assertEqual(done.stdout, "")

    def test_a_reader_command_with_an_open_quote_is_a_usage_error(self):
        self.expect_by_hand()
        done = self.kit_run(reader='python3 "reader.py')
        self.assertEqual(done.returncode, 2)
        self.assertIn("--reader", done.stderr)
        self.assertEqual(done.stdout, "")

    def test_json_one_and_one_point_zero_are_the_same_number(self):
        self.expect_by_hand()
        self.passes(self.kit_run(mode="float"))

    def test_json_with_a_key_twice_fails(self):
        self.expect_by_hand()
        done = self.kit_run(mode="duplicate-key")  # the last `flag` is the right one; a lenient parser would pass it
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 3 failed" % CHECKS)
        self.assertTrue(all(line.split(":")[0].endswith(" json") and "flag" in line and "twice" in line
                            for line in lines[:-1]), lines)
        self.assertEqual(done.returncode, 1)

    def test_a_missing_final_newline_fails(self):
        self.expect_by_hand()
        done = self.kit_run(mode="no-final-newline")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 3 failed" % CHECKS)
        self.assertEqual([line.split(":")[0] for line in lines[:-1]], ["one serve", "three serve", "two serve"])
        self.assertEqual(done.returncode, 1)

    def test_an_expected_output_with_no_operation_to_check_it_is_reported(self):
        self.expect_by_hand()
        write(os.path.join(self.kit, "cases", "one", "expected", "merge.out"), "the case has no fresh record\n")
        write(os.path.join(self.kit, "cases", "two", "expected", "trim-200.out"), "no such operation\n")
        codes = expected(*CASES["three"])["exit.json"]
        write(os.path.join(self.kit, "cases", "three", "expected", "exit.json"),
              json.dumps(dict(json.loads(codes), **{"trim-200": 0}), indent=2) + "\n")
        done = self.kit_run()
        self.assertEqual(done.stdout.splitlines(), [
            "one: expected/merge.out has no operation to check it",
            "three: expected/exit.json has an exit code for trim-200, which is not an operation of this case",
            "two: expected/trim-200.out has no operation to check it",
            "3 cases, %d checks, 3 failed" % (CHECKS + 3),
        ])
        self.assertEqual(done.returncode, 1)

    def test_an_exit_code_that_is_not_an_integer_fails(self):
        self.expect_by_hand()
        path = os.path.join(self.kit, "cases", "one", "expected", "exit.json")
        codes = json.loads(expected(*CASES["one"])["exit.json"])
        self.assertEqual(codes["lint"], 1)  # precondition: in Python, True == 1
        for wrong in (True, 1.0, "1"):
            write(path, json.dumps(dict(codes, lint=wrong), indent=2) + "\n")
            done = self.kit_run()
            self.assertEqual(done.stdout.splitlines(), [
                "one lint: expected/exit.json's exit code for lint is not an integer",
                "3 cases, %d checks, 1 failed" % CHECKS,
            ], wrong)
            self.assertEqual(done.returncode, 1)

    def test_a_reader_that_writes_files_cannot_change_the_cases(self):
        self.expect_by_hand()
        before = self.snapshot()
        self.passes(self.kit_run(mode="scribbler"))
        self.assertEqual(self.snapshot(), before)
        done = self.kit_run("--write", mode="scribbler")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.snapshot(), before)  # --write wrote what the reader printed and nothing else

    def test_the_word_after_dash_m_is_a_module_name_and_not_a_path(self):
        self.expect_by_hand()
        os.mkdir(os.path.join(self.kit, "reader"))  # a folder with the module's name, where the kit is run
        env = dict(os.environ, PYTHONPATH=self.kit)
        self.passes(self.kit_run(reader=shlex.join([sys.executable, "-m", "reader", "normal"]), env=env))

    def test_json_that_starts_with_a_byte_order_mark_fails(self):
        self.expect_by_hand()
        done = self.kit_run(mode="byte-order-mark")
        lines = done.stdout.splitlines()
        self.assertEqual(lines[-1], "3 cases, %d checks, 3 failed" % CHECKS)
        self.assertTrue(all(line.split(":")[0].endswith(" json") and "not valid JSON" in line for line in lines[:-1]), lines)
        self.assertEqual(done.returncode, 1)

    def test_write_refuses_a_reader_that_cannot_start(self):
        self.expect_by_hand()
        before = self.snapshot()
        for reader in ("no-such-reader-anywhere", shlex.join([sys.executable, "no-such-file.py"]),
                       shlex.join([sys.executable, os.path.join(self.kit, "reader.py"), "usage"])):
            done = self.kit_run("--write", reader=reader)
            self.assertNotEqual(done.returncode, 0, reader)
            self.assertNotIn("wrote expected/ for 3", done.stdout)
            self.assertEqual(self.snapshot(), before, reader)  # nothing was written over the expected outputs

    def test_write_refuses_a_reader_that_fails_on_every_operation(self):
        self.expect_by_hand()
        before = self.snapshot()
        done = subprocess.run([sys.executable, os.path.join(self.kit, "run.py"), "--write", "--reader",
                               shlex.join([sys.executable, os.path.join(self.kit, "reader.py"), "crash"])],
                              cwd=self.kit, capture_output=True, text=True)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("every operation of every case", done.stdout)
        self.assertIn("wrote expected/ for 0 of 3 cases", done.stdout)
        self.assertEqual(self.snapshot(), before)
        # One operation that works is enough: lint may exit 1 everywhere, and that is an answer.
        done = self.kit_run("--write", "--case", "one")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_ops_runs_only_the_named_operations(self):
        self.expect_by_hand()
        done = self.kit_run("--ops", "serve", mode="serve-only")
        self.assertEqual(done.stdout, "3 cases, 3 checks, 0 failed, %d skipped\n" % (CHECKS - 3))
        self.assertEqual(done.returncode, 0)
        # Every operation but one is skipped, and a skipped operation's expected output is not an orphan.
        done = self.kit_run("--ops", "serve,json", mode="one-byte-off")
        self.assertEqual(done.stdout.splitlines()[-1], "3 cases, 6 checks, 3 failed, %d skipped" % (CHECKS - 6))
        self.assertEqual(done.returncode, 1)

    def test_an_unknown_op_is_a_usage_error(self):
        self.expect_by_hand()
        done = self.kit_run("--ops", "serve,frobnicate")
        self.assertEqual(done.returncode, 2)
        self.assertIn("unknown operation", done.stderr)
        self.assertIn("frobnicate", done.stderr)
        self.assertEqual(done.stdout, "")

    def test_with_no_cases_the_kit_cannot_run(self):
        shutil.rmtree(os.path.join(self.kit, "cases"))
        done = self.kit_run()
        self.assertEqual(done.returncode, 2)
        self.assertIn("no cases", done.stderr)

    def test_a_last_seen_file_with_no_fresh_record_is_reported(self):
        self.expect_by_hand()
        write(os.path.join(self.kit, "cases", "one", "last_seen.json"), "{}\n")
        done = self.kit_run()
        self.assertEqual(done.stdout.splitlines(), [
            "one: last_seen.json is not used: the case has no fresh.whom.md",
            "3 cases, %d checks, 1 failed" % (CHECKS + 1),
        ])
        self.assertEqual(done.returncode, 1)


if __name__ == "__main__":
    unittest.main()
