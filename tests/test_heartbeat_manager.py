import time

from src.orchestration.heartbeat import HeartbeatManager
from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    get_recent_runs,
)


def test_heartbeat_manager_updates_periodically(test_db):
    initialize_run_tables()
    run = start_run("test_pipeline")

    manager = HeartbeatManager(
        run_id=run["run_id"],
        interval_seconds=0.1,
    )

    initial_heartbeat = get_recent_runs(limit=1)[0]["last_heartbeat"]

    manager.start()
    try:
        time.sleep(0.3)
    finally:
        manager.stop()

    updated_heartbeat = get_recent_runs(limit=1)[0]["last_heartbeat"]

    assert updated_heartbeat > initial_heartbeat
    assert manager.thread is None