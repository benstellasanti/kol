"""In-process asynchronous message bus with policy enforcement."""
import asyncio
from collections import defaultdict

from kol.core.permissions import (
    PermissionManager,
    message_receive_action,
)
from kol.shared.schemas.message import Message


class GroupMessageEndpoint:
    """A group-bound channel; callers cannot choose their sender identity."""

    def __init__(self, bus: "LocalMessageBus", group: str) -> None:
        self._bus = bus
        self.group = group

    async def send(self, message: Message) -> None:
        await self._bus._send(self, message)

    async def receive(self, timeout: float | None = None) -> Message:
        return await self._bus._receive(self, timeout)


class LocalMessageBus:
    def __init__(self, permissions: PermissionManager) -> None:
        self._permissions = permissions
        self._queues: dict[str, asyncio.Queue[Message]] = defaultdict(asyncio.Queue)
        self._endpoints: dict[str, GroupMessageEndpoint] = {}

    def register_group(self, group: str) -> GroupMessageEndpoint:
        if not self._permissions.has_group(group):
            raise PermissionError(f"Unknown KOL group: {group}")
        if group in self._endpoints:
            raise ValueError(f"KOL group already registered: {group}")
        endpoint = GroupMessageEndpoint(self, group)
        self._endpoints[group] = endpoint
        return endpoint

    def _is_registered_endpoint(self, endpoint: GroupMessageEndpoint) -> bool:
        return self._endpoints.get(endpoint.group) is endpoint

    async def _send(self, endpoint: GroupMessageEndpoint, message: Message) -> None:
        if not self._is_registered_endpoint(endpoint):
            raise PermissionError("Unregistered message endpoint")
        if message.sender != endpoint.group:
            raise PermissionError(
                f"Endpoint for {endpoint.group} cannot send as {message.sender}"
            )

        # Round-trip validation prevents unsupported protocol versions and enum values.
        Message.from_dict(message.to_dict())
        if not self._permissions.can_send_message(
            endpoint.group, message.receiver, message.type.value
        ):
            raise PermissionError(
                f"{endpoint.group} cannot send {message.type.value} to {message.receiver}"
            )
        await self._queues[message.receiver].put(message)

    async def _receive(
        self, endpoint: GroupMessageEndpoint, timeout: float | None = None
    ) -> Message:
        if not self._is_registered_endpoint(endpoint):
            raise PermissionError("Unregistered message endpoint")
        queue = self._queues[endpoint.group]
        if timeout is None:
            message = await queue.get()
        else:
            message = await asyncio.wait_for(queue.get(), timeout=timeout)

        if not self._permissions.authorize(
            endpoint.group, message_receive_action(message.type.value)
        ):
            raise PermissionError(
                f"{endpoint.group} cannot receive message type {message.type.value}"
            )
        if not self._permissions.can_send_message(
            message.sender, endpoint.group, message.type.value
        ):
            raise PermissionError(
                f"{message.sender} is not authorized to deliver "
                f"{message.type.value} to {endpoint.group}"
            )
        return message

    def pending(self, group: str) -> int:
        return self._queues[group].qsize()
