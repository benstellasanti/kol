"""Group A: global coordinator."""
import asyncio
from kol.core.message_bus import LocalMessageBus
from kol.core.scheduler import HybridScheduler
from kol.groups.base import BaseOrchestrator
from kol.shared.schemas.message import ExecutionMode, Message, MessageType


class GroupAOrchestrator(BaseOrchestrator):
    def __init__(self, bus: LocalMessageBus) -> None:
        super().__init__("GrupoA", bus)
        self.scheduler = HybridScheduler()

    async def delegate_parallel(self, objective: str) -> list[dict]:
        task_ids = {"GrupoB": f"{objective}-B", "GrupoC": f"{objective}-C"}

        async def delegate(group: str) -> dict:
            task_id = task_ids[group]
            await self.bus.send(Message(
                sender=self.name,
                receiver=group,
                type=MessageType.TASK,
                task_id=task_id,
                execution_mode=ExecutionMode.PARALLEL,
                payload={"objective": objective},
            ))
            response = await self.bus.receive(self.name, timeout=10)
            while response.type != MessageType.RESULT or response.task_id != task_id:
                response = await self.bus.receive(self.name, timeout=10)
            return response.payload

        return await self.scheduler.parallel(
            lambda: delegate("GrupoB"),
            lambda: delegate("GrupoC"),
        )
