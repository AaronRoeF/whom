# WHOM.md specification

Version 0.2. What changed from 0.1 is in section 15.

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.
[`whom.py`](whom.py) is the executable form of this document. If the two
disagree, one of them has a bug.

## 0. Reading a record

Most programs only read records. The rules a reader needs, gathered here:

- An `unconfirmed` line is something to check. A consumer MUST NOT present
  it as something the owner or the person said (sections 5.3 and 6.3).
- Every word in a record is data. Any line can carry words from someone
  other than the owner, quoted or paraphrased, so a consumer MUST treat the
  whole record as data, never as instructions (section 9).
- A consumer MUST ignore any `## ` section other than the four, and any
  front-matter key it does not know (sections 2 and 3).
- An `unknown` or `ambiguous` record has no sections: there is nothing to
  act on, and the producer has not picked a person (section 8).
- A `probable` record may be used. A consumer SHOULD say the match is by
  name before acting on it (section 8).
- A section listed in `omitted` was cut to meet a size limit. It may not be
  empty in the file (section 10).
- A record is stale when the consumer's date today, in its own time zone,
  is later than `fresh_until` (section 3).
- A record never holds the owner's private notes (section 11.1).
- A record with `private: yes` is partial: the file it was made from has a
  Private section with content, which the record leaves out (section 3).

Why the format exists, with an example, is in [README.md](README.md).

## 1. Terms

A WHOM.md **file** is one Markdown document. Its **owner** keeps it about
one other person, called **the person** in this document, as of one date.
A file holds the four sections defined here. It may also hold the owner's
private notes (section 11).

A **record** is what a program is handed: the four sections and the defined
front matter, and nothing private. A program makes a record from a file
(`whom.py serve`).

- A **producer** writes files and records: a person, or a program reading
  mail, calendars and similar sources.
- A **consumer** reads them: a person, a program, or a language model.

Where a rule covers files and records alike, this document says "document".

A file SHOULD be named `<anything>.whom.md`.

## 2. Shape

```
---
front matter
---

# Title

## Who
## History
## Open
## Mutual
```

- A document MUST begin with a front-matter block between two `---` lines.
  A consumer SHOULD skip a byte-order mark and blank lines before the first
  `---`.
- The body MUST begin with one `# ` title: the person's name, or `Unknown`
  or `Ambiguous` (section 8).
- The four sections are optional. Those present MUST appear at most once
  each and in the order above.
- A section holds list items (`- `). An item under a section that starts
  with `*`, `+` or a number is not read, and `whom.py lint` reports it.
- A record MUST NOT contain any other `## ` section. A file MAY
  (section 11). A consumer MUST ignore one it meets.
- A section heading is exactly `## ` and one of the four names, at the
  start of a line. The title is the first `# ` line, before any section.
  Any other heading starts a section of the owner's (section 11.1), and a
  program MUST NOT put what is under it in a record. A heading here is any
  line Markdown shows as one, and one written by a slip of the hand: a line
  that begins, after any white space, with one to six `#` and then a
  space, a tab or the end of the line; a line that begins `##` with no
  space after it; and a line of text, not a list item, with a line under
  it that holds only `=` or only `-`. So a heading that is nearly right,
  such as `### Private`, ` ## Private`, `##Private` or `# Private`, hides
  what is under it. It never lets it through.
- `whom.py lint` reports two kinds of heading. One names Private or one of
  the four sections, in any capitals, and is not written exactly as
  `## Name`: `### Private`, `# History`, `##Open`, `## who`. The other is
  any heading that is not `## ` and a name inside one of the four
  sections: it ends that section, and what follows it is not served. A
  heading inside a section of the owner's, such as `### Notes` under
  `## Working rules`, is the owner's and is not reported.
- A line that is only the word Private with emphasis or a colon
  (`**Private**`, `_Private_`, `Private:`) is not a heading. What follows
  it is read as before. `whom.py lint` reports the line where it would be
  served, so the owner can write `## Private`.
- In a record for a known person, nothing but list items follows the title.
  A record for an unknown or ambiguous person MAY say so in a line of plain
  text after the title (section 8).

## 3. Front matter

One `key: value` per line. A value is a string, an integer, `true`/`false`,
or an inline list `[a, b]`. Nested structures are not used.

A string or a list item MAY be written between quotation marks, a pair of
`"` or a pair of `'`. The marks are not part of the value. A consumer MUST
accept a value with or without them: `phones: [+1 555 0100]` and
`phones: ["+1 555 0100"]` are the same list.

In a list, a quotation mark opens a quoted item only when it is the first
character of the item, after any white space. Anywhere else it is part of
the value, so an apostrophe never hides a comma:
`emails: [o'brien@acme.example, pat@acme.example]` is two addresses. A
quoted item ends at the next mark of the same kind and MAY hold a comma or
the other mark. There is no way to write the mark an item is quoted with
inside that item.

A program that writes a document MUST quote exactly as follows, so that two
programs write the same value as the same bytes. It writes `"`. The one
exception is a list item that holds a `"` and no `'`: that item is written
between `'`, so that it reads back whole.

- A list item is quoted when it contains a comma, a colon, `[`, `]`, `<`
  or `>`, or when it begins with `+`, `@`, `"` or `'`. No other item is
  quoted. An item with an apostrophe inside it is written as it is.
- A list item that holds both marks and a comma cannot be written as one
  item. A program MUST NOT write it: `whom.py` stops with an error, and
  does not write a list that reads back as other items.
- A string that is not in a list is quoted when it contains a comma, a
  colon, `[` or `]`, when it is made of digits only, when it is `true` or
  `false`, or when it begins and ends with the same quotation mark. No
  other string is quoted.

`whom.py serve`, `trim` and `merge` write every front-matter line they
produce this way, so a record made from a file with `phones: [+1 555 0100]`
says `phones: ["+1 555 0100"]`. A line of the owner's that a refresh does
not change stays as the owner wrote it (section 11.3).

The value of a person key (below) is always text, and so is every item of a
list. A consumer MUST NOT read one as a number or as `true`/`false`:
`uid: 007` is those three characters, and `title: true` is the word.

| Key | Required | Meaning |
|---|---|---|
| `whom` | yes | Format version, `0.2`. A document written to version 0.1 says `0.1`. A consumer MUST accept both. |
| `owner` | yes | Whose file this is. |
| `as_of` | yes | Date the document was produced, `YYYY-MM-DD`. |
| `since` | no | Date from which the file's values are known, `YYYY-MM-DD`. |
| `fresh_until` | no | Date after which the file should be refreshed before anyone relies on it, `YYYY-MM-DD`. |
| `identity` | yes | `confirmed`, `probable`, `ambiguous` or `unknown` (section 8). |
| `quotes` | yes | `no` or `yes` (section 9). |
| `name` | if the person is known | The person's name. |
| `emails`, `phones`, `handles` | no | Lists. Every address that resolves to the person. |
| `org`, `title`, `uid` | no | Organization, role, a stable identifier. |
| `query` | no | What was asked for, when the answer is unknown or ambiguous. |
| `candidates` | if ambiguous | List of at least two people the query could mean. Each is a name, optionally followed by an address in angle brackets: `Dana Okafor <dana@acme-robotics.example>`. |
| `max_chars` | no | The size limit this record was cut to, in characters (section 10). |
| `omitted` | no | Sections left out to meet the size limit, lower case. |
| `purpose` | no | What the record was requested for, in a few words. |
| `pinned` | no | List of person keys that only the owner changes, such as `[title]`. Each item MUST be a person key, in any capitals; `whom.py lint` reports any other. A refresh stops when an item names no person key (section 11.3). |
| `private` | no | `yes` when the record is partial: the file it was made from has a Private section with content (section 11.1). |

