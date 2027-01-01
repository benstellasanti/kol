"""Group A: global coordinator."""
from kol.core.message_bus import LocalMessageBus
from kol.core.scheduler import HybridScheduler
from kol.groups.base import BaseOrchestrator
from kol.shared.schemas.message import ExecutionMode, Message, MessageType


class GroupAOrchestrator(BaseOrchestrator):
    def __init__(self, bus: LocalMessageBus) -> None:
        super().__init__("GrupoA", bus)
        self.scheduler = HybridScheduler()

    async def delegate_parallel(self, objective: str) -> list[dict]:
        groups = ("GrupoB", "GrupoC")
        task_ids = {group: f"{objective}-{group}" for group in groups}

        # Dispatch both tasks before collecting either response.
        for group in groups:
            await self.bus.send(Message(
                sender=self.name,
                receiver=group,
                type=MessageType.TASK,
                task_id=task_ids[group],
                execution_mode=ExecutionMode.PARALLEL,
                payload={"objective": objective},
            ))

        results: dict[str, dict] = {}
        expected = set(task_ids.values())
        while len(results) < len(groups):
            response = await self.bus.receive(self.name, timeout=10)
            if response.type != MessageType.RESULT or response.task_id not in expected:
                continue
            results[response.task_id] = response.payload

        return [results[task_ids[group]] for group in groups]
