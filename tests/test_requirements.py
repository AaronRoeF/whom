"""One test per requirement in README.md, plus the checks that keep the two in step.

Run: python3 -m unittest tests.test_requirements

Each `test_rNN_...` proves the requirement of the same number. Every test
first proves that the case it is about is really present (a test that
passes on an empty input proves nothing), then asserts the effect.
`tests/mutants.py` breaks the reader once per requirement and expects that
requirement's test to fail.
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import whom  # noqa: E402


def slurp(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as handle:
        return handle.read()


def swap(text, old, new):
    """Replace `old` with `new`, failing loudly if `old` is not there to replace."""
    if text.count(old) != 1:
        raise AssertionError("expected exactly one %r in the fixture, found %d" % (old, text.count(old)))
    return text.replace(old, new)


FULL = slurp("examples", "dana-okafor.whom.md")
KEPT = slurp("examples", "dana-okafor.kept.whom.md")
UNKNOWN = slurp("examples", "unknown.whom.md")
AMBIGUOUS = slurp("examples", "ambiguous.whom.md")

BASE = """---
whom: 0.1
holder: Riley Chen
as_of: 2026-11-28
known: true
identity: confirmed
tier: quoted
name: Dana Okafor
---

# Dana Okafor

## Who
- Sponsor contact for the 2027 summit. [crm 2026-11-20]

## Owed
- O1 I owe: Send the sponsor deck. (open) [mail 2026-11-16]

## Mutual
- M1 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
"""

# What a program produced on a later day. It holds two things a program may
# not add (an Owed entry it marked as confirmed, a Mutual entry it marked as
# attested) beside two it may (an unconfirmed Owed entry, a proposal).
FRESH = """---
whom: 0.1
holder: Riley Chen
as_of: 2026-12-05
known: true
identity: confirmed
tier: derived
name: Dana Okafor
---

# Dana Okafor

## History
- Last contact 2026-12-03, a call. [calendar 2026-12-03]

## Owed
- O1 They owe: Send the revised contract. (open) [mail 2026-12-04]
- O2 They owe: Confirm the headcount. (open, unconfirmed) [mail 2026-12-04]

## Mutual
- M1 attested 2026-12-01: Dana joins the programme committee.
  - mine: [mail 2026-12-01]
  - theirs: [mail 2026-12-01]
- M2 proposed 2026-12-02: The walkthrough moves to January.
  - mine: [mail 2026-12-02]
