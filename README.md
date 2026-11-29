# WHOM.md

One Markdown file per person. It answers: who is this person to me?

> **Status: draft 0.1.** A proposal with a reference reader and tests. No
> independent implementations yet. Expect changes.

## What you get

- **You write it once.** Who someone is to you, what you have promised each
  other and what you have decided together live in one file. Your mail
  client, your meeting prep and your assistant read the same file.
- **Every line has a source and a date.** You can check it. A program can
  tell a fact from last week from one from last year.
- **"We agreed" means both of you said so.** A decision is recorded as
  agreed only with each person's own words as evidence.
- **You can read it and fix it.** It is a text file. A refresh by a program
  never changes what you wrote.
- **It is small.** The example below is under 900 characters.
- **An unknown person is reported as unknown.** A program does not guess.
- **Their words are marked as theirs.** There is a form of the record that
  contains no text written by anyone else.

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

| Choice | What you get | What it costs |
|---|---|---|
| A kept file, not a live lookup each time | The same answer every time, fast. You can correct it. A decision stays decided | A file can be stale, so every line carries its date |
| Markdown, not JSON | You can read and edit it. It is smaller | No off-the-shelf validator, so there is a strict line grammar and a linter |
| One file per person, not per thread | The context follows the person across mail, meetings and messages | Decisions among three or more people are recorded per person |
| A source and date on every line | Any claim can be checked in one step | Lines are longer |
| Both people's words for a decision | You are not told you agreed on the strength of your own email | Some real agreements stay `proposed` until you record their words |
| Decisions are replaced, not edited | You can see what was decided before and when it changed | Records grow |
| "Unknown" and "ambiguous" are answers | A new contact is reported as new | Readers handle two more cases |
| A size budget with a fixed cutting order | The caller sets the size. Open commitments and agreed decisions are cut last | The order is a judgement and may need revising |
| Two tiers | A record can exclude all text written by other people | The form without quotes is drier |
| `unconfirmed` and `Suggested:` | You can tell what you said from what a program found | None |

**Why a kept file and not a live lookup.** A live lookup queries mail,
calendar and other systems each time and has a model summarise the results.
That is slow and is paid for again on every message from the same person.
The summary differs from run to run, and a wrong summary cannot be
corrected because it is rebuilt each time. A commitment or a decision is
established once, on a date, with evidence. It should be recorded, not
re-derived. Live sources still feed the file. A program refreshes the parts
it owns on a schedule or on request.

**Why Markdown and not JSON.** People edit this file by hand, so it has to
be easy to edit by hand. It is also smaller: three of the examples are 871, 1,616 and 2,185 characters as Markdown, and 1,420, 2,801 and 3,635 as compact JSON. Programs that want typed fields get a JSON view generated from
the Markdown (`whom.py json`).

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
```

## Files

| File | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The format |
| [whom.py](whom.py) | Reference reader |
| [examples/](examples) | Eight records, all invented |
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

## License

Apache-2.0. See [LICENSE](LICENSE).
