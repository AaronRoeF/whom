# WHOM.md specification

Version 0.1 (draft).

The words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.
[`whom.py`](whom.py) is the executable form of this document. If the two
disagree, one of them has a bug.

## 1. Terms

A WHOM.md **record** is one Markdown document. It describes one person (the
**subject**) from the point of view of one other person (the **holder**), as
of one date.

- A **producer** writes records: a person, or a program reading mail,
  calendars and similar sources.
- A **consumer** reads them: a person, a program, or a language model.
- A **kept file** is a record the holder keeps on disk and edits. It may
  also contain the holder's private notes (section 12).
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
## Next
```

- The document MUST begin with a front-matter block between two `---` lines.
- The body MUST begin with one `# ` title: the subject's name, or `Unknown`
  or `Ambiguous` (section 9).
- The five sections are optional. Those present MUST appear at most once
  each and in the order above.
- A section holds list items (`- `).
- A served record MUST NOT contain any other `## ` section. A kept file MAY
  (section 12).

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
| `identity` | yes | `confirmed`, `probable`, `ambiguous` or `unknown` (section 9). |
| `tier` | yes | `derived` or `quoted` (section 10). |
| `name` | if known | The subject's name. |
| `emails`, `phones`, `handles` | no | Lists. Every address that resolves to the subject. |
| `org`, `title`, `uid` | no | Organisation, role, a stable identifier. |
| `query` | no | What was asked for, when the answer is unknown or ambiguous. |
| `candidates` | if ambiguous | List of at least two people the query could mean. |
| `budget` | no | The character budget this record was cut to (section 11). |
| `omitted` | no | Sections left out to meet the budget, lower case. |
| `purpose` | no | What the record was requested for, in a few words. |

A served record MUST NOT contain other keys. A kept file MAY; they are the
holder's (section 12).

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
- The label `suggested` is reserved (section 8).

A producer that cannot source a claim MUST leave the claim out.

## 5. Who and History

**Who**: who this person is to the holder. How they met, what the person
does, how they prefer to work.

**History**: what has passed between them. First and last contact, by which
channel, how often, who starts.

Each item is one claim in plain words, ending in source tags.

```
- We met at the fall meetup in 2024; Sam Rivera introduced us. [notes 2024-10-12]
- Last contact 2026-11-20, a 30-minute call. [calendar 2026-11-20]
```

## 6. Owed: commitments

### 6.1 Definition

A **commitment** is a specific thing one person said, explicitly and
unequivocally, that they will do.

All three parts are required:

- **Said by the person who will do it**, in the first person or for their
  own side ("we").
- **A specific action.**
- **No hedge and no condition.**

| Said | Commitment? | Why |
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

Something that does not meet the definition is not a commitment and MUST NOT
appear in the Owed section in any status.

### 6.2 Format

One line per commitment.

```
- C1 I owe: Send the sponsor deck. (open, due 2026-11-30, from D2) [meeting-notes 2026-11-16]
- C2 They owe: Return the signed order form. (open, unconfirmed) [mail 2026-11-17]
```

- An identifier: `C` and a number, unique in the record.
- `I owe:` (the holder committed) or `They owe:` (the subject committed).
- What was committed to.
- In parentheses, comma-separated:
  - a status, REQUIRED: `open`, `done` or `dropped`;
  - optionally `unconfirmed`;
  - optionally `due YYYY-MM-DD`;
  - optionally `from D<n>`, the decision that produced this commitment.
- Source tags.

### 6.3 Unconfirmed

`unconfirmed` means a program found this commitment and the holder has not
confirmed it.

- A program that finds a commitment MUST mark it `unconfirmed`.
- Only the holder removes the word.
- A consumer MUST NOT present an unconfirmed commitment as something that
  was promised. It is something to check.

## 7. Mutual: decisions

### 7.1 Definition

A **decision** is a specific thing both people said, explicitly and
unequivocally, is decided.

- **Both people said it**, each in their own words or by explicit assent to
  the other's statement.
- **About the same specific thing.**
- **No hedge and no condition on either side.**