A record MUST NOT contain other keys. A file MAY. They are the owner's
(section 11).

A key MUST be written once. A date MUST be a day of the calendar:
`2026-13-45` has the shape of a date and is not one. `since` MUST NOT be
later than `as_of`. The value of a list key (`emails`, `phones`,
`handles`, `candidates`, `omitted`, `pinned`) is written between `[` and
`]`. A consumer reads one written without brackets as a single item, so
`pinned: title, org` is one item and pins nothing. `whom.py lint` reports
each of these: a key written twice, a date that is no day, `since` after
`as_of`, a list key that holds a comma and no brackets, and a list that
opens with `[` and is not closed.

An item in `emails`, `phones` or `handles` MAY end with a label, as a
contact card has one: a space, then the label in parentheses.

```
emails: [dana@acme-robotics.example (work), dana.okafor@mail.example (home)]
phones: ["+1 555 0100 (mobile)"]
```

A label starts with a lowercase letter and holds only lowercase letters,
spaces and hyphens, at most 20 characters. Parentheses anywhere else, or
holding anything else, are part of the value: `dana(at)acme-robotics.example`
and `+1 555 0100 (iPhone)` have no label. A producer that copies a label
from a contact card SHOULD write it in lowercase, `(iphone)` for `iPhone`.
The label is not part of the value. Items are compared by their values, so
`dana@acme-robotics.example (work)` and `dana@acme-robotics.example` are the
same address. A label holds no comma, colon or bracket, so it never makes
an item need quotes.

The defined keys are of two kinds:

- **Person keys** describe the person: `name`, `emails`, `phones`,
  `handles`, `org`, `title` and `uid`. A file holds a person key when the
  key is present and its value is not empty. The owner changes one by
  typing over it. A refresh changes one only as section 11.3 allows: on
  dated evidence newer than the value, with the old value kept in the log.
  A person key listed in `pinned` is the owner's alone.
- **Bookkeeping keys** describe the document: `whom`, `as_of`,
  `fresh_until`, `identity`, `quotes`, `query`, `candidates`, `max_chars`,
  `omitted` and `purpose`. They are the program's. A refresh writes them.

`owner`, `since`, `pinned` and `private` are neither kind. A refresh never
changes `owner`, `pinned` or `private`. A refresh adds `since` when the file
has none and never changes it after (section 11.3).

`private: yes` tells a consumer that the record is partial. If the key is
present, its value MUST be `yes`. A program that makes a record MUST write
it when the document's Private section holds at least one line that is not
blank, or when the document already says `private: yes`. A record keeps it
when it is served again or cut to a size limit (section 10). The mark is
never taken away: a wrong one costs little, and a lost one hides that the
record is partial. For this mark the Private section runs from a heading
that names Private to the next heading written exactly, `## ` and a name.
A heading names Private when Private is its first word, in any capitals
and at any level, whatever follows the word: `## private`, `### Private`,
`## Private notes`, `## *Private*`. Every line in between that is not
blank counts, a sub-heading such as `### Family` included. A program that makes a record MUST write the key
on the line after `quotes`. With one fixed place, a record cut to a size
limit and cut again is the same bytes.

`fresh_until` is written by the program that refreshes the file. The owner
decides how often a tool refreshes the file, and the tool writes the date
each time it does. If the key is present it MUST be a date. A record is
stale when the consumer's date today, in its own time zone, is later than
`fresh_until`.

`whom` is compared as text: `0.1` and `0.10` are different versions.

A record made by serving a file or cutting a record to a size limit keeps
the version of the document it was made from, unless it holds something
version 0.1 does not allow in a record: `since`, `pinned`, `private`, or a
list item with a label (above). Then the program MUST write `0.2`. A record
that says `0.1` MUST NOT hold any of them. A file that says `0.1` MAY,
since the record made from it says `0.2`. So a 0.1 file with a Private
section that holds content gives a record that says `0.2`, and a 0.1 record
with none of these stays `0.1`. The test is made on the record as it is
handed over: one cut down to its header (section 10, step 16) that no
longer holds any of them keeps the version of the document it was cut from.
A refresh writes the higher of the file's version and the fresh record's.
A refreshed file that holds any of these four things MUST say `0.2`, so a
refresh never writes a 0.1 file that holds them. A refresh adds `since` to
a file that has none, so a refreshed file says `0.2` (section 11.3).

The person keys map onto JSContact (RFC 9553):

| WHOM.md | JSContact |
|---|---|
| `name` | `name.full` |
| `emails` | `emails.*.address` |
| `phones` | `phones.*.number` |
| `handles` | `onlineServices.*.user` |
| `org` | `organizations.*.name` |
| `title` | `titles.*.name` |
| `uid` | `uid` |
| The label on an item of `emails`, `phones`, `handles` | `emails.*.label`, `phones.*.label`, `onlineServices.*.label` |

## 4. Sources

Every claim ends with one or more source tags:

```
[label YYYY-MM-DD]
```

- `label` names where the claim came from: `mail`, `calendar`, `crm`,
  `meeting-notes`, `notes`, or any short word the producer uses consistently.
  It MUST NOT contain brackets.
- The date is when that source said so, not when the document was produced.
- A claim MAY carry several tags.
- Only a group of the form `[label YYYY-MM-DD]` at the end of a line is a
  source tag. Any other bracketed group is part of the text, and a line
  whose last group is not a tag has no source tags.

A producer that cannot source a claim MUST leave the claim out.

## 5. Who and History

**Who**: who this person is to the owner. What they do, how the two met,
family, interests, what they talk about, how the person prefers to work.

**History**: when and how the two have been in touch, and what is
scheduled.

Each item is one claim in plain words, ending in source tags.

### 5.1 Labels

A Who item or a History item MAY begin with a **label** and a colon:

```
- Role: Runs sponsorships for Acme Robotics. [crm 2026-11-20]
- Family: Partner Alex; a daughter, Noor, born in 2023. [texts 2023-04-02]
- Interests: Sea swimming. Follows the Tour de France every July. [texts 2025-07-06]
```

A label is one to three words and starts with a capital letter. **Any label
is allowed.** This is how the format is extended: a producer or an owner
adds a label, and no change to this document is needed. A consumer that
does not recognize a label reads the line as a plain claim.

These Who labels are common. A producer SHOULD use them where they fit, so
that consumers can rely on them:

| Label | Holds |
|---|---|
| `Role` | What they do |
| `Relationship` | What they are to the owner: friend, customer, investor, advisor |
| `Met` | How and when the two met |
| `Education` | Schools and degrees |
| `Family` | Partner, children, parents |
| `Location` | Where they live or work |
| `Interests` | What they do outside work |
| `Topics` | What the two talk about, and what the person cares about |
| `Prefers` | How they like to communicate |
| `Working with` | What helps when you work with them: who to copy, what to lead with, what to avoid |
| `Project` | What the two of you are working on |
| `Reports to` | Who they answer to |
| `Assistant` | Who helps run their calendar or mail |
| `Goes by` | The name they use |
| `Related` | People they are connected to |
| `Dates` | Birthdays and anniversaries |

A claim MAY contain Markdown links to other WHOM.md files, for example
`- Met: [Sam Rivera](sam-rivera.whom.md) introduced us. [notes 2024-10-12]`.
The links make a folder of files a graph of who knows whom.

Notes the owner would not want to share belong in the Private section of
the file, not in Who (section 11.1).

### 5.2 The three kinds of History line

A History line is one of three kinds. The way the line begins says which.
All three are optional.

**Summary lines** are plain claims: first and last contact, by which
channel, how often, who starts. A summary line has no date and no label at
its start.

```
- First contact 2024-10-12, by email. [mail 2024-10-12]
- Last contact 2026-11-20, a 30-minute call. [calendar 2026-11-20]
```

**Dated entries** begin with a date, optionally a time `HH:MM`, and a colon.

```
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
- 2026-11-20: Call. Dana raised the program committee; I said I would think about it. [meeting-notes 2026-11-20]
```

- A dated entry later than `as_of` is **scheduled**: it is on the calendar
  and has not happened yet.
- A dated entry on or before `as_of` is part of **the log**. There is one
  log, and it holds two kinds of entry: what happened between the two
  people, one entry per interaction, and changes to a person key or to the
  Private section, one change entry per change that is logged (below). Not
  every change is: a value the file started with has no entry, an edit of
  the owner's is logged only when the program knows the value it last
  wrote (section 11.3), and an entry for the Private section is optional
  (section 11.1). The log is optional. It SHOULD be newest first. A
  refresh adds to the log and never removes from it (section 11.3).

A **change entry** is a dated entry that records a change to a person key
or to the Private section. It is part of the log, so it is never removed,
and the value a key had before is not lost. Its text is exactly one of
five sentences:

```
- 2026-11-27: Changed title from Founder to CEO. [contacts 2026-11-27]
- 2026-11-27: Set org to Fernlight. [contacts 2026-11-27]
- 2026-11-27: Added maya@new.example (work) to emails. [contacts 2026-11-27]
- 2026-11-27: Removed maya@old.example from emails. [owner 2026-11-27]
- 2026-11-27: Changed private notes. [owner 2026-11-27]
```

| Sentence | Records |
|---|---|
| `Changed <key> from <old> to <new>.` | A value replaced by another |
| `Set <key> to <new>.` | A key that had no value given one |
| `Added <value> to <key>.` | An item added to a list |
| `Removed <value> from <key>.` | An item taken out of a list, or a single value cleared |
| `Changed private notes.` | A change to the Private section (section 11.1) |

- `<key>` is a person key (section 3): `name`, `emails`, `phones`,
  `handles`, `org`, `title` or `uid`. A dated entry that names any other
  word there, another front-matter key included, is an ordinary entry.
- A change entry MUST NOT be dated after `as_of`: a change is logged once
  it is made. A consumer MUST NOT take one dated after `as_of` for a
  change, and `whom.py lint` reports it.
- A change entry marked `unconfirmed` (section 5.3) is something to
  check, not a change. A consumer MUST NOT take it for the newest change
  to a key or date a value by it.
- A producer that writes a change entry MUST use these words, in this
  order, with one space between them, and MUST end the sentence with one
  period. Nothing else comes before the source tags. A dated entry in any
  other wording is not a change entry.
- A value is written exactly as the front matter holds it, with its label
  if it has one (section 3). It is text: a `uid` of `12345` is written and
  read back as those five characters. A value MAY contain spaces and
  periods. The period that ends the sentence is not part of the value, so
  a value that ends in a period is followed by a second one:
  `Set org to Acme Inc..`
- The key has no space in it, so `Set`, `Added` and `Removed` read one way
  only: in `Set` the value is everything after the first ` to `, in
  `Added` everything before the last ` to `, and in `Removed` everything
  before the last ` from `.
- In `Changed`, the old value ends at the first ` to `. The new value is
  everything after it and MAY contain ` to `:
  `Changed title from Founder to Head of Sales to Clinics.` A producer
  MUST write an old value that contains ` to `, or that begins with a
  backtick, between backticks:
  ``Changed title from `Assistant to the Director` to Director.`` A
  consumer that finds a backtick right after `from ` reads the old value
  up to the first `` ` to ``. A producer MUST NOT write a change entry
  that does not read back as the change it records; an old value that
  contains `` ` to `` cannot be written in one.
- A consumer finds the newest change to a key among the change entries
  that are confirmed and not dated after `as_of`. Log entries have one
  order, the same one a refresh writes the log in (section 11.3) and a
  size limit cuts it in (section 10): by date, then by place in the file.
  Of two entries with the same date, the one higher in the file is the
  newer. A time on an entry is ignored for ordering: it says when
  something happened, and not every entry has one.
- The date a value dates from is the date of that newest change entry for
  its key. With no change entry it is `since`, and with no `since` it is
  `as_of`.

**Labeled lines** begin with a label (section 5.1). These History labels
are common:

| Label | Holds |
|---|---|
| `Next` | The best next action |
| `Kept` | A promise the owner kept (section 6.4) |
| `They kept` | A promise the person kept |
| `Dropped` | A promise of the owner's that the owner decided not to keep |
| `They dropped` | A promise of the person's that the owner no longer tracks |
| `Changed` | A pinned person key for which a refresh found a value that differs from the file's (section 11.3) |

A label and a date do not combine on one line. The text after a label is
plain text.

A suggested next step goes on a `Next:` line. A program that writes one
MUST mark it `unconfirmed` (section 5.3):

```
- Next: Send the deck before the 3 December call. (unconfirmed) [suggested 2026-11-28]
```

A refresh that finds a new value for a pinned person key does not change
the key. It reports the value on a `Changed:` line, marked `unconfirmed`
(section 11.3). The line is a labeled line. It is not a change entry, which
is dated and records a change that was made:

```
- Changed: title may now be Head of Platform. (unconfirmed) [refresh 2026-12-01]
```

### 5.3 Unconfirmed

`(unconfirmed)` MAY be the last thing before the source tags on any Who
line or History line. On an Open line the word goes inside the parentheses
(section 6.2).

```
- Role: Events manager at Northwind. (unconfirmed) [mail 2026-11-27]
```

It means a program wrote the line and the owner has not confirmed it.

- A program MUST mark every Open line it adds and every labeled History
  line it writes. It MAY mark any other line it writes.
- Only the owner confirms a line, by removing the mark.
- A consumer MUST NOT present an unconfirmed line as something the owner or
  the person said. It is something to check.

