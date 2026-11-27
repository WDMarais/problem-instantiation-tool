"""Progress lines: each kind's time left comes from its own measured rate."""

from worksheets.progress import Progress


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_untimed_kind_is_named_not_guessed():
    clock = Clock()
    p = Progress(["paper"] * 4 + ["sheet"] * 100, clock)
    for _ in range(2):
        clock.t += 60
        p.done("paper")
    # 2 papers in 2 min, 2 to go; the sheets haven't started
    assert p.line() == "2/104 · 2m elapsed · ~2m left for paper; 100 sheet untimed"


def test_each_kind_uses_its_own_rate():
    clock = Clock()
    p = Progress(["paper"] * 2 + ["sheet"] * 1000, clock)
    for _ in range(2):
        clock.t += 60
        p.done("paper")
    for _ in range(500):
        clock.t += 0.6
        p.done("sheet")
    # papers done; 500 sheets left at 0.6 s each = 5 min, not the papers' rate
    assert p.line() == "502/1002 · 7m elapsed · ~5m left"
