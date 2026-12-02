"""Tests for the reference reader. Run: python3 -m unittest discover -s tests"""
import contextlib
import glob
import io
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import whom  # noqa: E402


def slurp(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read(name):
    return slurp(os.path.join(ROOT, "examples", name))


def swap(text, old, new):
    """Replace `old` with `new`, failing loudly if `old` is not there exactly once."""
    if text.count(old) != 1:
        raise AssertionError("expected exactly one %r in the fixture, found %d" % (old, text.count(old)))
    return text.replace(old, new)


FULL = read("dana-okafor.whom.md")
SMALL = read("dana-okafor.small.whom.md")
FILE = read("dana-okafor.file.whom.md")
SAM = read("sam-rivera.whom.md")
NEW = read("new-contact.whom.md")

# What a program produced a week after FULL and FILE were written.
FRESH = """---
whom: 0.1
owner: Riley Chen
as_of: 2026-12-05
fresh_until: 2026-12-12
identity: confirmed
quotes: no
name: Dana Okafor
emails: [dana@acme-robotics.example, d.okafor@acme-robotics.example]
org: Acme Robotics
title: VP Partnerships
---

# Dana Okafor

## Who
- Works at Acme Robotics. [contacts 2026-12-05]

## History
- Last contact 2026-12-03, a call. [calendar 2026-12-03]
- Next: Send the revised contract back by Friday. (unconfirmed) [suggested 2026-12-05]
- 2026-12-10 15:00: Follow-up call. [calendar 2026-12-05]
- 2026-12-03 10:00: Contract review call. [calendar 2026-12-03]
- 2026-12-01: Email. Dana sent the draft contract. [mail 2026-12-01]

## Open
- O1 They will: Send the revised contract. (unconfirmed) [mail 2026-12-04]
- O2 I will: send the sponsor deck and the gold-tier terms. (unconfirmed) [mail 2026-11-16]
- O3 I will: Introduce Dana to our venue lead. (unconfirmed) [mail 2026-09-30]
"""


def history_kinds(view):
    """Each History line of a JSON view as "summary", "labelled" or "dated"."""
    return ["dated" if h["date"] else "labelled" if h["label"] else "summary" for h in view["history"]]


class Examples(unittest.TestCase):
    def test_every_example_conforms(self):
        paths = glob.glob(os.path.join(ROOT, "examples", "*.whom.md"))
        self.assertGreaterEqual(len(paths), 8)
        for path in paths:
            # One example is a whole file with private sections; the others are records, what a program is handed.
            self.assertEqual(whom.lint(slurp(path), file=path.endswith(".file.whom.md")), [], path)

    def test_examples_use_only_made_up_addresses(self):
        for path in glob.glob(os.path.join(ROOT, "examples", "*")):
            for address in re.findall(r"[\w.+-]+@([\w.-]+)", slurp(path)):
                self.assertTrue(address.endswith(".example"), "%s: %s" % (path, address))

    def test_the_small_example_is_the_readers_own_output(self):
        self.assertEqual(whom.trim(FULL, 900), SMALL)
        self.assertLessEqual(len(SMALL), 900)

    def test_the_examples_show_both_forms_of_a_finished_promise(self):
        self.assertEqual([o["id"] for o in whom.to_json(FULL)["open"] if o["state"] == "done"], ["O3"])
        self.assertIn("Kept", [h["label"] for h in whom.to_json(SAM)["history"]])
        self.assertIn("done", [m["status"] for m in whom.to_json(SAM)["mutual"]])


class JsonView(unittest.TestCase):
    def setUp(self):
        self.view = whom.to_json(FULL)

    def test_person_and_header(self):
        self.assertEqual(self.view["person"]["name"], "Dana Okafor")
        self.assertEqual(self.view["person"]["emails"], ["dana@acme-robotics.example", "dana.okafor@mail.example"])
        self.assertEqual(self.view["person"]["phones"], ["+1 555 0100"])
        self.assertEqual((self.view["owner"], self.view["identity"], self.view["quotes"]), ("Riley Chen", "confirmed", "yes"))
        for retired in ("holder", "subject", "known", "tier", "budget", "owed"):
            self.assertNotIn(retired, self.view)

    def test_private_since_and_pinned_are_reported(self):
        maya = read("maya-torres.whom.md")
        for key in ("private", "since", "pinned"):
            self.assertNotIn(key, whom.to_json(maya))
        self.assertIs(whom.to_json(whom.serve(FILE))["private"], True)
        self.assertIs(whom.to_json(FILE)["private"], True)  # the view of a file is the view of its record
        dated = swap(maya, "as_of: 2026-11-28\n", "as_of: 2026-11-28\nsince: 2025-03-02\npinned: [title]\n")
        view = whom.to_json(dated)
        self.assertEqual((view["since"], view["pinned"]), ("2025-03-02", ["title"]))

    def test_every_claim_keeps_its_source(self):
        for section in ("who", "history"):
            for claim in self.view[section]:
                self.assertTrue(claim["sources"], claim)
        both = self.view["history"][2]["sources"]
        self.assertEqual([s["label"] for s in both], ["mail", "calendar"])

    def test_open_lines_run_in_both_directions_and_point_at_their_mutual_entry(self):
        lines = {o["id"]: o for o in self.view["open"]}
        self.assertEqual(set(lines["O1"]), {"id", "by", "text", "state", "confirmed", "due", "from", "sources"})
        self.assertEqual((lines["O1"]["by"], lines["O1"]["state"], lines["O1"]["due"], lines["O1"]["from"]),
                         ("me", "open", "2026-11-30", "M2"))
        self.assertEqual((lines["O2"]["by"], lines["O2"]["state"], lines["O2"]["due"]), ("them", "open", None))
        self.assertEqual((lines["O3"]["state"], lines["O3"]["text"]), ("done", "Introduce Dana to our venue lead."))

    def test_a_mutual_entry_carries_both_sides_the_reason_and_what_it_replaced(self):
        mutual = {m["id"]: m for m in self.view["mutual"]}
        gold = mutual["M2"]
        self.assertEqual(set(gold), {"id", "status", "date", "statement", "why", "instead_of", "mine", "theirs", "done",
                                     "supersedes", "superseded_by", "match"})
        self.assertEqual(gold["status"], "agreed")
        self.assertEqual(gold["mine"]["quote"], "Confirming gold at 40k for 2027.")
        self.assertEqual(gold["theirs"]["quote"], "Agreed. Gold it is.")
        self.assertEqual(gold["theirs"]["sources"], [{"label": "mail", "date": "2026-11-17"}])
        self.assertEqual(gold["instead_of"], ["staying at silver", "waiting for Acme's January board meeting"])
        self.assertIsNone(gold["done"])
        self.assertEqual((gold["supersedes"], mutual["M1"]["superseded_by"]), ("M1", "M2"))
        self.assertEqual((mutual["M1"]["status"], mutual["M3"]["status"]), ("superseded", "proposed"))
        self.assertIsNone(mutual["M3"]["theirs"])

    def test_a_done_mutual_entry_says_what_happened(self):
        cabin = whom.to_json(SAM)["mutual"][0]
        self.assertEqual((cabin["id"], cabin["status"], cabin["date"]), ("M1", "done", "2026-08-02"))
        self.assertEqual(cabin["done"], {"text": "Sam paid his half.", "sources": [{"label": "texts", "date": "2026-09-20"}]})

    def test_history_holds_summary_lines_labelled_lines_and_dated_entries(self):
        history = self.view["history"]
        self.assertEqual(history_kinds(self.view), ["summary"] * 4 + ["labelled"] + ["dated"] * 5)
        first, scheduled = history[0], history[5]
        self.assertEqual(set(first), {"label", "date", "time", "text", "confirmed", "sources"})
        self.assertEqual((first["label"], first["date"], first["time"], first["text"]),
                         (None, None, None, "First contact 2024-10-12, by email."))
        self.assertEqual((scheduled["date"], scheduled["time"], scheduled["text"]),
                         ("2026-12-03", "10:00", "Contract review call."))
        self.assertGreater(scheduled["date"], self.view["as_of"])  # later than the record: scheduled
        log = history[6:]
        self.assertEqual([entry["date"] for entry in log], ["2026-11-20", "2026-11-17", "2026-11-16", "2026-09-10"])
        self.assertTrue(all(entry["date"] <= self.view["as_of"] for entry in log))  # the log: newest first
        self.assertEqual(log[0]["text"], "Call. Dana raised the program committee; I said I would think about it.")

    def test_a_string_that_looks_like_a_number_stays_a_string_when_written_back(self):
        record = swap(read("unknown.whom.md"), "query: lee@northwind.example", 'query: "5550100"')
        self.assertEqual(whom.to_json(record)["query"], "5550100")
        for written in (whom.serve(record), whom.trim(record, 5000), whom.render(whom.parse(record))):
            self.assertEqual(whom.to_json(written)["query"], "5550100")
        self.assertEqual(whom.body(record).strip().splitlines()[0], "# Unknown")

    def test_unknown_and_ambiguous_are_answers(self):
        unknown = whom.to_json(read("unknown.whom.md"))
        self.assertEqual((unknown["identity"], unknown["query"]), ("unknown", "lee@northwind.example"))
        self.assertNotIn("open", unknown)
        ambiguous = whom.to_json(read("ambiguous.whom.md"))
        self.assertEqual(len(ambiguous["candidates"]), 2)
        self.assertIn("Dana Okoro <dana@okoro-design.example>", ambiguous["candidates"])

    def test_fresh_until_is_in_the_view(self):
        self.assertEqual(whom.to_json(FILE)["fresh_until"], "2026-12-05")
        self.assertNotIn("fresh_until", self.view)


class Rules(unittest.TestCase):
    def problems(self, old, new, text=FULL):
        return whom.lint(swap(text, old, new))

    def assertProblem(self, wanted, found):
        self.assertTrue(any(wanted in p for p in found), found)

    def test_agreement_is_never_inferred_from_one_side(self):
        found = self.problems('  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
        self.assertProblem("needs evidence from both people", found)

    def test_a_mutual_entry_with_no_status_word_needs_mine_and_theirs(self):
        self.assertEqual(whom.to_json(FULL)["mutual"][1]["status"], "agreed")
        for side in ('  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]\n',
                     '  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n'):
            found = self.problems(side, "")
            self.assertEqual(len(found), 1, found)
            self.assertIn("Mutual M2: an entry with no status word needs evidence from both people", found[0])
        # With one person's words on record the same entry is fine as `proposed`.
        one_sided = swap(FULL, '  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
        self.assertEqual(whom.lint(swap(one_sided, "- M2 2026-11-17:", "- M2 proposed 2026-11-17:")), [])
        # A proposed entry still needs one of the two.
        neither = swap(FULL, "  - mine: Raised it on the call. [meeting-notes 2026-11-20]\n", "")
        self.assertProblem("a proposed entry needs `mine:` or `theirs:`", whom.lint(neither))

    def test_only_three_status_words_exist(self):
        for word in ("attested", "disputed", "agreed", "Proposed"):
            found = self.problems("- M2 2026-11-17:", "- M2 %s 2026-11-17:" % word)
            self.assertProblem("`%s` is not a status word" % word, found)
        self.assertEqual([m["status"] for m in whom.to_json(FULL)["mutual"]], ["superseded", "agreed", "proposed"])

    def test_produced_is_no_longer_accepted(self):
        found = self.problems("  - supersedes: M1\n", "  - supersedes: M1\n  - produced: O1, O2\n")
        self.assertEqual(len(found), 1, found)
        self.assertIn("Mutual M2: unknown line `produced:`", found[0])
        self.assertNotIn("produced", whom.to_json(FULL)["mutual"][1])

    def test_a_done_mutual_entry_needs_both_sides_and_a_line_saying_what_happened(self):
        self.assertEqual(whom.lint(SAM), [])
        found = whom.lint(swap(SAM, "  - done: Sam paid his half. [texts 2026-09-20]\n", ""))
        self.assertEqual(len(found), 1, found)
        self.assertIn("Mutual M1: a `done` entry says what happened on a `done:` line, with a source", found[0])
        unsourced = whom.lint(swap(SAM, "  - done: Sam paid his half. [texts 2026-09-20]\n", "  - done: Sam paid his half.\n"))
        self.assertProblem("a `done` entry says what happened", unsourced)
        one_sided = whom.lint(swap(SAM, "  - theirs: [texts 2026-08-02]\n", ""))
        self.assertEqual(len(one_sided), 1, one_sided)
        self.assertIn("Mutual M1: `done` needs evidence from both people", one_sided[0])

    def test_a_done_line_on_an_entry_that_is_not_done_is_refused(self):
        found = whom.lint(swap(SAM, "- M1 done 2026-08-02:", "- M1 2026-08-02:"))
        self.assertEqual(len(found), 1, found)
        self.assertIn("Mutual M1: a `done:` line belongs on an entry marked `done`", found[0])

    def test_a_claim_without_a_source_is_rejected(self):
        found = self.problems("Prefers: Short emails. Decides on calls, not in threads. [notes 2026-03-04]", "Prefers: Short emails.")
        self.assertTrue(any("Who line 3" in p and "source" in p for p in found), found)

    def test_a_source_needs_a_date(self):
        self.assertProblem("Who line 1", self.problems("[crm 2026-11-20]", "[crm]"))

    def test_a_record_without_quotes_carries_none_of_their_words(self):
        self.assertProblem("there is quoted text", self.problems("quotes: yes", "quotes: no"))
        self.assertEqual(whom.parse(SMALL)["meta"]["quotes"], "no")
        # Not only their words: with `quotes: no` there is no quoted text anywhere in the body.
        sneaky = swap(SMALL, "Contract review call.", 'Call about "the thing".')
        self.assertProblem("there is quoted text", whom.lint(sneaky))

    def test_curly_quotes_count_as_quotes(self):
        text = swap(read("maya-torres.whom.md"), "Asks me for advice", "Says \u201cask me anything\u201d")
        self.assertProblem("there is quoted text", whom.lint(text))

    def test_quotes_is_no_or_yes(self):
        for value in ("maybe", "true", "derived"):
            self.assertProblem("`quotes` must be no or yes", self.problems("quotes: yes", "quotes: %s" % value))
        self.assertProblem("`quotes` is required", self.problems("quotes: yes\n", ""))

    def test_trimming_away_the_last_quote_sets_quotes_to_no(self):
        self.assertEqual(whom.parse(whom.trim(FULL, 5000))["meta"]["quotes"], "yes")
        self.assertEqual(whom.parse(whom.trim(FULL, 900))["meta"]["quotes"], "no")
        quoted_who = swap(FULL, "Runs sponsorships for Acme Robotics;", 'Known as "Dee";')
        self.assertEqual(whom.parse(whom.trim(quoted_who, 900))["meta"]["quotes"], "yes")
        self.assertEqual(whom.lint(whom.trim(quoted_who, 900)), [])
        # The last quote can also leave with a whole entry, before the step that strips quotes.
        only_m1 = swap(swap(FULL, 'mine: "Confirming gold at 40k for 2027." [', "mine: ["), 'theirs: "Agreed. Gold it is." [', "theirs: [")
        self.assertIn('"', whom.body(only_m1))
        cut = whom.to_json(whom.trim(only_m1, 1900))
        self.assertEqual([m["id"] for m in cut["mutual"]], ["M2", "M3"])
        self.assertIsNotNone(cut["mutual"][0]["why"])  # the cut stopped before the later steps
        self.assertEqual(cut["quotes"], "no")

    def test_a_superseded_mutual_entry_names_its_successor(self):
        self.assertProblem("names its successor", self.problems("  - superseded by: M2\n", ""))

    def test_open_line_shape(self):
        found = self.problems("(due 2026-11-30, from M2)", "(soon, from M2)")
        self.assertTrue(any("Open O1" in p and "did not understand `soon`" in p for p in found), found)
        # There are no statuses. `open` in the parentheses is not understood.
        found = self.problems("(due 2026-11-30, from M2)", "(open, due 2026-11-30, from M2)")
        self.assertEqual(len(found), 1, found)
        self.assertIn("did not understand `open`", found[0])
        self.assertProblem("Open O1: `due` must be a date", self.problems("(due 2026-11-30, from M2)", "(due Friday, from M2)"))
        line = "- O2 They will: Return the signed order form. (from M2) [mail 2026-11-17]"
        self.assertProblem("Open line 2", self.problems(line, "- Dana will send the form. [mail 2026-11-17]"))
        self.assertProblem("Open line 2", self.problems(line, line.replace("They will:", "They owe:")))
        self.assertProblem("Open: O1 is used twice", self.problems("- O2 They will:", "- O1 They will:"))

    def test_an_open_line_needs_no_parentheses(self):
        bare = swap(FULL, "Return the signed order form. (from M2) [", "Return the signed order form. [")
        self.assertIn("- O2 They will: Return the signed order form. [mail 2026-11-17]", bare)
        self.assertEqual(whom.lint(bare), [])
        line = whom.to_json(bare)["open"][1]
        self.assertEqual((line["text"], line["state"], line["confirmed"], line["due"], line["from"]),
                         ("Return the signed order form.", "open", True, None, None))

    def test_an_open_line_may_be_marked_done_or_dropped_but_not_both(self):
        self.assertIn("- O3 I will: Introduce Dana to our venue lead. (done) [mail 2026-10-02]", FULL)
        self.assertEqual(whom.lint(FULL), [])
        for mark, state in (("(dropped)", "dropped"), ("(done, due 2026-10-05)", "done"), ("(from M2, dropped)", "dropped")):
            marked = swap(FULL, "our venue lead. (done) [", "our venue lead. %s [" % mark)
            self.assertEqual(whom.lint(marked), [], mark)
            self.assertEqual(whom.to_json(marked)["open"][2]["state"], state)
        found = self.problems("our venue lead. (done) [", "our venue lead. (done, dropped) [")
        self.assertEqual(len(found), 1, found)
        self.assertIn("Open O3: a line is marked `done` or `dropped`, not both", found[0])

    def test_references_must_resolve(self):
        self.assertProblem("`from M9`", self.problems("(from M2) [mail 2026-11-17]", "(from M9) [mail 2026-11-17]"))
        self.assertProblem("`supersedes: M7`", self.problems("  - supersedes: M1\n", "  - supersedes: M7\n"))

    def test_there_is_no_fifth_section(self):
        found = whom.lint(FULL + "\n## Log\n- 2026-11-01: Call. [calendar 2026-11-01]\n")
        self.assertProblem("`## Log` is not one of Who, History, Open, Mutual", found)

    def test_sections_are_fixed_and_ordered(self):
        self.assertProblem("`## Timeline` is not one of", self.problems("## History", "## Timeline"))
        self.assertProblem("`## Owed` is not one of", self.problems("## Open", "## Owed"))
        swapped = FULL.replace("## Open", "## X").replace("## Mutual", "## Open").replace("## X", "## Mutual")
        self.assertProblem("in that order", whom.lint(swapped))

    def test_header_rules(self):
        self.assertProblem("`whom` must be", self.problems("whom: 0.1", "whom: 9"))
        self.assertProblem("`owner` is required", self.problems("owner: Riley Chen\n", ""))
        self.assertProblem("needs `name`", self.problems("name: Dana Okafor\n", ""))
        self.assertProblem("`as_of` must be a date", self.problems("as_of: 2026-11-28", "as_of: last week"))
        self.assertProblem("`since` must be a date", self.problems("as_of: 2026-11-28\n", "as_of: 2026-11-28\nsince: last spring\n"))
        unknown = read("unknown.whom.md")
        self.assertProblem("no sections", whom.lint(unknown + "\n## Who\n- x [a 2026-01-01]\n"))
        ambiguous = swap(read("ambiguous.whom.md"), ', "Dana Okoro <dana@okoro-design.example>"', "")
        self.assertProblem("at least two", whom.lint(ambiguous))

    def test_versions_0_1_and_0_2_lint_and_nothing_else(self):
        text = read("maya-torres.whom.md")
        self.assertEqual(whom.lint(text), [])
        self.assertEqual(whom.lint(swap(text, "whom: 0.1", "whom: 0.2")), [])
        self.assertEqual(whom.lint(swap(text, "whom: 0.1", "whom: 0.10")), ["front matter: `whom` must be 0.1 or 0.2"])

    def test_a_0_1_record_holds_nothing_that_0_1_does_not_allow(self):
        maya = read("maya-torres.whom.md")
        self.assertEqual((whom.lint(maya), whom.parse(maya)["meta"]["whom"]), ([], "0.1"))  # precondition
        holds = {"`since`": "emails: [maya@fernlight.example]\nsince: 2025-03-02",
                 "`pinned`": "emails: [maya@fernlight.example]\npinned: [title]",
                 "`private`": "emails: [maya@fernlight.example]\nprivate: yes",
                 "a labeled list item": "emails: [maya@fernlight.example (work)]"}
        for what, new in holds.items():
            text = swap(maya, "emails: [maya@fernlight.example]", new)
            problems = whom.lint(text)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("0.1", problems[0])
            self.assertIn(what, problems[0])
            self.assertEqual(whom.lint(text, file=True), [], what)  # a file may: the record made from it says 0.2
            self.assertEqual(whom.lint(re.sub(r"(?m)^whom: .*$", "whom: 0.2", text, count=1)), [], what)

    def test_private_is_yes_or_left_out(self):
        marked = whom.serve(FILE)
        self.assertEqual(whom.lint(marked), [])
        for value in ("no", "true", "Yes", '""'):
            found = whom.lint(swap(marked, "\nprivate: yes\n", "\nprivate: %s\n" % value))
            self.assertEqual(found, ["front matter: `private` must be yes, or left out"], value)
        in_file = swap(FILE, "tags: [sponsor, summit-2027]\n", "tags: [sponsor, summit-2027]\nprivate: no\n")
        self.assertEqual(whom.lint(in_file, file=True), ["front matter: `private` must be yes, or left out"])

    def test_the_retired_keys_are_not_part_of_a_record(self):
        found = self.problems("owner: Riley Chen", "holder: Riley Chen")
        self.assertProblem("`owner` is required", found)
        self.assertProblem("`holder` is not a key the format defines", found)
        for old in ("known: true", "tier: quoted", "budget: 900"):
            found = self.problems("identity: confirmed\n", "identity: confirmed\n%s\n" % old)
            self.assertEqual(len(found), 1, found)
            self.assertIn("`%s` is not a key the format defines" % old.split(":")[0], found[0])

    def test_identity_alone_says_whether_the_person_is_known(self):
        for text in (FULL, NEW, read("unknown.whom.md")):
            self.assertNotIn("known", whom.parse(text)["meta"])  # the key is gone; `identity` carries it
        # `probable` is a known person: sections are allowed and a name is needed.
        self.assertEqual(whom.to_json(NEW)["identity"], "probable")
        self.assertEqual(whom.lint(NEW), [])
        self.assertProblem("needs `name`", whom.lint(swap(NEW, "name: Jordan Abara\n", "")))
        # `unknown` and `ambiguous` are not: no sections.
        for identity in ("unknown", "ambiguous"):
            found = self.problems("identity: confirmed", "identity: %s" % identity)
            self.assertProblem("no sections", found)

    def test_fresh_until_must_be_a_date(self):
        self.assertIn("fresh_until: 2026-12-05\n", FILE)
        self.assertEqual(whom.lint(FILE, file=True), [])
        self.assertEqual(whom.lint(whom.serve(FILE)), [])  # a defined key: it stays in the record
        for value in ("next week", "2026-12", "7"):
            found = whom.lint(swap(FILE, "fresh_until: 2026-12-05", "fresh_until: %s" % value), file=True)
            self.assertEqual(len(found), 1, found)
            self.assertIn("`fresh_until` must be a date, YYYY-MM-DD", found[0])

    def test_not_a_whom_document_at_all(self):
        self.assertEqual(len(whom.lint("# Just a note\n")), 1)


class FrontMatterQuoting(unittest.TestCase):
    """SPEC section 3: quote a string or a list item if it contains a comma, a colon, or a bracket."""

    def test_a_string_with_a_comma_colon_or_bracket_is_written_quoted_and_reads_back_the_same(self):
        for value in ("Acme, Inc.", "Ops: West", "Fernlight [beta]"):
            record = whom.parse(slurp(os.path.join(ROOT, "examples", "maya-torres.whom.md")))
            self.assertNotIn('"', value)  # precondition: the value carries no quotes of its own
            record["meta"]["org"] = value
            text = whom.render(record)
            self.assertIn('org: "%s"' % value, text)
            self.assertEqual(whom.parse(text)["meta"]["org"], value)
            self.assertEqual(whom.lint(text), [])


class ListLabels(unittest.TestCase):
    """SPEC section 3: an email address, phone number or handle may end with a label, as a contact card has."""

    def test_only_a_trailing_lowercase_word_is_a_label(self):
        self.assertEqual(whom.split_label("dana(at)acme.example"), ("dana(at)acme.example", None))
        self.assertEqual(whom.split_label("+1 555 0142 (iPhone)"), ("+1 555 0142 (iPhone)", None))
        self.assertEqual(whom.split_label("+1 555 0142 (mobile)"), ("+1 555 0142", "mobile"))
        self.assertEqual(whom.split_label("ops (west) team@acme.example"), ("ops (west) team@acme.example", None))

    def test_a_labeled_list_survives_serve_unchanged(self):
        text = swap(read("maya-torres.whom.md"), '["+1 555 0187"]', '["+1 555 0187 (mobile)"]')
        self.assertIn('\nphones: ["+1 555 0187 (mobile)"]\n', whom.serve(text))

    def test_labels_are_reported_only_when_some_value_has_one(self):
        self.assertNotIn("labels", whom.to_json(FULL)["person"])
        text = swap(FULL, '["+1 555 0100"]', '["+1 555 0100 (mobile)"]')
        person = whom.to_json(text)["person"]
        self.assertEqual((person["phones"], person["labels"]), (["+1 555 0100"], {"+1 555 0100": "mobile"}))
        self.assertEqual(person["emails"], whom.to_json(FULL)["person"]["emails"])


class ReadingEdges(unittest.TestCase):
    """What an independent reader asked about: leading bytes, and text outside the sections."""

    def test_a_byte_order_mark_or_blank_lines_before_the_front_matter_are_skipped(self):
        text = slurp(os.path.join(ROOT, "examples", "unknown.whom.md"))
        self.assertEqual(whom.lint(text), [])  # precondition: the example conforms as it is
        self.assertEqual(whom.lint("\ufeff" + text), [])
        self.assertEqual(whom.lint("\n\n" + text), [])

    def test_a_record_for_a_known_person_holds_no_text_outside_its_sections(self):
        text = slurp(os.path.join(ROOT, "examples", "maya-torres.whom.md"))
        self.assertEqual(whom.lint(text), [])  # precondition
        stray = text.replace("# Maya Torres\n", "# Maya Torres\n\nA stray note.\n")
        self.assertTrue(whom.lint(stray))
        self.assertEqual(whom.lint(stray, file=True), [])  # in the owner's file it is the owner's own text

    def test_a_bracketed_word_before_the_source_tag_stays_in_the_text(self):
        text = swap(read("maya-torres.whom.md"), "[notes 2026-11-21]\n", "[draft] [notes 2026-11-21]\n")
        self.assertIn("[draft]", whom.to_json(text)["who"][-1]["text"])

    def test_a_curly_quoted_theirs_line_gives_its_quote(self):
        text = slurp(os.path.join(ROOT, "examples", "dana-okafor.whom.md"))
        curly = swap(text, 'theirs: "Agreed. Gold it is."', "theirs: \u201cAgreed. Gold it is.\u201d")
        gold = {m["id"]: m for m in whom.to_json(curly)["mutual"]}["M2"]
        self.assertEqual(gold["theirs"]["quote"], "Agreed. Gold it is.")

    def test_any_pair_of_double_quotation_marks_gives_the_quote(self):
        text = slurp(os.path.join(ROOT, "examples", "dana-okafor.whom.md"))
        for pair in ("\u201d{}\u201d", "\u201c{}\"", "\"{}\u201d", "\u201d{}\u201c"):
            curly = swap(text, 'theirs: "Agreed. Gold it is."', "theirs: " + pair.format("Agreed. Gold it is."))
            gold = {m["id"]: m for m in whom.to_json(curly)["mutual"]}["M2"]
            self.assertEqual(gold["theirs"]["quote"], "Agreed. Gold it is.", pair)

    def test_an_unknown_record_may_say_so_in_words(self):
        text = slurp(os.path.join(ROOT, "examples", "unknown.whom.md"))
        self.assertIn("Nothing is known about this person.", text)  # precondition
        self.assertEqual(whom.lint(text), [])


class Labels(unittest.TestCase):
    """Labels start Who and History lines, and `(unconfirmed)` may close either."""

    def test_a_history_line_may_begin_with_any_label(self):
        labelled = swap(FULL, "- Next: Send the deck", "- Waiting on: Their legal review. [mail 2026-11-25]\n- Next: Send the deck")
        self.assertEqual(whom.lint(labelled), [])
        line = whom.to_json(labelled)["history"][4]
        self.assertEqual((line["label"], line["date"], line["text"]), ("Waiting on", None, "Their legal review."))
        self.assertEqual([h["label"] for h in whom.to_json(FULL)["history"][:4]], [None] * 4)

    def test_next_holds_the_best_next_action(self):
        line = whom.to_json(FULL)["history"][4]
        self.assertEqual((line["label"], line["text"]), ("Next", "Send the deck before the 3 December call."))
        self.assertEqual(line["sources"], [{"label": "suggested", "date": "2026-11-28"}])
        self.assertFalse(line["confirmed"])  # a program suggested it
        own = swap(FULL, "3 December call. (unconfirmed) [suggested 2026-11-28]", "3 December call. [notes 2026-11-28]")
        self.assertEqual(whom.lint(own), [])
        self.assertTrue(whom.to_json(own)["history"][4]["confirmed"])  # the owner wrote or confirmed it

    def test_unconfirmed_on_a_who_line_and_a_history_line(self):
        self.assertIn("- Role: Events manager at Northwind. (unconfirmed) [mail 2026-11-27]", NEW)
        who = whom.to_json(NEW)["who"]
        self.assertEqual([(w["label"], w["text"], w["confirmed"]) for w in who], [("Role", "Events manager at Northwind.", False)])
        marked = swap(FULL, "- 2026-11-17: Email. Dana agreed to the gold sponsorship. [mail 2026-11-17]",
                      "- 2026-11-17: Email. Dana agreed to the gold sponsorship. (unconfirmed) [mail 2026-11-17]")
        self.assertEqual(whom.lint(marked), [])
        history = whom.to_json(marked)["history"]
        self.assertEqual([(h["date"], h["confirmed"]) for h in history if not h["confirmed"]],
                         [(None, False), ("2026-11-17", False)])  # the Next line and the marked log entry
        self.assertEqual(history[7]["text"], "Email. Dana agreed to the gold sponsorship.")
        for view in (whom.to_json(NEW), whom.to_json(marked)):
            self.assertNotIn("(unconfirmed)", str(view))
        self.assertTrue(all(w["confirmed"] for w in whom.to_json(FULL)["who"]))

    def test_a_label_and_a_date_do_not_combine(self):
        both = swap(FULL, "- Next: Send the deck before", "- Next: 2026-12-01: Send the deck before")
        line = whom.to_json(both)["history"][4]
        self.assertEqual((line["label"], line["date"], line["text"]),
                         ("Next", None, "2026-12-01: Send the deck before the 3 December call."))


class SizeLimit(unittest.TestCase):
    def test_every_size_gives_a_conforming_record_that_fits(self):
        for size in (5000, 2700, 2400, 2000, 1400, 900, 800, 600, 400, 250):
            cut = whom.trim(FULL, size)
            self.assertEqual(whom.lint(cut), [], size)
            self.assertEqual(whom.parse(cut)["meta"]["max_chars"], size)
            if whom.parse(cut)["sections"]:
                self.assertLessEqual(len(cut), size)

    def test_a_generous_size_changes_nothing_but_the_header(self):
        cut = whom.to_json(whom.trim(FULL, 5000))
        full = whom.to_json(FULL)
        for key in ("who", "history", "open", "mutual"):
            self.assertEqual(cut[key], full[key])

    def test_the_log_goes_first_oldest_entry_first(self):
        def dated(size):
            return [h["date"] for h in whom.to_json(whom.trim(FULL, size))["history"] if h["date"]]
        self.assertEqual(dated(5000), ["2026-12-03", "2026-11-20", "2026-11-17", "2026-11-16", "2026-09-10"])
        self.assertEqual(dated(len(FULL) - 1), ["2026-12-03", "2026-11-20", "2026-11-17", "2026-11-16"])
        self.assertEqual(dated(2600), ["2026-12-03", "2026-11-20"])
        # While any log entry is left, nothing else has been cut.
        partly = whom.to_json(whom.trim(FULL, 2600))
        self.assertEqual(history_kinds(partly), ["summary"] * 4 + ["labelled"] + ["dated"] * 2)
        for key in ("who", "open", "mutual"):
            self.assertEqual(partly[key], whom.to_json(FULL)[key])

    def test_a_scheduled_entry_and_a_next_line_stay_until_history_goes(self):
        seen_without_history = False
        for size in range(len(FULL), 300, -25):
            view = whom.to_json(whom.trim(FULL, size))
            if view.get("history"):
                self.assertIn("Next", [h["label"] for h in view["history"]], size)
                self.assertIn("2026-12-03", [h["date"] for h in view["history"]], size)
            else:
                seen_without_history = True
                self.assertIn("history", view["omitted"])
        self.assertTrue(seen_without_history)
        self.assertEqual([(h["label"], h["date"]) for h in whom.to_json(whom.trim(FULL, 2400))["history"]],
                         [("Next", None), (None, "2026-12-03")])

    def test_what_goes_next_and_what_stays_longest(self):
        mid = whom.to_json(whom.trim(FULL, 2000))
        self.assertEqual([o["id"] for o in mid["open"]], ["O1", "O2"])  # the line marked done is gone
        self.assertNotIn("M1", [m["id"] for m in mid["mutual"]])  # so is the superseded entry
        small = whom.to_json(whom.trim(FULL, 600))
        self.assertEqual([o["id"] for o in small["open"]], ["O1", "O2"])  # what is still open outlasts everything
        self.assertEqual(small["mutual"], [])
        self.assertIn("mutual", small["omitted"])

    def test_open_lines_go_done_first_then_unconfirmed_then_the_rest(self):
        mixed = swap(FULL, "(from M2) [mail 2026-11-17]", "(unconfirmed, from M2) [mail 2026-11-17]")
        self.assertEqual(whom.lint(mixed), [])
        stages = []
        for size in range(len(mixed), 300, -10):
            ids = [o["id"] for o in whom.to_json(whom.trim(mixed, size)).get("open", [])]
            if not stages or stages[-1] != ids:
                stages.append(ids)
        self.assertEqual(stages, [["O1", "O2", "O3"], ["O1", "O2"], ["O1"], []])

    def test_mutual_entries_go_superseded_then_done_then_proposed(self):
        with_done = FULL + ("- M4 done 2026-10-01: Acme pays the 2026 invoice by 15 October.\n"
                            "  - mine: [mail 2026-10-01]\n  - theirs: [mail 2026-10-01]\n  - done: Paid. [mail 2026-10-14]\n")
        self.assertEqual(whom.lint(with_done), [])
        stages = []
        for size in range(len(with_done), 300, -5):
            ids = [m["id"] for m in whom.to_json(whom.trim(with_done, size)).get("mutual", [])]
            if not stages or stages[-1] != ids:
                stages.append(ids)
        self.assertEqual(stages, [["M1", "M2", "M3", "M4"], ["M2", "M3", "M4"], ["M2", "M3"], ["M2"], []])

    def test_left_out_is_distinguishable_from_nothing_there(self):
        cut = whom.parse(whom.trim(FULL, 600))
        self.assertEqual(sorted(cut["meta"]["omitted"]), ["history", "mutual", "who"])

    def test_a_section_emptied_line_by_line_is_listed_as_left_out(self):
        self.assertEqual(history_kinds(whom.to_json(NEW)), ["summary"] * 3)  # nothing scheduled, no Next line
        cut = whom.parse(whom.trim(NEW, 400))
        self.assertEqual(sorted(cut["sections"]), ["Open", "Who"])  # History went one line at a time
        self.assertEqual(cut["meta"]["omitted"], ["history"])
        self.assertEqual(whom.lint(whom.trim(NEW, 400)), [])

    def test_an_unknown_or_ambiguous_answer_survives_any_size(self):
        for name in ("unknown.whom.md", "ambiguous.whom.md"):
            floor = whom.trim(read(name), 10)
            self.assertEqual(whom.lint(floor), [], name)
        self.assertEqual(len(whom.to_json(whom.trim(read("ambiguous.whom.md"), 10))["candidates"]), 2)

    def test_the_floor_still_says_who_it_is_about(self):
        floor = whom.trim(FULL, 10)
        self.assertEqual(whom.to_json(floor)["person"], {"name": "Dana Okafor"})
        self.assertEqual(sorted(whom.to_json(floor)["omitted"]), ["history", "mutual", "open", "who"])
        self.assertEqual(list(whom.parse(floor)["meta"]),
                         ["whom", "owner", "as_of", "identity", "quotes", "name", "max_chars", "omitted"])


class MatchCode(unittest.TestCase):
    def test_two_owners_who_wrote_the_same_thing_get_the_same_code(self):
        mine = whom.match_code("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-17")
        theirs = whom.match_code("  acme takes the GOLD sponsorship   for 2027 at $40,000", "2026-11-17")
        self.assertEqual(mine, theirs)
        self.assertNotEqual(mine, whom.match_code("Acme takes the gold sponsorship for 2027 at $45,000.", "2026-11-17"))
        self.assertNotEqual(mine, whom.match_code("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-18"))

    def test_a_stated_code_must_be_the_real_one(self):
        good = swap(FULL, "  - supersedes: M1\n", "  - supersedes: M1\n  - match: 58b7c20d01c4d190\n")
        self.assertEqual(whom.lint(good), [])
        self.assertTrue(any("match" in p for p in whom.lint(good.replace("58b7c20d01c4d190", "0000000000000000"))))

    def test_marking_an_entry_done_does_not_change_its_code(self):
        self.assertEqual(whom.to_json(SAM)["mutual"][0]["match"],
                         whom.match_code("We split the cost of the lake cabin evenly.", "2026-08-02"))


class TwoHalves(unittest.TestCase):
    """Dana's file about Riley and Riley's file about Dana, written separately."""

    def setUp(self):
        self.riley_on_dana = whom.to_json(FULL)
        self.dana_on_riley = whom.to_json(read("riley-chen.whom.md"))

    def test_the_same_mutual_entry_has_the_same_code_in_both_files(self):
        mine = {m["match"]: m for m in self.riley_on_dana["mutual"]}
        theirs = {m["match"]: m for m in self.dana_on_riley["mutual"]}
        shared = set(mine) & set(theirs)
        self.assertEqual(len(shared), 1)
        code = shared.pop()
        self.assertEqual(mine[code]["statement"], theirs[code]["statement"])
        # Each owner numbers their own entries; the match code is what matches, not the id.
        self.assertEqual((mine[code]["id"], theirs[code]["id"]), ("M2", "M1"))

    def test_each_side_holds_the_others_words_as_evidence(self):
        gold_r = [m for m in self.riley_on_dana["mutual"] if m["id"] == "M2"][0]
        gold_d = self.dana_on_riley["mutual"][0]
        self.assertEqual(gold_r["mine"]["quote"], gold_d["theirs"]["quote"])
        self.assertEqual(gold_r["theirs"]["quote"], gold_d["mine"]["quote"])

    def test_open_lines_mirror(self):
        said = lambda view: sorted((o["by"], o["text"]) for o in view["open"] if o["state"] == "open")
        flipped = sorted(("them" if who == "me" else "me", text) for who, text in said(self.dana_on_riley))
        self.assertEqual(len(flipped), 2)
        self.assertEqual(said(self.riley_on_dana), flipped)

    def test_the_rest_is_private_to_each(self):
        self.assertNotEqual(self.riley_on_dana["who"], self.dana_on_riley["who"])
        self.assertNotEqual(self.riley_on_dana["mutual"][1]["why"], self.dana_on_riley["mutual"][0]["why"])


class Unconfirmed(unittest.TestCase):
    def test_a_program_wrote_it_and_the_owner_has_not_confirmed(self):
        view = whom.to_json(NEW)
        self.assertEqual([(o["by"], o["confirmed"]) for o in view["open"]], [("me", False)])
        # The unanswered question is not a promise of theirs. It is a fact in History.
        self.assertIn("My question of 2026-11-28 has no reply yet.", [h["text"] for h in view["history"]])
        self.assertEqual([o["text"] for o in view["open"]], ["Send the venue floor plan."])
        self.assertEqual(view["identity"], "probable")
        self.assertTrue(all(o["confirmed"] for o in whom.to_json(FULL)["open"]))


class Refresh(unittest.TestCase):
    """A refresh renews what a program wrote and leaves what the owner wrote."""

    def setUp(self):
        self.merged_text = whom.merge(FULL, FRESH)
        self.merged = whom.to_json(self.merged_text)
        self.before = whom.to_json(FULL)

    def test_the_result_conforms(self):
        self.assertEqual(whom.lint(self.merged_text), [])

    def test_facts_are_renewed(self):
        self.assertEqual(self.before["as_of"], "2026-11-28")
        self.assertEqual(self.merged["as_of"], "2026-12-05")
        self.assertEqual(self.merged["fresh_until"], "2026-12-12")  # the program writes the date
        summary = [h["text"] for h in self.merged["history"] if not h["date"] and not h["label"]]
        self.assertEqual(summary, ["Last contact 2026-12-03, a call."])

    def test_what_the_owner_wrote_is_untouched(self):
        self.assertNotEqual(whom.to_json(FRESH)["person"], self.before["person"])
        self.assertEqual(self.merged["person"], self.before["person"])
        self.assertEqual(self.merged["who"], self.before["who"])
        self.assertEqual(self.merged["mutual"], self.before["mutual"])
        confirmed = [o for o in self.merged["open"] if o["confirmed"]]
        self.assertEqual(confirmed, [o for o in self.before["open"] if o["state"] == "open"])

    def test_new_finds_are_added_unconfirmed_under_an_id_that_is_free(self):
        found = [o for o in self.merged["open"] if not o["confirmed"]]
        self.assertEqual([(o["id"], o["by"], o["text"]) for o in found], [("O3", "them", "Send the revised contract.")])
        ids = [o["id"] for o in self.merged["open"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_something_the_owner_already_has_is_not_found_again(self):
        texts = [o["text"].lower() for o in self.merged["open"]]
        self.assertEqual(texts.count("send the sponsor deck and the gold-tier terms."), 1)

    def test_a_program_cannot_confirm_on_the_owners_behalf(self):
        pushy = swap(FRESH, "(unconfirmed) [mail 2026-12-04]", "[mail 2026-12-04]")
        self.assertNotIn("Send the revised contract.", whom.merge(FULL, pushy))

    def test_a_program_cannot_mark_a_promise_done_on_the_owners_behalf(self):
        pushy = swap(FRESH, "(unconfirmed) [mail 2026-12-04]", "(done, unconfirmed) [mail 2026-12-04]")
        self.assertEqual(whom.lint(pushy), [])
        self.assertNotIn("Send the revised contract.", whom.merge(FULL, pushy))

    def test_a_program_may_add_a_proposed_mutual_entry_and_no_other_kind(self):
        fresh = swap(FRESH + """
## Mutual
- M1 proposed 2026-12-04: Dana speaks on the opening panel.
  - theirs: [mail 2026-12-04]
- M2 2026-12-04: Acme adds a booth for $5,000.
  - mine: [mail 2026-12-04]
  - theirs: [mail 2026-12-04]
- M3 proposed 2026-11-20: Dana joins the summit program committee.
  - mine: [meeting-notes 2026-11-20]
- M4 done 2026-12-02: Acme sends its logo files.
  - mine: [mail 2026-12-02]
  - theirs: [mail 2026-12-02]
  - done: Received. [mail 2026-12-03]
""", "(unconfirmed) [mail 2026-12-04]", "(unconfirmed, from M1) [mail 2026-12-04]")
        self.assertEqual(whom.lint(fresh), [])
        text = whom.merge(FULL, fresh)
        self.assertEqual(whom.lint(text), [])
        merged = whom.to_json(text)
        self.assertEqual(merged["mutual"][:3], self.before["mutual"])  # M1 to M3 are the owner's, unchanged
        added = merged["mutual"][3:]
        self.assertEqual([(m["id"], m["status"], m["statement"]) for m in added],
                         [("M4", "proposed", "Dana speaks on the opening panel.")])  # not the agreed one, the done one or the duplicate
        found = [o for o in merged["open"] if not o["confirmed"]][0]
        self.assertEqual(found["from"], "M4")  # follows the Mutual entry to its new id

    def test_if_the_producer_no_longer_knows_them_the_file_stands(self):
        self.assertEqual(whom.merge(FULL, read("unknown.whom.md")), FULL)

    def test_a_record_dated_before_the_file_changes_nothing(self):
        self.assertEqual(whom.merge(FULL, swap(FRESH, "as_of: 2026-12-05", "as_of: 2026-11-01")), FULL)
        self.assertEqual(whom.merge(FULL, swap(FRESH, "as_of: 2026-12-05", "as_of: today")), FULL)
        same_day = swap(FRESH, "as_of: 2026-12-05", "as_of: 2026-11-28")
        self.assertNotEqual(whom.merge(FULL, same_day), FULL)

    def test_quotes_kept_from_the_owner_keep_quotes_yes(self):
        self.assertEqual(whom.parse(FRESH)["meta"]["quotes"], "no")
        self.assertEqual(self.merged["quotes"], "yes")

    def test_a_refresh_is_stable(self):
        self.assertEqual(whom.merge(self.merged_text, FRESH), self.merged_text)


class Log(unittest.TestCase):
    """The interaction log: dated History entries. A refresh adds to it and never removes from it."""

    def setUp(self):
        self.merged = whom.merge(FULL, FRESH)
        self.lines = self.merged.splitlines()

    def test_a_past_dated_entry_survives_a_refresh_byte_for_byte(self):
        log = [line for line in FULL.splitlines() if re.match(r"- 2026-(09|11)-\d\d: ", line)]
        self.assertEqual(len(log), 4)
        for line in log:
            self.assertNotIn(line, FRESH)  # the fresh record does not carry them
            self.assertIn(line, self.lines)

    def test_an_entry_that_was_scheduled_joins_the_log_once_its_date_has_passed(self):
        was_scheduled = "- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]"
        self.assertIn(was_scheduled, FULL)
        self.assertIn(was_scheduled, self.lines)  # as the file had it; the fresh copy of the same entry is not added
        self.assertEqual(self.merged.count("Contract review call."), 1)

    def test_a_new_dated_entry_is_added_once(self):
        new = "- 2026-12-01: Email. Dana sent the draft contract. [mail 2026-12-01]"
        self.assertNotIn(new, FULL)
        self.assertEqual(self.lines.count(new), 1)
        again = whom.merge(self.merged, FRESH)
        self.assertEqual(again.splitlines().count(new), 1)
        self.assertEqual(again, self.merged)

    def test_the_same_entry_in_other_case_and_spacing_is_not_added_again(self):
        echo = FRESH + "- O4 They will: Check the dates. (unconfirmed) [mail 2026-12-04]\n"
        echo = swap(echo, "- 2026-12-01: Email.", "- 2026-11-20:  call. dana RAISED the program committee; "
                    "I said I would think about it. [meeting-notes 2026-12-05]\n- 2026-12-01: Email.")
        merged = whom.merge(FULL, echo)
        self.assertEqual(len([line for line in merged.splitlines() if line.startswith("- 2026-11-20")]), 1)
        self.assertIn("- 2026-11-20: Call. Dana raised the program committee; I said I would think about it. "
                      "[meeting-notes 2026-11-20]", merged.splitlines())

    def test_a_scheduled_entry_that_is_no_longer_in_the_fresh_record_is_removed(self):
        cancelled = "- 2026-12-20 09:00: Venue walkthrough. [calendar 2026-11-28]"
        file = swap(FULL, "- 2026-12-03 10:00: Contract review call.", cancelled + "\n- 2026-12-03 10:00: Contract review call.")
        self.assertEqual(whom.lint(file), [])
        merged = whom.merge(file, FRESH)
        self.assertNotIn("Venue walkthrough", merged)
        self.assertIn("- 2026-12-10 15:00: Follow-up call. [calendar 2026-12-05]", merged.splitlines())

    def test_an_owners_next_line_survives_and_an_unconfirmed_one_is_replaced(self):
        own = "- Next: Call Dana about the keynote slot. [notes 2026-11-27]"
        file = swap(FULL, "- Next: Send the deck", own + "\n- Next: Send the deck")
        merged = whom.merge(file, FRESH).splitlines()
        self.assertIn(own, merged)
        self.assertEqual([line for line in merged if "Send the deck before the 3 December call." in line], [])
        self.assertIn("- Next: Send the revised contract back by Friday. (unconfirmed) [suggested 2026-12-05]", merged)

    def test_a_labelled_line_a_program_did_not_mark_is_not_added(self):
        unmarked = swap(FRESH, "by Friday. (unconfirmed) [suggested 2026-12-05]", "by Friday. [suggested 2026-12-05]")
        self.assertEqual(whom.lint(unmarked), [])
        self.assertNotIn("Send the revised contract back by Friday.", whom.merge(FULL, unmarked))

    def test_history_is_summary_lines_then_labelled_lines_then_dated_entries_newest_first(self):
        own = "- Waiting on: Their legal review. [mail 2026-11-25]"
        file = swap(FULL, "- Next: Send the deck", own + "\n- Next: Send the deck")
        view = whom.to_json(whom.merge(file, FRESH))
        self.assertEqual(history_kinds(view), ["summary"] + ["labelled"] * 5 + ["dated"] * 7)
        # The program's own lines (the fresh one, then what it reports about the header), then the owner's in
        # their order, then the line filed from Open.
        self.assertEqual([h["label"] for h in view["history"][1:6]], ["Next", "Changed", "Changed", "Waiting on", "Kept"])
        stamps = [(h["date"], h["time"] or "") for h in view["history"][6:]]
        self.assertEqual(stamps, sorted(stamps, reverse=True))
        self.assertEqual(stamps[0], ("2026-12-10", "15:00"))  # what is scheduled has the latest date
        self.assertEqual(stamps[-1], ("2026-09-10", ""))

    def test_loose_text_inside_history_is_kept(self):
        file = swap(FULL, "## History\n", "## History\nShe prefers the phone for anything urgent.\n")
        merged = whom.merge(file, FRESH)
        self.assertIn("## History\nShe prefers the phone for anything urgent.\n- Last contact 2026-12-03", merged)
        self.assertEqual(whom.merge(merged, FRESH), merged)


class Filing(unittest.TestCase):
    """An Open line the owner marked `done` or `dropped` is filed under History by the next refresh."""

    MARKED = swap(FULL, """- O1 I will: Send the sponsor deck and the gold-tier terms. (due 2026-11-30, from M2) [meeting-notes 2026-11-16]
- O2 They will: Return the signed order form. (from M2) [mail 2026-11-17]
- O3 I will: Introduce Dana to our venue lead. (done) [mail 2026-10-02]
""", """- O1 I will: Send the sponsor deck. (done, due 2026-11-30, from M2) [meeting-notes 2026-11-16] [mail 2026-11-29]
- O2 They will: Return the signed order form. (done) [mail 2026-11-17]
- O3 I will: Share the full attendee list. (dropped) [notes 2026-11-02]
- O4 They will: Send a draft press release. (from M2, dropped) [mail 2026-10-30]
- O5 I will: Book the venue walkthrough. [mail 2026-11-21]
""")
    FILED = ["- Kept: Send the sponsor deck. [meeting-notes 2026-11-16] [mail 2026-11-29]",
             "- They kept: Return the signed order form. [mail 2026-11-17]",
             "- Dropped: Share the full attendee list. [notes 2026-11-02]",
             "- They dropped: Send a draft press release. [mail 2026-10-30]"]

    def test_until_a_refresh_runs_a_marked_line_sits_in_open(self):
        self.assertEqual(whom.lint(self.MARKED), [])
        self.assertEqual([(o["by"], o["state"]) for o in whom.to_json(self.MARKED)["open"]],
                         [("me", "done"), ("them", "done"), ("me", "dropped"), ("them", "dropped"), ("me", "open")])

    def test_a_refresh_files_each_marked_line_under_the_label_for_who_said_it_and_how_it_ended(self):
        merged = whom.merge(self.MARKED, FRESH)
        self.assertEqual(whom.lint(merged), [])
        for line in self.FILED:
            self.assertNotIn(line, self.MARKED)
        labelled = [line for line in merged.splitlines() if re.match(r"- (They )?(kept|dropped): ", line, re.I)]
        self.assertEqual(labelled, self.FILED)  # same text, same source tags, no `due` and no `from`
        view = whom.to_json(merged)
        self.assertEqual([(o["id"], o["text"], o["confirmed"]) for o in view["open"]],
                         [("O5", "Book the venue walkthrough.", True), ("O6", "Send the revised contract.", False),
                          ("O7", "send the sponsor deck and the gold-tier terms.", False),
                          ("O8", "Introduce Dana to our venue lead.", False)])
        self.assertEqual([h["label"] for h in view["history"] if h["label"] and h["confirmed"]],
                         ["Kept", "They kept", "Dropped", "They dropped"])

    def test_a_filed_promise_is_not_found_again(self):
        echo = FRESH + ("- O4 I will: send the  sponsor deck. (unconfirmed) [mail 2026-11-16]\n"
                        "- O5 They will: Send a draft press release. (unconfirmed) [mail 2026-10-30]\n")
        self.assertEqual(whom.lint(echo), [])
        once = whom.merge(self.MARKED, echo)
        twice = whom.merge(once, echo)
        for merged in (once, twice):
            texts = [o["text"].lower() for o in whom.to_json(merged)["open"]]
            self.assertNotIn("send the  sponsor deck.", texts)
            self.assertNotIn("send a draft press release.", texts)
            self.assertIn("send the revised contract.", texts)  # something new is still found
        self.assertEqual(twice, once)

    def test_kept_and_dropped_lines_survive_a_refresh_byte_for_byte_and_stop_the_promise_being_found_again(self):
        kept = "- Kept: Introduce Dana to our venue lead.   [mail 2026-10-02]"
        dropped = "- They dropped: Send the 2025 attendee list. [notes 2026-11-02]"
        file = swap(FULL, "- O3 I will: Introduce Dana to our venue lead. (done) [mail 2026-10-02]\n", "")
        file = swap(file, "- Next: Send the deck", kept + "\n" + dropped + "\n- Next: Send the deck")
        self.assertEqual(whom.lint(file), [])
        echo = FRESH + "- O4 They will: SEND the 2025  attendee list. (unconfirmed) [mail 2026-10-01]\n"
        offered = [o["text"] for o in whom.to_json(echo)["open"]]
        self.assertIn("Introduce Dana to our venue lead.", offered)
        self.assertIn("SEND the 2025  attendee list.", offered)
        merged = whom.merge(file, echo)
        self.assertIn(kept, merged.splitlines())  # exactly as typed, odd spacing included
        self.assertIn(dropped, merged.splitlines())
        self.assertEqual([o["text"] for o in whom.to_json(merged)["open"] if not o["confirmed"]], ["Send the revised contract."])
        self.assertEqual(whom.merge(merged, echo), merged)

    def test_a_line_the_program_found_and_the_owner_marked_is_filed_too(self):
        file = swap(FILE, "Return the signed order form. (unconfirmed) [", "Return the signed order form. (done, unconfirmed) [")
        merged = whom.merge(file, FRESH)
        self.assertIn("- They kept: Return the signed order form. [mail 2026-11-17]", merged.splitlines())
        self.assertNotIn("Return the signed order form.", [o["text"] for o in whom.to_json(merged)["open"]])


class PersonKeys(unittest.TestCase):
    """The person keys a file holds are the owner's. A refresh fills an empty one and reports a different value."""

    CHANGED = "- Changed: %s (unconfirmed) [refresh 2026-12-05]"
    EMAILS = CHANGED % "emails may also include d.okafor@acme-robotics.example."
    TITLE = CHANGED % "title may now be VP Partnerships."

    def setUp(self):
        self.held = whom.to_json(FULL)["person"]
        self.offered = whom.to_json(FRESH)["person"]
        self.merged = whom.merge(FULL, FRESH)

    @staticmethod
    def changed(text):
        return [line for line in text.splitlines() if line.startswith("- Changed: ")]

    def test_a_key_the_file_holds_is_not_replaced(self):
        self.assertEqual((self.held["title"], self.offered["title"]), ("Head of Partnerships", "VP Partnerships"))
        self.assertEqual(self.held["emails"], ["dana@acme-robotics.example", "dana.okafor@mail.example"])
        self.assertEqual(self.offered["emails"], ["dana@acme-robotics.example", "d.okafor@acme-robotics.example"])
        self.assertIn("as_of: 2026-12-05", self.merged.splitlines())  # the refresh happened
        self.assertEqual(whom.to_json(self.merged)["person"], self.held)
        self.assertIn("title: Head of Partnerships", self.merged.splitlines())
        self.assertIn("emails: [dana@acme-robotics.example, dana.okafor@mail.example]", self.merged.splitlines())

    def test_a_key_the_file_holds_comes_back_exactly_as_typed(self):
        typed = 'title:   "Head of Partnerships"'
        file = swap(FULL, "title: Head of Partnerships", typed)
        self.assertEqual(whom.to_json(file)["person"]["title"], "Head of Partnerships")
        self.assertNotIn(typed, whom.serve(file))  # not how the reader would write the same value
        self.assertEqual(self.offered["title"], "VP Partnerships")
        self.assertIn(typed, whom.merge(file, FRESH).splitlines())

    def test_a_key_the_file_holds_is_not_removed_when_the_fresh_record_has_none(self):
        self.assertEqual(self.held["phones"], ["+1 555 0100"])
        self.assertNotIn("phones", self.offered)
        self.assertIn('phones: ["+1 555 0100"]', self.merged.splitlines())
        self.assertEqual([line for line in self.changed(self.merged) if "phones" in line], [])

    def test_a_key_the_file_has_no_value_for_is_filled(self):
        file = swap(swap(FULL, "org: Acme Robotics\n", ""), "title: Head of Partnerships", "title:")
        fresh = swap(FRESH, "title: VP Partnerships\n", 'title: VP Partnerships\nhandles: ["@dana"]\nuid: dana-okafor-01\n')
        self.assertEqual((whom.lint(file), whom.lint(fresh)), ([], []))
        before = whom.to_json(file)["person"]
        self.assertEqual([key for key in ("handles", "org", "title", "uid") if before.get(key)], [])
        merged = whom.merge(file, fresh)
        after = whom.to_json(merged)["person"]
        self.assertEqual([after.get(key) for key in ("handles", "org", "title", "uid")],
                         [["@dana"], "Acme Robotics", "VP Partnerships", "dana-okafor-01"])
        self.assertEqual([line for line in merged.splitlines() if line.startswith("title:")], ["title: VP Partnerships"])
        # A key the program filled was not the owner's to approve, so nothing is reported for it.
        self.assertEqual(self.changed(merged), [self.EMAILS])
        self.assertEqual(whom.lint(merged), [])
        # From then on the file holds it: the next refresh leaves it, and reports what differs.
        later = swap(swap(fresh, "title: VP Partnerships", "title: Chief of Staff"), "uid: dana-okafor-01", "uid: dana-okafor-02")
        again = whom.merge(merged, later)
        self.assertEqual(whom.to_json(again)["person"], after)
        self.assertEqual(self.changed(again), [self.EMAILS, self.CHANGED % "title may now be Chief of Staff.",
                                               self.CHANGED % "uid may now be dana-okafor-02."])

    def test_a_key_whose_fresh_value_differs_gets_exactly_one_changed_line(self):
        differs = [key for key in self.offered if self.offered[key] != self.held[key]]
        self.assertEqual(differs, ["emails", "title"])  # name and org are the same in both
        self.assertEqual(self.changed(FULL) + self.changed(FRESH), [])
        self.assertEqual(self.changed(self.merged), [self.EMAILS, self.TITLE])
        reported = [h for h in whom.to_json(self.merged)["history"] if h["label"] == "Changed"]
        source = [{"label": "refresh", "date": "2026-12-05"}]  # the date is the fresh record's as_of
        self.assertEqual([(h["text"], h["confirmed"], h["sources"]) for h in reported],
                         [("emails may also include d.okafor@acme-robotics.example.", False, source),
                          ("title may now be VP Partnerships.", False, source)])

    def test_the_changed_line_goes_away_when_the_owner_adopts_the_value(self):
        self.assertIn(self.TITLE, self.changed(self.merged))
        adopted = swap(self.merged, "title: Head of Partnerships", "title: VP Partnerships")  # the owner edits the header
        again = whom.merge(adopted, FRESH)
        self.assertEqual(self.changed(again), [self.EMAILS])  # the other difference is still reported
        self.assertEqual(whom.to_json(again)["person"]["title"], "VP Partnerships")
        both = swap(again, "emails: [dana@acme-robotics.example, dana.okafor@mail.example]",
                    "emails: [dana@acme-robotics.example, dana.okafor@mail.example, d.okafor@acme-robotics.example]")
        self.assertEqual(self.changed(whom.merge(both, FRESH)), [])

    def test_the_changed_line_goes_away_when_the_fresh_value_no_longer_differs(self):
        self.assertIn(self.TITLE, self.changed(self.merged))
        back = swap(FRESH, "title: VP Partnerships", "title: head of  PARTNERSHIPS")  # case and white space do not count
        again = whom.merge(self.merged, back)
        self.assertEqual(self.changed(again), [self.EMAILS])
        self.assertIn("title: Head of Partnerships", again.splitlines())

    def test_a_list_key_is_reported_for_the_items_the_file_does_not_list(self):
        listed = "emails: [dana@acme-robotics.example, d.okafor@acme-robotics.example]"
        self.assertEqual((self.held["phones"], self.offered.get("phones")), (["+1 555 0100"], None))
        more = swap(FRESH, listed, "emails: [DANA@acme-robotics.example, d.okafor@acme-robotics.example, dana@new-co.example]")
        more = swap(more, "org: Acme Robotics\n", 'org: Acme Robotics\nphones: ["+1 555 0100", "+1 555 0199"]\n')
        self.assertEqual(whom.lint(more), [])
        merged = whom.merge(FULL, more)
        self.assertEqual(self.changed(merged),
                         [self.CHANGED % "emails may also include d.okafor@acme-robotics.example, dana@new-co.example.",
                          self.CHANGED % "phones may also include +1 555 0199.", self.TITLE])
        self.assertEqual((whom.to_json(merged)["person"]["emails"], whom.to_json(merged)["person"]["phones"]),
                         (self.held["emails"], self.held["phones"]))

    def test_a_list_key_is_not_reported_when_the_fresh_record_lists_nothing_new(self):
        listed = "emails: [dana@acme-robotics.example, d.okafor@acme-robotics.example]"
        for fewer in ("emails: [dana.okafor@mail.example]",                               # one of the two the file lists
                      "emails: [Dana.Okafor@mail.example, dana@acme-robotics.example]"):  # both, in another order and case
            fresh = swap(FRESH, listed, fewer)
            self.assertNotEqual(whom.to_json(fresh)["person"]["emails"], self.held["emails"])
            merged = whom.merge(FULL, fresh)
            self.assertEqual(self.changed(merged), [self.TITLE], fewer)
            self.assertEqual(whom.to_json(merged)["person"]["emails"], self.held["emails"])

    def test_a_list_item_is_compared_by_its_value_not_its_label(self):
        listed = "emails: [dana@acme-robotics.example, d.okafor@acme-robotics.example]"
        fresh = re.sub(r"(?m)^whom: .*$", "whom: 0.2", FRESH, count=1)  # a 0.1 record holds no label
        labeled = swap(fresh, listed, "emails: [dana@acme-robotics.example (work), dana.okafor@mail.example (home)]")
        labeled = swap(labeled, "org: Acme Robotics\n", 'org: Acme Robotics\nphones: ["+1 555 0100 (mobile)"]\n')
        self.assertEqual(whom.lint(labeled), [])
        self.assertEqual(len(whom.to_json(labeled)["person"]["labels"]), 3)  # precondition: every item has a label
        self.assertEqual(self.changed(whom.merge(FULL, labeled)), [self.TITLE])
        # The other way round: the file's items have labels, the fresh record's do not.
        file = swap(FULL, "emails: [dana@acme-robotics.example, dana.okafor@mail.example]",
                    "emails: [dana@acme-robotics.example (work), dana.okafor@mail.example (home)]")
        self.assertEqual(self.changed(whom.merge(file, FRESH)), [self.EMAILS, self.TITLE])
        # A value the file does not list is reported as the fresh record lists it, label and all.
        new = swap(FRESH, listed, "emails: [dana@acme-robotics.example, d.okafor@acme-robotics.example (work)]")
        self.assertEqual(self.changed(whom.merge(FULL, new)),
                         [self.CHANGED % "emails may also include d.okafor@acme-robotics.example (work).", self.TITLE])

    def test_a_refresh_that_reports_a_difference_is_stable(self):
        self.assertEqual(self.changed(self.merged), [self.EMAILS, self.TITLE])
        self.assertEqual(whom.merge(self.merged, FRESH), self.merged)
        once = whom.merge(FILE, FRESH)
        self.assertEqual(self.changed(once), [self.EMAILS, self.TITLE])
        self.assertEqual(whom.merge(once, FRESH), once)

    def test_a_refreshed_file_and_its_record_conform(self):
        merged = whom.merge(FILE, FRESH)
        record = whom.serve(merged)
        self.assertEqual([self.changed(merged), self.changed(record)], [[self.EMAILS, self.TITLE]] * 2)
        self.assertEqual(whom.lint(merged, file=True), [])
        self.assertEqual(whom.lint(record), [])

    def test_a_changed_line_holds_no_double_quote(self):
        fresh = swap(swap(NEW, "as_of: 2026-11-28", "as_of: 2026-12-01"), "org: Northwind", 'org: Northwind "Events" Group')
        self.assertEqual(whom.to_json(fresh)["person"]["org"], 'Northwind "Events" Group')
        self.assertEqual((whom.to_json(NEW)["quotes"], whom.lint(fresh)), ("no", []))
        merged = whom.merge(NEW, fresh)
        self.assertEqual(self.changed(merged),
                         ["- Changed: org may now be Northwind 'Events' Group. (unconfirmed) [refresh 2026-12-01]"])
        self.assertEqual(whom.to_json(merged)["quotes"], "no")
        self.assertEqual(whom.lint(merged), [])

    def test_a_changed_line_ends_in_one_period(self):
        fresh = swap(swap(NEW, "as_of: 2026-11-28", "as_of: 2026-12-01"), "org: Northwind", "org: Northwind Inc.")
        self.assertEqual(whom.to_json(fresh)["person"]["org"], "Northwind Inc.")
        self.assertEqual(self.changed(whom.merge(NEW, fresh)),
                         ["- Changed: org may now be Northwind Inc. (unconfirmed) [refresh 2026-12-01]"])

    def test_a_refresh_never_changes_owner(self):
        fresh = swap(FRESH, "owner: Riley Chen", "owner: R. Chen")
        self.assertEqual(whom.to_json(FULL)["owner"], "Riley Chen")
        merged = whom.merge(FULL, fresh)
        self.assertIn("as_of: 2026-12-05", merged.splitlines())  # the refresh happened
        self.assertEqual(whom.to_json(merged)["owner"], "Riley Chen")
        self.assertEqual([line for line in self.changed(merged) if "owner" in line], [])

    def test_the_bookkeeping_keys_are_still_the_programs(self):
        fresh = swap(FRESH, "identity: confirmed\n", "identity: probable\npurpose: weekly refresh\n")
        self.assertEqual(whom.lint(fresh), [])
        before = whom.to_json(FULL)
        self.assertEqual((before["as_of"], before.get("fresh_until"), before["identity"], before.get("purpose")),
                         ("2026-11-28", None, "confirmed", None))
        after = whom.to_json(whom.merge(FULL, fresh))
        self.assertEqual((after["as_of"], after["fresh_until"], after["identity"], after["purpose"]),
                         ("2026-12-05", "2026-12-12", "probable", "weekly refresh"))


class WholeFile(unittest.TestCase):
    """One file per person: the format's four sections plus whatever the owner keeps beside them."""

    def test_private_sections_and_keys_are_fine_in_a_file_and_refused_in_a_record(self):
        self.assertEqual(whom.lint(FILE, file=True), [])
        strict = whom.lint(FILE)
        self.assertTrue(any("`## Prep` is not one of" in p for p in strict), strict)
        self.assertTrue(any("`relationship` is not a key the format defines" in p for p in strict), strict)

    def test_serving_leaves_everything_private_behind(self):
        served = whom.serve(FILE)
        self.assertEqual(whom.lint(served), [])
        for private in ("## Private", "Under pressure", "Her manager", "## Prep", "January board meeting", "Ideas",
                        "opening panel", "relationship:", "tags:", "met:", "Keep her copied"):
            self.assertIn(private, FILE)
            self.assertNotIn(private, served)
        view = whom.to_json(served)
        self.assertEqual([o["id"] for o in view["open"]], ["O1", "O2"])
        self.assertEqual(view["mutual"][0]["id"], "M1")

    def test_since_and_pinned_survive_serve(self):
        text = swap(read("maya-torres.whom.md"), "as_of: 2026-11-28\n", "as_of: 2026-11-28\nsince: 2025-03-02\npinned: [title]\n")
        record = whom.serve(text)
        self.assertIn("\nsince: 2025-03-02\n", record)
        self.assertIn("\npinned: [title]\n", record)
        self.assertEqual(whom.lint(record), [])

    def test_pinned_is_a_list_even_without_brackets(self):
        text = swap(read("maya-torres.whom.md"), "as_of: 2026-11-28\n", "as_of: 2026-11-28\npinned: title\n")
        self.assertEqual(whom.parse(text)["meta"]["pinned"], ["title"])
        self.assertIn("\npinned: [title]\n", whom.serve(text))

    def test_private_yes_sticks_when_a_record_is_served_again(self):
        record = whom.serve(FILE)
        self.assertIn("\nprivate: yes\n", record)
        self.assertNotIn("\n## Private\n", record)  # the mark is all that is left of the notes
        self.assertEqual(whom.serve(record), record)
        said = swap(read("maya-torres.whom.md"), "quotes: no\n", "quotes: no\nprivate: yes\n")
        self.assertIn("\nprivate: yes\n", whom.serve(said))

    def test_a_private_section_of_blank_lines_gives_no_mark(self):
        empty = read("maya-torres.whom.md") + "\n## Private\n\n   \n"
        self.assertEqual(whom.lint(empty, file=True), [])
        self.assertNotIn("private:", whom.serve(empty))
        self.assertNotIn("private", whom.to_json(empty))
        self.assertIn("\nprivate: yes\n", whom.serve(empty + "- One note.\n"))  # one line is enough

    def test_serving_and_trimming_keep_the_version(self):
        # A record with nothing 0.1 does not allow in a record: no since, pinned, private or labeled list item.
        maya = read("maya-torres.whom.md")
        for version in ("0.1", "0.2"):
            text = re.sub(r"(?m)^whom: .*$", "whom: " + version, maya, count=1)
            self.assertIn("\nwhom: %s\n" % version, text)
            for out in (whom.serve(text), whom.trim(text, 600), whom.trim(text, 10)):
                self.assertIn("\nwhom: %s\n" % version, out)

    def test_a_record_that_holds_what_0_1_does_not_allow_says_0_2(self):
        self.assertIn("\nwhom: 0.1\n", FILE)
        self.assertIn("\n## Private\n", FILE)  # precondition: the record will say private: yes
        record = whom.serve(FILE)
        self.assertIn("\nwhom: 0.2\n", record)
        self.assertEqual(whom.lint(record), [])
        self.assertEqual(whom.to_json(FILE)["whom"], "0.2")  # the view of a file is the view of its record
        maya = read("maya-torres.whom.md")
        self.assertIn("\nwhom: 0.1\n", whom.serve(maya))
        for new in ("emails: [maya@fernlight.example (work)]", "emails: [maya@fernlight.example]\nsince: 2025-03-02",
                    "emails: [maya@fernlight.example]\npinned: [title]"):
            text = swap(maya, "emails: [maya@fernlight.example]", new)
            self.assertIn("\nwhom: 0.2\n", whom.serve(text), new)
            self.assertEqual((whom.to_json(text)["whom"], whom.lint(whom.serve(text))), ("0.2", []), new)

    def test_a_record_cut_to_the_floor_says_0_1_again_when_nothing_new_is_left(self):
        maya = swap(read("maya-torres.whom.md"), "emails: [maya@fernlight.example]",
                    "emails: [maya@fernlight.example (work)]\nsince: 2025-03-02")
        self.assertIn("\nwhom: 0.1\n", maya)
        self.assertIn("\nwhom: 0.2\n", whom.trim(maya, 600))  # the label and since are still there
        floor = whom.trim(maya, 10)
        self.assertEqual([key for key in ("emails", "since") if key + ":" in floor], [])  # the floor dropped both
        self.assertIn("\nwhom: 0.1\n", floor)
        self.assertEqual(whom.lint(floor), [])
        self.assertIn("\nwhom: 0.2\n", whom.trim(FILE, 10))  # private: yes stays at the floor, and so does 0.2

    def test_private_yes_survives_the_trim_floor(self):
        for text in (FILE, whom.serve(FILE)):
            cut = whom.trim(text, 10)
            self.assertEqual(sorted(whom.to_json(cut)["omitted"]), ["history", "mutual", "open", "who"])
            self.assertNotIn("fresh_until", cut)  # the header was cut to the floor
            self.assertIn("\nprivate: yes\n", cut)
            self.assertEqual(whom.lint(cut), [])

    def test_the_json_view_and_a_trimmed_record_never_include_private_content(self):
        self.assertIn("pressure", FILE)
        self.assertNotIn("pressure", str(whom.to_json(FILE)))
        cut = whom.trim(FILE, 5000)
        self.assertNotIn("Prep", cut)
        self.assertNotIn("relationship", cut)
        self.assertEqual(whom.lint(cut), [])

    def test_a_refresh_changes_only_what_the_program_owns(self):
        merged = whom.merge(FILE, FRESH)
        self.assertEqual(whom.lint(merged, file=True), [])
        before, after = FILE.split("\n"), merged.split("\n")
        # Every line that is the owner's, and every log entry, is still there byte for byte.
        for line in before:
            program_owned = (line.startswith(("as_of:", "fresh_until:"))
                             or "Last contact 2026-11-20" in line or "unconfirmed" in line)
            if not program_owned:
                self.assertIn(line, after, line)
        # Private sections keep their place and their text.
        self.assertIn("## Prep\nAsk about Acme's January board meeting before the contract call.\n", merged)
        self.assertLess(merged.index("## Mutual"), merged.index("## Prep"))
        self.assertIn("## Private\n- Under pressure to show results from the sponsorship by Q2. [call 2026-11-20]\n"
                      "- Her manager leaves in January. Do not raise it unless she does. [call 2026-11-20]\n", merged)
        self.assertIn("relationship: customer\nmet: 2024-10-12\ntags: [sponsor, summit-2027]", merged)
        # The program's parts are new.
        self.assertIn("as_of: 2026-12-05", after)
        self.assertIn("fresh_until: 2026-12-12", after)
        # The person's details are the owner's: what the program resolved is reported, not written.
        self.assertNotIn("title: VP Partnerships", after)
        self.assertIn("- Changed: title may now be VP Partnerships. (unconfirmed) [refresh 2026-12-05]", after)
        self.assertIn("- Last contact 2026-12-03, a call. [calendar 2026-12-03]", after)
        self.assertNotIn("Last contact 2026-11-20", merged)
        self.assertNotIn("Send the deck before the 3 December call.", merged)
        self.assertIn("- 2026-12-10 15:00: Follow-up call. [calendar 2026-12-05]", after)
        # The old unconfirmed find is gone, the new ones are in, and the owner's line was not found again.
        lines = whom.to_json(merged)["open"]
        self.assertEqual([(o["id"], o["confirmed"], o["text"]) for o in lines],
                         [("O1", True, "Send the sponsor deck and the gold-tier terms."),
                          ("O2", False, "Send the revised contract."),
                          ("O3", False, "Introduce Dana to our venue lead.")])

    def test_a_refresh_is_stable(self):
        once = whom.merge(FILE, FRESH)
        self.assertEqual(whom.merge(once, FRESH), once)

    def test_a_file_with_only_private_notes_gains_the_sections_above_them(self):
        notes_only = """---
whom: 0.1
owner: Riley Chen
as_of: 2026-01-01
identity: confirmed
quotes: no
name: Dana Okafor
status: active
---

# Dana Okafor

## Context
Met at the fall meetup. Sponsor lead.

## Interactions
- 2026-11-20 call about the committee
"""
        merged = whom.merge(notes_only, FRESH)
        self.assertEqual(whom.lint(merged, file=True), [])
        order = [line[3:] for line in merged.split("\n") if line.startswith("## ")]
        self.assertEqual(order, ["Who", "History", "Open", "Context", "Interactions"])
        self.assertIn("## Context\nMet at the fall meetup. Sponsor lead.\n\n## Interactions\n- 2026-11-20 call about the committee\n", merged)
        self.assertIn("status: active", merged)
        # Who was empty, so the program may fill it once.
        self.assertIn("- Works at Acme Robotics. [contacts 2026-12-05]", merged)


class CommandLine(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = whom.main(["whom.py"] + list(args))
        return code, out.getvalue(), err.getvalue()

    def test_lint_checks_a_record_and_with_file_a_whole_file(self):
        path = os.path.join(ROOT, "examples", "dana-okafor.file.whom.md")
        self.assertEqual(self.run_main("lint", "--file", path)[0], 0)
        code, out, _ = self.run_main("lint", path)
        self.assertEqual(code, 1)
        self.assertIn("`## Private` is not one of", out)

    def test_trim_takes_max_chars(self):
        path = os.path.join(ROOT, "examples", "dana-okafor.whom.md")
        code, out, _ = self.run_main("trim", path, "--max-chars", "900")
        self.assertEqual((code, out), (0, SMALL))
        code, out, err = self.run_main("trim", path, "--budget", "900")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--max-chars", err)

    def test_the_usage_text_names_no_retired_flag(self):
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("lint [--file]", err)
        for retired in ("--kept", "--budget", "holder"):
            self.assertNotIn(retired, err)


class Changes(unittest.TestCase):
    """SPEC section 5.2: a change to a front-matter key is a dated History entry with fixed wording."""

    def read(self, line):
        return whom.read_change(whom.read_entry({"line": line[2:], "sub": []}))

    def test_every_change_line_reads_back(self):
        for key, kind, old, new in [("title", "changed", "Founder", "CEO"), ("org", "set", None, "Fernlight"),
                                    ("emails", "added", None, "maya@new.example (work)"), ("title", "removed", "CEO", None)]:
            line = whom.change_line("2026-12-01", key, kind, old, new, "contacts")
            change = self.read(line)
            self.assertEqual((change["key"], change["kind"], change["old"], change["new"]), (key, kind, old, new))

    def test_the_five_forms_are_written_word_for_word(self):
        self.assertEqual(whom.change_line("2026-12-01", "title", "changed", "Founder", "CEO", "contacts"),
                         "- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]")
        self.assertEqual(whom.change_line("2026-12-01", "org", "set", None, "Fernlight", "contacts"),
                         "- 2026-12-01: Set org to Fernlight. [contacts 2026-12-01]")
        self.assertEqual(whom.change_line("2026-12-01", "emails", "added", None, "maya@new.example (work)", "contacts"),
                         "- 2026-12-01: Added maya@new.example (work) to emails. [contacts 2026-12-01]")
        self.assertEqual(whom.change_line("2026-12-01", "title", "removed", "CEO", None, "owner"),
                         "- 2026-12-01: Removed CEO from title. [owner 2026-12-01]")
        self.assertEqual(self.read(whom.private_change_line("2026-12-01", "owner")),
                         {"key": None, "kind": "private", "old": None, "new": None})

    def test_a_value_that_holds_from_or_to_reads_back(self):
        cases = [("title", "changed", "Founder", "Head of Sales to Clinics"),
                 ("title", "changed", "Assistant to the Director", "Director"),
                 ("title", "changed", "Chief of Staff to the CEO", "Envoy from Fernlight to Acme"),
                 ("title", "set", None, "Envoy to Acme from Fernlight"),
                 ("title", "removed", "Envoy from Fernlight to Acme", None),
                 ("handles", "added", None, "from to (signal)"),
                 ("org", "set", None, "Fernlight Inc."),
                 ("org", "changed", "Fernlight Inc.", "Fernlight Health Inc.")]
        for key, kind, old, new in cases:
            line = whom.change_line("2026-12-01", key, kind, old, new, "contacts")
            change = self.read(line)
            self.assertEqual((change["key"], change["kind"], change["old"], change["new"]), (key, kind, old, new), line)
        # Only an old value that holds ` to ` needs marking off; everything else is written as given.
        self.assertEqual(whom.change_line("2026-12-01", "title", "changed", "Founder", "Head of Sales to Clinics", "contacts"),
                         "- 2026-12-01: Changed title from Founder to Head of Sales to Clinics. [contacts 2026-12-01]")
        self.assertEqual(whom.change_line("2026-12-01", "title", "changed", "Assistant to the Director", "Director", "contacts"),
                         "- 2026-12-01: Changed title from `Assistant to the Director` to Director. [contacts 2026-12-01]")

    def test_a_change_line_that_would_not_read_back_is_refused(self):
        for key, kind, old, new in [("title", "changed", "a` to b", "c"), ("my key", "set", None, "x"),
                                    ("title", "set", None, "two\nlines"), ("title", "set", None, ""),
                                    ("title", "promoted", "a", "b")]:
            with self.assertRaises(whom.WhomError, msg=(key, kind, old, new)):
                whom.change_line("2026-12-01", key, kind, old, new, "contacts")

    def test_an_ordinary_entry_is_not_a_change(self):
        for line in ("2026-11-20: Call. Dana raised the program committee. [meeting-notes 2026-11-20]",
                     "2026-11-20: Set up to discuss pricing. [calendar 2026-11-20]",  # `up` is not a key
                     "2026-11-20: Added Maya to candidates. [notes 2026-11-20]",  # a key, but not a person key
                     "2026-11-20: Set purpose to one side. [notes 2026-11-20]",
                     "2026-11-20: Removed myself from query. [notes 2026-11-20]",
                     "2026-11-20: Set since to 2026-01-01. [notes 2026-11-20]",
                     "Set title to CEO. [contacts 2026-11-20]",  # no date: a summary line
                     "Changed: title may now be CEO. (unconfirmed) [refresh 2026-12-01]",
                     "2026-11-20: Changed title from Founder to CEO [contacts 2026-11-20]"):  # no period
            self.assertIsNone(whom.read_change(whom.read_entry({"line": line, "sub": []})), line)

    def test_of_two_changes_on_one_date_the_higher_one_is_current(self):
        text = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                    "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n"
                    "- 2026-11-27: Changed title from Founder to CEO. [contacts 2026-11-27]\n"
                    "- 2026-11-27: Changed title from CEO to Founder. [owner 2026-11-27]\n")
        record = whom.parse(text)
        self.assertEqual(whom.value_date(record, "title"), "2026-11-27")
        self.assertEqual(whom.changes(record, "title")[0]["new"], "CEO")
        self.assertEqual(whom.value_date(record, "org"), "2026-11-28")  # no entry, no since: as_of

    def test_changes_are_newest_first_whatever_the_order_of_the_log(self):
        text = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                    "- 2026-11-02: Set title to Founder. [contacts 2026-11-02]\n"
                    "- 2026-11-27: Changed title from Founder to CEO. [contacts 2026-11-27]\n"
                    "- 2026-11-27: Added maya@new.example (work) to emails. [contacts 2026-11-25]\n"
                    "- 2026-11-10: Changed private notes. [owner 2026-11-10]\n")
        self.assertEqual(whom.lint(text), [])
        record = whom.parse(text)
        found = whom.changes(record, "title")
        self.assertEqual([(c["date"], c["kind"], c["new"]) for c in found],
                         [("2026-11-27", "changed", "CEO"), ("2026-11-02", "set", "Founder")])
        self.assertEqual(found[0]["sources"], [{"label": "contacts", "date": "2026-11-27"}])
        self.assertEqual([c["new"] for c in whom.changes(record, "emails")], ["maya@new.example (work)"])
        self.assertEqual(whom.changes(record, "org"), [])
        self.assertEqual([c["date"] for c in whom.changes(record, None)], ["2026-11-10"])  # the Private changes

    def test_an_unconfirmed_change_entry_does_not_date_a_value(self):
        text = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                    "- 2026-11-27: Changed title from CEO to Chair. (unconfirmed) [contacts 2026-11-27]\n"
                    "- 2026-11-20: Changed title from Founder to CEO. [contacts 2026-11-20]\n")
        record = whom.parse(text)
        self.assertEqual([(c["date"], c["new"]) for c in whom.changes(record, "title")], [("2026-11-20", "CEO")])
        self.assertEqual(whom.value_date(record, "title"), "2026-11-20")
        history = whom.to_json(text)["history"]  # the view still shows it, and says it is not confirmed
        self.assertEqual((history[-2]["change"]["new"], history[-2]["confirmed"]), ("Chair", False))

    def test_a_change_entry_dated_after_as_of_is_not_a_change(self):
        maya = read("maya-torres.whom.md")
        self.assertIn("\nas_of: 2026-11-28\n", maya)  # precondition
        on_the_day = swap(maya, "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                          "- 2026-11-28: Set org to Fernlight. [contacts 2026-11-28]\n")
        self.assertEqual(whom.lint(on_the_day), [])
        self.assertEqual(whom.value_date(whom.parse(on_the_day), "org"), "2026-11-28")
        for entry in ("Set org to Future. [contacts 2026-11-28]", "Changed private notes. [owner 2026-11-28]"):
            later = swap(maya, "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n", "- 2026-12-25: %s\n" % entry)
            record = whom.parse(later)
            self.assertEqual(whom.changes(record, "org") + whom.changes(record, None), [])
            self.assertEqual(whom.value_date(record, "org"), "2026-11-28")
            self.assertTrue(any("after `as_of`" in p for p in whom.lint(later)), entry)
        file = swap(FILE, "## History\n", "## History\n- 2027-01-01: Set org to Future. [contacts 2026-11-28]\n")
        self.assertTrue(any("after `as_of`" in p for p in whom.lint(file, file=True)))

    def test_a_value_that_is_not_text_is_written_and_read_back_as_text(self):
        self.assertEqual(whom.parse(swap(read("maya-torres.whom.md"), "title: Founder\n",
                                         "title: Founder\nuid: 12345\n"))["meta"]["uid"], 12345)  # precondition
        line = whom.change_line("2026-12-01", "uid", "set", None, 12345, "contacts")
        self.assertEqual(line, "- 2026-12-01: Set uid to 12345. [contacts 2026-12-01]")
        self.assertEqual(self.read(line), {"key": "uid", "kind": "set", "old": None, "new": "12345"})
        self.assertEqual(self.read(whom.change_line("2026-12-01", "uid", "changed", 12345, True, "contacts")),
                         {"key": "uid", "kind": "changed", "old": "12345", "new": "True"})
        self.assertEqual(self.read(whom.change_line("2026-12-01", "phones", "removed", 5550142, None, "contacts"))["old"],
                         "5550142")
        with self.assertRaises(whom.WhomError):
            whom.change_line("2026-12-01", "title", "set", None, None, "contacts")  # no value to write

    def test_value_date_falls_back_to_since_and_then_to_as_of(self):
        maya = read("maya-torres.whom.md")
        self.assertEqual(whom.value_date(whom.parse(maya), "title"), "2026-11-28")
        since = swap(maya, "as_of: 2026-11-28\n", "as_of: 2026-11-28\nsince: 2025-03-02\n")
        self.assertEqual(whom.value_date(whom.parse(since), "title"), "2025-03-02")

    def test_the_json_view_reports_a_change_entry_as_a_change(self):
        text = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                    "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n"
                    "- 2026-11-27: Changed title from Founder to CEO. [contacts 2026-11-27]\n")
        history = whom.to_json(text)["history"]
        self.assertEqual(history[-1]["change"], {"key": "title", "kind": "changed", "old": "Founder", "new": "CEO"})
        self.assertEqual(history[-1]["text"], "Changed title from Founder to CEO.")
        self.assertEqual([i for i in history[:-1] if "change" in i], [])

    def test_a_private_change_entry_is_checked_in_a_record_too(self):
        text = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                    "- 2026-11-27: Changed private notes about the round. [owner 2026-11-27]\n")
        self.assertTrue(any("private notes" in p for p in whom.lint(text)))
        under = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                     "- 2026-11-27: Changed private notes. [owner 2026-11-27]\n  - She is under pressure.\n")
        self.assertTrue(any("private notes" in p for p in whom.lint(under)))
        two = swap(read("maya-torres.whom.md"), "- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]\n",
                   "- 2026-11-27: Changed private notes. [owner 2026-11-27] [notes-app 2026-11-27]\n")
        self.assertEqual(whom.lint(two), [])  # one-word source labels, however many, hold no notes


if __name__ == "__main__":
    unittest.main()
