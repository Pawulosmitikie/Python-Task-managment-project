"""File export service for generating CSV and plain-text task backups."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from models.task import TIMESTAMP_FORMAT, Status, Task

CSV_HEADERS: tuple[str, ...] = (
    "ID",
    "Title",
    "Description",
    "Category",
    "Priority",
    "Due Date",
    "Status",
    "Created At",
)
DEFAULT_ENCODING: str = "utf-8"
TXT_DIVIDER: str = "=" * 64
TXT_TASK_SEPARATOR: str = "-" * 64


class ExportError(OSError):
    """Raised when exporting tasks to a file fails."""


class ExportService:
    """Handles exporting task collections to CSV spreadsheets and TXT backups."""

    @staticmethod
    def _validate_output_path(file_path: str | Path) -> Path:
        """Ensure the target path is non-empty and its parent directory exists."""
        raw_path = str(file_path).strip() if file_path is not None else ""
        if not raw_path:
            raise ExportError("Export file path cannot be empty.")

        target = Path(raw_path)
        if target.exists() and target.is_dir():
            raise ExportError(f"Target path '{target}' is a directory, not a file.")
        if not target.parent.exists():
            raise ExportError(
                f"Destination folder does not exist: '{target.parent}'."
            )
        return target

    def export_to_csv(self, tasks: list[Task], file_path: str | Path) -> Path:
        """Write tasks to a CSV file using CSV_HEADERS and return the output Path."""
        target = self._validate_output_path(file_path)
        try:
            with target.open("w", newline="", encoding=DEFAULT_ENCODING) as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(CSV_HEADERS)
                for task in tasks:
                    writer.writerow(task.to_tuple())
        except (OSError, csv.Error) as exc:
            raise ExportError(f"Failed to export CSV to '{target}': {exc}") from exc
        return target

    def export_to_txt(self, tasks: list[Task], file_path: str | Path) -> Path:
        """Write a human-readable TXT backup of tasks and return the output Path."""
        target = self._validate_output_path(file_path)
        completed_count = sum(1 for task in tasks if task.status == Status.COMPLETED)
        pending_count = len(tasks) - completed_count
        generated_at = datetime.now().strftime(TIMESTAMP_FORMAT)

        lines: list[str] = [
            TXT_DIVIDER,
            "DAILY STUDY PLANNER - TASK BACKUP",
            f"Generated: {generated_at}",
            f"Total Tasks: {len(tasks)} | Pending: {pending_count} | Completed: {completed_count}",
            TXT_DIVIDER,
            "",
        ]

        if not tasks:
            lines.append("No tasks available in backup.")
        else:
            for index, task in enumerate(tasks, start=1):
                description_text = task.description or "(None)"
                lines.extend(
                    [
                        f"[{index}] Task ID: {task.id if task.id is not None else 'N/A'}",
                        f"    Title      : {task.title}",
                        f"    Category   : {task.category}",
                        f"    Priority   : {task.priority.value}",
                        f"    Due Date   : {task.due_date}",
                        f"    Status     : {task.status.value}",
                        f"    Created At : {task.created_at}",
                        f"    Description: {description_text}",
                        TXT_TASK_SEPARATOR,
                    ]
                )

        try:
            target.write_text("\n".join(lines) + "\n", encoding=DEFAULT_ENCODING)
        except OSError as exc:
            raise ExportError(f"Failed to export TXT backup to '{target}': {exc}") from exc
        return target
