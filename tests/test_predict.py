
from pathlib import Path

import pytest

from src.models.predict import FinBERTPredictor


MODEL_PATH = Path("models/finbert")


@pytest.mark.skipif(
    not MODEL_PATH.is_dir(),
    reason="Local FinBERT model is not available.",
)
def test_finbert_prediction():
    predictor = FinBERTPredictor(model_path=str(MODEL_PATH))

    result = predictor.predict(
        "The company reported record profits."
    )

    assert result["sentiment"] in {
        "positive",
        "negative",
        "neutral",
    }
    assert 0 <= result["confidence"] <= 1


def test_empty_input():
    # Test input validation without loading the model.
    predictor = object.__new__(FinBERTPredictor)

    with pytest.raises(ValueError):
        predictor.predict("")