"""

PRIVATE = ["## Private", "Under pressure to show results", "Her budget owner leaves in January",
           "## Call log", "## Ideas", "relationship: customer", "tags: [sponsor, summit-2027]",
           "Keep her copied on anything about the keynote."]


class Requirements(unittest.TestCase):

    def setUp(self):
        for name, text in (("BASE", BASE), ("FRESH", FRESH), ("FULL", FULL), ("UNKNOWN", UNKNOWN),
                           ("AMBIGUOUS", AMBIGUOUS)):
            self.assertEqual(whom.lint(text), [], "the %s fixture must conform before it is broken" % name)
        self.assertEqual(whom.lint(KEPT, kept=True), [], "the KEPT fixture must conform as a kept file")

    def test_r01_every_claim_ends_with_a_source_and_a_date(self):
        unsourced = swap(BASE, "summit. [crm 2026-11-20]", "summit.")
        problems = whom.lint(unsourced)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("Who line 1", problems[0])

    def test_r02_a_derived_record_contains_no_quoted_text(self):
        self.assertIn('"Agreed. Gold it is."', BASE)
        problems = whom.lint(swap(BASE, "tier: quoted", "tier: derived"))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("quoted text", problems[0])

    def test_r03_a_record_for_someone_not_known_has_no_sections(self):
        self.assertIn("known: false", UNKNOWN)
        problems = whom.lint(UNKNOWN + "\n## Who\n- Works at Northwind. [crm 2026-11-20]\n")
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("no sections", problems[0])

    def test_r04_an_ambiguous_record_lists_at_least_two_candidates(self):
        one = swap(AMBIGUOUS, ', "Dana Okoro <dana@okoro-design.example>"', "")
        self.assertEqual(whom.to_json(one)["candidates"], ["Dana Okafor <dana@acme-robotics.example>"])
        problems = whom.lint(one)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("at least two", problems[0])

    def test_r05_attested_is_rejected_without_evidence_from_both_people(self):
        one_sided = swap(BASE, '  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
        entry = whom.to_json(one_sided)["mutual"][0]
        self.assertEqual((entry["status"], entry["theirs"]), ("attested", None))
        problems = whom.lint(one_sided)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("evidence from both people", problems[0])

    def test_r06_a_refresh_adds_only_unconfirmed_owed_entries(self):
        offered = {c["text"]: c["confirmed"] for c in whom.to_json(FRESH)["owed"]}
        self.assertEqual(offered, {"Send the revised contract.": True, "Confirm the headcount.": False})
        owed = {c["text"]: c["confirmed"] for c in whom.to_json(whom.merge(BASE, FRESH))["owed"]}
        self.assertEqual(owed, {"Send the sponsor deck.": True, "Confirm the headcount.": False})

    def test_r07_a_refresh_adds_only_proposed_mutual_entries(self):
        offered = {d["statement"]: d["status"] for d in whom.to_json(FRESH)["mutual"]}
        self.assertEqual(offered, {"Dana joins the programme committee.": "attested",
                                   "The walkthrough moves to January.": "proposed"})
        mutual = {d["statement"]: d["status"] for d in whom.to_json(whom.merge(BASE, FRESH))["mutual"]}
        self.assertEqual(mutual, {"Acme takes the gold sponsorship for 2027 at $40,000.": "attested",
                                  "The walkthrough moves to January.": "proposed"})

    def test_r08_a_superseded_mutual_entry_names_its_successor(self):
        self.assertEqual(whom.to_json(FULL)["mutual"][0]["status"], "superseded")
        problems = whom.lint(swap(FULL, "  - superseded by: M2\n", ""))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("names its successor", problems[0])

    def test_r09_the_same_statement_on_the_same_date_gives_the_same_match_code(self):
        mine = whom.match_code("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-17")
        theirs = whom.match_code("  ACME takes the  gold sponsorship for 2027 at $40,000 ", "2026-11-17")
        another_day = whom.match_code("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-18")
        self.assertNotEqual(mine, another_day, "the code must depend on what it is given")
        self.assertEqual(mine, theirs)
        self.assertEqual(mine, "58b7c20d01c4d190")

    def test_r10_a_refresh_leaves_every_line_the_holder_wrote_unchanged(self):
        merged = whom.merge(KEPT, FRESH)
        self.assertIn("- Last contact 2026-12-03, a call. [calendar 2026-12-03]", merged)
        self.assertNotIn("Last contact 2026-11-20", merged, "the refresh must have happened")
        front, body = KEPT.split("\n---\n", 1)
        own_keys = [line for line in front.splitlines() if line.split(":")[0] in ("relationship", "met", "tags")]
        self.assertEqual(len(own_keys), 3)
        sections = re.split(r"(?m)^## ", body)
        holders = [s for s in sections if s.split("\n", 1)[0] in ("Who", "Mutual", "Private", "Call log", "Ideas")]
        self.assertEqual(len(holders), 5)
        confirmed = [line for line in body.splitlines() if line.startswith("- O1 ") and "unconfirmed" not in line]
        self.assertEqual(len(confirmed), 1)
        theirs = own_keys + confirmed + ["Sponsor contact. Keep her copied on anything about the keynote."]
        for section in holders:
            theirs += [line for line in section.splitlines() if line.strip()]
        merged_lines = merged.splitlines()
        missing = [line for line in theirs if line not in merged_lines and "## " + line not in merged_lines]
        self.assertEqual(missing, [])

    def test_r11_serving_removes_private_sections_and_undefined_keys(self):
        for private in PRIVATE:
            self.assertIn(private, KEPT)
        served = whom.serve(KEPT)
        self.assertEqual([private for private in PRIVATE if private in served], [])
        self.assertEqual(whom.lint(served), [])
        self.assertIn("## Owed", served)

    def test_r12_a_budget_is_met_and_what_was_left_out_is_listed(self):
        self.assertGreater(len(FULL), 600)
        before = whom.to_json(FULL)
        self.assertEqual([name for name in ("who", "history", "owed", "mutual") if not before[name]], [])
        cut = whom.trim(FULL, 600)
        self.assertLessEqual(len(cut), 600)
        after = whom.to_json(cut)
        gone = [name for name in ("who", "history", "owed", "mutual") if not after[name]]
        self.assertEqual(gone, ["who", "history", "mutual"])
        self.assertEqual(sorted(after.get("omitted", [])), sorted(gone))
        self.assertEqual(whom.lint(cut), [])

    def test_r13_past_history_is_dropped_before_any_owed_entry_or_mutual_entry(self):
        before = whom.to_json(FULL)
        self.assertEqual((len(before["history"]), len(before["owed"]), len(before["mutual"])), (5, 3, 3))
        cut = whom.to_json(whom.trim(FULL, len(FULL) - 1))
        self.assertEqual([entry["date"] for entry in cut["history"]], ["2026-12-03"])
        self.assertGreater(cut["history"][0]["date"], cut["as_of"])
        self.assertEqual((len(cut["owed"]), len(cut["mutual"])), (3, 3))

    def test_r14_the_json_view_holds_nothing_absent_from_the_served_record(self):
        private = ("budget owner", "Under pressure", "Call log", "Ideas", "relationship", "summit-2027", "Keep her copied")
        for text in private:
            self.assertIn(text, KEPT)
        view = json.dumps(whom.to_json(KEPT))
        leaked = [text for text in private if text in view]
        self.assertEqual(leaked, [])
        self.assertEqual(whom.to_json(KEPT), whom.to_json(whom.serve(KEPT)))

    def test_r15_a_who_label_is_reported_whatever_it_is(self):
        labelled = swap(BASE, "- Sponsor contact for the 2027 summit. [crm 2026-11-20]",
                        "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n"
                        "- Family: Two children. [notes 2025-06-01]\n"
                        "- Favourite team: The local hockey side. [texts 2026-01-09]")
        self.assertEqual(whom.lint(labelled), [])
        who = whom.to_json(labelled)["who"]
        self.assertEqual([(line["label"], line["text"]) for line in who],
                         [(None, "Sponsor contact for the 2027 summit."), ("Family", "Two children."),
                          ("Favourite team", "The local hockey side.")])



# ---------------------------------------------------------------- README and tests stay in step

EARS = [
    ("ubiquitous", r"^(The|A|An) [^,]+? SHALL [^.]+\.$"),
    ("event", r"^WHEN [^,]+, (the|a|an) [^,]+? SHALL [^.]+\.$"),
    ("state", r"^WHILE [^,]+, (the|a|an) [^,]+? SHALL [^.]+\.$"),
    ("optional", r"^WHERE [^,]+, (the|a|an) [^,]+? SHALL [^.]+\.$"),
    ("unwanted", r"^IF [^,]+, THEN (the|a|an) [^,]+? SHALL [^.]+\.$"),
]


def requirements():
    """[(number, text)] from the Requirements section of README.md."""
    section = slurp("README.md").split("\n## Requirements\n", 1)[1].split("\n## ", 1)[0]
    return [(int(n), text) for n, text in re.findall(r"(?m)^- \*\*R(\d+)\.\*\* (.+)$", section)]


def tests():
    """{number: [test name]} for the requirement tests above."""
    found = {}
    for name in dir(Requirements):
        match = re.match(r"test_r(\d+)_", name)
        if match:
            found.setdefault(int(match.group(1)), []).append(name)
    return found


class InStep(unittest.TestCase):

    def test_the_readme_lists_requirements_numbered_from_one(self):
        numbers = [n for n, _ in requirements()]
        self.assertGreaterEqual(len(numbers), 14)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_every_requirement_is_in_ears_form(self):
        not_ears = []
        for number, text in requirements():
            plain = text.replace("`", "")
            if text.count("SHALL") != 1 or not any(re.match(pattern, plain) for _, pattern in EARS):
                not_ears.append("R%d: %s" % (number, text))
        self.assertEqual(not_ears, [])

    def test_all_five_ears_patterns_are_recognised(self):
        used = {kind for _, text in requirements() for kind, pattern in EARS if re.match(pattern, text.replace("`", ""))}
        self.assertEqual(used, {kind for kind, _ in EARS})

    def test_every_requirement_has_exactly_one_test_and_every_test_a_requirement(self):
        bound = tests()
        self.assertEqual(sorted(bound), [n for n, _ in requirements()])
        self.assertEqual({n: names for n, names in bound.items() if len(names) != 1}, {})


if __name__ == "__main__":
    unittest.main()
