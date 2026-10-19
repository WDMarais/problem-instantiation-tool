"""
A time limit on generating a page, so one bad seed can't take a worker down.

The routes run on threads, and a thread stuck in a SymPy loop can't be stopped: P2's
seed 1414 would have held one of the box's two workers until a restart. So on the box
each page is generated in a process of its own (one per worker, from a pebble pool),
which is killed and replaced when it runs past the limit; that visitor gets a 503 and
the next page builds as usual. The sweep (``worksheets.sweep_seeds``) is still how a
hang is *found*; this keeps one that slips past it from being an outage.

``PIT_GENERATION_TIMEOUT`` (seconds) turns it on, and the unit file sets it. Unset,
pages generate in-process as before: locally, in the tests, and in the sweep, whose
alarm has to land in the stuck frame itself to say where it was stuck.
"""

from __future__ import annotations

import multiprocessing
import threading
from collections.abc import Callable
from typing import TypeVar

from pebble import ProcessPool

ENV = "PIT_GENERATION_TIMEOUT"
# imported once by the fork server, so a replaced process starts warm
_PRELOAD = ["worksheets.paper", "content.generators"]

T = TypeVar("T")


class BadTimeoutSetting(ValueError):
    """``PIT_GENERATION_TIMEOUT`` is neither unset nor a positive number of seconds."""


class GenerationTimedOut(RuntimeError):
    """A page ran past the limit; the process generating it was killed and replaced."""


def timeout_from(value: str) -> float | None:
    """The limit in seconds, or None (no guard) for an unset variable."""
    if value == "":
        return None
    try:
        secs = float(value)
    except ValueError:
        raise BadTimeoutSetting(f"{ENV}={value!r}: want seconds, e.g. 10") from None
    if not secs > 0:
        raise BadTimeoutSetting(f"{ENV}={value!r}: want a positive number of seconds")
    return secs


def _ready() -> None:
    """A task that does nothing, to start the process before the first visitor."""


class Guard:
    """Runs a generator either in-process (no limit) or in the pool, under it.

    One process per site worker: a page's generation is CPU-bound Python, which the
    GIL already ran one at a time, so a single process loses nothing.
    """

    def __init__(self, timeout: float | None) -> None:
        self.timeout = timeout
        self._pool: ProcessPool | None = None
        self._lock = threading.Lock()

    def run(self, fn: Callable[..., T], *args, **kwargs) -> T:
        if self.timeout is None:
            return fn(*args, **kwargs)
        future = self._get_pool().schedule(
            fn, args=args, kwargs=kwargs, timeout=self.timeout
        )
        try:
            return future.result()
        except TimeoutError:
            raise GenerationTimedOut(
                f"{fn.__module__}.{fn.__qualname__}{args} ran past {self.timeout:g}s"
            ) from None

    def start(self) -> None:
        """Start the process now, so the first page doesn't wait for the imports."""
        if self.timeout is not None:
            self._get_pool().schedule(_ready)

    def stop(self) -> None:
        with self._lock:
            if self._pool is not None:
                self._pool.stop()
                self._pool.join()
                self._pool = None

    def _get_pool(self) -> ProcessPool:
        with self._lock:
            if self._pool is None:
                # forkserver, not fork: the site worker has threads, and a fork
                # copies whatever lock one of them happened to hold
                ctx = multiprocessing.get_context("forkserver")
                ctx.set_forkserver_preload(_PRELOAD)
                self._pool = ProcessPool(max_workers=1, context=ctx)
            return self._pool
