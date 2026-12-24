
from pathlib import Path

import pytest

from src.models.predict import FinBERTPredictor


MODEL_PATH = Path("models/finbert")


@pytest.mark.skipif(
    not MODEL_PATH.is_dir(),
    reason="Local FinBERT model is not available.",
)
def test_finbert_predicts_sample_headlines():
    predictor = FinBERTPredictor(model_path=str(MODEL_PATH))

    headlines = [
        "The company reported record profits.",
        "The company announced significant financial losses.",
        "The company maintained its financial outlook.",
    ]

    for headline in headlines:
        result = predictor.predict(headline)

        assert result["sentiment"] in {
            "positive",
            "negative",
            "neutral",
        }
        assert 0 <= result["confidence"] <= 1
