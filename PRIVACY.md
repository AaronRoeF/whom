# Privacy

A WHOM.md file is one person's private notes about another person. The
person it is about did not write it and usually does not know it exists.
That is true of any address book or notebook, but this format is designed to
be read by programs, so the limits are stated here.

## What a file should contain

- What you need to treat the person well: who they are to you, what you have
  promised each other, what you have agreed, what is coming up.
- Facts with a source and a date.

## What a file should not contain

- Message bodies. A quote in a Mutual entry is one sentence of evidence, not a
  transcript. A log entry says what happened in a few words, not what was
  written. A record with `quotes: no` carries no quoted text at all, and
  producers should default to it.
- Health, finances, personal trouble, or anything else the person would be
  surprised to see handed to a program. Family and interests belong in Who
  when the person told you them freely. Anything sensitive goes under
  `## Private` in the file, which is never handed to a program. Keep that
  section light too: a file full of sensitive facts about people is a
  honeypot. What is truly private is better kept elsewhere, or not written
  down.
- Assessments of character. "Prefers short emails" is useful. A judgement of
  the person is not what this format is for.

## Where a file and a record may go

- A file is meant to stay on its owner's own machine.
- A record is what a program is handed. Handing a record to a program or a
  model sends everything in it to whoever runs that program or model. A
  producer should say plainly whether a record contains quotes, and a
  consumer should ask for the smallest size limit and a record without
  quotes unless it needs more.
- The Mutual section is the only part designed to be compared with the other
  person, and only through the match code, which reveals nothing unless the
  other side already holds the same statement.
- A file may hold private sections and keys of your own. They are never
  part of a record. `whom.py serve` shows what a program would get.

## Things to know before relying on this

- A written log of what two people agreed can be requested in a legal
  dispute, and a Mutual entry can read like a contract. It is not one, but
  write statements you would be content to see quoted.
- In some places, keeping structured records about identifiable people brings
  legal duties, including a person's right to see what is held about them.
  This document is not legal advice.
- The match code is a short hash of the agreed statement and its date.
  Anyone who can guess the statement can compute it. Do not treat it as
  secret.
