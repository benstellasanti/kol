"""Per-group action, messaging, and memory access policies."""
from dataclasses import dataclass, field


def message_send_action(message_type: str) -> str:
    return f"message:send:{message_type}"


def message_receive_action(message_type: str) -> str:
    return f"message:receive:{message_type}"


@dataclass
class GroupPolicy:
    allowed_actions: set[str] = field(default_factory=set)
    shared_read: bool = True
    shared_write: bool = False
    allowed_message_senders: dict[str, set[str]] = field(default_factory=dict)
    allowed_message_receivers: dict[str, set[str]] = field(default_factory=dict)


class PermissionManager:
    def __init__(self, policies: dict[str, GroupPolicy] | None = None) -> None:
        self._policies = policies if policies is not None else {}

    def has_group(self, group: str) -> bool:
        return group in self._policies

    def authorize(self, group: str, action: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and action in policy.allowed_actions)

    def can_send_message(self, sender: str, receiver: str, message_type: str) -> bool:
        sender_policy = self._policies.get(sender)
        receiver_policy = self._policies.get(receiver)
        if not sender_policy or not receiver_policy:
            return False
        if not self.authorize(sender, message_send_action(message_type)):
            return False
        if not self.authorize(receiver, message_receive_action(message_type)):
            return False
        allowed_receivers = sender_policy.allowed_message_receivers.get(message_type)
        if allowed_receivers is not None and receiver not in allowed_receivers:
            return False
        allowed_senders = receiver_policy.allowed_message_senders.get(message_type)
        if allowed_senders is not None and sender not in allowed_senders:
            return False
        return True

    def can_read_shared(self, group: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and policy.shared_read)

    def can_write_shared(self, group: str) -> bool:
        policy = self._policies.get(group)
        return bool(policy and policy.shared_write)

    def require(self, group: str, action: str) -> None:
        if not self.authorize(group, action):
            raise PermissionError(f"{group} is not authorized to perform: {action}")


def default_group_policies() -> dict[str, GroupPolicy]:
    """Least-privilege baseline for the three initial KOL groups."""
    private_memory = {"memory:private:read", "memory:private:write"}
    return {
        "GrupoA": GroupPolicy(
            allowed_actions=private_memory | {
                message_send_action("TASK"),
                message_receive_action("RESULT"),
                message_receive_action("ERROR"),
            },
            shared_read=True,
            shared_write=True,
            allowed_message_senders={
                "RESULT": {"GrupoB", "GrupoC"},
                "ERROR": {"GrupoB", "GrupoC"},
            },
            allowed_message_receivers={
                "TASK": {"GrupoB", "GrupoC"},
            },
        ),
        "GrupoB": GroupPolicy(
            allowed_actions=private_memory | {
                message_receive_action("TASK"),
                message_send_action("RESULT"),
                message_send_action("ERROR"),
            },
            shared_read=True,
            shared_write=False,
            allowed_message_senders={"TASK": {"GrupoA"}},
            allowed_message_receivers={
                "RESULT": {"GrupoA"},
                "ERROR": {"GrupoA"},
            },
        ),
        "GrupoC": GroupPolicy(
            allowed_actions=private_memory | {
                message_receive_action("TASK"),
                message_send_action("RESULT"),
                message_send_action("ERROR"),
            },
            shared_read=True,
            shared_write=False,
            allowed_message_senders={"TASK": {"GrupoA"}},
            allowed_message_receivers={
                "RESULT": {"GrupoA"},
                "ERROR": {"GrupoA"},
            },
        ),
    }
