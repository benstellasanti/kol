"""In-process asynchronous message bus with policy enforcement."""
import asyncio
from collections import defaultdict

from kol.core.permissions import (
    PermissionManager,
    message_receive_action,
)
from kol.shared.schemas.message import Message


class LocalMessageBus:
    def __init__(self, permissions: PermissionManager) -> None:
        self._permissions = permissions
        self._queues: dict[str, asyncio.Queue[Message]] = defaultdict(asyncio.Queue)

    async def send(self, message: Message) -> None:
        # Round-trip validation prevents unsupported protocol versions and enum values.
        Message.from_dict(message.to_dict())
        if not self._permissions.can_send_message(
            message.sender, message.receiver, message.type.value
        ):
            raise PermissionError(
                f"{message.sender} cannot send {message.type.value} to {message.receiver}"
            )
        await self._queues[message.receiver].put(message)

    async def receive(self, group: str, timeout: float | None = None) -> Message:
        if not self._permissions.has_group(group):
            raise PermissionError(f"Unknown KOL group: {group}")
        queue = self._queues[group]
        if timeout is None:
            message = await queue.get()
        else:
            message = await asyncio.wait_for(queue.get(), timeout=timeout)

        if not self._permissions.authorize(
            group, message_receive_action(message.type.value)
        ):
            raise PermissionError(
                f"{group} cannot receive message type {message.type.value}"
            )
        if not self._permissions.can_send_message(
            message.sender, group, message.type.value
        ):
            raise PermissionError(
                f"{message.sender} is not authorized to deliver "
                f"{message.type.value} to {group}"
            )
        return message

    def pending(self, group: str) -> int:
        return self._queues[group].qsize()
