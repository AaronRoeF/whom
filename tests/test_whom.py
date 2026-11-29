"""Tests for the reference reader. Run: python3 -m unittest discover -s tests"""
import glob
import os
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


FULL = read("dana-okafor.whom.md")


class Examples(unittest.TestCase):
    def test_every_example_conforms(self):
        paths = glob.glob(os.path.join(ROOT, "examples", "*.whom.md"))
        self.assertGreaterEqual(len(paths), 7)
        for path in paths:
            self.assertEqual(whom.lint(slurp(path)), [], path)

    def test_examples_use_only_made_up_addresses(self):
        for path in glob.glob(os.path.join(ROOT, "examples", "*")):
            text = slurp(path)
            for address in __import__("re").findall(r"[\w.+-]+@([\w.-]+)", text):
                self.assertTrue(address.endswith(".example"), "%s: %s" % (path, address))


class JsonView(unittest.TestCase):
    def setUp(self):
        self.view = whom.to_json(FULL)

    def test_subject_and_header(self):
        self.assertEqual(self.view["subject"]["name"], "Dana Okafor")
        self.assertEqual(self.view["subject"]["emails"], ["dana@acme-robotics.example", "dana.okafor@mail.example"])
        self.assertEqual(self.view["subject"]["phones"], ["+1 555 0100"])
        self.assertEqual((self.view["holder"], self.view["known"], self.view["identity"]), ("Riley Chen", True, "confirmed"))

    def test_every_claim_keeps_its_source(self):
        for section in ("who", "history"):
            for claim in self.view[section]:
                self.assertTrue(claim["sources"], claim)
        both = self.view["history"][2]["sources"]
        self.assertEqual([s["label"] for s in both], ["mail", "calendar"])

    def test_commitments_run_in_both_directions_and_point_at_their_decision(self):
        owed = {o["id"]: o for o in self.view["owed"]}
        self.assertEqual((owed["O1"]["owes"], owed["O1"]["status"], owed["O1"]["due"], owed["O1"]["from"]), ("me", "open", "2026-11-30", "T2"))
        self.assertEqual((owed["O2"]["owes"], owed["O2"]["status"], owed["O2"]["due"]), ("them", "open", None))
        self.assertEqual(owed["O3"]["status"], "done")

    def test_a_tally_carries_both_sides_the_reason_and_what_it_replaced(self):
        tallies = {t["id"]: t for t in self.view["mutual"]}
        gold = tallies["T2"]
        self.assertEqual(gold["status"], "attested")
        self.assertEqual(gold["mine"]["quote"], "Confirming gold at 40k for 2027.")
        self.assertEqual(gold["theirs"]["quote"], "Agreed. Gold it is.")
        self.assertEqual(gold["theirs"]["sources"], [{"label": "mail", "date": "2026-11-17"}])
        self.assertEqual(gold["instead_of"], ["staying at silver", "waiting for Acme's January board meeting"])
        self.assertEqual(gold["produced"], ["O1", "O2"])
        self.assertEqual((gold["supersedes"], tallies["T1"]["superseded_by"]), ("T1", "T2"))
        self.assertEqual(tallies["T3"]["status"], "proposed")
        self.assertIsNone(tallies["T3"]["theirs"])

    def test_next_separates_what_is_scheduled_from_what_is_suggested(self):
        scheduled, suggested = self.view["next"]
        self.assertEqual((scheduled["date"], scheduled["time"], scheduled["suggested"]), ("2026-12-03", "10:00", False))
        self.assertTrue(suggested["suggested"])

    def test_unknown_and_ambiguous_are_answers(self):
        unknown = whom.to_json(read("unknown.whom.md"))
        self.assertEqual((unknown["known"], unknown["identity"], unknown["query"]), (False, "unknown", "lee@northwind.example"))
        self.assertNotIn("owed", unknown)
        ambiguous = whom.to_json(read("ambiguous.whom.md"))
        self.assertEqual(len(ambiguous["candidates"]), 2)
        self.assertIn("Dana Okoro <dana@okoro-design.example>", ambiguous["candidates"])


