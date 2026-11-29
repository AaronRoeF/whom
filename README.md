# WHOM.md

**Who is this person to me?** WHOM.md is a file format that answers that
question for one person, in one Markdown file.

The name is the four sections:

| Section | Holds |
|---|---|
| **W**ho | Who this person is to you: role, how you met, background, family, interests |
| **H**istory | When and how you have been in touch, and what is on the calendar |
| **O**pen | What one of you said you will do, and has not done yet |
| **M**utual | What you have agreed together, and why |

**Why I built it.** I value my relationships with people above everything
else, and the commitments I make to them. I'm also forgetful about those
commitments. Friends often ask me for advice on their startups, and what I
promise most is an introduction: to an angel investor, a VC, a potential
partner or a customer. Then the details of each company blur together and
the intro slips. WHOM.md is how I keep track. One file per person: who they
are to me, what's happened between us, what's open, and what we've agreed.
The idea came from FOAF, the Friend of a Friend format from the early
2000s.

The same file is what a tool needs before it acts for me toward that
person. Today each tool rebuilds that context from raw messages on every
request: slowly, at a cost, and differently each time. WHOM.md is that
context built once, small enough for any prompt, plain enough to read and
correct by hand, with a source and a date on every line.

A WHOM.md file is distilled from many sources. A program builds it from the
places where the relationship happens (email, Slack and other chat, text
messages, calendar, reminders, meeting notes, a CRM) and refreshes it on a
schedule you set.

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
tool that resolves mail, calendar, iMessage and contacts into one entry per
person. Its WHOM.md output is in progress. Any program can write or read the
format.

> **Version 0.1.** The reference reader and its tests are in this repo.
> exo-mesh is the first producer, and its WHOM.md support is being built now.

## Why use it

- **You keep your word.** Open lists what you said you will do for this
  person, and what they said they will do for you, until it is done. An
  introduction you promised does not get lost in a thread. Mutual lists what
  you have agreed together, with each person's own words as the evidence, so
  neither of you has to rely on memory.
- **You remember who they are.** Who holds what matters about the person:
  their company, their family, what you talked about last. A line takes any
  label, such as `Company:`, `Family:`, `Interests:` or `Topics:`. Add your
  own. Nothing else in the format changes.
- **Your files form a graph.** A line can link to another person's file.
  Follow the links and you see who introduced you to whom, and whom you have
  introduced to each other. The introductions you make are the edges you
  most want to keep.
- **One file from many sources.** Email, chat, texts, calendar and notes are
  distilled into one file per person. An agent reads a few hundred
  characters instead of re-reading threads, so each request costs fewer
  tokens, answers sooner, and gets the same answer as the last one.
- **Checkable.** Every line ends in a source and a date, such as
  `[mail 2026-11-17]`. A model's summary can be wrong, and this is how you or
  a program find out before acting on it. An old fact can be weighed as old.
- **Editable by hand.** It is Markdown. A refresh rewrites the lines a
  program owns and leaves yours byte for byte. The one exception is an Open
  line you marked `done` or `dropped`, which it files in History for you.
- **Private stays private.** Notes you would not want to share go under
  `## Private`, which is never handed to a program. Keep it light: a file
  full of sensitive facts about people is a liability, and what is truly
  private is better kept somewhere else or not written down.
- **Small.** A record is what a program is handed. It is cut to a size the
  caller sets, so it fits in any prompt and leaves room for the task. The
  example below is about 1,400 characters.

## What it looks like

```markdown
---
whom: 0.1
owner: Riley Chen
as_of: 2026-11-28
fresh_until: 2026-12-05
identity: confirmed
quotes: no
name: Maya Torres
emails: [maya@fernlight.example]
phones: ["+1 555 0187"]
org: Fernlight
title: Founder
---

# Maya Torres

## Who
- Relationship: Friend since university, through [Sam Rivera](sam-rivera.whom.md). Asks me for advice on Fernlight, her startup. [notes 2025-03-02]
- Company: Fernlight makes scheduling software for small clinics. Four people; raised a pre-seed round in June. [mail 2026-06-14]
- Family: Partner Dev; twin boys, born in 2024. [texts 2024-05-20]
- Topics: Pricing for clinic chains; whether to hire a head of sales first. [notes 2026-11-21]

## History
- Last contact 2026-11-21, a call about pricing. [calendar 2026-11-21]
- We talk every few weeks, mostly by text. [texts 2026-11-28]
- Kept: Introduce Maya to [Omar Haddad](omar-haddad.whom.md), who runs a clinic group. [mail 2026-09-30]
- Next: Send the angel intros when Maya's blurb arrives. (unconfirmed) [suggested 2026-11-28]
- 2026-12-10: Fernlight board meeting. [texts 2026-11-21]

## Open
- O1 I will: Introduce Maya to two angel investors who back health software. (due 2026-12-05) [texts 2026-11-21]
- O2 They will: Send a short blurb I can forward with the intros. [texts 2026-11-21]

## Mutual
- M1 2026-11-21: A monthly call until her seed round closes.
  - mine: [texts 2026-11-21]
  - theirs: [texts 2026-11-21]
```