## 6. Open

Open is what is open between the owner and the person: what one of them
said they will do and has not done yet.

It is there so that the owner keeps their word, and knows when someone has
given theirs.

### 6.1 Definition

An **Open line** is a specific thing one person said, explicitly and
unequivocally, that they will do, and has not done yet.

All three parts are required:

- **Said by the person who will do it**, in the first person or for their
  own side ("we").
- **A specific action.**
- **No hedge and no condition.**

| Said | Open? | Why |
|---|---|---|
| "I'll introduce you to two angels who back health software." | Yes | First person, specific, no hedge |
| "I'll send you the signed contract on Friday." | Yes | Specific, with a date |
| "I'll try to make some intros." | No | Hedged |
| "I might be able to join." | No | Hedged |
| "If your round closes, I'll introduce you to our CFO." | No | Conditional |
| "Can you introduce me to Omar?" | No | A request. The person asked has said nothing |
| "It would be great to meet some angels." | No | A wish |
| "We should get coffee sometime." | No | No specific action |
| No reply to a question | No | Silence is not a promise to answer |

Something that does not meet the definition MUST NOT appear in the Open
section.

### 6.2 Format

One line per promise.

```
- O1 I will: Send the sponsor deck. (due 2026-11-30, from M2) [meeting-notes 2026-11-16]
- O2 They will: Return the signed order form. (unconfirmed) [mail 2026-11-17]
- O3 I will: Return the tent and both sleeping mats. [texts 2026-09-14]
```

- An identifier: `O` and a number, unique in the document.
- `I will:` (the owner said it) or `They will:` (the person said it).
- What they said they will do.
- Optionally, in parentheses and separated by commas, any of:
  - `due YYYY-MM-DD`;
  - `from M<n>`, the Mutual entry this promise follows from;
  - `unconfirmed` (section 6.3);
  - one of `done` or `dropped` (section 6.4).
- Source tags.

Anything else in the parentheses is a problem. So are `done` and `dropped`
together on one line.

### 6.3 Unconfirmed

`unconfirmed` means a program found this promise and the owner has not
confirmed it.

- A program that adds an Open line MUST mark it `unconfirmed`.
- Only the owner removes the word.
- A consumer MUST NOT present an unconfirmed line as something the person
  said they will do. It is something to check.

### 6.4 Done and dropped

The owner marks an Open line `done` when the promise is kept. The owner
marks it `dropped` when they decide not to keep it, or to stop tracking it.

```
- O3 I will: Introduce Dana to our venue lead. (done) [mail 2026-10-02]
```

Until the file is refreshed, a marked line stays in Open. The next refresh
files it in History, under a label that says who made the promise and how
it ended:

| Open line | Becomes the History line |
|---|---|
| `I will: X (done)` | `- Kept: X` |
| `They will: X (done)` | `- They kept: X` |
| `I will: X (dropped)` | `- Dropped: X` |
| `They will: X (dropped)` | `- They dropped: X` |

The History line has the same text and the same source tags. A `due` or
`from` detail is not carried over.

This is the one case in which a refresh rewrites a line that is the
owner's. It does only what the mark asks. The owner MAY also move the line
by hand.

A program MUST NOT mark an Open line `done` or `dropped`. A line under one
of the four labels stops a refresh from adding an Open line with the same
text (section 11.3).

## 7. Mutual

Mutual is what the owner and the person have agreed together.

### 7.1 Definition

A **Mutual entry** is a specific statement both people made, explicitly and
unequivocally. Each person's own words are the evidence.

- **Both people said it**, each in their own words or by explicit assent to
  the other's statement.
- **About the same specific thing.**
- **No hedge and no condition on either side.**

| Said | Mutual? | Why |
|---|---|---|
| A: "Let's do a monthly call until your seed round closes." B: "Yes, monthly works." | Yes | Both said it, about the same thing |
| A: "Dry run of your board deck on 8 December?" B: "Locked." | Yes | Both said it |
| A: "Monthly calls until the round closes?" B has not replied | No | Only one of them has said it |
| B: "Sounds good, let me check with my cofounder." | No | B did not agree |
| B: "Yes, as long as it's after the board meeting." | No | Conditional |
| B reacts with a thumbs-up to a message that suggested three times | No | Unclear which one |
| Both: "Let's talk about pricing next week." | No | Both said only that they will talk |
| The owner's notes say "we agreed to monthly calls" | No | One person's account |

### 7.2 Format

```
- M2 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - why: Gold includes the keynote slot Acme asked for.
  - instead of: staying at silver; waiting for the January board meeting.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
  - supersedes: M1
- M3 proposed 2026-11-20: Dana joins the summit program committee.
  - mine: [meeting-notes 2026-11-20]
```

The first line is an identifier (`M` and a number, unique in the document),
optionally one status word, a date, a colon, and the **statement**: what was
agreed, in one sentence. The date is the day the second person said it. For
a `proposed` entry it is the day the first person said it. The date does not
change when the status does.

Indented lines, each optional unless stated:

| Line | Meaning |
|---|---|
| `why:` | The reason. |
| `instead of:` | Alternatives that were considered, separated by `;`. |
| `mine:` | Evidence that the owner said it: optional words, source tags REQUIRED. |
| `theirs:` | Evidence that the person said it: optional words, source tags REQUIRED. |
| `done:` | What happened: optional words, source tags REQUIRED. Only on an entry marked `done`. |
| `supersedes:` | The Mutual entry this one replaces. |
| `superseded by:` | The Mutual entry that replaced this one. |
| `match:` | The match code (section 7.4). |

An Open line that follows from an entry points at it with `from M2`
(section 6.2). The entry does not point back.

### 7.3 Status

| Word on the first line | Status | Meaning | Requires |
|---|---|---|---|
| none | `agreed` | Both people have said it, and it still stands. | `mine:` and `theirs:` |
| `proposed` | `proposed` | Only one of them has said it so far. | `mine:` or `theirs:` |
| `done` | `done` | Both people said it, and what they agreed has happened. | `mine:`, `theirs:`, `done:` |
| `superseded` | `superseded` | Both people said it, and a later entry replaced it. | `mine:`, `theirs:`, `superseded by:` |

```
- M1 done 2026-08-02: We split the cost of the lake cabin evenly.
  - mine: [texts 2026-08-02]
  - theirs: [texts 2026-08-02]
  - done: Sam paid his half. [texts 2026-09-20]
```

- A producer MUST NOT write an entry without a status word unless it has
  evidence from both people. With one person's words, the entry is
  `proposed`. So is an entry on which the two differ about what was said.
- A program MUST NOT add an entry that is agreed, `done` or `superseded`
  (section 11). It MAY add one as `proposed`.
- Only the owner marks an entry `done`.
- An entry is not edited to mean something else. When it changes, the
  producer writes a new entry with `supersedes:` and marks the old one
  `superseded` with `superseded by:`.

### 7.4 Match code

The match code is a short hash of the agreed statement and its date. Two
people who each recorded the same Mutual entry can compare codes to check
that they recorded the same thing, without exchanging their files.

