======================================================================
DAILY STUDY PLANNER AND TASK MANAGEMENT SYSTEM
======================================================================

Overview
--------
A desktop study planner and task management application built with Python,
Tkinter, SQLite (sqlite3), and Matplotlib. It follows a clean layered
architecture separating models, validation utilities, database persistence,
business services, and GUI components.

Project Structure
-----------------
study_planner/
  main.py                  Application entry point
  README.txt               Project documentation, schema, and usage
  requirements.txt         Python dependencies
  planner.db               Auto-created SQLite database on first launch
  models/
    task.py                Task dataclass, Priority/Status enums, constants
  utils/
    validators.py          Input validation helpers and ValidationError
  database/
    db_manager.py          SQLite DatabaseManager with parameterized queries
  services/
    task_service.py        CRUD, search, filtering, and analytics stats
    export_service.py      CSV and TXT backup file export service
  gui/
    app.py                 Main Tkinter window, dialogs, and matplotlib charts
    task_form.py           Task creation/editing form panel
    task_list.py           Search bar, Treeview table, and action controls
  tests/
    test_validators.py     Pytest unit tests for input validators
    test_task_service.py   Pytest integration tests for services & exports

Prerequisites & Setup
---------------------
1. Python 3.10+ (Tkinter included with standard Python on Windows/macOS).
2. Create and activate a virtual environment (optional if already present):
     python -m venv venv
     .\venv\Scripts\Activate.ps1      (Windows PowerShell)
     source venv/bin/activate         (macOS / Linux)
3. Install dependencies (matplotlib and pytest):
     pip install -r requirements.txt
   or:
     pip install matplotlib pytest

Running the Application
-----------------------
From the study_planner/ directory:
  python main.py

On startup, `planner.db` and the `tasks` table are created automatically if
they do not already exist.

Running Tests
-------------
From the study_planner/ directory:
  python -m pytest -v

Features
--------
- Full CRUD: Add, view, update, delete, and mark tasks as completed.
- Search & Filter: Filter tasks by keyword (title/description), category, and
  status, plus column-click sorting in the Treeview table.
- Validation & Error Handling: Guards against empty titles, invalid dates
  (strict YYYY-MM-DD), missing files/directories, and SQLite errors.
- File Exports: Save all tasks to a CSV spreadsheet or formatted TXT backup
  using a native file save dialog.
- Analytics Chart: View a Matplotlib pie chart (tasks by status) and bar
  chart (tasks by category).

SQLite Database Schema (planner.db)
-----------------------------------
Table: tasks

  Column       Type     Constraints / Notes
  -----------  -------  ---------------------------------------------
  id           INTEGER  PRIMARY KEY AUTOINCREMENT
  title        TEXT     NOT NULL (1 to 120 characters)
  description  TEXT     NOT NULL DEFAULT '' (up to 1000 characters)
  category     TEXT     NOT NULL (Study, Assignment, Exam, Project,
                        Reading, Revision, Other)
  priority     TEXT     NOT NULL (Low, Medium, High)
  due_date     TEXT     NOT NULL (YYYY-MM-DD)
  status       TEXT     NOT NULL (Pending, Completed)
  created_at   TEXT     NOT NULL (YYYY-MM-DD HH:MM:SS)

Sample Data
-----------
Example tasks you can enter in the GUI or insert for testing:

1. Title       : Revise Data Structures & Algorithms
   Category    : Exam
   Priority    : High
   Due Date    : 2026-12-20
   Status      : Pending
   Description : Review trees, graphs, and dynamic programming practice sets.

2. Title       : Submit Database Systems Lab 4
   Category    : Assignment
   Priority    : High
   Due Date    : 2026-12-16
   Status      : Completed
   Description : Finalize SQL queries and ER diagram PDF submission.

3. Title       : Read Operating Systems Chapter 6
   Category    : Reading
   Priority    : Medium
   Due Date    : 2026-12-18
   Status      : Pending
   Description : Focus on deadlocks, Banker's algorithm, and recovery notes.

4. Title       : Build Tkinter Study Planner Prototype
   Category    : Project
   Priority    : Low
   Due Date    : 2026-12-24
   Status      : Pending
   Description : Add CSV export and Matplotlib analytics chart verification.
