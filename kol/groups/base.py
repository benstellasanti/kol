"""Base group orchestrator."""
from kol.core.message_bus import LocalMessageBus
from kol.shared.schemas.message import Message, MessageType


class BaseOrchestrator:
    def __init__(self, name: str, bus: LocalMessageBus) -> None:
        self.name = name
        self.bus = bus.register_group(name)

    async def receive_task(self, timeout: float | None = None) -> Message:
        message = await self.bus.receive(timeout)
        if message.type != MessageType.TASK:
            raise ValueError(f"{self.name} expected TASK, received {message.type}")
        return message

    async def report(self, receiver: str, task_id: str, result: dict) -> None:
        await self.bus.send(Message(
            sender=self.name,
            receiver=receiver,
            type=MessageType.RESULT,
            task_id=task_id,
            payload=result,
        ))
