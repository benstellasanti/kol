"""Group C: sample specialist orchestrator."""
from kol.groups.base import BaseOrchestrator


class GroupCOrchestrator(BaseOrchestrator):
    def __init__(self, bus):
        super().__init__("GrupoC", bus)

    async def execute_once(self) -> dict:
        message = await self.receive_task()
        objective = message.payload.get("objective", "")
        result = {"group": self.name, "objective": objective, "summary": f"Grupo C evaluó: {objective}"}
        await self.report(message.sender, message.task_id, result)
        return result
