# Changelog

## 0.1 (draft, unreleased)

First draft of the format.

- `SPEC.md`: the four sections (Who, History, Open, Mutual); sources on
  every claim; Open (what one of you said you will do and has not done yet)
  and Mutual (what you have agreed together) with strict definitions and
  examples of what does and does not count; an Open line marked `done` or
  `dropped` is filed in History at the next refresh; a Mutual entry can be
  marked `done`; an optional interaction log of dated History entries that a
  refresh adds to and never removes from; labels on Who and History lines,
  so the format extends without a change to the spec; `Next:` lines for the
  best next action; `unconfirmed` on any line a program wrote; unknown and
  ambiguous answers carried by `identity`; `quotes: no|yes`; a size limit
  (`max_chars`); `fresh_until`; one file per person that may hold a
  `## Private` section and the owner's own notes; the rules for refreshing
  it.
- `README.md`: what the format is and is not, why use it, the format at a
  glance, why each choice was made, and twenty requirements written in
  EARS.
- `tests/test_requirements.py`: one test per requirement, and checks that the
  README's requirements are in EARS form and each has a test.
  `tests/mutants.py` breaks the reader once per requirement and expects that
  requirement's test to fail.
- `whom.py`: reference reader (lint, serve, JSON view, trim, merge, match).
  Standard library only.
- Eight examples and a test suite.
