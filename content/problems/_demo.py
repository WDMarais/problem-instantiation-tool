"""Helpers shared by the problem modules' ``__main__`` demo blocks.

Those blocks import the engine and registry inside ``if __name__ == "__main__":``
on purpose: a problem module is data and imports only ``schemas`` (about 0.7 s
cold), while the engine pulls in sympy (about 4.5 s cold). Every tool that reads
the problems without running them (the change gate, scaffold, the tests' collection)
would pay that at import if the demo imports sat at the top.
"""

from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def show_rating(label, inst, *answers):
    """Rate ``answers`` against ``inst`` and print the marks and is_correct."""
    attempt = SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    r = inst.verifier.rate(attempt)
    print(f"  {label}: {r.marks_awarded}/{r.marks_possible}  is_correct={r.is_correct}")