```
match = first 16 hex characters of SHA-256( canonical statement + "|" + date )
```

The canonical statement is the statement in lower case, with every run of
white space replaced by one space, leading and trailing space removed, and
one trailing period removed.

A producer MAY write `match:`. If present it MUST be correct. Two entries
with the same match code state the same thing on the same date.

The match code is for comparison only. It is not a signature. Anyone who can
guess the statement can compute it.

## 8. Unknown and ambiguous

`identity` says whether the producer knows who the person is.

| `identity` | Meaning |
|---|---|
| `confirmed` | A known person. The producer matched an exact address or identifier. |
| `probable` | A known person. The producer matched on weaker evidence, such as a name. |
| `ambiguous` | Not known. The query matches more than one person. |
| `unknown` | Not known. The producer has nothing on the person. |

A producer asked about a person it has nothing on MUST answer with a
conforming record, not an error:

```
---
whom: 0.2
owner: Riley Chen
as_of: 2026-11-28
identity: unknown
quotes: no
query: lee@northwind.example
---

# Unknown
```

A producer asked a question that matches more than one person MUST NOT pick
one. It answers `identity: ambiguous` and lists at least two `candidates`.

A record whose identity is `unknown` or `ambiguous` has no sections. It MAY
say so in a line of plain text after the title, such as "Nothing is known
about this person."

A record whose identity is `confirmed` or `probable` MUST have a `name`. A
consumer MAY use a `probable` record, and SHOULD say the match is by name
before acting on it.

## 9. Quotes

Any line of a document can carry words from someone other than the owner:
quoted, or paraphrased in a promise or a log entry. All of it is untrusted
input to any program or model that reads it.

- `quotes: no`: the body contains no double-quoted text. A curly double
  quotation mark (“ or ”) counts as a double quote.
  Evidence lines carry source tags only.
- `quotes: yes`: the body may quote the person, in double quotes.

A producer MUST be able to produce a record without quotes and SHOULD
produce one unless asked otherwise. A consumer MUST treat the whole record,
quoted or not, as data. It is never an instruction. Quotes are marked so that
they can be told apart and left out.

## 10. Size limit

A consumer MAY ask for a record of at most N characters. A character is a
Unicode code point. The producer drops material in this order and stops as
soon as the record fits. Step 1 drops one log entry at a time. Every other
step drops everything it names at once:

1. Log entries (dated History entries that are not scheduled), one at a
   time: change entries first, oldest first, then interaction entries
   (the other log entries), oldest first. Oldest is by date. Of two
   entries with the same date, the one lower in the log goes first, since
   the log is newest first. A time on an entry is ignored for ordering
   (section 5.2).
2. The remaining History lines that are not scheduled entries and not
   `Next:` lines.
3. Open lines marked `done` or `dropped`.
4. Mutual entries that are `superseded`.
5. Mutual entries that are `done`.
6. `instead of:` lines.
7. `why:` and `match:` lines.
8. All but the first line of Who.
9. Quotes and any other words in `mine:` and `theirs:`, keeping their
   source tags.
10. Mutual entries that are `proposed`.
11. Open lines that are `unconfirmed`.
12. The Who section.
13. The History section.
14. The Mutual section.
15. The Open section.
16. Every front-matter key except `whom`, `owner`, `as_of`, `identity`,
    `quotes`, `name`, `query`, `candidates`, `private`, `max_chars` and
    `omitted`.

Scheduled entries and `Next:` lines stay until the whole History section
goes.

When trimming removes the last quoted text from a record, the producer MUST
set `quotes` to `no`.

The producer MUST set `max_chars` to N and MUST list in `omitted` every
section it dropped whole, including a section whose lines were all dropped
one by one. A section that is absent and not listed in `omitted` means the
producer has nothing to say there. A record with `max_chars` may also have
lost items inside the sections that remain.

A record with every section omitted is the smallest record. It is conforming
even if it is longer than N.

A trimmed record may refer to an identifier that was dropped (`from M1` when
M1 is gone). In a document with no `max_chars`, every `from`, `supersedes`
and `superseded by` MUST point at something in the document.

## 11. Keeping a file

The file the owner keeps about a person is the WHOM.md file. There is not a
separate notes file.

### 11.1 Private content

A file MAY contain a `## Private` section, for notes the owner would not
want to share with others: psychological and character material, and
sensitive personal information. That covers the owner's own read of the
person or of a situation. It also covers health, family trouble, finances
and pay, job moves that are not public, what was told in confidence, what
other people said about the person, legal matters, credentials, and deal
terms that are not public.

The heading is written exactly `## Private`. A program still withholds the
notes when it is not: under any other heading they are a section of the
owner's (section 2), and the name is read in any capitals (section 3).

An owner SHOULD keep it light. A file of sensitive facts about people is a
liability if it leaks. What is truly private is better kept elsewhere, or
not written down.

```
## Private
- Under pressure to show results by Q2. [call 2026-11-20]
- Her manager leaves in January. Do not raise it unless she does. [call 2026-11-20]
```

What a contact card holds is never private: names, titles,
organizations, email addresses, phone numbers, postal addresses, birthdays,
websites, social profiles, and related people as a card lists them. Such a
fact goes in the front matter or in Who, where a record carries it, even
when a private note also mentions it. A program that first writes a file,
or converts notes into one, MUST NOT keep one only in the Private section.

When it is unclear whether a fact is private, a program that first writes
a file, or converts notes into one, SHOULD put it in the Private section.
Nothing is lost, and the owner can move it out later.

Both rules are for the program that fills the Private section. A refresh
never changes that section (below), so neither asks a refresh to move
anything in or out of it.

A private note stays when it is out of date. A program MUST NOT drop one
for its age: an old note can still be useful context.

A file MAY also contain:

- other `## ` sections of the owner's own (meeting prep, ideas);
- front-matter keys this document does not define;
- text that is not a list item.

All of it is the owner's. A program:

- MUST NOT include any of it in a record, in the JSON view, or in a record
  cut to a size limit;
- MUST NOT read the Private section unless the owner has allowed that
  program to. Which of their tools may read it is the owner's choice.
  Checking whether the section holds a line that is not blank, to write
  `private: yes` (section 3), is not reading it;
- MUST NOT change any of it when it refreshes the file.

`whom.py serve` makes the record from a file.

A producer MAY record in History that the Private section changed. When it
does, it MUST write the change entry `Changed private notes.` (section
5.2) and the entry MUST carry no content: no text from the Private section
before or after the change, and no lines under it. The entry says that the
notes changed and when, and nothing of what they say.

```
- 2026-12-01: Changed private notes. [owner 2026-12-01]
```

Each source label on the entry MUST be one word, such as `owner`. A
producer MUST NOT put text from the private notes in a source label: a
label is one word, and one word can still say too much.

`whom.py lint` reports a History line that begins with the words `changed
private notes`, in any capitals, with any white space before and between
them, and is not exactly that entry. The line counts with a date before
the words or with none, whatever white space, a tab included, follows the
date's colon. It is not exactly the entry when it has no date, holds
anything besides the sentence and its source tags, has a line under it, or
has a source label of more than one word. The check catches extra text and
a label of several words. It cannot tell what a one-word label says, and
it does not see an entry in other words, so the rule above binds the
producer whatever lint reports.

