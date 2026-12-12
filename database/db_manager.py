"""SQLite persistence manager for the Daily Study Planner."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Any, Iterator, Optional

from models.task import Status, Task

DEFAULT_DB_NAME: str = "planner.db"
DEFAULT_DB_PATH: Path = Path(__file__).resolve().parent.parent / DEFAULT_DB_NAME
TASKS_TABLE: str = "tasks"

CREATE_TASKS_TABLE_SQL: str = f"""
CREATE TABLE IF NOT EXISTS {TASKS_TABLE} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    due_date TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

SELECT_ALL_COLUMNS_SQL: str = (
    "SELECT id, title, description, category, priority, due_date, status, created_at "
    f"FROM {TASKS_TABLE}"
)
INSERT_TASK_SQL: str = (
    f"INSERT INTO {TASKS_TABLE} "
    "(title, description, category, priority, due_date, status, created_at) "
    "VALUES (?, ?, ?, ?, ?, ?, ?);"
)
UPDATE_TASK_SQL: str = (
    f"UPDATE {TASKS_TABLE} "
    "SET title = ?, description = ?, category = ?, priority = ?, due_date = ?, status = ? "
    "WHERE id = ?;"
)
UPDATE_TASK_STATUS_SQL: str = (
    f"UPDATE {TASKS_TABLE} SET status = ? WHERE id = ?;"
)
DELETE_TASK_SQL: str = f"DELETE FROM {TASKS_TABLE} WHERE id = ?;"
ORDER_BY_DEFAULT_SQL: str = " ORDER BY due_date ASC, id DESC;"


class DatabaseError(RuntimeError):
    """Raised when a SQLite database operation fails."""


class DatabaseManager:
    """Manages SQLite connections, schema initialization, and task CRUD queries."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        """Initialize the database manager and ensure the schema exists."""
        self.db_path: Path = Path(db_path)
        self.initialize_database()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Provide a transactional SQLite connection with automatic cleanup."""
        conn: Optional[sqlite3.Connection] = None
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            yield conn
            conn.commit()
        except (sqlite3.Error, OSError) as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
            raise DatabaseError(f"Database operation failed: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()

    def initialize_database(self) -> None:
        """Create the tasks table if it does not already exist."""
        with self._connection() as conn:
            conn.execute(CREATE_TASKS_TABLE_SQL)

    def insert_task(self, task: Task) -> Task:
        """Insert a new task row and return the Task with its assigned ID."""
        params: tuple[Any, ...] = (
            task.title,
            task.description,
            task.category,
            task.priority.value,
            task.due_date,
            task.status.value,
            task.created_at,
        )
        with self._connection() as conn:
            cursor = conn.execute(INSERT_TASK_SQL, params)
            task.id = cursor.lastrowid
        return task

    def fetch_all_tasks(self) -> list[Task]:
        """Return all tasks ordered by due date ascending and newest ID first."""
        query = f"{SELECT_ALL_COLUMNS_SQL}{ORDER_BY_DEFAULT_SQL}"
        with self._connection() as conn:
            rows = conn.execute(query).fetchall()
        return [Task.from_row(dict(row)) for row in rows]

    def fetch_task_by_id(self, task_id: int) -> Optional[Task]:
        """Fetch a single task by primary key, or None if not found."""
        query = f"{SELECT_ALL_COLUMNS_SQL} WHERE id = ?;"
        with self._connection() as conn:
            row = conn.execute(query, (task_id,)).fetchone()
        return Task.from_row(dict(row)) if row is not None else None

    def update_task(self, task: Task) -> bool:
        """Update an existing task record. Returns True if a row was modified."""
        if task.id is None:
            raise DatabaseError("Cannot update a task without an ID.")
        params: tuple[Any, ...] = (
            task.title,
            task.description,
            task.category,
            task.priority.value,
            task.due_date,
            task.status.value,
            task.id,
        )
        with self._connection() as conn:
            cursor = conn.execute(UPDATE_TASK_SQL, params)
            return cursor.rowcount > 0

    def update_task_status(self, task_id: int, status: Status) -> bool:
        """Update only the status of a task. Returns True if a row was modified."""
        with self._connection() as conn:
            cursor = conn.execute(UPDATE_TASK_STATUS_SQL, (status.value, task_id))
            return cursor.rowcount > 0

    def delete_task(self, task_id: int) -> bool:
        """Delete a task by ID. Returns True if a row was removed."""
        with self._connection() as conn:
            cursor = conn.execute(DELETE_TASK_SQL, (task_id,))
            return cursor.rowcount > 0

    def search_tasks(
        self,
        keyword: str = "",
        category: Optional[str] = None,
        status: Optional[Status] = None,
    ) -> list[Task]:
        """Search tasks using parameterized keyword, category, and status filters."""
        clauses: list[str] = []
        params: list[Any] = []

        cleaned_keyword = keyword.strip().lower()
        if cleaned_keyword:
            like_pattern = f"%{cleaned_keyword}%"
            clauses.append("(LOWER(title) LIKE ? OR LOWER(description) LIKE ?)")
            params.extend([like_pattern, like_pattern])

        if category:
            clauses.append("category = ?")
            params.append(category)

        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)

        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"{SELECT_ALL_COLUMNS_SQL}{where_sql}{ORDER_BY_DEFAULT_SQL}"

        with self._connection() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [Task.from_row(dict(row)) for row in rows]
