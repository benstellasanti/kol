import asyncio
import unittest

from kol.core.message_bus import LocalMessageBus
from kol.groups.group_a import GroupAOrchestrator
from kol.groups.group_b import GroupBOrchestrator
from kol.groups.group_c import GroupCOrchestrator


class OrchestrationIntegrationTests(unittest.TestCase):
    def test_group_a_delegates_to_b_and_c_in_parallel(self):
        async def run():
            bus = LocalMessageBus()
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
            bus = LocalMessageBus()
            group_a = GroupAOrchestrator(bus)
            group_b = GroupBOrchestrator(bus)
            group_c = GroupCOrchestrator(bus)

            # Both workers are ready, but C receives no task until A gets B's result.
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
            bus = LocalMessageBus()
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
            bus = LocalMessageBus()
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


if __name__ == "__main__":
    unittest.main()
