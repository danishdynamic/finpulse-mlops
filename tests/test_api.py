
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_home_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_prediction_endpoint():

    response = client.post(
        "/predict",
        json={
            "headline": "The company reported record profits."
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["sentiment"] in [
        "positive",
        "negative",
        "neutral"
    ]

    assert 0 <= result["confidence"] <= 1


def test_empty_headline():

    response = client.post(
        "/predict",
        json={"headline": ""}
    )

    assert response.status_code == 422
