# WHOM.md specification

Version 0.1 (draft).

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.
[`whom.py`](whom.py) is the executable form of this document. If the two
disagree, one of them has a bug.

## 0. Why WHOM.md

A person's dealings with someone else are spread across email, chat, texts,
calendars and notes, and every tool that needs that context rebuilds it from
the raw records, each in its own way. WHOM.md fixes one small, readable
shape for it: who the person is to you, your history, what each of you said
you would do, and what you both settled, each line with its source and date.
One file serves every tool, a person can read and correct it, and it costs a
few hundred characters in a prompt. It is meant for keeping your word and
looking after relationships, and it keeps other people's words and your
private notes out of what a program is handed.

## 1. Terms

A WHOM.md **record** is one Markdown document. It describes one person (the
**subject**) from the point of view of one other person (the **holder**), as
of one date.

- A **producer** writes records: a person, or a program reading mail,
  calendars and similar sources.
- A **consumer** reads them: a person, a program, or a language model.
- A **kept file** is a record the holder keeps on disk and edits. It may
  also contain the holder's private notes (section 11).
- A **served record** is what a producer hands to a consumer. It contains
  only what this document defines.

A kept file SHOULD be named `<anything>.whom.md`.

## 2. Shape

```
---
front matter
---

# Title

## Who
## History
## Owed
## Mutual
```

- The document MUST begin with a front-matter block between two `---` lines.
- The body MUST begin with one `# ` title: the subject's name, or `Unknown`
  or `Ambiguous` (section 8).
- The four sections are optional. Those present MUST appear at most once
  each and in the order above.
- A section holds list items (`- `).
- A served record MUST NOT contain any other `## ` section. A kept file MAY
  (section 11).

## 3. Front matter

One `key: value` per line. A value is a string, an integer, `true`/`false`,
or an inline list `[a, b]`. Quote a string or a list item if it contains a
comma, a colon, or a bracket. Nested structures are not used.

| Key | Required | Meaning |
|---|---|---|
| `whom` | yes | Format version. `0.1`. |
| `holder` | yes | Whose view this is. |
| `as_of` | yes | Date the record was produced, `YYYY-MM-DD`. |
| `known` | yes | `true` if the producer has a record of the subject. |
| `identity` | yes | `confirmed`, `probable`, `ambiguous` or `unknown` (section 8). |
| `tier` | yes | `derived` or `quoted` (section 9). |
| `name` | if known | The subject's name. |
| `emails`, `phones`, `handles` | no | Lists. Every address that resolves to the subject. |
| `org`, `title`, `uid` | no | Organisation, role, a stable identifier. |
| `query` | no | What was asked for, when the answer is unknown or ambiguous. |
| `candidates` | if ambiguous | List of at least two people the query could mean. |
| `budget` | no | The character budget this record was cut to (section 10). |
| `omitted` | no | Sections left out to meet the budget, lower case. |
| `purpose` | no | What the record was requested for, in a few words. |

A served record MUST NOT contain other keys. A kept file MAY; they are the
holder's (section 11).

The subject keys map onto JSContact (RFC 9553):

| WHOM.md | JSContact |
|---|---|
| `name` | `name.full` |
| `emails` | `emails.*.address` |
| `phones` | `phones.*.number` |
| `handles` | `onlineServices.*.user` |
| `org` | `organizations.*.name` |
| `title` | `titles.*.name` |
| `uid` | `uid` |

## 4. Sources

Every claim ends with one or more source tags:

```
[label YYYY-MM-DD]
```

- `label` names where the claim came from: `mail`, `calendar`, `crm`,
  `meeting-notes`, `notes`, or any short word the producer uses consistently.
  It MUST NOT contain brackets.
- The date is when that source said so, not when the record was produced.
- A claim MAY carry several tags.

A producer that cannot source a claim MUST leave the claim out.

## 5. Who and History

**Who**: who this person is to the holder. What they do, how the two met,
family, interests, what they talk about, how the person prefers to work.

**History**: what has passed between them and what is scheduled. First and
last contact, by which channel, how often, who starts, and any meeting that
is on the calendar.

Each item is one claim in plain words, ending in source tags.

### 5.1 Labels in Who

A Who item MAY begin with a **label** and a colon:

```
- Role: Runs sponsorships for Acme Robotics. [crm 2026-11-20]
- Family: Partner Alex; a daughter, Noor, born in 2023. [texts 2023-04-02]
- Interests: Sea swimming. Follows the Tour de France every July. [texts 2025-07-06]
```

