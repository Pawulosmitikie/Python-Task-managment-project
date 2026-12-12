"""Entry point for the Daily Study Planner and Task Management System."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from database.db_manager import DEFAULT_DB_PATH, DatabaseError, DatabaseManager
from gui.app import StudyPlannerApp
from services.export_service import ExportService
from services.task_service import TaskService


def main() -> None:
    """Initialize persistence, services, and the Tkinter GUI main loop."""
    root = tk.Tk()
    try:
        db_manager = DatabaseManager(DEFAULT_DB_PATH)
        task_service = TaskService(db_manager)
        export_service = ExportService()
        StudyPlannerApp(root, task_service=task_service, export_service=export_service)
        root.mainloop()
    except DatabaseError as exc:
        messagebox.showerror("Startup Database Error", str(exc), parent=root)
        root.destroy()
        sys.exit(1)
    except Exception as exc:
        messagebox.showerror(
            "Fatal Startup Error",
            f"An unexpected error occurred while starting the app:\n{exc}",
            parent=root,
        )
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    main()
