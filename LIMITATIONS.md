# Limitations of 0.1

- **No independent implementations.** The reference reader in this
  repository is the only code that reads or writes the format. Until a second,
  separately written producer or consumer exists, this is a proposal.
- **Agreed means "the owner has evidence from both people", not "both people
  have signed".** A file is one person's. Nothing in 0.1 lets the other
  person confirm or reject a Mutual entry. The match code lets two people
  compare, and that is all.
- **No signatures, no exchange protocol.** How two people's tools would send
  each other a Mutual entry, and how either would prove who wrote it, is not
  specified.
- **Two people only.** Something three people agreed, or something agreed
  between you and an organisation, has no clean representation yet. Record
  it per person.
- **Finding Open lines and Mutual entries is out of scope.** The format
  defines what counts as each, with examples. It does not say how a program
  should detect one in mail or a transcript. Detection will make mistakes,
  which is why an Open line a program adds is marked `unconfirmed` and a
  Mutual entry a program adds is `proposed`.
- **Choosing a next step is out of scope.** A `Next:` line holds the best
  next action. The format does not say how a program should work one out,
  which is why a program marks the line `unconfirmed`.
- **A refresh matches by text.** A promise is the same promise, and a log
  entry is the same entry, when the text matches apart from case and white
  space. If a program words the same thing differently, it is added again.
- **The log only grows.** A refresh never removes a log entry. That includes
  a scheduled entry whose date has passed: it joins the log as written, even
  if the meeting did not take place. The owner removes a wrong entry by
  hand.
- **English keywords.** `I will`, `They will`, the status words, the labels
  `Next`, `Kept`, `They kept`, `Dropped` and `They dropped`, and the section
  names are fixed English strings.
- **The size limit is in characters, not tokens.** Characters are countable
  without knowing which model will read the record.
- **The front matter is a small subset of YAML**: flat keys, scalars and
  inline lists. A general YAML parser will read it; this reader will not read
  general YAML. A YAML 1.1 parser reads `quotes: no` and `quotes: yes` as
  false and true. This reader reads them as the words `no` and `yes`.
