"""
Unit steps: exact computations on an object (points, a function, a sequence) that a
generator asks as one sub-part.

A generator's construction draws the object and guarantees its niceness; a step
computes one answer from the object alone, never from the construction's hidden
parameters, so any construction can ask it. Steps hold no text — the memo lines
that show a step live beside the templates (``worksheets/templates/_*_steps.py``).
See docs/unit-steps-survey.md.
"""
