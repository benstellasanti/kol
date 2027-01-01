import asyncio
import unittest

from kol.core.memory import HybridMemory
from kol.core.message_bus import LocalMessageBus
from kol.core.permissions import (
    GroupPolicy,
    PermissionManager,
    default_group_policies,
)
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
        private_actions = {"memory:private:read", "memory:private:write"}
        permissions = PermissionManager({
            "GrupoA": GroupPolicy(
                {"delegate"} | private_actions,
                shared_read=True,
                shared_write=True,
            ),
            "GrupoB": GroupPolicy(
                {"execute"} | private_actions,
                shared_read=True,
                shared_write=False,
            ),
        })
        memory = HybridMemory(permissions)
        memory.put_private("GrupoB", "secret", "local")
        self.assertEqual(memory.get_private("GrupoB", "secret"), "local")
        memory.publish("GrupoA", "brief", "shared context")
        self.assertEqual(memory.read_shared("GrupoB", "brief"), "shared context")
        with self.assertRaises(PermissionError):
            memory.publish("GrupoB", "blocked", "nope")

    def test_private_memory_requires_explicit_permissions(self):
        memory = HybridMemory(PermissionManager({
            "GrupoB": GroupPolicy({"execute"}),
        }))
        with self.assertRaises(PermissionError):
            memory.put_private("GrupoB", "secret", "value")
        with self.assertRaises(PermissionError):
            memory.get_private("GrupoB", "secret")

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
            bus = LocalMessageBus(PermissionManager(default_group_policies()))
            sender = bus.register_group("GrupoA")
            receiver = bus.register_group("GrupoB")
            message = Message(sender="GrupoA", receiver="GrupoB", type=MessageType.TASK,
                              task_id="task-2", payload={})
            await sender.send(message)
            received = await receiver.receive(timeout=0.1)
            self.assertEqual(received.message_id, message.message_id)
        asyncio.run(run())

    def test_message_bus_rejects_unauthorized_sender(self):
        async def run():
            bus = LocalMessageBus(PermissionManager(default_group_policies()))
            group_b = bus.register_group("GrupoB")
            message = Message(sender="GrupoB", receiver="GrupoA", type=MessageType.TASK,
                              task_id="task-denied", payload={})
            with self.assertRaises(PermissionError):
                await group_b.send(message)
        asyncio.run(run())

    def test_message_bus_rejects_unapproved_recipient(self):
        async def run():
            bus = LocalMessageBus(PermissionManager(default_group_policies()))
            group_b = bus.register_group("GrupoB")
            message = Message(sender="GrupoB", receiver="GrupoC", type=MessageType.RESULT,
                              task_id="task-denied", payload={})
            with self.assertRaises(PermissionError):
                await group_b.send(message)
        asyncio.run(run())

    def test_message_bus_rejects_sender_spoofing(self):
        async def run():
            bus = LocalMessageBus(PermissionManager(default_group_policies()))
            group_b = bus.register_group("GrupoB")
            message = Message(sender="GrupoA", receiver="GrupoB", type=MessageType.TASK,
                              task_id="task-spoof", payload={})
            with self.assertRaises(PermissionError):
                await group_b.send(message)
        asyncio.run(run())

    def test_message_bus_rejects_duplicate_or_unknown_group_registration(self):
        permissions = PermissionManager(default_group_policies())
        bus = LocalMessageBus(permissions)
        bus.register_group("GrupoA")
        with self.assertRaises(ValueError):
            bus.register_group("GrupoA")
        with self.assertRaises(PermissionError):
            bus.register_group("GrupoDesconocido")


if __name__ == "__main__":
    unittest.main()
