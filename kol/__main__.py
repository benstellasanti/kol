"""Run a local demonstration of KOL's first parallel workflow."""
import asyncio

from kol.core.message_bus import LocalMessageBus
from kol.core.permissions import PermissionManager, default_group_policies
from kol.groups.group_a import GroupAOrchestrator
from kol.groups.group_b import GroupBOrchestrator
from kol.groups.group_c import GroupCOrchestrator


async def main() -> None:
    permissions = PermissionManager(default_group_policies())
    bus = LocalMessageBus(permissions)
    group_a = GroupAOrchestrator(bus)
    group_b = GroupBOrchestrator(bus)
    group_c = GroupCOrchestrator(bus)

    workers = [
        asyncio.create_task(group_b.execute_once()),
        asyncio.create_task(group_c.execute_once()),
    ]
    results = await group_a.delegate_parallel("Diseñar la primera arquitectura KOL")
    await asyncio.gather(*workers)

    print("KOL: resultados consolidados por Grupo A")
    for result in results:
        print(f"- {result['group']}: {result['summary']}")


if __name__ == "__main__":
    asyncio.run(main())