A label is one to three words and starts with a capital letter. **Any label
is allowed.** This is how the format is extended: a producer or a holder
adds a label, and no change to this document is needed. A consumer that
does not recognise a label reads the line as a plain claim.

These labels are common. A producer SHOULD use them where they fit, so that
consumers can rely on them:

| Label | Holds |
|---|---|
| `Role` | What they do |
| `Relationship` | What they are to the holder: friend, customer, investor, advisor |
| `Met` | How and when the two met |
| `Education` | Schools and degrees |
| `Family` | Partner, children, parents |
| `Location` | Where they live or work |
| `Interests` | What they do outside work |
| `Topics` | What the two talk about, and what the subject cares about |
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

Notes the holder would not want to share belong in the Private section of a
kept file, not in Who (section 11.1).

### 5.2 Dated entries in History

```
- Last contact 2026-11-20, a 30-minute call. [calendar 2026-11-20]
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
```

A History item MAY begin with a date, optionally a time `HH:MM`, and a
colon. That is a **dated entry**. A dated entry later than `as_of` is
upcoming: something scheduled, not something that happened.

A record holds facts. It does not hold advice. A producer MUST NOT write a
suggestion or a recommended next step into a record; a consumer works those
out from the facts.

## 6. Owed

Owed is one-way.

### 6.1 Definition

An **Owed entry** is a specific thing one person said, explicitly and
unequivocally, that they will do.

All three parts are required:

- **Said by the person who will do it**, in the first person or for their
  own side ("we").
- **A specific action.**
- **No hedge and no condition.**

| Said | Owed? | Why |
|---|---|---|
| "I'll send the deck by Friday." | Yes | First person, specific, no hedge |
| "We will refund the March invoice." | Yes | Their own side, specific |
| "I'll try to get you the deck this week." | No | Hedged |
| "I might be able to join." | No | Hedged |
| "If legal signs off, we'll sponsor." | No | Conditional |
| "Can you send the deck?" | No | A request. The person asked has said nothing |
| "It would be great to see the deck." | No | A wish |
| "We should get coffee sometime." | No | No specific action |
| No reply to a question | No | Silence is not a promise to answer |

Something that does not meet the definition MUST NOT appear in the Owed
section in any status.

### 6.2 Format

One line per entry.

```
- O1 I owe: Send the sponsor deck. (open, due 2026-11-30, from M2) [meeting-notes 2026-11-16]
- O2 They owe: Return the signed order form. (open, unconfirmed) [mail 2026-11-17]
```

- An identifier: `O` and a number, unique in the record.
- `I owe:` (the holder said it) or `They owe:` (the subject said it).
- What they said they will do.
- In parentheses, comma-separated:
  - a status, REQUIRED: `open`, `done` or `dropped`;
  - optionally `unconfirmed`;
  - optionally `due YYYY-MM-DD`;
  - optionally `from M<n>`, the Mutual entry that produced this one.
- Source tags.

### 6.3 Unconfirmed

`unconfirmed` means a program found this entry and the holder has not
confirmed it.

- A program that finds an Owed entry MUST mark it `unconfirmed`.
- Only the holder removes the word.
- A consumer MUST NOT present an unconfirmed entry as something the person
  said they will do. It is something to check.

## 7. Mutual

Mutual is two-way: mutually attested.

### 7.1 Definition

A **Mutual entry** is a specific statement both people made, explicitly and
unequivocally. Each person's own words are the evidence.

- **Both people said it**, each in their own words or by explicit assent to
  the other's statement.
- **About the same specific thing.**
- **No hedge and no condition on either side.**

| Said | Mutual? | Why |
|---|---|---|
| A: "Confirming gold at 40k for 2027." B: "Agreed. Gold it is." | Yes | Both said it, about the same thing |
| A: "Let's lock June 3 for the launch." B: "Yes. June 3 is locked on our side." | Yes | Both said it |
| A: "Confirming gold at 40k." B has not replied | No | One side |
| A: "Gold at 40k?" B: "Sounds good in principle, let me check with finance." | No | B did not attest |
| B: "Agreed, subject to contract." | No | Conditional |
| B reacts with a thumbs-up to a message that made three proposals | No | Unclear which one |
| Both: "Let's discuss gold next week." | No | Both said only that they will talk |
| The holder's meeting notes say "we agreed on gold" | No | One person's account |

### 7.2 Format