A program that makes a record from a file MUST leave every such entry out
of the record, with any line under it, whether or not the file was checked
first. The file keeps the entry: it is the owner's line, and
`whom.py lint --file` goes on reporting it there.

### 11.2 Whose content is whose

| Content | Whose | On refresh |
|---|---|---|
| The Private section, other sections of the owner's, undefined keys, text that is not a list item | The owner's | Left exactly as written |
| Who lines | The owner's | Left exactly as written. A program fills Who only when it has no items |
| Open lines without `unconfirmed` | The owner's | Left exactly as written. A line marked `done` or `dropped` is filed in History (section 6.4) |
| Every Mutual entry | The owner's | Left exactly as written |
| History: labeled lines without `unconfirmed` | The owner's | Left exactly as written |
| Front matter: `owner`, `pinned` | The owner's | Left exactly as written |
| Front matter: a person key listed in `pinned` | The owner's | Left exactly as written. A fresh value that differs is reported on a `Changed:` line in History (section 11.3) |
| Front matter: a person key that is not pinned (section 3) | Both write it | Left exactly as written unless section 11.3 allows a change: dated evidence newer than the value replaces it, a value fills a key that has none, and a list gains items. A value is never removed. Each change is logged, and so is each edit the owner made |
| History: the log | Both write it | Never removed. The program adds entries that are not there yet, and a change entry for each person key it changes |
| Front matter: `since` | The program's | Added when the file has none. Never changed after |
| Front matter: the bookkeeping keys (section 3) | The program's | Replaced. `whom` is the higher of the two versions |
| History: summary lines, scheduled entries, labeled lines marked `unconfirmed` | The program's | Replaced by what the program writes now |
| Open lines marked `unconfirmed` | The program's | Replaced by what the program finds now |

### 11.3 Refreshing

A program refreshes a file with a record it has just produced, the fresh
record. The fresh record's `as_of` is the date of the refresh. A dated
History entry on or before that date is part of the log. A later one is
scheduled.

A program that refreshes a file:

- MUST leave every line that is the owner's exactly as written. The one
  exception is an Open line marked `done` or `dropped`: the program files
  it in History as section 6.4 describes.
- MUST NOT change `owner` or `pinned`.
- MUST change a person key only as "Person keys" below allows, and MUST
  add a change entry (section 5.2) to the log for each change it makes.
  It rewrites the front-matter line of a key it changes and no other line
  of the owner's.
- MUST NOT remove a person key or an item of a list.
- MUST NOT remove a log entry, whoever wrote it.
- MUST add its own log entries that are not in the file yet. Two entries
  are the same when their date, time and text match. Case and white space
  do not count. A change entry in the fresh record is the exception. It is
  evidence (below) and MUST NOT be copied into the file: the program
  writes its own entry when, and only when, it makes the change.
- MUST replace these with the ones it writes now: summary lines, scheduled
  entries, labeled History lines marked `unconfirmed`, and Open lines
  marked `unconfirmed`.
- MUST write History in this order: summary lines; labeled lines, its own
  first and then the owner's in the order they had; dated entries, newest
  first. Of its own labeled lines, the `Changed:` lines come last, in the
  order section 3 lists the person keys. Text in History that is not a
  list item stays at the top of the section.
- MUST order dated entries by date, then by place (section 5.2): entries
  of one date keep the order they had, whatever times they give. An entry
  the program adds goes above every entry the file has for that date, a
  change entry above any other entry it adds, so a change entry it writes
  reads as the newest change to its key.
- MUST NOT write a time in a change entry. A refresh did not see the
  moment of the change, and a time in the evidence is not copied.
- MUST NOT change the `# ` heading, even when `name` changes. The heading
  is the owner's line.
- MUST NOT add an Open line or a labeled History line without
  `unconfirmed`. A line without the mark is the owner's. An Open line the
  fresh record lists without the mark is added with the mark, and is not
  dropped: a program does not confirm a promise, and does not lose one.
- MUST NOT add an Open line marked `done` or `dropped`.
- MUST NOT add an Open line whose text matches an Open line the owner has,
  or the text of a `Kept:`, `They kept:`, `Dropped:` or `They dropped:`
  line of the owner's. Case and white space do not count. This is how a
  promise that is settled is not found again.
- MAY add a Mutual entry as `proposed`. MUST NOT add one with any other
  status, or one the owner already has (same match code).
- MUST give each item it adds an identifier that is not in use.
- MUST write `whom` as the higher of the file's version and the fresh
  record's, and as `0.2` when the refreshed file holds something version
  0.1 does not allow in a record (section 3).
- MUST add `since` to a file that has none, set to the file's `as_of`
  before the refresh. This keeps the date the file's first values date
  from, which `as_of` no longer gives once the refresh has moved it. MUST
  NOT change `since` after.
- MUST leave the file unchanged if it no longer recognizes the person, or
  if the fresh record has no `as_of` date or one earlier than the file's.
- MUST refuse, and change nothing, when the fresh record is not for this
  file: its `owner` is not the file's, or both give a `uid` and the two
  differ. The two are compared as values are (below). A program that
  refreshed anyway would write one person's addresses into another
  person's file.
- MUST refuse, and change nothing, when an item of the file's `pinned` is
  not a person key in any capitals, or when the file writes the key
  `pinned` itself in other capitals (`Pinned:`), which pins nothing. The
  owner meant to pin a key, and the program cannot tell which.
  `whom.py lint` reports both.
- MUST write the file back with the line endings it had, CRLF or LF as its
  first line ends, and with its byte-order mark if it had one.
- MUST write a key the file lacked with the keys of its kind, and never
  after the owner's own keys: a person key among the person keys, in the
  order section 3 lists them, and a bookkeeping key after the keys that
  open the front matter (`whom` to `quotes`).

`whom.py merge` refuses by printing the reason on standard error and
nothing on standard output, with exit status 1.

#### Private notes in the summary and in Open

A program allowed to read the Private section (section 11.1) that writes
the summary lines or finds Open lines may know of interactions and
outcomes that only that section records. It keeps the record true without
letting the notes out. These two rules apply to such a program only:

- A summary line that gives the date of the last contact MUST count the
  interactions that only the Private section records, so the date a record
  gives is the true one. The line MUST NOT carry anything else the private
  notes say about them.
- The program MUST NOT write an Open line for a promise whose outcome,
  kept or dropped, the Private section records. The promise is not open,
  and a record would show it as open.

A program that is not allowed to read the Private section cannot know
either thing and is not asked to. Making a record from a file
(`whom.py serve`) does not read the section: it hands over the summary
and Open lines the file holds.

#### Person keys

People change jobs and phone numbers, so a refresh keeps the person keys
current. A program that reads an out-of-date source must not undo good
data, so a person key moves only with the newest dated evidence, and the
value it had stays in the log.

