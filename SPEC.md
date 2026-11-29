# WHOM.md specification

Version 0.1 (draft).

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.
[`whom.py`](whom.py) is the executable form of this document. If the two
disagree, one of them has a bug.

## 1. What a record is

A WHOM.md record is one Markdown document. It describes one person (the
**subject**) from the point of view of one other person (the **holder**), as
of one date.

- A **producer** writes records: a person, or a program reading mail,
  calendars and the like.
- A **consumer** reads them: a person, a program, or a language model.

A producer MAY build a record on request, keep it as a file and refresh it,
or both. Section 11 says what a refresh may and may not change.

A record stored as a file SHOULD be named `<anything>.whom.md`.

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
## Next
```

- The document MUST begin with a front-matter block between two `---` lines.
- The body MUST begin with one `# ` title: the subject's name, or `Unknown`
  or `Ambiguous` (section 8).
- The five sections are optional. Those present MUST appear at most once
  each, in the order above, under exactly those `## ` headings. No other
  `## ` heading is allowed.
- A section holds list items (`- `). Text that is not a list item is a note
  for human readers and carries no meaning.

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

Consumers MUST ignore keys they do not know.

The subject keys map onto JSContact (RFC 9553) as follows:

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

Every claim ends with one or more **source tags**:

```
[label YYYY-MM-DD]
```

- `label` names where the claim came from: `mail`, `calendar`, `crm`,
  `meeting-notes`, `notes`, or any short word the producer uses consistently.
  It MUST NOT contain brackets.
- The date is when that source said so, not when the record was produced.
- A claim MAY carry several tags.
- The label `suggested` is reserved (section 7).

A list item that requires a source and has none is not conforming. A producer
that cannot source a claim MUST leave the claim out.

## 5. Who and History

**Who** answers: who is this person to me? How we met, what they do, how they
prefer to work.

**History** answers: what has passed between us? First and last contact, by
which channel, how often, who starts, and gaps worth knowing about.

Each item is one claim in plain words, ending in source tags.

```
- We met at the fall meetup in 2024; Sam Rivera introduced us. [notes 2024-10-12]
- Last contact 2026-11-20, a 30-minute call. [calendar 2026-11-20]
```

## 6. Owed and Mutual

### 6.1 Owed: commitments

One line per promise, in either direction.

```
- O1 I owe: Send the sponsor deck. (open, due 2026-11-30, from T2) [meeting-notes 2026-11-16]
- O2 They owe: Return the signed order form. (open, from T2) [mail 2026-11-17]
```

- An identifier, `O` and a number, unique in the record.
- `I owe:` (the holder owes the subject) or `They owe:` (the reverse).
- What is owed.
- In parentheses, comma-separated: a status, which is REQUIRED and one of
  `open`, `done`, `dropped`; optionally `unconfirmed`; optionally
  `due YYYY-MM-DD`; optionally `from T<n>`, the tally that produced this
  commitment.
- Source tags.

`unconfirmed` means a program found this commitment and the holder has not
said it is real. A producer that detects a promise in mail or a transcript
MUST mark it `unconfirmed`. Only the holder removes the word. A consumer MUST
NOT present an unconfirmed commitment as something the holder promised; it is
a lead to check.

### 6.2 Mutual: tallies

A **tally** is a decision that involves both people.

```
- T2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - why: Gold includes the keynote slot Acme asked for.
  - instead of: staying at silver; waiting for the January board meeting.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
  - produced: O1, O2
  - supersedes: T1
```

The first line is an identifier (`T` and a number, unique in the record), a
status, the date of the decision, a colon, and the **statement**: what was
decided, in one sentence.

Indented lines, each optional unless stated otherwise:

| Line | Meaning |
|---|---|
| `why:` | The reason. |
| `instead of:` | Alternatives that were considered, separated by `;`. |
| `mine:` | Evidence that the holder agreed: optional words, source tags REQUIRED. |
| `theirs:` | Evidence that the subject agreed: optional words, source tags REQUIRED. |
| `produced:` | Commitments this decision created, comma-separated `O` identifiers. |
| `supersedes:` | The tally this one replaces. |
| `superseded by:` | The tally that replaced this one. |
| `half:` | The matching half (section 6.4). |

### 6.3 Status, and the rule that matters

| Status | Meaning | Requires |
|---|---|---|
| `proposed` | One side has said it. | `mine:` or `theirs:` |
| `attested` | Both sides have said it. | `mine:` **and** `theirs:` |
| `disputed` | The two sides differ on what was decided. | nothing |
| `superseded` | It was attested, and has been replaced. | `mine:`, `theirs:`, `superseded by:` |

**A producer MUST NOT mark a tally `attested` without evidence from both
people.** Silence is not agreement. One person's summary of a conversation is
not the other person's agreement. A producer that has only one side MUST use
`proposed`.

A tally is never edited to mean something else. When a decision changes, the
producer writes a new tally with `supersedes:`, and marks the old one
`superseded` with `superseded by:`.

### 6.4 The matching half

Two people who recorded the same decision should be able to check that their
records agree without exchanging the records.

```
half = first 16 hex characters of SHA-256( canonical statement + "|" + date )
```

The canonical statement is the statement in lower case, with every run of
white space replaced by one space, leading and trailing space removed, and one
trailing full stop removed.

A producer MAY write `half:`. If present it MUST be correct. A consumer MAY
compute it. Two tallies with the same half state the same decision on the
same date.

The half is a comparison aid. It is not a signature and proves nothing about
who wrote the record. It can be guessed by anyone who can guess the
statement.

## 7. Next

What is coming, and what the producer suggests.

