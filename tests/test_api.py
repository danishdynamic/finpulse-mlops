
from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


class FakePredictor:
    def predict(self, headline):
        return {
            "sentiment": "positive",
            "confidence": 0.98,
        }


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_prediction_endpoint(monkeypatch):
    monkeypatch.setattr(
        "api.main.get_predictor",
        lambda: FakePredictor(),
    )

    response = client.post(
        "/predict",
        json={
            "headline": "The company reported record profits."
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["sentiment"] == "positive"
    assert result["confidence"] == 0.98
    assert "prediction_id" in result


def test_empty_headline():
    response = client.post(
        "/predict",
        json={"headline": ""},
    )

    assert response.status_code == 422