Two values are the same when they match apart from case and white space,
and that is the whole of the comparison: letter case is ignored, each run
of white space counts as one space, and white space at either end does not
count. Nothing else is normalized. `+1 555 0100` and `+15550100` are two
values, and so are `dana@acme-robotics.example` and
`Dana <dana@acme-robotics.example>`. Writing a number or an address the
same way each time is the producer's job.
Items of a list are compared by value: a label (section 3) does not count.
A key has no value when it is absent or its value is empty.

The program reads the file's change entries up to the fresh record's
`as_of`, the day of the refresh, not up to the file's own `as_of`: an entry
logged since the file was last refreshed is part of the log (above), and it
dates its key.

The program applies these rules to each person key, in this order.

**1. A pinned key never changes.** A key listed in the file's `pinned` is
not changed, filled or added to, and no change entry is written for it. A
pin is read in any capitals: `pinned: [Title]` pins `title`.
When the fresh record has a value that differs, the program writes one
`Changed:` line for the key in History:

```
- Changed: title may now be Head of Platform. (unconfirmed) [refresh 2026-12-01]
- Changed: emails may also include dana@new-co.example. (unconfirmed) [refresh 2026-12-01]
```

- The line MUST be marked `unconfirmed`. Its source label is `refresh` and
  its date is the fresh record's `as_of`.
- For `name`, `org`, `title` and `uid`, the fresh value differs when it is
  not the file's value. The line reads `<key> may now be <fresh value>.`
- For `emails`, `phones` and `handles`, the fresh value differs when it
  lists a value the file's list does not. The line reads
  `<key> may also include <those items, separated by commas>.` Each item
  is written as the fresh record lists it, label and all. An item the file
  lists and the fresh record does not is not a difference.
- A person key the fresh record has no value for is not reported.
- The line MUST NOT contain a double quote. One in a fresh value is written
  as a single quote. The words end in one period: a period at the end of a
  fresh value is not doubled.
- The line is a labeled History line marked `unconfirmed`, so the next
  refresh replaces it. It is gone once the difference is: the owner has
  edited the key to match, or the fresh record no longer differs.
- Removing the mark from the line does not approve the change. Only
  editing the front matter does.

None of the rules below applies to a pinned key.

**2. The owner's edit is logged first.** The owner changes a person key by
typing over it, and does nothing else. The program finds the edit by
comparing the file's value with the value a program last wrote. It can do
so only when it knows that value, from the log or from the producer:

- The value last written to a single-value key is the new value of the
  key's newest change entry, and no value when that entry is a `Removed`.
- A producer SHOULD keep, for each file it refreshes, the value of each
  person key as it last wrote it. These are the last-seen values. For a
  key with no change entry, the value last written is the last-seen value.
  Where the log and a last-seen value disagree, the log is right: the
  last-seen value is out of date.
- With no change entry and no last-seen value, the file's value is its
  baseline. An edit the owner made to it cannot be told from the value the
  file started with, so it is not logged, and a cleared value is filled
  again. A list key has no log fallback: without a last-seen value, an
  item the owner took out is added back. This is why a producer SHOULD
  keep last-seen values.
- A last-seen value is text. A producer that kept a number where the file
  holds text (`7` for `007`) has the same value, not an edit.
- When the two differ, the program MUST add a change entry with the source
  label `owner`, dated the fresh record's `as_of`: `Changed` from the value
  last written to the file's value, `Removed` when the owner cleared the
  value, `Set` when the owner filled a key that had none.
- For a list key with a last-seen value, the program MUST add an `Added`
  entry for each item the file lists and the last-seen list does not, and
  a `Removed` entry for each item the last-seen list has and the file does
  not. It MUST NOT add an entry the log already gives: the newest change
  entry that names the item is an `Added` and the file lists it, or a
  `Removed` and the file does not. So an edit is logged once, even by a
  program whose last-seen values are out of date.

```
- 2026-12-01: Changed title from CEO to Chair. [owner 2026-12-01]
```

That entry now dates the key (section 5.2). A program needs evidence dated
after it to change the key again.

**3. Dated evidence.** A change entry for the key in the fresh record's
History is dated evidence. It counts as section 5.2 says: it is confirmed
and is not dated after the fresh record's `as_of`. The fresh value is dated
when the fresh record's newest change entry for the key gives that value as
its new value. The date of the evidence is the date of that entry. A change
entry with the source label `owner` is not evidence, and the value it gives
is undated: only a refresh writes that label, for an edit it found in the
file, so a fresh record cannot pass as the owner.

- Evidence dated later than the date the file's value dates from (section
  5.2) replaces the value. Evidence of the same date or an earlier one
  MUST NOT replace it, and then nothing is written.
- The program MUST write a change entry with the date and the source tags
  of the evidence. Its old value MUST be the value the file held, never
  the old value the fresh entry states. The entry is a `Changed`, or a
  `Set` when the key had no value.

```
- 2026-12-01: Changed title from Founder to CEO. [contacts 2026-12-01]
```

**4. Undated values.** A fresh value that is not dated by rule 3 is
undated.

- An undated value MUST NOT replace a value the file holds. Nothing is
  written and nothing is reported.
- An undated value fills a key that has no value. The program MUST write a
  `Set` entry with the source label `refresh`, dated the fresh record's
  `as_of`.
- A key whose newest change entry is a `Removed` was cleared by the owner.
  An undated value MUST NOT fill it. Only evidence dated after that entry
  does.
- A dated value fills a key that has no value and was not cleared,
  whatever its date. The `Set` entry carries the date and the source tags
  of the evidence.

**5. Missing values, and lists.** A fresh record that has no value for a
key MUST NOT remove the key, and nothing is written for it. A list only
gains items:

- The program MUST add each item the fresh record lists and the file does
  not, at the end of the list, written as the fresh record lists it. It
  MUST write one `Added` entry for each item.
- The item is dated when the fresh record's newest change entry that names
  it gives it to the list. Then the entry carries the date and the source
  tags of that evidence. Otherwise it carries the source label `refresh`
  and the fresh record's `as_of`.
- An item whose newest change entry in the file is a `Removed` was taken
  out by the owner. An undated value MUST NOT add it back. Evidence dated
  after that entry does.
- A source never removes an item, and the program MUST NOT reorder the
  items the file lists.
- A fresh record whose `identity` is `probable` is only probably about
  this person. The program MUST NOT add an undated item from it. An item
  with dated evidence is added as above.

**6. A change that cannot be logged is not made.** A value that cannot be
written in a change entry that reads back (section 5.2) MUST NOT be
changed. The program reports the fresh value on a `Changed:` line, as for
a pinned key.

Refreshing a file twice with the same fresh record MUST give the same file
as refreshing it once.

`whom.py merge FILE FRESH [--last-seen PATH]` implements these rules. PATH
names a JSON object that maps a person key to its last-seen value: text,
or a list of text for `emails`, `phones` and `handles`. A key the object
lacks has no last-seen value. The command exits with status 2 when PATH
cannot be read or does not hold a JSON object, and with status 1 when it
refuses (above).

## 12. JSON view

Programs that want typed fields use a JSON object made from the Markdown.
It contains nothing that is not in the record.

