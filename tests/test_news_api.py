import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.monitoring.monitor import (
    initialize_news_table,
    save_news_prediction,
)

client = TestClient(app)


@pytest.fixture
def sample_news(test_db):
    initialize_news_table()

    articles = [
        {
            "article_id": "test-article-1",
            "headline": "Apple reports strong quarterly revenue growth",
            "ticker": "AAPL",
            "queried_tickers": ["AAPL"],
            "associated_tickers": ["AAPL"],
            "publisher": "Test Publisher",
            "url": "https://example.com/1",
            "published_at": "2026-12-20T10:00:00+00:00",
            "fetched_at": "2026-12-20T10:05:00+00:00",
            "sentiment": "positive",
            "confidence": 0.95,
        },
        {
            "article_id": "test-article-2",
            "headline": "Nvidia faces market uncertainty",
            "ticker": "NVDA",
            "queried_tickers": ["NVDA"],
            "associated_tickers": ["NVDA"],
            "publisher": "Test Publisher",
            "url": "https://example.com/2",
            "published_at": "2026-12-19T10:00:00+00:00",
            "fetched_at": "2026-12-19T10:05:00+00:00",
            "sentiment": "negative",
            "confidence": 0.88,
        },
        {
            "article_id": "test-article-3",
            "headline": "Microsoft maintains stable market outlook",
            "ticker": "MSFT",
            "queried_tickers": ["MSFT"],
            "associated_tickers": ["MSFT"],
            "publisher": "Test Publisher",
            "url": "https://example.com/3",
            "published_at": "2026-12-18T10:00:00+00:00",
            "fetched_at": "2026-12-18T10:05:00+00:00",
            "sentiment": "neutral",
            "confidence": 0.91,
        },
    ]

    for article in articles:
        save_news_prediction(
            article=article,
            cleaned_headline=article["headline"],
            result={
                "sentiment": article["sentiment"],
                "confidence": article["confidence"],
            },
        )


# NEWS LIST TESTS

def test_get_news(sample_news):
    response = client.get("/news")

    assert response.status_code == 200

    data = response.json()

    assert data["total_articles"] == 3
    assert len(data["articles"]) == 3


def test_filter_news_by_ticker(sample_news):
    response = client.get("/news?ticker=AAPL")

    assert response.status_code == 200
    assert response.json()["total_articles"] == 1
    assert response.json()["articles"][0]["ticker"] == "AAPL"


def test_filter_news_by_sentiment(sample_news):
    response = client.get("/news?sentiment=negative")

    assert response.status_code == 200
    assert response.json()["total_articles"] == 1
    assert response.json()["articles"][0]["sentiment"] == "negative"


def test_filter_news_by_ticker_and_sentiment(sample_news):
    response = client.get(
        "/news?ticker=NVDA&sentiment=negative"
    )

    assert response.status_code == 200
    assert response.json()["total_articles"] == 1


def test_filter_news_by_date(sample_news):
    response = client.get(
        "/news?published_from=2026-12-19&published_to=2026-12-20"
    )

    assert response.status_code == 200
    assert response.json()["total_articles"] == 2


def test_news_pagination(sample_news):
    response = client.get("/news?limit=2&offset=0")

    assert response.status_code == 200

    data = response.json()

    assert data["total_articles"] == 3
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert len(data["articles"]) == 2


def test_invalid_sentiment():
    response = client.get("/news?sentiment=unknown")

    assert response.status_code == 400


def test_invalid_limit():
    response = client.get("/news?limit=500")

    assert response.status_code == 422


def test_negative_offset():
    response = client.get("/news?offset=-1")

    assert response.status_code == 422


def test_invalid_date_range():
    response = client.get(
        "/news?published_from=2026-12-21&published_to=2026-12-19"
    )

    assert response.status_code == 400


# ARTICLE DETAIL TESTS

def test_get_article_by_id(sample_news):
    response = client.get("/news/test-article-1")

    assert response.status_code == 200

    article = response.json()

    assert article["article_id"] == "test-article-1"
    assert article["ticker"] == "AAPL"
    assert article["sentiment"] == "positive"
    assert article["confidence"] == 0.95
    assert article["queried_tickers"] == ["AAPL"]


def test_article_not_found():
    response = client.get("/news/nonexistent-article")

    assert response.status_code == 404


# SUMMARY TESTS

def test_news_summary(sample_news):
    response = client.get("/news/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_articles"] == 3

    assert data["sentiment_distribution"] == {
        "positive": 1,
        "negative": 1,
        "neutral": 1,
    }

    assert data["average_confidence"] == 0.9133


def test_news_summary_by_ticker(sample_news):
    response = client.get("/news/summary?ticker=AAPL")

    assert response.status_code == 200

    data = response.json()

    assert data["total_articles"] == 1
    assert data["sentiment_distribution"]["positive"] == 1


def test_empty_news_summary(test_db):
    initialize_news_table()

    response = client.get("/news/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_articles"] == 0
    assert data["sentiment_distribution"] == {
        "positive": 0,
        "negative": 0,
        "neutral": 0,
    }
    assert data["average_confidence"] is None