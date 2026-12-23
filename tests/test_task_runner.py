import pytest

from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    get_run_tasks,
)
from src.orchestration.task_runner import execute_task


def test_successful_task(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    def sample_task():
        return 42

    result = execute_task(
        run["run_id"],
        "sample_task",
        sample_task,
    )

    tasks = get_run_tasks(run["run_id"])

    assert result == 42
    assert tasks[0]["status"] == "success"


def test_failed_task(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    def failing_task():
        raise ValueError("Something went wrong")

    with pytest.raises(ValueError):
        execute_task(
            run["run_id"],
            "failing_task",
            failing_task,
        )

    tasks = get_run_tasks(run["run_id"])

    assert tasks[0]["status"] == "failed"
    assert tasks[0]["error"] == "Something went wrong"


def test_interrupted_task(test_db):
    initialize_run_tables()

    run = start_run("test_pipeline")

    def interrupted_function():
        raise KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        execute_task(
            run["run_id"],
            "interrupted_task",
            interrupted_function,
        )

    tasks = get_run_tasks(run["run_id"])

    assert tasks[0]["status"] == "interrupted"