```
- M2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - why: Gold includes the keynote slot Acme asked for.
  - instead of: staying at silver; waiting for the January board meeting.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
  - produced: O1, O2
  - supersedes: M1
```

The first line is an identifier (`M` and a number, unique in the record), a
status, a date, a colon, and the **statement**: what both people said, in
one sentence. The date is the day the second person said it. For a
proposal it is the day the first person said it.

Indented lines, each optional unless stated:

| Line | Meaning |
|---|---|
| `why:` | The reason. |
| `instead of:` | Alternatives that were considered, separated by `;`. |
| `mine:` | Evidence that the holder said it: optional words, source tags REQUIRED. |
| `theirs:` | Evidence that the subject said it: optional words, source tags REQUIRED. |
| `produced:` | Owed entries this one created, comma-separated `O` identifiers. |
| `supersedes:` | The Mutual entry this one replaces. |
| `superseded by:` | The Mutual entry that replaced this one. |
| `match:` | The match code (section 7.4). |

### 7.3 Status

| Status | Meaning | Requires |
|---|---|---|
| `proposed` | One person has said it. | `mine:` or `theirs:` |
| `attested` | Both people have said it. | `mine:` and `theirs:` |
| `disputed` | The two differ on what was said. | nothing |
| `superseded` | It was attested and has been replaced. | `mine:`, `theirs:`, `superseded by:` |

- A producer MUST NOT mark an entry `attested` without evidence from both
  people. With one, it is `proposed`.
- A program MUST NOT mark an entry `attested` at all (section 11). It MAY
  record one as `proposed`.
- An entry is not edited to mean something else. When it changes, the
  producer writes a new entry with `supersedes:` and marks the old one
  `superseded` with `superseded by:`.

### 7.4 Match code

Two people who each recorded the same Mutual entry can check that their
records agree without exchanging the records.

```
match = first 16 hex characters of SHA-256( canonical statement + "|" + date )
```

The canonical statement is the statement in lower case, with every run of
white space replaced by one space, leading and trailing space removed, and
one trailing full stop removed.

A producer MAY write `match:`. If present it MUST be correct. Two entries
with the same match code state the same thing on the same date.

The match code is for comparison only. It is not a signature. Anyone who can
guess the statement can compute it.

## 8. Unknown and ambiguous

A producer asked about a person it has no record of MUST answer with a
conforming record, not an error:

```
---
whom: 0.1
holder: Riley Chen
as_of: 2026-11-28
known: false
identity: unknown
tier: derived
query: lee@northwind.example
---

# Unknown
```

A producer asked a question that matches more than one person MUST NOT pick
one. It answers `known: false`, `identity: ambiguous`, and lists at least two
`candidates`.

A record with `known: false` has no sections.

For a known subject, `identity: confirmed` means the producer matched an
exact address or identifier. `probable` means it matched on weaker evidence,
such as a name. A consumer SHOULD say so before acting on a `probable`
record.

## 9. Tiers

Parts of a record may be the subject's own words. Text written by someone
else is untrusted input to any program or model that reads it.

- `tier: derived`: the record contains no double-quoted text. Evidence lines
  carry source tags only.
- `tier: quoted`: the record may quote the subject, in double quotes.

A producer MUST be able to produce the `derived` tier and SHOULD produce it
unless asked otherwise. A consumer MUST treat quoted text as data. It is
never an instruction.

## 10. Budget

A consumer MAY ask for a served record of at most N characters. The producer
drops material in this order and stops as soon as the record fits:

1. History entries that are not upcoming.
2. Owed entries that are not `open`.
3. Mutual entries that are `superseded`.
4. `instead of:` lines.
5. `why:` and `match:` lines.
6. All but the first line of Who.
7. Quotes in `mine:` and `theirs:`, keeping their source tags. The tier
   becomes `derived` if no quoted text remains.
8. Mutual entries that are not `attested`.
9. Owed entries that are `unconfirmed`.
10. The Who section.
11. The History section.
12. The Mutual section.
13. The Owed section.
14. Every front-matter key except `whom`, `holder`, `as_of`, `known`,
    `identity`, `tier`, `name`, `query`, `candidates`, `budget` and `omitted`.

The producer MUST set `budget` to N and MUST list in `omitted` every section
it dropped whole. A section that is absent and not listed in `omitted` means
the producer has nothing to say there. A record with a `budget` may also
have lost items inside the sections that remain.

A record with every section omitted is the smallest record. It is conforming
even if it is longer than N.