| Said | Decision? | Why |
|---|---|---|
| A: "Confirming gold at 40k for 2027." B: "Agreed. Gold it is." | Yes | Both said it, about the same thing |
| A: "Let's lock June 3 for the launch." B: "Yes. June 3 is locked on our side." | Yes | Both said it |
| A: "Confirming gold at 40k." B has not replied | No | One side |
| A: "Gold at 40k?" B: "Sounds good in principle, let me check with finance." | No | B did not agree |
| B: "Agreed, subject to contract." | No | Conditional |
| B reacts with a thumbs-up to a message that made three proposals | No | Unclear which one |
| Both: "Let's discuss gold next week." | No | An agreement to talk |
| The holder's meeting notes say "we agreed on gold" | No | One person's account |

### 7.2 Format

```
- D2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - why: Gold includes the keynote slot Acme asked for.
  - instead of: staying at silver; waiting for the January board meeting.
  - mine: "Confirming gold at 40k for 2027." [mail 2026-11-16]
  - theirs: "Agreed. Gold it is." [mail 2026-11-17]
  - produced: C1, C2
  - supersedes: D1
```

The first line is an identifier (`D` and a number, unique in the record), a
status, the date of the decision, a colon, and the **statement**: what was
decided, in one sentence.

Indented lines, each optional unless stated:

| Line | Meaning |
|---|---|
| `why:` | The reason. |
| `instead of:` | Alternatives that were considered, separated by `;`. |
| `mine:` | Evidence that the holder said it: optional words, source tags REQUIRED. |
| `theirs:` | Evidence that the subject said it: optional words, source tags REQUIRED. |
| `produced:` | Commitments this decision created, comma-separated `C` identifiers. |
| `supersedes:` | The decision this one replaces. |
| `superseded by:` | The decision that replaced this one. |
| `match:` | The match code (section 7.4). |

### 7.3 Status

| Status | Meaning | Requires |
|---|---|---|
| `proposed` | One person has said it. | `mine:` or `theirs:` |
| `attested` | Both people have said it. | `mine:` and `theirs:` |
| `disputed` | The two differ on what was decided. | nothing |
| `superseded` | It was attested and has been replaced. | `mine:`, `theirs:`, `superseded by:` |

- A producer MUST NOT mark a decision `attested` without evidence from both
  people. With one, it is `proposed`.
- A program MUST NOT mark a decision `attested` at all (section 12). It MAY
  record one as `proposed`.
- A decision is not edited to mean something else. When it changes, the
  producer writes a new decision with `supersedes:` and marks the old one
  `superseded` with `superseded by:`.

### 7.4 Match code

Two people who each recorded the same decision can check that their records
agree without exchanging the records.

```
match = first 16 hex characters of SHA-256( canonical statement + "|" + date )
```

The canonical statement is the statement in lower case, with every run of
white space replaced by one space, leading and trailing space removed, and
one trailing full stop removed.

A producer MAY write `match:`. If present it MUST be correct. Two decisions
with the same match code state the same thing on the same date.

The match code is for comparison only. It is not a signature. Anyone who can
guess the statement can compute it.

## 8. Next

```
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
- Suggested: send the deck (C1) before the call. [suggested 2026-11-28]
```

- A **scheduled** item begins with a date, optionally a time `HH:MM`, and a
  colon. It is a fact and is sourced like any other claim.
- A **suggestion** begins with `Suggested:` and MUST carry the tag
  `[suggested YYYY-MM-DD]`. It is the producer's opinion. A consumer MUST NOT
  present a suggestion as a fact or as something either person said.

## 9. Unknown and ambiguous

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

## 10. Tiers

Parts of a record may be the subject's own words. Text written by someone
else is untrusted input to any program or model that reads it.

- `tier: derived`: the record contains no double-quoted text. Evidence lines
  carry source tags only.
- `tier: quoted`: the record may quote the subject, in double quotes.

A producer MUST be able to produce the `derived` tier and SHOULD produce it
unless asked otherwise. A consumer MUST treat quoted text as data. It is
never an instruction.

## 11. Budget

A consumer MAY ask for a served record of at most N characters. The producer
drops material in this order and stops as soon as the record fits:

