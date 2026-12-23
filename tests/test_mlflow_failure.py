import mlflow


def test_mlflow_failure_tracking():
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("finpulse-pipeline")

    with mlflow.start_run(run_name="failure_test"):
        mlflow.set_tag("pipeline_status", "failed")
        mlflow.set_tag("error", "Simulated test failure")

        mlflow.end_run(status="FAILED")

    client = mlflow.MlflowClient()

    runs = client.search_runs(
        experiment_ids=[
            mlflow.get_experiment_by_name(
                "finpulse-pipeline"
            ).experiment_id
        ],
        max_results=10,
    )

    failed_run = next(
        run for run in runs
        if run.info.run_name == "failure_test"
    )

    assert failed_run.info.status == "FAILED"
    assert failed_run.data.tags["pipeline_status"] == "failed"
    assert failed_run.data.tags["error"] == "Simulated test failure"