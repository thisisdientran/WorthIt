"""Small, dependency-free controls for the public guest inference endpoint."""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from dataclasses import dataclass
from threading import Lock
from typing import Callable, TypeVar

from starlette.concurrency import run_in_threadpool


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    remaining: int
    retry_after_seconds: int = 0


class InMemoryRateLimiter:
    """Fixed-window limiter with bounded per-process state.

    This is intentionally an instance-local safety net. A distributed or edge
    limiter is still required when Cloud Run runs more than one instance.
    """

    def __init__(self, max_requests: int, window_seconds: int, max_keys: int = 10_000, clock: Callable[[], float] = time.monotonic):
        self.max_requests = max(1, max_requests)
        self.window_seconds = max(1, window_seconds)
        self.max_keys = max(1, max_keys)
        self._clock = clock
        self._requests: dict[str, deque[float]] = {}
        self._lock = Lock()

    def check(self, key: str) -> RateLimitDecision:
        now = self._clock()
        cutoff = now - self.window_seconds
        with self._lock:
            timestamps = self._requests.setdefault(key, deque())
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

            if len(timestamps) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (now - timestamps[0])))
                decision = RateLimitDecision(False, 0, retry_after)
            else:
                timestamps.append(now)
                decision = RateLimitDecision(True, self.max_requests - len(timestamps))

            if len(self._requests) > self.max_keys:
                oldest_key = min(self._requests, key=lambda item: self._requests[item][-1] if self._requests[item] else now)
                if oldest_key != key:
                    self._requests.pop(oldest_key, None)
            return decision


class InferenceCapacityError(TimeoutError):
    """Raised when the inference queue is full for too long."""


T = TypeVar("T")


class InferenceController:
    """Limits concurrent CPU-heavy model calls and keeps FastAPI responsive."""

    def __init__(self, max_concurrent: int, queue_timeout_seconds: float):
        self._semaphore = asyncio.Semaphore(max(1, max_concurrent))
        self.queue_timeout_seconds = max(0.1, queue_timeout_seconds)

    async def run(self, function: Callable[..., T], *args) -> T:
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=self.queue_timeout_seconds)
        except asyncio.TimeoutError as exc:
            raise InferenceCapacityError("Inference capacity is temporarily unavailable") from exc
        try:
            return await run_in_threadpool(function, *args)
        finally:
            self._semaphore.release()
