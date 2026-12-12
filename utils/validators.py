"""Reusable input validation utilities for the Daily Study Planner."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from models.task import (
    DATE_FORMAT,
    DEFAULT_CATEGORIES,
    MAX_DESCRIPTION_LENGTH,
    MAX_TITLE_LENGTH,
    VALID_CATEGORIES,
    Priority,
    Status,
)


class ValidationError(ValueError):
    """Raised when user-supplied task input fails validation rules."""


def validate_title(title: Optional[str]) -> str:
    """Validate and normalize a task title.

    Args:
        title: Raw title string from the UI or caller.

    Returns:
        Trimmed non-empty title string.

    Raises:
        ValidationError: If title is empty or exceeds MAX_TITLE_LENGTH.
    """
    cleaned = (title or "").strip()
    if not cleaned:
        raise ValidationError("Task title cannot be empty.")
    if len(cleaned) > MAX_TITLE_LENGTH:
        raise ValidationError(
            f"Task title cannot exceed {MAX_TITLE_LENGTH} characters."
        )
    return cleaned


def validate_description(description: Optional[str]) -> str:
    """Validate and normalize an optional task description."""
    cleaned = (description or "").strip()
    if len(cleaned) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError(
            f"Description cannot exceed {MAX_DESCRIPTION_LENGTH} characters."
        )
    return cleaned


def validate_category(
    category: Optional[str],
    allowed_categories: Optional[set[str]] = None,
) -> str:
    """Validate that the category belongs to the allowed category set."""
    cleaned = (category or "").strip()
    if not cleaned:
        raise ValidationError("Please select a valid category.")

    valid_set = allowed_categories if allowed_categories is not None else VALID_CATEGORIES
    lookup = {item.lower(): item for item in valid_set}
    canonical = lookup.get(cleaned.lower())
    if canonical is None:
        options = ", ".join(DEFAULT_CATEGORIES)
        raise ValidationError(
            f"Invalid category '{cleaned}'. Choose one of: {options}."
        )
    return canonical


def validate_due_date(due_date: Optional[str]) -> str:
    """Validate a due date string strictly against the YYYY-MM-DD format.

    Args:
        due_date: Raw date string.

    Returns:
        Normalized YYYY-MM-DD date string.

    Raises:
        ValidationError: If empty, wrongly formatted, or an invalid calendar date.
    """
    cleaned = (due_date or "").strip()
    if not cleaned:
        raise ValidationError("Due date is required (format: YYYY-MM-DD).")

    # Require exact 4-digit year, 2-digit month, and 2-digit day so inputs
    # like '2026-5-1' are rejected consistently.
    if len(cleaned) != 10 or cleaned[4] != "-" or cleaned[7] != "-":
        raise ValidationError(
            f"Invalid due date '{cleaned}'. Use YYYY-MM-DD format (e.g., 2026-12-31)."
        )

    try:
        parsed = datetime.strptime(cleaned, DATE_FORMAT)
    except ValueError as exc:
        raise ValidationError(
            f"Invalid calendar date '{cleaned}'. Use YYYY-MM-DD format."
        ) from exc

    return parsed.strftime(DATE_FORMAT)


def validate_priority(priority: str | Priority) -> Priority:
    """Validate and convert a priority value to a Priority enum."""
    try:
        return Priority.from_value(priority)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def validate_status(status: str | Status) -> Status:
    """Validate and convert a status value to a Status enum."""
    try:
        return Status.from_value(status)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def validate_task_id(task_id: Any) -> int:
    """Validate that a task ID is a positive integer."""
    if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
        raise ValidationError("Task ID must be a positive integer.")
    return task_id


def validate_task_payload(
    title: Optional[str],
    description: Optional[str],
    category: Optional[str],
    priority: str | Priority,
    due_date: Optional[str],
    status: str | Status = Status.PENDING,
) -> dict[str, Any]:
    """Validate all task input fields together and return normalized values."""
    return {
        "title": validate_title(title),
        "description": validate_description(description),
        "category": validate_category(category),
        "priority": validate_priority(priority),
        "due_date": validate_due_date(due_date),
        "status": validate_status(status),
    }
