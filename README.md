# WHOM.md

**Who is this person to me?** WHOM.md is a file format that answers that
question for one person, in one Markdown file.

The name is the four sections:

| Section | Holds |
|---|---|
| **W**ho | Who this person is to you: role, how you met, background, family, interests |
| **H**istory | When and how you have been in touch, and what is on the calendar |
| **O**wed | One-way commitments: what one of you said they will do |
| **M**utual | Two-way: what both of you attested, and why |

**Why it exists.** Any tool that acts for you toward another person needs
the same context, and today each one rebuilds it from raw messages on every
request: slowly, at a cost, and differently each time. WHOM.md is that
context built once, small enough to put in any prompt, plain enough to read
and correct by hand, with a source and a date on every line. It is for
looking after the people in your life and keeping your word to them, not
for keeping tabs on anyone.

A WHOM.md file is a distilled record from many sources. A program builds it
from the places where the relationship happens (email, Slack and other chat,
text messages, calendar, reminders, meeting notes, a CRM) and refreshes it
on a schedule you set.

It does not replace your contacts, vCard or JSContact. Those store who
someone is and how to reach them. A WHOM.md file records what has happened
between you. They fit together: a contact card can link to a person's
WHOM.md file (vCard `URL`, JSContact `links`), and a WHOM.md header can
carry the card's `uid`.

```
 Email  Slack  iMessage  Calendar  Reminders  Contacts
    \     |       |         |          |        /
     +----+-------+---------+----------+-------+
                         |
                    a producer
                 (exo-mesh is one)
                         |
                         v
           first_name-last_name.whom.md
                         |
           +-------------+-------------+
           v             v             v
          you       mail client      agent
```

[exo-mesh](https://github.com/AaronRoeF/exo-mesh) is one producer: a local
tool that resolves mail, calendar, iMessage and contacts into one record per
person. Its WHOM.md output is in progress. Any program can write or read the
format.

> **Status: draft 0.1.** A reference reader with tests. The first producer,
> exo-mesh, is in progress. Expect changes.

## Why use it

- **One record from many sources.** Email, chat, texts, calendar and notes
  are distilled into one file per person. An agent reads a few hundred
  characters instead of re-reading threads, so each request costs fewer
  tokens, answers sooner, and gets the same answer as the last one.
- **Checkable.** Every line ends in a source and a date, such as
  `[mail 2026-11-17]`. A model's summary can be wrong, and this is how you
  or a program find out before acting on it. An old fact can be weighed as
  old.
- **It helps you keep your word.** Owed lists what you said you would do
  for this person and what they said they would do for you, so a promise
  does not get lost in a thread. Mutual lists what the two of you settled,
  in both people's words, so neither has to rely on memory.
- **Extensible.** A Who line takes any label: `Education:`, `Family:`,
  `Interests:`, `Topics:`. Add your own. Nothing else in the format changes.
- **Private stays private.** Notes you would not want to share go under
  `## Private`, which is never handed to a program. Keep it light: a file
  full of sensitive facts about people is a liability, and what is truly
  private is better kept somewhere else or not written down.
- **Editable by hand.** It is Markdown. A refresh rewrites the lines a
  program owns and leaves yours byte for byte.
- **Small.** A record is cut to a size the caller sets, so it fits in any
  prompt and leaves the context window for the task. The example below is
  under 1,000 characters.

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
- Met: [Sam Rivera](sam-rivera.whom.md) introduced us at the fall meetup in 2024. [notes 2024-10-12]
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

`holder` is the person whose file this is: the "I" in `I owe`. `name` is the
person the file is about. A History line that starts with a date later than
`as_of` is something scheduled.

More in [`examples/`](examples): the full version of this record, the other
person's file with the same Mutual entry, a friend, a new contact, and a
kept file with a Private section.

## Files link into a graph

A line can link to another person's file with an ordinary Markdown link, as
the `Met:` line above does. Follow the links across a folder of files and
you have the graph of who knows whom and how:

```
 riley (holder)
    |-- dana-okafor.whom.md   Role: sponsor contact
    |       `-- Met: introduced by --> sam-rivera.whom.md
    `-- sam-rivera.whom.md    Relationship: close friend
            `-- Related: introduced me to --> dana-okafor.whom.md
```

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
| `Prefers` | How they like to communicate |
| `Working with` | What helps when you work with them: who to copy, what to lead with, what to avoid |
| `Project` | What the two of you are working on |
| `Reports to` | Who they answer to |
| `Assistant` | Who helps run their calendar or mail |
| `Goes by` | The name they use |
| `Related` | People they are connected to |
| `Dates` | Birthdays and anniversaries |

A reader that does not know a label treats the line as a plain claim.

## Owed and Mutual

Owed is there so that you keep your word, and know when someone has given
you theirs.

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
- **`## Private` is for notes you would not want to share:** your own read
  of a situation, something told to you in confidence. It is never handed
  to a program, never in the JSON view, and a refresh never reads or changes
  it. Take care not to build a honeypot: the more sensitive facts about
  people a file holds, the more harm if it leaks. What is truly private is
  better kept elsewhere, or not written down.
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
| A kept file, not a live lookup | The same answer each time, fast, and you can correct it | It can go stale. Every line is dated, you decide how often it is refreshed, and a tool such as exo-mesh rebuilds its lines on that schedule |
| Markdown, not JSON | People can read and edit it. Models read and write it natively, and it is about 40% fewer characters than the same record as JSON | No schema validator, so there is a strict line format and a linter |
| One file per person, not per thread | Context follows the person across channels | An entry among three people is recorded per person |
| A source and date on every line | Any claim can be checked | Longer lines |
| Both people's words for a Mutual entry | Nothing is `attested` on the strength of your own email | Some entries stay `proposed` until their words are on record |
| Mutual entries replaced, not edited | The history of what was attested. What followed from an entry is tracked in Owed: the entry lists the Owed entries it produced, and each is open, done or dropped | Records grow |
| Labels in Who, not a schema | Any facet of a person fits without a format change. vCard (`X-` properties) and JSContact (vendor-prefixed properties) extend the same way | Readers must tolerate labels they do not know |
| A named Private section | Sensitive notes live in the same file and cannot be served | You have to put them there |
| A tool that cannot tell who you mean says so | Ask about someone with no record and you get `known: false`. Ask for "Dana" when there are two and you get both names back. It never picks one for you | A reader has to handle those two answers |
| The caller sets the size | A tool says how many characters it can take. The least useful lines are dropped first (old history, finished items) and what you still owe each other is kept until last. The order is fixed, so two tools cut the same way | The order is a judgement |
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
smaller: three of the examples are 861, 1,777 and 2,405 characters as
Markdown, and 1,385, 3,144 and 4,037 as compact JSON. Programs that want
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
