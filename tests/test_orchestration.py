import asyncio
import unittest

from kol.core.message_bus import LocalMessageBus
from kol.core.permissions import PermissionManager, default_group_policies
from kol.groups.agent import SimulatedAgentConfig
from kol.groups.group_a import GroupAOrchestrator
from kol.groups.group_b import GroupBOrchestrator
from kol.groups.group_c import GroupCOrchestrator


def create_bus() -> LocalMessageBus:
    return LocalMessageBus(PermissionManager(default_group_policies()))


class OrchestrationIntegrationTests(unittest.TestCase):
    def test_group_a_delegates_to_b_and_c_in_parallel(self):
        async def run():
            bus = create_bus()
            group_a = GroupAOrchestrator(bus)
            group_b = GroupBOrchestrator(bus)
            group_c = GroupCOrchestrator(bus)
            workers = [
                asyncio.create_task(group_b.execute_once()),
                asyncio.create_task(group_c.execute_once()),
            ]
            results = await group_a.delegate_parallel("integration check")
            await asyncio.gather(*workers)
            return results

        results = asyncio.run(run())
        self.assertEqual([item["group"] for item in results], ["GrupoB", "GrupoC"])
        self.assertTrue(all(item["objective"] == "integration check" for item in results))

    def test_group_a_runs_b_then_c_with_b_result_as_context(self):
        async def run():
            bus = create_bus()
            group_a = GroupAOrchestrator(bus)
            group_b = GroupBOrchestrator(bus)
            group_c = GroupCOrchestrator(bus)
            worker_b = asyncio.create_task(group_b.execute_once())
            worker_c = asyncio.create_task(group_c.execute_once())
            result = await group_a.delegate_sequential("sequential integration check")
            await asyncio.gather(worker_b, worker_c)
            return result

        result = asyncio.run(run())
        stages = result["stages"]
        self.assertEqual([item["group"] for item in stages], ["GrupoB", "GrupoC"])
        self.assertEqual(stages[1]["previous_result"], stages[0])
        self.assertIn(stages[0]["summary"], stages[1]["summary"])
        self.assertEqual(result["final_result"], stages[1])
        self.assertEqual(result["execution_mode"], "sequential")

    def test_conditional_delegates_to_c_when_condition_is_true(self):
        async def run():
            bus = create_bus()
            group_a = GroupAOrchestrator(bus)
            group_b = GroupBOrchestrator(bus)
            group_c = GroupCOrchestrator(bus)
            worker_b = asyncio.create_task(group_b.execute_once())
            worker_c = asyncio.create_task(group_c.execute_once())
            result = await group_a.delegate_conditional(
                "conditional integration check",
                lambda result_b: result_b["stage"] == 1,
            )
            await asyncio.gather(worker_b, worker_c)
            return result

        result = asyncio.run(run())
        self.assertTrue(result["decision"])
        self.assertEqual([item["group"] for item in result["stages"]],
                         ["GrupoB", "GrupoC"])
        self.assertEqual(result["stages"][1]["previous_result"],
                         result["stages"][0])
        self.assertEqual(result["final_result"], result["stages"][1])
        self.assertEqual(result["execution_mode"], "conditional")

    def test_conditional_skips_c_when_condition_is_false(self):
        async def run():
            bus = create_bus()
            group_a = GroupAOrchestrator(bus)
            group_b = GroupBOrchestrator(bus)
            worker_b = asyncio.create_task(group_b.execute_once())
            result = await group_a.delegate_conditional(
                "conditional skip check",
                lambda result_b: False,
            )
            await worker_b
            return result

        result = asyncio.run(run())
        self.assertFalse(result["decision"])
        self.assertEqual([item["group"] for item in result["stages"]],
                         ["GrupoB"])
        self.assertEqual(result["final_result"], result["stages"][0])

    def test_simulated_agents_accept_independent_configurations(self):
        async def run():
            bus = create_bus()
            group_b = GroupBOrchestrator(bus, SimulatedAgentConfig(
                role="auditor",
                instructions="Buscar riesgos operativos",
                response_prefix="Auditoría completada",
            ))
            group_c = GroupCOrchestrator(bus, SimulatedAgentConfig(
                role="revisor",
                instructions="Comprobar consistencia",
                response_prefix="Revisión completada",
            ))
            task_b = asyncio.create_task(group_b.execute_once())
            task_c = asyncio.create_task(group_c.execute_once())
            group_a = GroupAOrchestrator(bus)
            results = await group_a.delegate_parallel("validar configuración")
            await asyncio.gather(task_b, task_c)
            return results

        results = asyncio.run(run())
        self.assertEqual(results[0]["agent_role"], "auditor")
        self.assertIn("Buscar riesgos operativos", results[0]["summary"])
        self.assertTrue(results[0]["summary"].startswith("Auditoría completada"))
        self.assertEqual(results[1]["agent_role"], "revisor")
        self.assertIn("Comprobar consistencia", results[1]["summary"])
        self.assertTrue(results[1]["summary"].startswith("Revisión completada"))


if __name__ == "__main__":
    unittest.main()
