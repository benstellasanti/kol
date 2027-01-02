"""Private and permission-controlled shared memory."""
from dataclasses import dataclass
from typing import Any

from kol.core.permissions import PermissionManager


@dataclass
class MemoryRecord:
    owner: str
    key: str
    value: Any


class HybridMemory:
    def __init__(self, permissions: PermissionManager) -> None:
        self._permissions = permissions
        self._private: dict[str, dict[str, Any]] = {}
        self._shared: dict[str, MemoryRecord] = {}

    def put_private(self, group: str, key: str, value: Any) -> None:
        self._permissions.require(group, "memory:private:write")
        self._private.setdefault(group, {})[key] = value

    def get_private(self, group: str, key: str, default: Any = None) -> Any:
        self._permissions.require(group, "memory:private:read")
        return self._private.get(group, {}).get(key, default)

    def publish(self, group: str, key: str, value: Any) -> None:
        if not self._permissions.can_write_shared(group):
            raise PermissionError(f"{group} cannot publish to shared memory")
        self._shared[key] = MemoryRecord(owner=group, key=key, value=value)

    def read_shared(self, group: str, key: str, default: Any = None) -> Any:
        if not self._permissions.can_read_shared(group):
            raise PermissionError(f"{group} cannot read shared memory")
        record = self._shared.get(key)
        return record.value if record else default
