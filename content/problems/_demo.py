"""Helpers shared by the problem modules' ``__main__`` demo blocks."""

from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep


def show_rating(label, inst, *answers):
    """Rate ``answers`` against ``inst`` and print the marks and is_correct."""
    attempt = SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    r = inst.verifier.rate(attempt)
    print(f"  {label}: {r.marks_awarded}/{r.marks_possible}  is_correct={r.is_correct}")
