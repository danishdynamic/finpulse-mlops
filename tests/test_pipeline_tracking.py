from unittest.mock import patch

from src.data.pipeline import run_pipeline


class FakePredictor:
    device = "cpu"

    def predict(self, text):
        return {
            "sentiment": "positive",
            "confidence": 0.95,
        }


def test_pipeline_records_partial_success(test_db, tmp_path):
    articles = [
        {
            "article_id": "tracking-test-001",
            "headline": "Apple reports strong quarterly revenue growth",
            "ticker": "AAPL",
            "published_at": "2026-12-22T10:00:00+00:00",
        },
        {
            "article_id": "tracking-test-002",
            "headline": "Microsoft announces strong cloud revenue growth",
            "ticker": "MSFT",
            "published_at": "2026-12-22T10:00:00+00:00",
        },
    ]

    with (
        patch("src.data.pipeline.load_config") as mock_config,
        patch("src.data.pipeline.fetch_news") as mock_fetch,
        patch("src.data.pipeline.initialize_database"),
        patch("src.data.pipeline.initialize_news_table"),
        patch("src.data.pipeline.article_exists", return_value=False),
        patch("src.data.pipeline.save_news_prediction", return_value=True),
        patch("src.data.pipeline.schedule_retry") as mock_retry,
    ):
        mock_config.return_value = {
            "news": {
                "tickers": ["AAPL", "MSFT"],
                "max_news_per_ticker": 20,
                "fetch_interval_seconds": 900,
            },
            "model": {
                "path": "models/finbert",
                "name": "ProsusAI/finbert",
            },
            "mlflow": {
                "tracking_uri": f"sqlite:///{tmp_path / 'mlflow.db'}",
                "experiment_name": "finpulse-pipeline",
            },
        }

        mock_fetch.return_value = {
            "articles": articles,
            "errors": {},
        }

        predictor = FakePredictor()

        # Fail the first article, succeed on the second.
        def fake_predict(text):
            if "Apple" in text:
                raise RuntimeError("Temporary prediction error")

            return {
                "sentiment": "positive",
                "confidence": 0.95,
            }

        predictor.predict = fake_predict

        result = run_pipeline(predictor=predictor)

        assert result["processed"] == 1
        assert result["article_failures"] == 1
        assert result["run_status"] == "partial_success"
        assert len(result["errors"]) == 1

        mock_retry.assert_called_once()