
from src.orchestration.retry_worker import process_retry


class FakePredictor:
    def predict(self, text):
        return {
            "sentiment": "positive",
            "confidence": 0.95
        }


def test_process_retry_rejects_invalid_article():
    article = {
        "article_id": "invalid-001",
        "headline": "Short",
        "ticker": "AAPL"
    }

    predictor = FakePredictor()

    try:
        process_retry(article, predictor)
        assert False, "Expected validation failure"
    except ValueError as exc:
        assert "validation failed" in str(exc).lower()
