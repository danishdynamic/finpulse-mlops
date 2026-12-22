
from src.models.predict import FinBERTPredictor


def test_finbert_prediction():

    predictor = FinBERTPredictor()

    result = predictor.predict(
        "The company reported record profits."
    )

    assert result["sentiment"] in [
        "positive",
        "negative",
        "neutral"
    ]

    assert 0 <= result["confidence"] <= 1


def test_empty_input():

    predictor = FinBERTPredictor()

    try:
        predictor.predict("")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")
