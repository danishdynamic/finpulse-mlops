
from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    finish_run,
    start_task,
    finish_task,
    get_recent_runs,
    get_run_tasks,
)


def test_pipeline_run_tracking(test_db):
    initialize_run_tables()

    run = start_run("finpulse_news_pipeline")

    task = start_task(run["run_id"], "news_ingestion")
    finish_task(task)

    finish_run(run, {"fetched": 10, "processed": 8})

    runs = get_recent_runs(limit=1)
    tasks = get_run_tasks(run["run_id"])

    assert runs[0]["run_id"] == run["run_id"]
    assert runs[0]["status"] == "success"

    assert len(tasks) == 1
    assert tasks[0]["task_name"] == "news_ingestion"
    assert tasks[0]["status"] == "success"
