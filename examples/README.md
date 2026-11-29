# Examples

Every person and company here is invented.

| File | What it shows |
|---|---|
| [maya-torres.whom.md](maya-torres.whom.md) | The README's example: a friend asking for startup advice. Who lines for the company, a `Kept:` introduction, a scheduled board meeting, a `Next:` line, an introduction still Open, links to two other files, and a Mutual entry. |
| [omar-haddad.whom.md](omar-haddad.whom.md) | The other end of an introduction: a `Related:` line that links back to Maya, and the introduction in the log. |
| [dana-okafor.whom.md](dana-okafor.whom.md) | A full record: all four sections, labelled Who lines, an interaction log, a `Next:` line, an Open line marked `done`, a superseded Mutual entry, a proposed one, quotes as evidence. Riley's view of Dana. |
| [riley-chen.whom.md](riley-chen.whom.md) | Dana's view of Riley. Different notes, mirrored Open lines, and the same gold-sponsorship Mutual entry with the same match code. |
| [dana-okafor.small.whom.md](dana-okafor.small.whom.md) | The first record after `whom.py trim --max-chars 900`. |
| [dana-okafor.file.whom.md](dana-okafor.file.whom.md) | A file: the four sections, a `## Private` section for what is sensitive, and the owner's own keys, meeting prep and ideas. Check it with `lint --file`; `serve` shows the record a program would get. |
| [sam-rivera.whom.md](sam-rivera.whom.md) | A friend: labelled Who lines for family, interests and topics, a `Kept:` line in History, and a Mutual entry marked `done`. |
| [new-contact.whom.md](new-contact.whom.md) | Someone who wrote yesterday. Identity is `probable`, the Who line and the one Open line are `unconfirmed`, and the unanswered question is a History fact, not an Open line. |
| [unknown.whom.md](unknown.whom.md) | Nothing on this person. |
| [ambiguous.whom.md](ambiguous.whom.md) | More than one person matches. |

```sh
python3 whom.py lint examples/sam-rivera.whom.md
python3 whom.py lint --file examples/dana-okafor.file.whom.md
python3 whom.py serve examples/dana-okafor.file.whom.md
python3 whom.py trim examples/dana-okafor.whom.md --max-chars 600
```
