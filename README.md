# WHOM.md

**One Markdown file per person that answers: who is this person to me?**

Before you reply to someone, walk into a meeting with them, or let an agent act
on your behalf with them, you need the same few things:

- **W**ho they are to you.
- **H**istory: when you last spoke, and how.
- **O**wed: what you have promised each other, in each direction.
- **M**utual: what you have both agreed, and why.

…and then what happens **next**.

Today that knowledge is scattered across mail, calendars, chat, a CRM and your
own memory. Every tool that needs it rebuilds it from scratch, usually by
handing a model a pile of raw records and hoping. WHOM.md is a small, plain
format for writing it down once, so a person can read it and a program can
rely on it.

> **Status: draft 0.1.** A proposal with a reference reader and tests. There
> are no independent implementations yet. Expect it to change.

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
- O1 I owe: Send the sponsor deck and the gold-tier terms. (open, due 2026-11-30, from T2) [meeting-notes 2026-11-16]
- O2 They owe: Return the signed order form. (open, from T2) [mail 2026-11-17]

## Mutual
- T2 attested 2026-11-17: Acme takes the gold sponsorship for 2027 at $40,000.
  - mine: [mail 2026-11-16]
  - theirs: [mail 2026-11-17]
  - produced: O1, O2

## Next
- 2026-12-03 10:00: Contract review call. [calendar 2026-11-28]
```

That is a complete record in under 900 characters. The full version of the
same person, with history, reasons and quotes, is in
[`examples/dana-okafor.whom.md`](examples/dana-okafor.whom.md).

## The ideas it rests on

**Every claim says where it came from and when.** Each line ends in a source
and a date, like `[mail 2026-11-17]`. A reader can check it; a program can
tell fresh from stale.

**Agreement is never inferred from one side.** A decision in the Mutual
section is called a *tally*. It is `attested` only when the record points to
evidence from both people. With one side it is `proposed`. A wrong "we agreed"
is worse than a missing one.

**Decisions are replaced, not rewritten.** A tally that no longer holds is
marked `superseded` and names its successor. The history of what you agreed
stays intact.

**Promises point at the decision that produced them.** A commitment can say
`from T2`, so "send the deck" carries its own reason.

**"I don't know this person" is an answer.** So is "more than one person
matches". Neither is an error, and neither is a guess.

**The asker sets the size.** A record can be cut to fit a character budget.
The format fixes the order things are dropped in, and what was left out is
named, so a short record is never mistaken for an empty one.

**Their words are labelled as theirs.** A record is either `derived` (facts
and pointers only) or `quoted` (it includes text the other person wrote).
Anything they wrote is data, never an instruction.

**It is about someone else.** A WHOM.md file is one person's private view of
another person. It is meant to stay on your own machine unless you decide
otherwise. See [PRIVACY.md](PRIVACY.md).

## Why "tally"

A tally stick was a medieval receipt: a debt was notched into a stick, the
stick was split down its length, and each party kept half. The record was
good only if the two halves matched.

The Mutual section is the one part of a WHOM.md file that both people could
hold. Everything else is your private view of them; a tally should read the
same in their file about you. Each tally has a short `half`, computed from
its statement and date, so two people can check that their halves match
without showing each other anything else. In 0.1 that is a comparison aid,
not a signature. Signed tallies are future work.

## Use the reference reader

One file, Python 3.9 or later, no dependencies.

```sh
python3 whom.py lint examples/*.whom.md                       # check files against the spec
python3 whom.py json examples/dana-okafor.whom.md             # the JSON view, for programs
python3 whom.py trim examples/dana-okafor.whom.md --budget 900   # cut to fit
python3 whom.py half "Acme takes the gold sponsorship for 2027 at \$40,000." 2026-11-17
python3 -m unittest discover -s tests                         # the test suite
```

Markdown is the form people read and write. The JSON view is derived from it
for programs that want typed fields; nothing is stored in JSON that is not in
the Markdown.

## Where things are

| File | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The format, precisely |
| [whom.py](whom.py) | Reference reader: lint, JSON view, trim, half |
| [examples/](examples) | A full record, a small one, an unknown person, an ambiguous match |
| [PRIVACY.md](PRIVACY.md) | What a record is allowed to contain and where it may go |
| [LIMITATIONS.md](LIMITATIONS.md) | What 0.1 does not do |

All people and companies in this repository are invented.

## Prior art

- **vCard and JSContact** ([RFC 9553](https://www.rfc-editor.org/rfc/rfc9553))
  describe who a person *is*. The front matter of a WHOM.md file maps onto
  JSContact; the rest describes who they are *to you*, which those formats do
  not attempt.
- **Architecture decision records** gave us "supersede, never edit" and the
  habit of writing down the alternatives next to the decision.
- **AGENTS.md, SKILL.md, llms.txt**: plain Markdown conventions that people
  and models both read turned out to spread further than schemas do.

## License

Apache-2.0. See [LICENSE](LICENSE).
