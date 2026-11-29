# WHOM.md

One small file per person that tells you, and every tool you use, where the
two of you stand.

**What you promised. What they promised. What you both decided. What is
next.** Every line has a source and a date.

A WHOM.md file is a distillation of one relationship. It is built from your
mail, calendar, messages, notes and CRM, once, and refreshed as things
change. Your tools read the file. They stop rebuilding the picture from raw
records on every request.

It is not a contacts manager. A contact card holds a name and a number. A
WHOM.md file holds the state of a relationship.

```
 mail   calendar   messages   notes   CRM
   \       |          |         |      /
    +------+-----+----+---------+-----+
                 |
                 v   distilled once, refreshed as things change
        dana-okafor.whom.md      (under 900 characters)
                 |
    +------------+-------------+-------------+
    v            v             v             v
   you      mail client   meeting prep   assistant
```

> **Status: draft 0.1.** A proposal with a reference reader and tests. No
> independent implementations yet. Expect changes.

## The problem

- Your history with a person is scattered across mail, calendar, messages,
  notes and a CRM.
- Every tool rebuilds the picture from raw records on every request. That is
  slow, and you pay for it each time.
- The rebuilt summary changes from run to run. A wrong one cannot be
  corrected.
- Nothing stops a tool from mixing up two people.
- Nothing stops a tool from reporting an agreement only one of you stated.

## What you get

- **One picture.** Every tool reads the same file.
- **Promises, both ways.** What you owe them and what they owe you.
- **Real decisions.** Agreed only when both of you said so.
- **Proof.** A source and a date on every line.
- **Control.** It is a text file. A refresh never changes what you wrote.
- **Small.** A full record fits in under 900 characters.
- **No guessing.** Someone it does not know is reported as unknown.
- **Their words kept apart.** A record can exclude all text written by
  anyone else.

## The sections

| | Section | Answers |
|---|---|---|
| **W** | Who | Who is this person to me? |
| **H** | History | When did we last speak, and how? |
| **O** | Owed | What have we each said we will do? |
| **M** | Mutual | What have we both decided, and why? |
| | Next | What is coming up? |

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
- Runs sponsorships for Acme Robotics; our sponsor contact for the 2027 summit. [crm 2026-11-20]

## Owed
- C1 I owe: Send the sponsor deck and the gold-tier terms. (open, due 2026-11-30, from D2) [meeting-notes 2026-11-16]
- C2 They owe: Return the signed order form. (open, from D2) [mail 2026-11-17]

## Mutual
- D2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - mine: [mail 2026-11-16]
  - theirs: [mail 2026-11-17]
  - produced: C1, C2

