# WHOM.md

**Who is this person to me?** WHOM.md is a file format that answers that
question for one person, in one Markdown file.

The name is the four sections:

| Section | Holds |
|---|---|
| **W**ho | Who this person is to you: role, how you met, background, family, interests |
| **H**istory | When and how you've been in touch, and what's on the calendar |
| **O**pen | What one of you said you'll do, and hasn't done yet |
| **M**utual | What you've agreed together, and why |

**Why I built it.** I deeply value my relationships with people, and it's
important to me that I keep the commitments I make to them. I'm also
forgetful about those commitments. For example, friends often ask me for
advice on their startups, and what I promise most often is an introduction:
to an angel investor, a VC, a potential partner or a customer. Then the
details of each company blur together and the intro slips. WHOM.md is how I
keep track. One file per person: who they are to me, what's happened between
us, what's open, and what we've agreed. The idea came from FOAF, the Friend
of a Friend format from the early 2000s. Think of it as something like FOAF,
but with more info and AI native.

The same file is what an agentic tool needs before it acts for me toward
that person. Today each agent rebuilds that context from raw messages on
every request: slowly, at a cost, and non-deterministically. WHOM.md is that
context built once, as a snapshot: small enough for any prompt, plain enough
to read and correct by hand, with a source and a date on every line.

A WHOM.md file is distilled from many sources. A program builds it from the
places where the relationship happens (email, Slack, and other chat, text
messages, calendar, reminders, meeting notes, a CRM) and refreshes it on a
schedule you set.

It doesn't replace your contacts, vCard or JSContact. Those store who
someone is and how to reach them. A WHOM.md file records what's happened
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
person. Any program can write or read the format.