`owner` is the person whose file this is: the "I" in `I will`. `name` is the
person the file is about. `fresh_until` is the date after which the file
should be refreshed before anyone relies on it. You decide how often a tool
refreshes the file, and the tool writes the date.

In History, a line that starts with a date later than `as_of` is something
scheduled. A `Next:` line is the best next action. `(unconfirmed)` means a
program wrote the line and you have not confirmed it. It can appear on any
Who, History or Open line.

More in [`examples/`](examples): a work relationship (a sponsorship) with
the other person's file holding the same Mutual entry, a close friend, a new
contact, and a file with a Private section.

## The interaction log (optional)

History can carry a log: one dated line per interaction, newest first.

```
- 2026-11-20: Call. Dana raised the programme committee; I said I would think about it. [meeting-notes 2026-11-20]
- 2026-11-17: Email. Dana agreed to the gold sponsorship. [mail 2026-11-17]
```

Each line is a date, an optional time, a colon, what happened, and the
source. A refresh adds to the log and never removes from it, whoever wrote
the line. When a record is cut to a size, the oldest log lines go first. If
you do not want a log, leave it out.

## Files link into a graph

A line can link to another person's file with an ordinary Markdown link, as
the `Relationship:` and `Kept:` lines above do. Follow the links across a
folder of files and you have the graph of who knows whom, and of the
introductions you have made:

```
 riley (owner)
    |-- maya-torres.whom.md    Relationship: friend, through Sam
    |      |-- Kept: introduced to --> omar-haddad.whom.md
    |      `-- Open: will introduce to two angel investors
    |-- omar-haddad.whom.md    Related: I introduced him to Maya
    `-- sam-rivera.whom.md     Relationship: close friend
```

An introduction you have promised and not made yet has no link. Add the link
when you know who it is to.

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

A History line may begin with a label too. These are common:

| Label | Holds |
|---|---|
| `Next` | The best next action |
| `Kept` | A promise you kept |
| `They kept` | A promise they kept |
| `Dropped` | A promise of yours that you decided not to keep |
| `They dropped` | A promise of theirs that you no longer track |

## Open and Mutual

Open is there so that you keep your word, and know when someone has given
you theirs. It is for looking after people.

**Open is what is open between you:** what one of you said you will do and
has not done yet. An Open line is a specific thing one person said,
explicitly and unequivocally, that they will do.

| Said | Open? | Why |
|---|---|---|
| "I'll introduce you to two angels who back health software." | Yes | First person, specific, no hedge |
| "I'll send you the signed contract on Friday." | Yes | Specific, with a date |
| "I'll try to make some intros." | No | Hedged |
| "If your round closes, I'll introduce you to our CFO." | No | Conditional |
| "Can you introduce me to Omar?" | No | A request. The person asked has said nothing |
| "It would be great to meet some angels." | No | A wish |
| "We should get coffee sometime." | No | No specific action |
| No reply to your question | No | Silence is not a promise to answer |

Mark an Open line `done` when the promise is kept, or `dropped` if you
decide not to. The next refresh files it in History as `Kept:` or
`Dropped:`, or as `They kept:` or `They dropped:` when the promise was
theirs. This is the one case where a refresh rewrites a line of yours, and
it does only what the mark asks. A promise filed this way is not found
again.

**Mutual is what you have agreed together.** A Mutual entry is a specific
statement both of you made, explicitly and unequivocally. Each person's own
words are the evidence.

