
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TaskStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    task_id: str
    description: str
    agent: str

    dependencies: list[str] = field(default_factory=list)

    priority: int = 3
    status: TaskStatus = TaskStatus.PENDING

    requires_approval: bool = False
    result: Optional[str] = None
    error: Optional[str] = None
    dependency_results: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if not self.task_id.strip():
            raise ValueError("Task ID cannot be empty.")

        if not self.description.strip():
            raise ValueError("Task description cannot be empty.")

        if not self.agent.strip():
            raise ValueError("Task agent cannot be empty.")

        if not 1 <= self.priority <= 5:
            raise ValueError("Priority must be between 1 and 5.")

        if self.task_id in self.dependencies:
            raise ValueError("A task cannot depend on itself.")


@dataclass
class TaskPlan:
    plan_id: str
    user_request: str
    tasks: list[Task] = field(default_factory=list)

    def __post_init__(self):
        if not self.plan_id.strip():
            raise ValueError("Plan ID cannot be empty.")

        if not self.user_request.strip():
            raise ValueError("User request cannot be empty.")

        self.validate()

    def validate(self) -> None:
        """Validate task IDs, dependencies and dependency cycles."""

        task_map = {}

        for task in self.tasks:
            if task.task_id in task_map:
                raise ValueError(
                    f"Duplicate task ID: {task.task_id}"
                )

            task_map[task.task_id] = task

        # Every dependency must reference an existing task.
        for task in self.tasks:
            for dependency in task.dependencies:
                if dependency not in task_map:
                    raise ValueError(
                        f"Task {task.task_id} references "
                        f"unknown dependency {dependency}."
                    )

        # Detect cycles using Kahn's topological algorithm.
        in_degree = {
            task_id: len(task.dependencies)
            for task_id, task in task_map.items()
        }

        dependents = {
            task_id: []
            for task_id in task_map
        }

        for task in self.tasks:
            for dependency in task.dependencies:
                dependents[dependency].append(task.task_id)

        queue = [
            task_id
            for task_id, degree in in_degree.items()
            if degree == 0
        ]

        visited = 0

        while queue:
            current = queue.pop(0)
            visited += 1

            for dependent in dependents[current]:
                in_degree[dependent] -= 1

                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if visited != len(task_map):
            raise ValueError("Circular task dependencies detected.")

    def execution_batches(self) -> list[list[str]]:
        """
        Return dependency-safe execution batches.

        Tasks in the same batch have no dependencies on each other.
        Each batch must finish before the next batch starts.
        """
        task_map = {
            task.task_id: task
            for task in self.tasks
        }

        remaining = set(task_map)
        completed = set()
        batches = []

        while remaining:
            ready = [
                task_id
                for task_id in remaining
                if set(task_map[task_id].dependencies).issubset(
                    completed
                )
            ]

            if not ready:
                raise ValueError(
                    "Unable to resolve task dependencies."
                )

            # Higher priority tasks appear first.
            ready.sort(
                key=lambda task_id: (
                    -task_map[task_id].priority,
                    task_id,
                )
            )

            batches.append(ready)
            completed.update(ready)
            remaining.difference_update(ready)

        return batches

    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve a task by its ID."""
        return next(
            (
                task
                for task in self.tasks
                if task.task_id == task_id
            ),
            None,
        )

    def summary(self) -> dict:
        """Return a compact plan summary."""
        return {
            "plan_id": self.plan_id,
            "total_tasks": len(self.tasks),
            "pending": sum(
                task.status == TaskStatus.PENDING
                for task in self.tasks
            ),
            "completed": sum(
                task.status == TaskStatus.COMPLETED
                for task in self.tasks
            ),
            "approval_required": sum(
                task.requires_approval
                for task in self.tasks
            ),
            "execution_batches": self.execution_batches(),
        }
