"""Hybrid parallel/sequential/conditional task scheduler."""
import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

TaskCall = Callable[[], Awaitable[Any]]


class HybridScheduler:
    async def parallel(self, *calls: TaskCall) -> list[Any]:
        return list(await asyncio.gather(*(call() for call in calls), return_exceptions=True))

    async def sequential(self, *calls: TaskCall) -> list[Any]:
        results = []
        for call in calls:
            results.append(await call())
        return results

    async def conditional(self, first: TaskCall, condition: Callable[[Any], bool],
                          follow_up: TaskCall) -> tuple[Any, Any | None]:
        result = await first()
        if condition(result):
            return result, await follow_up()
        return result, None
