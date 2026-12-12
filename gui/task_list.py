"""Task list, search/filter bar, and Treeview table frame for the GUI."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Optional

from models.task import (
    DEFAULT_CATEGORIES,
    PRIORITY_SORT_ORDER,
    Status,
    Task,
)
from services.task_service import ALL_FILTER_OPTION

FRAME_PADDING: int = 12
TREEVIEW_HEIGHT: int = 16

# Column specifications: (key, heading_text, width, anchor)
TREEVIEW_COLUMN_SPECS: tuple[tuple[str, str, int, str], ...] = (
    ("id", "ID", 48, "center"),
    ("title", "Title", 210, "w"),
    ("category", "Category", 95, "center"),
    ("priority", "Priority", 80, "center"),
    ("due_date", "Due Date", 95, "center"),
    ("status", "Status", 90, "center"),
    ("created_at", "Created At", 140, "center"),
)


class TaskListFrame(ttk.LabelFrame):
    """Reusable panel containing task search filters, Treeview table, and actions."""

    def __init__(
        self,
        parent: tk.Misc,
        on_select: Callable[[int], None],
        on_search: Callable[[str, str, str], None],
        on_reset: Callable[[], None],
        on_toggle_completed: Callable[[int], None],
        on_delete: Callable[[int], None],
        on_export_csv: Callable[[], None],
        on_export_txt: Callable[[], None],
        on_show_analytics: Callable[[], None],
    ) -> None:
        """Initialize filters, Treeview columns, and action buttons."""
        super().__init__(parent, text="Study Tasks", padding=FRAME_PADDING)
        self._on_select = on_select
        self._on_search = on_search
        self._on_reset = on_reset
        self._on_toggle_completed = on_toggle_completed
        self._on_delete = on_delete
        self._on_export_csv = on_export_csv
        self._on_export_txt = on_export_txt
        self._on_show_analytics = on_show_analytics

        self._tasks_cache: list[Task] = []
        self._sort_reverse: dict[str, bool] = {}

        self._search_var = tk.StringVar()
        self._category_filter_var = tk.StringVar(value=ALL_FILTER_OPTION)
        self._status_filter_var = tk.StringVar(value=ALL_FILTER_OPTION)

        self._build_filter_bar()
        self._build_treeview()
        self._build_action_bar()

    def _build_filter_bar(self) -> None:
        """Build search entry and category/status filter controls."""
        filter_frame = ttk.Frame(self)
        filter_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_frame, text="Search:").pack(side="left", padx=(0, 4))
        search_entry = ttk.Entry(filter_frame, textvariable=self._search_var, width=22)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        search_entry.bind("<Return>", lambda _event: self._trigger_search())

        ttk.Label(filter_frame, text="Category:").pack(side="left", padx=(0, 4))
        category_combo = ttk.Combobox(
            filter_frame,
            textvariable=self._category_filter_var,
            values=(ALL_FILTER_OPTION, *DEFAULT_CATEGORIES),
            state="readonly",
            width=12,
        )
        category_combo.pack(side="left", padx=(0, 8))
        category_combo.bind("<<ComboboxSelected>>", lambda _event: self._trigger_search())

        ttk.Label(filter_frame, text="Status:").pack(side="left", padx=(0, 4))
        status_combo = ttk.Combobox(
            filter_frame,
            textvariable=self._status_filter_var,
            values=(ALL_FILTER_OPTION, *Status.values()),
            state="readonly",
            width=11,
        )
        status_combo.pack(side="left", padx=(0, 8))
        status_combo.bind("<<ComboboxSelected>>", lambda _event: self._trigger_search())

        ttk.Button(filter_frame, text="Search", command=self._trigger_search).pack(
            side="left", padx=(0, 4)
        )
        ttk.Button(filter_frame, text="Reset", command=self._trigger_reset).pack(
            side="left"
        )

    def _build_treeview(self) -> None:
        """Build the Treeview table with vertical and horizontal scrollbars."""
        tree_container = ttk.Frame(self)
        tree_container.pack(fill="both", expand=True)
        tree_container.rowconfigure(0, weight=1)
        tree_container.columnconfigure(0, weight=1)

        column_keys = tuple(spec[0] for spec in TREEVIEW_COLUMN_SPECS)
        self._tree = ttk.Treeview(
            tree_container,
            columns=column_keys,
            show="headings",
            selectmode="browse",
            height=TREEVIEW_HEIGHT,
        )

        for key, heading, width, anchor in TREEVIEW_COLUMN_SPECS:
            self._tree.heading(
                key,
                text=heading,
                command=lambda col=key: self._sort_by_column(col),
            )
            self._tree.column(
                key,
                width=width,
                minwidth=min(width, 45),
                anchor=anchor,  # type: ignore[arg-type]
                stretch=(key == "title"),
            )

        self._tree.tag_configure("completed", foreground="#6b7280")
        self._tree.tag_configure("high_priority", foreground="#b91c1c")

        y_scroll = ttk.Scrollbar(
            tree_container, orient="vertical", command=self._tree.yview
        )
        x_scroll = ttk.Scrollbar(
            tree_container, orient="horizontal", command=self._tree.xview
        )
        self._tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self._tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        self._tree.bind("<<TreeviewSelect>>", self._handle_row_select)

    def _build_action_bar(self) -> None:
        """Build task management, export, and analytics action buttons."""
        action_frame = ttk.Frame(self)
        action_frame.pack(fill="x", pady=(10, 0))

        ttk.Button(
            action_frame,
            text="Toggle Completed",
            command=self._handle_toggle_click,
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            action_frame,
            text="Delete Task",
            command=self._handle_delete_click,
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            action_frame,
            text="View Analytics",
            command=self._on_show_analytics,
        ).pack(side="right", padx=(6, 0))

        ttk.Button(
            action_frame,
            text="Export TXT",
            command=self._on_export_txt,
        ).pack(side="right", padx=(6, 0))

        ttk.Button(
            action_frame,
            text="Export CSV",
            command=self._on_export_csv,
        ).pack(side="right")

    def _trigger_search(self) -> None:
        """Invoke the search callback with current filter values."""
        criteria = self.get_filter_criteria()
        self._on_search(
            criteria["keyword"],
            criteria["category"],
            criteria["status"],
        )

    def _trigger_reset(self) -> None:
        """Reset filters and notify parent."""
        self.reset_filters()
        self._on_reset()

    def _handle_row_select(self, _event: tk.Event[Any]) -> None:
        """Notify parent when a row is selected in the Treeview."""
        task_id = self.get_selected_task_id()
        if task_id is not None:
            self._on_select(task_id)

    def _handle_toggle_click(self) -> None:
        """Invoke completion toggle for the selected row, or pass -1 if none."""
        task_id = self.get_selected_task_id()
        self._on_toggle_completed(task_id if task_id is not None else -1)

    def _handle_delete_click(self) -> None:
        """Invoke delete handler for the selected row, or pass -1 if none."""
        task_id = self.get_selected_task_id()
        self._on_delete(task_id if task_id is not None else -1)

    def _sort_by_column(self, column: str) -> None:
        """Sort currently displayed tasks by the clicked Treeview column."""
        reverse = self._sort_reverse.get(column, False)
        self._sort_reverse[column] = not reverse

        def sort_key(task: Task) -> Any:
            if column == "id":
                return task.id or 0
            if column == "priority":
                return PRIORITY_SORT_ORDER.get(task.priority, 99)
            if column == "status":
                return task.status.value.lower()
            return str(getattr(task, column, "")).lower()

        sorted_tasks = sorted(self._tasks_cache, key=sort_key, reverse=reverse)
        self.populate_tasks(sorted_tasks)

    def populate_tasks(self, tasks: list[Task]) -> None:
        """Replace Treeview rows with the supplied list of Task objects."""
        self._tasks_cache = list(tasks)
        for item_id in self._tree.get_children():
            self._tree.delete(item_id)

        for task in tasks:
            tags: tuple[str, ...] = ()
            if task.is_completed:
                tags = ("completed",)
            elif task.priority.value == "High":
                tags = ("high_priority",)

            row_values = (
                task.id,
                task.title,
                task.category,
                task.priority.value,
                task.due_date,
                task.status.value,
                task.created_at,
            )
            self._tree.insert(
                "",
                "end",
                iid=str(task.id),
                values=row_values,
                tags=tags,
            )

    def get_selected_task_id(self) -> Optional[int]:
        """Return the integer ID of the selected Treeview row, or None."""
        selection = self._tree.selection()
        if not selection:
            return None
        try:
            return int(selection[0])
        except ValueError:
            return None

    def get_filter_criteria(self) -> dict[str, str]:
        """Return current keyword, category, and status filter selections."""
        return {
            "keyword": self._search_var.get(),
            "category": self._category_filter_var.get(),
            "status": self._status_filter_var.get(),
        }

    def reset_filters(self) -> None:
        """Restore search entry and filter dropdowns to their defaults."""
        self._search_var.set("")
        self._category_filter_var.set(ALL_FILTER_OPTION)
        self._status_filter_var.set(ALL_FILTER_OPTION)
