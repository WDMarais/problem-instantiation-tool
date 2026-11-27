"""Progress lines with measured time left, for the long runs (sweep, pins).

A run's items come in kinds that differ ~100× in speed (a paper page takes about a
second, a sheet page about 0.01 s), so one overall rate would be far off. Each kind's
rate is measured from its own results; a kind that hasn't started yet is reported as
untimed rather than guessed.

    p = Progress(["paper", "paper", "sheet"])
    p.done("paper")      # after each result
    p.line()             # "2/3 · 0m elapsed · ~0m left for paper; 1 sheet untimed"
"""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Callable, Iterable


def _mins(secs: float) -> str:
    return f"{secs / 60:.0f}m"


class Progress:
    """Counts finished items per kind and estimates the time left from their rates."""

    def __init__(
        self, kinds: Iterable[str], clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.clock = clock
        self.total = Counter(kinds)
        self.count: Counter[str] = Counter()
        self.start = clock()
        self.first: dict[str, float] = {}  # when the kind's first result came in
        self.last: dict[str, float] = {}

    def done(self, kind: str) -> None:
        now = self.clock()
        if kind not in self.first:
            # the kind's clock starts when the previous kind's last result came in
            # (or at the start), so its first result's time counts towards its rate
            self.first[kind] = max(self.last.values(), default=self.start)
        self.last[kind] = now
        self.count[kind] += 1

    @property
    def n(self) -> int:
        return sum(self.count.values())

    def line(self) -> str:
        now = self.clock()
        left = 0.0
        untimed = []
        for kind, total in self.total.items():
            rest = total - self.count[kind]
            if not rest:
                continue
            if not self.count[kind]:
                untimed.append(f"{rest} {kind}")
                continue
            spent = max(self.last[kind] - self.first[kind], 1e-9)
            left += rest * spent / self.count[kind]
        timed = [k for k in self.total if self.count[k]]
        est = f"~{_mins(left)} left"
        if untimed:
            est += f" for {', '.join(timed)}; {', '.join(untimed)} untimed"
        total = sum(self.total.values())
        return f"{self.n}/{total} · {_mins(now - self.start)} elapsed · {est}"
