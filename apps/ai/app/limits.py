"""Request limits, so one person cannot use up the free quotas.

Counts live in memory. That is enough for a single small server, and they reset
when it restarts. Running several copies would need a shared store such as Redis.
"""

import time
from collections import defaultdict, deque

MINUTE = 60
DAY = 86_400


class Limiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def wait(self, key: str, limit: int, window: int) -> int:
        """Record a hit. Returns 0 if allowed, or the seconds to wait."""
        now = self._clock()
        hits = self._hits[key]
        while hits and hits[0] <= now - window:
            hits.popleft()
        if len(hits) >= limit:
            return max(1, round(hits[0] + window - now))
        hits.append(now)
        if len(self._hits) > 10_000:  # forget idle visitors
            for old in [k for k, v in self._hits.items() if not v or v[-1] <= now - DAY]:
                del self._hits[old]
        return 0
