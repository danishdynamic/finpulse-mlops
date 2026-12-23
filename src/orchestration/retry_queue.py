
import json
import uuid
from datetime import datetime, timezone, timedelta

from src.monitoring.monitor import get_connection


def current_time():
    return datetime.now(timezone.utc)



def initialize_retry_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS retry_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id TEXT NOT NULL UNIQUE,
                article_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                next_retry_at TEXT NOT NULL,
                last_error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                locked_by TEXT,
                lease_until TEXT
            )
        """)

        # Inspect the existing table.
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(retry_queue)"
            ).fetchall()
        }

        # Migrate older databases without deleting existing records.
        if "locked_by" not in columns:
            connection.execute("""
                ALTER TABLE retry_queue
                ADD COLUMN locked_by TEXT
            """)

        if "lease_until" not in columns:
            connection.execute("""
                ALTER TABLE retry_queue
                ADD COLUMN lease_until TEXT
            """)


def claim_due_retries(worker_id=None, limit=10, lease_minutes=10):
    worker_id = worker_id or str(uuid.uuid4())

    now = current_time()
    now_text = now.isoformat()
    lease_text = (
        now + timedelta(minutes=lease_minutes)
    ).isoformat()

    with get_connection() as connection:
        # Acquire a write lock before selecting jobs.
        connection.execute("BEGIN IMMEDIATE")

        rows = connection.execute("""
            SELECT *
            FROM retry_queue
            WHERE attempts < max_attempts
              AND (
                    (status = 'pending' AND next_retry_at <= ?)
                    OR
                    (status = 'processing' AND lease_until <= ?)
              )
            ORDER BY next_retry_at
            LIMIT ?
        """, (now_text, now_text, limit)).fetchall()

        claimed = []

        for row in rows:
            connection.execute("""
                UPDATE retry_queue
                SET status = 'processing',
                    locked_by = ?,
                    lease_until = ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                worker_id,
                lease_text,
                now_text,
                row["id"]
            ))

            item = dict(row)
            item["status"] = "processing"
            item["locked_by"] = worker_id
            item["lease_until"] = lease_text
            claimed.append(item)

    return claimed



def schedule_retry(article, error, delay_minutes=5):
    now = current_time()
    next_retry = now + timedelta(minutes=delay_minutes)

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO retry_queue (
                article_id,
                article_json,
                status,
                next_retry_at,
                last_error,
                created_at,
                updated_at
            )
            VALUES (?, ?, 'pending', ?, ?, ?, ?)
            ON CONFLICT(article_id) DO NOTHING
        """, (
            article["article_id"],
            json.dumps(article),
            next_retry.isoformat(),
            str(error),
            now.isoformat(),
            now.isoformat()
        ))



def get_due_retries(limit=10):
    now = current_time().isoformat()

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT *
            FROM retry_queue
            WHERE status = 'pending'
              AND next_retry_at <= ?
              AND attempts < max_attempts
            ORDER BY next_retry_at
            LIMIT ?
        """, (now, limit)).fetchall()

    return [dict(row) for row in rows]




def mark_retry_attempt(
    retry_id,
    error=None,
    worker_id=None,
    delay_minutes=5,
):
    now = current_time()

    next_retry = now + timedelta(minutes=delay_minutes)

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE retry_queue
            SET attempts = attempts + 1,
                status = CASE
                    WHEN attempts + 1 >= max_attempts THEN 'failed'
                    ELSE 'pending'
                END,
                last_error = ?,
                next_retry_at = ?,
                updated_at = ?,
                locked_by = NULL,
                lease_until = NULL
            WHERE id = ?
              AND status = 'processing'
              AND locked_by = ?
        """, (
            str(error) if error else None,
            next_retry.isoformat(),
            now.isoformat(),
            retry_id,
            worker_id,
        ))

        return cursor.rowcount == 1


def mark_retry_completed(retry_id, worker_id=None):
    now = current_time().isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE retry_queue
            SET status = 'completed',
                updated_at = ?,
                locked_by = NULL,
                lease_until = NULL
            WHERE id = ?
              AND status = 'processing'
              AND locked_by = ?
        """, (now, retry_id, worker_id))

        return cursor.rowcount == 1

