# Why it is built this way

Each section starts with what you get, then the choice, then what it cost.

## Why a file, and not a live lookup every time?

**What you get:** the same answer every time, in milliseconds, that you can
open and correct, and decisions that stay decided.

The obvious way to answer "who is this person to me?" is to ask at the moment
of need: query mail, the calendar, the CRM and the notes, hand the results to
a model, and let it summarise. That works, and it has five problems.

- **It is slow.** Every system is a round trip, and the slowest one sets the
  pace.
- **It is paid for again and again.** Raw records are large. The same person
  is looked up for every message they send and every meeting they attend.
- **It is not stable.** A model summarising the same records twice writes two
  different summaries.
- **You cannot correct it.** If the summary is wrong, there is nowhere to fix
  it. Tomorrow it is rebuilt, wrong again.
- **Some things cannot be recomputed at all.** Whether two people agreed on
  something was settled once, on a particular day, with particular evidence.
  It should not be re-derived by a model each morning.

So a record can be kept. A kept record holds two kinds of content. What you
wrote or confirmed is yours: who they are to you, your confirmed commitments,
every tally. What a program derives is replaceable: dates of contact, what is
on the calendar, commitments it thinks it found. A refresh renews the second
kind and never touches the first. Live sources still feed the record. They
feed it through the file, on a schedule or on demand, and not through a model
at the moment you need an answer.

**What it cost:** a file can be stale. That is why the header has `as_of`,
why every line carries its own date, and why the format says exactly which
parts a program may replace.

## Why Markdown, and not JSON?

**What you get:** you can open the record in any editor, read it, and fix it.
A model reads it for less.

The readers of this file are a person and a language model. Neither needs
braces.

- **You will edit it.** The parts that matter most are yours to write. A
  format people edit by hand has to be pleasant to edit by hand.
- **It is smaller.** The three longest examples here are 802, 1,616 and 2,185
  characters as Markdown. Their own JSON views, with no white space, are
  1,367, 2,799 and 3,632: about 70% larger for the same facts.
- **It diffs.** A changed line is a changed line.
- **This is what spreads.** AGENTS.md, SKILL.md and llms.txt are plain
  Markdown conventions, and they travelled further and faster than schemas.

**What it cost:** JSON comes with validators; Markdown does not. So the lines
that carry meaning have a strict grammar, there is a linter, and programs
that want typed fields get a JSON view generated from the Markdown. Nothing
is in the JSON that is not in the Markdown.

## Why one file per person, and not per thread, deal or company?

**What you get:** the right context wherever that person shows up, in mail,
in a meeting, in a text, and never somebody else's.

Tools that attach context to a thread rebuild it for every thread, and can
attach it to the wrong one. We found this in a real mail assistant's code: a
reply to one person could be drafted from a briefing about another, because
the briefing belonged to whichever conversation happened to be open. Threads end. A promise to a
person outlives the thread it was made in.

**What it cost:** a decision among three people, or between you and an
organisation, has no clean home yet. For now it is recorded per person.

## Why a source and a date on every line?

**What you get:** you can check any claim in one step, and you can see what
is stale.

A briefing with no sources has to be trusted whole or not at all. With
`[mail 2026-11-17]` on the end of a line you know where to look, and a
program can prefer a fact from last week to one from last year. A producer
that cannot source a claim leaves it out.

**What it cost:** records are a little longer, and a producer has to track
where things came from. That is work it should have been doing anyway.

## Why does a decision need evidence from both people?

**What you get:** you are never told "we agreed" on the strength of your own
email.

Software that reads one mailbox sees one side. It sees you write "confirming
gold at 40k" and concludes there is a deal. The format refuses that step. A
tally is `attested` only when the record points at something the other person
said. Until then it is `proposed`, and it says so.

A wrong "we agreed" is worse than a missing one. It gets acted on.

**What it cost:** some real agreements will sit as proposals because the
evidence is a handshake or a phone call. You can attest those yourself, by
citing your notes of the call. The format only stops a program doing it for
you.

## Why replace a decision instead of editing it?

