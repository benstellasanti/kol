"""Group C: configurable simulated specialist."""
from kol.groups.agent import SimulatedAgentConfig
from kol.groups.base import BaseOrchestrator


class GroupCOrchestrator(BaseOrchestrator):
    def __init__(self, bus, agent_config: SimulatedAgentConfig | None = None):
        super().__init__("GrupoC", bus)
        self.agent_config = agent_config or SimulatedAgentConfig(
            role="evaluador",
            instructions="Evaluar el contexto y elaborar una conclusión",
            response_prefix="Grupo C evaluó",
        )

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
            "agent_role": self.agent_config.role,
            "objective": objective,
            "stage": message.payload.get("stage", 1),
            "previous_result": previous_result,
            "summary": (
                f"{self.agent_config.summarize(objective)} "
                f"Contexto: {context}"
            ),
        }
        await self.report(message.sender, message.task_id, result)
        return result