## Next
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
```

More in [`examples/`](examples): the full version of this record, the other
person's file about the same decision, a friend, a new contact, and a kept
file with private notes.

## Commitments and decisions

These two words have strict meanings here.

**A commitment** is a specific thing one person said, explicitly and
unequivocally, that they will do.

| Said | Commitment? | Why |
|---|---|---|
| "I'll send the deck by Friday." | Yes | First person, specific, no hedge |
| "We will refund the March invoice." | Yes | Speaking for their own side, specific |
| "I'll try to get you the deck this week." | No | Hedged |
| "If legal signs off, we'll sponsor." | No | Conditional |
| "Can you send the deck?" | No | A request. The person asked has said nothing |
| "It would be great to see the deck." | No | A wish |
| "We should get coffee sometime." | No | No specific action |
| No reply to your question | No | Silence is not a promise to answer |

**A decision** is a specific thing both people said, explicitly and
unequivocally, is decided.

| Said | Decision? | Why |
|---|---|---|
| A: "Confirming gold at 40k for 2027." B: "Agreed. Gold it is." | Yes | Both said it, about the same thing |
| A: "Let's lock June 3 for the launch." B: "Yes. June 3 is locked on our side." | Yes | Both said it |
| A: "Confirming gold at 40k." B has not replied | No | One side. Recorded as `proposed` |
| A: "Gold at 40k?" B: "Sounds good in principle, let me check with finance." | No | B did not agree |
| B: "Agreed, subject to contract." | No | Conditional |
| B reacts with a thumbs-up to a message that made three proposals | No | Unclear which one |
| Both: "Let's discuss gold next week." | No | An agreement to talk |
| Your meeting notes say "we agreed on gold" | No | One person's account. `proposed` until their words are on record |

A program may record a commitment it finds only if the text meets the
definition, and must mark it `unconfirmed` until you confirm it. A program
may propose a decision. It may never mark one as agreed.

## One file per person

The file you keep about a person is the WHOM.md file. There is no second
file.

- **The five sections** are what programs read.
- **Anything else is yours.** Other sections (a call log, ideas, private
  notes) and your own front-matter keys stay in the file. They are never
  handed to a program. `whom.py serve` shows exactly what a program would get.
- **A refresh changes only what a program owns:** the defined header keys,
  History, Next, and commitments still marked `unconfirmed`. Who, confirmed
  commitments, decisions and your private sections come back exactly as you
  wrote them.

## Why it is built this way

| Choice | You get | It costs |
|---|---|---|
| A kept file, not a live lookup | The same answer each time, fast, and you can correct it | It can go stale, so every line is dated |
| Markdown, not JSON | You can read and edit it. About 40% smaller in the examples | A strict line format and a linter, not a standard validator |
| One file per person, not per thread | Context follows the person across channels | A decision among three people is recorded per person |
| A source and date on every line | Any claim can be checked | Longer lines |
| Both people's words for a decision | No agreement on the strength of your own email | Some real agreements stay `proposed` |
| Decisions replaced, not edited | The history of what was decided | Records grow |
| Unknown and ambiguous are answers | A new contact is reported as new | Two more cases to handle |
| A size budget with a fixed cutting order | The caller sets the size. Open commitments and agreed decisions go last | The order is a judgement |
| Two tiers | A record with none of the other person's text | A drier record |
| `unconfirmed` and `Suggested:` | What you said is kept apart from what a program found | Nothing |

**Why a kept file, not a live lookup.** A live lookup queries every system
and has a model summarise the results, on every request. It is slow, it
costs money each time, the summary varies, and a wrong summary cannot be
corrected. A commitment or a decision happens once, on a date, with
evidence. Record it once. Live sources still feed the file: a program
refreshes the parts it owns.

**Why Markdown, not JSON.** People edit this file by hand. Markdown is also
smaller: three of the examples are 871, 1,616 and 2,185 characters as
Markdown, and 1,420, 2,801 and 3,635 as compact JSON. Programs that want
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

**Commitments and decisions**

- **R5.** IF a decision lacks evidence from either person, THEN the reader SHALL reject the status `attested`.
- **R6.** WHEN a program refreshes a kept file, the program SHALL add only commitments marked `unconfirmed`.
- **R7.** WHEN a program refreshes a kept file, the program SHALL add only decisions with the status `proposed`.
- **R8.** IF a decision is marked `superseded`, THEN the record SHALL name the decision that replaced it.
- **R9.** WHEN two people record the same statement on the same date, the reader SHALL compute the same match code for both.

**Keeping and serving**

- **R10.** WHEN a program refreshes a kept file, the program SHALL leave every line the holder wrote unchanged.
- **R11.** WHEN a program serves a kept file, the program SHALL remove every private section and every key the format does not define.
- **R12.** WHEN a consumer sets a size budget, the program SHALL return a record within the budget that lists every section it left out.
- **R13.** WHILE a record is over its budget, the program SHALL drop the History section before any commitment or decision.
- **R14.** The JSON view SHALL contain nothing that is absent from the served record.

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
- **Architecture decision records**: decisions are superseded, not edited,
  and the alternatives are written down with the decision.
- **AGENTS.md, SKILL.md, llms.txt**: plain Markdown files read by both people
  and models.
- **EARS** (Mavin et al., 2009): the syntax the requirements above are
  written in.

## License

Apache-2.0. See [LICENSE](LICENSE).
