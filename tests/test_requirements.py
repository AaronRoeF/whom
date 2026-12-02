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
import shlex
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import whom  # noqa: E402
from fixtures import maya_file, maya_fresh  # noqa: E402


def slurp(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as handle:
        return handle.read()


def swap(text, old, new):
    """Replace `old` with `new`, failing loudly if `old` is not there to replace."""
    if text.count(old) != 1:
        raise AssertionError("expected exactly one %r in the fixture, found %d" % (old, text.count(old)))
    return text.replace(old, new)


FULL = slurp("examples", "dana-okafor.whom.md")
FILE = slurp("examples", "dana-okafor.file.whom.md")
UNKNOWN = slurp("examples", "unknown.whom.md")
AMBIGUOUS = slurp("examples", "ambiguous.whom.md")

BASE = """---
whom: 0.1
owner: Riley Chen
as_of: 2026-11-28
identity: confirmed
quotes: yes
name: Dana Okafor
---

# Dana Okafor

## Who
- Sponsor contact for the 2027 summit. [crm 2026-11-20]

## Open
- O1 I will: Send the sponsor deck. [mail 2026-11-16]

## Mutual
- M1 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
"""

# What a program produced on a later day. It holds two things a program may
# not add (an Open line it did not mark unconfirmed, a Mutual entry it wrote
# as agreed) beside two it may (an unconfirmed Open line, a proposed entry).
FRESH = """---
whom: 0.1
owner: Riley Chen
as_of: 2026-12-05
identity: confirmed
quotes: no
name: Dana Okafor
---

# Dana Okafor

## History
- Last contact 2026-12-03, a call. [calendar 2026-12-03]

## Open
- O1 They will: Send the revised contract. [mail 2026-12-04]
- O2 They will: Confirm the headcount. (unconfirmed) [mail 2026-12-04]

## Mutual
- M1 2026-12-01: Dana joins the program committee.
  - mine: [mail 2026-12-01]
  - theirs: [mail 2026-12-01]
- M2 proposed 2026-12-02: The walkthrough moves to January.
  - mine: [mail 2026-12-02]
"""

PRIVATE = ["## Private", "Under pressure to show results", "Her manager leaves in January",
           "## Prep", "## Ideas", "relationship: customer", "tags: [sponsor, summit-2027]",
           "Keep her copied on anything about the keynote."]


class Requirements(unittest.TestCase):

    def setUp(self):
        for name, text in (("BASE", BASE), ("FRESH", FRESH), ("FULL", FULL), ("UNKNOWN", UNKNOWN),
                           ("AMBIGUOUS", AMBIGUOUS)):
            self.assertEqual(whom.lint(text), [], "the %s fixture must conform before it is broken" % name)
        self.assertEqual(whom.lint(FILE, file=True), [], "the FILE fixture must conform as a file")

    def test_r01_every_claim_ends_with_a_source_and_a_date(self):
        unsourced = swap(BASE, "summit. [crm 2026-11-20]", "summit.")
        problems = whom.lint(unsourced)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("Who line 1", problems[0])

    def test_r02_a_record_that_states_quotes_no_contains_no_quoted_text(self):
        self.assertIn('"Agreed. Gold it is."', BASE)
        problems = whom.lint(swap(BASE, "quotes: yes", "quotes: no"))
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("quoted text", problems[0])

    def test_r03_a_record_for_someone_unknown_or_ambiguous_has_no_sections(self):
        self.assertIn("identity: unknown", UNKNOWN)
        self.assertIn("identity: ambiguous", AMBIGUOUS)
        for text in (UNKNOWN, AMBIGUOUS):
            problems = whom.lint(text + "\n## Who\n- Works at Northwind. [crm 2026-11-20]\n")
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("no sections", problems[0])

    def test_r04_an_ambiguous_record_lists_at_least_two_candidates(self):
        one = swap(AMBIGUOUS, ', "Dana Okoro <dana@okoro-design.example>"', "")
        self.assertEqual(whom.to_json(one)["candidates"], ["Dana Okafor <dana@acme-robotics.example>"])
        problems = whom.lint(one)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("at least two", problems[0])

    def test_r05_an_entry_that_is_not_proposed_needs_evidence_from_both_people(self):
        one_sided = swap(BASE, '  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
        entry = whom.to_json(one_sided)["mutual"][0]
        self.assertEqual((entry["status"], entry["theirs"]), ("agreed", None))
        problems = whom.lint(one_sided)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("evidence from both people", problems[0])
        # The same entry, with the same one person's words, is fine as `proposed`.
        self.assertEqual(whom.lint(swap(one_sided, "- M1 2026-11-17:", "- M1 proposed 2026-11-17:")), [])

    def test_r06_a_refresh_adds_only_unconfirmed_open_lines(self):
        offered = {o["text"]: o["confirmed"] for o in whom.to_json(FRESH)["open"]}
        self.assertEqual(offered, {"Send the revised contract.": True, "Confirm the headcount.": False})
        lines = {o["text"]: o["confirmed"] for o in whom.to_json(whom.merge(BASE, FRESH))["open"]}
        # The line the fresh record does not mark is added with the mark: a program does not confirm a promise.
        self.assertEqual(lines, {"Send the sponsor deck.": True, "Send the revised contract.": False,
                                 "Confirm the headcount.": False})

    def test_r07_a_refresh_adds_only_proposed_mutual_entries(self):
        offered = {m["statement"]: m["status"] for m in whom.to_json(FRESH)["mutual"]}
        self.assertEqual(offered, {"Dana joins the program committee.": "agreed",
                                   "The walkthrough moves to January.": "proposed"})
        mutual = {m["statement"]: m["status"] for m in whom.to_json(whom.merge(BASE, FRESH))["mutual"]}
        self.assertEqual(mutual, {"Acme takes the gold sponsorship for 2027 at $40,000.": "agreed",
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

    def test_r10_a_refresh_leaves_every_line_that_is_the_owners_unchanged(self):
        merged = whom.merge(FILE, FRESH)
        self.assertIn("- Last contact 2026-12-03, a call. [calendar 2026-12-03]", merged)
        self.assertNotIn("Last contact 2026-11-20", merged, "the refresh must have happened")
        front, body = FILE.split("\n---\n", 1)
        own_keys = [line for line in front.splitlines() if line.split(":")[0] in ("relationship", "met", "tags")]
        self.assertEqual(len(own_keys), 3)
        sections = re.split(r"(?m)^## ", body)
        owners = [s for s in sections if s.split("\n", 1)[0] in ("Who", "Mutual", "Private", "Prep", "Ideas")]
        self.assertEqual(len(owners), 5)
        open_line = [line for line in body.splitlines() if line.startswith("- O1 ") and "unconfirmed" not in line]
        labelled = [line for line in body.splitlines() if line.startswith("- Kept: ")]
        self.assertEqual((len(open_line), len(labelled)), (1, 1))
        theirs = own_keys + open_line + labelled + ["Sponsor contact. Keep her copied on anything about the keynote."]
        for section in owners:
            theirs += [line for line in section.splitlines() if line.strip()]
        merged_lines = merged.splitlines()
        missing = [line for line in theirs if line not in merged_lines and "## " + line not in merged_lines]
        self.assertEqual(missing, [])

    def test_r11_making_a_record_removes_private_sections_and_undefined_keys(self):
        for private in PRIVATE:
            self.assertIn(private, FILE)
        record = whom.serve(FILE)
        self.assertEqual([private for private in PRIVATE if private in record], [])
        self.assertEqual(whom.lint(record), [])
        self.assertIn("## Open", record)

    def test_r12_a_size_limit_is_met_and_what_was_left_out_is_listed(self):
        self.assertGreater(len(FULL), 600)
        before = whom.to_json(FULL)
        self.assertEqual([name for name in ("who", "history", "open", "mutual") if not before[name]], [])
        cut = whom.trim(FULL, 600)
        self.assertLessEqual(len(cut), 600)
        after = whom.to_json(cut)
        gone = [name for name in ("who", "history", "open", "mutual") if not after[name]]
        self.assertEqual(gone, ["who", "history", "mutual"])
        self.assertEqual(sorted(after.get("omitted", [])), sorted(gone))
        self.assertEqual(whom.lint(cut), [])

    def test_r13_the_oldest_log_entry_is_dropped_before_any_other_line(self):
        before = whom.to_json(FULL)
        log = [entry for entry in before["history"] if entry["date"] and entry["date"] <= before["as_of"]]
        self.assertEqual([entry["date"] for entry in log], ["2026-11-20", "2026-11-17", "2026-11-16", "2026-09-10"])
        cut = whom.to_json(whom.trim(FULL, len(FULL) - 1))
        self.assertEqual(cut["history"], [entry for entry in before["history"] if entry["date"] != "2026-09-10"])
        for name in ("who", "open", "mutual"):
            self.assertEqual(cut[name], before[name])

    def test_r14_the_json_view_holds_nothing_absent_from_the_record(self):
        private = ("Her manager", "Under pressure", "Prep", "Ideas", "relationship", "summit-2027", "Keep her copied")
        for text in private:
            self.assertIn(text, FILE)
        view = json.dumps(whom.to_json(FILE))
        leaked = [text for text in private if text in view]
        self.assertEqual(leaked, [])
        self.assertEqual(whom.to_json(FILE), whom.to_json(whom.serve(FILE)))

    def test_r15_a_label_on_a_who_line_or_a_history_line_is_reported_whatever_it_is(self):
        labelled = swap(BASE, "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n",
                        "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n"
                        "- Family: Two children. [notes 2025-06-01]\n"
                        "- Favourite team: The local hockey side. [texts 2026-01-09]\n"
                        "\n## History\n"
                        "- Last contact 2026-11-20, a call. [calendar 2026-11-20]\n"
                        "- Waiting on: Their legal review. [mail 2026-11-25]\n")
        self.assertEqual(whom.lint(labelled), [])
        view = whom.to_json(labelled)
        self.assertEqual([(line["label"], line["text"]) for line in view["who"]],
                         [(None, "Sponsor contact for the 2027 summit."), ("Family", "Two children."),
                          ("Favourite team", "The local hockey side.")])
        self.assertEqual([(line["label"], line["text"]) for line in view["history"]],
                         [(None, "Last contact 2026-11-20, a call."), ("Waiting on", "Their legal review.")])

    def test_r16_a_refresh_files_each_marked_open_line_under_history(self):
        marked = swap(BASE, "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n",
                      "- O1 I will: Send the sponsor deck. (done, due 2026-11-30, from M1) [mail 2026-11-16]\n"
                      "- O2 They will: Return the signed order form. (done) [mail 2026-11-17]\n"
                      "- O3 I will: Share the full attendee list. (dropped) [notes 2026-11-02]\n"
                      "- O4 They will: Send a draft press release. (dropped) [mail 2026-10-30]\n"
                      "- O5 I will: Book the venue walkthrough. [mail 2026-11-21]\n")
        self.assertEqual(whom.lint(marked), [])
        self.assertEqual([o["state"] for o in whom.to_json(marked)["open"]], ["done", "done", "dropped", "dropped", "open"])
        merged = whom.merge(marked, FRESH)
        self.assertEqual(whom.lint(merged), [])
        self.assertEqual([line for line in merged.splitlines() if re.match(r"- (They )?(kept|dropped): ", line, re.I)],
                         ["- Kept: Send the sponsor deck. [mail 2026-11-16]",
                          "- They kept: Return the signed order form. [mail 2026-11-17]",
                          "- Dropped: Share the full attendee list. [notes 2026-11-02]",
                          "- They dropped: Send a draft press release. [mail 2026-10-30]"])
        self.assertEqual([o["text"] for o in whom.to_json(merged)["open"]],
                         ["Book the venue walkthrough.", "Send the revised contract.", "Confirm the headcount."])

    def test_r17_a_promise_filed_as_kept_or_dropped_is_not_found_again(self):
        self.assertIn("Confirm the headcount.", [o["text"] for o in whom.to_json(whom.merge(BASE, FRESH))["open"]],
                      "without the History line the program does add the promise")
        for label in ("Kept", "They kept", "Dropped", "They dropped"):
            settled = swap(BASE, "\n## Open\n", "\n## History\n- %s: confirm the  headcount. [mail 2026-11-27]\n\n## Open\n" % label)
            self.assertEqual(whom.lint(settled), [])
            merged = whom.merge(settled, FRESH)
            self.assertIn("- %s: confirm the  headcount. [mail 2026-11-27]" % label, merged.splitlines())
            self.assertEqual([o["text"] for o in whom.to_json(merged)["open"]],
                             ["Send the sponsor deck.", "Send the revised contract."], label)

    def test_r18_a_refresh_keeps_every_log_entry_the_file_has(self):
        log = [line for line in FILE.splitlines() if re.match(r"- \d{4}-\d{2}-\d{2}( \d\d:\d\d)?: ", line)]
        self.assertEqual(len(log), 4)  # three entries about what happened, and one change entry
        for line in log:
            self.assertNotIn(line, FRESH)
            self.assertLessEqual(line[2:12], whom.to_json(FRESH)["as_of"], "dated on or before the refresh")
        merged = whom.merge(FILE, FRESH)
        self.assertIn("as_of: 2026-12-05", merged, "the refresh must have happened")
        self.assertEqual([line for line in log if line not in merged.splitlines()], [])

    def test_r19_a_done_mutual_entry_gives_a_source_for_what_happened(self):
        done = swap(BASE, "- M1 2026-11-17:", "- M1 done 2026-11-17:") + "  - done: Contract signed and paid. [mail 2026-11-27]\n"
        self.assertEqual(whom.lint(done), [])
        entry = whom.to_json(done)["mutual"][0]
        self.assertEqual((entry["status"], entry["done"]["text"], entry["done"]["sources"]),
                         ("done", "Contract signed and paid.", [{"label": "mail", "date": "2026-11-27"}]))
        for broken in (swap(done, "  - done: Contract signed and paid. [mail 2026-11-27]\n", ""),
                       swap(done, "paid. [mail 2026-11-27]", "paid.")):
            problems = whom.lint(broken)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("says what happened", problems[0])

    def test_r20_a_line_marked_unconfirmed_is_reported_as_not_confirmed(self):
        marked = swap(BASE, "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n",
                      "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n"
                      "- Role: Head of Partnerships. (unconfirmed) [mail 2026-11-27]\n"
                      "\n## History\n"
                      "- Last contact 2026-11-20, a call. [calendar 2026-11-20]\n"
                      "- Next: Send the deck before the 3 December call. (unconfirmed) [suggested 2026-11-28]\n"
                      "- 2026-11-20: Call. Dana raised the program committee. (unconfirmed) [calendar 2026-11-20]\n")
        marked = swap(marked, "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n",
                      "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n"
                      "- O2 They will: Return the signed order form. (unconfirmed) [mail 2026-11-17]\n")
        self.assertEqual(whom.lint(marked), [])
        view = whom.to_json(marked)
        self.assertEqual([(line["text"], line["confirmed"]) for line in view["who"]],
                         [("Sponsor contact for the 2027 summit.", True), ("Head of Partnerships.", False)])
        self.assertEqual([(line["text"], line["confirmed"]) for line in view["history"]],
                         [("Last contact 2026-11-20, a call.", True),
                          ("Send the deck before the 3 December call.", False),
                          ("Call. Dana raised the program committee.", False)])
        self.assertEqual([(line["text"], line["confirmed"]) for line in view["open"]],
                         [("Send the sponsor deck.", True), ("Return the signed order form.", False)])

    def test_r21_a_person_key_changes_only_with_later_evidence(self):
        file = maya_file(["- 2026-11-01: Changed title from Founder to CEO. [contacts 2026-11-01]"], title="CEO")

        def fresh(date, title):
            return maya_fresh("- %s: Changed title from CEO to %s. [contacts %s]" % (date, title, date), title=title)
        self.assertIn("\ntitle: CEO\n", whom.merge(file, fresh("2026-10-01", "Founder")))
        self.assertIn("\ntitle: CEO\n", whom.merge(file, fresh("2026-11-01", "COO")))
        self.assertIn("\ntitle: Chair\n", whom.merge(file, fresh("2026-12-01", "Chair")))

    def test_r22_a_pinned_key_never_changes_and_a_difference_is_reported(self):
        merged = whom.merge(maya_file(pinned="[title]"),
                            maya_fresh("- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]", title="CEO"))
        self.assertIn("\ntitle: Founder\n", merged)
        self.assertIn("- Changed: title may now be CEO. (unconfirmed) [refresh 2026-12-01]", merged)
        self.assertNotIn("Changed title from Founder to CEO", merged)

    def test_r23_a_record_made_from_a_file_with_private_notes_says_so(self):
        self.assertIn("\n## Private\n", FILE)  # precondition
        record = whom.serve(FILE)
        self.assertIn("\nprivate: yes\n", record)
        self.assertEqual(whom.lint(record), [])
        self.assertNotIn("private:", whom.serve(slurp("examples", "maya-torres.whom.md")))

    def test_r24_a_labeled_address_is_reported_with_its_label(self):
        maya = re.sub(r"(?m)^whom: .*$", "whom: 0.2", slurp("examples", "maya-torres.whom.md"), count=1)
        text = swap(maya, "emails: [maya@fernlight.example]",
                    "emails: [maya@fernlight.example (work), maya@home.example (home)]")
        self.assertEqual(whom.lint(text), [])  # precondition: the labeled form is valid
        person = whom.to_json(text)["person"]
        self.assertEqual(person["emails"], ["maya@fernlight.example", "maya@home.example"])
        self.assertEqual(person["labels"], {"emails": {"maya@fernlight.example": "work", "maya@home.example": "home"},
                                            "phones": {"+1 555 0187": "mobile"}})

    def test_r25_a_private_change_entry_holds_no_private_text(self):
        self.assertEqual(whom.private_change_line("2026-12-01", "owner"),
                         "- 2026-12-01: Changed private notes. [owner 2026-12-01]")
        self.assertEqual(whom.lint(FILE, file=True), [])  # precondition
        clean = swap(FILE, "## History\n", "## History\n" + whom.private_change_line("2026-11-27", "owner") + "\n")
        self.assertEqual(whom.lint(clean, file=True), [])  # precondition: the entry with no content is valid
        leaked = swap(FILE, "## History\n",
                      "## History\n- 2026-12-01: Changed private notes: under pressure to show results. [owner 2026-12-01]\n")
        self.assertTrue(any("private notes" in p for p in whom.lint(leaked, file=True)))
        # However the words are spaced or capitalized, and wherever the text hides, source label included.
        for entry in ("changed private notes: she is under pressure. [owner 2026-11-27]",
                      "Changed  private notes: she is under pressure. [owner 2026-11-27]",
                      "Changed Private notes: she is under pressure. [owner 2026-11-27]",
                      "Changed private notes. [she is under pressure 2026-11-27]"):
            leaked = swap(FILE, "## History\n", "## History\n- 2026-11-27: %s\n" % entry)
            self.assertTrue(any("private notes" in p for p in whom.lint(leaked, file=True)), entry)

    def test_r26_a_change_entry_keeps_the_old_value(self):
        merged = whom.merge(maya_file(), maya_fresh("- 2026-12-01: Changed title from Anything to CEO. [contacts 2026-12-01]", title="CEO"))
        self.assertIn("\ntitle: CEO\n", merged)
        self.assertIn("- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]", merged)

    def test_r27_an_undated_value_only_fills_a_blank(self):
        filled = whom.merge(maya_file(title=None), maya_fresh(title="CEO"))
        self.assertIn("\ntitle: CEO\n", filled)
        self.assertIn("Set title to CEO.", filled)
        self.assertIn("\ntitle: Founder\n", whom.merge(maya_file(), maya_fresh(title="CEO")))

    def test_r28_a_missing_fresh_value_never_removes_a_key(self):
        merged = whom.merge(maya_file(), maya_fresh(drop=("phones", "org")))
        self.assertIn('\nphones: ["+1 555 0187 (mobile)"]\n', merged)
        self.assertIn("\norg: Fernlight\n", merged)

    def test_r29_change_entries_go_before_interaction_entries(self):
        text = maya_file(["- 2026-11-25: Changed title from Founder to CEO. [contacts 2026-11-25]",
                          "- 2026-11-21: Call about pricing for clinic chains. [calendar 2026-11-21]"], title="CEO")
        served = whom.serve(text)
        self.assertIn("- 2026-11-25: Changed title from Founder to CEO.", served)  # newer than the call
        self.assertIn("- 2026-11-21: Call about pricing for clinic chains.", served)
        cut = whom.trim(text, len(served) - 1)
        self.assertNotIn("Changed title", cut)
        self.assertIn("Call about pricing for clinic chains", cut)

    def test_r30_the_kit_has_every_output_for_every_case_and_the_reader_passes_it(self):
        kit = os.path.join(ROOT, "conformance")
        cases = sorted(d for d in os.listdir(os.path.join(kit, "cases")) if not d.startswith("."))
        self.assertGreaterEqual(len(cases), 20)
        for case in cases:
            here = os.path.join(kit, "cases", case)
            need = {"lint.out", "lint-file.out", "serve.out", "json.out", "trim-900.out", "trim-400.out", "exit.json"}
            if os.path.exists(os.path.join(here, "fresh.whom.md")):
                need.add("merge.out")
            self.assertLessEqual(need, set(os.listdir(os.path.join(here, "expected"))), case)
        reader = shlex.join([sys.executable, os.path.join(ROOT, "whom.py")])
        done = subprocess.run([sys.executable, os.path.join(kit, "run.py"), "--reader", reader], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout[-500:])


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
        self.assertGreaterEqual(len(numbers), 20)
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))

    def test_every_requirement_is_in_ears_form(self):
        not_ears = []
        for number, text in requirements():
            plain = text.replace("`", "")
            if text.count("SHALL") != 1 or not any(re.match(pattern, plain) for _, pattern in EARS):
                not_ears.append("R%d: %s" % (number, text))
        self.assertEqual(not_ears, [])

    def test_all_five_ears_patterns_are_recognized(self):
        used = {kind for _, text in requirements() for kind, pattern in EARS if re.match(pattern, text.replace("`", ""))}
        self.assertEqual(used, {kind for kind, _ in EARS})

    def test_every_requirement_has_exactly_one_test_and_every_test_a_requirement(self):
        bound = tests()
        self.assertEqual(sorted(bound), [n for n, _ in requirements()])
        self.assertEqual({n: names for n, names in bound.items() if len(names) != 1}, {})


if __name__ == "__main__":
    unittest.main()
