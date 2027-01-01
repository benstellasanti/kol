"""Group B: configurable simulated specialist."""
from kol.groups.agent import SimulatedAgentConfig
from kol.groups.base import BaseOrchestrator


class GroupBOrchestrator(BaseOrchestrator):
    def __init__(self, bus, agent_config: SimulatedAgentConfig | None = None):
        super().__init__("GrupoB", bus)
        self.agent_config = agent_config or SimulatedAgentConfig(
            role="analista",
            instructions="Identificar y resumir los aspectos principales",
            response_prefix="Grupo B analizó",
        )

    async def execute_once(self) -> dict:
        message = await self.receive_task()
        objective = message.payload.get("objective", "")
        result = {
            "group": self.name,
            "agent_role": self.agent_config.role,
            "objective": objective,
            "stage": message.payload.get("stage", 1),
            "summary": self.agent_config.summarize(objective),
        }
        await self.report(message.sender, message.task_id, result)
        return result
