"""Main Tkinter application window coordinating GUI, services, and charts."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any, Optional

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from database.db_manager import DatabaseError
from gui.task_form import TaskFormFrame
from gui.task_list import TaskListFrame
from models.task import Status, Task
from services.export_service import ExportError, ExportService
from services.task_service import TaskNotFoundError, TaskService
from utils.validators import ValidationError

APP_TITLE: str = "Daily Study Planner & Task Management System"
WINDOW_GEOMETRY: str = "1160x680"
MIN_WINDOW_WIDTH: int = 960
MIN_WINDOW_HEIGHT: int = 580
ANALYTICS_GEOMETRY: str = "860x440"

CSV_FILETYPES: tuple[tuple[str, str], ...] = (
    ("CSV files", "*.csv"),
    ("All files", "*.*"),
)
TXT_FILETYPES: tuple[tuple[str, str], ...] = (
    ("Text files", "*.txt"),
    ("All files", "*.*"),
)

STATUS_CHART_COLORS: dict[str, str] = {
    Status.PENDING.value: "#f59e0b",
    Status.COMPLETED.value: "#10b981",
}
BAR_CHART_COLOR: str = "#3b82f6"


class StudyPlannerApp:
    """Top-level GUI controller connecting TaskFormFrame, TaskListFrame, and services."""

    def __init__(
        self,
        root: tk.Tk,
        task_service: TaskService,
        export_service: ExportService,
    ) -> None:
        """Configure the main window, build layout, and load initial tasks."""
        self._root = root
        self._task_service = task_service
        self._export_service = export_service
        self._current_tasks: list[Task] = []

        self._summary_var = tk.StringVar(value="Loading tasks...")
        self._status_var = tk.StringVar(value="Ready.")

        self._configure_window()
        self._build_layout()
        self.refresh_tasks()

    def _configure_window(self) -> None:
        """Apply window title, size, minimum dimensions, and ttk theme."""
        self._root.title(APP_TITLE)
        self._root.geometry(WINDOW_GEOMETRY)
        self._root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        style = ttk.Style(self._root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

    def _build_layout(self) -> None:
        """Assemble header, form panel, list panel, and bottom status bar."""
        header = ttk.Frame(self._root, padding=(14, 10, 14, 6))
        header.pack(fill="x")

        ttk.Label(
            header,
            text=APP_TITLE,
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left")

        ttk.Label(
            header,
            textvariable=self._summary_var,
            font=("Segoe UI", 10),
        ).pack(side="right")

        content = ttk.Frame(self._root, padding=(14, 4, 14, 8))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1, minsize=340)
        content.columnconfigure(1, weight=2, minsize=580)
        content.rowconfigure(0, weight=1)

        self._form_frame = TaskFormFrame(
            content,
            on_add=self._handle_add_task,
            on_update=self._handle_update_task,
            on_clear=lambda: self._set_status("Form cleared."),
        )
        self._form_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        self._list_frame = TaskListFrame(
            content,
            on_select=self._handle_select_task,
            on_search=self._handle_search,
            on_reset=self.refresh_tasks,
            on_toggle_completed=self._handle_toggle_completed,
            on_delete=self._handle_delete_task,
            on_export_csv=self._handle_export_csv,
            on_export_txt=self._handle_export_txt,
            on_show_analytics=self._handle_show_analytics,
        )
        self._list_frame.grid(row=0, column=1, sticky="nsew")

        status_bar = ttk.Label(
            self._root,
            textvariable=self._status_var,
            relief="sunken",
            anchor="w",
            padding=(10, 4),
        )
        status_bar.pack(fill="x", side="bottom")

    def _set_status(self, message: str) -> None:
        """Update the bottom status bar text."""
        self._status_var.set(message)

    def _update_summary_banner(self) -> None:
        """Recompute summary statistics from all tasks and update the header label."""
        all_tasks = self._task_service.get_all_tasks()
        stats = self._task_service.get_summary_stats(all_tasks)
        by_status = stats["by_status"]
        self._summary_var.set(
            f"Total: {stats['total']}  |  "
            f"Pending: {by_status.get(Status.PENDING.value, 0)}  |  "
            f"Completed: {by_status.get(Status.COMPLETED.value, 0)}  |  "
            f"Categories: {len(stats['active_categories'])}"
        )

    def refresh_tasks(self) -> None:
        """Reload tasks matching active filters and refresh the summary banner."""
        try:
            criteria = self._list_frame.get_filter_criteria()
            tasks = self._task_service.search_tasks(
                keyword=criteria["keyword"],
                category=criteria["category"],
                status=criteria["status"],
            )
            self._current_tasks = tasks
            self._list_frame.populate_tasks(tasks)
            self._update_summary_banner()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Load Error", str(exc))
            self._set_status(f"Error loading tasks: {exc}")
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Failed to load tasks: {exc}")

    def _handle_add_task(self, form_data: dict[str, Any]) -> None:
        """Validate and create a new task from form inputs."""
        try:
            created = self._task_service.add_task(
                title=form_data["title"],
                description=form_data["description"],
                category=form_data["category"],
                priority=form_data["priority"],
                due_date=form_data["due_date"],
                status=form_data["status"],
            )
            self._form_frame.clear_form()
            self.refresh_tasks()
            self._set_status(f"Added task #{created.id}: '{created.title}'.")
            messagebox.showinfo("Task Added", f"Task '{created.title}' was added.")
        except ValidationError as exc:
            messagebox.showwarning("Validation Error", str(exc))
            self._set_status(f"Validation failed: {exc}")
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))
            self._set_status(f"Database error: {exc}")
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not add task: {exc}")

    def _handle_update_task(self, task_id: int, form_data: dict[str, Any]) -> None:
        """Validate and save edits to the currently selected task."""
        try:
            updated = self._task_service.update_task(
                task_id=task_id,
                title=form_data["title"],
                description=form_data["description"],
                category=form_data["category"],
                priority=form_data["priority"],
                due_date=form_data["due_date"],
                status=form_data["status"],
            )
            self._form_frame.clear_form()
            self.refresh_tasks()
            self._set_status(f"Updated task #{updated.id}: '{updated.title}'.")
            messagebox.showinfo("Task Updated", f"Task '{updated.title}' was updated.")
        except ValidationError as exc:
            messagebox.showwarning("Validation Error", str(exc))
            self._set_status(f"Validation failed: {exc}")
        except TaskNotFoundError as exc:
            messagebox.showwarning("Task Not Found", str(exc))
            self._form_frame.clear_form()
            self.refresh_tasks()
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))
            self._set_status(f"Database error: {exc}")
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not update task: {exc}")

    def _handle_select_task(self, task_id: int) -> None:
        """Load the selected task from the database into the form."""
        try:
            task = self._task_service.get_task(task_id)
            self._form_frame.load_task(task)
            self._set_status(f"Selected task #{task.id}: '{task.title}'.")
        except TaskNotFoundError as exc:
            messagebox.showwarning("Task Not Found", str(exc))
            self.refresh_tasks()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not load task: {exc}")

    def _handle_toggle_completed(self, task_id: int) -> None:
        """Toggle the completion status of the selected task."""
        if task_id <= 0:
            messagebox.showwarning(
                "No Selection", "Please select a task from the table first."
            )
            return
        try:
            task = self._task_service.get_task(task_id)
            updated = self._task_service.mark_completed(
                task_id, completed=not task.is_completed
            )
            if self._form_frame.selected_task_id == updated.id:
                self._form_frame.load_task(updated)
            self.refresh_tasks()
            self._set_status(
                f"Task #{updated.id} marked as {updated.status.value}."
            )
        except TaskNotFoundError as exc:
            messagebox.showwarning("Task Not Found", str(exc))
            self.refresh_tasks()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not update status: {exc}")

    def _handle_delete_task(self, task_id: int) -> None:
        """Confirm and delete the selected task."""
        if task_id <= 0:
            messagebox.showwarning(
                "No Selection", "Please select a task from the table to delete."
            )
            return
        try:
            task = self._task_service.get_task(task_id)
            confirmed = messagebox.askyesno(
                "Confirm Delete",
                f"Are you sure you want to delete task #{task.id}: '{task.title}'?",
            )
            if not confirmed:
                return

            self._task_service.delete_task(task_id)
            if self._form_frame.selected_task_id == task_id:
                self._form_frame.clear_form()
            self.refresh_tasks()
            self._set_status(f"Deleted task #{task_id}: '{task.title}'.")
        except TaskNotFoundError as exc:
            messagebox.showwarning("Task Not Found", str(exc))
            self.refresh_tasks()
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Could not delete task: {exc}")

    def _handle_search(self, keyword: str, category: str, status: str) -> None:
        """Apply keyword, category, and status filters to the task table."""
        try:
            tasks = self._task_service.search_tasks(
                keyword=keyword, category=category, status=status
            )
            self._current_tasks = tasks
            self._list_frame.populate_tasks(tasks)
            self._set_status(f"Showing {len(tasks)} matching task(s).")
        except (ValidationError, DatabaseError) as exc:
            messagebox.showerror("Search Error", str(exc))
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Search failed: {exc}")

    def _prompt_and_export(
        self,
        title: str,
        default_ext: str,
        default_name: str,
        filetypes: tuple[tuple[str, str], ...],
        exporter: Any,
    ) -> None:
        """Open a Save As dialog and run the provided export callable safely."""
        try:
            tasks = self._task_service.get_all_tasks()
            if not tasks:
                proceed = messagebox.askyesno(
                    "Empty Task List",
                    "There are currently no tasks. Export an empty file anyway?",
                )
                if not proceed:
                    return

            chosen_path: Optional[str] = filedialog.asksaveasfilename(
                parent=self._root,
                title=title,
                defaultextension=default_ext,
                initialfile=default_name,
                filetypes=filetypes,
            )
            if not chosen_path:
                self._set_status("Export cancelled.")
                return

            saved_path = exporter(tasks, chosen_path)
            self._set_status(f"Exported {len(tasks)} task(s) to {saved_path}.")
            messagebox.showinfo(
                "Export Complete",
                f"Successfully exported {len(tasks)} task(s) to:\n{saved_path}",
            )
        except (ExportError, DatabaseError) as exc:
            messagebox.showerror("Export Error", str(exc))
            self._set_status(f"Export failed: {exc}")
        except Exception as exc:
            messagebox.showerror("Unexpected Error", f"Export failed: {exc}")

    def _handle_export_csv(self) -> None:
        """Export all tasks to a CSV file chosen by the user."""
        self._prompt_and_export(
            title="Export Tasks to CSV",
            default_ext=".csv",
            default_name="study_tasks.csv",
            filetypes=CSV_FILETYPES,
            exporter=self._export_service.export_to_csv,
        )

    def _handle_export_txt(self) -> None:
        """Export all tasks to a formatted TXT backup chosen by the user."""
        self._prompt_and_export(
            title="Export Tasks Backup (TXT)",
            default_ext=".txt",
            default_name="study_tasks_backup.txt",
            filetypes=TXT_FILETYPES,
            exporter=self._export_service.export_to_txt,
        )

    def _handle_show_analytics(self) -> None:
        """Render a matplotlib pie and bar chart window of tasks by status/category."""
        try:
            tasks = self._task_service.get_all_tasks()
            stats = self._task_service.get_summary_stats(tasks)
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))
            return

        if stats["total"] == 0:
            messagebox.showinfo(
                "No Data", "Add at least one task before viewing analytics charts."
            )
            return

        chart_window = tk.Toplevel(self._root)
        chart_window.title("Study Task Analytics")
        chart_window.geometry(ANALYTICS_GEOMETRY)
        chart_window.transient(self._root)

        figure = Figure(figsize=(8.4, 4.0), dpi=100)
        status_ax = figure.add_subplot(1, 2, 1)
        category_ax = figure.add_subplot(1, 2, 2)

        by_status: dict[str, int] = stats["by_status"]
        status_labels = [label for label, count in by_status.items() if count > 0]
        status_counts = [by_status[label] for label in status_labels]
        status_colors = [
            STATUS_CHART_COLORS.get(label, "#64748b") for label in status_labels
        ]
        status_ax.pie(
            status_counts,
            labels=status_labels,
            autopct="%1.1f%%",
            startangle=90,
            colors=status_colors,
        )
        status_ax.set_title("Tasks by Status")

        by_category: dict[str, int] = stats["by_category"]
        categories = list(by_category.keys())
        category_counts = [by_category[cat] for cat in categories]
        bars = category_ax.bar(categories, category_counts, color=BAR_CHART_COLOR)
        category_ax.set_title("Tasks by Category")
        category_ax.set_ylabel("Number of Tasks")
        category_ax.tick_params(axis="x", rotation=25)
        category_ax.yaxis.get_major_locator().set_params(integer=True)
        for bar in bars:
            height = bar.get_height()
            category_ax.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{int(height)}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        figure.tight_layout()
        canvas = FigureCanvasTkAgg(figure, master=chart_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
