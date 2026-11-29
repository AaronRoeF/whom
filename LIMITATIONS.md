# Limitations of 0.1

- **No independent implementations.** The reference reader in this
  repository is the only code that reads or writes the format. Until a second,
  separately written producer or consumer exists, this is a proposal.
- **Attested means "the holder has evidence from both sides", not "both sides
  have signed".** A record is one person's file. Nothing in 0.1 lets the other
  person confirm or reject a decision. The match code lets two people compare,
  and that is all.
- **No signatures, no exchange protocol.** How two people's tools would send
  each other a decision, and how either would prove who wrote it, is not
  specified.
- **Two people only.** A decision made by three people, or between you and an
  organisation, has no clean representation yet. Record it per person.
- **Finding commitments is out of scope.** The format defines what counts as
  a commitment and a decision, with examples. It does not say how a program
  should detect one in mail or a transcript. Detection will make mistakes,
  which is why anything a program finds is marked `unconfirmed`.
- **English keywords.** `I owe`, `They owe` and the section names are fixed
  English strings.
- **No advice.** A record states facts. It does not suggest a next step;
  that is left to whoever reads it.
- **Budgets are in characters, not tokens.** Characters are countable without
  knowing which model will read the record.
- **The front matter is a small subset of YAML**: flat keys, scalars and
  inline lists. A general YAML parser will read it; this reader will not read
  general YAML.
