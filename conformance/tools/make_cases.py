"""Build the input files of every conformance case. Standard library only.

    python3 conformance/tools/make_cases.py          # write the inputs under conformance/cases/
    python3 conformance/tools/make_cases.py --check  # exit 1 if a committed input differs from what is built
    python3 conformance/tools/make_cases.py --list   # one line per case: its name and what it pins

A case's inputs are `input.whom.md`, and for a merge `fresh.whom.md` and
perhaps `last_seen.json`. They are built from the files in `examples/` and
from the fixtures of the tests (`tests/fixtures.py`,
`tests/test_requirements.py`), so the kit and the tests are about the same
documents. Every person is invented and every address ends in `.example`.

This script writes inputs only. The expected outputs come from the reference
reader: run `python3 conformance/run.py --reader "python3 whom.py" --write`
after it, and read what changed (see ../README.md).

Each case states what it pins, and most assert it against the reference
reader as they are built, so a case that stops showing what it is for fails
here and not silently.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CASES = os.path.join(ROOT, "conformance", "cases")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import whom  # noqa: E402
from fixtures import BOARD, maya_file, maya_fresh, swap  # noqa: E402
from test_requirements import AMBIGUOUS, BASE, FILE, FRESH, FULL, UNKNOWN  # noqa: E402

INPUTS = ("input.whom.md", "fresh.whom.md", "last_seen.json")

# A record with text outside ASCII in every place the format reads: accented letters, Chinese, Japanese and Korean
# characters, and emoji, which are outside the first plane of Unicode. Served, it is 885 code points, so
# `max_chars: 900` makes it exactly 900. Every person in it is invented.
WIDE = """---
whom: 0.2
owner: Renée Çelik
as_of: 2026-11-28
identity: confirmed
quotes: yes
name: 山田 花子
emails: [hanako@yamada-kobo.example (work)]
handles: ["@花子🌸 (line)"]
org: 山田工房
title: Directrice générale
---

# 山田 花子

## Who
- Role: Leads 山田工房, a paper studio in Kyōto. [crm 2026-11-20]
- Goes by: 花子さん; friends say Hana 🌸. [notes 2025-06-01]
- Family: Partner 김민준; a daughter, Zoë. [texts 2023-04-02]

## History
- Next: Send the washi samples 📦 to Zürich. [mail 2026-11-25]
- 2026-11-20 10:00: Call about the Noël order; she said “très bien”. [メール 2026-11-21]
- 2026-11-18: Changed title from Gérante to Directrice générale. [名刺 2026-11-18]

## Open
- O1 I will: Send the café invoice in ¥. [mail 2026-11-16]

## Mutual
- M1 2026-11-17: 500 sheets of 和紙 at €4 each, before Noël.
  - mine: "500 sheets at €4." [mail 2026-11-16]
  - theirs: 「はい、500枚で。」 "Oui, d'accord 👍" [メール 2026-11-17]