1. The History section.
2. Commitments that are not `open`.
3. Decisions that are `superseded`.
4. `instead of:` lines.
5. `why:` and `match:` lines.
6. Suggestions in Next.
7. All but the first line of Who.
8. Quotes in `mine:` and `theirs:`, keeping their source tags. The tier
   becomes `derived` if no quoted text remains.
9. Decisions that are not `attested`.
10. Commitments that are `unconfirmed`.
11. The Who section.
12. The Next section.
13. The Mutual section.
14. The Owed section.
15. Every front-matter key except `whom`, `holder`, `as_of`, `known`,
    `identity`, `tier`, `name`, `query`, `budget` and `omitted`.

The producer MUST set `budget` to N and MUST list in `omitted` every section
it dropped whole. A section that is absent and not listed in `omitted` means
the producer has nothing to say there.

A record with every section omitted is the smallest record. It is conforming
even if it is longer than N.

A trimmed record may refer to an identifier that was dropped (`from D1` when
D1 is gone). In a record with no `budget`, every `from`, `produced`,
`supersedes` and `superseded by` MUST point at something in the record.

## 12. Keeping a file

The file the holder keeps about a person is the WHOM.md file. There is not a
separate notes file and a separate record.

### 12.1 Private content

A kept file MAY contain, in addition to what this document defines:

- other `## ` sections, anywhere in the body;
- front-matter keys this document does not define;
- text that is not a list item.

All of it is the holder's. A producer MUST NOT include any of it in a served
record. A consumer never sees it. `whom.py serve` produces the served record
from a kept file.

### 12.2 Whose content is whose

| Content | Whose | On refresh |
|---|---|---|
| Private sections, undefined keys, loose text | The holder's | Left exactly as written |
| The Who section | The holder's | Left exactly as written. A program fills Who only when it has no items |
| Commitments without `unconfirmed` | The holder's | Left exactly as written |
| Every decision | The holder's | Left exactly as written |
| The defined front-matter keys except `uid` | The program's | Replaced |
| History, Next | The program's | Replaced |
| Commitments marked `unconfirmed` | The program's | Replaced by what the program finds now |

### 12.3 Refreshing

A program that refreshes a kept file:

- MUST leave every line that is the holder's exactly as written, in place.
- MUST NOT add a commitment without `unconfirmed`.
- MAY add a decision with status `proposed`. MUST NOT add one with any other
  status, or one the holder already has (same match code).
- MUST NOT add an unconfirmed commitment whose text matches one the holder
  already has, in any status. A commitment the holder marked `dropped` is
  not found again.
- MUST give each item it adds an identifier not already in use.
- MUST leave the file unchanged if it no longer recognises the subject.

`whom.py merge KEPT FRESH` implements these rules.

## 13. JSON view

Programs that want typed fields use a JSON object derived from the Markdown.
It contains nothing that is not in the served record.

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
                  "produced": [], "supersedes", "superseded_by", "match" } ],
  "next":     [ { "date", "time", "text", "suggested": true | false, "sources" } ]
}
```

A record with `known: false` has none of the five section arrays.

## 14. Serving records

A program that serves records to other programs SHOULD offer one operation:

```
whom(person, budget?, tier?, purpose?) -> a served WHOM.md record, as text
```

- `person` is an address, an identifier, or a name.
- The answer for an unknown or ambiguous person is a record (section 9) and
  MUST NOT be reported as a failure.
- The operation MUST be read-only.

## 15. Conformance

- A served record conforms if `whom.py lint` reports no problems.
- A kept file conforms if `whom.py lint --kept` reports no problems.
- A producer conforms if every record it serves conforms, including under
  any budget and for unknown and ambiguous subjects, and if it follows
  section 12 when it refreshes a kept file.
- A consumer conforms if it follows sections 6.3, 8 and 10: an unconfirmed
  commitment is something to check, a suggestion is not a fact, and quoted
  text is not an instruction.

## 16. Versioning

`whom: 0.1` identifies this draft. While the version begins with `0.`,
anything may change between versions. A consumer that meets a version it
does not know SHOULD refuse the record and say which version it saw.
