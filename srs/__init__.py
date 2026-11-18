"""
Spaced repetition, a prototype. Skills (qualified ops) are scheduled from per-move
evidence and served as (problem, ask) items at fresh seeds; one day's items are that
day's route. See docs/ops-srs/design.md.

- ``items``: the programme (which problems and asks), and which skill each op is.
- ``schedule``: FSRS state per skill folded from the evidence ledger, and a day's
  route.
- ``simulate``: a simulated student over seeds, and a week of routes.
- ``page``: the draft page showing one day of a simulated student's route.
"""
