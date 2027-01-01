"""Versioned message contract used by all KOL groups."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4


class MessageType(StrEnum):
    TASK = "TASK"
    RESULT = "RESULT"
    STATUS = "STATUS"
    QUESTION = "QUESTION"
    ERROR = "ERROR"
    CANCEL = "CANCEL"
    ACK = "ACK"


class ExecutionMode(StrEnum):
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    CONDITIONAL = "conditional"


@dataclass(slots=True)
class Message:
    sender: str
    receiver: str
    type: MessageType
    task_id: str
    payload: dict[str, Any] = field(default_factory=dict)
    priority: str = "normal"
    execution_mode: ExecutionMode = ExecutionMode.PARALLEL
    status: str = "pending"
    message_id: str = field(default_factory=lambda: f"msg-{uuid4().hex}")
    protocol: str = "KOL"
    version: str = "1.0"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "protocol": self.protocol,
            "version": self.version,
            "message_id": self.message_id,
            "task_id": self.task_id,
            "sender": self.sender,
            "receiver": self.receiver,
            "type": self.type.value,
            "priority": self.priority,
            "execution_mode": self.execution_mode.value,
            "timestamp": self.timestamp,
            "payload": self.payload,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        if data.get("protocol") != "KOL" or data.get("version") != "1.0":
            raise ValueError("Unsupported KOL message protocol/version")
        required = ("sender", "receiver", "type", "task_id", "payload")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"Missing message fields: {', '.join(missing)}")
        return cls(
            sender=data["sender"],
            receiver=data["receiver"],
            type=MessageType(data["type"]),
            task_id=data["task_id"],
            payload=data["payload"],
            priority=data.get("priority", "normal"),
            execution_mode=ExecutionMode(data.get("execution_mode", "parallel")),
            status=data.get("status", "pending"),
            message_id=data.get("message_id", f"msg-{uuid4().hex}"),
            timestamp=data.get("timestamp", datetime.now(timezone.utc).isoformat()),
        )