| Said | Mutual? | Why |
|---|---|---|
| A: "Let's do a monthly call until your seed round closes." B: "Yes, monthly works." | Yes | Both said it, about the same thing |
| A: "Dry run of your board deck on 8 December?" B: "Locked." | Yes | Both said it |
| A: "Monthly calls until the round closes?" B has not replied | No | Only one of you has said it. Recorded as `proposed` |
| B: "Sounds good, let me check with my cofounder." | No | B did not agree |
| B: "Yes, as long as it's after the board meeting." | No | Conditional |
| B reacts with a thumbs-up to a message that suggested three times | No | Unclear which one |
| Both: "Let's talk about pricing next week." | No | Both said only that they will talk |
| Your notes say "we agreed to monthly calls" | No | One person's account. `proposed` until their words are on record |

A Mutual entry can be marked `done` when what you agreed has happened.

Each Mutual entry has a match code. It is a short hash of the agreed
statement and its date, which two people can compare to check they recorded
the same thing.

When in doubt, leave it out.

A program may add an Open line it finds only if the text meets the
definition, and must mark it `unconfirmed` until you confirm it. A program
may add a Mutual entry only as `proposed`. It may never add an agreed one.

## One file per person

The file you keep about a person is the WHOM.md file. There is no second
file. What a program is handed is a record: the four sections from that
file, and nothing private.

- **The four sections** are what programs read.
- **`## Private` is for notes you would not want to share:** your own read
  of a situation, something told to you in confidence. It is never handed
  to a program, never in the JSON view, and a refresh never reads or changes
  it. Take care not to build a honeypot: the more sensitive facts about
  people a file holds, the more harm if it leaks. What is truly private is
  better kept elsewhere, or not written down.
- **Anything else is yours too.** Other sections (meeting prep, ideas) and
  your own front-matter keys stay in the file and are never handed to a
  program. `whom.py serve` shows exactly what a program would get.
- **A refresh changes only what a program owns:** the defined header keys,
  the summary lines in History (first contact, last contact, how often),
  the scheduled entries, and any History or Open line still marked
  `unconfirmed`. Who, your Open lines, Mutual entries, your labelled History
  lines and your private content come back exactly as you wrote them. The
  log is only added to. The one line of yours a refresh rewrites is an Open
  line you marked `done` or `dropped`, which it files in History.

## Design choices

| Choice | You get | It costs |
|---|---|---|
| A file, not a live lookup | The same answer each time, fast, and you can correct it | It can go stale. Every line is dated, and you decide how often the file is refreshed. A tool such as exo-mesh rebuilds its lines on that schedule and writes `fresh_until`, the date after which the file should be refreshed before anyone relies on it |
| Markdown, not JSON | People can read and edit it. Models read and write it natively, and it is about 45% fewer characters than the same record as JSON | No schema validator, so there is a strict line format and a linter |
| One file per person, not per thread | Context follows the person across channels | Something three people agreed is recorded per person |
| A source and date on every line | Any claim can be checked | Longer lines |
| Both people's words for a Mutual entry | Nothing counts as agreed on the strength of your own email | Some entries stay `proposed` until their words are on record |
| Mutual entries replaced, not edited | The history of what you agreed. What follows from an entry is an Open line that points at it with `from M2`. A kept promise moves to History as a `Kept:` line, and the entry is marked `done` when what you agreed has happened | Files grow |
| Labels in Who, not a schema | Any facet of a person fits without a format change. vCard (`X-` properties) and JSContact (vendor-prefixed properties) extend the same way | Readers must tolerate labels they do not know |
| A named Private section | Sensitive notes live in the same file and are never handed to a program | You have to put them there |
| A tool that cannot tell who you mean says so | Ask about someone it has nothing on and you get `identity: unknown`. Ask for "Dana" when there are two and you get `identity: ambiguous` and both names back. It never picks one for you | A reader has to handle those two answers |
| The caller sets the size | A tool says how many characters it can take (`max_chars`). The least useful lines are dropped first (old log entries, finished items) and what is still open between you is kept until last. The order is fixed, so two tools cut the same way | The order is a judgement |
| `quotes: no` | A record with none of the other person's words | A drier record |
| `unconfirmed` on any line | A line a program wrote and you have not confirmed is marked, in Who, History or Open. What you confirmed is kept apart from what a program found | A longer line |
| `Next:` lines | A program can suggest the best next action. It writes the suggestion as a `Next:` line in History and marks it `unconfirmed`, so it is not read as something you said | A suggestion can be wrong. The next refresh replaces it unless you remove the mark |

