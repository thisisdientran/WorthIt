import asyncio

import pytest

from server.controls import InMemoryRateLimiter, InferenceCapacityError, InferenceController


def test_rate_limiter_allows_limit_then_returns_retry_after():
    now = [100.0]
    limiter = InMemoryRateLimiter(2, 60, clock=lambda: now[0])

    assert limiter.check("client").allowed
    assert limiter.check("client").allowed
    blocked = limiter.check("client")

    assert not blocked.allowed
    assert blocked.remaining == 0
    assert blocked.retry_after_seconds == 60

    now[0] = 160.0
    assert limiter.check("client").allowed


def test_rate_limiter_keeps_clients_separate():
    limiter = InMemoryRateLimiter(1, 60)

    assert limiter.check("one").allowed
    assert limiter.check("two").allowed
    assert not limiter.check("one").allowed


def test_inference_controller_rejects_when_capacity_is_busy():
    async def scenario():
        controller = InferenceController(1, 0.01)
        acquired = await controller._semaphore.acquire()
        assert acquired
        try:
            with pytest.raises(InferenceCapacityError):
                await controller.run(lambda: "never called")
        finally:
            controller._semaphore.release()

    asyncio.run(scenario())
