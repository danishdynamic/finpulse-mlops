
import json
import time
import uuid

from datetime import datetime, timezone

from src.monitoring.monitor import get_connection

from datetime import datetime, timezone, timedelta

def current_time():
    return datetime.now(timezone.utc).isoformat()


def initialize_run_tables():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                run_id TEXT PRIMARY KEY,
                pipeline_name TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                duration_seconds REAL,
                stats_json TEXT,
                error TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_tasks (
                task_id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                task_name TEXT NOT NULL,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                duration_seconds REAL,
                error TEXT,
                FOREIGN KEY (run_id)
                    REFERENCES pipeline_runs(run_id)
            )
        """)

        # Safely migrate existing databases.
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(pipeline_runs)"
            ).fetchall()
        ]

        if "last_heartbeat" not in columns:
            connection.execute("""
                ALTER TABLE pipeline_runs
                ADD COLUMN last_heartbeat TEXT
            """)


def start_run(pipeline_name):
    run_id = str(uuid.uuid4())
    started_at = current_time()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO pipeline_runs (
                run_id, pipeline_name, status,
                started_at, last_heartbeat
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            run_id,
            pipeline_name,
            "running",
            started_at,
            started_at,
        ))

    return {
        "run_id": run_id,
        "started_at": started_at,
        "timer": time.perf_counter(),
    }


def update_heartbeat(run_id):
    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET last_heartbeat = ?
            WHERE run_id = ?
              AND status = 'running'
        """, (current_time(), run_id))

def mark_stale_runs(timeout_minutes=30):
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=timeout_minutes)

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE pipeline_runs
            SET status = 'abandoned',
                finished_at = ?,
                duration_seconds = ROUND(
                    (julianday(?) - julianday(started_at)) * 86400,
                    3
                ),
                error = ?
            WHERE status = 'running'
              AND (
                  (
                      last_heartbeat IS NOT NULL
                      AND last_heartbeat < ?
                  )
                  OR (
                      last_heartbeat IS NULL
                      AND started_at < ?
                  )
              )
        """, (
            now.isoformat(),
            now.isoformat(),
            "Run heartbeat expired or missing.",
            cutoff.isoformat(),
            cutoff.isoformat(),
        ))

    return cursor.rowcount

def finish_run(run, stats, status="success"):
    duration = time.perf_counter() - run["timer"]

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET status = ?,
                finished_at = ?,
                duration_seconds = ?,
                stats_json = ?
            WHERE run_id = ?
        """, (
            status,
            current_time(),
            round(duration, 3),
            json.dumps(stats),
            run["run_id"]
        ))

def fail_run(run, error):
    duration = time.perf_counter() - run["timer"]

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET status = ?,
                finished_at = ?,
                duration_seconds = ?,
                error = ?
            WHERE run_id = ?
        """, (
            "failed",
            current_time(),
            round(duration, 3),
            str(error),
            run["run_id"],
        ))

def interrupt_run(run, error):
    duration = time.perf_counter() - run["timer"]

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET status = ?,
                finished_at = ?,
                duration_seconds = ?,
                error = ?
            WHERE run_id = ?
        """, (
            "interrupted",
            current_time(),
            round(duration, 3),
            str(error),
            run["run_id"],
        ))

def start_task(run_id, task_name):
    started_at = current_time()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO pipeline_tasks (
                run_id, task_name, status, started_at
            )
            VALUES (?, ?, ?, ?)
        """, (run_id, task_name, "running", started_at))

        task_id = cursor.lastrowid

    return {
        "task_id": task_id,
        "timer": time.perf_counter(),
    }


def finish_task(task):
    duration = time.perf_counter() - task["timer"]

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_tasks
            SET status = ?,
                finished_at = ?,
                duration_seconds = ?
            WHERE task_id = ?
        """, (
            "success",
            current_time(),
            round(duration, 3),
            task["task_id"],
        ))


def fail_task(task, error):
    duration = time.perf_counter() - task["timer"]

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_tasks
            SET status = ?,
                finished_at = ?,
                duration_seconds = ?,
                error = ?
            WHERE task_id = ?
        """, (
            "failed",
            current_time(),
            round(duration, 3),
            str(error),
            task["task_id"],
        ))

def interrupt_task(task, error):
    finished_at = current_time()

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE pipeline_tasks
            SET status = 'interrupted',
                finished_at = ?,
                duration_seconds = ?,
                error = ?
            WHERE task_id = ?
            """,
            (
                finished_at,
                round(time.perf_counter() - task["timer"], 3),
                str(error),
                task["task_id"],
            ),
        )


def get_recent_runs(limit=10):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM pipeline_runs
            ORDER BY started_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]


def get_run_tasks(run_id):
    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM pipeline_tasks
            WHERE run_id = ?
            ORDER BY task_id
        """, (run_id,)).fetchall()

    return [dict(row) for row in rows]
