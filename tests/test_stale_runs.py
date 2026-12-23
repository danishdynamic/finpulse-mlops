from datetime import datetime, timezone, timedelta

from src.monitoring.monitor import get_connection
from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    mark_stale_runs,
)


def test_stale_run_is_abandoned(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    old_time = (
        datetime.now(timezone.utc) - timedelta(minutes=60)
    ).isoformat()

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET last_heartbeat = ?
            WHERE run_id = ?
        """, (old_time, run["run_id"]))

    updated = mark_stale_runs(timeout_minutes=30)

    assert updated == 1

    with get_connection() as connection:
        result = connection.execute("""
            SELECT status, finished_at, duration_seconds
            FROM pipeline_runs
            WHERE run_id = ?
        """, (run["run_id"],)).fetchone()

    assert result["status"] == "abandoned"
    assert result["finished_at"] is not None
    assert result["duration_seconds"] is not None
    assert result["duration_seconds"] >= 0


def test_recent_run_is_not_abandoned(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    updated = mark_stale_runs(timeout_minutes=30)

    assert updated == 0


def test_legacy_run_with_missing_heartbeat_is_abandoned(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    old_started_at = (
        datetime.now(timezone.utc) - timedelta(minutes=45)
    ).isoformat()

    with get_connection() as connection:
        connection.execute("""
            UPDATE pipeline_runs
            SET last_heartbeat = NULL,
                started_at = ?
            WHERE run_id = ?
        """, (old_started_at, run["run_id"]))

    updated = mark_stale_runs(timeout_minutes=30)

    assert updated == 1

    with get_connection() as connection:
        result = connection.execute("""
            SELECT status, finished_at, duration_seconds
            FROM pipeline_runs
            WHERE run_id = ?
        """, (run["run_id"],)).fetchone()

    assert result["status"] == "abandoned"
    assert result["finished_at"] is not None
    assert result["duration_seconds"] is not None
    assert result["duration_seconds"] >= 0