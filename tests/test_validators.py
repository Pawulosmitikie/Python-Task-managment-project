"""Unit tests for utils.validators."""

from __future__ import annotations

import pytest

from models.task import MAX_TITLE_LENGTH, Priority, Status
from utils.validators import (
    ValidationError,
    validate_category,
    validate_description,
    validate_due_date,
    validate_priority,
    validate_status,
    validate_task_id,
    validate_task_payload,
    validate_title,
)


def test_validate_title_trims_and_accepts_valid_title() -> None:
    assert validate_title("  Revise Linear Algebra  ") == "Revise Linear Algebra"


@pytest.mark.parametrize("bad_title", ["", "   ", None])
def test_validate_title_rejects_empty(bad_title: str | None) -> None:
    with pytest.raises(ValidationError, match="empty"):
        validate_title(bad_title)


def test_validate_title_rejects_too_long() -> None:
    with pytest.raises(ValidationError, match=str(MAX_TITLE_LENGTH)):
        validate_title("a" * (MAX_TITLE_LENGTH + 1))


def test_validate_description_handles_none_and_whitespace() -> None:
    assert validate_description(None) == ""
    assert validate_description("  Chapter 4 notes  ") == "Chapter 4 notes"


def test_validate_category_case_insensitive_canonicalization() -> None:
    assert validate_category("exam") == "Exam"
    assert validate_category("  study ") == "Study"


def test_validate_category_rejects_unknown() -> None:
    with pytest.raises(ValidationError, match="Invalid category"):
        validate_category("Gaming")


def test_validate_due_date_accepts_valid_iso_date() -> None:
    assert validate_due_date(" 2026-12-31 ") == "2026-12-31"


@pytest.mark.parametrize(
    "bad_date",
    ["", "   ", "2026/12/31", "31-12-2026", "2026-2-5", "2026-02-30", "2026-13-01"],
)
def test_validate_due_date_rejects_invalid_dates(bad_date: str) -> None:
    with pytest.raises(ValidationError):
        validate_due_date(bad_date)


def test_validate_priority_and_status() -> None:
    assert validate_priority("high") == Priority.HIGH
    assert validate_status("completed") == Status.COMPLETED

    with pytest.raises(ValidationError):
        validate_priority("Urgent")
    with pytest.raises(ValidationError):
        validate_status("Archived")


def test_validate_task_id() -> None:
    assert validate_task_id(5) == 5
    for bad_id in (0, -3, True, "5", None):
        with pytest.raises(ValidationError):
            validate_task_id(bad_id)


def test_validate_task_payload_normalizes_all_fields() -> None:
    cleaned = validate_task_payload(
        title="  Algorithms Lab 3  ",
        description="  Implement Dijkstra  ",
        category="assignment",
        priority="High",
        due_date="2026-12-20",
        status="pending",
    )
    assert cleaned == {
        "title": "Algorithms Lab 3",
        "description": "Implement Dijkstra",
        "category": "Assignment",
        "priority": Priority.HIGH,
        "due_date": "2026-12-20",
        "status": Status.PENDING,
    }