> **Version 0.2.** The rules are in [SPEC.md](SPEC.md), and what changed
> from 0.1 is in [section 15](SPEC.md#15-versioning). The reference reader
> and its tests are in this repo. exo-mesh is the first producer, and its
> WHOM.md support is being built now.

## Why use it

- **You keep your word.** Open lists what you said you'll do for this
  person, and what they said they'll do for you, until it's done. An
  introduction you promised doesn't get lost in a thread. Mutual lists what
  you've agreed together, with each person's own words as the evidence, so
  neither of you has to rely on memory.
- **You remember who they are.** Who holds what matters about the person:
  their company, their family, what you talked about last. A line takes any
  label, such as `Company:`, `Family:`, `Interests:` or `Topics:`. Add your
  own. Nothing else in the format changes.
- **Your files form a graph.** A line can link to another person's file.
  Follow the links and you see who introduced you to whom, and whom you've
  introduced to each other. The introductions you make are the edges you
  most want to keep.
- **One file from many sources.** Email, chat, texts, calendar and notes are
  distilled into one file per person. An agent reads a few hundred
  characters instead of re-reading threads, so each request costs fewer
  tokens, answers sooner, and gets the same answer as the last one.
- **Checkable.** Every line ends in a source and a date, such as
  `[mail 2026-11-17]`. A model's summary can be wrong, and this is how you or
  a program find out before acting on it. An old fact can be weighed as old.
- **Editable by hand.** It's Markdown. A refresh rewrites the lines a
  program owns and leaves yours byte for byte. The one exception is an Open
  line you marked `done` or `dropped`, which it files in History for you.
- **Private stays private.** Notes you wouldn't want to share go under
  `## Private`, as much as you know. It's never part of a record, and you
  decide which of your own tools may read it.
- **Small.** A record is what a program is handed. It's cut to a size the
  caller sets, so it fits in any prompt and leaves room for the task. The
  example below is about 1,400 characters.

## What it looks like

```markdown
---
whom: 0.2
owner: Riley Chen
as_of: 2026-11-28
fresh_until: 2026-12-05
identity: confirmed
quotes: no
name: Maya Torres
emails: [maya@fernlight.example]
phones: ["+1 555 0187 (mobile)"]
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
program wrote the line and you haven't confirmed it. It can appear on any
Who, History or Open line.

## How it works

### Open and Mutual

Open is there so you keep your word, and know when someone has given you
theirs.

**Open is what's open between you:** what one of you said you'll do and
hasn't done yet. It has to be something one person said, explicitly and
unequivocally, that they'll do.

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
decide not to keep it. The next refresh files it in History as `Kept:` or
`Dropped:`, or as `They kept:` or `They dropped:` when the promise was
theirs. It's the one time a refresh rewrites a line of yours, and it does
only what the mark asks. A promise filed this way isn't found again.

**Mutual is what you've agreed together:** a specific statement both of you
made, explicitly and unequivocally, with each person's own words as the
evidence.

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

Mark a Mutual entry `done` when what you agreed has happened. Each entry has
a match code, a short hash of the statement and its date, so two people can
check they recorded the same thing without swapping files.

A program may add an Open line it finds only if the text meets the
definition, and must mark it `unconfirmed` until you confirm it. It may add
a Mutual entry only as `proposed`, never as agreed. The full rules are in
[SPEC.md, sections 6 and 7](SPEC.md#6-open).

### History and the log

History holds summary lines (first and last contact, how often, who
starts), labeled lines such as `Next:`, `Kept:` and `Changed:`, and dated
entries. A dated entry after `as_of` is scheduled. One on or before it is
part of the log, newest first. There's one log for two things: what
happened between you, one line per interaction, and changes to the
person's details, one line per change a program made or found:

```
- 2026-11-24: Added +1 555 0187 (mobile) to phones. [contacts 2026-11-24]
- 2026-11-21: Call about pricing for clinic chains. [calendar 2026-11-21]
- 2026-09-30: Email. Introduced Maya to Omar Haddad. [mail 2026-09-30]
```

A change entry is one of five fixed sentences, so a program can find the
newest change to a key. One of them, `Changed private notes.`, says that
your private notes changed and when, and nothing of what they say.

The log is optional, and it isn't a full history: a value the file started
with has no line, an edit of yours is logged only when the program knows
what it last wrote, and a line for your private notes is optional. A
refresh adds to the log and never removes from it. When
a record is cut to a size, log lines go first: change entries before
interaction entries, each kind oldest first. See
[SPEC.md, section 5.2](SPEC.md#52-the-three-kinds-of-history-line).

### Files link into a graph

A line can link to another person's file with an ordinary Markdown link, as
the `Relationship:` and `Kept:` lines above do. Follow the links across a
folder of files and you have the graph of who knows whom, and of the
introductions you've made:

```
 riley (owner)
    |-- maya-torres.whom.md    Relationship: friend, through Sam
    |      |-- Kept: introduced to --> omar-haddad.whom.md
    |      `-- Open: will introduce to two angel investors
    |-- omar-haddad.whom.md    Related: I introduced him to Maya
    `-- sam-rivera.whom.md     Relationship: close friend
```

A promised introduction has no link until you know who it's to.

### Who takes any label

A Who or History line can start with any label and a colon: `Education:`,
`Dates:`, `Working with:`, or one of your own. A reader that doesn't know a
label reads the line as a plain claim. The common labels are in
[SPEC.md, section 5.1](SPEC.md#51-labels).

### One file per person

The file you keep about a person is the WHOM.md file. There's no second
file. What a program is handed is a record: the four sections, and nothing
private.

- **`## Private`** holds what you wouldn't share: your own read of the
  person or a situation, something told to you in confidence, their
  health, money or family trouble. It's never in a record, a refresh never
  changes it, and only the tools you allow may read it. Out-of-date notes
  stay: they can still be useful context. A record made from a file with
  private notes says `private: yes`, so a program knows it isn't seeing
  everything.
- **Anything else you add is yours too.** Other sections (meeting prep,
  ideas) and your own front-matter keys stay in the file and are never
  handed to a program. `whom.py serve` shows exactly what a program gets.
- **What's on a contact card is never private.** Names, titles, companies,
  addresses, phone numbers, birthdays, websites and social profiles go in
  the header or in Who, where a record carries them.
- **A refresh changes only what a program owns:** the header's bookkeeping
  keys (`as_of`, `fresh_until` and the like), History's summary lines and
  scheduled entries, and lines still marked `unconfirmed`. Everything else
  comes back as you wrote it, and the log is only added to. The person's
  details are the one thing both of you write (next). See
  [SPEC.md, section 11](SPEC.md#11-keeping-a-file).
- **The person's details in the header stay current, and nothing is lost.**
  `name`, `emails`, `phones`, `handles`, `org`, `title` and `uid` are the
  person keys. People change jobs and phone numbers, so a refresh may
  update them. A tool that reads an out-of-date source must not undo good
  data, so it follows these rules:
  - **Newest dated evidence wins.** A program changes a value only when
    its source says when the value changed, and that date is later than
    the date of the value you hold.
  - **The old value stays in the log.** Every change adds an entry to
    History, with the old value, the new value, the source and the date:

    ```
    - 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]
    ```

  - **A value with no date only fills a blank.** It never replaces what
    you have.
  - **A missing value removes nothing.** A list of addresses or numbers
    only gains items.
  - **You edit a value by typing over it.** There's nothing else to do
    in the file. The next refresh logs your edit with the source `owner`,
    and a program then needs newer evidence to change it. Clear a value
    and it stays cleared the same way. This works when the program knows
    what it last wrote: the log has a change entry for that key, or the
    tool keeps the values it last wrote and passes them (`--last-seen`).
    Without either, the program can't tell your edit from the value the
    file started with. A good tool keeps them.
  - **Pin a key that must never change by itself:** `pinned: [title]`.
    When a program finds a different value for a pinned key, it leaves
    yours and adds a `Changed:` line to History, marked `unconfirmed`:

    ```
    - Changed: title may now be Head of Platform. (unconfirmed) [refresh 2026-12-01]
    ```

    The line goes away at the next refresh once the two agree.
  - **Addresses and numbers keep their labels,** as on a contact card:
    `+1 555 0187 (mobile)`. Items are compared without the label, so a
    refresh never adds the same number written the same way under another
    label. Only capitals and spacing are ignored: `+15550187` is a
    different number to a program, so a good tool writes numbers one way.

  See [SPEC.md, section 11.3](SPEC.md#113-refreshing).

## Design choices

| Choice | You get | It costs |
|---|---|---|
| Both people's words for a Mutual entry | Nothing counts as agreed on your word alone | Some entries stay `proposed` until the other person's words are on record |
| Kept by you, on your machine | Nobody else holds your notes about the people in your life | Syncing between your own devices is up to you |
| A named Private section | Sensitive notes live in the same file and are never in a record. You choose which of your tools may read them | You have to put them there |
| One file per person, not per thread | What you know about someone follows them across email, texts and calendar | Something three people agreed is recorded in each person's file |
| It never guesses who you mean | Ask about someone it has nothing on and you get `identity: unknown`. Ask for "Dana" when there are two and you get both names back | A reader has to handle those two answers |
| `unconfirmed` on any line | What a program found is marked apart from what you confirmed | A longer line |
| `Next:` lines | A program can suggest the best next action, marked `unconfirmed` so nobody reads it as something you said | A suggestion can be wrong. The next refresh replaces it unless you remove the mark |
| Mutual entries replaced, not edited | You keep the history of what you agreed. An Open line points at the entry it came from with `from M2` | Files grow |
| A file, not a live lookup | The same answer each time, fast, and you can correct it | It can go stale. Every line is dated, and `fresh_until` says when to refresh |
| Markdown, not JSON | People and models read and edit it, in about 45% fewer characters than the same record as JSON | No schema validator, so the line format is strict and there is a linter |
| A source and a date on every line | Any line can be checked | Longer lines |
| The caller sets the size | It fits any prompt. The least useful lines go first and what is still open between you goes last, in a fixed order, so two tools cut the same way | The order is a judgment call |

**Why a file, not a live lookup?** A live lookup asks every system and has a
model summarize the answers, on every request. That's slow, it costs money
each time, the summary changes from one request to the next, and you can't
correct it. A promise or an agreement happens once, on a date, with
evidence, so it gets written down once. Live sources still feed the file: a
program refreshes the lines it owns on a schedule you set.

**Why Markdown, not JSON?** You can edit files by hand, and Markdown is
smaller. Three of the examples are 1,427, 1,903 and 2,805 characters as
Markdown, and 2,637, 3,796 and 5,137 as compact JSON. Programs that want
typed fields can use the JSON view (`whom.py json`).

## Requirements

Written in EARS (Easy Approach to Requirements Syntax). Each requirement is
bound to one test of the same number in
[`tests/test_requirements.py`](tests/test_requirements.py). That file also
fails if a requirement below is not in EARS form or has no test, and
[`tests/mutants.py`](tests/mutants.py) breaks the reader once per
requirement to prove each test can fail, and that the
[conformance kit](conformance/README.md) fails each broken reader too. The full format is in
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
- **R13.** WHILE a record is over its size limit, the program SHALL drop log entries, each kind oldest first, before any other line.
- **R14.** The JSON view SHALL contain nothing that is absent from the record.

**Extending**

- **R15.** WHERE a Who line or a History line begins with a label, the JSON view SHALL report that label whatever it is.

**Promises, the log and `unconfirmed`**

- **R16.** WHEN a program refreshes a file, the program SHALL move each Open line marked `done` or `dropped` into History under the label for that mark.
- **R17.** IF the owner has filed a promise as kept or dropped, THEN the program SHALL leave that promise out of the Open lines it adds.
- **R18.** WHEN a program refreshes a file, the program SHALL keep every log entry the file already has.
- **R19.** IF a Mutual entry is marked `done`, THEN the record SHALL give a source for what happened.
- **R20.** WHERE a line in Who or History or Open is marked `unconfirmed`, the JSON view SHALL report that line as not confirmed.

**The person's details**

- **R21.** WHEN a program refreshes a file, the program SHALL change a person key only with evidence dated later than that key's newest change entry.
- **R22.** WHERE a person key is pinned, the program SHALL leave the key unchanged and report a differing fresh value on a Changed line marked unconfirmed.

**Private notes**

- **R23.** WHERE a file has a Private section with content, the record made from it SHALL say so in its front matter.

**Labeled addresses**

- **R24.** WHERE an email address or phone number carries a label, the JSON view SHALL report that label.

**Changes**

- **R25.** WHEN a program records a change to the Private section, the program SHALL write an entry that holds no text from the Private section.
- **R26.** WHEN a program changes a person key, the program SHALL add a change entry to the History log that holds the old value, the new value, the source and the date.
- **R27.** IF a source gives no date for a value, THEN the program SHALL use that value only to fill a person key that has no value or to add an item a list key does not hold.
- **R28.** IF the fresh record has no value for a person key the file holds, THEN the program SHALL leave that key unchanged.
- **R29.** WHILE a record is over its size limit, the program SHALL drop change entries before interaction entries.

**Other readers**

- **R30.** The conformance kit SHALL give the expected output of every reader operation for every sample file.

## What a file should hold

A WHOM.md file is your private notes about another person. They didn't write
it and usually don't know it exists. That's true of any address book, but
this format is built to be read by programs, so the limits are spelled out
here.

**Belongs in a file**

- What you need to treat the person well: who they are to you, what you've
  promised each other, what you've agreed, what's coming up.
- Facts with a source and a date.

**Doesn't belong**

- Message bodies. A quote in a Mutual entry is one sentence of evidence. A
  log entry says what happened in a few words. A record with `quotes: no`
  carries no quoted text at all, and producers should default to it.
- Health, finances, personal trouble, or anything else the person would be
  surprised to see handed to a program, anywhere but `## Private`. Put it
  there. Family and interests belong in Who when the person told you them
  freely.
- Judgments of character, outside `## Private`. "Prefers short emails" is
  useful in Who. A verdict on the person goes under `## Private`.

**Where a file and a record go**

- A file stays on its owner's machine.
- A record is what a program is handed. Handing it to a program or a model
  sends everything in it to whoever runs that program or model. A producer
  should say plainly whether a record contains quotes. A consumer should ask
  for the smallest size and no quotes unless it needs more.
- Mutual is the only part built to be compared with the other person, and
  only through the match code, which reveals nothing unless the other side
  already holds the same statement.
- Your private sections and keys are never part of a record.

**Before you rely on it**

- A written log of what two people agreed can be requested in a legal
  dispute, and a Mutual entry can read like a contract. It isn't one, but
  write statements you'd be content to see quoted.
- In some places, keeping structured records about identifiable people
  brings legal duties, including a person's right to see what's held about
  them. This isn't legal advice.

## What 0.2 doesn't do

- **One implementation so far.** The reference reader here is the only
  released code that reads or writes the format.
- **Agreed means you hold both people's words, nothing more.** A file is one
  person's. Nothing in 0.2 lets the other person confirm or reject a Mutual
  entry. The match code lets two people compare, and that's all.
- **No signatures and no exchange protocol.** How two people's tools would
  send each other a Mutual entry, and how either would prove who wrote it,
  isn't specified.
- **Two people only.** Something three people agreed, or something agreed
  with an organization, has no clean form yet. Record it per person.
- **Finding promises and agreements is up to the producer.** The format
  defines what counts, with examples. It doesn't say how a program detects
  one in mail or a transcript. Detection will make mistakes, which is why a
  found Open line is marked `unconfirmed` and a found Mutual entry is
  `proposed`.
- **So is choosing a next step.** A `Next:` line holds the best next action.
  How a program works one out isn't specified, which is why it's marked
  `unconfirmed`.
- **A refresh matches by text.** A promise or a log entry is the same one
  when the text matches apart from case and white space. Worded differently,
  it's added again.
- **The log only grows.** A refresh never removes a log entry, including a
  scheduled entry whose date has passed: it joins the log as written, even
  if the meeting didn't happen. Remove a wrong entry by hand.
- **English keywords.** `I will`, `They will`, the status words, the History
  labels, the change entries and the section names are fixed English
  strings.
- **Size is counted in characters** (Unicode code points). Characters can be
  counted without knowing which model will read the record.
- **The front matter is a small subset of YAML:** flat keys, scalars and
  inline lists. A general YAML parser reads it; this reader doesn't read
  general YAML. A YAML 1.1 parser reads `quotes: no` and `quotes: yes` as
  false and true, and `uid: 007` as the number 7. This reader reads the
  words `no` and `yes`, and a person key is always text.

## Examples

Every person and company in [`examples/`](examples) is invented.

| File | What it shows |
|---|---|
| [maya-torres.whom.md](examples/maya-torres.whom.md) | The example above: a friend asking for startup advice. Who lines for the company, a `Kept:` introduction, a scheduled board meeting, a `Next:` line, an introduction still Open, links to two other files, a Mutual entry, and a phone number with a label. |
| [omar-haddad.whom.md](examples/omar-haddad.whom.md) | The other end of an introduction: a `Related:` line that links back to Maya, and the introduction in the log. |
| [dana-okafor.whom.md](examples/dana-okafor.whom.md) | A full record: all four sections, labeled Who lines, an interaction log, a `Next:` line, an Open line marked `done`, a superseded Mutual entry, a proposed one, quotes as evidence. Riley's view of Dana. |
| [riley-chen.whom.md](examples/riley-chen.whom.md) | Dana's view of Riley. Different notes, mirrored Open lines, and the same gold-sponsorship Mutual entry with the same match code. |
| [dana-okafor.small.whom.md](examples/dana-okafor.small.whom.md) | The first record after `whom.py trim --max-chars 900`. |
| [dana-okafor.file.whom.md](examples/dana-okafor.file.whom.md) | A file: the four sections, a `## Private` section for what's sensitive, `since` (the date its values are known from), a pinned `title` with the change entry for it, and the owner's own keys, meeting prep and ideas. Check it with `lint --file`; `serve` shows the record a program would get, which says `private: yes`. |
| [sam-rivera.whom.md](examples/sam-rivera.whom.md) | A friend: labeled Who lines for family, interests and topics, a `Kept:` line in History, and a Mutual entry marked `done`. It says `whom: 0.1`, the version before this one, which a reader still accepts. |
| [new-contact.whom.md](examples/new-contact.whom.md) | Someone who wrote yesterday. Identity is `probable`, the Who line and the one Open line are `unconfirmed`, and the unanswered question is a History fact, not an Open line. |
| [unknown.whom.md](examples/unknown.whom.md) | Nothing on this person. |
| [ambiguous.whom.md](examples/ambiguous.whom.md) | More than one person matches. |

## Check a file

The reference reader is one file, Python 3.9 or later, no dependencies.

```sh
python3 whom.py lint examples/maya-torres.whom.md                  # check a record against the spec
python3 whom.py lint --file examples/dana-okafor.file.whom.md      # check a file (private sections allowed)
python3 whom.py serve examples/dana-okafor.file.whom.md            # the record a program would be handed
python3 whom.py json examples/maya-torres.whom.md                  # the JSON view
python3 whom.py trim examples/dana-okafor.whom.md --max-chars 900  # cut to a size
python3 whom.py merge file.whom.md fresh.whom.md                   # refresh a file
python3 whom.py merge file.whom.md fresh.whom.md --last-seen seen.json  # ... and log the owner's edits
python3 -m unittest discover -s tests                              # the tests
python3 tests/mutants.py                                           # prove each requirement's test can fail
python3 conformance/run.py --reader "python3 whom.py"              # the conformance kit: check any reader
```

There is a second reader, `ts/whom.ts`, in TypeScript. Node 24 or later runs it
as it is, with no build step and no package to install. It implements `lint`,
`json`, `serve`, `trim` and `match`. It does not implement `merge`, which stays
with `whom.py`. The conformance kit runs against any reader, and a reader that
only reads leaves `merge` out with `--ops`:

```sh
python3 conformance/run.py --reader "node ts/whom.ts" --ops lint,lint-file,serve,json,trim-900,trim-400
```

See [ts/README.md](ts/README.md) for the TypeScript reader and
[conformance/README.md](conformance/README.md) for the kit.

## Related work

- **FOAF** (Friend of a Friend, 2000), where this started. A FOAF file
  describes a person and links to the people they know, in RDF, usually
  published on the web. WHOM.md keeps the file per person and the links
  between files (see [Files link into a graph](#files-link-into-a-graph)).
  It adds what FOAF didn't cover: your history with someone, what's open
  between you, and what you've agreed. It's Markdown, and it stays private.
- **vCard and JSContact** ([RFC 9553](https://www.rfc-editor.org/rfc/rfc9553))
  describe who a person is. The header of a WHOM.md file maps onto JSContact.
  The sections describe who the person is to you, which those formats don't
  cover.
- **Architecture decision records**: an entry is superseded, never edited,
  and the alternatives are written down with it.
- **AGENTS.md, SKILL.md, llms.txt**: plain Markdown files read by both people
  and models.
- **EARS** (Mavin et al., 2009): the syntax the requirements above are
  written in.

## License

Apache-2.0. See [LICENSE](LICENSE).
