"""How far a long piece of work is, in percent, for the loading bar."""
import math
import time
from contextvars import ContextVar


class Progress:
    def __init__(self):
        self._shown = 0.0
        self._base, self._until, self._pace, self._since = 0.0, 0.0, 1.0, time.monotonic()

    def at(self, percent: float, until: float | None = None, pace: float = 1) -> None:
        """The work has reached `percent`. With `until`, the next step cannot be measured: creep towards `until`
        without reaching it, about two thirds of the way in `pace` seconds."""
        self._base, self._until, self._pace = percent, percent if until is None else until, pace
        self._since = time.monotonic()

    @property
    def percent(self) -> int:
        """Never goes back, and never says 100 while the work is running."""
        crept = (self._until - self._base) * (1 - math.exp(-(time.monotonic() - self._since) / self._pace))
        self._shown = min(99.0, max(self._shown, self._base + crept))
        return int(self._shown)


# The progress of the work running in this thread; work nobody watches reports to one that is thrown away.
current: ContextVar[Progress] = ContextVar("progress", default=Progress())
