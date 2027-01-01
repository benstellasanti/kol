"""Per-group action and shared-memory access policies."""
from dataclasses import dataclass, field


@dataclass
class GroupPolicy:
    allowed_actions: set[str] = field(default_factory=set)
    shared_read: bool = True
    shared_write: bool = False


class PermissionManager:
    def __init__(self, policies: dict[str, GroupPolicy] | None = None) -> None:
        self._policies = policies or {}

    def authorize(self, group: str, action: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and action in policy.allowed_actions)

    def can_read_shared(self, group: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and policy.shared_read)

    def can_write_shared(self, group: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and policy.shared_write)

    def require(self, group: str, action: str) -> None:
        if not self.authorize(group, action):
            raise PermissionError(f"{group} is not authorized to perform: {action}")