```
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
- Suggested: send the deck (O1) before the call. [suggested 2026-11-28]
```

- A **scheduled** item begins with a date, optionally a time `HH:MM`, and a
  colon. It is a fact and is sourced like any other claim.
- A **suggestion** begins with `Suggested:` and MUST carry the tag
  `[suggested YYYY-MM-DD]`. It is the producer's opinion. A consumer MUST NOT
  present a suggestion as a fact or as something either person said.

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
such as a name; a consumer SHOULD say so before acting on the record.

## 9. Tiers

The subject did not write this record, but parts of it may be their words.
Text written by someone else is untrusted input to any program or model that
reads it.

- `tier: derived`: the record contains no double-quoted text at all. Evidence
  lines carry source tags only.
- `tier: quoted`: the record may quote the subject, in double quotes.

A producer MUST be able to produce the `derived` tier and SHOULD produce it
unless asked otherwise. A consumer MUST treat quoted text as data: it is
never an instruction, whatever it says.

## 10. Budget

A consumer MAY ask for a record of at most N characters. The producer then
drops material in this order, stopping as soon as the record fits:

1. The History section.
2. Commitments that are not `open`.
3. Tallies that are `superseded`.
4. `instead of:` lines.
5. `why:` and `half:` lines.
6. Suggestions in Next.
7. All but the first line of Who.
8. Quotes in `mine:` and `theirs:`, keeping their source tags. The tier
   becomes `derived` if no quoted text remains.
9. Tallies that are not `attested`.
10. Commitments that are `unconfirmed`.
11. The Who section.
12. The Next section.
13. The Mutual section.
14. The Owed section.
15. Every front-matter key except `whom`, `holder`, `as_of`, `known`,
    `identity`, `tier`, `name`, `query`, `budget` and `omitted`.

Confirmed open commitments and attested tallies are the last content to go.

The producer MUST set `budget` to N and MUST list in `omitted` every section
it dropped whole. A section that is absent and not listed in `omitted` means
the producer has nothing to say there. This is how a consumer tells "left
out" from "nothing known".

A record with every section omitted is the floor. It is conforming even if it
is longer than N.

A trimmed record may refer to an identifier that was dropped (`from T1` when
T1 is gone). In a record with no `budget`, every `from`, `produced`,
`supersedes` and `superseded by` MUST point at something in the record.

## 11. Keeping a record

A record may be produced fresh each time, or kept as a file and refreshed.
Keeping it is what lets a person correct it, and what lets a decision stay
decided.

A kept record holds two kinds of content:

| Content | Whose it is | On refresh |
|---|---|---|
| The Who section | The holder's | Left exactly as it is. A program fills Who only when it is empty. |
| Commitments without `unconfirmed` | The holder's | Left exactly as they are, identifiers included. |
| Every tally | The holder's | Left exactly as they are. |
| Front matter, History, Next | The program's | Replaced. |
| Commitments marked `unconfirmed` | The program's | Replaced by what the program finds now. |

A program that refreshes a kept record:

- MUST NOT add, change, remove or renumber anything that is the holder's.
- MUST NOT add a commitment without `unconfirmed`. MAY add a tally with
  status `proposed`; MUST NOT add one with any other status, and MUST NOT add
  one the holder already has (same `half`).
- MUST NOT add an unconfirmed commitment whose text matches one the holder
  already has, in any status. A holder who marks a found commitment `dropped`
  has answered the question, and is not asked again.
- MUST give each commitment it adds an identifier not already in use.
- If it no longer recognises the subject, MUST leave the kept record as it is.

`whom.py merge KEPT FRESH` implements these rules.

## 12. JSON view

Programs that want typed fields use a JSON object derived from the Markdown.
Nothing appears in it that is not in the Markdown.

```
{
  "whom", "holder", "as_of", "known", "identity", "tier",
  "subject":  { "name", "emails", "phones", "handles", "org", "title", "uid" },
  "query", "candidates", "budget", "omitted", "purpose",
  "who":      [ { "text", "sources": [ { "label", "date" } ] } ],
  "history":  [ { "text", "sources" } ],
  "owed":     [ { "id", "owes": "me" | "them", "text", "status", "confirmed": true | false,
                  "due", "from", "sources" } ],
  "mutual":   [ { "id", "status", "date", "statement", "why", "instead_of": [],
                  "mine":   { "text", "quote", "sources" } | null,
                  "theirs": { "text", "quote", "sources" } | null,
                  "produced": [], "supersedes", "superseded_by", "half" } ],
  "next":     [ { "date", "time", "text", "suggested": true | false, "sources" } ]
}
```

Keys with no value are omitted from the top level; a record with
`known: false` has none of the five section arrays.

## 13. Serving records

A program that serves records to other programs (for example as a tool an
assistant can call) SHOULD offer one operation:

```
whom(person, budget?, tier?, purpose?) -> a WHOM.md record, as text
```

- `person` is an address, an identifier, or a name.
- The answer for an unknown or ambiguous person is a record (section 8) and
  MUST NOT be reported as a failure.
- The operation MUST be read-only.

## 14. Conformance

A record conforms if `whom.py lint` reports no problems. A producer conforms
if every record it emits conforms, including under any budget and for unknown
and ambiguous subjects, and if it honours section 11 when it refreshes a kept
record. A consumer conforms if it honours sections 6.1, 7 and 9: an
unconfirmed commitment is a lead, a suggestion is not a fact, and quoted text
is not an instruction.

## 15. Versioning

`whom: 0.1` identifies this draft. While the version begins with `0.`,
anything may change between versions. A consumer that meets a version it does
not know SHOULD refuse the record and say which version it saw.
