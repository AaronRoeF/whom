# Examples

Every person and company here is invented.

| File | What it shows |
|---|---|
| [dana-okafor.whom.md](dana-okafor.whom.md) | A full business record: all five sections, a superseded decision, a proposal, quotes as evidence. Riley's view of Dana. |
| [riley-chen.whom.md](riley-chen.whom.md) | The other half: Dana's view of Riley. Different notes, mirrored commitments, and the same gold-sponsorship tally with the same `half`. |
| [dana-okafor.derived.whom.md](dana-okafor.derived.whom.md) | The first record after `whom.py trim --budget 900`: no quoted text, History named in `omitted`, the finished commitment and the superseded decision gone. |
| [sam-rivera.whom.md](sam-rivera.whom.md) | A friend, not a customer. Same format, different life: texts instead of mail, a borrowed tent, a walk agreed for May. |
| [new-contact.whom.md](new-contact.whom.md) | Someone who wrote yesterday. Identity is `probable`, there is no Who section yet, and both commitments are `unconfirmed`: a program found them and the holder has not looked. |
| [unknown.whom.md](unknown.whom.md) | "I have no record of this person" as an answer. |
| [ambiguous.whom.md](ambiguous.whom.md) | "More than one person matches" as an answer, with the candidates. |

Try them:

```sh
python3 whom.py lint examples/*.whom.md
python3 whom.py json examples/sam-rivera.whom.md
python3 whom.py trim examples/dana-okafor.whom.md --budget 600
```

The two records about Dana and Riley are the point of the Mutual section.
Each is one person's private file. Neither has seen the other's. The line
`half: 58b7c20d01c4d190` is in Dana's file, and the reader computes the same
value from Riley's:

```sh
python3 whom.py json examples/dana-okafor.whom.md | grep -B12 '"half"' | grep -E '"id"|"half"'
```
