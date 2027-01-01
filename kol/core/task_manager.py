"""Minimal task lifecycle tracking."""
from dataclasses import dataclass, field
from enum import StrEnum
from uuid import uuid4


class TaskStatus(StrEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class Task:
    objective: str
    assigned_to: str
    task_id: str = field(default_factory=lambda: f"task-{uuid4().hex}")
    status: TaskStatus = TaskStatus.PENDING
    result: dict | None = None


class TaskManager:
    def __init__(self) -> None:
        self.tasks: dict[str, Task] = {}

    def create(self, objective: str, assigned_to: str) -> Task:
        task = Task(objective=objective, assigned_to=assigned_to)
        self.tasks[task.task_id] = task
        return task

    def set_status(self, task_id: str, status: TaskStatus, result: dict | None = None) -> None:
        task = self.tasks[task_id]
        task.status = status
        if result is not None:
            task.result = result
