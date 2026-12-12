"""Integration tests for TaskService and ExportService using a temporary SQLite DB."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from database.db_manager import DatabaseManager
from models.task import Priority, Status
from services.export_service import CSV_HEADERS, ExportError, ExportService
from services.task_service import TaskNotFoundError, TaskService
from utils.validators import ValidationError


@pytest.fixture()
def task_service(tmp_path: Path) -> TaskService:
    """Provide a TaskService backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_planner.db"
    db_manager = DatabaseManager(db_file)
    return TaskService(db_manager)


def test_add_and_fetch_task(task_service: TaskService) -> None:
    created = task_service.add_task(
        title="Read Operating Systems Ch. 5",
        description="CPU scheduling algorithms",
        category="Reading",
        priority=Priority.HIGH,
        due_date="2026-12-18",
    )
    assert created.id is not None
    assert created.status == Status.PENDING

    fetched = task_service.get_task(created.id)
    assert fetched.title == "Read Operating Systems Ch. 5"
    assert fetched.priority == Priority.HIGH
    assert len(task_service.get_all_tasks()) == 1


def test_add_task_rejects_invalid_input(task_service: TaskService) -> None:
    with pytest.raises(ValidationError):
        task_service.add_task(
            title="   ",
            description="No title",
            category="Study",
            priority=Priority.LOW,
            due_date="2026-12-18",
        )

    with pytest.raises(ValidationError):
        task_service.add_task(
            title="Valid Title",
            description="Bad date",
            category="Study",
            priority=Priority.LOW,
            due_date="2026-02-30",
        )


def test_update_and_mark_completed(task_service: TaskService) -> None:
    created = task_service.add_task(
        title="Database Normalization",
        description="1NF to BCNF",
        category="Study",
        priority=Priority.MEDIUM,
        due_date="2026-12-19",
    )
    assert created.id is not None

    updated = task_service.update_task(
        task_id=created.id,
        title="Database Normalization Review",
        description="1NF to BCNF + practice ER diagrams",
        category="Revision",
        priority=Priority.HIGH,
        due_date="2026-12-21",
        status=Status.PENDING,
    )
    assert updated.title == "Database Normalization Review"
    assert updated.category == "Revision"
    assert updated.priority == Priority.HIGH
    assert updated.created_at == created.created_at

    completed = task_service.mark_completed(created.id, completed=True)
    assert completed.status == Status.COMPLETED
    assert completed.is_completed is True


def test_delete_task_and_missing_id(task_service: TaskService) -> None:
    created = task_service.add_task(
        title="Temporary Task",
        description="",
        category="Other",
        priority=Priority.LOW,
        due_date="2026-12-22",
    )
    assert created.id is not None

    task_service.delete_task(created.id)
    with pytest.raises(TaskNotFoundError):
        task_service.get_task(created.id)
    with pytest.raises(TaskNotFoundError):
        task_service.delete_task(9999)


def test_search_and_summary_stats(task_service: TaskService) -> None:
    t1 = task_service.add_task(
        title="Calculus Mock Exam",
        description="Integration and series",
        category="Exam",
        priority=Priority.HIGH,
        due_date="2026-12-15",
    )
    task_service.add_task(
        title="History Essay",
        description="Draft outline",
        category="Assignment",
        priority=Priority.LOW,
        due_date="2026-12-25",
    )
    assert t1.id is not None
    task_service.mark_completed(t1.id, completed=True)

    exam_matches = task_service.search_tasks(keyword="mock", category="Exam")
    assert len(exam_matches) == 1
    assert exam_matches[0].title == "Calculus Mock Exam"

    completed_matches = task_service.search_tasks(status=Status.COMPLETED)
    assert len(completed_matches) == 1

    stats = task_service.get_summary_stats()
    assert stats["total"] == 2
    assert stats["by_status"][Status.COMPLETED.value] == 1
    assert stats["by_status"][Status.PENDING.value] == 1
    assert stats["active_categories"] == {"Exam", "Assignment"}


def test_export_service_csv_and_txt(
    task_service: TaskService, tmp_path: Path
) -> None:
    task_service.add_task(
        title="Python Unit Tests",
        description="Write pytest coverage",
        category="Project",
        priority=Priority.MEDIUM,
        due_date="2026-12-20",
    )
    tasks = task_service.get_all_tasks()
    exporter = ExportService()

    csv_path = exporter.export_to_csv(tasks, tmp_path / "tasks.csv")
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    assert tuple(rows[0]) == CSV_HEADERS
    assert rows[1][1] == "Python Unit Tests"

    txt_path = exporter.export_to_txt(tasks, tmp_path / "backup.txt")
    content = txt_path.read_text(encoding="utf-8")
    assert "DAILY STUDY PLANNER - TASK BACKUP" in content
    assert "Python Unit Tests" in content


def test_export_service_raises_on_missing_directory(tmp_path: Path) -> None:
    exporter = ExportService()
    missing_dir_file = tmp_path / "nonexistent_dir" / "out.csv"
    with pytest.raises(ExportError, match="Destination folder"):
        exporter.export_to_csv([], missing_dir_file)
