# Changelog

## 0.1 (draft, unreleased)

First draft of the format.

- `SPEC.md`: the five sections; sources on every claim; strict definitions of
  a commitment and a decision, with examples of what does and does not count;
  unknown and ambiguous answers; tiers; budgets; one kept file per person that
  may hold the holder's private notes; the rules for refreshing it.
- `README.md`: the problem, what you get, the format at a glance, why each
  choice was made, and fourteen requirements written in EARS.
- `tests/test_requirements.py`: one test per requirement, and checks that the
  README's requirements are in EARS form and each has a test.
  `tests/mutants.py` breaks the reader once per requirement and expects that
  requirement's test to fail.
- `whom.py`: reference reader (lint, serve, JSON view, trim, merge, match).
  Standard library only.
- Eight examples and a test suite.
