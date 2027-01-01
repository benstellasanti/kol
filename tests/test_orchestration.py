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

            async def run_b():
                await group_b.execute_once()

            async def run_c():
                await group_c.execute_once()

            worker_b = asyncio.create_task(run_b())
            result = await group_a.delegate_sequential("sequential integration check")
            await worker_b
            self.assertTrue(worker_b.done())
            # C is started only after A has received B's RESULT.
            worker_c = asyncio.create_task(run_c())
            await worker_c
            return result

        result = asyncio.run(run())
        stages = result["stages"]
        self.assertEqual([item["group"] for item in stages], ["GrupoB", "GrupoC"])
        self.assertEqual(stages[1]["previous_result"], stages[0])
        self.assertEqual(result["final_result"], stages[1])
        self.assertEqual(result["execution_mode"], "sequential")


if __name__ == "__main__":
    unittest.main()