"""


def example(name):
    with open(os.path.join(ROOT, "examples", name), encoding="utf-8", newline="") as handle:
        return handle.read()


def version(text, number):
    """The text with its `whom:` line rewritten, whatever it says."""
    return re.sub(r"(?m)^whom: .*$", "whom: " + number, text, count=1)


def cut(text, *starts):
    """The text without the one line that begins with each of `starts`."""
    for start in starts:
        found = [line for line in text.splitlines(True) if line.startswith(start)]
        assert len(found) == 1, start
        text = swap(text, found[0], "")
    return text


def log(text):
    """The change entries of a document, as written."""
    return [line for line in text.splitlines() if re.match(r"- \d{4}-\d{2}-\d{2}: (Changed|Set|Added|Removed) ", line)]


def build():
    """{case name: (what it pins, {file name: text})} for every case."""
    cases = {}

    def case(name, why, text, fresh=None, last_seen=None):
        assert name not in cases, name
        files = {"input.whom.md": text}
        if fresh is not None:
            files["fresh.whom.md"] = fresh
        if last_seen is not None:
            files["last_seen.json"] = last_seen if isinstance(last_seen, str) else json.dumps(last_seen, indent=2) + "\n"
        cases[name] = (why, files)

    def merged(name):
        files = cases[name][1]
        seen = json.loads(files["last_seen.json"]) if "last_seen.json" in files else None
        return whom.merge(files["input.whom.md"], files["fresh.whom.md"], seen)

    def problems(name, file=False):
        return whom.lint(cases[name][1]["input.whom.md"], file=file)

    # ------------------------------------------------------------ the examples, byte for byte
    for name in sorted(os.listdir(os.path.join(ROOT, "examples"))):
        if name.endswith(".whom.md"):
            case("example-" + name[:-len(".whom.md")], "examples/%s, byte for byte" % name, example(name))
    maya, maya_0_1 = example("maya-torres.whom.md"), None
    assert "(mobile)" in maya and "\nwhom: 0.2\n" in maya
    maya_0_1 = swap(version(maya, "0.1"), " (mobile)", "")  # a 0.1 document holds no label
    assert whom.lint(maya_0_1) == []

    # ------------------------------------------------------------ R1 to R20: records, Open and Mutual, a refresh
    case("r01-claim-without-a-source", "lint reports a Who line with no source tag",
         swap(BASE, "summit. [crm 2026-11-20]", "summit."))
    assert len(problems("r01-claim-without-a-source")) == 1
    case("r02-quoted-text-under-quotes-no", "lint reports quoted text in a record that says `quotes: no`",
         swap(BASE, "quotes: yes", "quotes: no"))
    assert len(problems("r02-quoted-text-under-quotes-no")) == 1
    section = "\n## Who\n- Works at Northwind. [crm 2026-11-20]\n"
    case("r03-unknown-with-a-section", "lint reports a section in a record for an unknown person; serve and json still answer",
         UNKNOWN + section)
    case("r03-ambiguous-with-a-section", "lint reports a section in a record for an ambiguous query",
         AMBIGUOUS + section)
    assert len(problems("r03-unknown-with-a-section")) == len(problems("r03-ambiguous-with-a-section")) == 1
    case("r04-one-candidate", "lint reports an ambiguous record with fewer than two candidates",
         swap(AMBIGUOUS, ', "Dana Okoro <dana@okoro-design.example>"', ""))
    assert len(problems("r04-one-candidate")) == 1
    one_sided = swap(BASE, '  - theirs: "Agreed. Gold it is." [mail 2026-11-17]\n', "")
    case("r05-agreed-with-one-side", "lint reports an agreed Mutual entry with evidence from one person; json gives `theirs` as null",
         one_sided)
    assert len(problems("r05-agreed-with-one-side")) == 1
    case("r05-proposed-with-one-side", "the same entry as `proposed` is valid",
         swap(one_sided, "- M1 2026-11-17:", "- M1 proposed 2026-11-17:"))
    assert problems("r05-proposed-with-one-side") == []
    case("r06-r07-refresh-adds-only-what-a-program-may",
         "merge adds the unconfirmed Open line and the proposed Mutual entry of the fresh record; the Open line the record "
         "does not mark is written with the mark, and the agreed entry is not added; the fresh summary line replaces none "
         "(the file had no History)",
         BASE, FRESH)
    view = whom.to_json(merged("r06-r07-refresh-adds-only-what-a-program-may"))
    assert [(o["text"], o["confirmed"]) for o in view["open"]] == [
        ("Send the sponsor deck.", True), ("Send the revised contract.", False), ("Confirm the headcount.", False)]
    assert [m["status"] for m in view["mutual"]] == ["agreed", "proposed"]
    case("r08-superseded-without-a-successor", "lint reports a superseded Mutual entry with no `superseded by:`",
         swap(FULL, "  - superseded by: M2\n", ""))
    assert len(problems("r08-superseded-without-a-successor")) == 1
    case("r10-r18-refresh-of-a-file", "merge of the file example with a small fresh record: every line of the owner's, "
         "the private sections, the owner's keys and every log entry stay; the summary line is replaced",
         FILE, FRESH)
    case("r15-labels-on-who-and-history", "json reports any label on a Who or History line, defined or not",
         swap(BASE, "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n",
              "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n"
              "- Family: Two children. [notes 2025-06-01]\n"
              "- Favourite team: The local hockey side. [texts 2026-01-09]\n"
              "\n## History\n"
              "- Last contact 2026-11-20, a call. [calendar 2026-11-20]\n"
              "- Waiting on: Their legal review. [mail 2026-11-25]\n"))
    assert problems("r15-labels-on-who-and-history") == []
    marked = swap(BASE, "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n",
                  "- O1 I will: Send the sponsor deck. (done, due 2026-11-30, from M1) [mail 2026-11-16]\n"
                  "- O2 They will: Return the signed order form. (done) [mail 2026-11-17]\n"
                  "- O3 I will: Share the full attendee list. (dropped) [notes 2026-11-02]\n"
                  "- O4 They will: Send a draft press release. (dropped) [mail 2026-10-30]\n"
                  "- O5 I will: Book the venue walkthrough. [mail 2026-11-21]\n")
    case("r16-marked-open-lines-are-filed", "merge files each Open line marked done or dropped under History as "
         "Kept, They kept, Dropped or They dropped; json reports `state`, `due` and `from`; trim drops marked lines at step 3",
         marked, FRESH)
    assert len(re.findall(r"(?m)^- (They )?(kept|dropped): ", merged("r16-marked-open-lines-are-filed"), re.I)) == 4
    settled = swap(BASE, "\n## Open\n", "\n## History\n- They kept: confirm the  headcount. [mail 2026-11-27]\n\n## Open\n")
    case("r17-settled-promise-is-not-found-again", "merge does not add a fresh Open line whose text matches a "
         "`They kept:` line of the owner's, whatever its case and spacing", settled, FRESH)
    assert [o["text"] for o in whom.to_json(merged("r17-settled-promise-is-not-found-again"))["open"]] == [
        "Send the sponsor deck.", "Send the revised contract."]
    done = swap(BASE, "- M1 2026-11-17:", "- M1 done 2026-11-17:") + "  - done: Contract signed and paid. [mail 2026-11-27]\n"
    case("r19-done-with-a-source", "a done Mutual entry with a sourced `done:` line is valid; json gives its text and sources; "
         "trim drops done entries at step 5", done)
    case("r19-done-without-a-source", "lint reports a done Mutual entry whose `done:` line has no source",
         swap(done, "paid. [mail 2026-11-27]", "paid."))
    assert problems("r19-done-with-a-source") == [] and len(problems("r19-done-without-a-source")) == 1
    unconfirmed = swap(BASE, "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n",
                       "- Sponsor contact for the 2027 summit. [crm 2026-11-20]\n"
                       "- Role: Head of Partnerships. (unconfirmed) [mail 2026-11-27]\n"
                       "\n## History\n"
                       "- Last contact 2026-11-20, a call. [calendar 2026-11-20]\n"
                       "- Next: Send the deck before the 3 December call. (unconfirmed) [suggested 2026-11-28]\n"
                       "- 2026-11-20: Call. Dana raised the program committee. (unconfirmed) [calendar 2026-11-20]\n")
    unconfirmed = swap(unconfirmed, "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n",
                       "- O1 I will: Send the sponsor deck. [mail 2026-11-16]\n"
                       "- O2 They will: Return the signed order form. (unconfirmed) [mail 2026-11-17]\n")
    case("r20-unconfirmed-lines", "json reports `confirmed: false` for a line marked unconfirmed in Who, History and Open; "
         "a refresh replaces the program's unconfirmed lines", unconfirmed, FRESH)
    assert problems("r20-unconfirmed-lines") == []

    # ------------------------------------------------------------ R21 to R29: person keys, private notes, labels, the log
    ceo = "- 2026-11-01: Changed title from Founder to CEO. [contacts 2026-11-01]"

    def evidence(date, old, new, **header):
        return maya_fresh("- %s: Changed title from %s to %s. [contacts %s]" % (date, old, new, date), title=new, **header)
    case("r21-later-evidence-changes-a-key", "evidence dated after the key's newest change entry replaces the value "
         "and is logged with its own date and source", maya_file([ceo], title="CEO"), evidence("2026-12-01", "CEO", "Chair"))
    assert "\ntitle: Chair\n" in merged("r21-later-evidence-changes-a-key")
    case("r21-earlier-evidence-changes-nothing", "evidence dated before the key's newest change entry changes nothing",
         maya_file([ceo], title="CEO"), evidence("2026-10-01", "CEO", "Founder"))
    assert "\ntitle: CEO\n" in merged("r21-earlier-evidence-changes-nothing")
    case("r22-pinned-key", "a pinned key keeps its value; the fresh value is reported on a `Changed:` line marked unconfirmed",
         maya_file(pinned="[title]"), evidence("2026-12-01", "Founder", "CEO"))
    assert "- Changed: title may now be CEO. (unconfirmed) [refresh 2026-12-01]" in merged("r22-pinned-key")
    case("r22-pinned-list", "a pinned list gains nothing; the new item is reported as `may also include`",
         maya_file(pinned="[emails]"), maya_fresh(emails="[maya@fernlight.example, maya@new.example (work)]"))
    assert "- Changed: emails may also include maya@new.example (work). (unconfirmed) [refresh 2026-12-01]" in merged("r22-pinned-list")
    private = maya_file() + ("\n## Private\n- Worried the seed round will slip into next year. [call 2026-11-21]\n"
                             "- Dev is looking for work. Do not raise it. [texts 2026-11-10]\n")
    case("r23-private-notes", "a record made from a file with private notes says `private: yes`, and so does a trimmed one; "
         "a refresh leaves the Private section as written", private, maya_fresh())
    assert problems("r23-private-notes", file=True) == [] and "\nprivate: yes\n" in whom.serve(private)
    case("r24-labeled-addresses", "json gives the addresses without their labels and the labels apart",
         swap(maya_file(), "emails: [maya@fernlight.example]", "emails: [maya@fernlight.example (work), maya@home.example (home)]"))
    assert problems("r24-labeled-addresses") == []
    case("r25-private-change-entry", "the entry `Changed private notes.` is valid in a file and a record; json gives its kind as `private`",
         swap(FILE, "## History\n", "## History\n" + whom.private_change_line("2026-11-27", "owner") + "\n"))
    assert problems("r25-private-change-entry", file=True) == []
    leak = "- 2026-11-27: Changed private notes: under pressure to show results. [owner 2026-11-27]\n"
    case("r25-private-change-entry-with-text", "lint reports a private change entry that holds more than the sentence; "
         "serve, trim and json leave the entry out of the record", swap(FILE, "## History\n", "## History\n" + leak))
    assert problems("r25-private-change-entry-with-text", file=True) != []
    assert "under pressure" not in whom.serve(cases["r25-private-change-entry-with-text"][1]["input.whom.md"])
    case("r25-private-change-entry-with-a-long-label", "a source label of several words on a private change entry is reported, "
         "and the entry is left out of the record",
         swap(FILE, "## History\n", "## History\n- 2026-11-27: Changed private notes. [she is under pressure 2026-11-27]\n"))
    assert problems("r25-private-change-entry-with-a-long-label", file=True) != []
    case("r26-change-entry-keeps-the-old-value", "the entry a refresh writes gives the value the file held, "
         "not the old value the evidence states", maya_file(), evidence("2026-12-01", "Anything", "CEO"))
    assert "- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]" in merged("r26-change-entry-keeps-the-old-value")
    case("r27-undated-value-fills-a-blank", "a value with no dated evidence fills a key that has none and is logged as "
         "`Set`, source `refresh`", maya_file(title=None), maya_fresh(title="CEO"))
    assert "Set title to CEO. [refresh 2026-12-01]" in merged("r27-undated-value-fills-a-blank")
    case("r27-undated-value-does-not-replace", "a value with no dated evidence does not replace a value the file holds",
         maya_file(), maya_fresh(title="CEO"))
    assert "\ntitle: Founder\n" in merged("r27-undated-value-does-not-replace")
    case("r27-undated-item-is-added-to-a-list", "an undated item the list lacks is added at its end and logged as "
         "`Added`, source `refresh`; a dated one carries the date and source of its evidence",
         maya_file(), maya_fresh("- 2026-11-30: Added +1 555 0142 (work) to phones. [contacts 2026-11-30]",
                                 emails="[maya@fernlight.example, maya@home.example (home)]",
                                 phones='["+1 555 0187 (mobile)", "+1 555 0142 (work)"]'))
    assert log(merged("r27-undated-item-is-added-to-a-list")) == [
        "- 2026-12-01: Added maya@home.example (home) to emails. [refresh 2026-12-01]",
        "- 2026-11-30: Added +1 555 0142 (work) to phones. [contacts 2026-11-30]"]
    case("r28-missing-fresh-value", "a fresh record that lacks a key does not remove it",
         maya_file(), maya_fresh(drop=("phones", "org")))
    assert "\norg: Fernlight\n" in merged("r28-missing-fresh-value")
    case("r28-fresh-list-lacks-an-item", "a fresh list that lacks an item the file lists removes nothing and logs nothing",
         swap(maya_file(), "emails: [maya@fernlight.example]", "emails: [maya@fernlight.example, maya@home.example (home)]"),
         maya_fresh())
    assert log(merged("r28-fresh-list-lacks-an-item")) == []

    # A record cut so that --max-chars 900 is met by dropping one log entry.
    gone = ("- Relationship:", "- Company:", "- Topics:", "- Kept:", "- Next:", "- Last contact")
    change = "- 2026-11-25: Changed title from Founder to CEO. [contacts 2026-11-25]\n"
    call = "- 2026-11-21: Call about pricing for clinic chains. [calendar 2026-11-21]"

    def one_entry_less(text, entry):
        return swap(swap(whom.serve(text), entry, ""), "\n---\n", "\nmax_chars: 900\n---\n")
    first = cut(maya_file([change.rstrip("\n"), call], title="CEO"), *gone)
    assert whom.trim(first, 900) == one_entry_less(first, change), "only the change entry goes"
    case("r29-trim-drops-change-entries-first", "at 900 characters trim drops the one change entry, "
         "though the call below it is older, and nothing else", first)
    both = cut(maya_file(["- 2026-11-25: Changed title from CEO to Chair. [contacts 2026-11-25]", change.rstrip("\n"), call],
                         title="Chair"), *(gone + ("- We talk",)))
    assert whom.trim(both, 900) == one_entry_less(both, change), "only the lower change entry goes"
    case("r29-trim-drops-the-lower-of-two-changes-on-one-date", "of two change entries on one date, trim drops the lower first", both)
    early, late = "- 2026-11-21 16:00: Call about hiring a head of sales. [calendar 2026-11-21]\n", \
                  "- 2026-11-21 09:00: Call about pricing for clinic chains. [calendar 2026-11-21]\n"
    timed = cut(maya_file([early.rstrip("\n"), late.rstrip("\n")]), *gone)
    assert whom.trim(timed, 900) == one_entry_less(timed, late), "the lower entry goes, though its time is the earlier"
    timed_up = swap(swap(timed, early, "X"), late, early).replace("X", late)
    assert whom.trim(timed_up, 900) == one_entry_less(timed_up, early), "the lower entry goes, though its time is the later"
    case("time-does-not-order-a-trim", "of two interaction entries on one date trim drops the lower, though its time is the later: "
         "a clock time never orders the log", timed_up)

    # ------------------------------------------------------------ the plan's five review inputs
    case("focus-owner-deletes-a-key", "the owner cleared `title`; last_seen.json says the program last wrote Founder: "
         "merge logs `Removed`, source `owner`, and the fresh record's undated title does not refill it",
         maya_file(title=None), maya_fresh(), {"title": "Founder"})
    removed = merged("focus-owner-deletes-a-key")
    assert log(removed) == ["- 2026-12-01: Removed Founder from title. [owner 2026-12-01]"] and "\ntitle:" not in removed
    case("focus-owner-deletion-and-older-evidence", "evidence dated before the removal does not bring the key back",
         removed, evidence("2026-11-30", "Founder", "CEO"))
    assert merged("focus-owner-deletion-and-older-evidence") == removed
    case("focus-owner-deletion-and-newer-evidence", "evidence dated after the removal brings the key back, logged as `Set`",
         removed, evidence("2026-12-02", "Founder", "CEO", as_of="2026-12-02"))
    assert "\ntitle: CEO\n" in merged("focus-owner-deletion-and-newer-evidence")
    case("focus-evidence-on-the-day-of-the-newest-change", "evidence dated the same day as the key's newest change entry changes nothing",
         maya_file([ceo], title="CEO"), evidence("2026-11-01", "CEO", "COO"))
    assert "\ntitle: CEO\n" in merged("focus-evidence-on-the-day-of-the-newest-change")
    case("focus-two-changes-on-one-date", "of two change entries for one key on one date the higher is the newer: "
         "the file's Chair is what was last written, so merge logs no edit of the owner's",
         maya_file(["- 2026-11-27: Changed title from CEO to Chair. [contacts 2026-11-27]",
                    "- 2026-11-27: Changed title from Founder to CEO. [contacts 2026-11-27]"], title="Chair"), maya_fresh())
    assert len(log(merged("focus-two-changes-on-one-date"))) == 2
    case("focus-0.1-file-and-0.2-record", "a 0.1 file refreshed with a 0.2 record says 0.2, gains `since`, keeps every line of the owner's",
         maya_0_1, maya_fresh(phones='["+1 555 0187"]'))
    assert "\nwhom: 0.2\n" in merged("focus-0.1-file-and-0.2-record") and "\nsince: 2026-11-28\n" in merged("focus-0.1-file-and-0.2-record")
    parens = swap(maya_file(), "emails: [maya@fernlight.example]",
                  "emails: [maya(at)fernlight.example, ops (west) team@fernlight.example, maya@home.example (home)]")
    parens = swap(parens, 'phones: ["+1 555 0187 (mobile)"]', 'phones: ["+1 555 0187 (iPhone)", "+1 555 0142 (mobile)"]')
    case("focus-parentheses-that-are-not-a-label", "only a trailing ` (word)` in lowercase is a label; "
         "`(at)`, `(west)` and `(iPhone)` are part of the value", parens)
    assert whom.to_json(parens)["person"]["labels"] == {"emails": {"maya@home.example": "home"}, "phones": {"+1 555 0142": "mobile"}}

    # ------------------------------------------------------------ a refresh, beyond one key
    later = swap(FULL, "as_of: 2026-11-28", "as_of: 2026-12-05")
    case("merge-a-full-fresh-record", "merge of the file example with a fresh record that holds everything: summary lines and "
         "scheduled entries are replaced, log entries the file lacks are added newest first, the 2026-12-03 entry is now in the log, "
         "Who is the owner's, the program's unconfirmed lines are replaced, proposed entries are added once; `phones`, which the "
         "file lacked, is written with the person keys and not after the owner's own keys; the pinned `title` is left alone", FILE, later)
    front = merged("merge-a-full-fresh-record").split("\n---\n")[0]
    assert "\nemails: [dana@acme-robotics.example, dana.okafor@mail.example]\nphones: [\"+1 555 0100\"]\norg: " in front, front
    assert front.endswith("\nrelationship: customer\nmet: 2024-10-12\ntags: [sponsor, summit-2027]"), front
    assert whom.lint(merged("merge-a-full-fresh-record"), file=True) == []
    assert whom.merge(merged("merge-a-full-fresh-record"), later) == merged("merge-a-full-fresh-record")
    edited = swap(maya_file([ceo], title="Chair"), "emails: [maya@fernlight.example]", "emails: [maya@fernlight.example, m@home.example]")
    case("merge-owner-edits-are-logged", "the owner typed over `title` and edited `emails`: merge logs `Changed`, `Added` and `Removed` "
         "with the source `owner` (the title from the log, the list from last_seen.json); older evidence then changes nothing",
         edited, evidence("2026-11-30", "CEO", "COO"), {"emails": ["maya@fernlight.example", "maya@old.example"]})
    assert sorted(log(merged("merge-owner-edits-are-logged"))) == [
        "- 2026-11-01: Changed title from Founder to CEO. [contacts 2026-11-01]",
        "- 2026-12-01: Added m@home.example to emails. [owner 2026-12-01]",
        "- 2026-12-01: Changed title from CEO to Chair. [owner 2026-12-01]",
        "- 2026-12-01: Removed maya@old.example from emails. [owner 2026-12-01]"]
    case("merge-unknown-fresh-record", "a fresh record that no longer recognizes the person leaves the file as it is, byte for byte",
         FILE, swap(UNKNOWN, "as_of: 2026-11-28", "as_of: 2026-12-05"))
    assert merged("merge-unknown-fresh-record") == FILE
    case("merge-fresh-record-older-than-the-file", "a fresh record dated before the file's `as_of` leaves the file as it is",
         maya_file(), evidence("2026-11-20", "Founder", "CEO", as_of="2026-11-20"))
    assert merged("merge-fresh-record-older-than-the-file") == maya_file()
    case("merge-last-seen-is-not-an-object", "merge exits 2 and prints nothing when last_seen.json does not hold a JSON object",
         maya_file(), maya_fresh(), '["title"]\n')
    times = maya_file(["- 2026-11-27: Changed title from COO to Chair. [contacts 2026-11-27]",
                       "- 2026-11-27 09:00: Changed title from CEO to COO. [contacts 2026-11-27]",
                       "- 2026-11-27 14:00: Changed title from Founder to CEO. [contacts 2026-11-27]"], title="Chair")
    case("time-does-not-order-changes", "three change entries on one date, two with times: the highest is the newest whatever the times say, "
         "so the file's Chair is what was last written and merge logs no edit; json gives each entry's `time`", times, maya_fresh())
    assert len(log(merged("time-does-not-order-changes"))) == 1  # the entry with no time; the two timed ones are not matched by log()
    beside = maya_file(["- 2026-12-01 15:30: Call about the board deck. [calendar 2026-12-01]"])
    case("merge-writes-no-time", "the change entry merge writes goes above the timed entry of its date and carries no time, "
         "the evidence's included", beside, maya_fresh("- 2026-12-01 09:15: Changed title from Founder to CEO. [contacts 2026-12-01]", title="CEO"))
    lines = merged("merge-writes-no-time").splitlines()
    at = lines.index("- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]")
    assert lines[at + 1] == "- 2026-12-01 15:30: Call about the board deck. [calendar 2026-12-01]"

    # ------------------------------------------------------------ reading and writing
    kinds = maya_file(["- 2026-11-27: Changed title from `Assistant to the Founder` to Founder. [contacts 2026-11-27]",
                       "- 2026-11-26: Changed title from Founder to Head of Sales to Clinics. (unconfirmed) [mail 2026-11-26]",
                       "- 2026-11-25: Set org to Fernlight. [contacts 2026-11-25]",
                       "- 2026-11-24: Added +1 555 0187 (mobile) to phones. [contacts 2026-11-24]",
                       "- 2026-11-23: Removed maya@old.example from emails. [owner 2026-11-23]",
                       "- 2026-11-22: Changed private notes. [owner 2026-11-22]",
                       "- 2026-11-21: Changed plan from monthly to yearly. [mail 2026-11-21]"])
    case("json-every-kind-of-change-entry", "json gives `change` for each of the five sentences, with `old` and `new` as SPEC 12 says: "
         "an old value between backticks, an unconfirmed entry, and a dated entry about a word that is not a person key (no `change`)", kinds)
    found = [h["change"]["kind"] for h in whom.to_json(kinds)["history"] if "change" in h]
    assert found == ["changed", "changed", "set", "added", "removed", "private"], found
    quoting = maya_file(uid="007", handles="[@maya, 'maya.t, clinic forum']")
    quoting = swap(quoting, 'phones: ["+1 555 0187 (mobile)"]', "phones: [+1 555 0187 (mobile), '+1 555 0142']")
    quoting = swap(quoting, "org: Fernlight", "org: 'Fernlight'")
    quoting = swap(quoting, "title: Founder", 'title: "Founder: product, sales"')
    case("quoting-is-written-one-way", "a consumer accepts a value quoted or not, with either mark; serve and trim write it by the one "
         "rule of SPEC section 3 (`+` and `@` items, a string with a colon or a comma, digits-only text); a refresh leaves the owner's lines as typed",
         quoting, maya_fresh(phones='["+1 555 0187 (mobile)"]'))
    served = whom.serve(quoting)
    assert whom.lint(quoting) == [] and whom.to_json(quoting)["person"]["uid"] == "007"
    for line in ('phones: ["+1 555 0187 (mobile)", "+1 555 0142"]', 'handles: ["@maya", "maya.t, clinic forum"]', "org: Fernlight",
                 'title: "Founder: product, sales"', 'uid: "007"'):
        assert "\n" + line + "\n" in served, line
    for line in ("phones: [+1 555 0187 (mobile), '+1 555 0142']", "org: 'Fernlight'"):
        assert "\n" + line + "\n" in merged("quoting-is-written-one-way"), line
    marks = swap(maya_file(handles="['maya, clinic forum', \"it's maya\", 'tis-maya]"), "emails: [maya@fernlight.example]",
                 "emails: [m.o'hara@fernlight.example, maya@fernlight.example]")
    case("quoting-an-apostrophe-is-text", "a quotation mark opens a quoted item only at the start of an item: an address with an "
         "apostrophe is one item and the next is another; a quoted item may hold a comma or the other mark; "
         "an item that begins with a mark is written between quotes", marks)
    person = whom.to_json(marks)["person"]
    assert whom.lint(marks) == [] and person["emails"] == ["m.o'hara@fernlight.example", "maya@fernlight.example"]
    assert person["handles"] == ["maya, clinic forum", "it's maya", "'tis-maya"], person["handles"]
    assert """\nhandles: ["maya, clinic forum", it's maya, "'tis-maya"]\n""" in whom.serve(marks)
    case("reading-byte-order-mark-and-crlf", "a byte-order mark, blank lines before the front matter and CRLF line endings are read; "
         "serve writes LF and no mark", "﻿\n\n" + maya.replace("\n", "\r\n"))
    assert whom.serve(cases["reading-byte-order-mark-and-crlf"][1]["input.whom.md"]) == whom.serve(maya)
    assert BOARD in maya

    # ------------------------------------------------------------ the final review of 0.2
    note = "- Under pressure to close the seed round. [call 2026-11-20]\n"
    slips = [" ## Private", "### Private", "# Private", "##Private", "##\tPrivate", "Private\n-------", "Private\n=======",
             "    ## Private"]
    hidden = maya_file() + "".join("\n%s\n%s" % (heading, swap(note, "seed round", "seed round, %d" % n))
                                   for n, heading in enumerate(slips, 1))
    case("heading-that-is-not-exactly-private", "notes under a heading that is nearly `## Private` (indented, one or three `#`, "
         "no space, a tab, underlined) are in no record: each such heading starts a section of the owner's. The record says "
         "`private: yes`, lint --file reports each heading, and a refresh leaves every one of them as written", hidden, maya_fresh())
    for made in (whom.serve(hidden), json.dumps(whom.to_json(hidden)), whom.trim(hidden, 400)):
        assert "Under pressure" not in made
    assert "\nprivate: yes\n" in whom.serve(hidden) and len(problems("heading-that-is-not-exactly-private", file=True)) == len(slips)
    assert merged("heading-that-is-not-exactly-private").endswith(hidden[len(maya_file()):])
    for name, heading in (("lower-case", "## private"), ("capitals", "## PRIVATE"), ("closed-with-hashes", "## Private ##")):
        case("heading-private-in-" + name if name != "closed-with-hashes" else "heading-private-" + name,
             "`%s` is the Private section: its notes are withheld and the record says `private: yes`" % heading,
             maya_file() + "\n" + heading + "\n" + note)
        assert "\nprivate: yes\n" in whom.serve(cases[list(cases)[-1]][1]["input.whom.md"])
        assert whom.lint(cases[list(cases)[-1]][1]["input.whom.md"], file=True) == []
    case("heading-second-title-line", "a `# ` line after the title is not a second title: it starts a section of the owner's, "
         "and since its name is not Private the record does not say `private: yes`", maya_file() + "\n# Notes to self\n" + note)
    served = whom.serve(cases["heading-second-title-line"][1]["input.whom.md"])
    assert "Under pressure" not in served and "private:" not in served and "# Maya Torres\n" in served
    own = maya_file() + "\n## Working rules\n### Notes\n- Reply within a day.\n\nLater\n-----\n- Ask about the board.\n"
    case("heading-of-the-owners-inside-their-own-section", "a `###` heading or an underlined line inside a section of the owner's "
         "is the owner's: lint --file reports nothing, and no record holds what is under it", own)
    assert problems("heading-of-the-owners-inside-their-own-section", file=True) == [] and "Reply within" not in whom.serve(own)
    ended = swap(maya_file(), "\n## History\n", "\n### Notes\n- Likes hiking. [call 2026-11-20]\n\n## History\n")
    case("heading-inside-a-served-section", "a `###` heading inside Who ends that section: what follows is not served, and "
         "lint --file reports the heading", ended)
    assert len(problems("heading-inside-a-served-section", file=True)) == 1 and "Likes hiking" not in whom.serve(ended)
    named = maya_file() + "\n## Working rules\n- Reply within a day.\n### Private\n" + note + "# History\n" + note + "## who\n" + note
    case("heading-that-names-a-section-inexactly", "a heading that names Private or one of the four sections and is not written "
         "exactly (`### Private`, `# History`, `## who`) is reported wherever it is, here inside a section of the owner's", named)
    assert len(problems("heading-that-names-a-section-inexactly", file=True)) == 3
    stand_in = maya_file() + "\n**Private**\n" + swap(note, "- ", "")
    case("lint-private-as-emphasis", "`**Private**` is not a heading: lint --file reports the line, because what follows it is "
         "still read as part of the section above", stand_in)
    assert len(problems("lint-private-as-emphasis", file=True)) == 1
    loose = ("- Changed private notes: under pressure to show results. [owner 2026-11-27]\n"
             "- 2026-11-27:\tChanged private notes: her manager is leaving. [owner 2026-11-27]\n")
    case("r25-private-change-entry-undated-or-after-a-tab", "a History line that begins `Changed private notes` is a private change "
         "entry with a date or without, and with a tab after the date's colon: lint reports each that holds more than the sentence, "
         "and no record holds it", swap(FILE, "## History\n", "## History\n" + loose))
    assert len(problems("r25-private-change-entry-undated-or-after-a-tab", file=True)) == 2
    for made in (whom.serve(cases["r25-private-change-entry-undated-or-after-a-tab"][1]["input.whom.md"]),):
        assert "under pressure" not in made and "her manager" not in made
    spaced = "- 2026-11-27:  Changed private notes: under pressure to show results. [owner 2026-11-27]\n"
    case("r25-private-change-entry-after-two-spaces", "white space before the words does not hide a private change entry that "
         "holds more than the sentence: lint reports it and no record holds it", swap(FILE, "## History\n", "## History\n" + spaced))
    assert problems("r25-private-change-entry-after-two-spaces", file=True) != []
    assert "under pressure" not in whom.serve(cases["r25-private-change-entry-after-two-spaces"][1]["input.whom.md"])
    collide = maya_file(emails="[maya@fernlight.example (work), maya@home.example]", handles="[maya@fernlight.example (signal)]")
    case("json-labels-for-each-list", "`person.labels` holds one map for each list that has a label, so one address may be an "
         "email with one label and a handle with another", collide)
    assert whom.to_json(collide)["person"]["labels"] == {"emails": {"maya@fernlight.example": "work"},
                                                         "phones": {"+1 555 0187": "mobile"},
                                                         "handles": {"maya@fernlight.example": "signal"}}
    case("merge-values-compare-by-case-and-white-space", "two values are the same when they differ only in letter case, in runs of "
         "white space or in a label: `MAYA@Fernlight.example` and `+1  555 0187 (work)` add nothing. Nothing else is normalized: "
         "`+15550187` and `+1 (555) 0187` are other numbers and are added", maya_file(),
         maya_fresh(emails="[MAYA@Fernlight.example]", phones='["+1  555 0187 (work)", "+15550187", "+1 (555) 0187"]'))
    assert '\nphones: ["+1 555 0187 (mobile)", "+15550187", "+1 (555) 0187"]\n' in merged("merge-values-compare-by-case-and-white-space")
    assert "\nemails: [maya@fernlight.example]\n" in merged("merge-values-compare-by-case-and-white-space")

    def refused(name):
        try:
            merged(name)
        except whom.WhomError:
            return True
        return False
    case("merge-refuses-another-owner", "merge prints nothing and exits 1 when the fresh record's `owner` is not the file's",
         maya_file(), maya_fresh(owner="Someone Else"))
    case("merge-refuses-another-uid", "merge prints nothing and exits 1 when the file and the fresh record both give a `uid` "
         "and the two differ", maya_file(uid="maya-01"), maya_fresh(uid="maya-02"))
    case("merge-refuses-a-pin-that-is-not-a-person-key", "`pinned: title, org` without brackets is one item and names no person key: "
         "lint reports it, and merge prints nothing and exits 1 so that the key the owner meant to pin is not changed",
         swap(maya_file(), "\ntitle: Founder\n", "\ntitle: Founder\npinned: title, org\n"), evidence("2026-12-01", "Founder", "CEO"))
    case("merge-refuses-pinned-in-capitals", "the key written `Pinned:` pins nothing: lint reports it, and merge prints nothing "
         "and exits 1", swap(maya_file(), "\ntitle: Founder\n", "\ntitle: Founder\nPinned: [title]\n"),
         evidence("2026-12-01", "Founder", "CEO"))
    assert refused("merge-refuses-pinned-in-capitals") and len(problems("merge-refuses-pinned-in-capitals", file=True)) == 1
    assert refused("merge-refuses-another-owner") and refused("merge-refuses-another-uid")
    assert refused("merge-refuses-a-pin-that-is-not-a-person-key")
    case("merge-pin-in-capitals", "`pinned: [Title]` pins `title` at a refresh, whatever its capitals, and lint accepts it",
         swap(maya_file(), "\ntitle: Founder\n", "\ntitle: Founder\npinned: [Title]\n"), evidence("2026-12-01", "Founder", "CEO"))
    assert "- Changed: title may now be CEO. (unconfirmed) [refresh 2026-12-01]" in merged("merge-pin-in-capitals")
    assert problems("merge-pin-in-capitals", file=True) == []
    under = maya_file() + "\n## Private\n\n### Family\n" + note + "\n## Ideas\n- Ask her to speak.\n"
    case("heading-sub-heading-under-private", "private notes under a sub-heading of `## Private` are still private notes: the record "
         "says `private: yes`, and no record holds them", under)
    assert "\nprivate: yes\n" in whom.serve(under) and "Under pressure" not in whom.serve(under)
    assert problems("heading-sub-heading-under-private", file=True) == []
    worded = maya_file() + "\n## Private notes\n" + note
    case("heading-private-with-more-words", "`## Private notes` names Private: the record says `private: yes`", worded)
    assert "\nprivate: yes\n" in whom.serve(worded)
    case("merge-probable-record-adds-no-undated-item", "a fresh record whose identity is `probable` adds no list item without "
         "dated evidence: the phone with an `Added` entry is added, the email without one is not",
         maya_file(), maya_fresh("- 2026-11-30: Added +1 555 0142 (work) to phones. [contacts 2026-11-30]", identity="probable",
                                 emails="[maya@fernlight.example, other.maya@elsewhere.example]",
                                 phones='["+1 555 0187 (mobile)", "+1 555 0142 (work)"]'))
    assert log(merged("merge-probable-record-adds-no-undated-item")) == [
        "- 2026-11-30: Added +1 555 0142 (work) to phones. [contacts 2026-11-30]"]
    cut_once = whom.trim(FILE, 900)
    case("trim-a-cut-record-again", "a record already cut to 900 characters, cut to 900 again, is the same bytes: `private` has one "
         "place in the front matter, the line after `quotes`", cut_once)
    assert whom.trim(cut_once, 900) == cut_once and "\nquotes: no\nprivate: yes\n" in cut_once
    windows = "\ufeff" + maya_file().replace("\n", "\r\n")
    case("merge-keeps-crlf-and-the-byte-order-mark", "a refresh writes the file back with the line endings and the byte-order mark "
         "it had: here CRLF and a mark, though the fresh record has LF", windows, evidence("2026-12-01", "Founder", "CEO"))
    assert merged("merge-keeps-crlf-and-the-byte-order-mark") == "\ufeff" + whom.merge(
        maya_file(), evidence("2026-12-01", "Founder", "CEO")).replace("\n", "\r\n")
    for name, why, text in (
            ("star-bullet", "a list item under a section that starts with `*`", swap(maya_file(), "\n## Who\n- ", "\n## Who\n* ")),
            ("numbered-item", "a list item under a section that starts with `1.`", swap(maya_file(), "\n## Who\n- ", "\n## Who\n1. ")),
            ("key-written-twice", "a front-matter key written twice", swap(maya_file(), "\ntitle: Founder\n", "\ntitle: Founder\ntitle: CEO\n")),
            ("date-that-is-no-day", "`fresh_until: 2026-13-45`, which has the shape of a date and is no day",
             re.sub(r"(?m)^fresh_until: .*$", "fresh_until: 2026-13-45", maya_file(fresh_until="2026-12-05"), count=1)),
            ("since-after-as-of", "`since` later than `as_of`", swap(maya_file(), "\nidentity: ", "\nsince: 2026-11-29\nidentity: ")),
            ("list-without-brackets", "a list key that holds a comma and no brackets",
             swap(maya_file(), "emails: [maya@fernlight.example]", "emails: maya@fernlight.example, maya@home.example")),
            ("bracket-not-closed", "a list that opens with `[` and is not closed",
             swap(maya_file(), "emails: [maya@fernlight.example]", "emails: [maya@fernlight.example, maya@home.example"))):
        case("lint-" + name, "lint --file reports %s" % why, text)
        assert len(problems("lint-" + name, file=True)) == 1, (name, problems("lint-" + name, file=True))
    marked = maya_file(handles="['maya \"the fern\", clinic forum', \"it's maya, clinic forum\"]")
    case("quoting-the-mark-an-item-does-not-hold", "a list item that holds a double quotation mark is written between single ones, "
         "so the comma inside it does not split it; one that holds an apostrophe is written between double ones", marked)
    assert "\nhandles: ['maya \"the fern\", clinic forum', \"it's maya, clinic forum\"]\n" in whom.serve(marked)
    assert whom.to_json(whom.serve(marked))["person"]["handles"] == ['maya "the fern", clinic forum', "it's maya, clinic forum"]

    # ------------------------------------------------------------ text outside ASCII, and input that is almost valid
    at_limit = whom.trim(WIDE, 900)
    case("reading-text-outside-ascii", "accented letters, Chinese, Japanese and Korean characters and emoji in the front matter, "
         "the title, the lines and the source labels are read and written as they are; cut to 900, the record is exactly 900 "
         "code points, though more UTF-16 units and more bytes, so nothing is dropped", WIDE)
    assert whom.lint(WIDE) == [] and whom.serve(WIDE) == WIDE
    assert at_limit == swap(WIDE, "\n---\n\n", "\nmax_chars: 900\n---\n\n")
    assert len(at_limit) == 900 < len(at_limit.encode("utf-16-le")) // 2 < len(at_limit.encode("utf-8"))
    case("trim-a-record-at-its-limit-that-holds-an-emoji", "that record as it was cut to 900: it says `max_chars: 900` and is "
         "exactly 900 code points, so lint finds it within its limit, though it is more than 900 UTF-16 units; cut to 900 "
         "again it is the same bytes", at_limit)
    assert whom.lint(at_limit) == [] and whom.trim(at_limit, 900) == at_limit
    assert whom.lint(swap(at_limit, "Hana", "Hanae")) == ["the record is 901 characters, over its stated max_chars of 900"]
    over = swap(WIDE, "Hana 🌸.", "Hana 🌸🌸.")
    change = "- 2026-11-18: Changed title from Gérante to Directrice générale. [名刺 2026-11-18]\n"
    case("trim-one-code-point-over-900", "the same record with one more emoji is 901 code points with `max_chars: 900`, one too "
         "many, so the oldest log entry goes: the change entry", over)
    assert whom.lint(over) == [] and len(swap(over, "\n---\n\n", "\nmax_chars: 900\n---\n\n")) == 901
    assert whom.trim(over, 900) == swap(swap(over, "\n---\n\n", "\nmax_chars: 900\n---\n\n"), change, "")
    case("reading-crlf-line-endings", "a record with CRLF line endings reads as the same record with LF; what a reader writes has LF",
         BASE.replace("\n", "\r\n"))
    case("reading-byte-order-mark", "a byte-order mark before the front matter is skipped, and no reader writes one",
         "\ufeff" + BASE)
    case("reading-no-final-newline", "a record whose last line has no line ending reads whole; what a reader writes ends with one",
         BASE[:-1])
    assert BASE.endswith("]\n") and not BASE.endswith("\n\n")
    for name in ("reading-crlf-line-endings", "reading-byte-order-mark", "reading-no-final-newline"):
        text = cases[name][1]["input.whom.md"]
        assert text != BASE and whom.lint(text) == [] and whom.serve(text) == whom.serve(BASE), name
        assert whom.to_json(text) == whom.to_json(BASE) and whom.trim(text, 400) == whom.trim(BASE, 400), name
    names = swap(swap(AMBIGUOUS, "query: Dana\n", "query: Dana O'\n"),
                 'candidates: ["Dana Okafor <dana@acme-robotics.example>", "Dana Okoro <dana@okoro-design.example>"]',
                 "candidates: [Dana O'Neil, Dana O'Brien]")
    case("quoting-an-apostrophe-in-a-name", "an apostrophe inside an item that is not quoted is text, in a name as in an address: "
         "`[Dana O'Neil, Dana O'Brien]` is two candidates, and each is written as it is, without quotation marks", names)
    assert whom.lint(names) == [] and whom.to_json(names)["candidates"] == ["Dana O'Neil", "Dana O'Brien"]
    assert whom.serve(names) == names
    return cases


def committed():
    """{case name: {file name: text}} for the inputs under conformance/cases/."""
    found = {}
    for name in sorted(os.listdir(CASES)):
        here = os.path.join(CASES, name)
        if name.startswith(".") or not os.path.isdir(here):
            continue
        found[name] = {}
        for file in INPUTS:
            if os.path.exists(os.path.join(here, file)):
                with open(os.path.join(here, file), encoding="utf-8", newline="") as handle:
                    found[name][file] = handle.read()
    return found


def differences():
    """One line for each case whose committed inputs are not what `build` gives."""
    built, held = {name: files for name, (_, files) in build().items()}, committed()
    lines = ["%s: built here, not under conformance/cases/" % name for name in sorted(set(built) - set(held))]
    lines += ["%s: under conformance/cases/, not built here" % name for name in sorted(set(held) - set(built))]
    for name in sorted(set(built) & set(held)):
        for file in INPUTS:
            if built[name].get(file) != held[name].get(file):
                lines.append("%s: %s differs from what is built" % (name, file))
    return lines


def main(argv):
    if argv not in ([], ["--check"], ["--list"]):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    if argv == ["--list"]:
        for name, (why, _) in sorted(build().items()):
            print("%s: %s" % (name, why))
        return 0
    if argv == ["--check"]:
        lines = differences()
        for line in lines:
            print(line)
        return 1 if lines else 0
    built = build()
    for name, (_, files) in built.items():
        here = os.path.join(CASES, name)
        os.makedirs(here, exist_ok=True)
        for file in INPUTS:
            path = os.path.join(here, file)
            if file in files:
                with open(path, "w", encoding="utf-8", newline="") as handle:
                    handle.write(files[file])
            elif os.path.exists(path):
                os.remove(path)
    print("wrote the inputs of %d cases" % len(built))
    for line in differences():
        print(line)  # a folder this script does not build
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
