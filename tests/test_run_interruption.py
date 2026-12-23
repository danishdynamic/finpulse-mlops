import pytest

from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    interrupt_run,
    get_recent_runs,
)


def test_pipeline_interruption(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    interrupt_run(run, "Pipeline interrupted by user.")

    runs = get_recent_runs(limit=1)

    assert runs[0]["run_id"] == run["run_id"]
    assert runs[0]["status"] == "interrupted"
    assert runs[0]["finished_at"] is not None
    assert runs[0]["error"] == "Pipeline interrupted by user."