**What you get:** you can always answer "what did we agree before, and when
did it change?"

Agreements move: silver becomes gold, May becomes June. If the old line is
overwritten, the record says you always agreed on gold, and anything that was
done under the silver agreement now looks like a mistake. A superseded tally
keeps the old decision, its date and its reason, and points at what replaced
it.

**What it cost:** records grow. Superseded tallies are among the first things
dropped when a record is cut to a budget.

## Why is "I don't know this person" an answer?

**What you get:** a new contact is called new. They are not given an invented
history, and they are not given someone else's.

A lookup that must return something will return something. Matching
`ann@example.com` inside `joann@example.com` and answering with Joann's
history is worse than answering nothing. So "unknown" and "more than one
person matches" are ordinary, conforming records. A tool that receives one
knows what to do: say so, or ask.

**What it cost:** consumers have to handle two more cases. They had to
anyway; this makes them visible.

## Why a size budget, with a fixed order for what gets cut?

**What you get:** you decide what a question costs, and the last things to go
are the ones that would hurt most to forget.

A reply to a newsletter does not need the same record as a contract
negotiation. The asker names a size. What is cut first is history, then
finished business, then the reasons behind decisions, then background. Open
promises you have confirmed and decisions you have both attested go last.

The order is fixed by the format, so two tools cut the same record the same
way. What was dropped whole is named in the header, so a short record is
never mistaken for an empty one.

The budget is in characters, not tokens. Characters can be counted without
knowing which model will read the record.

**What it cost:** the order is a judgement, and it will be wrong for some
uses. It is one list in the spec, and it is the first thing we expect to
revise.

## Why two tiers?

**What you get:** text someone else wrote cannot steer your assistant, and
their words do not leave your machine unless you choose.

Mail is written by other people, including people who would like your
assistant to do something for them. A record in the `derived` tier contains
no quoted text at all, only facts and pointers to evidence. The `quoted` tier
may include a sentence of theirs as evidence, in quotation marks, and
anything in quotation marks is data. Producers default to `derived`.

**What it cost:** the derived tier is drier. "They agreed [mail 2026-11-17]"
tells you less than their actual words. You can ask for the quoted tier when
you want them.

## Why `unconfirmed` and `Suggested:`?

**What you get:** you can always tell what you said from what a program
guessed.

A program that reads your mail will find things that look like promises. Some
are. The format lets it write them down, marked `unconfirmed`, and forbids it
from removing the mark. Only you do that. The same goes for advice: a line
that begins `Suggested:` is the program's opinion, tagged as such, and may not
be shown as a fact.

If you mark a found commitment `dropped`, the program does not find it again.

**What it cost:** nothing a careful tool would not already do. It costs a
careless one the ability to blur the line.

## Why is Next in the file?

**What you get:** the record ends in something to do, not only something to
know.

The reason to look someone up is that something is about to happen: a reply,
a call, a meeting. What is scheduled is a fact and is sourced like one. What
is suggested is labelled.

**What it cost:** Next goes stale fastest. It is the program's to replace on
every refresh.

## Why build on JSContact instead of defining identity?

**What you get:** your address book already speaks it.

Names, addresses and numbers are a solved problem with an IETF standard. The
header of a WHOM.md file maps onto JSContact field for field. This format
adds only what that one does not attempt: what a person is to you.

**What it cost:** the header is a flat subset, not full JSContact. A record
is not a replacement for a contact card.

## Why a matching `half`, and not signatures?

**What you get:** two people can check today that they recorded the same
decision, with no accounts, keys or servers, and without showing each other
the rest of their files.

Each tally has a short code computed from its statement and its date. If
yours matches mine, we wrote down the same thing.

**What it cost:** it proves nothing about who wrote the record, and anyone who
can guess the statement can compute the code. It is a comparison aid. Signed
tallies, and a way to exchange them, are the obvious next step and are not in
0.1.

## Why four letters?

**What you get:** the name tells you what is inside.

**W**ho, **H**istory, **O**wed, **M**utual: the sections, in order, and the
question the file answers. To whom am I speaking?
