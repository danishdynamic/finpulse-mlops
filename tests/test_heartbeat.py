from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    update_heartbeat,
    get_recent_runs,
)


def test_pipeline_heartbeat(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    runs_before = get_recent_runs(limit=1)
    old_heartbeat = runs_before[0]["last_heartbeat"]

    update_heartbeat(run["run_id"])

    runs_after = get_recent_runs(limit=1)
    new_heartbeat = runs_after[0]["last_heartbeat"]

    assert new_heartbeat is not None
    assert new_heartbeat >= old_heartbeat