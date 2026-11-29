# WHOM.md

**Who is this person to me?** WHOM.md is a file format that answers that
question for one person, in one Markdown file.

The name is the four sections:

| | Section | Holds |
|---|---|---|
| **W** | Who | Who this person is to you: role, how you met, family, interests |
| **H** | History | What has passed between you, and what is scheduled |
| **O** | Owed | One-way: what one of you said they will do |
| **M** | Mutual | Two-way: what both of you attested, and why |

A WHOM.md file is a distilled record from many sources. A program builds it
from the places where the relationship happens (mail, chat, text messages,
calendar, meeting notes, a CRM) and refreshes it as they change.

It does not replace your contacts. A contact card stores how to reach
someone. A WHOM.md file records what has happened between you, across every
channel, with a source and a date on each line.

```
 Gmail   Calendar   iMessage   Contacts
    \       |          |          /
     +------+-----+----+---------+
                  |
              exo-mesh        an example producer
                  |           resolves every address and
                  |           number to one person, then
                  v           writes and refreshes the file
        dana-okafor.whom.md
                  |
     +------------+------------+
     v            v            v
    you      mail client     agent
```

[exo-mesh](https://github.com/AaronRoeF/exo-mesh) is one producer: a local
tool that resolves mail, calendar, iMessage and contacts into one record per
person. Its WHOM.md output is in progress. Any program can write or read the
format.

> **Status: draft 0.1.** A reference reader with tests. The first producer,
> exo-mesh, is in progress. Expect changes.

## Why use it

- **One record from many sources.** Mail, chat, texts, calendar and notes
  are distilled into one file per person. A mail client, a meeting-prep
  script and an agent read that file. None of them re-derives it from raw
  messages.
- **Checkable.** Every line ends in a source and a date, such as
  `[mail 2026-11-17]`. A wrong line can be traced to where it came from, and
  a stale one can be discounted.
- **Owed and Mutual are kept apart.** Owed is one-way: what one person said
  they will do. Mutual is two-way: what both attested, each in their own
  words. A program cannot mark anything attested.
- **Extensible.** A Who line takes any label: `Education:`, `Family:`,
  `Interests:`, `Topics:`. Add your own. Nothing else in the format changes.
- **Private stays private.** Anything under `## Private` never leaves the
  file: it is not handed to a program and a refresh does not touch it.
- **Editable by hand.** It is Markdown. A refresh rewrites the lines a
  program owns and leaves yours byte for byte.
- **Small.** A record is cut to a size the caller sets, in a fixed order.
  The example below is under 900 characters.

## What it looks like

```markdown
---
whom: 0.1
holder: Riley Chen
as_of: 2026-11-28
known: true
identity: confirmed
tier: derived
name: Dana Okafor
emails: [dana@acme-robotics.example]
org: Acme Robotics
---

# Dana Okafor

## Who
- Role: Runs sponsorships for Acme Robotics; our sponsor contact for the 2027 summit. [crm 2026-11-20]
- Interests: Trail running. Restores old motorbikes. [notes 2025-06-08]

## History
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]

## Owed
- O1 I owe: Send the sponsor deck and the gold-tier terms. (open, due 2026-11-30, from M2) [meeting-notes 2026-11-16]
- O2 They owe: Return the signed order form. (open, from M2) [mail 2026-11-17]

## Mutual
- M2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - mine: [mail 2026-11-16]
  - theirs: [mail 2026-11-17]
  - produced: O1, O2
```

A History line that starts with a date later than `as_of` is something
scheduled. The record holds facts, not advice: a reader works out the next
step from them.

More in [`examples/`](examples): the full version of this record, the other
person's file with the same Mutual entry, a friend, a new contact, and a
kept file with a Private section.

## Who is extensible

A Who line may begin with a label and a colon. Any label is allowed, so the
file can hold whatever helps you keep up a real relationship with someone.
These are common:

| Label | Holds |
|---|---|
| `Role` | What they do |
| `Relationship` | What they are to you: friend, customer, investor, advisor |
| `Met` | How and when you met |
| `Education` | Schools and degrees |
| `Family` | Partner, children, parents |
| `Location` | Where they live or work |
| `Interests` | What they do outside work |
| `Topics` | What you talk about, and what they care about |
| `Prefers` | How they like to communicate and work |
| `Related` | People they are connected to |
| `Dates` | Birthdays and anniversaries |

A reader that does not know a label treats the line as a plain claim.

## Owed and Mutual

**Owed is one-way.** An Owed entry is a specific thing one person said,
explicitly and unequivocally, that they will do.

| Said | Owed? | Why |
|---|---|---|
| "I'll send the deck by Friday." | Yes | First person, specific, no hedge |
| "We will refund the March invoice." | Yes | Speaking for their own side, specific |
| "I'll try to get you the deck this week." | No | Hedged |
| "If legal signs off, we'll sponsor." | No | Conditional |
| "Can you send the deck?" | No | A request. The person asked has said nothing |
| "It would be great to see the deck." | No | A wish |
| "We should get coffee sometime." | No | No specific action |
| No reply to your question | No | Silence is not a promise to answer |

**Mutual is two-way: mutually attested.** A Mutual entry is a specific
statement both people made, explicitly and unequivocally. Each person's own
words are the evidence.

| Said | Mutual? | Why |
|---|---|---|
| A: "Confirming gold at 40k for 2027." B: "Agreed. Gold it is." | Yes | Both said it, about the same thing |
| A: "Let's lock June 3 for the launch." B: "Yes. June 3 is locked on our side." | Yes | Both said it |
| A: "Confirming gold at 40k." B has not replied | No | One side. Recorded as `proposed` |
| A: "Gold at 40k?" B: "Sounds good in principle, let me check with finance." | No | B did not attest |
| B: "Agreed, subject to contract." | No | Conditional |
| B reacts with a thumbs-up to a message that made three proposals | No | Unclear which one |
| Both: "Let's discuss gold next week." | No | Both said only that they will talk |
| Your meeting notes say "we agreed on gold" | No | One person's account. `proposed` until their words are on record |

A program may record an Owed entry it finds only if the text meets the
definition, and must mark it `unconfirmed` until you confirm it. A program
may propose a Mutual entry. It may never mark one `attested`.

## One file per person

The file you keep about a person is the WHOM.md file. There is no second
file.

- **The four sections** are what programs read.
- **`## Private` is for anything sensitive:** health, money, personal
  trouble, your own assessment of the person, anything told in confidence.
  It is never handed to a program, never in the JSON view, and a refresh
  never reads or changes it.
- **Anything else is yours too.** Other sections (a call log, ideas) and
  your own front-matter keys stay in the file and are never handed to a
  program. `whom.py serve` shows exactly what a program would get.
- **A refresh changes only what a program owns:** the defined header keys,
  History, and Owed entries still marked `unconfirmed`. Who, confirmed Owed
  entries, Mutual entries and your private content come back exactly as you
  wrote them.

## Design choices

| Choice | You get | It costs |
|---|---|---|
| A kept file, not a live lookup | The same answer each time, fast, and you can correct it | It can go stale, so every line is dated |
| Markdown, not JSON | You can read and edit it. About 40% smaller in the examples | A strict line format and a linter, not a standard validator |
| One file per person, not per thread | Context follows the person across channels | An entry among three people is recorded per person |
| A source and date on every line | Any claim can be checked | Longer lines |
| Both people's words for a Mutual entry | Nothing is `attested` on the strength of your own email | Some entries stay `proposed` until their words are on record |
| Mutual entries replaced, not edited | The history of what was attested | Records grow |
| Labels in Who, not a schema | Any facet of a person fits without a format change | Readers must tolerate labels they do not know |
| A named Private section | Sensitive notes live in the same file and cannot be served | You have to put them there |
| Unknown and ambiguous are answers | A new contact is reported as new | Two more cases to handle |
| A size budget with a fixed cutting order | The caller sets the size. Open Owed entries and attested Mutual entries go last | The order is a judgement |
| Two tiers | A record with none of the other person's text | A drier record |
| `unconfirmed` | What you confirmed is kept apart from what a program found | Nothing |
| Facts, not advice | No suggested next steps in the record. A reader derives them | The record does not tell you what to do |

**Why a kept file, not a live lookup.** A live lookup queries every system
and has a model summarise the results, on every request. It is slow, it
costs money each time, the summary varies, and a wrong summary cannot be
corrected. What one person said they will do, and what two people attested,
happens once, on a date, with evidence. Record it once. Live sources still
feed the file: a program refreshes the parts it owns.

**Why Markdown, not JSON.** People edit this file by hand. Markdown is also
smaller: three of the examples are 861, 1,759 and 2,384 characters as
Markdown, and 1,385, 3,126 and 4,016 as compact JSON. Programs that want
typed fields use the JSON view (`whom.py json`).

## Requirements

Written in EARS (Easy Approach to Requirements Syntax). Each requirement is
bound to one test of the same number in
[`tests/test_requirements.py`](tests/test_requirements.py). That file also
fails if a requirement below is not in EARS form or has no test, and
[`tests/mutants.py`](tests/mutants.py) breaks the reader once per
requirement to prove each test can fail. The full format is in
[SPEC.md](SPEC.md).

**Records**

- **R1.** A record SHALL end every claim with a source label and a date.
- **R2.** WHERE a record's tier is `derived`, the record SHALL contain no quoted text.
- **R3.** IF a record says the person is not known, THEN the record SHALL contain no sections.
- **R4.** IF a record's identity is `ambiguous`, THEN the record SHALL list at least two candidates.

**Owed and Mutual**

- **R5.** IF a Mutual entry lacks evidence from either person, THEN the reader SHALL reject the status `attested`.
- **R6.** WHEN a program refreshes a kept file, the program SHALL add only Owed entries marked `unconfirmed`.
- **R7.** WHEN a program refreshes a kept file, the program SHALL add only Mutual entries with the status `proposed`.
- **R8.** IF a Mutual entry is marked `superseded`, THEN the record SHALL name the entry that replaced it.
- **R9.** WHEN two people record the same statement on the same date, the reader SHALL compute the same match code for both.

**Keeping and serving**

- **R10.** WHEN a program refreshes a kept file, the program SHALL leave every line the holder wrote unchanged.
- **R11.** WHEN a program serves a kept file, the program SHALL remove the Private section and everything else the format does not define.
- **R12.** WHEN a consumer sets a size budget, the program SHALL return a record within the budget that lists every section it left out.
- **R13.** WHILE a record is over its budget, the program SHALL drop past History entries before any Owed or Mutual entry.
- **R14.** The JSON view SHALL contain nothing that is absent from the served record.

**Extending**

- **R15.** WHERE a Who line begins with a label, the JSON view SHALL report that label whatever it is.

## The reference reader

One file, Python 3.9 or later, no dependencies.

```sh
python3 whom.py lint examples/dana-okafor.whom.md                # check a record against the spec
python3 whom.py lint --kept examples/dana-okafor.kept.whom.md    # check a kept file (private sections allowed)
python3 whom.py serve examples/dana-okafor.kept.whom.md          # what a program would be handed
python3 whom.py json examples/dana-okafor.whom.md                # the JSON view
python3 whom.py trim examples/dana-okafor.whom.md --budget 900   # cut to a size
python3 whom.py merge kept.whom.md fresh.whom.md                 # refresh a kept file
python3 -m unittest discover -s tests                            # the tests
python3 tests/mutants.py                                         # prove each requirement's test can fail
```

## Files

| File | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The format |
| [whom.py](whom.py) | Reference reader |
| [examples/](examples) | Eight records, all invented |
| [tests/](tests) | Tests, the requirement tests, and the mutants |
| [PRIVACY.md](PRIVACY.md) | What a record should and should not contain |
| [LIMITATIONS.md](LIMITATIONS.md) | What 0.1 does not do |

## Related work

- **vCard and JSContact** ([RFC 9553](https://www.rfc-editor.org/rfc/rfc9553))
  describe who a person is. The header of a WHOM.md file maps onto JSContact.
  The sections describe who the person is to you, which those formats do not
  cover.
- **Architecture decision records**: an entry is superseded, not edited, and
  the alternatives are written down with it.
- **AGENTS.md, SKILL.md, llms.txt**: plain Markdown files read by both people
  and models.
- **EARS** (Mavin et al., 2009): the syntax the requirements above are
  written in.

## License

Apache-2.0. See [LICENSE](LICENSE).