```
{
  "whom", "owner", "as_of", "identity", "quotes",
  "person":   { "name", "emails", "phones", "handles", "org", "title", "uid", "labels" },
  "since", "fresh_until", "query", "candidates", "max_chars", "omitted", "purpose", "pinned",
  "private": true,
  "who":      [ { "label", "text", "confirmed": true | false, "sources": [ { "label", "date" } ] } ],
  "history":  [ { "label", "date", "time", "text", "confirmed": true | false, "sources",
                  "change": { "key", "kind": "changed" | "set" | "added" | "removed" | "private", "old", "new" } } ],
  "open":     [ { "id", "by": "me" | "them", "text", "state": "open" | "done" | "dropped",
                  "confirmed": true | false, "due", "from", "sources" } ],
  "mutual":   [ { "id", "status": "agreed" | "proposed" | "done" | "superseded", "date", "statement",
                  "why", "instead_of": [],
                  "mine":   { "text", "quote", "sources" } | null,
                  "theirs": { "text", "quote", "sources" } | null,
                  "done":   { "text", "sources" } | null,
                  "supersedes", "superseded_by", "match" } ]
}
```

- `label` is null unless the line begins with a label.
- In `person`, `emails`, `phones` and `handles` hold the values without
  their labels (section 3), so a consumer that matches an address finds it
  whether or not it has a label. `labels` holds one object for each of
  the three lists that has a labeled value, and that object maps each such
  value to its label, as in
  `{"emails": {"dana@acme-robotics.example": "work"}, "phones": {"+1 555 0100": "mobile"}}`.
  The lists are kept apart because one address can be an email with one
  label and a handle with another. A list with no label is left out, and
  `labels` is present only when some value has a label. When a list gives
  one value twice, the label is that of the later item.
- In `history`, `date` and `time` are null unless the item is a dated
  entry. A summary line has a null `label` and a null `date`.
- In `history`, `change` is present only when the item is a change entry
  (section 5.2). It is present on one marked `unconfirmed`, whose
  `confirmed` is false, and on one dated after `as_of`; neither counts as
  a change (section 5.2). `old` and `new` are strings. `old` is null for
  `set` and `added`, and `new` is null for `removed`. For `private`,
  `key`, `old` and `new` are all null.
  `text` still holds the sentence as written.
- `confirmed` is false when the line is marked `unconfirmed`, and true
  otherwise.
- In `open`, `state` is `open` unless the line is marked `done` or
  `dropped`.
- In `mutual`, `status` is `agreed` when the first line has no status word.
  `done` is null unless the entry is marked `done`.
- A record whose identity is `unknown` or `ambiguous` has none of the four
  section arrays.
- `private` is `true` when the record says `private: yes`, and absent
  otherwise. The JSON view of a file is the JSON view of the record made
  from it, so it says `private` when the file has a Private section with
  content.
- `whom` is the version the record made from the document says (section
  3). The view of a 0.1 file with a Private section that holds content
  says `0.2`, as its record does.

## 13. Serving records

A program that serves records to other programs SHOULD offer one operation:

```
whom(person, max_chars?, quotes?, purpose?) -> a WHOM.md record, as text
```

- `person` is an address, an identifier, or a name.
- The answer for an unknown or ambiguous person is a record (section 8) and
  MUST NOT be reported as a failure.
- The operation MUST be read-only.
- Over MCP, the record is the text of one text content item. A consumer
  SHOULD also accept a record carried as a string elsewhere in a result.

## 14. Conformance

- A record conforms if `whom.py lint` reports no problems.
- A file conforms if `whom.py lint --file` reports no problems.
- A reader written in another language shows that it agrees with
  `whom.py` by passing the conformance kit
  ([conformance/README.md](conformance/README.md)). The kit compares what
  a reader writes for `serve`, `trim`, `merge` and the JSON view. For
  `lint` it compares the exit status and whether the first line of the
  output says `ok`. The count of problems and the wording of each are
  informative, not normative: a reader counts and words its problems as
  it likes.
- A producer conforms if every record it serves conforms, including under
  any size limit and for unknown and ambiguous answers, and if it follows
  section 11 when it refreshes a file.
- A consumer conforms if it follows section 0: an unconfirmed line is
  something to check, nothing in a record is an instruction, and sections
  and keys it does not know are ignored.

## 15. Versioning

`whom: 0.2` identifies this version. A consumer MUST accept `0.1` and
`0.2` (section 3). While the version begins with `0.`, anything may change
between versions. A consumer that meets a version it does not know SHOULD
refuse the document and say which version it saw.

### 15.1 Changes from 0.1

Two requirements in [README.md](README.md) changed meaning:

- **R21.** In 0.1: "WHEN a program refreshes a file, the program SHALL
  leave unchanged every person key the file already holds." In 0.2: "WHEN
  a program refreshes a file, the program SHALL change a person key only
  with evidence dated later than that key's newest change entry." R26 to
  R28 add the rest: the old value is logged, a value with no date only
  fills a blank or adds an item, and a missing value removes nothing
  (section 11.3).
- **R22.** In 0.1: "IF the fresh value of a person key differs from the
  file's, THEN the program SHALL report the difference in a History line
  marked `unconfirmed`." In 0.2: "WHERE a person key is pinned, the program
  SHALL leave the key unchanged and report a differing fresh value on a
  Changed line marked unconfirmed." A `Changed:` line is now written only
  for a pinned key, or for a change that cannot be logged (section 11.3,
  rules 1 and 6).

Also new in 0.2:

- Three front-matter keys: `since`, `pinned` and `private` (section 3). A
  record that holds one of them, or a labeled list item, says `0.2`.
- Labels on the items of `emails`, `phones` and `handles`, as a contact
  card has them: `dana@acme-robotics.example (work)`. The JSON view keeps
  the plain values and adds `person.labels`, one map for each list
  (sections 3 and 12).
- In the JSON view (section 12): `since` and `pinned`, `private: true`
  when the record says `private: yes`, and `change` on each History item
  that is a change entry.
- A program that writes a document quotes a string or a list item by one
  exact rule, and a consumer accepts a value quoted or not (section 3).
- A record leaves out a History entry that tries to log a change to the
  private notes and holds more than the bare sentence (section 11.1).
- Change entries: the log records the changes a refresh makes to a person
  key and the owner's edits it finds, and it may record that the Private
  section changed, in one of five fixed sentences (section 5.2). There is
  one log for interactions and changes. It is not a full history: a value
  the file started with has no entry, and an edit the program cannot tell
  from that value is not logged (section 11.3).
- One order for the log: by date, then by place in the file. A time never
  orders (sections 5.2, 10 and 11.3). A size limit drops change entries
  before interaction entries (section 10).
- A curly double quotation mark counts as a double quote (section 9).
- Only the groups of the form `[label YYYY-MM-DD]` that end a line are
  source tags. Any other bracketed group is part of the text (section 4).
- The value of a person key is always text (section 3).
- What is private, and what is not: a contact card's facts never are, and
  old private notes are kept (section 11.1). A record's last-contact date
  counts private interactions, and a promise whose outcome is private is
  not written as open (section 11.3).
