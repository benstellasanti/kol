"""In-process asynchronous message bus."""
import asyncio
from collections import defaultdict
from kol.shared.schemas.message import Message


class LocalMessageBus:
    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[Message]] = defaultdict(asyncio.Queue)

    async def send(self, message: Message) -> None:
        await self._queues[message.receiver].put(message)

    async def receive(self, group: str, timeout: float | None = None) -> Message:
        queue = self._queues[group]
        if timeout is None:
            return await queue.get()
        return await asyncio.wait_for(queue.get(), timeout=timeout)

    def pending(self, group: str) -> int:
        return self._queues[group].qsize()
