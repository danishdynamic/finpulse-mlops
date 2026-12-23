import json
import logging
import os
import tempfile
from pathlib import Path
import mlflow

from src.config import load_config
from src.data.ingestion import fetch_news
from src.data.validation import validate_article
from src.preprocessing.preprocess import clean_headline
from src.models.predict import FinBERTPredictor

from src.monitoring.monitor import (
    initialize_database,
    initialize_news_table,
    article_exists,
    save_news_prediction,
)

from src.orchestration.run_tracker import (
    initialize_run_tables,
    start_run,
    finish_run,
    fail_run,
    interrupt_run,
)

from src.orchestration.task_runner import execute_task

from src.orchestration.retry_queue import (
    initialize_retry_table,
    schedule_retry,
)

from src.orchestration.heartbeat import HeartbeatManager

logger = logging.getLogger("finpulse.pipeline")


def log_pipeline_artifact(stats):
    with tempfile.TemporaryDirectory() as temp_dir:
        summary_path = Path(temp_dir) / "pipeline_summary.json"

        with open(summary_path, "w", encoding="utf-8") as file:
            json.dump(stats, file, indent=4)

        mlflow.log_artifact(
            str(summary_path),
            artifact_path="pipeline_reports",
        )


def run_pipeline(predictor=None):
    initialize_run_tables()
    run = start_run("finpulse_news_pipeline")
    heartbeat = HeartbeatManager(
        run_id=run["run_id"],
        interval_seconds=60,
    )

    stats = {
        "fetched": 0,
        "valid": 0,
        "rejected": 0,
        "processed": 0,
        "duplicates": 0,
        "article_failures": 0,
        "rejection_reasons": {},
        "errors": {},
        "fetch_errors": {},
    }

    try:
        heartbeat.start()

        config = load_config()

        # Configure MLflow tracking (env var overrides config for Docker/CI).
        mlflow_config = config["mlflow"]
        tracking_uri = os.getenv(
            "MLFLOW_TRACKING_URI",
            mlflow_config["tracking_uri"],
        )
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(
            mlflow_config["experiment_name"]
        )
        mlflow.start_run(
            run_name="finpulse_news_pipeline"
        )
        logger.info("MLflow run started (tracking_uri=%s).", tracking_uri)

        tickers = config["news"]["tickers"]
        max_articles = config["news"]["max_news_per_ticker"]

        mlflow.log_params({
            "model_name": config["model"]["name"],
            "model_path": config["model"]["path"],
            "tickers": ",".join(tickers),
            "max_articles_per_ticker": max_articles,
            "fetch_interval_seconds": config["news"]["fetch_interval_seconds"],
        })

        mlflow.set_tags({
            "project": "FinPulse",
            "model_family": "FinBERT",
            "model_framework": "PyTorch",
            "pipeline_type": "financial_news_sentiment",
        })

        if predictor is None:
            predictor = FinBERTPredictor(
                model_path=config["model"]["path"]
            )

        device = getattr(predictor, "device", None)

        mlflow.log_param(
            "inference_device",
            str(device) if device is not None else "not_exposed",
        )

        initialize_database()
        initialize_news_table()
        initialize_retry_table()

        # TASK 1: Fetch news
        logger.info("Starting news ingestion.")

        fetch_result = execute_task(
            run["run_id"],
            "fetch_news",
            fetch_news,
            tickers=tickers,
            max_articles=max_articles,
        )

        articles = fetch_result["articles"]

        stats["fetched"] = len(articles)
        stats["fetch_errors"] = dict(fetch_result["errors"])

        # TASK 2: Validate, predict and store articles
        def process_articles(articles):
            for article in articles:

                # Validate before accessing article_id.
                is_valid, reason = validate_article(article)

                if not is_valid:
                    stats["rejected"] += 1
                    stats["rejection_reasons"][reason] = (
                        stats["rejection_reasons"].get(reason, 0) + 1
                    )
                    continue

                stats["valid"] += 1
                article_id = article["article_id"]

                if article_exists(article_id):
                    stats["duplicates"] += 1
                    continue

                try:
                    cleaned_headline = clean_headline(
                        article["headline"]
                    )

                    prediction = predictor.predict(cleaned_headline)

                    saved = save_news_prediction(
                        article=article,
                        cleaned_headline=cleaned_headline,
                        result=prediction,
                    )

                    if saved:
                        stats["processed"] += 1
                    else:
                        stats["duplicates"] += 1

                except Exception as exc:
                    logger.exception(
                        "Article processing failed: %s",
                        article_id,
                    )

                    stats["article_failures"] += 1
                    stats["errors"][article_id] = str(exc)

                    schedule_retry(
                        article,
                        exc,
                        delay_minutes=5,
                    )

        execute_task(
            run["run_id"],
            "process_articles",
            process_articles,
            articles,
        )

        # Determine overall run status.
        if stats["article_failures"] > 0 or stats["fetch_errors"]:
            status = "partial_success"
        else:
            status = "success"

        # Log pipeline metrics to MLflow.
        mlflow.log_metrics({
            "articles_fetched": stats["fetched"],
            "articles_valid": stats["valid"],
            "articles_rejected": stats["rejected"],
            "articles_processed": stats["processed"],
            "articles_duplicates": stats["duplicates"],
            "article_failures": stats["article_failures"],
            "fetch_errors_count": len(stats["fetch_errors"]),
        })

        mlflow.set_tag("pipeline_status", status)
        mlflow.set_tag("pipeline_name", "finpulse_news_pipeline")

        stats["run_id"] = run["run_id"]
        stats["run_status"] = status

        log_pipeline_artifact(stats)

        finish_run(run, stats, status=status)
        mlflow.end_run(status="FINISHED")

        logger.info("Pipeline completed: %s", stats)

        return stats

    except KeyboardInterrupt:
        logger.warning("Pipeline interrupted by user.")

        interrupt_run(run, "Pipeline interrupted by user.")

        if mlflow.active_run():
            try:
                mlflow.set_tags({
                    "pipeline_status": "interrupted",
                    "error": "Pipeline interrupted by user.",
                })
                mlflow.end_run(status="KILLED")
            except Exception:
                logger.exception("Failed to finalize interrupted MLflow run.")

        raise

    except Exception as exc:
        logger.exception("Critical pipeline failure.")

        # Record failure in the custom tracker.
        fail_run(run, exc)

        # Record failure in MLflow without hiding the original error.
        try:
            if mlflow.active_run() is not None:
                mlflow.set_tag("pipeline_status", "failed")
                mlflow.set_tag("error", str(exc)[:500])
                mlflow.end_run(status="FAILED")
        except Exception:
            logger.exception("Failed to record pipeline failure in MLflow.")
            if mlflow.active_run() is not None:
                mlflow.end_run(status="FAILED")

        raise

    finally:
        heartbeat.stop()