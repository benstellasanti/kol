"""Group C: sample specialist orchestrator."""
from kol.groups.base import BaseOrchestrator


class GroupCOrchestrator(BaseOrchestrator):
    def __init__(self, bus):
        super().__init__("GrupoC", bus)

    async def execute_once(self) -> dict:
        message = await self.receive_task()
        objective = message.payload.get("objective", "")
        previous_result = message.payload.get("previous_result")
        context = (
            f"Resultado recibido de {previous_result.get('group')}: "
            f"{previous_result.get('summary')}"
            if isinstance(previous_result, dict) else "Sin resultado previo"
        )
        result = {
            "group": self.name,
            "objective": objective,
            "stage": message.payload.get("stage", 1),
            "previous_result": previous_result,
            "summary": f"Grupo C evaluó: {objective}. Contexto: {context}",
        }
        await self.report(message.sender, message.task_id, result)
        return result
