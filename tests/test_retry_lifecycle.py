from datetime import datetime, timezone
from unittest.mock import patch

from src.data.pipeline import run_pipeline
from src.orchestration.retry_worker import run_retry_worker
from src.orchestration.retry_queue import schedule_retry
from src.monitoring.monitor import get_connection


class FailingPredictor:
    device = "cpu"

    def predict(self, text):
        raise RuntimeError("Temporary prediction failure")


class SuccessfulPredictor:
    device = "cpu"

    def predict(self, text):
        return {
            "sentiment": "positive",
            "confidence": 0.95,
        }


def test_article_recovers_through_retry_worker(test_db, tmp_path):
    article = {
        "article_id": "retry-lifecycle-test-001",
        "headline": "Apple reports strong quarterly revenue growth",
        "ticker": "AAPL",
        "queried_tickers": ["AAPL"],
        "associated_tickers": ["AAPL"],
        "publisher": "Test Publisher",
        "url": "https://example.com/test",
        "published_at": datetime.now(timezone.utc).isoformat(),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }

    test_config = {
        "news": {
            "tickers": ["AAPL"],
            "max_news_per_ticker": 20,
            "fetch_interval_seconds": 300,
        },
        "model": {
            "name": "ProsusAI/finbert",
            "path": "models/finbert",
        },
        "mlflow": {
            "tracking_uri": f"sqlite:///{tmp_path / 'mlflow.db'}",
            "experiment_name": "finpulse-pipeline",
        },
    }

    def schedule_immediately(article, error, delay_minutes=5):
        schedule_retry(
            article,
            error,
            delay_minutes=0,
        )

    with (
        patch("src.data.pipeline.load_config", return_value=test_config),
        patch(
            "src.data.pipeline.fetch_news",
            return_value={"articles": [article], "errors": {}},
        ),
        patch(
            "src.data.pipeline.schedule_retry",
            side_effect=schedule_immediately,
        ),
        patch(
            "src.orchestration.retry_worker.load_config",
            return_value=test_config,
        ),
    ):
        # Step 1: The original prediction fails.
        pipeline_result = run_pipeline(
            predictor=FailingPredictor()
        )

        assert pipeline_result["article_failures"] == 1
        assert pipeline_result["run_status"] == "partial_success"

        # Step 2: Confirm the article entered the retry queue.
        with get_connection() as connection:
            queued = connection.execute(
                """
                SELECT *
                FROM retry_queue
                WHERE article_id = ?
                """,
                (article["article_id"],),
            ).fetchone()

        assert queued is not None
        assert queued["status"] == "pending"

        # Step 3: Retry the article with a predictor that succeeds.
        retry_result = run_retry_worker(
            predictor=SuccessfulPredictor()
        )

        assert retry_result["attempted"] == 1
        assert retry_result["completed"] == 1
        assert retry_result["failed"] == 0

        # Step 4: Confirm the queue job is completed.
        with get_connection() as connection:
            completed = connection.execute(
                """
                SELECT status, attempts
                FROM retry_queue
                WHERE article_id = ?
                """,
                (article["article_id"],),
            ).fetchone()

            saved_prediction = connection.execute(
                """
                SELECT sentiment, confidence
                FROM news_articles
                WHERE article_id = ?
                """,
                (article["article_id"],),
            ).fetchone()

        assert completed["status"] == "completed"
        assert saved_prediction is not None
        assert saved_prediction["sentiment"] == "positive"
        assert saved_prediction["confidence"] == 0.95