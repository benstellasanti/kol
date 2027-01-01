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

    async def delegate_sequential(self, objective: str) -> dict:
        """Run B, pass its result to C, then return C's result to the caller."""
        task_b = f"{objective}-GrupoB-sequential"
        await self.bus.send(Message(
            sender=self.name,
            receiver="GrupoB",
            type=MessageType.TASK,
            task_id=task_b,
            execution_mode=ExecutionMode.SEQUENTIAL,
            payload={"objective": objective, "stage": 1},
        ))

        result_b = await self._receive_result(task_b, "GrupoB")
        task_c = f"{objective}-GrupoC-sequential"
        await self.bus.send(Message(
            sender=self.name,
            receiver="GrupoC",
            type=MessageType.TASK,
            task_id=task_c,
            execution_mode=ExecutionMode.SEQUENTIAL,
            payload={
                "objective": objective,
                "stage": 2,
                "previous_result": result_b,
            },
        ))

        result_c = await self._receive_result(task_c, "GrupoC")
        return {
            "execution_mode": ExecutionMode.SEQUENTIAL.value,
            "group_a": self.name,
            "objective": objective,
            "stages": [result_b, result_c],
            "final_result": result_c,
        }


    async def delegate_conditional(self, objective: str,
                                   condition) -> dict:
        """Run B and delegate to C only when the supplied decision rule matches."""
        task_b = f"{objective}-GrupoB-conditional"
        await self.bus.send(Message(
            sender=self.name,
            receiver="GrupoB",
            type=MessageType.TASK,
            task_id=task_b,
            execution_mode=ExecutionMode.CONDITIONAL,
            payload={"objective": objective, "stage": 1},
        ))
        result_b = await self._receive_result(task_b, "GrupoB")

        decision = bool(condition(result_b))
        result_c = None
        if decision:
            task_c = f"{objective}-GrupoC-conditional"
            await self.bus.send(Message(
                sender=self.name,
                receiver="GrupoC",
                type=MessageType.TASK,
                task_id=task_c,
                execution_mode=ExecutionMode.CONDITIONAL,
                payload={
                    "objective": objective,
                    "stage": 2,
                    "previous_result": result_b,
                },
            ))
            result_c = await self._receive_result(task_c, "GrupoC")

        return {
            "execution_mode": ExecutionMode.CONDITIONAL.value,
            "group_a": self.name,
            "objective": objective,
            "decision": decision,
            "stages": [result_b] + ([result_c] if result_c is not None else []),
            "final_result": result_c if result_c is not None else result_b,
        }

    async def _receive_result(self, task_id: str, sender: str) -> dict:
        while True:
            response = await self.bus.receive(self.name, timeout=10)
            if (response.type == MessageType.RESULT
                    and response.task_id == task_id
                    and response.sender == sender):
                return response.payload
            if response.type == MessageType.ERROR and response.task_id == task_id:
                raise RuntimeError(f"{sender} failed task {task_id}: {response.payload}")
