
from src.monitoring.monitor import (
    initialize_database,
    save_prediction,
    get_all_predictions
)


def test_save_and_retrieve_prediction():

    initialize_database()

    prediction_id = save_prediction(
        headline="The company reported record profits.",
        sentiment="positive",
        confidence=0.95
    )

    assert prediction_id is not None

    predictions = get_all_predictions()

    assert len(predictions) > 0

    latest = predictions[0]

    assert latest["headline"] == (
        "The company reported record profits."
    )

    assert latest["sentiment"] == "positive"
    assert latest["confidence"] == 0.95