class Rules(unittest.TestCase):
    def problems(self, old, new):
        self.assertIn(old, FULL)
        return whom.lint(FULL.replace(old, new))

    def test_agreement_is_never_inferred_from_one_side(self):
        found = self.problems('  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
        self.assertTrue(any("needs evidence from both sides" in p for p in found), found)

    def test_a_claim_without_a_source_is_rejected(self):
        found = self.problems("Prefers short emails and decides on calls, not in threads. [notes 2026-03-04]", "Prefers short emails.")
        self.assertTrue(any("Who line 3" in p and "source" in p for p in found), found)

    def test_a_source_needs_a_date(self):
        found = self.problems("[crm 2026-11-20]", "[crm]")
        self.assertTrue(any("Who line 1" in p for p in found), found)

    def test_the_derived_tier_carries_none_of_their_words(self):
        found = self.problems("tier: quoted", "tier: derived")
        self.assertTrue(any("contains quoted text" in p for p in found), found)
        self.assertEqual(whom.lint(read("dana-okafor.derived.whom.md")), [])
        # Not only their words: the derived tier has no quoted text anywhere in the body.
        sneaky = read("dana-okafor.derived.whom.md").replace("Contract review call.", 'Call about "the thing".')
        self.assertTrue(any("contains quoted text" in p for p in whom.lint(sneaky)))

    def test_trimming_away_the_quotes_makes_the_record_derived(self):
        self.assertEqual(whom.parse(whom.trim(FULL, 5000))["meta"]["tier"], "quoted")
        self.assertEqual(whom.parse(whom.trim(FULL, 900))["meta"]["tier"], "derived")
        quoted_who = FULL.replace("Runs sponsorships for Acme Robotics;", 'Known as "Dee";')
        self.assertEqual(whom.parse(whom.trim(quoted_who, 900))["meta"]["tier"], "quoted")
        self.assertEqual(whom.lint(whom.trim(quoted_who, 900)), [])

    def test_a_superseded_tally_names_its_successor(self):
        found = self.problems("  - superseded by: T2\n", "")
        self.assertTrue(any("names its successor" in p for p in found), found)

    def test_commitment_status_and_shape(self):
        found = self.problems("(open, due 2026-11-30, from T2)", "(soon, from T2)")
        self.assertTrue(any("O1" in p and "open, done, dropped" in p for p in found), found)
        found = self.problems("- O2 They owe: Return the signed order form. (open, from T2) [mail 2026-11-17]", "- Dana will send the form. [mail 2026-11-17]")
        self.assertTrue(any("Owed line 2" in p for p in found), found)

    def test_references_must_resolve(self):
        found = self.problems("  - produced: O1, O2\n", "  - produced: O1, O9\n")
        self.assertTrue(any("O9" in p for p in found), found)

    def test_a_suggestion_is_labelled_as_one(self):
        found = self.problems("[suggested 2026-11-28]", "[calendar 2026-11-28]")
        self.assertTrue(any("suggestion" in p for p in found), found)

    def test_sections_are_fixed_and_ordered(self):
        self.assertTrue(any("unknown section" in p for p in self.problems("## History", "## Timeline")))
        swapped = FULL.replace("## Owed", "## X").replace("## Mutual", "## Owed").replace("## X", "## Mutual")
        self.assertTrue(any("in the order" in p for p in whom.lint(swapped)))

    def test_header_rules(self):
        self.assertTrue(any("`whom` must be" in p for p in self.problems("whom: 0.1", "whom: 9")))
        self.assertTrue(any("`holder` is required" in p for p in self.problems("holder: Riley Chen\n", "")))
        self.assertTrue(any("needs `name`" in p for p in self.problems("name: Dana Okafor\n", "")))
        unknown = read("unknown.whom.md")
        self.assertTrue(any("no sections" in p for p in whom.lint(unknown + "\n## Who\n- x [a 2026-01-01]\n")))
        ambiguous = read("ambiguous.whom.md").replace(', "Dana Okoro <dana@okoro-design.example>"', "")
        self.assertTrue(any("at least two" in p for p in whom.lint(ambiguous)))

    def test_not_a_record_at_all(self):
        self.assertEqual(len(whom.lint("# Just a note\n")), 1)


class Budget(unittest.TestCase):
    def test_every_budget_gives_a_conforming_record_that_fits(self):
        for budget in (5000, 2000, 1400, 900, 600, 400, 250):
            cut = whom.trim(FULL, budget)
            self.assertEqual(whom.lint(cut), [], budget)
            if whom.parse(cut)["sections"]:
                self.assertLessEqual(len(cut), budget)

    def test_a_generous_budget_changes_nothing_but_the_header(self):
        cut = whom.to_json(whom.trim(FULL, 5000))
        full = whom.to_json(FULL)
        for key in ("who", "history", "owed", "mutual", "next"):
            self.assertEqual(cut[key], full[key])

    def test_what_goes_first_and_what_stays_longest(self):
        mid = whom.to_json(whom.trim(FULL, 1400))
        self.assertIn("history", mid["omitted"])
        self.assertEqual([o["id"] for o in mid["owed"]], ["O1", "O2"])  # the finished one is gone
        self.assertNotIn("T1", [t["id"] for t in mid["mutual"]])  # so is the superseded decision
        small = whom.to_json(whom.trim(FULL, 600))
        self.assertEqual([o["id"] for o in small["owed"]], ["O1", "O2"])  # open commitments outlast everything
        self.assertEqual(small["mutual"], [])
        self.assertIn("mutual", small["omitted"])

    def test_left_out_is_distinguishable_from_nothing_there(self):
        cut = whom.parse(whom.trim(FULL, 600))
        self.assertEqual(sorted(cut["meta"]["omitted"]), ["history", "mutual", "next", "who"])

    def test_the_floor_still_says_who_it_is_about(self):
        floor = whom.to_json(whom.trim(FULL, 10))
        self.assertEqual(floor["subject"], {"name": "Dana Okafor"})
        self.assertEqual(sorted(floor["omitted"]), ["history", "mutual", "next", "owed", "who"])


class Half(unittest.TestCase):
    def test_two_holders_who_wrote_the_same_thing_get_the_same_half(self):
        mine = whom.half("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-17")
        theirs = whom.half("  acme takes the GOLD sponsorship   for 2027 at $40,000", "2026-11-17")
        self.assertEqual(mine, theirs)
        self.assertNotEqual(mine, whom.half("Acme takes the gold sponsorship for 2027 at $45,000.", "2026-11-17"))
        self.assertNotEqual(mine, whom.half("Acme takes the gold sponsorship for 2027 at $40,000.", "2026-11-18"))

    def test_a_stated_half_must_be_the_real_one(self):
        good = FULL.replace("  - produced: O1, O2\n", "  - produced: O1, O2\n  - half: 58b7c20d01c4d190\n")
        self.assertEqual(whom.lint(good), [])
        self.assertTrue(any("half" in p for p in whom.lint(good.replace("58b7c20d01c4d190", "0000000000000000"))))


class TwoHalves(unittest.TestCase):
    """Dana's file about Riley and Riley's file about Dana, written separately."""

    def setUp(self):
        self.riley_on_dana = whom.to_json(FULL)
        self.dana_on_riley = whom.to_json(read("riley-chen.whom.md"))

    def test_the_same_decision_has_the_same_half_in_both_files(self):
        mine = {t["half"]: t for t in self.riley_on_dana["mutual"]}
        theirs = {t["half"]: t for t in self.dana_on_riley["mutual"]}
        shared = set(mine) & set(theirs)
        self.assertEqual(len(shared), 1)
        half = shared.pop()
        self.assertEqual(mine[half]["statement"], theirs[half]["statement"])
        # Each holder numbers their own tallies; the half is what matches, not the id.
        self.assertEqual((mine[half]["id"], theirs[half]["id"]), ("T2", "T1"))

    def test_each_side_holds_the_others_words_as_evidence(self):
        gold_r = [t for t in self.riley_on_dana["mutual"] if t["id"] == "T2"][0]
        gold_d = self.dana_on_riley["mutual"][0]
        self.assertEqual(gold_r["mine"]["quote"], gold_d["theirs"]["quote"])
        self.assertEqual(gold_r["theirs"]["quote"], gold_d["mine"]["quote"])

    def test_commitments_mirror(self):
        owes = lambda view: sorted((o["owes"], o["text"]) for o in view["owed"] if o["status"] == "open")
        flipped = sorted(("them" if who == "me" else "me", text) for who, text in owes(self.dana_on_riley))
        self.assertEqual(owes(self.riley_on_dana), flipped)

    def test_the_rest_is_private_to_each(self):
        self.assertNotEqual(self.riley_on_dana["who"], self.dana_on_riley["who"])
        self.assertNotEqual(self.riley_on_dana["mutual"][1]["why"], self.dana_on_riley["mutual"][0]["why"])


class Unconfirmed(unittest.TestCase):
    def setUp(self):
        self.text = read("new-contact.whom.md")

    def test_a_program_found_it_and_the_holder_has_not_confirmed(self):
        view = whom.to_json(self.text)
        self.assertEqual([o["confirmed"] for o in view["owed"]], [False, False])
        self.assertEqual(view["identity"], "probable")
        self.assertEqual(view["who"], [])
        self.assertTrue(all(o["confirmed"] for o in whom.to_json(FULL)["owed"]))

    def test_unconfirmed_commitments_are_trimmed_before_confirmed_ones(self):
        mixed = FULL.replace("(open, from T2) [mail 2026-11-17]", "(open, unconfirmed, from T2) [mail 2026-11-17]")
        self.assertEqual(whom.lint(mixed), [])
        for budget in range(900, 300, -20):
            ids = [o["id"] for o in whom.to_json(whom.trim(mixed, budget)).get("owed", [])]
            self.assertIn(ids, (["O1", "O2"], ["O1"], []), budget)
        self.assertEqual([o["id"] for o in whom.to_json(whom.trim(mixed, 560))["owed"]], ["O1"])


class Keeping(unittest.TestCase):
    """A refresh renews what a program derived and leaves what the holder wrote."""

    FRESH = """---
whom: 0.1
holder: Riley Chen
as_of: 2026-12-05
known: true
identity: confirmed
tier: derived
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

## Owed
- O1 They owe: Send the revised contract. (open, unconfirmed) [mail 2026-12-04]
- O2 I owe: send the sponsor deck and the gold-tier terms. (open, unconfirmed) [mail 2026-11-16]

## Next
- 2026-12-10 15:00: Follow-up call. [calendar 2026-12-05]
"""

    def setUp(self):
        self.merged_text = whom.merge(FULL, self.FRESH)
        self.merged = whom.to_json(self.merged_text)
        self.kept = whom.to_json(FULL)

    def test_the_result_conforms(self):
        self.assertEqual(whom.lint(self.merged_text), [])

    def test_facts_are_renewed(self):
        self.assertEqual(self.merged["as_of"], "2026-12-05")
        self.assertEqual(self.merged["subject"]["title"], "VP Partnerships")
        self.assertEqual(len(self.merged["subject"]["emails"]), 2)
        self.assertEqual([h["text"] for h in self.merged["history"]], ["Last contact 2026-12-03, a call."])
        self.assertEqual(self.merged["next"][0]["date"], "2026-12-10")

    def test_what_the_holder_wrote_is_untouched(self):
        self.assertEqual(self.merged["who"], self.kept["who"])
        self.assertEqual(self.merged["mutual"], self.kept["mutual"])
        confirmed = [o for o in self.merged["owed"] if o["confirmed"]]
        self.assertEqual(confirmed, self.kept["owed"])

    def test_new_finds_are_added_unconfirmed_without_reusing_an_id(self):
        found = [o for o in self.merged["owed"] if not o["confirmed"]]
        self.assertEqual([(o["id"], o["text"]) for o in found], [("O4", "Send the revised contract.")])

    def test_something_the_holder_already_has_is_not_found_again(self):
        texts = [o["text"].lower() for o in self.merged["owed"]]
        self.assertEqual(texts.count("send the sponsor deck and the gold-tier terms."), 1)

    def test_a_program_cannot_confirm_on_the_holders_behalf(self):
        pushy = self.FRESH.replace("(open, unconfirmed) [mail 2026-12-04]", "(open) [mail 2026-12-04]")
        merged = whom.to_json(whom.merge(FULL, pushy))
        self.assertNotIn("Send the revised contract.", [o["text"] for o in merged["owed"]])

    def test_a_program_may_propose_a_decision_but_never_attest_one(self):
        fresh = self.FRESH.replace("## Next", """## Mutual
- T1 proposed 2026-12-04: Dana speaks on the opening panel.
  - theirs: [mail 2026-12-04]
- T2 attested 2026-12-04: Acme adds a booth for $5,000.
  - mine: [mail 2026-12-04]
  - theirs: [mail 2026-12-04]
- T3 proposed 2026-11-20: Dana joins the summit programme committee.
  - mine: [meeting-notes 2026-11-20]

## Next""").replace("(open, unconfirmed) [mail 2026-12-04]", "(open, unconfirmed, from T1) [mail 2026-12-04]")
        text = whom.merge(FULL, fresh)
        self.assertEqual(whom.lint(text), [])
        merged = whom.to_json(text)
        self.assertEqual(merged["mutual"][:3], self.kept["mutual"])  # T1-T3 are the holder's, unchanged
        added = merged["mutual"][3:]
        self.assertEqual([(t["id"], t["status"], t["statement"]) for t in added],
                         [("T4", "proposed", "Dana speaks on the opening panel.")])  # not the attested one, not the duplicate
        found = [o for o in merged["owed"] if not o["confirmed"]][0]
        self.assertEqual(found["from"], "T4")  # follows the tally to its new name

    def test_if_the_producer_no_longer_knows_them_the_kept_record_stands(self):
        self.assertEqual(whom.merge(FULL, read("unknown.whom.md")), FULL)

    def test_quotes_kept_from_the_holder_keep_the_tier_honest(self):
        self.assertEqual(self.merged["tier"], "quoted")


if __name__ == "__main__":
    unittest.main()