**Why a file, not a live lookup.** A live lookup queries every system and
has a model summarise the results, on every request. It is slow, it costs
money each time, the summary varies, and a wrong summary cannot be
corrected. What one person said they will do, and what two people agreed,
happens once, on a date, with evidence. Record it once. Live sources still
feed the file: a program refreshes the parts it owns.

**Why Markdown, not JSON.** People edit this file by hand. Markdown is also
smaller: three of the examples are 895, 1,903 and 2,809 characters as
Markdown, and 1,562, 3,796 and 5,141 as compact JSON. Programs that want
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
- **R2.** WHERE a record states `quotes: no`, the record SHALL contain no quoted text.
- **R3.** IF a record's identity is `unknown` or `ambiguous`, THEN the record SHALL contain no sections.
- **R4.** IF a record's identity is `ambiguous`, THEN the record SHALL list at least two candidates.

**Open and Mutual**

- **R5.** IF a Mutual entry that is not `proposed` lacks evidence from one of the two people, THEN the reader SHALL report a problem.
- **R6.** WHEN a program refreshes a file, the program SHALL add only Open lines marked `unconfirmed`.
- **R7.** WHEN a program refreshes a file, the program SHALL add only Mutual entries marked `proposed`.
- **R8.** IF a Mutual entry is marked `superseded`, THEN the record SHALL name the entry that replaced it.
- **R9.** WHEN two people record the same agreed statement on the same date, the reader SHALL compute the same match code for both.

**Keeping and serving**

- **R10.** WHEN a program refreshes a file, the program SHALL leave every line that is the owner's unchanged except an Open line marked `done` or `dropped`.
- **R11.** WHEN a program makes a record from a file, the program SHALL remove the Private section and everything else the format does not define.
- **R12.** WHEN a consumer sets a size limit, the program SHALL return a record within the limit that lists every section it left out.
- **R13.** WHILE a record is over its size limit, the program SHALL drop log entries oldest first before any other line.
- **R14.** The JSON view SHALL contain nothing that is absent from the record.

**Extending**

- **R15.** WHERE a Who line or a History line begins with a label, the JSON view SHALL report that label whatever it is.

**Promises, the log and `unconfirmed`**

- **R16.** WHEN a program refreshes a file, the program SHALL move each Open line marked `done` or `dropped` into History under the label for that mark.
- **R17.** IF the owner has filed a promise as kept or dropped, THEN the program SHALL leave that promise out of the Open lines it adds.
- **R18.** WHEN a program refreshes a file, the program SHALL keep every log entry the file already has.
- **R19.** IF a Mutual entry is marked `done`, THEN the record SHALL give a source for what happened.
- **R20.** WHERE a line in Who or History or Open is marked `unconfirmed`, the JSON view SHALL report that line as not confirmed.

## The reference reader

One file, Python 3.9 or later, no dependencies.

```sh
python3 whom.py lint examples/dana-okafor.whom.md                  # check a record against the spec
python3 whom.py lint --file examples/dana-okafor.file.whom.md      # check a file (private sections allowed)
python3 whom.py serve examples/dana-okafor.file.whom.md            # the record a program would be handed
python3 whom.py json examples/dana-okafor.whom.md                  # the JSON view
python3 whom.py trim examples/dana-okafor.whom.md --max-chars 900  # cut to a size
python3 whom.py merge file.whom.md fresh.whom.md                   # refresh a file
python3 -m unittest discover -s tests                              # the tests
python3 tests/mutants.py                                           # prove each requirement's test can fail
```

## Files

| File | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The format |
| [whom.py](whom.py) | Reference reader |
| [examples/](examples) | Eight examples, all invented |
| [tests/](tests) | Tests, the requirement tests, and the mutants |
| [PRIVACY.md](PRIVACY.md) | What a file should and should not contain |
| [LIMITATIONS.md](LIMITATIONS.md) | What 0.1 does not do |

## Related work

- **FOAF** (Friend of a Friend, 2000), where this started. A FOAF file
  describes a person and links to the people they know, in RDF, usually
  published on the web. WHOM.md keeps the file per person and the links
  between files (see [Files link into a graph](#files-link-into-a-graph)).
  It adds what FOAF didn't cover: your history with someone, what's open
  between you, and what you've agreed. It's Markdown, and it stays private.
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