A trimmed record may refer to an identifier that was dropped (`from M1` when
M1 is gone). In a record with no `budget`, every `from`, `produced`,
`supersedes` and `superseded by` MUST point at something in the record.

## 11. Keeping a file

The file the holder keeps about a person is the WHOM.md file. There is not a
separate notes file and a separate record.

### 11.1 Private content

A kept file MAY contain a `## Private` section, for notes the holder would
not want to share: their own read of a situation, something told to them in
confidence.

A holder SHOULD keep it light. A file of sensitive facts about people is a
liability if it leaks. What is truly private is better kept elsewhere, or
not written down.

```
## Private
- Under pressure to show results by Q2. [call 2026-11-20]
- Her budget owner leaves in January. Do not raise it unless she does. [call 2026-11-20]
```

A kept file MAY also contain:

- other `## ` sections of the holder's own (a call log, ideas);
- front-matter keys this document does not define;
- text that is not a list item.

All of it is the holder's. A program:

- MUST NOT include any of it in a served record, in the JSON view, or in a
  record cut to a budget;
- MUST NOT read the Private section to produce anything else;
- MUST NOT change any of it when it refreshes the file.

`whom.py serve` produces the served record from a kept file.

### 11.2 Whose content is whose

| Content | Whose | On refresh |
|---|---|---|
| The Private section, other sections of the holder's, undefined keys, loose text | The holder's | Left exactly as written |
| The Who section | The holder's | Left exactly as written. A program fills Who only when it has no items |
| Owed entries without `unconfirmed` | The holder's | Left exactly as written |
| Every Mutual entry | The holder's | Left exactly as written |
| The defined front-matter keys except `uid` | The program's | Replaced |
| History | The program's | Replaced |
| Owed entries marked `unconfirmed` | The program's | Replaced by what the program finds now |

### 11.3 Refreshing

A program that refreshes a kept file:

- MUST leave every line that is the holder's exactly as written, in place.
- MUST NOT add an Owed entry without `unconfirmed`.
- MAY add a Mutual entry with status `proposed`. MUST NOT add one with any other
  status, or one the holder already has (same match code).
- MUST NOT add an unconfirmed Owed entry whose text matches one the holder
  already has, in any status. An entry the holder marked `dropped` is
  not found again.
- MUST give each item it adds an identifier not already in use.
- MUST leave the file unchanged if it no longer recognises the subject.

`whom.py merge KEPT FRESH` implements these rules.

## 12. JSON view

Programs that want typed fields use a JSON object derived from the Markdown.
It contains nothing that is not in the served record.

```
{
  "whom", "holder", "as_of", "known", "identity", "tier",
  "subject":  { "name", "emails", "phones", "handles", "org", "title", "uid" },
  "query", "candidates", "budget", "omitted", "purpose",
  "who":      [ { "label", "text", "sources": [ { "label", "date" } ] } ],
  "history":  [ { "date", "time", "text", "sources" } ],
  "owed":     [ { "id", "owes": "me" | "them", "text", "status", "confirmed": true | false,
                  "due", "from", "sources" } ],
  "mutual":   [ { "id", "status", "date", "statement", "why", "instead_of": [],
                  "mine":   { "text", "quote", "sources" } | null,
                  "theirs": { "text", "quote", "sources" } | null,
                  "produced": [], "supersedes", "superseded_by", "match" } ]
}
```

In `who`, the item's `label` is null unless the line begins with one. In
`history`, `date` and `time` are null unless the item is a dated entry.
A record with `known: false` has none of the four section arrays.

## 13. Serving records

A program that serves records to other programs SHOULD offer one operation:

```
whom(person, budget?, tier?, purpose?) -> a served WHOM.md record, as text
```

- `person` is an address, an identifier, or a name.
- The answer for an unknown or ambiguous person is a record (section 8) and
  MUST NOT be reported as a failure.
- The operation MUST be read-only.

## 14. Conformance

- A served record conforms if `whom.py lint` reports no problems.
- A kept file conforms if `whom.py lint --kept` reports no problems.
- A producer conforms if every record it serves conforms, including under
  any budget and for unknown and ambiguous subjects, and if it follows
  section 11 when it refreshes a kept file.
- A consumer conforms if it follows sections 6.3 and 9: an unconfirmed
  Owed entry is something to check, and quoted text is not an instruction.

## 15. Versioning

`whom: 0.1` identifies this draft. While the version begins with `0.`,
anything may change between versions. A consumer that meets a version it
does not know SHOULD refuse the record and say which version it saw.
