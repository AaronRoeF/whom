"""Fixtures for the refresh tests: the Maya example as a 0.2 file, and a fresh 0.2 record for her.

Both helpers assert that what they return conforms, so a fixture that drifts
fails where it is built and not in the test that uses it.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import whom  # noqa: E402

BOARD = "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n"
PERSON = ("name", "emails", "phones", "org", "title")  # the person keys the example holds, in its order


def swap(text, old, new):
    """Replace `old` with `new`, failing loudly if `old` is not there exactly once."""
    if text.count(old) != 1:
        raise AssertionError("expected exactly one %r in the fixture, found %d" % (old, text.count(old)))
    return text.replace(old, new)


def _example():
    with open(os.path.join(ROOT, "examples", "maya-torres.whom.md"), encoding="utf-8") as handle:
        return handle.read()


def _header(text, overrides):
    """The text with front-matter keys rewritten. None removes a key; a new key goes before the closing `---`."""
    for key, value in overrides.items():
        line = re.compile(r"(?m)^%s:.*\n" % re.escape(key))
        found = len(line.findall(text.split("\n---\n", 1)[0] + "\n"))
        if found > 1:
            raise AssertionError("expected at most one `%s:` line in the fixture, found %d" % (key, found))
        new = "" if value is None else "%s: %s\n" % (key, value)
        if found:
            text = line.sub(lambda _: new, text, count=1)
        elif value is None:
            raise AssertionError("there is no `%s:` line in the fixture to remove" % key)
        else:
            text = swap(text, "\n---\n", "\n" + new + "---\n")
    return text


def maya_file(log=(), **header):
    """The Maya example as a 0.2 file, with `header` overrides and the `log` lines after the board-meeting entry."""
    text = _header(_example(), dict({"whom": "0.2"}, **header))  # the version line is rewritten whatever it says
    if log:
        text = swap(text, BOARD, BOARD + "".join(line + "\n" for line in log))
    problems = whom.lint(text, file=True)
    assert problems == [], "maya_file must conform: %s" % problems
    return text


def maya_fresh(entry=None, drop=(), **header):
    """A fresh 0.2 record for Maya, dated 2026-12-01: the example's person keys, less `drop`, with `header`
    overrides. With `entry`, a History section that holds only that line."""
    held = whom.parse(_example())["meta"]
    lines = ["---", "whom: 0.2", "owner: %s" % held["owner"], "as_of: 2026-12-01", "identity: confirmed", "quotes: no"]
    lines += [whom._meta_line(key, held[key]) for key in PERSON]
    text = "\n".join(lines + ["---", "", "# %s" % held["name"]]) + "\n"
    text = _header(text, dict({key: None for key in drop}, **header))
    if entry:
        text += "\n## History\n%s\n" % entry
    problems = whom.lint(text)
    assert problems == [], "maya_fresh must conform: %s" % problems
    return text
