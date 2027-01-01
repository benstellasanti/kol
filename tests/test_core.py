import asyncio
import unittest

from kol.core.memory import HybridMemory
from kol.core.message_bus import LocalMessageBus
from kol.core.permissions import GroupPolicy, PermissionManager
from kol.core.scheduler import HybridScheduler
from kol.shared.schemas.message import Message, MessageType


class KOLCoreTests(unittest.TestCase):
    def test_message_round_trip(self):
        message = Message(sender="GrupoA", receiver="GrupoB", type=MessageType.TASK,
                          task_id="task-1", payload={"objective": "test"})
        restored = Message.from_dict(message.to_dict())
        self.assertEqual(restored.task_id, "task-1")
        self.assertEqual(restored.type, MessageType.TASK)

    def test_private_and_shared_memory_permissions(self):
        permissions = PermissionManager({
            "GrupoA": GroupPolicy({"delegate"}, shared_read=True, shared_write=True),
            "GrupoB": GroupPolicy({"execute"}, shared_read=True, shared_write=False),
        })
        memory = HybridMemory(permissions)
        memory.put_private("GrupoB", "secret", "local")
        self.assertEqual(memory.get_private("GrupoB", "secret"), "local")
        memory.publish("GrupoA", "brief", "shared context")
        self.assertEqual(memory.read_shared("GrupoB", "brief"), "shared context")
        with self.assertRaises(PermissionError):
            memory.publish("GrupoB", "blocked", "nope")

    def test_scheduler_parallel(self):
        async def run():
            scheduler = HybridScheduler()
            async def one():
                return 1
            async def two():
                return 2
            self.assertEqual(await scheduler.parallel(one, two), [1, 2])
        asyncio.run(run())

    def test_local_message_bus(self):
        async def run():
            bus = LocalMessageBus()
            message = Message(sender="GrupoA", receiver="GrupoB", type=MessageType.TASK,
                              task_id="task-2", payload={})
            await bus.send(message)
            received = await bus.receive("GrupoB", timeout=0.1)
            self.assertEqual(received.message_id, message.message_id)
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
