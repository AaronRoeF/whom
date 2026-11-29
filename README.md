# WHOM.md

**One Markdown file per person that answers: who is this person to me?**

## What you get

- **You stop re-explaining people to your tools.** Who someone is to you, what
  you owe each other and what you have agreed is written once. Your mail
  client, your meeting prep and your assistant all read the same file.
- **Your assistant stops making it up.** Every line carries where it came from
  and when. "I have no record of this person" is a normal answer, not a
  failure and not an invitation to guess.
- **Nobody tells you "we agreed" when you didn't.** A decision counts as
  agreed only with evidence from both of you. One side is a proposal.
- **You can read it and fix it.** It is a text file. Open it, correct a line,
  save. The correction stays, because a refresh never overwrites what you
  wrote.
- **It costs a fraction.** The person below fits in under 900 characters.
  Asking eight systems for raw records and passing on 3,500 characters from
  each puts 28,000 in front of a model to answer the same question, again for
  every message from that person.
- **Other people's words cannot steer your assistant.** Anything the other
  person wrote is labelled as theirs, and there is a form of the record that
  contains none of it.

If you build tools: one shape to read in place of every connector's JSON, a
linter that tells you whether a record conforms, and a size the caller sets.

## Four letters, then what's next

- **W**ho they are to you.
- **H**istory: when you last spoke, and how.
- **O**wed: what you have promised each other, in each direction.
- **M**utual: what you have both agreed, and why.

…and then **Next**: what is coming, and what to do about it.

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

The full version of the same person, with history, reasons and quotes, is
[`examples/dana-okafor.whom.md`](examples/dana-okafor.whom.md). There are
seven examples, including a friend, a brand-new contact, and
[the other person's file about the same decision](examples/riley-chen.whom.md).
See [`examples/`](examples).

## Why it is built this way

Each choice was made for something you get out of it. The short version:

| Choice | What you get |
|---|---|
| A file, not a live lookup every time | The same answer every time, in milliseconds, that you can correct, and decisions that stay decided |
| Markdown, not JSON | You can read and edit it; the same record is about 40% smaller than its own JSON |
| One file per person, not per thread | The right context wherever that person shows up, and never someone else's |
| A source and date on every line | You can check any claim in one step and see what is stale |
| Both sides' evidence for a decision | You are never told you agreed on the strength of your own email |
| Replace decisions, never edit them | You can always see what was agreed before and when it changed |
| "Unknown" is an answer | A new contact is called new, not given an invented history |
| A size budget with a fixed cutting order | You set what a question costs; open promises and agreed decisions go last |
| Two tiers | Text someone else wrote is never treated as an instruction |
| `unconfirmed` and `Suggested:` | You can always tell what you said from what a program guessed |

The reasoning, and what each choice costs, is in [WHY.md](WHY.md).

## Why "tally"

A decision in the Mutual section is called a tally. A tally stick was a
medieval receipt: a debt was notched into a stick, the stick was split down
its length, and each party kept half. The record was good only if the two
halves matched.

The Mutual section is the one part of a WHOM.md file that both people could
hold. Everything else is your private view of them; a tally should read the
same in their file about you. Each tally has a short `half`, computed from
its statement and date, so two people can check that their halves match
without showing each other anything else. In 0.1 that is a comparison aid,
not a signature.

## Use the reference reader

One file, Python 3.9 or later, no dependencies.

```sh
python3 whom.py lint examples/*.whom.md                          # check files against the spec
python3 whom.py json examples/dana-okafor.whom.md                # the JSON view, for programs
python3 whom.py trim examples/dana-okafor.whom.md --budget 900   # cut to fit
python3 whom.py merge kept.whom.md fresh.whom.md                 # refresh a kept record
python3 whom.py half "Acme takes the gold sponsorship for 2027 at \$40,000." 2026-11-17
python3 -m unittest discover -s tests                            # the test suite
```

## Where things are

| File | What it is |
|---|---|
| [SPEC.md](SPEC.md) | The format, precisely |
| [WHY.md](WHY.md) | Why each choice was made, and what it cost |
| [whom.py](whom.py) | Reference reader: lint, JSON view, trim, merge, half |
| [examples/](examples) | Seven records, all invented |
| [PRIVACY.md](PRIVACY.md) | What a record should and should not contain, and where it may go |
| [LIMITATIONS.md](LIMITATIONS.md) | What 0.1 does not do |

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
