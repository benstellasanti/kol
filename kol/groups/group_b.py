"""Group B: sample specialist orchestrator."""
from kol.groups.base import BaseOrchestrator


class GroupBOrchestrator(BaseOrchestrator):
    def __init__(self, bus):
        super().__init__("GrupoB", bus)

    async def execute_once(self) -> dict:
        message = await self.receive_task()
        objective = message.payload.get("objective", "")
        result = {
            "group": self.name,
            "objective": objective,
            "stage": message.payload.get("stage", 1),
            "summary": f"Grupo B analizó: {objective}",
        }
        await self.report(message.sender, message.task_id, result)
        return result
