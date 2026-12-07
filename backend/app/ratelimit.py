import time
from collections import defaultdict, deque

from fastapi import HTTPException

_hits: dict[str, deque] = defaultdict(deque)


def hit(key: str, limit: int, window_seconds: int) -> None:
    """Tiny in-memory sliding-window limiter (per process). Use Redis if you run several workers."""
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > window_seconds:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(status_code=429, detail="Too many requests, slow down a little")
    q.append(now)
