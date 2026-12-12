"""Task creation and editing form frame for the Daily Study Planner GUI."""

from __future__ import annotations

from datetime import date
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Optional

from models.task import (
    DATE_FORMAT,
    DEFAULT_CATEGORIES,
    Priority,
    Status,
    Task,
)

FORM_PADDING: int = 12
DESCRIPTION_HEIGHT: int = 5
ENTRY_WIDTH: int = 32


class TaskFormFrame(ttk.LabelFrame):
    """Reusable Tkinter form panel for creating and editing a study task."""

    def __init__(
        self,
        parent: tk.Misc,
        on_add: Callable[[dict[str, Any]], None],
        on_update: Callable[[int, dict[str, Any]], None],
        on_clear: Optional[Callable[[], None]] = None,
    ) -> None:
        """Initialize form widgets, variables, and action callbacks."""
        super().__init__(parent, text="Task Details", padding=FORM_PADDING)
        self._on_add = on_add
        self._on_update = on_update
        self._on_clear = on_clear
        self._selected_task_id: Optional[int] = None

        self._title_var = tk.StringVar()
        self._category_var = tk.StringVar(value=DEFAULT_CATEGORIES[0])
        self._due_date_var = tk.StringVar(value=date.today().strftime(DATE_FORMAT))
        self._priority_var = tk.StringVar(value=Priority.MEDIUM.value)
        self._completed_var = tk.BooleanVar(value=False)
        self._mode_var = tk.StringVar(value="Mode: New Task")

        self._build_widgets()

    @property
    def selected_task_id(self) -> Optional[int]:
        """Return the ID of the currently loaded task, or None when creating new."""
        return self._selected_task_id

    def _build_widgets(self) -> None:
        """Construct and lay out all form controls."""
        self.columnconfigure(1, weight=1)

        mode_label = ttk.Label(
            self,
            textvariable=self._mode_var,
            font=("Segoe UI", 9, "italic"),
        )
        mode_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        ttk.Label(self, text="Title *:").grid(row=1, column=0, sticky="w", pady=4)
        self._title_entry = ttk.Entry(
            self, textvariable=self._title_var, width=ENTRY_WIDTH
        )
        self._title_entry.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(self, text="Category *:").grid(row=2, column=0, sticky="w", pady=4)
        self._category_combo = ttk.Combobox(
            self,
            textvariable=self._category_var,
            values=DEFAULT_CATEGORIES,
            state="readonly",
            width=ENTRY_WIDTH - 2,
        )
        self._category_combo.grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(self, text="Due Date *:").grid(row=3, column=0, sticky="w", pady=4)
        date_container = ttk.Frame(self)
        date_container.grid(row=3, column=1, sticky="ew", pady=4)
        date_container.columnconfigure(0, weight=1)

        self._due_date_entry = ttk.Entry(
            date_container, textvariable=self._due_date_var, width=16
        )
        self._due_date_entry.grid(row=0, column=0, sticky="ew")
        ttk.Label(date_container, text=" (YYYY-MM-DD)").grid(
            row=0, column=1, sticky="w"
        )

        ttk.Label(self, text="Priority *:").grid(row=4, column=0, sticky="w", pady=4)
        priority_frame = ttk.Frame(self)
        priority_frame.grid(row=4, column=1, sticky="w", pady=4)
        for col_idx, level in enumerate(Priority.values()):
            ttk.Radiobutton(
                priority_frame,
                text=level,
                value=level,
                variable=self._priority_var,
            ).grid(row=0, column=col_idx, padx=(0, 10))

        ttk.Label(self, text="Status:").grid(row=5, column=0, sticky="w", pady=4)
        self._completed_check = ttk.Checkbutton(
            self,
            text="Mark as Completed",
            variable=self._completed_var,
        )
        self._completed_check.grid(row=5, column=1, sticky="w", pady=4)

        ttk.Label(self, text="Description:").grid(row=6, column=0, sticky="nw", pady=4)
        self._description_text = tk.Text(
            self,
            height=DESCRIPTION_HEIGHT,
            width=ENTRY_WIDTH,
            wrap="word",
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1,
        )
        self._description_text.grid(row=6, column=1, sticky="nsew", pady=4)
        self.rowconfigure(6, weight=1)

        button_frame = ttk.Frame(self)
        button_frame.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        button_frame.columnconfigure((0, 1, 2), weight=1)

        self._add_button = ttk.Button(
            button_frame, text="Add Task", command=self._handle_add_click
        )
        self._add_button.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self._update_button = ttk.Button(
            button_frame,
            text="Update Task",
            command=self._handle_update_click,
            state="disabled",
        )
        self._update_button.grid(row=0, column=1, sticky="ew", padx=4)

        self._clear_button = ttk.Button(
            button_frame, text="Clear", command=self._handle_clear_click
        )
        self._clear_button.grid(row=0, column=2, sticky="ew", padx=(4, 0))

    def _handle_add_click(self) -> None:
        """Forward collected form values to the add callback."""
        self._on_add(self.get_form_data())

    def _handle_update_click(self) -> None:
        """Forward selected task ID and form values to the update callback."""
        if self._selected_task_id is not None:
            self._on_update(self._selected_task_id, self.get_form_data())

    def _handle_clear_click(self) -> None:
        """Reset the form and notify the optional clear callback."""
        self.clear_form()
        if self._on_clear is not None:
            self._on_clear()

    def get_form_data(self) -> dict[str, Any]:
        """Collect current widget values into a dictionary."""
        description = self._description_text.get("1.0", "end-1c")
        status = Status.COMPLETED if self._completed_var.get() else Status.PENDING
        return {
            "title": self._title_var.get(),
            "description": description,
            "category": self._category_var.get(),
            "priority": self._priority_var.get(),
            "due_date": self._due_date_var.get(),
            "status": status,
        }

    def load_task(self, task: Task) -> None:
        """Populate form fields from an existing Task and switch to edit mode."""
        self._selected_task_id = task.id
        self._title_var.set(task.title)
        self._category_var.set(task.category)
        self._due_date_var.set(task.due_date)
        self._priority_var.set(task.priority.value)
        self._completed_var.set(task.is_completed)

        self._description_text.delete("1.0", tk.END)
        self._description_text.insert("1.0", task.description)

        self._mode_var.set(f"Mode: Editing Task #{task.id}")
        self._update_button.config(state="normal")

    def clear_form(self) -> None:
        """Reset all form fields back to defaults for adding a new task."""
        self._selected_task_id = None
        self._title_var.set("")
        self._category_var.set(DEFAULT_CATEGORIES[0])
        self._due_date_var.set(date.today().strftime(DATE_FORMAT))
        self._priority_var.set(Priority.MEDIUM.value)
        self._completed_var.set(False)
        self._description_text.delete("1.0", tk.END)

        self._mode_var.set("Mode: New Task")
        self._update_button.config(state="disabled")
        self._title_entry.focus_set()
