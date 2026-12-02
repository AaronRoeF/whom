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
import json, sys
mode, args = sys.argv[1], sys.argv[2:]
path = [a for a in args if a.endswith(".whom.md")][0]
with open(path, encoding="utf-8") as handle:
    text = handle.read()
if args[0] == "json":
    view = {"args": args, "text": text, "flag": True}
    if mode == "reordered":
        print(json.dumps(dict(reversed(list(view.items()))), separators=(",", ":")))
    elif mode == "one-for-true":
        view["flag"] = 1
        print(json.dumps(view, indent=2))
    else:
        print(json.dumps(view, indent=2))
    sys.exit(0)
out = " ".join(args) + "\n" + text
if args[0] == "serve" and mode == "one-byte-off":
    out = out.replace("Dana", "Dina", 1)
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
        "lint.out": "lint input.whom.md\n" + text,
        "lint-file.out": "lint --file input.whom.md\n" + text,
        "serve.out": "serve input.whom.md\n" + text,
        "json.out": json.dumps({"args": ["json", "input.whom.md"], "text": text, "flag": True}, indent=2) + "\n",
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

    def kit_run(self, *args, mode="normal", reader=None):
        if reader is None:
            reader = shlex.join([sys.executable, os.path.join(self.kit, "reader.py"), mode])
        done = subprocess.run([sys.executable, os.path.join(self.kit, "run.py"), "--reader", reader] + list(args),
                              cwd=self.kit, capture_output=True, text=True)
        self.assertNotIn("Traceback", done.stdout + done.stderr)
        return done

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


if __name__ == "__main__":
    unittest.main()
