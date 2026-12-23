import mlflow
from src.config import load_config


def test_mlflow_setup():
    config = load_config()
    mlflow_config = config["mlflow"]

    mlflow.set_tracking_uri(mlflow_config["tracking_uri"])

    experiment = mlflow.set_experiment(
        mlflow_config["experiment_name"]
    )

    assert experiment.name == "finpulse-pipeline"