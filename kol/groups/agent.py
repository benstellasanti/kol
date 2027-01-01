"""Configuration model for deterministic simulated agents."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SimulatedAgentConfig:
    """Behavior and identity settings for a simulated specialist."""

    role: str
    instructions: str = ""
    response_prefix: str = "Analizó"

    def summarize(self, objective: str) -> str:
        details = f" Rol: {self.role}."
        if self.instructions:
            details += f" Instrucciones: {self.instructions}."
        return f"{self.response_prefix}: {objective}.{details}"
