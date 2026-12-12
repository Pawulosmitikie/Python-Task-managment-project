"""Domain models and shared constants for the Daily Study Planner."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping, Optional

DATE_FORMAT: str = "%Y-%m-%d"
TIMESTAMP_FORMAT: str = "%Y-%m-%d %H:%M:%S"

MAX_TITLE_LENGTH: int = 120
MAX_DESCRIPTION_LENGTH: int = 1000

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Study",
    "Assignment",
    "Exam",
    "Project",
    "Reading",
    "Revision",
    "Other",
)
VALID_CATEGORIES: set[str] = set(DEFAULT_CATEGORIES)

TASK_FIELDS: tuple[str, ...] = (
    "id",
    "title",
    "description",
    "category",
    "priority",
    "due_date",
    "status",
    "created_at",
)


class Priority(str, Enum):
    """Supported priority levels for a study task."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"

    @classmethod
    def values(cls) -> tuple[str, ...]:
        """Return all priority display values in definition order."""
        return tuple(member.value for member in cls)

    @classmethod
    def from_value(cls, value: str | "Priority") -> "Priority":
        """Parse a priority from an enum member or case-insensitive string."""
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().lower()
        for member in cls:
            if member.value.lower() == normalized:
                return member
        raise ValueError(f"Invalid priority '{value}'. Expected one of {cls.values()}.")


class Status(str, Enum):
    """Supported completion statuses for a study task."""

    PENDING = "Pending"
    COMPLETED = "Completed"

    @classmethod
    def values(cls) -> tuple[str, ...]:
        """Return all status display values in definition order."""
        return tuple(member.value for member in cls)

    @classmethod
    def from_value(cls, value: str | "Status") -> "Status":
        """Parse a status from an enum member or case-insensitive string."""
        if isinstance(value, cls):
            return value
        normalized = str(value).strip().lower()
        for member in cls:
            if member.value.lower() == normalized:
                return member
        raise ValueError(f"Invalid status '{value}'. Expected one of {cls.values()}.")


PRIORITY_SORT_ORDER: dict[Priority, int] = {
    Priority.HIGH: 1,
    Priority.MEDIUM: 2,
    Priority.LOW: 3,
}


def current_timestamp() -> str:
    """Return the current local timestamp formatted for persistence."""
    return datetime.now().strftime(TIMESTAMP_FORMAT)


@dataclass
class Task:
    """Represents a single study task or scheduled academic item."""

    title: str
    description: str = ""
    category: str = DEFAULT_CATEGORIES[0]
    priority: Priority = Priority.MEDIUM
    due_date: str = ""
    status: Status = Status.PENDING
    id: Optional[int] = None
    created_at: str = field(default_factory=current_timestamp)

    def __post_init__(self) -> None:
        """Ensure enum fields are normalized to Priority and Status instances."""
        self.priority = Priority.from_value(self.priority)
        self.status = Status.from_value(self.status)

    @property
    def is_completed(self) -> bool:
        """Return True when the task status is Completed."""
        return self.status == Status.COMPLETED

    def mark_completed(self) -> None:
        """Mark the task as completed."""
        self.status = Status.COMPLETED

    def mark_pending(self) -> None:
        """Mark the task as pending."""
        self.status = Status.PENDING

    def to_dict(self) -> dict[str, Any]:
        """Serialize task fields into a plain dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority.value,
            "due_date": self.due_date,
            "status": self.status.value,
            "created_at": self.created_at,
        }

    def to_tuple(self) -> tuple[Any, ...]:
        """Serialize task fields into an ordered tuple matching TASK_FIELDS."""
        return (
            self.id,
            self.title,
            self.description,
            self.category,
            self.priority.value,
            self.due_date,
            self.status.value,
            self.created_at,
        )

    @classmethod
    def from_row(cls, row: Mapping[str, Any] | tuple[Any, ...]) -> "Task":
        """Construct a Task instance from a database mapping or ordered row tuple."""
        if isinstance(row, tuple):
            if len(row) != len(TASK_FIELDS):
                raise ValueError(
                    f"Expected {len(TASK_FIELDS)} columns, got {len(row)}."
                )
            data = dict(zip(TASK_FIELDS, row))
        else:
            data = dict(row)

        return cls(
            id=data.get("id"),
            title=str(data["title"]),
            description=str(data.get("description") or ""),
            category=str(data["category"]),
            priority=Priority.from_value(data["priority"]),
            due_date=str(data["due_date"]),
            status=Status.from_value(data["status"]),
            created_at=str(data.get("created_at") or current_timestamp()),
        )
