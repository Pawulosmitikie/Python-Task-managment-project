""" logic layer coordinating task validation, persistence, and analytics."""

from __future__ import annotations

from typing import Any, Optional

from database.db_manager import DatabaseManager
from models.task import Priority, Status, Task
from utils.validators import (
    validate_category,
    validate_status,
    validate_task_id,
    validate_task_payload,
)

ALL_FILTER_OPTION: str = "All"


class TaskNotFoundError(LookupError):
    """Raised when a task with the specified ID does not exist."""


class TaskService:
    """Application service encapsulating study task CRUD, search, and statistics."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        """Initialize the service with a DatabaseManager dependency."""
        self._db = db_manager

    def add_task(
        self,
        title: str,
        description: str,
        category: str,
        priority: str | Priority,
        due_date: str,
        status: str | Status = Status.PENDING,
    ) -> Task:
        """Validate inputs, construct a Task, and persist it to the database."""
        cleaned = validate_task_payload(
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            status=status,
        )
        task = Task(
            title=cleaned["title"],
            description=cleaned["description"],
            category=cleaned["category"],
            priority=cleaned["priority"],
            due_date=cleaned["due_date"],
            status=cleaned["status"],
        )
        return self._db.insert_task(task)

    def get_all_tasks(self) -> list[Task]:
        """Return all stored tasks."""
        return self._db.fetch_all_tasks()

    def get_task(self, task_id: int) -> Task:
        """Return a single task by ID, or raise TaskNotFoundError."""
        validated_id = validate_task_id(task_id)
        task = self._db.fetch_task_by_id(validated_id)
        if task is None:
            raise TaskNotFoundError(f"Task with ID {validated_id} was not found.")
        return task

    def update_task(
        self,
        task_id: int,
        title: str,
        description: str,
        category: str,
        priority: str | Priority,
        due_date: str,
        status: str | Status,
    ) -> Task:
        """Validate and update an existing task, preserving its original created_at."""
        existing = self.get_task(task_id)
        cleaned = validate_task_payload(
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            status=status,
        )
        updated = Task(
            id=existing.id,
            title=cleaned["title"],
            description=cleaned["description"],
            category=cleaned["category"],
            priority=cleaned["priority"],
            due_date=cleaned["due_date"],
            status=cleaned["status"],
            created_at=existing.created_at,
        )
        if not self._db.update_task(updated):
            raise TaskNotFoundError(f"Task with ID {existing.id} was not found.")
        return updated

    def delete_task(self, task_id: int) -> None:
        """Delete a task by ID, or raise TaskNotFoundError if absent."""
        validated_id = validate_task_id(task_id)
        if not self._db.delete_task(validated_id):
            raise TaskNotFoundError(f"Task with ID {validated_id} was not found.")

    def mark_completed(self, task_id: int, completed: bool = True) -> Task:
        """Set a task's status to Completed (or Pending) and return the updated task."""
        validated_id = validate_task_id(task_id)
        target_status = Status.COMPLETED if completed else Status.PENDING
        if not self._db.update_task_status(validated_id, target_status):
            raise TaskNotFoundError(f"Task with ID {validated_id} was not found.")
        return self.get_task(validated_id)

    def search_tasks(
        self,
        keyword: str = "",
        category: Optional[str] = None,
        status: Optional[str | Status] = None,
    ) -> list[Task]:
        """Filter tasks by keyword, optional category, and optional status."""
        normalized_category: Optional[str] = None
        if category and category.strip() != ALL_FILTER_OPTION:
            normalized_category = validate_category(category)

        normalized_status: Optional[Status] = None
        if status and str(status).strip() != ALL_FILTER_OPTION:
            normalized_status = validate_status(status)

        return self._db.search_tasks(
            keyword=keyword,
            category=normalized_category,
            status=normalized_status,
        )

    def get_summary_stats(
        self,
        tasks: Optional[list[Task]] = None,
    ) -> dict[str, Any]:
        """Aggregate counts by status, category, and priority using dicts and sets."""
        task_list = tasks if tasks is not None else self.get_all_tasks()

        by_status: dict[str, int] = {status.value: 0 for status in Status}
        by_priority: dict[str, int] = {priority.value: 0 for priority in Priority}
        by_category: dict[str, int] = {}
        active_categories: set[str] = set()

        for task in task_list:
            by_status[task.status.value] = by_status.get(task.status.value, 0) + 1
            by_priority[task.priority.value] = by_priority.get(task.priority.value, 0) + 1
            by_category[task.category] = by_category.get(task.category, 0) + 1
            active_categories.add(task.category)

        return {
            "total": len(task_list),
            "by_status": by_status,
            "by_category": by_category,
            "by_priority": by_priority,
            "active_categories": active_categories,
        }
