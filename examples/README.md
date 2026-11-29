# Examples

Every person and company here is invented.

| File | What it shows |
|---|---|
| [dana-okafor.whom.md](dana-okafor.whom.md) | A full record: all four sections, labelled Who lines, a superseded Mutual entry, a proposal, quotes as evidence. Riley's view of Dana. |
| [riley-chen.whom.md](riley-chen.whom.md) | Dana's view of Riley. Different notes, mirrored Owed entries, and the same gold-sponsorship Mutual entry with the same match code. |
| [dana-okafor.derived.whom.md](dana-okafor.derived.whom.md) | The first record after `whom.py trim --budget 900`. |
| [dana-okafor.kept.whom.md](dana-okafor.kept.whom.md) | A kept file: the four sections, a `## Private` section for what is sensitive, and the holder's own keys, call log and ideas. Check it with `lint --kept`; `serve` shows what a program would get. |
| [sam-rivera.whom.md](sam-rivera.whom.md) | A friend: labelled Who lines for family, interests and topics. |
| [new-contact.whom.md](new-contact.whom.md) | Someone who wrote yesterday. Identity is `probable`, there is no Who section, the one Owed entry is `unconfirmed`, and the unanswered question is a History fact, not something owed. |
| [unknown.whom.md](unknown.whom.md) | No record of this person. |
| [ambiguous.whom.md](ambiguous.whom.md) | More than one person matches. |

```sh
python3 whom.py lint examples/sam-rivera.whom.md
python3 whom.py lint --kept examples/dana-okafor.kept.whom.md
python3 whom.py serve examples/dana-okafor.kept.whom.md
python3 whom.py trim examples/dana-okafor.whom.md --budget 600
```
